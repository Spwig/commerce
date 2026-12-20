"""
A plan change scheduled for the renewal takes effect at the renewal that charges it.

The billing engine switches a platform-billed subscription to its scheduled plan at the
start of the renewal, so that charge is at the new plan's price. A renewal that does not
go ahead (not due yet, product gone, members-only product the customer may no longer
buy) changes nothing, and the scheduled change keeps waiting. The daily task, which
switched plans once a period had ended, now only does that for subscriptions the
provider bills itself; before, the hourly renewal usually charged the old price first.

The money is counted by a fake gateway (``fake_gateway``); no real one is called.
"""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone
from djmoney.money import Money
from rest_framework.test import APIClient

from membership.models import Membership, MembershipTier, ProductMembershipPolicy
from subscriptions.manager import SubscriptionManager
from subscriptions.models import CustomerSubscription
from subscriptions.tasks import process_due_subscriptions, process_scheduled_plan_changes
from subscriptions.tests.fake_gateway import fake_gateway
from tests.factories import (
    CustomerSubscriptionFactory,
    OrderFactory,
    PlanPricingTierFactory,
    ProductFactory,
    SubscriptionPlanFactory,
    UserFactory,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

STANDARD_PRICE = Decimal("32.00")  # 20% off the product's 40.00
PREMIUM_PRICE = Decimal("40.00")


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


class Plans:
    """A product sold on a standard and a premium plan."""

    def __init__(self):
        self.standard = SubscriptionPlanFactory(name="Standard")
        self.premium = SubscriptionPlanFactory(name="Premium")
        self.standard_tier = PlanPricingTierFactory(
            plan=self.standard, discount_percentage=Decimal("20.00")
        )
        self.premium_tier = PlanPricingTierFactory(plan=self.premium)
        self.product = ProductFactory(
            price=PREMIUM_PRICE,
            is_subscription_enabled=True,
            subscription_plans=[self.standard, self.premium],
        )

    def subscription(self, plan, *, due=True, **kwargs):
        """A paid-for monthly subscription on ``plan``; ``due`` for its renewal."""
        user = UserFactory()
        tier = self.standard_tier if plan == self.standard else self.premium_tier
        return CustomerSubscriptionFactory(
            user=user,
            plan=plan,
            pricing_tier=tier,
            product=self.product,
            originating_order=OrderFactory(user=user, payment_status="paid"),
            billing_cycle_count=1,
            due=due,
            **kwargs,
        )

    def schedule(self, subscription, plan):
        """Change plan at the renewal, as the customer asks for it."""
        tier = self.standard_tier if plan == self.standard else self.premium_tier
        SubscriptionManager(subscription.payment_provider_account).change_plan(
            subscription, plan, tier, mode="at_renewal"
        )
        subscription.refresh_from_db()
        assert subscription.scheduled_plan_change["new_plan_id"] == str(plan.plan_id)
        assert subscription.plan_id != plan.pk
        return dict(subscription.scheduled_plan_change)


@pytest.fixture
def plans():
    return Plans()


# --- the renewal --------------------------------------------------------------


@pytest.mark.parametrize(
    "start, to, price",
    [("standard", "premium", PREMIUM_PRICE), ("premium", "standard", STANDARD_PRICE)],
    ids=["upgrade", "downgrade"],
)
def test_due_renewal_switches_to_the_scheduled_plan_and_charges_its_price(
    plans, gateway, start, to, price
):
    start, to = getattr(plans, start), getattr(plans, to)
    subscription = plans.subscription(start)
    plans.schedule(subscription, to)

    process_due_subscriptions()

    subscription.refresh_from_db()
    assert gateway.taken == [price]
    assert subscription.plan_id == to.pk
    assert subscription.pricing_tier.plan_id == to.pk
    assert subscription.scheduled_plan_change == {}
    renewal = subscription.billing_logs.get(cycle_number=2)
    assert (renewal.status, renewal.total_amount) == ("successful", Money(price, "USD"))


def test_upgrade_asked_for_in_a_trial_is_charged_when_the_trial_ends(plans, gateway):
    """The upgrade waits for the renewal, and that renewal charges the dearer plan."""
    now = timezone.now()
    subscription = plans.subscription(plans.standard, due=False, trialing=True)
    client = APIClient()
    client.force_authenticate(user=subscription.user)
    answer = client.post(
        reverse(
            "subscriptions_api:subscription-change-plan",
            kwargs={"subscription_id": subscription.subscription_id},
        ),
        {
            "new_plan_id": str(plans.premium.plan_id),
            "new_tier_id": str(plans.premium_tier.tier_id),
            "mode": "immediate",
        },
        format="json",
    )
    assert answer.status_code == 200, answer.content
    subscription.refresh_from_db()
    assert subscription.plan_id == plans.standard.pk  # not yet
    assert gateway.attempts == []

    # The trial ends
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        trial_end_date=now - timedelta(minutes=5), next_billing_date=now - timedelta(minutes=5)
    )
    process_due_subscriptions()

    subscription.refresh_from_db()
    assert gateway.taken == [PREMIUM_PRICE]
    assert subscription.plan_id == plans.premium.pk
    assert subscription.status == "active"
    assert subscription.scheduled_plan_change == {}


def _refuse_renewal(plans, subscription, refusal):
    if refusal == "product gone":
        CustomerSubscription.objects.filter(pk=subscription.pk).update(product=None)
    elif refusal == "members only":
        ProductMembershipPolicy.objects.create(
            product=plans.product,
            members_only_mode=ProductMembershipPolicy.MODE_PURCHASE_BLOCKED,
        )


@pytest.mark.parametrize("refusal", ["not due", "product gone", "members only"])
def test_renewal_that_does_not_go_ahead_leaves_the_scheduled_change_waiting(
    plans, gateway, refusal
):
    subscription = plans.subscription(plans.standard, due=refusal != "not due")
    scheduled = plans.schedule(subscription, plans.premium)
    _refuse_renewal(plans, subscription, refusal)

    SubscriptionManager(subscription.payment_provider_account).process_billing_cycle(subscription)

    subscription.refresh_from_db()
    assert gateway.attempts == []
    assert subscription.plan_id == plans.standard.pk
    assert subscription.pricing_tier_id == plans.standard_tier.pk
    assert subscription.scheduled_plan_change == scheduled


# --- the membership that comes with the new plan ---------------------------------


def _tiers(plans):
    """Standard is sold as the Silver membership, premium as Gold."""
    silver = MembershipTier.objects.create(
        name="Silver", slug="silver", rank=1, is_paid=True, subscription_plan=plans.standard
    )
    gold = MembershipTier.objects.create(
        name="Gold", slug="gold", rank=2, is_paid=True, subscription_plan=plans.premium
    )
    return silver, gold


def test_paid_renewal_moves_the_member_onto_the_new_plans_tier(plans, gateway):
    silver, gold = _tiers(plans)
    subscription = plans.subscription(plans.standard)
    assert Membership.objects.get(customer=subscription.user).tier_id == silver.pk
    plans.schedule(subscription, plans.premium)

    SubscriptionManager(subscription.payment_provider_account).process_billing_cycle(subscription)

    membership = Membership.objects.get(customer=subscription.user)
    assert gateway.taken == [PREMIUM_PRICE]
    assert (membership.tier_id, membership.is_active_member) == (gold.pk, True)


def test_declined_renewal_does_not_give_the_dearer_plans_membership(plans, gateway):
    """The new plan, and its tier, come only with a paid cycle; past due keeps the old."""
    silver, _gold = _tiers(plans)
    subscription = plans.subscription(plans.standard)
    plans.schedule(subscription, plans.premium)
    gateway.declines = True

    SubscriptionManager(subscription.payment_provider_account).process_billing_cycle(subscription)

    subscription.refresh_from_db()
    assert subscription.status == "past_due"
    assert gateway.taken == []
    assert Membership.objects.get(customer=subscription.user).tier_id == silver.pk


# --- the daily task -----------------------------------------------------------


def test_daily_task_leaves_platform_billed_subscriptions_to_their_renewal(plans, gateway):
    """Its period has ended, but the renewal has not been charged yet."""
    subscription = plans.subscription(plans.standard)
    scheduled = plans.schedule(subscription, plans.premium)

    process_scheduled_plan_changes()

    subscription.refresh_from_db()
    assert subscription.plan_id == plans.standard.pk
    assert subscription.scheduled_plan_change == scheduled
    assert gateway.attempts == []


def test_daily_task_drops_changes_scheduled_before_1_9_2_for_provider_billed(plans, gateway):
    """A change scheduled before 1.9.2 on a subscription the provider bills: applied here it
    would change the plan in Spwig only, so it is dropped, with a note, not applied."""
    subscription = plans.subscription(
        plans.standard, provider_mode="native", provider_subscription_id="sub_native"
    )
    scheduled = {
        "new_plan_id": str(plans.premium.plan_id),
        "new_tier_id": str(plans.premium_tier.tier_id),
        "change_type": "upgrade",
    }
    CustomerSubscription.objects.filter(pk=subscription.pk).update(scheduled_plan_change=scheduled)

    process_scheduled_plan_changes()

    subscription.refresh_from_db()
    assert subscription.plan_id == plans.standard.pk
    assert subscription.scheduled_plan_change == {}
    dropped = subscription.metadata["dropped_scheduled_change"]
    assert dropped["new_plan_id"] == scheduled["new_plan_id"]
    assert gateway.attempts == []
