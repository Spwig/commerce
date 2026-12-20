"""
A subscription is only ever on a plan its product is sold with.

Renewals charge the plan's price for the subscription's product. So neither the cart
nor a plan change may pair a dear plan with a cheap product (up to 1.9.1 a $99 plan on
a $0.50 product renewed at $0.50), and customers only get plans the store shows them;
staff who manage payments may use the others. Both go through the same check, and the
cart's earlier messages are as they were.

An upgrade during a trial, which is not prorated, waits for the renewal that charges it.
"""

import uuid
from decimal import Decimal

import pytest
from django.contrib.auth.models import Group
from django.urls import reverse
from rest_framework.test import APIClient, APIRequestFactory

from cart.serializers import AddToCartSerializer
from staff_roles.models import StaffRole
from staff_roles.services import invalidate_user_cache
from subscriptions.tests.fake_gateway import fake_gateway
from tests.factories import (
    CustomerSubscriptionFactory,
    OrderFactory,
    PlanPricingTierFactory,
    ProductFactory,
    ProductVariantFactory,
    SubscriptionPlanFactory,
    UserFactory,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


class Shelf:
    """A product sold on a standard plan, and the plans around it."""

    def __init__(self):
        self.standard = SubscriptionPlanFactory(name="Standard")
        self.premium = SubscriptionPlanFactory(name="Premium")  # offered, public
        self.unlisted = SubscriptionPlanFactory(name="Unlisted", is_public=False)  # offered
        self.elsewhere = SubscriptionPlanFactory(name="Elsewhere")  # not offered
        # Standard is 20% off the product's price, so every other plan is an upgrade
        self.tiers = {
            plan: PlanPricingTierFactory(
                plan=plan,
                discount_percentage=Decimal("20.00") if plan == self.standard else Decimal("0"),
            )
            for plan in (self.standard, self.premium, self.unlisted, self.elsewhere)
        }
        self.product = ProductFactory(
            price=Decimal("40.00"),
            is_subscription_enabled=True,
            subscription_plans=[self.standard, self.premium, self.unlisted],
        )

    def subscription(self, user, **kwargs):
        """A paid-for subscription of ``user`` to the product on the standard plan."""
        kwargs.setdefault("billing_cycle_count", 1)
        return CustomerSubscriptionFactory(
            user=user,
            plan=self.standard,
            pricing_tier=self.tiers[self.standard],
            product=self.product,
            originating_order=OrderFactory(user=user, payment_status="paid"),
            **kwargs,
        )


@pytest.fixture
def shelf():
    return Shelf()


def _change_plan(user, subscription, plan, tier, mode=None):
    client = APIClient()
    client.force_authenticate(user=user)
    url = reverse(
        "subscriptions_api:subscription-change-plan",
        kwargs={"subscription_id": subscription.subscription_id},
    )
    data = {"new_plan_id": str(plan.plan_id), "new_tier_id": str(tier.tier_id)}
    if mode:
        data["mode"] = mode
    return client.post(url, data, format="json")


def _unchanged(subscription, plan):
    subscription.refresh_from_db()
    return subscription.plan_id == plan.pk and not subscription.scheduled_plan_change


def _staff(**categories):
    user = UserFactory(is_staff=True)
    group = Group.objects.create(name=f"plan-change-{user.pk}")
    StaffRole.objects.create(group=group, display_name="Staff", permission_categories=categories)
    user.groups.add(group)
    invalidate_user_cache(user)
    return user


# --- customers ----------------------------------------------------------------


def test_customer_cannot_move_to_a_plan_the_store_does_not_show(shelf, gateway):
    customer = UserFactory()
    subscription = shelf.subscription(customer)

    answer = _change_plan(customer, subscription, shelf.unlisted, shelf.tiers[shelf.unlisted])

    assert answer.status_code == 400
    assert answer.json()["error"] == "This subscription plan is not available"
    assert _unchanged(subscription, shelf.standard)
    assert gateway.attempts == []


def test_customer_cannot_move_to_a_plan_the_product_is_not_sold_with(shelf, gateway):
    customer = UserFactory()
    subscription = shelf.subscription(customer)

    answer = _change_plan(customer, subscription, shelf.elsewhere, shelf.tiers[shelf.elsewhere])

    assert answer.status_code == 400
    assert answer.json()["error"] == "This plan is not available for this product"
    assert _unchanged(subscription, shelf.standard)
    assert gateway.attempts == []


def test_customer_can_move_to_a_public_plan_the_product_is_sold_with(shelf, gateway):
    """The control for the two above: the same request with a plan that is on offer."""
    customer = UserFactory()
    subscription = shelf.subscription(customer)

    answer = _change_plan(customer, subscription, shelf.premium, shelf.tiers[shelf.premium])

    assert answer.status_code == 200, answer.content
    subscription.refresh_from_db()
    assert subscription.plan_id == shelf.premium.pk
    assert len(gateway.taken) == 1  # the prorated upgrade


# --- staff --------------------------------------------------------------------


def test_staff_who_manage_payments_can_use_a_plan_the_store_does_not_show(shelf, gateway):
    staff = _staff(payments="full")
    subscription = shelf.subscription(staff)

    answer = _change_plan(
        staff, subscription, shelf.unlisted, shelf.tiers[shelf.unlisted], mode="at_renewal"
    )

    assert answer.status_code == 200, answer.content
    subscription.refresh_from_db()
    assert subscription.scheduled_plan_change["new_plan_id"] == str(shelf.unlisted.plan_id)


@pytest.mark.parametrize("categories", [{"payments": "view"}, {"orders": "full"}])
def test_other_staff_cannot_use_a_plan_the_store_does_not_show(shelf, gateway, categories):
    staff = _staff(**categories)
    subscription = shelf.subscription(staff)

    answer = _change_plan(
        staff, subscription, shelf.unlisted, shelf.tiers[shelf.unlisted], mode="at_renewal"
    )

    assert answer.status_code == 400
    assert _unchanged(subscription, shelf.standard)


def test_staff_who_manage_payments_cannot_use_a_plan_the_product_is_not_sold_with(shelf, gateway):
    staff = _staff(payments="full")
    subscription = shelf.subscription(staff)

    answer = _change_plan(
        staff, subscription, shelf.elsewhere, shelf.tiers[shelf.elsewhere], mode="at_renewal"
    )

    assert answer.status_code == 400
    assert _unchanged(subscription, shelf.standard)


# --- trials -------------------------------------------------------------------


def test_upgrade_during_a_trial_waits_for_the_renewal(shelf, gateway):
    customer = UserFactory()
    subscription = shelf.subscription(customer, trialing=True, billing_cycle_count=0)
    assert subscription.provider_mode == "fallback"

    answer = _change_plan(
        customer, subscription, shelf.premium, shelf.tiers[shelf.premium], mode="immediate"
    )

    assert answer.status_code == 200, answer.content
    subscription.refresh_from_db()
    assert subscription.plan_id == shelf.standard.pk
    assert subscription.scheduled_plan_change["new_plan_id"] == str(shelf.premium.plan_id)
    assert subscription.scheduled_plan_change["change_type"] == "upgrade"
    assert gateway.attempts == []


def test_upgrade_outside_a_trial_is_applied_and_prorated_at_once(shelf, gateway):
    """The control for the test above: the same request, not in a trial."""
    customer = UserFactory()
    subscription = shelf.subscription(customer)

    answer = _change_plan(
        customer, subscription, shelf.premium, shelf.tiers[shelf.premium], mode="immediate"
    )

    assert answer.status_code == 200, answer.content
    subscription.refresh_from_db()
    assert subscription.plan_id == shelf.premium.pk
    assert not subscription.scheduled_plan_change
    assert len(gateway.taken) == 1


# --- the cart -----------------------------------------------------------------


def _add_to_cart(product_id, plan_id, user=None, **more):
    request = APIRequestFactory().post("/api/cart/add/")
    request.user = user or UserFactory()
    serializer = AddToCartSerializer(
        data={
            "product_id": product_id,
            "quantity": 1,
            "is_subscription": True,
            "subscription_plan_id": str(plan_id),
            **more,
        },
        context={"request": request},
    )
    serializer.is_valid()
    return serializer


def test_cart_accepts_a_plan_the_product_is_sold_with(shelf):
    serializer = _add_to_cart(shelf.product.pk, shelf.premium.plan_id)

    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data["subscription_plan"] == shelf.premium


@pytest.mark.parametrize(
    "case, field, message",
    [
        ("plan not offered", "subscription_plan_id", "This plan is not available for this product"),
        ("unknown plan", "subscription_plan_id", "Invalid or inactive subscription plan"),
        ("inactive plan", "subscription_plan_id", "Invalid or inactive subscription plan"),
        (
            "not a subscription product",
            "is_subscription",
            "This product does not support subscriptions",
        ),
        ("gift card", "is_subscription", "This product type cannot be sold as a subscription"),
        ("unknown product", "product_id", "Product not found"),
    ],
)
def test_cart_refuses_what_is_not_on_offer_with_the_messages_it_always_gave(
    shelf, case, field, message
):
    product, plan_id = shelf.product.pk, shelf.standard.plan_id
    if case == "plan not offered":
        plan_id = shelf.elsewhere.plan_id
    elif case == "unknown plan":
        plan_id = uuid.uuid4()
    elif case == "inactive plan":
        shelf.standard.is_active = False
        shelf.standard.save()
    elif case == "not a subscription product":
        product = ProductFactory(subscription_plans=[shelf.standard]).pk
    elif case == "gift card":
        product = ProductFactory(
            product_type="gift_card",
            is_subscription_enabled=True,
            subscription_plans=[shelf.standard],
        ).pk
    elif case == "unknown product":
        product = shelf.product.pk + 10_000

    serializer = _add_to_cart(product, plan_id)

    assert not serializer.is_valid()
    assert [str(error) for error in serializer.errors[field]] == [message]


def test_cart_refuses_a_customer_a_plan_the_store_does_not_show(shelf):
    serializer = _add_to_cart(shelf.product.pk, shelf.unlisted.plan_id)

    assert not serializer.is_valid()
    assert [str(error) for error in serializer.errors["subscription_plan_id"]] == [
        "This subscription plan is not available"
    ]


def test_cart_lets_staff_who_manage_payments_use_a_plan_the_store_does_not_show(shelf):
    staff = _staff(payments="full")

    serializer = _add_to_cart(shelf.product.pk, shelf.unlisted.plan_id, user=staff)

    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data["subscription_plan"] == shelf.unlisted


@pytest.mark.parametrize("categories", [{"payments": "view"}, {"orders": "full"}])
def test_cart_refuses_other_staff_a_plan_the_store_does_not_show(shelf, categories):
    serializer = _add_to_cart(shelf.product.pk, shelf.unlisted.plan_id, user=_staff(**categories))

    assert not serializer.is_valid()
    assert "subscription_plan_id" in serializer.errors


def test_cart_refuses_staff_an_unlisted_plan_the_product_is_not_sold_with(shelf):
    shelf.elsewhere.is_public = False
    shelf.elsewhere.save()

    serializer = _add_to_cart(
        shelf.product.pk, shelf.elsewhere.plan_id, user=_staff(payments="full")
    )

    assert not serializer.is_valid()
    assert [str(error) for error in serializer.errors["subscription_plan_id"]] == [
        "This plan is not available for this product"
    ]


# --- inactive pricing tiers and variants --------------------------------------------


def _errors(serializer, field):
    assert not serializer.is_valid()
    return [str(error) for error in serializer.errors[field]]


def test_cart_refuses_an_inactive_pricing_tier(shelf):
    tier = PlanPricingTierFactory(plan=shelf.premium, is_default=False, is_active=False)

    serializer = _add_to_cart(
        shelf.product.pk, shelf.premium.plan_id, pricing_tier_id=str(tier.tier_id)
    )

    assert _errors(serializer, "pricing_tier_id") == [
        "Pricing tier not found or does not belong to selected plan"
    ]


def test_cart_refuses_a_pricing_tier_of_another_plan(shelf):
    serializer = _add_to_cart(
        shelf.product.pk,
        shelf.premium.plan_id,
        pricing_tier_id=str(shelf.tiers[shelf.standard].tier_id),
    )

    assert _errors(serializer, "pricing_tier_id") == [
        "Pricing tier not found or does not belong to selected plan"
    ]


@pytest.mark.parametrize("active", [True, False])
def test_cart_only_accepts_a_variant_that_is_still_sold(shelf, active):
    variant = ProductVariantFactory(product=shelf.product, is_active=active)

    serializer = _add_to_cart(shelf.product.pk, shelf.premium.plan_id, variant_id=variant.pk)

    if active:
        assert serializer.is_valid(), serializer.errors
    else:
        assert _errors(serializer, "variant_id") == ["This product variant is not available"]


def test_cart_refuses_a_variant_of_another_product(shelf):
    variant = ProductVariantFactory()

    serializer = _add_to_cart(shelf.product.pk, shelf.premium.plan_id, variant_id=variant.pk)

    assert _errors(serializer, "variant_id") == ["This product variant is not available"]


def test_cart_uses_the_first_active_tier_when_the_default_is_inactive(shelf):
    shelf.tiers[shelf.premium].is_active = False  # the plan's default tier
    shelf.tiers[shelf.premium].save()
    active = PlanPricingTierFactory(plan=shelf.premium, is_default=False)

    serializer = _add_to_cart(shelf.product.pk, shelf.premium.plan_id)

    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data["pricing_tier"] == active


def test_cart_refuses_a_plan_with_no_active_tier(shelf):
    shelf.tiers[shelf.premium].is_active = False
    shelf.tiers[shelf.premium].save()

    serializer = _add_to_cart(shelf.product.pk, shelf.premium.plan_id)

    assert _errors(serializer, "pricing_tier_id") == ["No pricing tier available for this plan"]


def test_default_tier_is_never_an_inactive_one():
    plan = SubscriptionPlanFactory()
    inactive_default = PlanPricingTierFactory(plan=plan, is_default=True, is_active=False)
    active = PlanPricingTierFactory(plan=plan, is_default=False)
    assert plan.get_default_tier() == active

    active.is_active = False
    active.save()
    assert plan.get_default_tier() is None
    assert inactive_default.is_default  # it is still the default, but not offered


def test_customer_cannot_move_to_an_inactive_pricing_tier(shelf, gateway):
    customer = UserFactory()
    subscription = shelf.subscription(customer)
    tier = PlanPricingTierFactory(plan=shelf.premium, is_default=False, is_active=False)

    answer = _change_plan(customer, subscription, shelf.premium, tier)

    assert answer.status_code == 400
    assert _unchanged(subscription, shelf.standard)
    assert gateway.attempts == []


def test_plan_change_is_refused_for_a_variant_no_longer_sold(shelf, gateway):
    customer = UserFactory()
    variant = ProductVariantFactory(product=shelf.product)
    subscription = shelf.subscription(customer, variant=variant)
    variant.is_active = False
    variant.save()

    answer = _change_plan(customer, subscription, shelf.premium, shelf.tiers[shelf.premium])

    assert answer.status_code == 400
    assert answer.json()["error"] == "This product variant is not available"
    assert _unchanged(subscription, shelf.standard)
    assert gateway.attempts == []


def _plan_tiers(user, plan):
    client = APIClient()
    if user is not None:
        client.force_authenticate(user=user)
    answer = client.get(reverse("subscriptions_api:plan-detail", kwargs={"plan_id": plan.plan_id}))
    assert answer.status_code == 200, answer.content
    return {tier["tier_id"] for tier in answer.json()["pricing_tiers"]}


def test_plan_list_shows_customers_only_active_tiers(shelf):
    plan = shelf.premium
    active = shelf.tiers[plan]
    inactive = PlanPricingTierFactory(plan=plan, is_default=False, is_active=False)

    for customer in (None, UserFactory()):
        assert _plan_tiers(customer, plan) == {str(active.tier_id)}
    assert _plan_tiers(_staff(payments="view"), plan) == {
        str(active.tier_id),
        str(inactive.tier_id),
    }
