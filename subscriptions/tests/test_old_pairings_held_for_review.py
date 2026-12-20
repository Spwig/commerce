"""
Old-API cheap pairings are held for review at renewal instead of renewing cheaply.

Up to 1.9.1 the subscriptions API let a customer start a subscription, without an order,
on a plan its product isn't sold with; renewals are priced from the product, so a dear
plan renewed at a cheap product's price, with the plan's paid membership. The 1.9.2
migration marks those, once. At renewal a marked subscription whose pairing still stands
is not charged: it is paused (which suspends its paid membership) and held for review,
and the customer can't resume or reactivate it. Once staff fix the pairing and set it
going, it renews and the hold is cleared. Subscriptions made otherwise are not held.
"""

import importlib
from datetime import timedelta
from decimal import Decimal

import pytest
from django.apps import apps as django_apps
from django.urls import reverse
from django.utils import timezone
from djmoney.money import Money
from rest_framework.test import APIClient

from membership.models import Membership, MembershipTier
from subscriptions.models import CustomerSubscription
from subscriptions.tests.billing_steps import renew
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

CHEAP = Decimal("0.50")
MARK = {"offer_review": {"flagged_at": "2026-12-11T00:00:00+00:00", "reason": "test"}}


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def dear_plan(db):
    """A dear plan sold as the paid Gold membership, with the product it is sold with."""
    plan = SubscriptionPlanFactory(name="Dear")
    PlanPricingTierFactory(plan=plan)
    MembershipTier.objects.create(name="Gold", slug="gold", is_paid=True, subscription_plan=plan)
    ProductFactory(price=Decimal("99.00"), is_subscription_enabled=True, subscription_plans=[plan])
    return plan


def _cheap_product(**kwargs):
    return ProductFactory(price=CHEAP, is_subscription_enabled=True, **kwargs)


def _old_api_pairing(plan, product=None, marked=True, **kwargs):
    """Started through the old API (no order) on ``plan`` with a cheap product, renewed
    once (so it has a payment, and the membership), and due again."""
    subscription = CustomerSubscriptionFactory(
        plan=plan,
        pricing_tier=plan.pricing_tiers.get(),
        product=product or _cheap_product(),
        originating_order=None,
        billing_cycle_count=1,
        due=True,
        metadata=dict(MARK) if marked else {},
        **kwargs,
    )
    BillingCycleLogFactory(
        subscription=subscription, cycle_number=1, total_amount=Money(CHEAP, "USD")
    )
    subscription.save()
    return subscription


def _member(subscription):
    membership = Membership.objects.filter(customer=subscription.user).first()
    return membership is not None and membership.is_active_member


def _client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _post(subscription, action):
    return _client(subscription.user).post(
        reverse(
            f"subscriptions_api:subscription-{action}",
            kwargs={"subscription_id": subscription.subscription_id},
        ),
        {},
        format="json",
    )


# --- held at renewal ------------------------------------------------------------------------


def test_marked_cheap_pairing_is_held_at_renewal_not_charged(dear_plan, gateway):
    subscription = _old_api_pairing(dear_plan)
    assert _member(subscription)

    renew(subscription)

    subscription.refresh_from_db()
    assert gateway.attempts == []
    assert subscription.status == "paused"
    assert "held_for_review" in subscription.metadata
    assert subscription.billing_cycle_count == 1
    assert not _member(subscription)  # the paid membership is suspended


def test_customer_cannot_resume_a_held_subscription(dear_plan, gateway):
    subscription = _old_api_pairing(dear_plan)
    renew(subscription)

    answer = _post(subscription, "resume")

    assert answer.status_code == 400
    assert "held for review" in answer.json()["error"]
    subscription.refresh_from_db()
    assert subscription.status == "paused"


def test_customer_cannot_reactivate_a_marked_cheap_pairing(dear_plan, gateway):
    now = timezone.now()
    subscription = _old_api_pairing(
        dear_plan,
        status="canceled",
        cancellation_type="immediate",
        canceled_at=now - timedelta(days=2),
        reactivation_deadline=now + timedelta(days=10),
    )

    answer = _post(subscription, "reactivate")

    assert answer.status_code == 400
    assert gateway.attempts == []
    subscription.refresh_from_db()
    assert subscription.status == "canceled"


def test_staff_fix_the_pairing_and_it_renews_with_the_hold_cleared(dear_plan, gateway):
    subscription = _old_api_pairing(dear_plan)
    renew(subscription)
    # Staff sell the product with that plan, and set the subscription going again
    subscription.product.subscription_plans.add(dear_plan)
    CustomerSubscription.objects.filter(pk=subscription.pk).update(status="active")

    renew(subscription)

    subscription.refresh_from_db()
    assert gateway.taken == [CHEAP]
    assert subscription.status == "active"
    assert "held_for_review" not in subscription.metadata
    assert subscription.billing_cycle_count == 2


# --- not held -------------------------------------------------------------------------------


def _offered_but_unlisted(dear_plan):
    dear_plan.is_public = False
    dear_plan.save()
    return _cheap_product(subscription_plans=[dear_plan])


@pytest.mark.parametrize("case", ["not marked", "offered but unlisted"])
def test_subscription_not_marked_or_on_offer_renews_as_usual(dear_plan, gateway, case):
    if case == "not marked":  # made since 1.9.2, by staff or a store migration
        subscription = _old_api_pairing(dear_plan, marked=False)
    else:
        subscription = _old_api_pairing(dear_plan, product=_offered_but_unlisted(dear_plan))

    renew(subscription)

    subscription.refresh_from_db()
    assert gateway.taken == [CHEAP]
    assert subscription.status == "active"
    assert "held_for_review" not in subscription.metadata


# --- what staff see --------------------------------------------------------------------------


def test_review_filter_lists_subscriptions_held_for_review(dear_plan, gateway, client):
    held = _old_api_pairing(dear_plan)
    renew(held)
    renewed = _old_api_pairing(dear_plan, marked=False)
    renew(renewed)
    client.force_login(UserFactory(staff=True), backend="django.contrib.auth.backends.ModelBackend")

    page = client.get(reverse("admin:subscriptions_customersubscription_changelist"))
    assert '<option value="held">Held for review</option>' in page.content.decode()
    result = client.get(
        reverse("subscriptions:filter_customer_subscriptions"),
        {"first-order": "held"},
        headers={"X-Requested-With": "XMLHttpRequest"},
    ).json()

    assert result["count"] == 1
    assert held.user.email in result["html"]
    assert renewed.user.email not in result["html"]


# --- the migration that marks them ----------------------------------------------------------


def test_migration_marks_only_the_old_api_cheap_pairings(dear_plan):
    migration = importlib.import_module("subscriptions.migrations.0003_flag_old_api_pairings")
    cases = {
        "cheap pairing": (_cheap_product(), {}, True),
        "product not sold as a subscription": (
            ProductFactory(price=CHEAP, subscription_plans=[dear_plan]),
            {},
            True,
        ),
        "started at checkout": (
            _cheap_product(),
            {"originating_order": OrderFactory(payment_status="paid")},
            False,
        ),
        "offered with its product": (_cheap_product(subscription_plans=[dear_plan]), {}, False),
        "offered but unlisted": (_offered_but_unlisted(dear_plan), {}, False),
        "expired": (_cheap_product(), {"status": "expired"}, False),
    }
    rows = {
        name: CustomerSubscriptionFactory(
            plan=dear_plan,
            pricing_tier=dear_plan.pricing_tiers.get(),
            product=product,
            **{"originating_order": None, **extra},
        )
        for name, (product, extra, _marked) in cases.items()
    }

    migration.flag_old_api_pairings(django_apps, None)

    for name, subscription in rows.items():
        subscription.refresh_from_db()
        assert ("offer_review" in subscription.metadata) is cases[name][2], name
