"""Which payouts the hourly status check asks the provider about, and payouts sent but never confirmed.

Besides payouts the provider has, the hourly check asks about payouts sent and
then failed or cancelled, for 45 days (a provider can still report one paid,
which holds it), and about payouts sent but never confirmed, half an hour on.
A payout never confirmed is looked up under the reference it was sent under
where the provider can do that; where it cannot, or has no such payout, the
payout is held for staff.
"""

from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.utils import timezone

from affiliate.models import Payout
from affiliate.services.payouts import available_for_payout, request_payout
from payout_providers import tasks
from tests.affiliate.providers import airwallex_api, paypal_api
from tests.affiliate.support import (
    add_commission,
    admin_messages,
    browser,
    ids,
    make_affiliate,
    run_admin_action,
)

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


def _payout(affiliate, program, account, *, minutes_ago, **fields):
    """A payout of a fresh 10.00 commission, put in the state given."""
    add_commission(affiliate, program, "10.00", days_ago=40)
    payout = request_payout(affiliate, method="paypal")
    Payout.objects.filter(pk=payout.pk).update(
        provider_account=account,
        processed_at=timezone.now() - timedelta(minutes=minutes_ago),
        **fields,
    )
    return payout


def _swept():
    with patch.object(tasks.sync_payout_status, "delay") as delay:
        tasks.sync_pending_payout_statuses()
    return {call.args[0] for call in delay.call_args_list}


DAY = 24 * 60


def test_the_hourly_check_asks_about_payouts_the_provider_has_or_may_have(
    affiliate, program, paypal_account
):
    def make(minutes_ago, **fields):
        return _payout(affiliate, program, paypal_account, minutes_ago=minutes_ago, **fields)

    asked = {
        make(10, status="processing", provider_reference="B1", provider_request_id="R1"),
        make(10 * DAY, status="failed", provider_reference="B2", provider_request_id="R2"),
        make(44 * DAY, status="cancelled", provider_reference="B3", provider_request_id="R3"),
        make(31, status="processing", provider_request_id="R4"),
    }
    not_asked = {
        # Just sent: webhooks first
        make(2, status="processing", provider_reference="B5", provider_request_id="R5"),
        make(20, status="processing", provider_request_id="R6"),
        # Ended too long ago, or never sent
        make(46 * DAY, status="failed", provider_reference="B7", provider_request_id="R7"),
        make(10 * DAY, status="cancelled"),
        # Left to staff
        make(10, status="processing", provider_reference="B9", held_for_review=True),
        make(10 * DAY, status="failed", provider_reference="B10", held_for_review=True),
        make(60, status="processing", provider_request_id="R11", held_for_review=True),
        # Not sent yet, or done
        make(60, status="pending"),
        make(60, status="completed", provider_reference="B13"),
    }

    swept = _swept()

    assert swept & {p.pk for p in asked} == {p.pk for p in asked}
    assert not swept & {p.pk for p in not_asked}


# ---------------------------------------------------------------------------
# Sent, never confirmed
# ---------------------------------------------------------------------------


@pytest.fixture
def unconfirmed(program, airwallex_account):
    """A bank transfer sent to Airwallex under its reference, an hour ago, with no answer."""
    affiliate = make_affiliate(
        "bank-partner",
        program,
        payment_method="bank_transfer",
        bank_account_holder="Pat Partner",
        bank_account_number="31926819",
        bank_country="GB",
    )
    earned = [add_commission(affiliate, program, "25.00", days_ago=5)]
    payout = request_payout(affiliate, method="bank_transfer")
    Payout.objects.filter(pk=payout.pk).update(
        status="processing",
        provider_account=airwallex_account,
        provider_request_id=f"SPWIG-PAYOUT-{payout.pk}-a1b2c3",
        processed_at=timezone.now() - timedelta(hours=1),
    )
    payout.refresh_from_db()
    return payout, earned


def _sync(payout):
    result = tasks.sync_payout_status.apply(args=[payout.pk]).get()
    payout.refresh_from_db()
    return result


@pytest.mark.parametrize(
    ("transfer_status", "status"),
    [("SENT", "processing"), ("COMPLETED", "completed"), ("FAILED", "failed")],
)
def test_a_payout_never_confirmed_is_found_under_its_reference_and_follows_the_provider(
    monkeypatch, unconfirmed, transfer_status, status
):
    payout, earned = unconfirmed
    reference = payout.provider_request_id

    def answer(method, path, body, params):
        assert (method, path, params) == ("GET", "/transfers", {"request_id": reference})
        return 200, {"items": [{"id": "T9", "request_id": reference, "status": transfer_status}]}

    airwallex_api(monkeypatch, answer)

    _sync(payout)

    assert (payout.provider_reference, payout.status, payout.held_for_review) == (
        "T9",
        status,
        False,
    )
    if status == "completed":
        assert set(payout.commissions.values_list("status", flat=True)) == {"paid"}
    if status == "failed":
        assert payout.commissions.count() == 0
        assert available_for_payout(payout.affiliate) == Decimal("25.00")


def test_a_payout_never_confirmed_that_the_provider_does_not_have_is_held(monkeypatch, unconfirmed):
    payout, earned = unconfirmed
    airwallex_api(monkeypatch, lambda *call: (200, {"items": []}))

    _sync(payout)

    assert (payout.status, payout.held_for_review, payout.provider_reference) == (
        "processing",
        True,
        "",
    )
    assert "has no payout under that reference" in payout.internal_notes
    assert ids(payout.commissions.all()) == ids(earned)


def test_a_payout_never_confirmed_by_a_provider_that_cannot_look_it_up_is_held(
    monkeypatch, affiliate, program, paypal_account
):
    add_commission(affiliate, program, "25.00", days_ago=5)
    payout = request_payout(affiliate, method="paypal")
    Payout.objects.filter(pk=payout.pk).update(
        status="processing",
        provider_account=paypal_account,
        provider_request_id=f"SPWIG-PAYOUT-{payout.pk}-a1b2c3",
    )
    api = paypal_api(monkeypatch, lambda *call: (200, {}))

    _sync(payout)

    assert api.calls == []
    assert (payout.status, payout.held_for_review) == ("processing", True)
    assert "cannot look payouts up" in payout.internal_notes
    assert payout.commissions.count() == 1


def test_staff_checking_status_include_payouts_never_confirmed(owner, unconfirmed):
    payout, earned = unconfirmed

    with patch.object(tasks.sync_payout_status, "delay") as delay:
        response = run_admin_action(
            browser(owner), "payout", "check_status_with_provider", [payout]
        )

    delay.assert_called_once_with(payout.pk)
    assert any("Asked the payout provider about 1 payout(s)" in m for m in admin_messages(response))
