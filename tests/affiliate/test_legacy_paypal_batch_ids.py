"""A payout already sent under an older batch id is never sent again under a new one.

An earlier version sent a payout to PayPal with its request id itself as the
batch's sender_batch_id; now the id is made from it. A payout sent the old way
whose answer was lost must be sent again under the id PayPal already has, or
PayPal would not recognise it and would pay it a second time. A payout claimed
before payouts had request ids at all went under an id that cannot be looked
up: it is held for staff, not sent.
"""

from importlib import import_module

import pytest
import requests
from django.apps import apps
from django.utils import timezone

from affiliate.services.payouts import request_payout
from payout_providers import tasks
from payout_providers.providers.paypal import sender_batch_id_for
from tests.affiliate.providers import PAYPAL_SEND, batch, duplicate_batch, paypal_api, send
from tests.affiliate.support import add_commission

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]

UPGRADE = import_module("affiliate.migrations.0014_payout_legacy_batch_id")


@pytest.fixture
def payout(affiliate, program):
    add_commission(affiliate, program, "30.00", days_ago=30)
    add_commission(affiliate, program, "20.00", days_ago=20)
    return request_payout(affiliate, method="paypal")


def _sent_the_old_way(payout, account):
    """Sent once under its request id as the batch id; the answer was lost, so it waits to go again."""
    payout.provider_request_id = f"SPWIG-PAYOUT-{payout.pk}-0a1b2c3d4e5f"
    payout.provider_account = account
    payout.processed_at = timezone.now()
    payout.save(update_fields=["provider_request_id", "provider_account", "processed_at"])


def _paypal_has(batch_id):
    """PayPal already has a batch: it refuses the same sender_batch_id and reports that batch."""

    def answer(method, path, body, params):
        if (method, path) == PAYPAL_SEND:
            return 400, duplicate_batch(batch_id)
        if (method, path) == ("GET", f"/v1/payments/payouts/{batch_id}"):
            return 200, batch(batch_id, "PROCESSING")
        raise AssertionError(f"unexpected call {method} {path}")

    return answer


def _batch_ids(api):
    return [call.body["sender_batch_header"]["sender_batch_id"] for call in api.sent(*PAYPAL_SEND)]


def test_a_payout_first_sent_under_its_reference_is_sent_again_under_that_same_batch_id(
    monkeypatch, payout, paypal_account
):
    _sent_the_old_way(payout, paypal_account)
    UPGRADE.mark_payouts_sent_under_their_reference(apps, None)
    api = paypal_api(monkeypatch, _paypal_has("7XPKR3M2L4BQN"))

    send(payout, paypal_account)

    assert _batch_ids(api) == [payout.provider_request_id]
    assert sender_batch_id_for(payout.provider_request_id) not in _batch_ids(api)
    assert (payout.status, payout.provider_reference) == ("processing", "7XPKR3M2L4BQN")


def test_a_payout_first_sent_under_its_reference_keeps_that_batch_id_on_every_retry(
    monkeypatch, payout, paypal_account
):
    _sent_the_old_way(payout, paypal_account)
    UPGRADE.mark_payouts_sent_under_their_reference(apps, None)

    def answer(method, path, body, params):
        if len(api.sent(*PAYPAL_SEND)) < 3:
            raise requests.ConnectionError("connection reset")
        return 201, batch("BATCH9")

    api = paypal_api(monkeypatch, answer)

    send(payout, paypal_account)

    assert set(_batch_ids(api)) == {payout.provider_request_id}
    assert (payout.status, payout.provider_reference) == ("processing", "BATCH9")


def test_the_upgrade_marks_only_payouts_that_already_have_a_request_id(
    monkeypatch, affiliate, program, payout, paypal_account
):
    _sent_the_old_way(payout, paypal_account)
    payout.status = "failed"  # ended since, so another can be requested
    payout.save(update_fields=["status"])
    add_commission(affiliate, program, "15.00", days_ago=5)
    never_sent = request_payout(affiliate, method="paypal")

    UPGRADE.mark_payouts_sent_under_their_reference(apps, None)

    payout.refresh_from_db()
    never_sent.refresh_from_db()
    assert payout.legacy_batch_id is True
    assert never_sent.legacy_batch_id is False

    api = paypal_api(monkeypatch, lambda method, path, body, params: (201, batch("BATCH3")))
    send(never_sent, paypal_account)

    assert _batch_ids(api) == [sender_batch_id_for(never_sent.provider_request_id)]


def test_a_payout_claimed_before_request_ids_existed_is_held_and_not_sent(
    monkeypatch, payout, paypal_account
):
    # Claimed and sent by a version that gave it no request id, then put back
    # to pending: PayPal may have it under a batch id nothing can look up.
    payout.processed_at = timezone.now()
    payout.save(update_fields=["processed_at"])
    api = paypal_api(monkeypatch, lambda *args: pytest.fail("sent to PayPal"))

    result = send(payout, paypal_account)

    assert api.sent(*PAYPAL_SEND) == []
    assert result["held"] is True
    assert (payout.status, payout.held_for_review) == ("pending", True)
    assert payout.provider_request_id == ""


def test_a_payout_that_failed_before_getting_a_request_id_is_sent_on_its_retry_not_held(
    monkeypatch, payout, paypal_account
):
    looked_up = []

    def provider_for(affiliate):
        looked_up.append(affiliate)
        if len(looked_up) == 1:
            raise RuntimeError("database went away")
        return paypal_account

    monkeypatch.setattr(tasks, "_get_provider_for_affiliate", provider_for)
    api = paypal_api(monkeypatch, lambda method, path, body, params: (201, batch("BATCH4")))

    send(payout)

    assert len(looked_up) == 2
    assert _batch_ids(api) == [sender_batch_id_for(payout.provider_request_id)]
    assert (payout.status, payout.held_for_review) == ("processing", False)
