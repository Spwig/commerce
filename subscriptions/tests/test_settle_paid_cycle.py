"""
A paid billing cycle is settled once, the same way, whoever charged it.

The engine, a retry, dunning and a reactivation all settle a paid cycle through one
place: the proration credit it took is used up, a subscription canceled or paused while
it was being charged keeps that status (the payment is still recorded), a cycle is never
settled twice, and every paid cycle gets exactly one paid renewal order, which is what
fulfilment runs off.
"""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from djmoney.money import Money

from orders.models import Order
from subscriptions.models import CustomerSubscription
from subscriptions.tests.billing_steps import (
    STANDARD_PRICE,
    Plans,
    dunning,
    failed_renewal,
    manager_for,
    renew,
    retry,
)
from subscriptions.tests.fake_gateway import fake_gateway

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

CREDIT = Decimal("10.00")


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def plans():
    return Plans()


def _due_again(subscription):
    """Time passes to the next renewal."""
    past = timezone.now() - timedelta(minutes=1)
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        current_period_end=past, next_billing_date=past
    )


def _renewal_orders(subscription):
    return Order.objects.filter(user=subscription.user).exclude(
        pk=subscription.originating_order_id
    )


def _reactivated(plans):
    """A subscription canceled after its period, reactivated: its new period is charged."""
    now = timezone.now()
    subscription = plans.subscription(
        plans.standard,
        status="canceled",
        cancellation_type="immediate",
        canceled_at=now - timedelta(days=2),
        reactivation_deadline=now + timedelta(days=10),
    )
    manager_for(subscription).reactivate_subscription(subscription)
    return subscription, subscription.billing_logs.get(cycle_number=2)


# --- proration credit ---------------------------------------------------------


@pytest.mark.parametrize("recovery", ["retry", "dunning"])
def test_credit_taken_by_a_recovered_cycle_is_used_up(plans, gateway, recovery):
    """Fail, recover, every cycle: the credit must still run out."""
    subscription = plans.subscription(plans.standard, proration_credit=Money(CREDIT, "USD"))
    log = failed_renewal(subscription, gateway)
    assert subscription.proration_credit == Money(CREDIT, "USD")  # nothing was paid yet

    if recovery == "retry":
        retry(log)
    else:
        dunning(subscription, log)

    subscription.refresh_from_db()
    assert gateway.taken == [STANDARD_PRICE - CREDIT]
    assert subscription.proration_credit.amount == Decimal("0.00")

    _due_again(subscription)
    renew(subscription)

    assert gateway.taken == [STANDARD_PRICE - CREDIT, STANDARD_PRICE]


# --- a change made while the charge was with the provider ---------------------


@pytest.mark.parametrize("change, status", [("cancel", "canceled"), ("pause", "paused")])
def test_subscription_canceled_or_paused_during_the_charge_keeps_that_status(
    plans, gateway, change, status
):
    subscription = plans.subscription(plans.standard)
    customers_copy = CustomerSubscription.objects.get(pk=subscription.pk)

    def customer_acts():
        manager = manager_for(customers_copy)
        if change == "cancel":
            manager.cancel_subscription(customers_copy, immediately=True)
        else:
            manager.pause_subscription(customers_copy)

    gateway.during_charge = customer_acts

    log = renew(subscription)

    subscription.refresh_from_db()
    assert gateway.taken == [STANDARD_PRICE]
    assert log.status == "successful"
    assert subscription.status == status
    assert subscription.billing_cycle_count == 2  # the payment is recorded
    if status == "canceled":
        # Paid after it ended: flagged for a refund, not fulfilled
        assert log.billing_breakdown["refund_due"]["reason"] == "paid_after_canceled"
        assert log.order is None
    else:
        assert log.order.payment_status == "paid"


# --- once ---------------------------------------------------------------------


def test_cycle_is_never_settled_twice(plans, gateway):
    subscription = plans.subscription(plans.standard)
    log = renew(subscription)
    subscription.refresh_from_db()
    settled = (
        subscription.billing_cycle_count,
        subscription.current_period_start,
        subscription.current_period_end,
        subscription.next_billing_date,
    )

    assert manager_for(subscription).settle_paid_cycle(subscription, log) is None

    subscription.refresh_from_db()
    assert (
        subscription.billing_cycle_count,
        subscription.current_period_start,
        subscription.current_period_end,
        subscription.next_billing_date,
    ) == settled
    assert _renewal_orders(subscription).count() == 1


def _engine(plans, gateway):
    subscription = plans.subscription(plans.standard)
    return subscription, renew(subscription)


def _retry(plans, gateway):
    subscription = plans.subscription(plans.standard)
    log = failed_renewal(subscription, gateway)
    retry(log)
    return subscription, log


def _dunning(plans, gateway):
    subscription = plans.subscription(plans.standard)
    log = failed_renewal(subscription, gateway)
    dunning(subscription, log)
    return subscription, log


PATHS = {
    "engine": _engine,
    "retry": _retry,
    "dunning": _dunning,
    "reactivation": lambda plans, gateway: _reactivated(plans),
}


@pytest.mark.parametrize("path", PATHS)
def test_every_paid_cycle_gets_one_paid_renewal_order(plans, gateway, path):
    subscription, log = PATHS[path](plans, gateway)
    log.refresh_from_db()
    assert log.status == "successful"
    assert gateway.taken == [STANDARD_PRICE]

    orders = _renewal_orders(subscription)
    assert orders.count() == 1
    order = orders.get()
    assert log.order_id == order.pk
    assert order.payment_status == "paid"
    assert [item.product_id for item in order.items.all()] == [subscription.product_id]

    manager_for(subscription).fulfil_paid_cycle(subscription, log)

    assert _renewal_orders(subscription).count() == 1
