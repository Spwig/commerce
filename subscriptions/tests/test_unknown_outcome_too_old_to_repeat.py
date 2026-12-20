"""
An attempt whose outcome is unknown is never repeated once its key may be gone.

Repeating a charge under its idempotency key is safe only while the provider keeps the
key: then it answers for the same attempt. Stripe keeps keys at least 24 hours and then
treats the same key as a new charge. So an attempt with no outcome, first sent more than
MAX_REPEAT_AGE (20 hours) ago, is not asked again by the confirmation (nor by a retry or
dunning, for a failed cycle recorded with an unknown outcome): nothing is sent to the
provider, and it is left for staff under "Payment not confirmed". The age counts from when
the key was first sent, not from the last time it was repeated.
"""

from datetime import timedelta
from unittest import mock

import pytest
from django.urls import reverse
from django.utils import timezone

from subscriptions.manager import SubscriptionManager
from subscriptions.models import BillingCycleLog
from subscriptions.tasks import confirm_unsettled_charge
from subscriptions.tests.billing_steps import (
    Plans,
    confirm,
    dunning,
    failed_renewal,
    manager_for,
    older_by,
    retry,
    unanswered_renewal,
)
from subscriptions.tests.fake_gateway import fake_gateway
from tests.factories import UserFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

LIMIT_HOURS = SubscriptionManager.MAX_REPEAT_AGE.total_seconds() / 3600
TOO_OLD = LIMIT_HOURS + 1
STILL_KEPT = LIMIT_HOURS - 1


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def plans():
    return Plans()


@pytest.fixture
def scheduled():
    with mock.patch.object(confirm_unsettled_charge, "apply_async") as apply_async:
        yield apply_async


@pytest.fixture
def events():
    with mock.patch("subscriptions.tasks._emit_fallback_event") as emit:
        yield emit


@pytest.fixture
def staff(client):
    client.force_login(UserFactory(staff=True), backend="django.contrib.auth.backends.ModelBackend")
    return client


def _payment_not_confirmed(staff):
    answer = staff.get(
        reverse("subscriptions:filter_customer_subscriptions"),
        {"first-order": "unconfirmed"},
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    assert answer.status_code == 200, answer.content
    return answer.json()


def _unanswered_reactivation(plans, gateway):
    """A reactivation whose charge was left pending: processing, the subscription claimed."""
    now = timezone.now()
    subscription = plans.subscription(
        plans.standard,
        status="canceled",
        cancellation_type="immediate",
        canceled_at=now - timedelta(days=2),
        reactivation_deadline=now + timedelta(days=10),
    )
    gateway.answer("pending")
    with pytest.raises(ValueError):
        manager_for(subscription).reactivate_subscription(subscription)
    log = subscription.billing_logs.get(cycle_number=2)
    assert log.status == "processing"
    return subscription, log


def _unanswered_renewal(plans, gateway):
    """A renewal whose charge got no answer: processing, left to its confirmation."""
    subscription = plans.subscription(plans.standard)
    return subscription, unanswered_renewal(subscription, gateway)


def _recorded_as_failed(log):
    """A cycle recorded failed with its outcome unknown (as before unknown outcomes were
    left to be confirmed): retries and dunning still never repeat it too late."""
    BillingCycleLog.objects.filter(pk=log.pk).update(status="failed")
    log.refresh_from_db()


# --- the confirmation of a reactivation charge -------------------------------------------


def test_confirmation_too_late_to_repeat_sends_nothing_and_leaves_it_for_staff(
    plans, gateway, scheduled, events, staff
):
    subscription, log = _unanswered_reactivation(plans, gateway)
    older_by(log, TOO_OLD)  # the confirmations were held up (a worker outage)
    sent = len(gateway.charges)

    result = confirm_unsettled_charge(str(log.pk), 1)

    assert result == {"status": "too_late"}
    assert len(gateway.charges) == sent  # the provider was not asked again
    assert scheduled.call_count == 1  # the first confirmation only: nothing rescheduled
    assert events.call_args_list == []
    log.refresh_from_db()
    subscription.refresh_from_db()
    assert log.status == "processing"
    assert (subscription.status, subscription.reactivation_deadline) == ("canceled", None)
    listed = _payment_not_confirmed(staff)
    assert listed["count"] == 1
    assert subscription.user.email in listed["html"]


def test_manager_says_too_late_without_asking_the_provider(plans, gateway, scheduled):
    subscription, log = _unanswered_reactivation(plans, gateway)
    older_by(log, TOO_OLD)

    outcome = manager_for(subscription).confirm_unsettled_cycle(subscription, log)

    assert outcome == "too_late"
    assert len(gateway.charges) == 1


def test_confirmation_inside_the_window_asks_again_under_the_same_key(plans, gateway, scheduled):
    """The control: a little younger than the limit, it is asked again."""
    subscription, log = _unanswered_reactivation(plans, gateway)
    older_by(log, STILL_KEPT)

    result = confirm_unsettled_charge(str(log.pk), 1)

    assert result == {"status": "succeeded"}
    assert gateway.keys == [f"{subscription.subscription_id}:2"] * 2


# --- the confirmation of a renewal; retries and dunning -------------------------------------


def test_renewal_confirmation_too_late_to_repeat_sends_nothing_and_leaves_it_for_staff(
    plans, gateway, staff
):
    subscription, log = _unanswered_renewal(plans, gateway)
    older_by(log, TOO_OLD)

    result = confirm(log, 1)

    assert result == {"status": "too_late"}
    assert len(gateway.charges) == 1
    assert (log.status, log.retry_count) == ("processing", 0)
    listed = _payment_not_confirmed(staff)
    assert listed["count"] == 1
    assert subscription.user.email in listed["html"]


def test_renewal_confirmation_inside_the_window_repeats_the_attempt(plans, gateway):
    """The control for the test above."""
    subscription, log = _unanswered_renewal(plans, gateway)
    older_by(log, STILL_KEPT)

    confirm(log, 1)

    assert gateway.keys == [f"{subscription.subscription_id}:2"] * 2
    assert log.status == "successful"


def test_retry_too_late_to_repeat_sends_nothing_and_leaves_it_for_staff(plans, gateway, staff):
    subscription, log = _unanswered_renewal(plans, gateway)
    _recorded_as_failed(log)
    older_by(log, TOO_OLD)

    result = retry(log)

    assert result == {"status": "left_for_staff"}
    assert len(gateway.charges) == 1
    assert (log.status, log.retry_count) == ("failed", 0)
    listed = _payment_not_confirmed(staff)
    assert listed["count"] == 1
    assert subscription.user.email in listed["html"]


def test_dunning_never_repeats_an_unanswered_charge_two_days_on(plans, gateway, staff):
    subscription, log = _unanswered_renewal(plans, gateway)
    _recorded_as_failed(log)

    dunning(subscription, log)

    assert len(gateway.charges) == 1
    assert log.status == "failed"
    assert subscription.user.email in _payment_not_confirmed(staff)["html"]


def test_age_counts_from_when_the_key_was_first_sent(plans, gateway):
    """Repeating the attempt does not restart the provider's window for its key."""
    subscription, log = _unanswered_renewal(plans, gateway)
    older_by(log, STILL_KEPT)
    gateway.answer("unknown")
    confirm(log)  # repeated, still no answer
    assert len(gateway.charges) == 2

    older_by(log, 2)  # two more hours: past the limit since the key was first sent
    result = confirm(log, 1)

    assert result == {"status": "too_late"}
    assert len(gateway.charges) == 2


# --- what staff see --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "outcome, hours, listed",
    [
        ("unknown", TOO_OLD, True),
        ("unknown", 1, True),  # unconfirmed past UNSETTLED_AFTER, its confirmation running
        ("unknown", 0, False),  # just sent: its confirmation is 15 minutes away
        ("declined", TOO_OLD, False),  # a refusal is no unconfirmed payment
    ],
)
def test_payment_not_confirmed_lists_unanswered_charges(
    plans, gateway, staff, outcome, hours, listed
):
    subscription = plans.subscription(plans.standard)
    if outcome == "unknown":
        log = unanswered_renewal(subscription, gateway, outcome)
    else:
        log = failed_renewal(subscription, gateway, outcome)
    older_by(log, hours)

    result = _payment_not_confirmed(staff)

    assert (subscription.user.email in result["html"]) is listed
    assert result["count"] == int(listed)
