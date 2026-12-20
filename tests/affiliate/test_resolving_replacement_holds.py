"""A replacement payout held because the payout it replaced was reported paid can be resolved."""

import pytest

from affiliate.models import Commission, Payout
from affiliate.services.payouts import request_payout, resolve_completed_review
from tests.affiliate.support import add_commission

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


def test_a_completed_replacement_held_with_no_reported_reversal_is_confirmed_paid(
    affiliate, program
):
    commission = add_commission(affiliate, program, "10.00", days_ago=10)
    payout = request_payout(affiliate, method="paypal")
    Payout.objects.filter(pk=payout.pk).update(
        status="completed", held_for_review=True, reported_taken_back=""
    )

    Commission.objects.filter(pk=commission.pk).update(status="paid")

    assert resolve_completed_review(payout, money_returned=False, by="staff") is True

    payout.refresh_from_db()
    commission.refresh_from_db()
    assert (payout.status, payout.held_for_review) == ("completed", False)
    assert commission.status == "paid"
    assert "staff confirmed it was paid" in payout.internal_notes


def test_money_is_not_confirmed_returned_for_a_hold_with_no_reported_reversal(affiliate, program):
    add_commission(affiliate, program, "10.00", days_ago=10)
    payout = request_payout(affiliate, method="paypal")
    Payout.objects.filter(pk=payout.pk).update(
        status="completed", held_for_review=True, reported_taken_back=""
    )

    assert resolve_completed_review(payout, money_returned=True, by="staff") is False
