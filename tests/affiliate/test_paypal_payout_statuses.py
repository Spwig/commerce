"""What PayPal's report on a payout does to it.

Each payout goes to PayPal as a batch of its own. A batch's status only says
PayPal has processed the batch; its item's transaction_status says whether the
money reached the affiliate:

- SUCCESS: the payout is completed and its commissions paid.
- PENDING, UNCLAIMED, ONHOLD: the money is still with PayPal. The payout stays
  processing and is not held: unclaimed money comes back after 30 days, as
  RETURNED.
- FAILED, BLOCKED, RETURNED: the affiliate received nothing. The payout fails
  and its commissions go back to the affiliate's balance.
- REFUNDED, REVERSED: the money reached the affiliate and came back. The payout
  is held for staff as it is, commissions included.

The same holds through the hourly status sync and through webhook events, both
PAYMENT.PAYOUTS-ITEM.* and batch events (which look the batch up).
"""

from decimal import Decimal
from unittest.mock import patch

import pytest

from affiliate.models import Payout
from affiliate.services.payouts import available_for_payout, request_payout
from payout_providers.models import PayoutProviderAccount, PayoutWebhookLog
from payout_providers.providers.paypal import PayPalPayoutProvider
from payout_providers.tasks import handle_webhook_event, sync_payout_status
from tests.affiliate.support import add_commission

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]

BATCH = "BATCH7PAYPAL"
STILL_WITH_PAYPAL = ["PENDING", "UNCLAIMED", "ONHOLD"]
NOTHING_RECEIVED = ["FAILED", "BLOCKED", "RETURNED"]
TAKEN_BACK = ["REFUNDED", "REVERSED"]


@pytest.fixture
def paypal_account():
    account = PayoutProviderAccount(
        name="PayPal", provider_type="paypal", is_active=True, is_default=True
    )
    account.credentials = {"client_id": "id", "client_secret": "secret"}
    account.save()
    return account


@pytest.fixture
def payout(affiliate, program, paypal_account):
    """60.00 in three commissions, sent to PayPal as batch BATCH."""
    for amount, days_ago in (("30.00", 30), ("20.00", 20), ("10.00", 10)):
        add_commission(affiliate, program, amount, days_ago=days_ago)
    payout = request_payout(affiliate, method="paypal")
    Payout.objects.filter(pk=payout.pk).update(
        status="processing",
        provider_account=paypal_account,
        provider_reference=BATCH,
        provider_request_id=f"SPWIG-PAYOUT-{payout.pk}-abc123",
    )
    payout.refresh_from_db()
    return payout


def _batch(item_status, batch_status="SUCCESS"):
    items = [] if item_status is None else [{"transaction_status": item_status}]
    return {
        "batch_header": {"payout_batch_id": BATCH, "batch_status": batch_status},
        "items": items,
    }


def _paypal_answers(batch):
    def answer(self, method, endpoint, data=None, params=None):
        assert (method, endpoint) == ("GET", f"/v1/payments/payouts/{BATCH}")
        return {"status_code": 200, "data": batch}

    return patch.object(PayPalPayoutProvider, "_make_request", answer)


def _sync(payout, item_status, batch_status="SUCCESS"):
    with _paypal_answers(_batch(item_status, batch_status)):
        sync_payout_status.apply(args=[payout.pk]).get()
    payout.refresh_from_db()


def _item_event(payout, item_status):
    log = PayoutWebhookLog.objects.create(
        provider_type="paypal",
        event_type=f"PAYMENT.PAYOUTS-ITEM.{item_status}",
        payload={
            "event_type": f"PAYMENT.PAYOUTS-ITEM.{item_status}",
            "resource": {
                "payout_batch_id": BATCH,
                "transaction_status": item_status,
                "payout_item": {"sender_item_id": payout.provider_request_id},
            },
        },
        signature_valid=True,
    )
    handle_webhook_event(log.pk)
    payout.refresh_from_db()


def _batch_event(payout, batch_status, item_status=None):
    log = PayoutWebhookLog.objects.create(
        provider_type="paypal",
        event_type=f"PAYMENT.PAYOUTSBATCH.{batch_status}",
        payload={
            "event_type": f"PAYMENT.PAYOUTSBATCH.{batch_status}",
            "resource": {"batch_header": {"payout_batch_id": BATCH, "batch_status": batch_status}},
        },
        signature_valid=True,
    )
    with _paypal_answers(_batch(item_status, batch_status)):
        handle_webhook_event(log.pk)
    payout.refresh_from_db()


def _report(payout, item_status, how):
    if how == "sync":
        _sync(payout, item_status)
    else:
        _item_event(payout, item_status)


def _commission_statuses(payout):
    return set(payout.commissions.values_list("status", flat=True))


HOW = ["sync", "item event"]


@pytest.mark.parametrize("how", HOW)
def test_an_item_paid_completes_the_payout_and_pays_its_commissions(payout, how):
    _report(payout, "SUCCESS", how)

    assert (payout.status, payout.held_for_review) == ("completed", False)
    assert _commission_statuses(payout) == {"paid"}


@pytest.mark.parametrize("how", HOW)
@pytest.mark.parametrize("item_status", STILL_WITH_PAYPAL)
def test_money_still_with_paypal_keeps_the_payout_processing(affiliate, payout, item_status, how):
    _report(payout, item_status, how)

    assert (payout.status, payout.held_for_review) == ("processing", False)
    assert payout.commissions.count() == 3
    assert _commission_statuses(payout) == {"approved"}
    assert available_for_payout(affiliate) == Decimal("0.00")


@pytest.mark.parametrize("how", HOW)
@pytest.mark.parametrize("item_status", NOTHING_RECEIVED)
def test_an_item_that_never_reached_the_affiliate_fails_the_payout(
    affiliate, payout, item_status, how
):
    _report(payout, item_status, how)

    assert (payout.status, payout.held_for_review) == ("failed", False)
    assert payout.commissions.count() == 0
    assert available_for_payout(affiliate) == Decimal("60.00")


@pytest.mark.parametrize("how", HOW)
@pytest.mark.parametrize("item_status", TAKEN_BACK)
def test_money_taken_back_after_payment_holds_the_completed_payout(
    affiliate, payout, item_status, how
):
    _report(payout, "SUCCESS", how)

    _report(payout, item_status, how)

    assert (payout.status, payout.held_for_review) == ("completed", True)
    assert _commission_statuses(payout) == {"paid"}
    assert "refunded, reversed or returned" in payout.internal_notes
    assert available_for_payout(affiliate) == Decimal("0.00")


@pytest.mark.parametrize("how", HOW)
@pytest.mark.parametrize("item_status", TAKEN_BACK)
def test_money_taken_back_before_completion_holds_the_payout(affiliate, payout, item_status, how):
    _report(payout, item_status, how)

    assert (payout.status, payout.held_for_review) == ("processing", True)
    assert payout.commissions.count() == 3
    assert available_for_payout(affiliate) == Decimal("0.00")


@pytest.mark.parametrize("item_status", NOTHING_RECEIVED)
def test_a_completed_payout_reported_unpaid_is_held_not_failed(affiliate, payout, item_status):
    _sync(payout, "SUCCESS")

    _item_event(payout, item_status)

    assert (payout.status, payout.held_for_review) == ("completed", True)
    assert _commission_statuses(payout) == {"paid"}


def test_a_processed_batch_with_its_item_unclaimed_is_not_completed(payout):
    _batch_event(payout, "SUCCESS", item_status="UNCLAIMED")

    assert (payout.status, payout.held_for_review) == ("processing", False)
    assert _commission_statuses(payout) == {"approved"}


def test_a_processed_batch_event_completes_the_payout_when_its_item_is_paid(payout):
    _batch_event(payout, "SUCCESS", item_status="SUCCESS")

    assert payout.status == "completed"
    assert _commission_statuses(payout) == {"paid"}


def test_a_denied_batch_fails_the_payout(affiliate, payout):
    _batch_event(payout, "DENIED")

    assert payout.status == "failed"
    assert available_for_payout(affiliate) == Decimal("60.00")


def test_an_item_event_finds_a_payout_batched_before_it_had_a_request_id(payout):
    Payout.objects.filter(pk=payout.pk).update(
        provider_request_id="", reference=f"SPWIG-PAYOUT-{payout.pk}"
    )
    log = PayoutWebhookLog.objects.create(
        provider_type="paypal",
        event_type="PAYMENT.PAYOUTS-ITEM.SUCCEEDED",
        payload={
            "event_type": "PAYMENT.PAYOUTS-ITEM.SUCCEEDED",
            "resource": {
                "payout_batch_id": "OTHER-BATCH",
                "transaction_status": "SUCCESS",
                "payout_item": {"sender_item_id": f"SPWIG-PAYOUT-{payout.pk}"},
            },
        },
        signature_valid=True,
    )

    handle_webhook_event(log.pk)

    payout.refresh_from_db()
    assert payout.status == "completed"


def test_the_hourly_sync_leaves_held_payouts_to_staff(payout, no_background_work):
    from datetime import timedelta

    from django.utils import timezone

    from payout_providers.tasks import sync_pending_payout_statuses

    Payout.objects.filter(pk=payout.pk).update(
        processed_at=timezone.now() - timedelta(hours=1), held_for_review=True
    )

    assert sync_pending_payout_statuses()["queued"] == 0
