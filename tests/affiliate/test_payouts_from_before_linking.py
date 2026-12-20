"""Payouts made before payouts were linked to their commissions are never paid twice.

Such a payout recorded only an amount. A store upgrading can hold completed ones
whose commissions still look unpaid, and pending or in-flight ones asking for
the same money again. The upgrade migration links the completed ones to what
they paid; anything sent or completed later settles the older completed payouts
first and takes only what they left.

The migration is run here against the models as they stood at that migration,
as an upgrade runs it, and twice, as a re-run would.
"""

from datetime import timedelta
from decimal import Decimal
from importlib import import_module

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone

from affiliate.models import Commission, Payout
from affiliate.services.payouts import available_for_payout
from tests.affiliate.providers import PAYPAL_SEND, batch, paypal_api, send
from tests.affiliate.support import (
    add_commission,
    admin_messages,
    ask_for_payout,
    assert_affiliate_invariants,
    browser,
    ids,
    make_affiliate,
    run_admin_action,
)

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]

MIGRATION = "0008_link_completed_payouts"


def _unlinked_payout(affiliate, amount, status, *, days_ago, **fields):
    """A payout as requested before payouts were linked: an amount and nothing else."""
    return Payout.objects.create(
        affiliate=affiliate,
        amount=Decimal(amount),
        method="paypal",
        status=status,
        created_at=timezone.now() - timedelta(days=days_ago),
        **fields,
    )


def _approved_late(commission, days_ago):
    Commission.objects.filter(pk=commission.pk).update(
        approved_at=timezone.now() - timedelta(days=days_ago)
    )


def _run_upgrade_migration():
    """The upgrade's data migration, run with the models as they were at that migration."""
    state = MigrationExecutor(connection).loader.project_state(("affiliate", MIGRATION))
    migration = import_module(f"affiliate.migrations.{MIGRATION}")
    migration.link_completed_payouts(state.apps, None)


def _snapshot():
    return (
        sorted(Commission.objects.values_list("pk", "status", "paid_at", "notes")),
        sorted(Payout.objects.values_list("pk", "status", "amount", "notes", "internal_notes")),
        sorted(Payout.commissions.through.objects.values_list("payout_id", "commission_id")),
    )


# ---------------------------------------------------------------------------
# The upgrade migration
# ---------------------------------------------------------------------------


@pytest.fixture
def before_upgrade(affiliate, program):
    """Two affiliates' payouts as an upgrading store holds them.

    The partner: 30.00, 20.00 and 10.00 approved long ago, 40.00 approved last
    week. A completed payout of 50.00 paid the 30.00 and 20.00; a completed one
    of 15.00 paid the 10.00 and 5.00 no commission accounts for. A pending
    duplicate of 50.00 and a failed payout list nothing either.

    The other affiliate: a completed payout already linked to its 12.00, and a
    completed one of 7.00 that lists nothing.
    """
    c = {
        "30": add_commission(affiliate, program, "30.00", days_ago=30),
        "20": add_commission(affiliate, program, "20.00", days_ago=28),
        "10": add_commission(affiliate, program, "10.00", days_ago=27),
        "40": add_commission(affiliate, program, "40.00", days_ago=26),
    }
    _approved_late(c["40"], days_ago=7)
    p = {
        "50": _unlinked_payout(affiliate, "50.00", "completed", days_ago=20),
        "15": _unlinked_payout(affiliate, "15.00", "completed", days_ago=15),
        "failed": _unlinked_payout(affiliate, "20.00", "failed", days_ago=12),
        "duplicate": _unlinked_payout(affiliate, "50.00", "pending", days_ago=10),
    }

    other = make_affiliate("other-partner", program)
    c["12"] = add_commission(other, program, "12.00", days_ago=30, status="paid")
    c["7"] = add_commission(other, program, "7.00", days_ago=29)
    p["linked"] = _unlinked_payout(other, "12.00", "completed", days_ago=20)
    p["linked"].commissions.add(c["12"])
    p["7"] = _unlinked_payout(other, "7.00", "completed", days_ago=18)
    return c, p, other


def test_the_upgrade_links_completed_payouts_to_what_they_paid(affiliate, before_upgrade):
    c, p, other = before_upgrade

    _run_upgrade_migration()

    for payout in p.values():
        payout.refresh_from_db()
    assert ids(p["50"].commissions.all()) == {c["30"].pk, c["20"].pk}
    assert ids(p["15"].commissions.all()) == {c["10"].pk}
    assert ids(p["7"].commissions.all()) == {c["7"].pk}
    statuses = dict(Commission.objects.values_list("pk", "status"))
    assert [statuses[c[key].pk] for key in ("30", "20", "10", "40", "12", "7")] == [
        "paid",
        "paid",
        "paid",
        "approved",  # approved after both payouts: paid by neither
        "paid",
        "paid",
    ]
    assert all(
        commission.paid_at is not None
        for commission in Commission.objects.filter(pk__in=[c["30"].pk, c["20"].pk, c["7"].pk])
    )
    # Payouts that list commissions already, and ones not completed, are left alone
    assert ids(p["linked"].commissions.all()) == {c["12"].pk}
    assert p["linked"].internal_notes == ""
    assert p["duplicate"].commissions.count() == 0
    assert p["failed"].commissions.count() == 0
    assert (p["duplicate"].status, p["failed"].status) == ("pending", "failed")


def test_the_upgrade_notes_what_it_linked_and_what_is_left_for_review(before_upgrade):
    c, p, other = before_upgrade

    _run_upgrade_migration()

    fifty = Payout.objects.get(pk=p["50"].pk)
    fifteen = Payout.objects.get(pk=p["15"].pk)
    assert "1.9.2 upgrade: linked commissions" in fifty.internal_notes
    assert "please review" not in fifty.internal_notes
    assert "5.00 of this payout is not matched by whole commissions: please review" in (
        fifteen.internal_notes
    )
    assert f"Linked to payout #{fifty.pk} by 1.9.2 upgrade." in (
        Commission.objects.get(pk=c["30"].pk).notes
    )
    # What the affiliate sees is untouched
    assert (fifty.notes, fifteen.notes) == ("", "")


def test_running_the_upgrade_again_changes_nothing(before_upgrade):
    _run_upgrade_migration()
    after_first = _snapshot()

    _run_upgrade_migration()

    assert _snapshot() == after_first


def test_after_the_upgrade_the_money_already_paid_cannot_be_asked_for_again(
    affiliate, before_upgrade
):
    c, p, other = before_upgrade

    _run_upgrade_migration()

    # 40.00 unpaid, less the 5.00 and the pending 50.00 no commission accounts for
    assert available_for_payout(affiliate) == Decimal("0.00")
    assert available_for_payout(other) == Decimal("0.00")
    assert_affiliate_invariants(other)


# ---------------------------------------------------------------------------
# Sending or completing a payout that lists nothing
# ---------------------------------------------------------------------------


@pytest.fixture
def duplicate(affiliate, program):
    """A completed payout of 50.00 for the 30.00 and 20.00, and a pending one asking for it again."""
    earned = [
        add_commission(affiliate, program, "30.00", days_ago=30),
        add_commission(affiliate, program, "20.00", days_ago=28),
    ]
    paid = _unlinked_payout(affiliate, "50.00", "completed", days_ago=20)
    again = _unlinked_payout(affiliate, "50.00", "pending", days_ago=10)
    return earned, paid, again


def test_a_duplicate_of_a_completed_payout_is_never_sent(
    monkeypatch, affiliate, duplicate, paypal_account
):
    earned, paid, again = duplicate
    api = paypal_api(monkeypatch, lambda *call: (201, batch("B1PAYPAL")))

    send(again, paypal_account)

    assert api.calls == []
    paid.refresh_from_db()
    assert ids(paid.commissions.all()) == ids(earned)
    assert (again.status, again.commissions.count()) == ("cancelled", 0)
    assert "Nothing is left to pay" in again.notes
    assert set(Commission.objects.values_list("status", flat=True)) == {"paid"}
    assert_affiliate_invariants(affiliate)


def test_a_duplicate_of_a_completed_payout_is_cancelled_when_staff_mark_it_completed(
    owner, affiliate, duplicate
):
    earned, paid, again = duplicate

    response = run_admin_action(browser(owner), "payout", "mark_as_completed", [again])

    again.refresh_from_db()
    paid.refresh_from_db()
    assert again.status == "cancelled"
    assert ids(paid.commissions.all()) == ids(earned)
    [message] = admin_messages(response)
    assert "was cancelled" in message
    assert_affiliate_invariants(affiliate)


def test_an_older_duplicate_of_a_newer_completed_payout_is_never_sent(
    monkeypatch, affiliate, program, paypal_account
):
    add_commission(affiliate, program, "30.00", days_ago=30)
    add_commission(affiliate, program, "20.00", days_ago=28)
    older = _unlinked_payout(affiliate, "50.00", "pending", days_ago=20)
    _unlinked_payout(affiliate, "50.00", "completed", days_ago=10)
    api = paypal_api(monkeypatch, lambda *call: (201, batch("B1PAYPAL")))

    send(older, paypal_account)

    assert api.calls == []
    assert older.status == "cancelled"
    assert available_for_payout(affiliate) == Decimal("0.00")


def test_a_payout_that_lists_nothing_is_sent_only_what_older_payouts_left(
    monkeypatch, affiliate, program, duplicate, paypal_account
):
    earned, paid, again = duplicate
    since = add_commission(affiliate, program, "15.00", days_ago=15)
    api = paypal_api(monkeypatch, lambda *call: (201, batch("B1PAYPAL")))

    send(again, paypal_account)

    [sent] = api.sent(*PAYPAL_SEND)
    assert sent.body["items"][0]["amount"]["value"] == "15.00"
    assert (again.status, again.amount) == ("processing", Decimal("15.00"))
    assert ids(again.commissions.all()) == {since.pk}
    assert_affiliate_invariants(affiliate)


def test_two_old_payouts_for_different_commissions_are_each_sent_their_own(
    monkeypatch, affiliate, program, paypal_account
):
    first_earned = add_commission(affiliate, program, "30.00", days_ago=30)
    later_earned = add_commission(affiliate, program, "20.00", days_ago=25)
    _approved_late(later_earned, days_ago=15)
    first = _unlinked_payout(affiliate, "30.00", "pending", days_ago=20)
    second = _unlinked_payout(affiliate, "20.00", "pending", days_ago=10)
    api = paypal_api(monkeypatch, lambda *call: (201, batch(f"B{len(api.calls)}PAYPAL")))

    send(first, paypal_account)
    send(second, paypal_account)

    amounts = [call.body["items"][0]["amount"]["value"] for call in api.sent(*PAYPAL_SEND)]
    assert amounts == ["30.00", "20.00"]
    assert ids(first.commissions.all()) == {first_earned.pk}
    assert ids(second.commissions.all()) == {later_earned.pk}
    assert_affiliate_invariants(affiliate)


def test_of_two_old_payouts_asking_for_the_same_money_only_one_is_sent(
    monkeypatch, affiliate, program, paypal_account
):
    add_commission(affiliate, program, "30.00", days_ago=30)
    add_commission(affiliate, program, "20.00", days_ago=28)
    first = _unlinked_payout(affiliate, "50.00", "pending", days_ago=20)
    second = _unlinked_payout(affiliate, "50.00", "pending", days_ago=10)
    api = paypal_api(monkeypatch, lambda *call: (201, batch("B1PAYPAL")))

    send(first, paypal_account)
    send(second, paypal_account)

    amounts = [call.body["items"][0]["amount"]["value"] for call in api.sent(*PAYPAL_SEND)]
    assert amounts == ["50.00"]
    assert sorted([first.status, second.status]) == ["cancelled", "processing"]
    assert_affiliate_invariants(affiliate)


def test_a_duplicate_the_provider_paid_anyway_takes_nothing_and_holds_back_later_earnings(
    affiliate, program, duplicate
):
    earned, paid, again = duplicate
    # Sent before the upgrade; the provider now reports it paid
    Payout.objects.filter(pk=again.pk).update(status="processing", provider_reference="OLDBATCH")

    assert again.mark_as_completed(provider_reference="OLDBATCH") is True

    paid.refresh_from_db()
    again.refresh_from_db()
    assert ids(paid.commissions.all()) == ids(earned)
    assert (again.status, again.commissions.count()) == ("completed", 0)
    # The affiliate was paid 50.00 twice: what they earn next goes against it
    add_commission(affiliate, program, "20.00", days_ago=1)
    assert available_for_payout(affiliate) == Decimal("0.00")
    assert ask_for_payout(affiliate.user).status_code == 400
