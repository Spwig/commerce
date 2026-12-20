"""A reversal staff have resolved does not hold the payout again.

PayPal keeps reporting a payout whose money was taken back as REVERSED (or
REFUNDED), however often it is asked: the hourly status sync asks about failed
payouts for weeks, and webhook events can arrive again. Once staff have
resolved the hold, either way, the same report changes nothing: it must not hold
the payout again, nor hold its amount back from the affiliate's balance a
second time. A different report still holds it.
"""

from decimal import Decimal
from unittest.mock import patch

import pytest

from affiliate.models import Payout
from affiliate.services.payouts import (
    available_for_payout,
    request_payout,
    resolve_completed_review,
)
from payout_providers.models import PayoutProviderAccount, PayoutWebhookLog
from payout_providers.providers.paypal import PayPalPayoutProvider
from payout_providers.tasks import handle_webhook_event, sync_payout_status
from tests.affiliate.support import add_commission

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]

BATCH = "BATCH8PAYPAL"
HOW = ["sync", "item event"]
TAKEN_BACK = ["REVERSED", "REFUNDED"]


@pytest.fixture
def payout(affiliate, program):
    """60.00 in two commissions, sent to PayPal as batch BATCH."""
    account = PayoutProviderAccount(
        name="PayPal", provider_type="paypal", is_active=True, is_default=True
    )
    account.credentials = {"client_id": "id", "client_secret": "secret"}
    account.save()
    add_commission(affiliate, program, "40.00", days_ago=20)
    add_commission(affiliate, program, "20.00", days_ago=10)
    payout = request_payout(affiliate, method="paypal")
    Payout.objects.filter(pk=payout.pk).update(
        status="processing",
        provider_account=account,
        provider_reference=BATCH,
        provider_request_id=f"SPWIG-PAYOUT-{payout.pk}-abc123",
    )
    payout.refresh_from_db()
    return payout


def _report(payout, item_status, how):
    """PayPal reports the payout's item as ``item_status``, by the hourly sync or a webhook."""
    if how == "sync":

        def answer(self, method, endpoint, data=None, params=None):
            assert (method, endpoint) == ("GET", f"/v1/payments/payouts/{BATCH}")
            header = {"payout_batch_id": BATCH, "batch_status": "SUCCESS"}
            items = [{"transaction_status": item_status}]
            return {"status_code": 200, "data": {"batch_header": header, "items": items}}

        with patch.object(PayPalPayoutProvider, "_make_request", answer):
            sync_payout_status.apply(args=[payout.pk]).get()
    else:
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


def _paid_then_taken_back(payout, item_status, how):
    _report(payout, "SUCCESS", how)
    _report(payout, item_status, how)
    assert (payout.status, payout.held_for_review) == ("completed", True)


@pytest.mark.parametrize("how", HOW)
@pytest.mark.parametrize("item_status", TAKEN_BACK)
def test_a_payout_whose_money_staff_confirmed_came_back_is_not_held_again_by_the_same_report(
    affiliate, payout, item_status, how
):
    _paid_then_taken_back(payout, item_status, how)
    assert resolve_completed_review(payout, money_returned=True, by="staff")
    assert available_for_payout(affiliate) == Decimal("60.00")

    _report(payout, item_status, how)
    _report(payout, item_status, how)

    assert (payout.status, payout.held_for_review) == ("failed", False)
    assert payout.commissions.count() == 0
    assert available_for_payout(affiliate) == Decimal("60.00")


@pytest.mark.parametrize("how", HOW)
@pytest.mark.parametrize("item_status", TAKEN_BACK)
def test_a_payout_staff_confirmed_was_paid_is_not_held_again_by_the_same_report(
    affiliate, payout, item_status, how
):
    _paid_then_taken_back(payout, item_status, how)
    assert resolve_completed_review(payout, money_returned=False, by="staff")

    _report(payout, item_status, how)

    assert (payout.status, payout.held_for_review) == ("completed", False)
    assert set(payout.commissions.values_list("status", flat=True)) == {"paid"}
    assert available_for_payout(affiliate) == Decimal("0.00")


def test_a_different_report_after_staff_resolved_one_still_holds_the_payout(affiliate, payout):
    _paid_then_taken_back(payout, "REVERSED", "item event")
    assert resolve_completed_review(payout, money_returned=False, by="staff")

    # Reported unpaid now: not what staff resolved
    _report(payout, "FAILED", "item event")

    assert (payout.status, payout.held_for_review) == ("completed", True)


def test_a_payout_never_resolved_by_staff_is_held_by_a_reversal(affiliate, payout):
    _report(payout, "SUCCESS", "sync")

    _report(payout, "REVERSED", "sync")
    _report(payout, "REVERSED", "sync")

    assert (payout.status, payout.held_for_review) == ("completed", True)
    assert payout.reported_taken_back == "reversed"
    assert payout.resolved_report == ""
