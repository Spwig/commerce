"""
Reactivating a subscription the provider bills itself (native mode).

Stripe cannot un-cancel, so reactivation creates a new subscription at the provider.
Two requests at once must create only one (or the customer is billed twice). If the
provider fails, the customer keeps the chance to reactivate. A provider that leaves out
the new subscription's dates gets the platform's own, never an empty required field.

The provider is a fake (``fake_gateway``) that keeps what it creates.
"""

import threading
from datetime import timedelta

import pytest
from django.db import connection
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from subscriptions.manager import SubscriptionManager
from subscriptions.models import CustomerSubscription
from subscriptions.tests.fake_gateway import fake_gateway
from tests.factories import (
    FAKE_SUBSCRIPTION_PROVIDER_SLUG,
    CustomerSubscriptionFactory,
    SubscriptionPlanFactory,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]
real_commits = pytest.mark.django_db(transaction=True)  # for the other connection to see


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


def _canceled_native():
    """Canceled two days ago, in a 30-day window; billed monthly by the provider."""
    now = timezone.now()
    plan = SubscriptionPlanFactory(
        reactivation_period_days=30,
        provider_plan_mappings={FAKE_SUBSCRIPTION_PROVIDER_SLUG: "price_club_monthly"},
    )
    return CustomerSubscriptionFactory(
        plan=plan,
        provider_mode="native",
        provider_subscription_id="sub_before",
        status="canceled",
        cancellation_type="immediate",
        canceled_at=now - timedelta(days=2),
        reactivation_deadline=now + timedelta(days=28),
        current_period_start=now - timedelta(days=40),
        current_period_end=now - timedelta(days=10),
        next_billing_date=now - timedelta(days=10),
    )


def _reactivate(subscription):
    client = APIClient()
    client.force_authenticate(user=subscription.user)
    url = reverse(
        "subscriptions_api:subscription-reactivate",
        kwargs={"subscription_id": subscription.subscription_id},
    )
    return client.post(url, {}, format="json")


@real_commits
def test_two_reactivations_at_once_create_one_provider_subscription(gateway):
    subscription = _canceled_native()
    gateway.seconds_per_create = 1  # the second request arrives while the first waits
    start = threading.Barrier(2)
    outcomes, errors = [], []

    def reactivate():
        try:
            own = CustomerSubscription.objects.get(pk=subscription.pk)
            manager = SubscriptionManager(own.payment_provider_account)
            start.wait(timeout=30)
            try:
                manager.reactivate_subscription(own)
                outcomes.append("reactivated")
            except ValueError:
                outcomes.append("refused")
        except Exception as exc:  # noqa: BLE001 - reported below
            errors.append(exc)
        finally:
            connection.close()

    threads = [threading.Thread(target=reactivate) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=60)
    assert not any(thread.is_alive() for thread in threads)

    assert errors == []
    assert sorted(outcomes) == ["reactivated", "refused"]
    assert len(gateway.created) == 1
    subscription.refresh_from_db()
    assert subscription.status == "active"
    assert subscription.provider_subscription_id == "sub_fake_1"
    assert subscription.metadata["previous_provider_subscription_ids"] == ["sub_before"]


def test_provider_error_gives_the_reactivation_window_back(gateway):
    subscription = _canceled_native()
    deadline = subscription.reactivation_deadline
    gateway.creating_fails = True

    failed = _reactivate(subscription)

    assert failed.status_code == 400
    subscription.refresh_from_db()
    assert subscription.status == "canceled"
    assert subscription.reactivation_deadline == deadline
    assert subscription.provider_subscription_id == "sub_before"
    assert gateway.created == []

    # The provider answers again, and the customer can still reactivate
    gateway.creating_fails = False
    answer = _reactivate(subscription)

    assert answer.status_code == 200, answer.content
    subscription.refresh_from_db()
    assert subscription.status == "active"
    assert subscription.provider_subscription_id == "sub_fake_1"
    assert len(gateway.created) == 1


def test_provider_that_leaves_out_the_dates_gets_the_computed_ones(gateway):
    subscription = _canceled_native()
    before = timezone.now()

    answer = _reactivate(subscription)

    assert answer.status_code == 200, answer.content
    after = timezone.now()
    subscription.refresh_from_db()
    assert subscription.status == "active"
    assert before <= subscription.current_period_start <= after
    # One month on, from now
    assert before + timedelta(days=27) < subscription.current_period_end
    assert subscription.current_period_end < after + timedelta(days=32)
    assert subscription.next_billing_date == subscription.current_period_end


def test_provider_dates_are_used_when_given(gateway):
    """The control for the test above."""
    subscription = _canceled_native()
    now = timezone.now().replace(microsecond=0)
    dates = {
        "current_period_start": now - timedelta(hours=1),
        "current_period_end": now + timedelta(days=30, hours=-1),
        "next_billing_date": now + timedelta(days=30, hours=-1),
    }
    gateway.dates = dates

    answer = _reactivate(subscription)

    assert answer.status_code == 200, answer.content
    subscription.refresh_from_db()
    assert {name: getattr(subscription, name) for name in dates} == dates
