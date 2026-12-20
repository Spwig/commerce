"""Staff resolve a completed payout held because its money was reported taken back.

A completed payout whose money PayPal reports refunded or reversed is held,
still completed. Staff either confirm the money came back (the payout fails and
its commissions go back to the balance) or that it was paid after all (its
commissions stay paid). Either way the hold is lifted, and who decided is noted
and logged.
"""

from decimal import Decimal

import pytest
from django.contrib.admin.models import LogEntry

from affiliate.models import Payout
from affiliate.services.payouts import (
    available_for_payout,
    hold_after_reversal,
    request_payout,
)
from tests.affiliate.support import add_commission, browser, run_admin_action

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


@pytest.fixture
def reversed_payout(affiliate, program):
    """40.00, completed, then reported reversed: held, commissions paid."""
    add_commission(affiliate, program, "25.00", days_ago=10)
    add_commission(affiliate, program, "15.00", days_ago=8)
    payout = request_payout(affiliate, method="paypal")
    Payout.objects.filter(pk=payout.pk).update(status="processing", provider_reference="B1")
    payout.refresh_from_db()
    payout.mark_as_completed()
    hold_after_reversal(payout, "REVERSED")
    payout.refresh_from_db()
    assert (payout.status, payout.held_for_review) == ("completed", True)
    return payout


def test_staff_confirm_the_money_came_back_and_the_commissions_return_to_the_balance(
    owner, affiliate, reversed_payout
):
    run_admin_action(browser(owner), "payout", "resolve_money_came_back", [reversed_payout])

    reversed_payout.refresh_from_db()
    assert (reversed_payout.status, reversed_payout.held_for_review) == ("failed", False)
    assert reversed_payout.commissions.count() == 0
    assert available_for_payout(affiliate) == Decimal("40.00")
    assert f"{owner.get_username()} confirmed the money came back" in reversed_payout.internal_notes
    assert LogEntry.objects.filter(object_id=str(reversed_payout.pk)).exists()


def test_staff_confirm_it_was_paid_and_the_commissions_stay_paid(owner, affiliate, reversed_payout):
    run_admin_action(browser(owner), "payout", "resolve_it_was_paid", [reversed_payout])

    reversed_payout.refresh_from_db()
    assert (reversed_payout.status, reversed_payout.held_for_review) == ("completed", False)
    assert set(reversed_payout.commissions.values_list("status", flat=True)) == {"paid"}
    assert available_for_payout(affiliate) == Decimal("0.00")
    assert f"{owner.get_username()} confirmed it was paid" in reversed_payout.internal_notes
    assert LogEntry.objects.filter(object_id=str(reversed_payout.pk)).exists()


@pytest.mark.parametrize("action", ["resolve_money_came_back", "resolve_it_was_paid"])
def test_only_a_held_completed_payout_is_resolved(owner, affiliate, program, action):
    add_commission(affiliate, program, "10.00", days_ago=3)
    pending = request_payout(affiliate, method="paypal")

    run_admin_action(browser(owner), "payout", action, [pending])

    pending.refresh_from_db()
    assert (pending.status, pending.held_for_review) == ("pending", False)
