"""Resolving holds, cancels that fail, staff notes, and deleting provider accounts.

A completed payout is resolved only if it is held for a recorded reason (money
reported taken back). A provider that cannot cancel a payout because it is paid
or being paid keeps its commissions from being given back. Staff notes on a
commission are not shown to affiliates. A provider account with payouts or
webhook records cannot be deleted.
"""

from unittest.mock import patch

import pytest
from django.db.models import ProtectedError
from django.urls import reverse

from affiliate.models import Payout
from affiliate.services.payouts import request_payout, resolve_completed_review
from payout_providers.models import PayoutWebhookLog
from payout_providers.providers.base import PayoutResult, PayoutStatus
from payout_providers.providers.paypal import PayPalPayoutProvider
from tests.affiliate.support import add_commission, api_client, browser, run_admin_action

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


def test_a_completed_payout_held_with_no_recorded_reason_is_not_resolved(affiliate, program):
    add_commission(affiliate, program, "10.00", days_ago=10)
    payout = request_payout(affiliate, method="paypal")
    Payout.objects.filter(pk=payout.pk).update(
        status="completed", held_for_review=True, reported_taken_back=""
    )

    assert resolve_completed_review(payout, money_returned=True, by="staff") is False

    payout.refresh_from_db()
    assert (payout.status, payout.held_for_review) == ("completed", True)


@pytest.mark.parametrize("provider_status", [PayoutStatus.COMPLETED, PayoutStatus.PROCESSING])
def test_a_payout_the_provider_could_not_cancel_because_it_is_being_paid_is_not_cancelled(
    owner, affiliate, program, paypal_account, provider_status
):
    add_commission(affiliate, program, "10.00", days_ago=10)
    payout = request_payout(affiliate, method="paypal")
    Payout.objects.filter(pk=payout.pk).update(
        status="processing",
        provider_account=paypal_account,
        provider_reference="B1",
        held_for_review=True,
    )
    refused = PayoutResult(success=False, status=provider_status, message="already paid")

    with patch.object(PayPalPayoutProvider, "cancel_payout", return_value=refused):
        run_admin_action(browser(owner), "payout", "cancel_payouts", [payout])

    payout.refresh_from_db()
    assert payout.status == "processing"
    # Its commissions were not given back
    assert payout.commissions.count() == 1


def test_staff_notes_on_a_commission_are_not_shown_to_the_affiliate(affiliate, program):
    commission = add_commission(affiliate, program, "10.00", days_ago=10)
    commission.notes = "staff took it out of payout 3"
    commission.save()
    url = reverse("affiliate_api:commission-detail", args=[commission.pk])

    response = api_client(affiliate.user).get(url)

    assert response.status_code == 200
    assert "notes" not in response.json()


def test_a_provider_account_with_payouts_or_webhook_records_cannot_be_deleted(
    affiliate, program, paypal_account
):
    add_commission(affiliate, program, "10.00", days_ago=10)
    payout = request_payout(affiliate, method="paypal")
    Payout.objects.filter(pk=payout.pk).update(provider_account=paypal_account)
    with pytest.raises(ProtectedError):
        paypal_account.delete()

    Payout.objects.filter(pk=payout.pk).update(provider_account=None)
    PayoutWebhookLog.objects.create(
        provider_type="paypal", provider_account=paypal_account, event_type="x", payload={}
    )
    with pytest.raises(ProtectedError):
        paypal_account.delete()
