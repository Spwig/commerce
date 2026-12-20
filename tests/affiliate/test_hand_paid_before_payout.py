"""A commission marked paid by hand before a payout was requested is never matched to it.

Before 1.9.2, staff could mark commissions paid with no payout; that action
stamped the time it was used as the commission's paid date. An old payout that
lists nothing is matched first to commissions marked paid that way, as it most
likely paid them; but one marked paid before the payout was even requested was
paid by something else. Matching it would leave the commission the payout
really paid looking unpaid, and it would be paid a second time.

H was marked paid by hand 35 days ago. L, a payout listing nothing, was
requested 20 days ago for A, approved 30 days ago, of the same amount.
"""

from datetime import timedelta
from decimal import Decimal
from importlib import import_module

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone

from affiliate.models import Commission, Payout
from affiliate.services.payouts import available_for_payout, reconcile_payout
from tests.affiliate.support import add_commission, ids

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


def _days_ago(days):
    return timezone.now() - timedelta(days=days)


@pytest.fixture
def earlier_hand_paid(affiliate, program):
    """H, marked paid by hand 35 days ago; A, approved 30 days ago and never paid."""
    hand_paid = add_commission(affiliate, program, "25.00", days_ago=40)
    Commission.objects.filter(pk=hand_paid.pk).update(status="paid", paid_at=_days_ago(35))
    approved = add_commission(affiliate, program, "25.00", days_ago=30)
    return hand_paid, approved


def _payout(affiliate, status):
    return Payout.objects.create(
        affiliate=affiliate,
        amount=Decimal("25.00"),
        method="paypal",
        status=status,
        created_at=_days_ago(20),
    )


def _statuses(*commissions):
    return [Commission.objects.get(pk=c.pk).status for c in commissions]


def test_the_upgrade_never_matches_a_payout_to_a_commission_marked_paid_before_it(
    affiliate, earlier_hand_paid
):
    hand_paid, approved = earlier_hand_paid
    payout = _payout(affiliate, "completed")
    state = MigrationExecutor(connection).loader.project_state(
        ("affiliate", "0008_link_completed_payouts")
    )

    import_module("affiliate.migrations.0008_link_completed_payouts").link_completed_payouts(
        state.apps, None
    )

    assert ids(payout.commissions.all()) == {approved.pk}
    assert _statuses(hand_paid, approved) == ["paid", "paid"]
    assert hand_paid.payouts.count() == 0
    assert available_for_payout(affiliate) == Decimal("0.00")


def test_completing_a_payout_listing_nothing_never_takes_a_commission_marked_paid_before_it(
    affiliate, earlier_hand_paid
):
    hand_paid, approved = earlier_hand_paid
    payout = _payout(affiliate, "processing")

    assert payout.mark_as_completed()

    assert ids(payout.commissions.all()) == {approved.pk}
    assert _statuses(hand_paid, approved) == ["paid", "paid"]
    assert available_for_payout(affiliate) == Decimal("0.00")


def test_a_waiting_payout_is_not_held_for_a_commission_marked_paid_before_it_was_requested(
    affiliate, earlier_hand_paid
):
    hand_paid, approved = earlier_hand_paid
    payout = _payout(affiliate, "pending")

    assert reconcile_payout(payout, source="Before sending") == Decimal("25.00")

    payout.refresh_from_db()
    assert payout.held_for_review is False
    assert ids(payout.commissions.all()) == {approved.pk}
    assert _statuses(hand_paid, approved) == ["paid", "approved"]


def test_a_commission_marked_paid_by_hand_after_a_payout_was_requested_is_still_matched_first(
    affiliate, program
):
    approved = add_commission(affiliate, program, "25.00", days_ago=40)
    hand_paid = add_commission(affiliate, program, "25.00", days_ago=30)
    Commission.objects.filter(pk=hand_paid.pk).update(status="paid", paid_at=_days_ago(10))
    payout = _payout(affiliate, "processing")

    assert payout.mark_as_completed()

    assert ids(payout.commissions.all()) == {hand_paid.pk}
    assert _statuses(approved) == ["approved"]
    assert available_for_payout(affiliate) == Decimal("25.00")
