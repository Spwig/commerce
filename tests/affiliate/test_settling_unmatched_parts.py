"""Settling a payout's unmatched part never makes a commission it paid requestable again.

The part of a payout that no whole commission accounts for is held back from
what the affiliate can request, until staff settle it. Settling is for a
completed payout only, one that is not held, and only once no approved
commission it may have paid is left: settling would make that commission
requestable, and it would be paid twice. Staff link those commissions first
(and take out any it did not pay), then settle.
"""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from affiliate.models import Payout
from affiliate.services.payouts import (
    available_for_payout,
    link_commissions_payout_paid,
    settle_payout_remainder,
    unlink_commission_from_payout,
)
from tests.affiliate.support import add_commission, admin_messages, browser, ids, run_admin_action

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


def _payout_listing_nothing(affiliate, amount, status, *, days_ago=20):
    """A payout from before 1.9.2: an amount, and no commissions listed."""
    return Payout.objects.create(
        affiliate=affiliate,
        amount=Decimal(amount),
        method="paypal",
        status=status,
        created_at=timezone.now() - timedelta(days=days_ago),
    )


@pytest.mark.parametrize("status", ["pending", "processing"])
def test_the_unmatched_part_of_a_payout_still_being_paid_is_never_settled(
    owner, affiliate, program, status
):
    add_commission(affiliate, program, "30.00", days_ago=30)
    add_commission(affiliate, program, "20.00", days_ago=25)
    payout = _payout_listing_nothing(affiliate, "50.00", status)

    response = run_admin_action(browser(owner), "payout", "settle_unmatched_part", [payout])

    payout.refresh_from_db()
    assert payout.remainder_settled is False
    assert settle_payout_remainder(payout, by="staff") is None
    # What it is paying stays held back: the same commissions cannot be asked for again
    assert available_for_payout(affiliate) == Decimal("0.00")
    assert any(f"Payout #{payout.pk} not settled" in m for m in admin_messages(response))


def test_the_unmatched_part_of_a_held_payout_is_never_settled(affiliate, program):
    add_commission(affiliate, program, "40.00", days_ago=5)
    payout = _payout_listing_nothing(affiliate, "25.00", "completed")
    Payout.objects.filter(pk=payout.pk).update(held_for_review=True)

    assert settle_payout_remainder(payout, by="staff") is None

    payout.refresh_from_db()
    assert payout.remainder_settled is False


@pytest.fixture
def may_have_paid(affiliate, program):
    """A completed payout of 25.00 listing nothing, and a 25.00 commission approved before it."""
    commission = add_commission(affiliate, program, "25.00", days_ago=30)
    payout = _payout_listing_nothing(affiliate, "25.00", "completed")
    return payout, commission


def test_a_payout_that_may_have_paid_an_approved_commission_is_not_settled(
    owner, affiliate, may_have_paid
):
    payout, commission = may_have_paid

    response = run_admin_action(browser(owner), "payout", "settle_unmatched_part", [payout])

    payout.refresh_from_db()
    assert payout.remainder_settled is False
    assert available_for_payout(affiliate) == Decimal("0.00")
    [warning] = [m for m in admin_messages(response) if "not settled" in m]
    assert f"#{commission.pk}" in warning


def test_staff_link_the_commissions_a_payout_most_likely_paid_and_they_are_paid(
    owner, affiliate, may_have_paid
):
    payout, commission = may_have_paid

    run_admin_action(browser(owner), "payout", "link_commissions_it_paid", [payout])

    payout.refresh_from_db()
    commission.refresh_from_db()
    assert ids(payout.commissions.all()) == {commission.pk}
    assert commission.status == "paid"
    assert available_for_payout(affiliate) == Decimal("0.00")
    # Nothing is left unmatched to settle
    assert settle_payout_remainder(payout, by="staff") is None


def test_staff_who_find_a_payout_did_not_pay_a_commission_take_it_out_and_then_settle(
    affiliate, may_have_paid
):
    payout, commission = may_have_paid
    link_commissions_payout_paid(payout, by="staff")

    unlink_commission_from_payout(commission, by="staff")

    assert settle_payout_remainder(payout, by="staff") == Decimal("25.00")
    commission.refresh_from_db()
    assert commission.status == "approved"
    assert available_for_payout(affiliate) == Decimal("25.00")


def test_a_commission_approved_after_a_payout_does_not_stop_it_being_settled(affiliate, program):
    add_commission(affiliate, program, "40.00", days_ago=5)
    payout = _payout_listing_nothing(affiliate, "25.00", "completed")

    assert settle_payout_remainder(payout, by="staff") == Decimal("25.00")

    assert available_for_payout(affiliate) == Decimal("40.00")


def test_a_new_payout_does_not_take_the_commissions_an_unfinished_old_payout_is_paying(
    affiliate, program
):
    from affiliate.services.payouts import create_payout

    paying = add_commission(affiliate, program, "25.00", days_ago=30)
    spare = add_commission(affiliate, program, "40.00", days_ago=5)
    old = _payout_listing_nothing(affiliate, "25.00", "processing")

    new = create_payout(affiliate, method="paypal")

    assert ids(old.commissions.all()) == {paying.pk}
    assert ids(new.commissions.all()) == {spare.pk}


def test_staff_put_a_commission_back_in_the_payout_it_was_taken_out_of(
    owner, affiliate, may_have_paid
):
    payout, commission = may_have_paid
    link_commissions_payout_paid(payout, by="staff")
    unlink_commission_from_payout(commission, by="staff")

    run_admin_action(browser(owner), "commission", "link_to_payout", [commission])

    payout.refresh_from_db()
    commission.refresh_from_db()
    assert ids(payout.commissions.all()) == {commission.pk}
    assert commission.status == "paid"
    assert commission.pk not in payout.unlinked_commission_ids
    assert available_for_payout(affiliate) == Decimal("0.00")


def test_a_commission_that_was_never_taken_out_is_not_put_back(affiliate, may_have_paid):
    from affiliate.services.payouts import link_commission_to_payout

    _, commission = may_have_paid

    assert link_commission_to_payout(commission, by="staff") is None
