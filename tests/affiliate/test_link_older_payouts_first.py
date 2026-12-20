"""Linking the commissions a payout paid reconciles the affiliate's older payouts first."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from affiliate.models import Payout
from affiliate.services.payouts import link_commissions_payout_paid
from tests.affiliate.support import add_commission, ids

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


def _completed_payout_listing_nothing(affiliate, amount, days_ago):
    return Payout.objects.create(
        affiliate=affiliate,
        amount=Decimal(amount),
        method="paypal",
        status="completed",
        created_at=timezone.now() - timedelta(days=days_ago),
    )


def test_linking_a_newer_payout_leaves_the_oldest_commission_to_the_older_payout(
    affiliate, program
):
    oldest = add_commission(affiliate, program, "25.00", days_ago=40)
    next_oldest = add_commission(affiliate, program, "25.00", days_ago=35)
    older_payout = _completed_payout_listing_nothing(affiliate, "25.00", days_ago=30)
    newer_payout = _completed_payout_listing_nothing(affiliate, "25.00", days_ago=20)

    link_commissions_payout_paid(newer_payout, by="staff")

    assert ids(newer_payout.commissions.all()) == {next_oldest.pk}
    assert ids(older_payout.commissions.all()) == {oldest.pk}
