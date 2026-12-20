"""
A subscription starts only through checkout, once its order is paid.

Reported against 1.9.1: a signed-in customer with a saved card posted a plan, a pricing
tier, the card and a product to the subscriptions API. Nothing was charged, yet the
subscription was active for a whole cycle and the paid membership sold with the plan
came with it, as often as the customer liked. Pairing a $99 plan with a $0.50 product
was accepted too, and renewals charged $0.50.

That endpoint now refuses everyone, and checkout still starts paid subscriptions.
"""

from decimal import Decimal

import pytest
from django.contrib.auth.models import Group
from rest_framework.test import APIClient

from membership.models import Membership, MembershipTier
from orders.models import Order
from staff_roles.models import StaffRole
from staff_roles.services import invalidate_user_cache
from subscriptions.models import BillingCycleLog, CustomerSubscription
from subscriptions.tests.fake_gateway import fake_gateway
from tests.factories import (
    CustomerSubscriptionFactory,
    PaymentTokenFactory,
    PlanPricingTierFactory,
    ProductFactory,
    SubscriptionPlanFactory,
    UserFactory,
)
from tests.integration.test_payment_retry import (  # noqa: F401
    ADDRESS,
    Shopper,
    method,
    product,
    providers,
    request_limits,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

SUBSCRIPTIONS = "/api/subscriptions/subscriptions/"
PASSWORD_LOGIN = "django.contrib.auth.backends.ModelBackend"  # a session, as in a browser


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def club():
    """A $99 yearly plan sold as the paid Gold membership, with its product."""
    plan = SubscriptionPlanFactory(name="Club", reactivation_period_days=30)
    MembershipTier.objects.create(name="Gold", slug="gold", is_paid=True, subscription_plan=plan)
    tier = PlanPricingTierFactory(plan=plan, annual=True)
    product = ProductFactory(
        digital=True,
        price=Decimal("99.00"),
        status="published",
        is_subscription_enabled=True,
        subscription_plans=[plan],
    )
    return plan, tier, product


def _signed_in(user):
    client = APIClient()
    client.force_login(user, backend=PASSWORD_LOGIN)
    return client


def _staff(**categories):
    user = UserFactory(is_staff=True)
    group = Group.objects.create(name=f"subscription-api-{user.pk}")
    StaffRole.objects.create(group=group, display_name="Staff", permission_categories=categories)
    user.groups.add(group)
    invalidate_user_cache(user)
    return user


def _results(answer):
    assert answer.status_code == 200, answer.content
    data = answer.json()
    return data["results"] if isinstance(data, dict) else data


def _nothing_started(user, gateway):
    assert not CustomerSubscription.objects.exists()
    assert not Membership.objects.filter(customer=user).exists()
    assert gateway.attempts == []
    assert not BillingCycleLog.objects.exists()
    assert not Order.objects.exists()


def test_the_reported_attack_starts_nothing_grants_nothing_and_charges_nothing(
    customer_user, club, gateway
):
    plan, tier, club_product = club
    card = PaymentTokenFactory(user=customer_user)
    sticker = ProductFactory(price=Decimal("0.50"), is_subscription_enabled=True)
    client = _signed_in(customer_user)

    for product_id in (club_product.pk, sticker.pk):  # the plan's own product, and a cheap one
        answer = client.post(
            SUBSCRIPTIONS,
            {
                "plan_id": str(plan.plan_id),
                "pricing_tier_id": str(tier.tier_id),
                "payment_token_id": str(card.token_id),
                "product_id": product_id,
            },
            format="json",
        )
        assert answer.status_code == 403, answer.content
        assert answer.json()["code"] == "subscription_requires_checkout"

    _nothing_started(customer_user, gateway)
    assert _results(client.get(SUBSCRIPTIONS)) == []


@pytest.mark.parametrize("who", ["superuser", "staff who manage payments"])
def test_staff_cannot_start_a_subscription_through_the_api_either(club, gateway, who):
    plan, tier, product = club
    user = UserFactory(staff=True) if who == "superuser" else _staff(payments="full")
    card = PaymentTokenFactory(user=user)
    client = APIClient()
    client.force_authenticate(user=user)

    answer = client.post(
        SUBSCRIPTIONS,
        {
            "plan_id": str(plan.plan_id),
            "pricing_tier_id": str(tier.tier_id),
            "payment_token_id": str(card.token_id),
            "product_id": product.pk,
        },
        format="json",
    )

    assert answer.status_code == 403, answer.content
    assert answer.json()["code"] == "subscription_requires_checkout"
    _nothing_started(user, gateway)


def test_refusal_does_not_depend_on_what_is_sent(customer_user, gateway):
    answer = _signed_in(customer_user).post(SUBSCRIPTIONS, {}, format="json")

    assert answer.status_code == 403
    assert answer.json()["code"] == "subscription_requires_checkout"
    _nothing_started(customer_user, gateway)


def test_visitor_who_is_not_signed_in_is_refused(club, gateway):
    plan, tier, product = club

    answer = APIClient().post(
        SUBSCRIPTIONS,
        {"plan_id": str(plan.plan_id), "pricing_tier_id": str(tier.tier_id)},
        format="json",
    )

    assert answer.status_code in (401, 403)
    assert not CustomerSubscription.objects.exists()


def test_customers_still_read_their_own_subscriptions(customer_user):
    own = CustomerSubscriptionFactory(user=customer_user)
    someone_elses = CustomerSubscriptionFactory()
    client = _signed_in(customer_user)

    listed = _results(client.get(SUBSCRIPTIONS))
    assert [s["subscription_id"] for s in listed] == [str(own.subscription_id)]
    assert client.get(f"{SUBSCRIPTIONS}{own.subscription_id}/").status_code == 200
    assert client.get(f"{SUBSCRIPTIONS}{someone_elses.subscription_id}/").status_code == 404


# --- checkout, the way in ------------------------------------------------------


@pytest.fixture
def shopper(customer_user, product, method, django_capture_on_commit_callbacks):  # noqa: F811
    """A signed-in customer with something to ship in the cart."""
    shopper = Shopper(django_capture_on_commit_callbacks, customer_user)
    shopper.add(product)
    shopper.deliver_to(ADDRESS, method)
    return shopper


def test_checkout_starts_the_paid_subscription_and_its_membership(
    shopper,
    providers,  # noqa: F811
    customer_user,
    club,
):
    plan, tier, club_product = club
    card = PaymentTokenFactory(user=customer_user)
    shopper.add(
        club_product,
        is_subscription=True,
        subscription_plan_id=str(plan.plan_id),
        pricing_tier_id=str(tier.tier_id),
        payment_token_id=str(card.token_id),
    )

    intent = shopper.start_payment(providers[0][0])
    assert not CustomerSubscription.objects.exists()  # ordered, not paid
    shopper.confirm(intent, "good")

    order = Order.objects.get()
    assert order.payment_status == "paid"
    subscription = CustomerSubscription.objects.get()
    assert (subscription.originating_order, subscription.product, subscription.plan) == (
        order,
        club_product,
        plan,
    )
    assert subscription.status == "active"
    membership = Membership.objects.get(customer=customer_user)
    assert membership.is_active_member
    assert membership.subscription_id == subscription.pk
    listed = _results(shopper.client.get(SUBSCRIPTIONS))
    assert [s["subscription_id"] for s in listed] == [str(subscription.subscription_id)]
