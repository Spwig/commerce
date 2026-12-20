"""A payout sent before goes again only the way it went, and staff decisions are checked as they are made.

Only the provider account a payout was sent through can recognise it under its
reference: sent through another, it would be paid twice. And whether staff may
fail, cancel, complete or start paying a payout is decided under its lock, so a
payout that started being sent after staff opened the list is left alone. A
payout ever sent to a provider is kept, so a late report from the provider still
finds it.
"""

from decimal import Decimal

import pytest
import requests
from django.urls import reverse

from affiliate.models import Payout
from affiliate.services.payouts import available_for_payout, request_payout
from payout_providers.models import PayoutProviderAccount
from payout_providers.providers.paypal import sender_batch_id_for
from tests.affiliate.providers import (
    PAYPAL_SEND,
    airwallex_api,
    batch,
    paypal_api,
    send,
)
from tests.affiliate.support import (
    add_commission,
    admin_messages,
    api_client,
    browser,
    form_data,
    ids,
    payouts_url,
    run_admin_action,
)

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


@pytest.fixture
def earned(affiliate, program):
    return [
        add_commission(affiliate, program, "30.00", days_ago=30),
        add_commission(affiliate, program, "20.00", days_ago=20),
    ]


@pytest.fixture
def payout(affiliate, earned):
    return request_payout(affiliate, method="paypal")


@pytest.fixture
def sent_before(payout, paypal_account):
    """Sent through PayPal, answer lost, and back to pending to be sent again."""
    Payout.objects.filter(pk=payout.pk).update(
        provider_request_id=f"SPWIG-PAYOUT-{payout.pk}-a1b2c3", provider_account=paypal_account
    )
    payout.refresh_from_db()
    return payout


@pytest.fixture
def both_apis(monkeypatch):
    paypal = paypal_api(monkeypatch, lambda *call: (201, batch("B1PAYPAL")))
    airwallex = airwallex_api(monkeypatch, lambda *call: (201, {"id": "T1", "status": "NEW"}))
    return paypal, airwallex


def _queued(apply_async):
    """The arguments of each background task queued."""
    return [
        tuple(call.args[0]) for call in apply_async.call_args_list if call.args and call.args[0]
    ]


def _held(payout, earned):
    assert (payout.status, payout.held_for_review) == ("processing", True)
    assert ids(payout.commissions.all()) == ids(earned)


# ---------------------------------------------------------------------------
# Sent again through the same account
# ---------------------------------------------------------------------------


def test_a_payout_sent_before_goes_again_only_through_the_account_it_went_through(
    affiliate, sent_before, airwallex_account, both_apis
):
    paypal, airwallex = both_apis
    affiliate.payment_method = "bank_transfer"
    affiliate.save()

    send(sent_before, airwallex_account)

    [sent] = paypal.sent(*PAYPAL_SEND)
    reference = sent_before.provider_request_id
    assert sent.body["sender_batch_header"]["sender_batch_id"] == sender_batch_id_for(reference)
    assert sent.body["items"][0]["sender_item_id"] == reference
    assert airwallex.calls == []
    assert (sent_before.status, sent_before.provider_reference) == ("processing", "B1PAYPAL")


def test_a_payout_sent_before_through_an_account_now_off_is_held_not_sent_elsewhere(
    earned, sent_before, paypal_account, airwallex_account, both_apis
):
    # An account a payout was sent through can no longer be deleted, only switched off
    paypal, airwallex = both_apis
    PayoutProviderAccount.objects.filter(pk=paypal_account.pk).update(is_active=False)

    result = send(sent_before, airwallex_account)

    assert result["held"] is True
    assert (paypal.calls, airwallex.calls) == ([], [])
    _held(sent_before, earned)


def test_a_payout_sent_through_another_account_meanwhile_is_held_not_sent_twice(
    monkeypatch, earned, payout, paypal_account, airwallex_account, both_apis
):
    from payout_providers import tasks

    paypal, airwallex = both_apis
    choose = tasks._get_provider_for_affiliate

    def another_worker_sends_it_meanwhile(affiliate):
        Payout.objects.filter(pk=payout.pk).update(
            provider_request_id=f"SPWIG-PAYOUT-{payout.pk}-other",
            provider_account=airwallex_account,
        )
        return choose(affiliate)

    monkeypatch.setattr(tasks, "_get_provider_for_affiliate", another_worker_sends_it_meanwhile)

    result = send(payout)

    assert result["held"] is True
    assert paypal.calls == []
    assert payout.provider_account == airwallex_account
    _held(payout, earned)


def test_staff_sending_a_payout_sent_before_queue_it_through_its_own_account(
    owner, affiliate, sent_before, paypal_account, airwallex_account, no_background_work
):
    affiliate.payment_method = "bank_transfer"
    affiliate.save()
    no_background_work.reset_mock()

    run_admin_action(browser(owner), "payout", "process_with_provider", [sent_before])

    queued = _queued(no_background_work)
    assert (sent_before.pk, paypal_account.pk) in queued
    assert (sent_before.pk, airwallex_account.pk) not in queued


@pytest.mark.parametrize("why", ["account_switched_off", "held"])
def test_staff_sending_a_payout_sent_before_are_told_when_it_cannot_go(
    owner, sent_before, paypal_account, airwallex_account, no_background_work, why
):
    if why == "held":
        Payout.objects.filter(pk=sent_before.pk).update(held_for_review=True)
    else:
        PayoutProviderAccount.objects.filter(pk=paypal_account.pk).update(is_active=False)
    no_background_work.reset_mock()

    response = run_admin_action(browser(owner), "payout", "process_with_provider", [sent_before])

    queued = _queued(no_background_work)
    assert all(args[0] != sent_before.pk for args in queued)
    assert any(f"Payout #{sent_before.pk} was not sent" in m for m in admin_messages(response))


def test_staff_cannot_switch_the_account_a_payout_went_through(
    owner, sent_before, paypal_account, airwallex_account
):
    client = browser(owner)
    url = reverse("admin:affiliate_payout_change", args=[sent_before.pk])
    data = form_data(client.get(url))

    saved = client.post(
        url, {**data, "provider_account": str(airwallex_account.pk), "reference": "R-1"}
    )

    assert saved.status_code == 302
    sent_before.refresh_from_db()
    assert (sent_before.provider_account, sent_before.reference) == (paypal_account, "R-1")


# ---------------------------------------------------------------------------
# Staff decisions, checked under the payout's lock
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("action", "method"), [("mark_as_failed", "mark_as_failed"), ("cancel_payouts", "cancel")]
)
def test_staff_cannot_fail_or_cancel_a_payout_that_started_being_sent_after_they_chose_it(
    monkeypatch, owner, affiliate, earned, payout, action, method
):
    from payout_providers import tasks

    def sent_meanwhile(chosen):
        # Between the list check and the change, a worker sends it
        Payout.objects.filter(pk=chosen.pk).update(
            status="processing", provider_request_id=f"SPWIG-PAYOUT-{chosen.pk}-x"
        )
        return None

    monkeypatch.setattr(tasks, "try_provider_cancel", sent_meanwhile)

    response = run_admin_action(browser(owner), "payout", action, [payout])

    payout.refresh_from_db()
    assert payout.status == "processing"
    assert ids(payout.commissions.all()) == ids(earned)
    assert any("was not changed" in m for m in admin_messages(response))
    # And the same decision made directly is refused as well
    assert getattr(payout, method)(by_staff=True) is False


def test_staff_cannot_complete_a_payout_being_sent_again(owner, affiliate, earned, sent_before):
    response = run_admin_action(browser(owner), "payout", "mark_as_completed", [sent_before])

    sent_before.refresh_from_db()
    assert sent_before.status == "pending"
    assert set(sent_before.commissions.values_list("status", flat=True)) == {"approved"}
    [message] = admin_messages(response)
    assert "being sent to the payout provider again" in message
    assert sent_before.mark_as_completed(by_staff=True) is False


def test_staff_mark_a_payout_they_pay_themselves_as_processing(owner, payout):
    run_admin_action(browser(owner), "payout", "mark_as_processing", [payout])

    payout.refresh_from_db()
    assert payout.status == "processing"
    assert payout.processed_at is not None
    assert payout.provider_request_id == ""


@pytest.mark.parametrize("why", ["being_sent_again", "held"])
def test_staff_cannot_mark_a_payout_processing_that_a_provider_may_have(owner, sent_before, why):
    if why == "held":
        Payout.objects.filter(pk=sent_before.pk).update(
            provider_request_id="", held_for_review=True
        )

    response = run_admin_action(browser(owner), "payout", "mark_as_processing", [sent_before])

    sent_before.refresh_from_db()
    assert sent_before.status == "pending"
    assert any(f"Payout #{sent_before.pk} was not changed" in m for m in admin_messages(response))


# ---------------------------------------------------------------------------
# Asking the provider to cancel first
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("item_status", "answer"),
    [("UNCLAIMED", "it was cancelled"), ("SUCCESS", "it was not cancelled")],
)
def test_staff_cancelling_a_held_payout_ask_the_provider_to_cancel_it_first(
    monkeypatch, owner, affiliate, earned, payout, paypal_account, item_status, answer
):
    def paypal(method, path, body, params):
        if (method, path) == PAYPAL_SEND:
            return 201, batch("B1PAYPAL")
        if path.endswith("/cancel"):
            return 200, {"transaction_status": "RETURNED"}
        if path.startswith("/v1/payments/payouts/"):
            return 200, batch("B1PAYPAL", "SUCCESS", item_status=item_status)
        raise requests.ConnectionError(f"unexpected {method} {path}")

    api = paypal_api(monkeypatch, paypal)
    send(payout, paypal_account)
    Payout.objects.filter(pk=payout.pk).update(held_for_review=True)

    response = run_admin_action(browser(owner), "payout", "cancel_payouts", [payout])

    payout.refresh_from_db()
    assert payout.status == "cancelled"
    assert (
        f"Asked the payout provider to cancel it before giving its commissions back; {answer}"
        in (payout.internal_notes)
    )
    assert any("the payout provider was asked to cancel it" in m for m in admin_messages(response))
    cancels = [call for call in api.calls if call.path.endswith("/cancel")]
    assert len(cancels) == (1 if item_status == "UNCLAIMED" else 0)


# ---------------------------------------------------------------------------
# Payouts ever sent are kept
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "sent",
    [
        pytest.param({"provider_reference": "B1PAYPAL"}, id="provider-reference"),
        pytest.param({"provider_request_id": "SPWIG-PAYOUT-1-a1"}, id="request-id"),
    ],
)
def test_a_payout_ever_sent_to_a_provider_cannot_be_deleted(
    owner, marketing_manager, affiliate, earned, payout, sent
):
    payout.cancel(notes="Cancelled by the store", by_staff=True)
    Payout.objects.filter(pk=payout.pk).update(**sent)
    client = browser(owner)

    api = api_client(marketing_manager).delete(payouts_url(payout))
    page = client.post(reverse("admin:affiliate_payout_delete", args=[payout.pk]), {"post": "yes"})
    selected = client.post(
        reverse("admin:affiliate_payout_changelist"),
        {"action": "delete_selected", "_selected_action": [payout.pk], "post": "yes"},
        follow=True,
    )

    assert (api.status_code, page.status_code) == (409, 403)
    assert any("Nothing was deleted" in m for m in admin_messages(selected))
    assert Payout.objects.filter(pk=payout.pk).exists()
    assert available_for_payout(affiliate) == Decimal("50.00")
