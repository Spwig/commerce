"""Commissions marked paid by hand, payouts no commission fully accounts for, and mislinked commissions.

Before payouts were linked to commissions, staff could mark commissions paid
with no payout. An old payout that lists nothing most likely paid those, so they
are matched to it first, keeping their status; a waiting payout that matches
them may have been paid outside Spwig, so it is held, not sent. Staff can settle
the part of a payout no commission accounts for (it is held back from the
affiliate until then), and take a commission out of a completed payout it was
linked to by mistake. Both are recorded in the admin history.

A waiting payout matching commissions marked paid by hand links nothing while it
is held: cancelling it leaves them paid, and completing it links them.
"""

from datetime import timedelta
from decimal import Decimal
from importlib import import_module

import pytest
from django.contrib.admin.models import LogEntry
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone

from affiliate.models import Commission, Payout
from affiliate.services.payouts import available_for_payout, request_payout
from tests.affiliate.providers import paypal_api, send
from tests.affiliate.support import (
    add_commission,
    admin_messages,
    ask_for_payout,
    browser,
    ids,
    run_admin_action,
)

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


def _unlinked_payout(affiliate, amount, status, *, days_ago):
    return Payout.objects.create(
        affiliate=affiliate,
        amount=Decimal(amount),
        method="paypal",
        status=status,
        created_at=timezone.now() - timedelta(days=days_ago),
    )


def _paid_by_hand(affiliate, program, amount, *, days_ago, paid_days_ago=5):
    """A commission the old "Mark selected commissions as paid" action marked paid, with no payout.

    That action stamped the time it was used: ``paid_days_ago`` days ago, after
    the payouts these tests make.
    """
    commission = add_commission(affiliate, program, amount, days_ago=days_ago)
    Commission.objects.filter(pk=commission.pk).update(
        status="paid", paid_at=timezone.now() - timedelta(days=paid_days_ago)
    )
    commission.refresh_from_db()
    return commission


def _run_upgrade_migration():
    state = MigrationExecutor(connection).loader.project_state(
        ("affiliate", "0008_link_completed_payouts")
    )
    import_module("affiliate.migrations.0008_link_completed_payouts").link_completed_payouts(
        state.apps, None
    )


@pytest.fixture
def paid_by_hand(affiliate, program):
    """30.00 and 20.00 marked paid by hand; 15.00 approved, older than both."""
    older = add_commission(affiliate, program, "15.00", days_ago=40)
    paid = [
        _paid_by_hand(affiliate, program, "30.00", days_ago=30),
        _paid_by_hand(affiliate, program, "20.00", days_ago=28),
    ]
    return older, paid


# ---------------------------------------------------------------------------
# The upgrade
# ---------------------------------------------------------------------------


def test_the_upgrade_matches_an_old_payout_to_commissions_marked_paid_by_hand_first(
    affiliate, paid_by_hand
):
    older, paid = paid_by_hand
    payout = _unlinked_payout(affiliate, "50.00", "completed", days_ago=20)
    paid_at = {c.pk: c.paid_at for c in paid}

    _run_upgrade_migration()
    _run_upgrade_migration()  # again: nothing more

    payout.refresh_from_db()
    assert ids(payout.commissions.all()) == ids(paid)
    # They keep the status, and the date, they were marked paid with
    assert {c.pk: c.paid_at for c in Commission.objects.filter(pk__in=ids(paid))} == paid_at
    assert set(Commission.objects.filter(pk__in=ids(paid)).values_list("status", flat=True)) == {
        "paid"
    }
    assert payout.internal_notes.count("1.9.2 upgrade") == 1
    older.refresh_from_db()
    assert older.status == "approved"
    assert available_for_payout(affiliate) == Decimal("15.00")


# ---------------------------------------------------------------------------
# A waiting payout matching commissions marked paid by hand
# ---------------------------------------------------------------------------


@pytest.fixture
def waiting(affiliate, paid_by_hand):
    return _unlinked_payout(affiliate, "50.00", "pending", days_ago=10)


def test_a_waiting_payout_matching_commissions_marked_paid_by_hand_is_never_sent(
    monkeypatch, affiliate, paid_by_hand, waiting, paypal_account
):
    older, paid = paid_by_hand
    api = paypal_api(monkeypatch, lambda *call: (500, {}))

    result = send(waiting, paypal_account)

    assert result["success"] is False
    assert api.calls == []
    assert (waiting.status, waiting.held_for_review) == ("pending", True)
    # Nothing linked: the commissions keep the mark that says they were paid
    assert waiting.commissions.count() == 0
    assert set(Commission.objects.filter(pk__in=ids(paid)).values_list("status", flat=True)) == {
        "paid"
    }
    assert "already marked paid" in waiting.internal_notes
    assert all(f"#{c.pk}" in waiting.internal_notes for c in paid)
    # Its 50.00 is held back until staff decide, so nothing more can be asked for
    assert available_for_payout(affiliate) == Decimal("0.00")
    assert ask_for_payout(affiliate.user).status_code == 400


def test_staff_who_find_it_was_paid_outside_spwig_complete_it(
    owner, affiliate, paid_by_hand, waiting
):
    older, paid = paid_by_hand
    send(waiting)  # held

    run_admin_action(browser(owner), "payout", "mark_as_completed", [waiting])

    waiting.refresh_from_db()
    assert (waiting.status, waiting.held_for_review) == ("completed", False)
    # Linked now, to the commissions it matched
    assert ids(waiting.commissions.all()) == ids(paid)
    assert set(waiting.commissions.values_list("status", flat=True)) == {"paid"}
    assert available_for_payout(affiliate) == Decimal("15.00")


def test_cancelling_a_waiting_payout_never_makes_commissions_marked_paid_by_hand_payable(
    owner, affiliate, paid_by_hand, waiting
):
    older, paid = paid_by_hand
    send(waiting)  # held

    run_admin_action(browser(owner), "payout", "cancel_payouts", [waiting])

    waiting.refresh_from_db()
    assert waiting.status == "cancelled"
    assert set(Commission.objects.filter(pk__in=ids(paid)).values_list("status", flat=True)) == {
        "paid"
    }
    # Only the approved 15.00 is the affiliate's to ask for
    assert available_for_payout(affiliate) == Decimal("15.00")
    assert ask_for_payout(affiliate.user).status_code == 201


# ---------------------------------------------------------------------------
# Settling the part no commission accounts for
# ---------------------------------------------------------------------------


def test_staff_settle_the_unmatched_part_of_a_payout_and_it_is_recorded(owner, affiliate, program):
    add_commission(affiliate, program, "40.00", days_ago=5)
    old = _unlinked_payout(affiliate, "25.00", "completed", days_ago=20)
    assert available_for_payout(affiliate) == Decimal("15.00")
    client = browser(owner)

    settled = run_admin_action(client, "payout", "settle_unmatched_part", [old])
    again = run_admin_action(client, "payout", "settle_unmatched_part", [old])

    old.refresh_from_db()
    assert old.remainder_settled is True
    assert available_for_payout(affiliate) == Decimal("40.00")
    assert any("Settled the unmatched part of 1 payout(s)" in m for m in admin_messages(settled))
    assert any("None of the selected payouts" in m for m in admin_messages(again))
    [entry] = LogEntry.objects.filter(object_id=str(old.pk), object_repr__contains="Payout")
    assert "Settled the unmatched 25.00" in entry.get_change_message()
    assert entry.user == owner


# ---------------------------------------------------------------------------
# Taking a commission out of a completed payout
# ---------------------------------------------------------------------------


@pytest.fixture
def completed(affiliate, program):
    earned = [
        add_commission(affiliate, program, "30.00", days_ago=30),
        add_commission(affiliate, program, "20.00", days_ago=20),
    ]
    payout = request_payout(affiliate, method="paypal")
    payout.mark_as_completed(by_staff=True)
    return payout, earned


def test_staff_take_a_mislinked_commission_out_of_a_completed_payout_and_it_is_recorded(
    owner, affiliate, completed
):
    payout, earned = completed

    response = run_admin_action(browser(owner), "commission", "unlink_from_payout", [earned[1]])

    earned[1].refresh_from_db()
    assert (earned[1].status, earned[1].paid_at) == ("approved", None)
    assert ids(payout.commissions.all()) == {earned[0].pk}
    assert any("taken out of their payout" in m for m in admin_messages(response))
    [entry] = LogEntry.objects.filter(object_id=str(earned[1].pk))
    assert f"Taken out of payout #{payout.pk}" in entry.get_change_message()
    # The 20.00 the payout paid stays held back until staff settle it
    assert available_for_payout(affiliate) == Decimal("0.00")


@pytest.mark.parametrize("where", ["pending_payout", "two_payouts", "held_payout"])
def test_a_commission_not_in_exactly_one_completed_unheld_payout_is_left_as_it_is(
    owner, affiliate, program, completed, where
):
    payout, earned = completed
    commission = earned[1]
    if where == "pending_payout":
        commission = add_commission(affiliate, program, "5.00", days_ago=1)
        request_payout(affiliate, method="paypal")
    elif where == "two_payouts":
        Payout.objects.create(affiliate=affiliate, amount=Decimal("20.00"), method="paypal")
        Payout.objects.order_by("-pk").first().commissions.add(commission)
    else:
        Payout.objects.filter(pk=payout.pk).update(held_for_review=True)
    status_before = Commission.objects.get(pk=commission.pk).status

    response = run_admin_action(browser(owner), "commission", "unlink_from_payout", [commission])

    assert Commission.objects.get(pk=commission.pk).status == status_before
    assert commission.payouts.count() >= 1
    assert any("left as they are" in m for m in admin_messages(response))
    assert not LogEntry.objects.filter(object_id=str(commission.pk)).exists()
