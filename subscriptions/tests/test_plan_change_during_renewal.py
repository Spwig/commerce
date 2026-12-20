"""
No plan change rides on a renewal that is due or being charged.

Such a renewal is priced at the current plan. Changing plan then would be free (the
period is over, nothing to prorate) and the next period would start on the dearer plan
at the old price, every period. So an immediate change is refused until the renewal has
gone through, and any other change waits for the renewal after, which charges it. As a
backstop, a cycle that would start a period on another tier than it was priced at is
left for staff instead of settled.
"""

from datetime import timedelta
from unittest import mock

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from subscriptions.models import BillingCycleLog, CustomerSubscription
from subscriptions.tasks import process_due_subscriptions
from subscriptions.tests.billing_steps import PREMIUM_PRICE, STANDARD_PRICE, Plans, renew
from subscriptions.tests.fake_gateway import fake_gateway
from tests.factories import UserFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def plans():
    return Plans()


def _change_plan(subscription, plans, mode):
    client = APIClient()
    client.force_authenticate(user=subscription.user)
    return client.post(
        reverse(
            "subscriptions_api:subscription-change-plan",
            kwargs={"subscription_id": subscription.subscription_id},
        ),
        {
            "new_plan_id": str(plans.premium.plan_id),
            "new_tier_id": str(plans.premium_tier.tier_id),
            "mode": mode,
        },
        format="json",
    )


def _due_and_upgraded_now(plans):
    """Upgrades apply at once (with proration) when nothing stands in the way."""
    plans.premium.upgrade_behavior = "immediate"
    plans.premium.save()
    return plans.subscription(plans.standard)  # its renewal is due


def test_immediate_change_is_refused_while_the_renewal_is_due(plans, gateway):
    subscription = _due_and_upgraded_now(plans)

    answer = _change_plan(subscription, plans, "immediate")

    assert answer.status_code == 400
    assert "renewal is being charged" in answer.json()["error"]
    subscription.refresh_from_db()
    assert subscription.plan_id == plans.standard.pk
    assert subscription.scheduled_plan_change == {}
    assert gateway.attempts == []


def test_change_asked_for_while_the_renewal_is_due_waits_and_is_charged_with_it(plans, gateway):
    subscription = _due_and_upgraded_now(plans)

    answer = _change_plan(subscription, plans, "auto")

    assert answer.status_code == 200, answer.content
    subscription.refresh_from_db()
    assert subscription.plan_id == plans.standard.pk  # not free now
    assert gateway.attempts == []

    renew(subscription)

    subscription.refresh_from_db()
    assert gateway.taken == [PREMIUM_PRICE]  # the renewal charges the new plan
    assert subscription.plan_id == plans.premium.pk


def test_immediate_change_is_refused_while_the_renewal_is_being_charged(plans, gateway):
    subscription = _due_and_upgraded_now(plans)
    answers = []
    gateway.during_charge = lambda: answers.append(_change_plan(subscription, plans, "immediate"))

    renew(subscription)

    assert [answer.status_code for answer in answers] == [400]
    subscription.refresh_from_db()
    assert gateway.taken == [STANDARD_PRICE]
    assert subscription.plan_id == plans.standard.pk
    assert subscription.billing_cycle_count == 2


def test_cycle_that_would_start_on_another_tier_is_left_for_staff(plans, gateway, client):
    """Backstop: the tier changed while the cycle was charged, by a path that got past
    the check (simulated by writing the row)."""
    subscription = plans.subscription(plans.standard)

    def switched_meanwhile():
        CustomerSubscription.objects.filter(pk=subscription.pk).update(
            plan=plans.premium, pricing_tier=plans.premium_tier
        )

    gateway.during_charge = switched_meanwhile

    with mock.patch("subscriptions.tasks._emit_fallback_event") as events:
        process_due_subscriptions()

    log = subscription.billing_logs.get()
    assert gateway.taken == [STANDARD_PRICE]
    assert log.status == "processing"  # paid, for staff to settle
    subscription.refresh_from_db()
    assert subscription.billing_cycle_count == 1  # no period started on the dearer tier
    assert events.call_args_list == []
    # Staff find it under "Payment not confirmed"
    BillingCycleLog.objects.filter(pk=log.pk).update(
        updated_at=timezone.now() - timedelta(minutes=16)
    )
    client.force_login(UserFactory(staff=True), backend="django.contrib.auth.backends.ModelBackend")
    listed = client.get(
        reverse("subscriptions:filter_customer_subscriptions"),
        {"first-order": "unconfirmed"},
        headers={"X-Requested-With": "XMLHttpRequest"},
    ).json()
    assert subscription.user.email in listed["html"]
