"""Repairing payouts completed before payouts were linked to their commissions.

Such a payout recorded only an amount, so the commissions it paid stayed
"approved". ``manage.py allocate_payout_commissions`` links each completed
payout that lists no commissions to the affiliate's approved commissions it most
likely paid: those approved by the time the payout was requested, whole
commissions only, oldest first, oldest payout first. It marks them paid and
notes every change. A part of a payout that no whole commission matches is
flagged for staff to review. Without --apply it only reports.
"""

from datetime import timedelta
from decimal import Decimal
from io import StringIO

import pytest
from django.core.management import call_command
from django.utils import timezone

from affiliate.models import Commission, Payout
from affiliate.services.payouts import available_for_payout
from tests.affiliate.support import add_commission, ids, make_affiliate

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


def _allocate(*args):
    out = StringIO()
    call_command("allocate_payout_commissions", *args, stdout=out)
    return out.getvalue()


def _completed_payout(affiliate, amount, *, days_ago):
    """A payout completed before commissions were linked: an amount and nothing else."""
    return Payout.objects.create(
        affiliate=affiliate,
        amount=Decimal(amount),
        method="paypal",
        status="completed",
        created_at=timezone.now() - timedelta(days=days_ago),
        completed_at=timezone.now() - timedelta(days=days_ago - 1),
    )


@pytest.fixture
def history(affiliate, program):
    """Four approved commissions, and two completed payouts that list none.

    The first payout, 50.00 twenty days ago, was for the 30.00 and the 20.00.
    The second, 15.00 ten days ago, was for the 10.00 and 5.00 that no
    commission accounts for. The 40.00 was approved after both payouts.
    """
    commissions = {
        "30": add_commission(affiliate, program, "30.00", days_ago=30),
        "20": add_commission(affiliate, program, "20.00", days_ago=28),
        "10": add_commission(affiliate, program, "10.00", days_ago=27),
        "40": add_commission(affiliate, program, "40.00", days_ago=26),
    }
    Commission.objects.filter(pk=commissions["40"].pk).update(
        approved_at=timezone.now() - timedelta(days=5)
    )
    payouts = {
        "first": _completed_payout(affiliate, "50.00", days_ago=20),
        "second": _completed_payout(affiliate, "15.00", days_ago=10),
    }
    return commissions, payouts


def _state():
    return (
        sorted(Commission.objects.values_list("pk", "status", "paid_at", "notes")),
        sorted(Payout.objects.values_list("pk", "status", "amount", "internal_notes")),
        sorted(Payout.commissions.through.objects.values_list("payout_id", "commission_id")),
    )


def test_unlinked_completed_payouts_are_already_held_back_from_what_can_be_asked_for(
    affiliate, history
):
    # 100.00 approved, 65.00 of it paid by the two payouts
    assert available_for_payout(affiliate) == Decimal("35.00")


def test_a_dry_run_reports_what_it_would_link_and_changes_nothing(affiliate, history):
    commissions, payouts = history
    before = _state()

    out = _allocate()

    assert _state() == before
    first, second = payouts["first"], payouts["second"]
    c = commissions
    assert f"Payout #{first.pk} of 50.00" in out
    assert f"would link commissions #{c['30'].pk}, #{c['20'].pk} (50.00)" in out
    assert f"Payout #{second.pk} of 15.00" in out
    assert f"would link commissions #{c['10'].pk} (10.00)" in out
    assert "5.00 is not matched by whole commissions" in out
    assert "Would link 3 commission(s), 60.00 in all" in out
    assert "Dry run: nothing was changed" in out


def test_apply_links_whole_commissions_oldest_first_and_marks_them_paid(affiliate, history):
    commissions, payouts = history
    c = commissions

    out = _allocate("--apply")

    first, second = payouts["first"], payouts["second"]
    first.refresh_from_db()
    second.refresh_from_db()
    assert ids(first.commissions.all()) == {c["30"].pk, c["20"].pk}
    assert ids(second.commissions.all()) == {c["10"].pk}
    statuses = dict(Commission.objects.values_list("pk", "status"))
    assert statuses == {
        c["30"].pk: "paid",
        c["20"].pk: "paid",
        c["10"].pk: "paid",
        c["40"].pk: "approved",
    }
    assert all(
        commission.paid_at is not None for commission in Commission.objects.filter(status="paid")
    )
    # The payouts themselves are as they were
    assert [(p.status, p.amount) for p in (first, second)] == [
        ("completed", Decimal("50.00")),
        ("completed", Decimal("15.00")),
    ]
    assert f"linked commissions #{c['30'].pk}, #{c['20'].pk} (50.00)" in out
    assert "Linked 3 commission(s), 60.00 in all, and marked them paid" in out
    # Still 35.00: the commissions now say what the payouts already held back
    assert available_for_payout(affiliate) == Decimal("35.00")


def test_every_change_is_noted_on_the_payout_and_its_commissions(affiliate, history):
    commissions, payouts = history

    _allocate("--apply")

    first = Payout.objects.get(pk=payouts["first"].pk)
    assert "allocate_payout_commissions: linked commissions" in first.internal_notes
    for key in ("30", "20"):
        notes = Commission.objects.get(pk=commissions[key].pk).notes
        assert f"Linked to payout #{first.pk} by allocate_payout_commissions." in notes
    # The note the affiliate sees is untouched
    assert first.notes == ""


def test_a_part_no_whole_commission_matches_is_flagged_for_review(affiliate, history):
    commissions, payouts = history

    out = _allocate("--apply")

    second = Payout.objects.get(pk=payouts["second"].pk)
    assert "5.00 is not matched by whole commissions: review this payout" in out
    assert "5.00 of this payout is not matched by whole commissions: please review" in (
        second.internal_notes
    )
    assert "1 with a part left over (5.00 in all)" in out


def test_commissions_approved_after_a_payout_are_not_linked_to_it(affiliate, program):
    late = add_commission(affiliate, program, "40.00", days_ago=30)
    Commission.objects.filter(pk=late.pk).update(approved_at=timezone.now() - timedelta(days=1))
    payout = _completed_payout(affiliate, "40.00", days_ago=10)

    out = _allocate("--apply")

    assert payout.commissions.count() == 0
    assert Commission.objects.get(pk=late.pk).status == "approved"
    assert "no commission found for it" in out


def test_a_second_run_finds_nothing_left_to_link(affiliate, history):
    _allocate("--apply")
    after_first = _state()

    dry = _allocate()
    applied = _allocate("--apply")

    assert "No completed payouts without commissions." in dry
    assert "No completed payouts without commissions." in applied
    assert "Would link 0 commission(s)" in dry
    assert _state() == after_first


def test_payouts_not_yet_completed_are_left_alone(affiliate, program, history):
    commissions, payouts = history
    waiting = Payout.objects.create(affiliate=affiliate, amount=Decimal("40.00"), method="paypal")

    out = _allocate("--apply")

    assert waiting.commissions.count() == 0
    assert Commission.objects.get(pk=commissions["40"].pk).status == "approved"
    assert "1 pending or processing payout(s) list no commissions" in out


def test_only_the_named_affiliates_payouts_are_linked(affiliate, program, history):
    other = make_affiliate("other-partner", program)
    theirs = add_commission(other, program, "12.00", days_ago=30)
    their_payout = _completed_payout(other, "12.00", days_ago=20)

    _allocate("--apply", "--affiliate-id", str(other.pk))

    assert ids(their_payout.commissions.all()) == {theirs.pk}
    commissions, payouts = history
    assert payouts["first"].commissions.count() == 0
    assert Commission.objects.get(pk=commissions["30"].pk).status == "approved"
