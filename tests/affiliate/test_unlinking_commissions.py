"""Taking a commission out of a completed payout never lets it be paid twice.

Staff take a commission out of a completed payout it was linked to by mistake.
The part of the payout it covered is then held back from the affiliate's
balance until staff settle it. Three things must hold:

- a commission whose order was refunded or cancelled since is rejected, not
  approved again: it is owed nothing;
- the payout's unmatched part, if staff settled it before, is held back again
  with the commission's part, so the commission is not requestable at once;
- automatic allocation (completing or checking another payout, the
  allocate_payout_commissions command) never links it straight back to the
  payout and marks it paid.
"""

from decimal import Decimal
from io import StringIO

import pytest
from django.core.management import call_command

from affiliate.models import Commission, Payout
from affiliate.services.payouts import (
    allocate_payout_commissions,
    available_for_payout,
    plan_allocation,
    reconcile_payout,
    request_payout,
    settle_payout_remainder,
    unlink_commission_from_payout,
)
from tests.affiliate.support import add_commission, ids, refund_order

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


@pytest.fixture
def completed(affiliate, program):
    """A completed payout of 30.00 and 20.00, both paid."""
    earned = [
        add_commission(affiliate, program, "30.00", days_ago=30),
        add_commission(affiliate, program, "20.00", days_ago=20),
    ]
    payout = request_payout(affiliate, method="paypal")
    payout.mark_as_completed(by_staff=True)
    return payout, earned


# ---------------------------------------------------------------------------
# A refunded order's commission
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("how", ["refunded", "cancelled"])
def test_a_commission_whose_order_was_refunded_is_rejected_when_taken_out_of_its_payout(
    affiliate, completed, how
):
    payout, earned = completed
    order = earned[1].order
    if how == "refunded":
        refund_order(order)
    else:
        order.status = "cancelled"
        order.save()

    assert unlink_commission_from_payout(earned[1], by="staff") == payout

    earned[1].refresh_from_db()
    assert (earned[1].status, earned[1].paid_at) == ("rejected", None)
    assert ids(payout.commissions.all()) == {earned[0].pk}
    # Even once staff settle the payout's part it covered, it is never paid again
    settle_payout_remainder(payout, by="staff")
    assert available_for_payout(affiliate) == Decimal("0.00")


def test_a_commission_whose_order_stands_is_approved_again_when_taken_out_of_its_payout(
    affiliate, completed
):
    payout, earned = completed

    unlink_commission_from_payout(earned[1], by="staff")

    earned[1].refresh_from_db()
    assert (earned[1].status, earned[1].paid_at) == ("approved", None)
    assert available_for_payout(affiliate) == Decimal("0.00")
    settle_payout_remainder(payout, by="staff")
    assert available_for_payout(affiliate) == Decimal("20.00")


# ---------------------------------------------------------------------------
# A payout whose unmatched part staff settled before
# ---------------------------------------------------------------------------


@pytest.fixture
def settled(affiliate, program):
    """A completed payout of 60.00 for 30.00 and 20.00; staff settled the 10.00 left over."""
    earned = [
        add_commission(affiliate, program, "30.00", days_ago=30),
        add_commission(affiliate, program, "20.00", days_ago=20),
    ]
    payout = Payout.objects.create(
        affiliate=affiliate, amount=Decimal("60.00"), method="paypal", status="completed"
    )
    payout.commissions.add(*earned)
    Commission.objects.filter(pk__in=ids(earned)).update(status="paid")
    assert settle_payout_remainder(payout, by="staff") == Decimal("10.00")
    assert available_for_payout(affiliate) == Decimal("0.00")
    return payout, earned


def test_taking_a_commission_out_after_the_unmatched_part_was_settled_holds_it_back_again(
    affiliate, settled
):
    payout, earned = settled

    unlink_commission_from_payout(earned[1], by="staff")

    payout.refresh_from_db()
    assert payout.remainder_settled is False
    assert "held back again" in payout.internal_notes
    # The 20.00 is approved, but the payout's 30.00 not matched now is held back
    assert available_for_payout(affiliate) == Decimal("0.00")


def test_staff_settle_the_new_unmatched_part_and_only_then_the_commission_can_be_asked_for(
    affiliate, settled
):
    payout, earned = settled
    unlink_commission_from_payout(earned[1], by="staff")

    assert settle_payout_remainder(payout, by="staff") == Decimal("30.00")

    assert available_for_payout(affiliate) == Decimal("20.00")


# ---------------------------------------------------------------------------
# Automatic allocation leaves a commission staff took out where they put it
# ---------------------------------------------------------------------------


@pytest.fixture
def emptied(affiliate, program):
    """A completed payout of one 20.00 commission, which staff took out: it lists nothing now."""
    commission = add_commission(affiliate, program, "20.00", days_ago=20)
    payout = request_payout(affiliate, method="paypal")
    payout.mark_as_completed(by_staff=True)
    assert unlink_commission_from_payout(commission, by="staff") == payout
    payout.refresh_from_db()
    assert payout.commissions.count() == 0
    return payout, commission


def _not_linked_back(payout, commission):
    commission.refresh_from_db()
    assert payout.commissions.count() == 0
    assert (commission.status, commission.paid_at) == ("approved", None)
    assert commission.payouts.count() == 0


def test_taking_a_commission_out_is_recorded_on_its_payout(emptied):
    payout, commission = emptied

    assert payout.unlinked_commission_ids == [commission.pk]
    assert plan_allocation(payout).commissions == []


def test_allocating_commissions_never_links_a_commission_staff_took_out_back(emptied):
    payout, commission = emptied

    assert allocate_payout_commissions(payout, source="Test") is None

    _not_linked_back(payout, commission)


def test_the_allocate_command_leaves_a_payout_staff_took_commissions_out_of_to_staff(emptied):
    payout, commission = emptied
    out = StringIO()

    call_command("allocate_payout_commissions", "--apply", stdout=out)

    _not_linked_back(payout, commission)
    assert "1 completed payout(s) list no commissions because staff took them out" in (
        out.getvalue()
    )


def test_checking_a_later_payout_never_links_a_commission_staff_took_out_back(affiliate, emptied):
    payout, commission = emptied
    # A payout from before 1.9.2, listing nothing, checked before it is sent:
    # the older completed payouts that list nothing are matched first.
    later = Payout.objects.create(
        affiliate=affiliate, amount=Decimal("20.00"), method="paypal", status="pending"
    )

    reconcile_payout(later, source="Before sending")

    _not_linked_back(payout, commission)
    # The 20.00 the emptied payout paid is still held back: the later one gets nothing
    later.refresh_from_db()
    assert later.status == "cancelled"
    assert available_for_payout(affiliate) == Decimal("0.00")
