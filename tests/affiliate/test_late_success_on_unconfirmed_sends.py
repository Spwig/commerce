"""A payout sent but never confirmed is still found if the provider paid it after all.

A send that timed out may have reached the provider, which then paid it. Such a
payout has only the reference it was sent under. If staff or a timeout then
failed or cancelled it, the hourly check still looks it up by that reference for
45 days; cancelling it asks the provider first; and an Airwallex event that
carries that reference as its request id is matched to it.
"""

from datetime import timedelta
from unittest.mock import patch

import pytest
from django.utils import timezone

from affiliate.models import Payout
from affiliate.services.payouts import request_payout
from payout_providers import tasks
from payout_providers.models import PayoutWebhookLog
from payout_providers.providers.airwallex import AirwallexPayoutProvider
from payout_providers.providers.base import PayoutResult, PayoutStatus
from payout_providers.providers.paypal import PayPalPayoutProvider
from tests.affiliate.support import add_commission

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


@pytest.fixture
def sent_unconfirmed(affiliate, program, paypal_account):
    add_commission(affiliate, program, "10.00", days_ago=40)
    payout = request_payout(affiliate, method="paypal")
    Payout.objects.filter(pk=payout.pk).update(
        status="failed",
        provider_account=paypal_account,
        provider_request_id=f"SPWIG-PAYOUT-{payout.pk}-a1b2c3",
        processed_at=timezone.now() - timedelta(days=3),
    )
    payout.refresh_from_db()
    return payout


def test_the_hourly_check_asks_about_a_failed_payout_that_has_only_a_request_id(sent_unconfirmed):
    with patch.object(tasks.sync_payout_status, "delay") as delay:
        tasks.sync_pending_payout_statuses()

    assert {c.args[0] for c in delay.call_args_list} == {sent_unconfirmed.pk}


def test_a_failed_payout_the_provider_paid_after_all_is_held_for_staff(sent_unconfirmed):
    found = PayoutResult(success=True, provider_reference="B-9", status=PayoutStatus.COMPLETED)

    with patch.object(PayPalPayoutProvider, "find_payout", return_value=found):
        tasks.sync_payout_status.apply(args=[sent_unconfirmed.pk]).get()

    sent_unconfirmed.refresh_from_db()
    assert sent_unconfirmed.provider_reference == "B-9"
    assert sent_unconfirmed.held_for_review is True


def test_a_failed_payout_the_provider_has_no_record_of_is_left_as_it_is(sent_unconfirmed):
    with patch.object(
        PayPalPayoutProvider, "find_payout", return_value=PayoutResult(success=False)
    ):
        tasks.sync_payout_status.apply(args=[sent_unconfirmed.pk]).get()

    sent_unconfirmed.refresh_from_db()
    assert (sent_unconfirmed.status, sent_unconfirmed.held_for_review) == ("failed", False)


def test_cancelling_asks_the_provider_to_find_the_payout_first(sent_unconfirmed):
    Payout.objects.filter(pk=sent_unconfirmed.pk).update(status="processing")
    sent_unconfirmed.refresh_from_db()
    found = PayoutResult(success=True, provider_reference="B-9", status=PayoutStatus.PENDING)
    cancelled = PayoutResult(success=True, status=PayoutStatus.CANCELLED, message="done")

    with (
        patch.object(PayPalPayoutProvider, "find_payout", return_value=found) as find,
        patch.object(PayPalPayoutProvider, "cancel_payout", return_value=cancelled) as cancel,
    ):
        answer = tasks.try_provider_cancel(sent_unconfirmed)

    find.assert_called_once()
    cancel.assert_called_once_with("B-9")
    assert answer.startswith("cancelled")


def test_cancelling_a_payout_the_provider_cannot_confirm_is_left_to_staff(sent_unconfirmed):
    with (
        patch.object(PayPalPayoutProvider, "find_payout", return_value=PayoutResult(success=False)),
        patch.object(PayPalPayoutProvider, "cancel_payout") as cancel,
    ):
        answer = tasks.try_provider_cancel(sent_unconfirmed)

    cancel.assert_not_called()
    assert answer.startswith("not cancelled")
    assert "not cancelled" in sent_unconfirmed.internal_notes


def test_an_airwallex_event_is_matched_to_a_payout_by_its_request_id(
    affiliate, program, airwallex_account
):
    add_commission(affiliate, program, "10.00", days_ago=40)
    payout = request_payout(affiliate, method="paypal")
    Payout.objects.filter(pk=payout.pk).update(
        status="processing",
        provider_account=airwallex_account,
        provider_request_id="SPWIG-PAYOUT-X-a1b2c3",
        processed_at=timezone.now() - timedelta(hours=1),
    )
    body = {
        "name": "transfer.completed",
        "data": {"id": "T-1", "request_id": "SPWIG-PAYOUT-X-a1b2c3", "status": "PAID"},
    }
    log = PayoutWebhookLog.objects.create(
        provider_type="airwallex",
        provider_account=airwallex_account,
        event_type="transfer.completed",
        payload=body,
        signature_valid=True,
    )
    assert (
        AirwallexPayoutProvider.handle_webhook(AirwallexPayoutProvider({}), body)[
            "request_reference"
        ]
        == "SPWIG-PAYOUT-X-a1b2c3"
    )

    tasks.handle_webhook_event(log.pk)

    payout.refresh_from_db()
    assert payout.provider_reference == "T-1"
