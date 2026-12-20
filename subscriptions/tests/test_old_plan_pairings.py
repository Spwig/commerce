"""
Plan and product pairings left by the old API are re-checked, and listed for review.

Up to 1.9.1 the subscriptions API let customers pair any plan with any product, and
renewals are priced from the product. A plan change scheduled to a plan that is no longer
on offer with the product (or no longer shown, unless staff allowed it) is dropped when
it would apply. Staff find these subscriptions, and payments that were never confirmed,
in the subscription list's review filter; ``review_subscription_offers`` lists the
pairings and changes nothing.
"""

from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

from orders.models import Order
from subscriptions.models import BillingCycleLog, CustomerSubscription
from subscriptions.tasks import process_scheduled_plan_changes
from subscriptions.tests.billing_steps import (
    PREMIUM_PRICE,
    STANDARD_PRICE,
    Plans,
    manager_for,
    renew,
)
from subscriptions.tests.fake_gateway import fake_gateway
from tests.factories import (
    BillingCycleLogFactory,
    CustomerSubscriptionFactory,
    OrderFactory,
    PlanPricingTierFactory,
    ProductFactory,
    SubscriptionPlanFactory,
    UserFactory,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

AJAX = {"X-Requested-With": "XMLHttpRequest"}


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def plans():
    return Plans()


# --- a scheduled change is checked again when it would apply ---------------------


@pytest.mark.parametrize("withdrawn", ["no longer offered with the product", "hidden"])
def test_scheduled_change_to_a_plan_no_longer_on_offer_is_dropped_at_renewal(
    plans, gateway, withdrawn
):
    subscription = plans.subscription(plans.standard)
    plans.schedule(subscription, plans.premium)
    if withdrawn == "hidden":
        plans.premium.is_public = False
        plans.premium.save()
    else:
        plans.product.subscription_plans.remove(plans.premium)

    renew(subscription)

    subscription.refresh_from_db()
    assert gateway.taken == [STANDARD_PRICE]
    assert subscription.plan_id == plans.standard.pk
    assert subscription.scheduled_plan_change == {}


def test_hidden_plan_that_staff_scheduled_is_kept_at_renewal(plans, gateway):
    plans.premium.is_public = False
    plans.premium.save()
    subscription = plans.subscription(plans.standard)
    manager_for(subscription).change_plan(
        subscription, plans.premium, plans.premium_tier, mode="at_renewal", unlisted_ok=True
    )

    renew(subscription)

    subscription.refresh_from_db()
    assert gateway.taken == [PREMIUM_PRICE]
    assert subscription.plan_id == plans.premium.pk


def test_daily_task_drops_a_native_change_to_a_plan_not_on_offer(plans, gateway):
    """Scheduled through the old API, to a plan the product was never sold with."""
    elsewhere = SubscriptionPlanFactory(name="Elsewhere")
    tier = PlanPricingTierFactory(plan=elsewhere)
    subscription = plans.subscription(
        plans.standard, provider_mode="native", provider_subscription_id="sub_native"
    )
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        scheduled_plan_change={
            "new_plan_id": str(elsewhere.plan_id),
            "new_tier_id": str(tier.tier_id),
            "change_type": "upgrade",
        }
    )

    process_scheduled_plan_changes()

    subscription.refresh_from_db()
    assert subscription.plan_id == plans.standard.pk
    assert subscription.scheduled_plan_change == {}


# --- the review filter ------------------------------------------------------------


@pytest.fixture
def staff(client):
    client.force_login(UserFactory(staff=True), backend="django.contrib.auth.backends.ModelBackend")
    return client


def _review(staff, value):
    answer = staff.get(
        reverse("subscriptions:filter_customer_subscriptions"),
        {"first-order": value},
        headers=AJAX,
    )
    assert answer.status_code == 200, answer.content
    return answer.json()


def _offered(plans):
    """Sold as the store sells it: a public plan the product is offered with."""
    return plans.subscription(plans.standard, due=False)


def _not_offered(plans):
    """One subscription for each way a plan can be off offer with its product."""
    hidden = SubscriptionPlanFactory(name="Hidden", is_public=False)
    product_gone = plans.subscription(plans.standard, due=False)
    CustomerSubscription.objects.filter(pk=product_gone.pk).update(product=None)  # deleted
    return {
        "product gone": product_gone,
        "product not sold as a subscription": CustomerSubscriptionFactory(
            plan=plans.standard,
            pricing_tier=plans.standard_tier,
            product=ProductFactory(subscription_plans=[plans.standard]),
        ),
        "plan not sold with the product": CustomerSubscriptionFactory(
            plan=SubscriptionPlanFactory(name="Dear"),
            product=ProductFactory(is_subscription_enabled=True, subscription_plans=[]),
        ),
        "plan not public": CustomerSubscriptionFactory(
            plan=hidden,
            product=ProductFactory(is_subscription_enabled=True, subscription_plans=[hidden]),
        ),
    }


def test_review_filter_lists_plans_not_offered_with_their_product(staff, plans):
    offered = _offered(plans)
    listed = _not_offered(plans)

    page = staff.get(reverse("admin:subscriptions_customersubscription_changelist"))
    assert (
        '<option value="plan_not_offered">Plan not offered with its product</option>'
        in page.content.decode()
    )
    result = _review(staff, "plan_not_offered")

    assert result["count"] == len(listed)
    for reason, subscription in listed.items():
        assert subscription.user.email in result["html"], reason
    assert offered.user.email not in result["html"]


def test_review_filter_lists_payments_not_confirmed_for_a_while(staff, plans):
    long_ago = timezone.now() - timedelta(minutes=20)
    rows = {}
    for name, status, updated in [
        ("processing for a while", "processing", long_ago),
        ("retrying for a while", "retrying", long_ago),
        ("processing just now", "processing", None),
        ("failed", "failed", long_ago),
        ("paid", "successful", long_ago),
    ]:
        subscription = CustomerSubscriptionFactory()
        log = BillingCycleLogFactory(subscription=subscription, status=status)
        if updated:
            BillingCycleLog.objects.filter(pk=log.pk).update(updated_at=updated)
        rows[name] = subscription

    page = staff.get(reverse("admin:subscriptions_customersubscription_changelist"))
    assert '<option value="unconfirmed">Payment not confirmed</option>' in page.content.decode()
    result = _review(staff, "unconfirmed")

    listed = {"processing for a while", "retrying for a while"}
    assert result["count"] == len(listed)
    for name, subscription in rows.items():
        assert (subscription.user.email in result["html"]) is (name in listed), name


# --- the review command ------------------------------------------------------------


def _everything():
    return (
        list(CustomerSubscription.objects.order_by("pk").values()),
        list(BillingCycleLog.objects.order_by("pk").values()),
        Order.objects.count(),
    )


def test_review_command_lists_cheap_pairings_and_changes_nothing(plans):
    offered = _offered(plans)
    cheap = CustomerSubscriptionFactory(  # a dear plan on a cheap product it isn't sold with
        plan=SubscriptionPlanFactory(name="Dear"),
        product=ProductFactory(price="0.50", is_subscription_enabled=True, subscription_plans=[]),
    )
    paid_cheap = CustomerSubscriptionFactory(
        plan=cheap.plan,
        product=cheap.product,
        originating_order=OrderFactory(payment_status="paid"),
    )
    ended = CustomerSubscriptionFactory(plan=cheap.plan, product=cheap.product, status="expired")
    before = _everything()

    out = StringIO()
    call_command("review_subscription_offers", stdout=out)
    everything = StringIO()
    call_command("review_subscription_offers", "--all", stdout=everything)

    lines = {line.split("\t")[0]: line for line in out.getvalue().splitlines() if "\t" in line}
    assert set(lines) == {str(cheap.subscription_id), str(paid_cheap.subscription_id)}
    assert "plan not offered with the product" in lines[str(cheap.subscription_id)]
    assert lines[str(cheap.subscription_id)].endswith("no payment recorded")
    assert not lines[str(paid_cheap.subscription_id)].endswith("no payment recorded")
    assert out.getvalue().splitlines()[-1] == "2 subscription(s) to review"
    assert str(offered.subscription_id) not in out.getvalue()
    assert str(ended.subscription_id) not in out.getvalue()
    assert str(ended.subscription_id) in everything.getvalue()
    assert _everything() == before
