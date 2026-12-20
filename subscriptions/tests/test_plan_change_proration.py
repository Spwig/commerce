"""
An immediate plan change is prorated for the whole subscription, once.

The prorated charge covers every seat. A tier billed over another period (monthly to
yearly) can't be prorated into the current one: asked for at once it is refused,
otherwise it waits for the renewal. A subscription the provider bills changes at the
provider right away, so a change at renewal is refused for it. A double submit charges
the upgrade once.
"""

import threading
from datetime import timedelta
from decimal import Decimal

import pytest
from django.db import connection
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from subscriptions.models import CustomerSubscription
from subscriptions.tests.billing_steps import Plans, manager_for
from subscriptions.tests.fake_gateway import fake_gateway
from tests.factories import FAKE_SUBSCRIPTION_PROVIDER_SLUG, PlanPricingTierFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]
real_commits = pytest.mark.django_db(transaction=True)  # for the other connection to see


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def plans():
    return Plans()


def _mid_period(plans, **kwargs):
    """On the standard plan (32.00 a seat), 10 days into a 30-day period."""
    now = timezone.now()
    end = now + timedelta(days=20, hours=1)  # 20 whole days left
    return plans.subscription(
        plans.standard,
        due=False,
        current_period_start=now - timedelta(days=10),
        current_period_end=end,
        next_billing_date=end,
        **kwargs,
    )


def _change_plan(subscription, plan, tier, mode):
    client = APIClient()
    client.force_authenticate(user=subscription.user)
    return client.post(
        reverse(
            "subscriptions_api:subscription-change-plan",
            kwargs={"subscription_id": subscription.subscription_id},
        ),
        {"new_plan_id": str(plan.plan_id), "new_tier_id": str(tier.tier_id), "mode": mode},
        format="json",
    )


def test_immediate_upgrade_is_prorated_for_every_seat(plans, gateway):
    subscription = _mid_period(plans, quantity=10)

    answer = _change_plan(subscription, plans.premium, plans.premium_tier, "immediate")

    assert answer.status_code == 200, answer.content
    # (10 x 40.00 - 10 x 32.00) / 30 days x 20 days left; one seat would be 5.33
    assert gateway.taken == [Decimal("53.33")]
    subscription.refresh_from_db()
    assert subscription.plan_id == plans.premium.pk


# --- a tier billed over another period --------------------------------------------


@pytest.fixture
def yearly(plans):
    """Premium billed yearly. Standard is changed away from at once when it can be."""
    plans.standard.downgrade_behavior = "immediate"
    plans.standard.save()
    return PlanPricingTierFactory(plan=plans.premium, billing_cycle="annual", is_default=False)


def test_change_to_a_tier_billed_over_another_period_is_refused_at_once(plans, gateway, yearly):
    subscription = _mid_period(plans)

    answer = _change_plan(subscription, plans.premium, yearly, "immediate")

    assert answer.status_code == 400
    subscription.refresh_from_db()
    assert subscription.plan_id == plans.standard.pk
    assert subscription.scheduled_plan_change == {}
    assert gateway.attempts == []


def test_change_to_a_tier_billed_over_another_period_waits_for_the_renewal(plans, gateway, yearly):
    subscription = _mid_period(plans)

    answer = _change_plan(subscription, plans.premium, yearly, "auto")

    assert answer.status_code == 200, answer.content
    subscription.refresh_from_db()
    assert subscription.plan_id == plans.standard.pk
    assert subscription.scheduled_plan_change["new_tier_id"] == str(yearly.tier_id)
    assert gateway.attempts == []


# --- billed by the provider ----------------------------------------------------------


def _native(plans):
    plans.standard.provider_plan_mappings = {FAKE_SUBSCRIPTION_PROVIDER_SLUG: "price_standard"}
    plans.standard.save()
    return plans.subscription(
        plans.premium, due=False, provider_mode="native", provider_subscription_id="sub_native"
    )


def test_subscription_the_provider_bills_cannot_change_at_renewal(plans, gateway):
    subscription = _native(plans)

    answer = _change_plan(subscription, plans.standard, plans.standard_tier, "at_renewal")

    assert answer.status_code == 400
    subscription.refresh_from_db()
    assert subscription.plan_id == plans.premium.pk
    assert subscription.scheduled_plan_change == {}
    assert gateway.updated == []


def test_subscription_the_provider_bills_changes_at_the_provider_right_away(plans, gateway):
    """A downgrade, which would wait for the renewal on a platform-billed subscription."""
    subscription = _native(plans)

    answer = _change_plan(subscription, plans.standard, plans.standard_tier, "auto")

    assert answer.status_code == 200, answer.content
    assert [change["plan_id"] for change in gateway.updated] == ["price_standard"]
    subscription.refresh_from_db()
    assert subscription.plan_id == plans.standard.pk
    assert subscription.scheduled_plan_change == {}


# --- submitted twice -----------------------------------------------------------------


def test_upgrade_submitted_twice_is_charged_once(plans, gateway):
    subscription = _mid_period(plans)

    first = _change_plan(subscription, plans.premium, plans.premium_tier, "immediate")
    second = _change_plan(subscription, plans.premium, plans.premium_tier, "immediate")

    assert (first.status_code, second.status_code) == (200, 400)
    assert len(gateway.taken) == 1


@real_commits
def test_upgrade_submitted_twice_at_once_is_charged_once(plans, gateway):
    subscription = _mid_period(plans)
    gateway.seconds_per_charge = 1  # the second submit arrives while the first is charging
    start = threading.Barrier(2)
    outcomes, errors = [], []

    def submit():
        try:
            own = CustomerSubscription.objects.get(pk=subscription.pk)
            manager = manager_for(own)
            start.wait(timeout=30)
            try:
                manager.change_plan(own, plans.premium, plans.premium_tier, mode="immediate")
                outcomes.append("changed")
            except ValueError:
                outcomes.append("refused")
        except Exception as exc:  # noqa: BLE001 - reported below
            errors.append(exc)
        finally:
            connection.close()

    threads = [threading.Thread(target=submit) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=60)
    assert not any(thread.is_alive() for thread in threads)

    assert errors == []
    assert sorted(outcomes) == ["changed", "refused"]
    assert len(gateway.taken) == 1
    subscription.refresh_from_db()
    assert subscription.plan_id == plans.premium.pk
