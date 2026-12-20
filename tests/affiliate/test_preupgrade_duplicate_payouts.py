"""Payouts from before 1.9.2 that list no commissions are never paid twice.

Before 1.9.2 a payout request recorded only an amount, and the same money could
be requested again. A store upgrading can hold a completed payout P0 that paid
the 30.00 and 20.00, and a later pending payout P1 that asks for that same
50.00 again, neither listing a commission. The commissions P0 paid still look
unpaid, so P1 must not be linked to them and sent: P0 is settled first, and P1
is cancelled with nothing left to pay. The 1.9.2 upgrade migration settles P0
on its own.
"""

from datetime import timedelta
from decimal import Decimal
from importlib import import_module

import pytest
from django.apps import apps
from django.utils import timezone

from affiliate.models import Commission, Payout
from affiliate.services.payouts import available_for_payout, reconcile_payout
from payout_providers import tasks
from payout_providers.models import PayoutProviderAccount
from tests.affiliate.support import add_commission, ids

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


def _unlinked_payout(affiliate, amount, status, *, days_ago):
    return Payout.objects.create(
        affiliate=affiliate,
        amount=Decimal(amount),
        method="paypal",
        status=status,
        created_at=timezone.now() - timedelta(days=days_ago),
    )


@pytest.fixture
def duplicate(affiliate, program):
    """P0 completed for the 30.00 and 20.00; P1, pending, asks for the same 50.00."""
    earned = [
        add_commission(affiliate, program, "30.00", days_ago=30),
        add_commission(affiliate, program, "20.00", days_ago=28),
    ]
    p0 = _unlinked_payout(affiliate, "50.00", "completed", days_ago=20)
    p1 = _unlinked_payout(affiliate, "50.00", "pending", days_ago=10)
    return earned, p0, p1


def test_a_duplicate_of_a_completed_payout_is_cancelled_before_it_is_sent(
    affiliate, duplicate, monkeypatch
):
    earned, p0, p1 = duplicate
    sent = []
    monkeypatch.setattr(
        "payout_providers.providers.paypal.PayPalPayoutProvider.create_payout",
        lambda self, request: sent.append(request),
    )
    account = PayoutProviderAccount(name="PayPal", provider_type="paypal", is_active=True)
    account.credentials = {"client_id": "id", "client_secret": "secret"}
    account.save()

    tasks.process_payout.apply(args=[p1.pk, account.pk]).get()

    p0.refresh_from_db()
    p1.refresh_from_db()
    assert sent == []
    assert ids(p0.commissions.all()) == ids(earned)
    assert set(p0.commissions.values_list("status", flat=True)) == {"paid"}
    assert (p1.status, p1.commissions.count()) == ("cancelled", 0)
    assert available_for_payout(affiliate) == Decimal("0.00")


def test_a_pending_payout_takes_only_what_older_unlinked_payouts_left(
    affiliate, program, duplicate
):
    earned, p0, p1 = duplicate
    extra = add_commission(affiliate, program, "15.00", days_ago=15)

    assert reconcile_payout(p1, source="Test") == Decimal("15.00")

    p0.refresh_from_db()
    assert ids(p0.commissions.all()) == ids(earned)
    assert ids(p1.commissions.all()) == {extra.pk}


def test_the_upgrade_links_completed_payouts_that_list_nothing(affiliate, duplicate):
    earned, p0, p1 = duplicate
    migration = import_module("affiliate.migrations.0008_link_completed_payouts")

    migration.link_completed_payouts(apps, None)
    migration.link_completed_payouts(apps, None)  # a second run changes nothing

    p0.refresh_from_db()
    assert ids(p0.commissions.all()) == ids(earned)
    assert set(p0.commissions.values_list("status", flat=True)) == {"paid"}
    assert "1.9.2 upgrade" in p0.internal_notes
    assert p0.internal_notes.count("1.9.2 upgrade") == 1
    assert p1.commissions.count() == 0
    assert available_for_payout(affiliate) == Decimal("0.00")


# ---------------------------------------------------------------------------
# Commissions marked paid by hand before 1.9.2, with no payout
# ---------------------------------------------------------------------------


def _paid_by_hand(affiliate, program, amount, *, days_ago, paid_days_ago=5):
    """A commission the old "Mark selected commissions as paid" action marked paid: no payout.

    That action stamped the time it was used: ``paid_days_ago`` days ago, after
    the payouts these tests make.
    """
    commission = add_commission(affiliate, program, amount, days_ago=days_ago)
    commission.status = "paid"
    commission.paid_at = timezone.now() - timedelta(days=paid_days_ago)
    commission.save(update_fields=["status", "paid_at"])
    return commission


@pytest.fixture
def paid_by_hand(affiliate, program):
    """P0 completed for 50.00, whose commissions were marked paid by hand; an older 15.00 approved."""
    older = add_commission(affiliate, program, "15.00", days_ago=40)
    paid = [
        _paid_by_hand(affiliate, program, "30.00", days_ago=30),
        _paid_by_hand(affiliate, program, "20.00", days_ago=28),
    ]
    p0 = _unlinked_payout(affiliate, "50.00", "completed", days_ago=20)
    return older, paid, p0


def test_the_upgrade_links_a_payout_to_commissions_marked_paid_by_hand(affiliate, paid_by_hand):
    older, paid, p0 = paid_by_hand
    migration = import_module("affiliate.migrations.0008_link_completed_payouts")

    migration.link_completed_payouts(apps, None)

    p0.refresh_from_db()
    older.refresh_from_db()
    assert ids(p0.commissions.all()) == ids(paid)
    assert set(p0.commissions.values_list("status", flat=True)) == {"paid"}
    # The older approved commission is not taken for it, and stays requestable
    assert older.status == "approved"
    assert available_for_payout(affiliate) == Decimal("15.00")


def test_completing_a_payout_listing_nothing_takes_commissions_marked_paid_by_hand_first(
    affiliate, program, paid_by_hand
):
    older, paid, p0 = paid_by_hand
    Payout.objects.filter(pk=p0.pk).update(status="processing")

    p0.mark_as_completed()

    p0.refresh_from_db()
    assert ids(p0.commissions.all()) == ids(paid)
    assert available_for_payout(affiliate) == Decimal("15.00")


def test_a_waiting_payout_matching_commissions_marked_paid_by_hand_is_held_not_sent(
    affiliate, program
):
    paid = [
        _paid_by_hand(affiliate, program, "30.00", days_ago=30),
        _paid_by_hand(affiliate, program, "20.00", days_ago=28),
    ]
    p1 = _unlinked_payout(affiliate, "50.00", "pending", days_ago=10)

    assert reconcile_payout(p1, source="Before sending") is None

    p1.refresh_from_db()
    assert (p1.status, p1.held_for_review) == ("pending", True)
    # Nothing linked: cancelling it leaves them paid, completing it links them
    assert p1.commissions.count() == 0
    assert all(f"#{c.pk}" in p1.internal_notes for c in paid)
    assert set(Commission.objects.filter(pk__in=ids(paid)).values_list("status", flat=True)) == {
        "paid"
    }


def test_settling_a_payouts_unmatched_part_stops_holding_it_back(affiliate, program):
    from affiliate.services.payouts import settle_payout_remainder

    add_commission(affiliate, program, "40.00", days_ago=5)
    p0 = _unlinked_payout(affiliate, "25.00", "completed", days_ago=20)
    assert available_for_payout(affiliate) == Decimal("15.00")

    assert settle_payout_remainder(p0, by="owner") == Decimal("25.00")

    p0.refresh_from_db()
    assert p0.remainder_settled and "owner settled the 25.00" in p0.internal_notes
    assert available_for_payout(affiliate) == Decimal("40.00")
    assert settle_payout_remainder(p0, by="owner") is None


def test_staff_take_a_mislinked_commission_out_of_its_completed_payout(affiliate, duplicate):
    from affiliate.services.payouts import unlink_commission_from_payout

    earned, p0, p1 = duplicate
    import_module("affiliate.migrations.0008_link_completed_payouts").link_completed_payouts(
        apps, None
    )

    payout = unlink_commission_from_payout(earned[1], by="owner")

    earned[1].refresh_from_db()
    p0.refresh_from_db()
    assert payout == p0
    assert earned[1].status == "approved" and earned[1].pk not in ids(p0.commissions.all())
    assert "owner took commission" in p0.internal_notes
    # The part of P0 it covered is held back until staff settle it
    assert available_for_payout(affiliate) == Decimal("0.00")
