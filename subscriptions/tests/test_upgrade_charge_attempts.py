"""
An upgrade's prorated charge follows the same rule as a renewal's.

Refused, the upgrade is not made and the next try is a new attempt with a key of its own.
With no outcome (no answer), the money may have been taken: the next try repeats that
attempt under its key, sending exactly what it sent (amount, card), and it is refused
once the key may be gone (after MAX_REPEAT_AGE) or the card has changed.
"""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework.test import APIClient

from subscriptions.manager import SubscriptionManager
from subscriptions.models import CustomerSubscription
from subscriptions.tests.billing_steps import Plans, manager_for
from subscriptions.tests.fake_gateway import fake_gateway
from tests.factories import PaymentTokenFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def plans():
    return Plans()


def _mid_period(plans):
    """On the standard plan, 20 whole days (and half an hour) left in a 30-day period."""
    now = timezone.now()
    end = now + timedelta(days=20, minutes=30)
    return plans.subscription(
        plans.standard,
        due=False,
        current_period_start=end - timedelta(days=30),
        current_period_end=end,
        next_billing_date=end,
    )


def _upgrade(subscription, plans):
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
            "mode": "immediate",
        },
        format="json",
    )


def _hours_pass(subscription, hours):
    """As if ``hours`` had passed: the period and the attempt move back that much."""
    subscription.refresh_from_db()
    delta = timedelta(hours=hours)
    metadata = dict(subscription.metadata or {})
    attempt = dict(metadata.get("proration_attempt") or {})
    if attempt.get("at"):
        attempt["at"] = (parse_datetime(attempt["at"]) - delta).isoformat()
        metadata["proration_attempt"] = attempt
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        current_period_start=subscription.current_period_start - delta,
        current_period_end=subscription.current_period_end - delta,
        next_billing_date=subscription.next_billing_date - delta,
        metadata=metadata,
    )


def _unanswered_upgrade(plans, gateway):
    subscription = _mid_period(plans)
    gateway.answer("unknown")
    answer = _upgrade(subscription, plans)
    assert answer.status_code == 400
    assert answer.json()["error"] == str(SubscriptionManager.UNCONFIRMED_PAYMENT_REASON)
    subscription.refresh_from_db()
    assert subscription.plan_id == plans.standard.pk
    return subscription


def test_refused_upgrade_charge_is_tried_again_with_a_new_key(plans, gateway):
    subscription = _mid_period(plans)
    gateway.answer("declined")
    assert _upgrade(subscription, plans).status_code == 400

    answer = _upgrade(subscription, plans)

    assert answer.status_code == 200, answer.content
    assert len(set(gateway.keys)) == 2
    subscription.refresh_from_db()
    assert subscription.plan_id == plans.premium.pk


def test_unanswered_upgrade_charge_is_repeated_under_its_key(plans, gateway):
    subscription = _unanswered_upgrade(plans, gateway)

    answer = _upgrade(subscription, plans)

    assert answer.status_code == 200, answer.content
    assert len(set(gateway.keys)) == 1
    subscription.refresh_from_db()
    assert subscription.plan_id == plans.premium.pk


def test_unanswered_upgrade_charge_is_repeated_with_the_amount_it_sent(plans, gateway):
    subscription = _unanswered_upgrade(plans, gateway)
    _hours_pass(subscription, 1)  # a day less of the period is left

    _upgrade(subscription, plans)

    assert len(set(gateway.keys)) == 1
    assert gateway.attempts[1] == gateway.attempts[0]


def test_unanswered_upgrade_charge_is_never_repeated_to_a_new_card(plans, gateway):
    subscription = _unanswered_upgrade(plans, gateway)
    first_card = gateway.charges[0]["token"]
    card = PaymentTokenFactory(
        user=subscription.user, provider_account=subscription.payment_provider_account
    )
    manager_for(subscription).update_payment_method(subscription, card)

    _upgrade(subscription, plans)

    assert [charge["token"] for charge in gateway.charges] in ([first_card], [first_card] * 2)


def test_unanswered_upgrade_charge_is_not_repeated_once_its_key_may_be_gone(plans, gateway):
    subscription = _unanswered_upgrade(plans, gateway)
    _hours_pass(subscription, SubscriptionManager.MAX_REPEAT_AGE.total_seconds() / 3600 + 1)

    answer = _upgrade(subscription, plans)

    assert answer.status_code == 400
    assert "contact the store" in answer.json()["error"]
    assert len(gateway.charges) == 1
    subscription.refresh_from_db()
    assert subscription.plan_id == plans.standard.pk
