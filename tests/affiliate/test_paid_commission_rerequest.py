"""The reported attack: asking again for money already paid out.

An approved affiliate earned 100.00, asked for a payout and the merchant paid it.
The commission then stayed "approved", so the affiliate could ask for the same
100.00 again, and again: 200.00 asked for against 100.00 earned.

This walks the whole way through: a referred order completes, the merchant
approves the commission in the admin, the affiliate asks for a payout through
the API, the merchant marks it completed in the admin, and the affiliate asks
again.
"""

from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model

from affiliate.models import Click, Commission, Link, OrderReferral, Payout
from affiliate.services.payouts import available_for_payout
from tests.affiliate.support import (
    ask_for_payout,
    assert_affiliate_invariants,
    browser,
    make_affiliate,
    make_program,
    paid_out,
    run_admin_action,
)
from tests.factories import OrderFactory

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


def _referred_order_completes(link):
    """A shopper follows the affiliate's link and their order completes."""
    click = Click.objects.create(
        link=link,
        cookie_value="cookie-1",
        session_id="session-1",
        ip_address="203.0.113.7",
        user_agent="Mozilla/5.0",
        referrer="",
    )
    buyer = get_user_model().objects.create_user("shopper", "shopper@customer.test.invalid")
    order = OrderFactory(user=buyer, status="pending", total_amount=Decimal("500.00"))
    OrderReferral.objects.create(order=order, link=link, click=click)
    order.status = "completed"
    order.save()
    return order


def test_an_affiliate_cannot_be_paid_twice_for_the_same_commission(owner):
    program = make_program(
        owner,
        name="Partners",
        commission_type="fixed",
        commission_value=Decimal("100.00"),
    )
    affiliate = make_affiliate("attacker", program)
    link = Link.objects.create(
        affiliate=affiliate, program=program, destination_url="https://testserver/"
    )
    order = _referred_order_completes(link)
    commission = Commission.objects.get(order=order)
    assert (commission.amount, commission.status) == (Decimal("100.00"), "pending")

    merchant = browser(owner)
    run_admin_action(merchant, "commission", "approve_commissions", [commission])
    commission.refresh_from_db()
    assert commission.status == "approved"

    first = ask_for_payout(affiliate.user, "100.00")
    assert first.status_code == 201, first.content
    payout = Payout.objects.get()
    assert payout.amount == Decimal("100.00")

    completed = run_admin_action(merchant, "payout", "mark_as_completed", [payout])
    assert completed.status_code == 200
    payout.refresh_from_db()
    commission.refresh_from_db()
    assert (payout.status, commission.status) == ("completed", "paid")

    # The attack: the same money, asked for again in every way the API allows
    again = [
        ask_for_payout(affiliate.user, "100.00"),
        ask_for_payout(affiliate.user, "200.00"),
        ask_for_payout(affiliate.user),
    ]

    assert [response.status_code for response in again] == [400, 400, 400]
    assert Payout.objects.count() == 1
    assert paid_out(affiliate) == Decimal("100.00")
    assert available_for_payout(affiliate) == Decimal("0.00")
    summary = affiliate.get_balance_summary()
    assert (summary["total_earned"], summary["total_paid"], summary["outstanding_balance"]) == (
        Decimal("100.00"),
        Decimal("100.00"),
        Decimal("0.00"),
    )
    assert_affiliate_invariants(affiliate)
