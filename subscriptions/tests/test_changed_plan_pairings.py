"""
Subscriptions moved by the 1.9.1 plan change onto a plan the store doesn't sell are held.

Up to 1.9.1 the plan change checked neither the plans a product is sold with nor whether
the plan was public: a $1 sticker subscription could move to the unlisted "Gold" plan and
renew at $1 with Gold's paid membership. Migration 0004 marks those that the engine moved
(a plan change event from the engine, or a prorated upgrade charge) and that are now on a
plan the product isn't sold with, or a non-public one. They are held at renewal and at
recovery, until staff approve the pairing as grandfathered (recorded in the admin history)
or fix it.

The money is counted by a fake gateway (``fake_gateway``); no real one is called.
"""

import importlib
from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.apps import apps as global_apps
from django.contrib.admin.models import LogEntry
from django.urls import reverse
from django.utils import timezone
from djmoney.money import Money

from membership.models import Membership, MembershipTier
from subscriptions.models import BillingCycleLog, CustomerSubscription, SubscriptionWebhookEvent
from subscriptions.tasks import retry_billing_cycle
from subscriptions.tests.billing_steps import no_worker, renew, retry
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

STICKER_PRICE = Decimal("1.00")


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


def _flag():
    """Run migration 0004 on the database as it is."""
    migration = importlib.import_module("subscriptions.migrations.0004_flag_changed_plan_pairings")
    migration.flag_changed_plan_pairings(global_apps, None)


class Shop:
    """A $1 sticker product sold with the sticker club plan, and an unlisted Gold plan with
    a paid membership."""

    def __init__(self):
        self.sticker_club = SubscriptionPlanFactory(name="Sticker club")
        self.sticker_tier = PlanPricingTierFactory(plan=self.sticker_club)
        self.gold = SubscriptionPlanFactory(name="Gold", is_public=False)
        self.gold_tier = PlanPricingTierFactory(plan=self.gold)
        MembershipTier.objects.create(
            name="Gold", slug="gold", is_paid=True, subscription_plan=self.gold
        )
        self.sticker = ProductFactory(
            price=STICKER_PRICE,
            is_subscription_enabled=True,
            subscription_plans=[self.sticker_club],
        )

    def subscription(self, plan, tier, *, changed_by="event", due=True, **kwargs):
        """Bought at checkout; ``changed_by`` the engine's plan change ("event"), a
        prorated upgrade ("proration"), or never moved (None)."""
        user = UserFactory()
        subscription = CustomerSubscriptionFactory(
            user=user,
            plan=plan,
            pricing_tier=tier,
            product=self.sticker,
            originating_order=OrderFactory(user=user, payment_status="paid"),
            billing_cycle_count=1,
            due=due,
            **kwargs,
        )
        if changed_by == "event":
            SubscriptionWebhookEvent.objects.create(
                event_id=f"fallback-{subscription.pk}-plan-upgraded",
                event_type="subscription.plan_upgraded",
                source="fallback",
                subscription=subscription,
                status="processed",
            )
        elif changed_by == "proration":
            CustomerSubscription.objects.filter(pk=subscription.pk).update(
                metadata={"last_proration_charge": {"amount": "10.00"}}
            )
        subscription.refresh_from_db()
        return subscription


@pytest.fixture
def shop():
    return Shop()


def _is_member(subscription):
    membership = Membership.objects.filter(customer=subscription.user).first()
    return bool(membership and membership.is_active_member)


# --- what is marked ------------------------------------------------------------------------


@pytest.mark.parametrize("changed_by", ["event", "proration"])
def test_moved_onto_an_unlisted_plan_its_product_isnt_sold_with_is_held_at_renewal(
    shop, gateway, changed_by
):
    subscription = shop.subscription(shop.gold, shop.gold_tier, changed_by=changed_by)
    _flag()

    with no_worker(retry_billing_cycle):
        assert renew(subscription) is None

    subscription.refresh_from_db()
    assert gateway.attempts == []  # not renewed at $1 with Gold
    assert subscription.status == "paused"
    assert "held_for_review" in subscription.metadata
    assert not _is_member(subscription)


def test_moved_onto_a_non_public_plan_its_product_is_sold_with_is_held(shop, gateway):
    shop.sticker.subscription_plans.add(shop.gold)  # sold with it, but not shown
    subscription = shop.subscription(shop.gold, shop.gold_tier)
    _flag()

    assert renew(subscription) is None

    subscription.refresh_from_db()
    assert gateway.attempts == []
    assert subscription.status == "paused"


@pytest.mark.parametrize(
    "case",
    ["never moved", "moved onto a public plan it is sold with", "expired"],
)
def test_what_is_not_marked(shop, gateway, case):
    if case == "never moved":
        subscription = shop.subscription(shop.gold, shop.gold_tier, changed_by=None)
    elif case == "expired":
        subscription = shop.subscription(shop.gold, shop.gold_tier, status="expired")
    else:
        subscription = shop.subscription(shop.sticker_club, shop.sticker_tier)

    _flag()

    subscription.refresh_from_db()
    assert "offer_review" not in subscription.metadata
    assert not subscription.needs_offer_review()


# --- held at recovery too --------------------------------------------------------------------


def _failed_renewal_before_the_mark(subscription):
    """Its renewal was refused before the store upgraded: a failed cycle to recover."""
    log = BillingCycleLog.objects.create(
        subscription=subscription,
        cycle_number=2,
        billing_date=timezone.now() - timedelta(hours=2),
        base_amount=Money(STICKER_PRICE, "USD"),
        total_amount=Money(STICKER_PRICE, "USD"),
        status="failed",
        billing_breakdown={
            "priced_tier_id": str(subscription.pricing_tier.tier_id),
            "last_attempt": {
                "key": f"{subscription.subscription_id}:2",
                "number": 1,
                "outcome": "declined",
                "at": (timezone.now() - timedelta(hours=2)).isoformat(),
            },
        },
    )
    CustomerSubscription.objects.filter(pk=subscription.pk).update(status="past_due")
    subscription.refresh_from_db()
    return log


def test_marked_pairing_is_held_instead_of_recovered(shop, gateway):
    subscription = shop.subscription(shop.gold, shop.gold_tier)
    log = _failed_renewal_before_the_mark(subscription)
    _flag()

    assert retry(log) == {"status": "held_for_review"}

    subscription.refresh_from_db()
    assert gateway.attempts == []
    assert subscription.status == "paused"
    assert subscription.metadata["held_for_review"]["previous_status"] == "past_due"


# --- approved as grandfathered ----------------------------------------------------------------


def _approve(client, admin_user, subscription):
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")
    return client.post(
        reverse("admin:subscriptions_customersubscription_changelist"),
        {"action": "approve_as_grandfathered", "_selected_action": [subscription.pk], "index": 0},
    )


def test_staff_approve_a_held_pairing_as_grandfathered_and_it_renews_on_it(
    shop, gateway, client, admin_user
):
    subscription = shop.subscription(shop.gold, shop.gold_tier)
    _flag()
    renew(subscription)  # held
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        next_billing_date=timezone.now() - timedelta(days=40)  # held for weeks
    )

    answer = _approve(client, admin_user, subscription)

    assert answer.status_code == 302
    subscription.refresh_from_db()
    assert subscription.status == "active"
    assert "offer_review" not in subscription.metadata
    assert "held_for_review" not in subscription.metadata
    approval = subscription.metadata["grandfathered"]
    assert approval["approved_by"] == admin_user.pk
    assert approval["plan_id"] == str(shop.gold.plan_id)
    entry = LogEntry.objects.get(object_id=str(subscription.pk))
    assert "grandfathered" in entry.get_change_message()
    assert entry.user_id == admin_user.pk

    with no_worker(retry_billing_cycle):
        renew(subscription)

    subscription.refresh_from_db()
    assert gateway.taken == [STICKER_PRICE]  # once, the pairing as approved
    assert subscription.next_billing_date > timezone.now() + timedelta(days=27)


def test_approved_pairing_held_during_recovery_is_charged_again(shop, gateway, client, admin_user):
    subscription = shop.subscription(shop.gold, shop.gold_tier)
    log = _failed_renewal_before_the_mark(subscription)
    _flag()
    retry(log)  # held

    with mock.patch.object(retry_billing_cycle, "apply_async") as retries:
        _approve(client, admin_user, subscription)

    subscription.refresh_from_db()
    assert subscription.status == "past_due"
    assert retries.call_args == mock.call(args=[log.id], countdown=60)


def test_pairing_approved_after_its_grace_deadline_passed_gets_a_new_recovery_window(
    shop, gateway, client, admin_user
):
    subscription = shop.subscription(shop.gold, shop.gold_tier)
    log = _failed_renewal_before_the_mark(subscription)
    _flag()
    retry(log)  # held
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        grace_period_end_date=timezone.now() - timedelta(days=10)  # the hold outlasted it
    )

    with mock.patch.object(retry_billing_cycle, "apply_async") as retries:
        _approve(client, admin_user, subscription)

    subscription.refresh_from_db()
    assert subscription.status == "past_due"
    assert retries.call_args == mock.call(args=[log.id], countdown=60)
    assert subscription.grace_period_end_date is None or (
        subscription.grace_period_end_date > timezone.now()
    )


def test_staff_who_may_only_view_subscriptions_cannot_approve(shop, gateway, client):
    from django.contrib.auth.models import Group

    from staff_roles.models import StaffRole
    from staff_roles.services import invalidate_user_cache

    subscription = shop.subscription(shop.gold, shop.gold_tier)
    _flag()
    renew(subscription)  # held
    clerk = UserFactory(is_staff=True)
    group = Group.objects.create(name="Viewers")
    StaffRole.objects.create(
        group=group,
        display_name="Viewer",
        can_access_admin=True,
        permission_categories={"orders": "view", "payments": "view"},
    )
    clerk.groups.add(group)
    invalidate_user_cache(clerk)
    client.force_login(clerk, backend="django.contrib.auth.backends.ModelBackend")

    client.post(
        reverse("admin:subscriptions_customersubscription_changelist"),
        {"action": "approve_as_grandfathered", "_selected_action": [subscription.pk], "index": 0},
    )

    subscription.refresh_from_db()
    assert subscription.status == "paused"
    assert "grandfathered" not in subscription.metadata
