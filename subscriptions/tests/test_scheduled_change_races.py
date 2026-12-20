"""
A scheduled plan change and the renewal that charges it can't pass each other.

The renewal reads the scheduled change, prices it and records the charge under the
subscription's lock, the one cancelling the change takes. A customer who cancels while
the renewal is being priced waits for it, and is then refused, because the charge for
the change is under way: what is charged is what is installed, never a change the
customer was told was cancelled. And each scheduled change is told apart by its own
identity, not its plan: a newer change to another tier of the same plan, asked for while
the older one's renewal is being charged, is kept for the renewal after.
"""

import threading
import time
from datetime import timedelta
from decimal import Decimal

import pytest
from django.db import connection
from django.urls import reverse
from django.utils import timezone
from djmoney.money import Money
from rest_framework.test import APIClient

from subscriptions.manager import SubscriptionManager
from subscriptions.models import CustomerSubscription
from subscriptions.tests.billing_steps import (
    PREMIUM_PRICE,
    STANDARD_PRICE,
    Plans,
    manager_for,
    renew,
)
from subscriptions.tests.fake_gateway import fake_gateway
from tests.factories import PlanPricingTierFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]
real_commits = pytest.mark.django_db(transaction=True)  # for the other connection to see

YEARLY_PRICE = Decimal("38.00")  # 5% off the product's 40.00, for a year


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def plans():
    return Plans()


def _cancel_the_change(subscription):
    client = APIClient()
    client.force_authenticate(user=subscription.user)
    return client.post(
        reverse(
            "subscriptions_api:subscription-cancel-scheduled-change",
            kwargs={"subscription_id": subscription.subscription_id},
        ),
        {},
        format="json",
    )


def _in_threads(*functions):
    errors = []

    def run(function):
        try:
            function()
        except Exception as exc:  # noqa: BLE001 - reported below
            errors.append(exc)
        finally:
            connection.close()

    threads = [threading.Thread(target=run, args=(function,)) for function in functions]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=60)
    assert not any(thread.is_alive() for thread in threads)
    assert errors == []


# --- cancelling while the renewal is priced ----------------------------------------------


@real_commits
def test_change_cancelled_while_the_renewal_prices_it_is_refused_and_paid_for(plans, gateway):
    subscription = plans.subscription(plans.standard)  # its renewal is due
    plans.schedule(subscription, plans.premium)
    pricing = threading.Event()
    price_cycle = SubscriptionManager._price_cycle
    answers = []

    def slow_pricing(manager, current, pricing_tier):
        pricing.set()
        time.sleep(0.5)  # the customer's request arrives now
        return price_cycle(manager, current, pricing_tier)

    def billing():
        renew(CustomerSubscription.objects.get(pk=subscription.pk))

    def customer():
        assert pricing.wait(timeout=30)
        answers.append(_cancel_the_change(subscription).status_code)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(SubscriptionManager, "_price_cycle", slow_pricing)
        _in_threads(billing, customer)

    subscription.refresh_from_db()
    # Whichever way round, a change the customer was told was cancelled is never charged,
    # and what was charged is what was installed
    assert answers == [400]  # it waited for the renewal, which was charging the change
    assert gateway.taken == [PREMIUM_PRICE]
    assert subscription.plan_id == plans.premium.pk
    assert subscription.billing_cycle_count == 2


@real_commits
def test_change_cancelled_before_the_renewal_is_not_charged(plans, gateway):
    """The control for the test above: cancelled first, the renewal charges the plan kept."""
    subscription = plans.subscription(plans.standard)
    plans.schedule(subscription, plans.premium)
    assert _cancel_the_change(subscription).status_code == 200

    renew(subscription)

    subscription.refresh_from_db()
    assert gateway.taken == [STANDARD_PRICE]
    assert subscription.plan_id == plans.standard.pk


# --- one change told apart from another ---------------------------------------------------


def test_yearly_tier_asked_for_during_the_monthly_tiers_renewal_is_kept_for_the_next(
    plans, gateway
):
    yearly = PlanPricingTierFactory(
        plan=plans.premium,
        billing_cycle="annual",
        is_default=False,
        discount_percentage=Decimal("5.00"),
    )
    subscription = plans.subscription(plans.standard)  # its renewal is due
    plans.schedule(subscription, plans.premium)  # the monthly tier

    def customer_asks_for_the_yearly_tier():
        own = CustomerSubscription.objects.get(pk=subscription.pk)
        manager_for(own).change_plan(own, plans.premium, yearly, mode="at_renewal")

    gateway.during_charge = customer_asks_for_the_yearly_tier

    renew(subscription)  # charges and installs the monthly tier

    gateway.during_charge = None
    subscription.refresh_from_db()
    assert gateway.taken == [PREMIUM_PRICE]
    assert subscription.pricing_tier_id == plans.premium_tier.pk
    assert subscription.scheduled_plan_change["new_tier_id"] == str(yearly.tier_id)

    # The next renewal is the yearly tier's
    past = timezone.now() - timedelta(minutes=1)
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        current_period_end=past, next_billing_date=past
    )
    log = renew(subscription)

    subscription.refresh_from_db()
    assert gateway.taken == [PREMIUM_PRICE, YEARLY_PRICE]
    assert log.total_amount == Money(YEARLY_PRICE, "USD")
    assert subscription.pricing_tier_id == yearly.pk
    assert subscription.scheduled_plan_change == {}
    assert subscription.current_period_end > timezone.now() + timedelta(days=360)
