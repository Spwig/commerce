"""
A charge with no outcome yet is confirmed later under the same key, never charged twice.

A reactivation charge the provider leaves pending (or doesn't answer) keeps the
subscription claimed: canceled, with a note, the customer told not to pay again. The
confirm_unsettled_charge task asks the provider again under the same idempotency key
and amount, 15 minutes after the attempt and then 30, 60, 120 and 240 minutes later.
Paid, the reactivation goes through; refused, it stays canceled; still unknown after the
last round, it is left to staff under "Payment not confirmed". A charge the provider
already reported paid, but that could not be recorded, is settled without asking again.

Until a charge priced for a scheduled plan change has an outcome, the change can't be
cancelled: the repeated attempt may still go through at the new plan's price. And the
trial-end sweep, like the renewal sweep, neither announces nor retries such a cycle.
"""

from datetime import timedelta
from unittest import mock

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from orders.models import Order
from subscriptions.events import SubscriptionEventType
from subscriptions.manager import SubscriptionManager
from subscriptions.models import BillingCycleLog
from subscriptions.tasks import (
    confirm_unsettled_charge,
    process_trial_expirations,
    retry_billing_cycle,
)
from subscriptions.tests.billing_steps import (
    PREMIUM_PRICE,
    STANDARD_PRICE,
    Plans,
    failed_renewal,
    manager_for,
    renew,
    unanswered_renewal,
)
from subscriptions.tests.fake_gateway import fake_gateway
from tests.factories import UserFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

# 15 minutes after the attempt, then 30, 60, 120 and 240 minutes later
BACKOFF_SECONDS = [15 * 60, 30 * 60, 60 * 60, 120 * 60, 240 * 60]


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def plans():
    return Plans()


@pytest.fixture
def scheduled():
    """The confirmations scheduled (there is no worker: a test runs them itself)."""
    with mock.patch.object(confirm_unsettled_charge, "apply_async") as apply_async:
        yield apply_async


@pytest.fixture
def events():
    """The subscription events announced (emails go out from these)."""
    with mock.patch("subscriptions.tasks._emit_fallback_event") as emit:
        yield emit


def _announced(events):
    return [call.args[1] for call in events.call_args_list]


def _recording_fails():
    """The charge goes through, but recording it fails (and is rolled back)."""
    return mock.patch.object(
        SubscriptionManager, "settle_paid_cycle", side_effect=RuntimeError("lost connection")
    )


def _renewal_orders(subscription):
    return Order.objects.filter(user=subscription.user).exclude(
        pk=subscription.originating_order_id
    )


def _unconfirmed_reactivation(plans, gateway, outcome="pending"):
    """Canceled after its period; reactivating it charges, and the charge has no outcome."""
    now = timezone.now()
    subscription = plans.subscription(
        plans.standard,
        status="canceled",
        cancellation_type="immediate",
        canceled_at=now - timedelta(days=2),
        reactivation_deadline=now + timedelta(days=10),
    )
    gateway.answer(outcome)
    with pytest.raises(ValueError) as refusal:
        manager_for(subscription).reactivate_subscription(subscription)
    assert str(refusal.value) == str(SubscriptionManager.UNCONFIRMED_PAYMENT_REASON)
    subscription.refresh_from_db()
    log = subscription.billing_logs.get(cycle_number=2)
    assert log.status == "processing"
    assert (subscription.status, subscription.reactivation_deadline) == ("canceled", None)
    assert "reactivation_unconfirmed" in subscription.metadata
    return subscription, log


def _key(subscription, cycle=2):
    return f"{subscription.subscription_id}:{cycle}"


# --- a reactivation charge with no outcome yet ----------------------------------------


@pytest.mark.parametrize("outcome", ["pending", "unknown", "raises"])
def test_reactivation_charge_confirmed_later_reactivates_it_with_one_payment(
    plans, gateway, scheduled, events, outcome
):
    subscription, log = _unconfirmed_reactivation(plans, gateway, outcome)
    assert scheduled.call_args == mock.call(args=[str(log.pk)], countdown=BACKOFF_SECONDS[0])
    assert SubscriptionEventType.REACTIVATED not in _announced(events)
    gateway.answer("succeeded")  # the provider has an outcome now

    confirm_unsettled_charge(str(log.pk))  # as scheduled

    subscription.refresh_from_db()
    log.refresh_from_db()
    assert gateway.keys == [_key(subscription)] * 2  # the same attempt, asked again
    assert gateway.attempts == [STANDARD_PRICE] * 2
    assert gateway.taken == [STANDARD_PRICE]
    assert log.status == "successful"
    assert (subscription.status, subscription.cancellation_type) == ("active", "none")
    assert subscription.billing_cycle_count == 2
    assert "reactivation_unconfirmed" not in subscription.metadata
    assert _renewal_orders(subscription).count() == 1
    assert log.order.payment_status == "paid"
    assert _announced(events)[-2:] == [
        SubscriptionEventType.PAYMENT_SUCCEEDED,
        SubscriptionEventType.REACTIVATED,
    ]


def test_reactivation_charge_refused_on_confirmation_leaves_it_canceled(
    plans, gateway, scheduled, events
):
    subscription, log = _unconfirmed_reactivation(plans, gateway)
    gateway.answer("declined")

    confirm_unsettled_charge(str(log.pk))

    subscription.refresh_from_db()
    log.refresh_from_db()
    assert gateway.keys == [_key(subscription)] * 2
    assert gateway.taken == []
    assert log.status == "failed"
    assert subscription.status == "canceled"
    assert subscription.billing_cycle_count == 1
    assert "reactivation_unconfirmed" not in subscription.metadata
    assert scheduled.call_count == 1  # only the first confirmation; nothing more to ask
    assert not _renewal_orders(subscription).exists()
    assert SubscriptionEventType.REACTIVATED not in _announced(events)
    assert not subscription.can_reactivate()


def _unanswered_until_the_last_round(plans, gateway, scheduled):
    subscription, log = _unconfirmed_reactivation(plans, gateway)
    for round_number in range(len(BACKOFF_SECONDS)):
        gateway.answer("pending")
        confirm_unsettled_charge(str(log.pk), round_number)
    return subscription, log


def test_charge_still_without_an_outcome_is_asked_again_on_the_backoff(plans, gateway, scheduled):
    subscription, log = _unanswered_until_the_last_round(plans, gateway, scheduled)

    assert [call.kwargs["countdown"] for call in scheduled.call_args_list] == BACKOFF_SECONDS
    assert [call.kwargs["args"] for call in scheduled.call_args_list] == [
        [str(log.pk)],
        *([str(log.pk), round_number] for round_number in range(1, len(BACKOFF_SECONDS))),
    ]
    log.refresh_from_db()
    subscription.refresh_from_db()
    assert log.status == "processing"
    assert gateway.keys == [_key(subscription)] * (1 + len(BACKOFF_SECONDS))
    assert gateway.taken == []
    assert (subscription.status, subscription.reactivation_deadline) == ("canceled", None)


def test_charge_without_an_outcome_after_the_last_round_is_left_for_staff(
    plans, gateway, scheduled, client
):
    _subscription, log = _unanswered_until_the_last_round(plans, gateway, scheduled)
    # 15 minutes on, nobody has settled it
    BillingCycleLog.objects.filter(pk=log.pk).update(
        updated_at=timezone.now() - timedelta(minutes=16)
    )
    client.force_login(UserFactory(staff=True), backend="django.contrib.auth.backends.ModelBackend")

    answer = client.get(
        reverse("subscriptions:filter_customer_subscriptions"),
        {"first-order": "unconfirmed"},
        headers={"X-Requested-With": "XMLHttpRequest"},
    )

    assert answer.status_code == 200
    result = answer.json()
    assert result["count"] == 1
    assert log.subscription.user.email in result["html"]


# --- a charge the provider reported paid, but that could not be recorded --------------


def test_reactivation_charge_reported_paid_is_settled_without_asking_again(
    plans, gateway, scheduled, events
):
    now = timezone.now()
    subscription = plans.subscription(
        plans.standard,
        status="canceled",
        cancellation_type="immediate",
        canceled_at=now - timedelta(days=2),
        reactivation_deadline=now + timedelta(days=10),
    )
    with _recording_fails(), pytest.raises(ValueError):
        manager_for(subscription).reactivate_subscription(subscription)
    log = subscription.billing_logs.get(cycle_number=2)
    assert log.status == "processing"

    confirm_unsettled_charge(str(log.pk))

    subscription.refresh_from_db()
    log.refresh_from_db()
    assert len(gateway.charges) == 1  # not asked again
    assert gateway.taken == [STANDARD_PRICE]
    assert log.status == "successful"
    assert subscription.status == "active"
    assert "reactivation_unconfirmed" not in subscription.metadata
    assert _renewal_orders(subscription).count() == 1


def test_renewal_charge_reported_paid_is_settled_without_asking_again(plans, gateway):
    subscription = plans.subscription(plans.standard)
    with _recording_fails():
        log = renew(subscription)
    assert log.status == "processing"

    outcome = manager_for(subscription).confirm_unsettled_cycle(subscription, log)

    assert outcome == "succeeded"
    subscription.refresh_from_db()
    log.refresh_from_db()
    assert len(gateway.charges) == 1
    assert log.status == "successful"
    assert subscription.billing_cycle_count == 2
    assert _renewal_orders(subscription).count() == 1


# --- the trial-end sweep ----------------------------------------------------------------


def _trial_ended(plans):
    past = timezone.now() - timedelta(minutes=5)
    return plans.subscription(
        plans.standard,
        due=False,
        status="trial",
        trial_end_date=past,
        next_billing_date=past,
    )


def test_trial_end_sweep_neither_announces_nor_retries_an_unsettled_cycle(plans, gateway, events):
    subscription = _trial_ended(plans)

    with mock.patch.object(retry_billing_cycle, "apply_async") as retries:
        with _recording_fails():
            process_trial_expirations()
        process_trial_expirations()  # the next day

    assert subscription.billing_logs.get().status == "processing"
    assert gateway.taken == [STANDARD_PRICE]  # once
    assert events.call_args_list == []
    retries.assert_not_called()
    subscription.refresh_from_db()
    assert subscription.status == "trial"  # not past due: the money may have been taken


def test_trial_end_sweep_retries_a_declined_first_charge(plans, gateway, events):
    """The control for the test above."""
    _trial_ended(plans)
    gateway.answer("declined")

    with mock.patch.object(retry_billing_cycle, "apply_async") as retries:
        process_trial_expirations()

    retries.assert_called_once()


# --- cancelling a scheduled change while its charge has no outcome --------------------


def _cancel_the_change(subscription):
    client = APIClient()
    client.force_authenticate(user=subscription.user)
    return client.post(
        reverse(
            "subscriptions_api:subscription-cancel-scheduled-change",
            kwargs={"subscription_id": subscription.subscription_id},
        ),
        {},
        format="json",
    )


def _priced_for_an_upgrade(plans):
    subscription = plans.subscription(plans.standard)
    plans.schedule(subscription, plans.premium)
    return subscription


def _still_scheduled(subscription, plans):
    subscription.refresh_from_db()
    return subscription.scheduled_plan_change.get("new_plan_id") == str(plans.premium.plan_id)


@pytest.mark.parametrize("outcome", ["unknown", "pending", "exception"])
def test_change_cannot_be_cancelled_while_the_charge_for_it_has_no_answer(plans, gateway, outcome):
    subscription = _priced_for_an_upgrade(plans)
    log = unanswered_renewal(subscription, gateway, outcome)
    assert log.total_amount.amount == PREMIUM_PRICE

    answer = _cancel_the_change(subscription)

    assert answer.status_code == 400
    assert "still being confirmed" in answer.json()["error"]
    assert _still_scheduled(subscription, plans)


def test_change_cannot_be_cancelled_while_the_charge_for_it_is_processing(plans, gateway):
    """Charged, but not recorded."""
    subscription = _priced_for_an_upgrade(plans)
    with _recording_fails():
        assert renew(subscription).status == "processing"

    answer = _cancel_the_change(subscription)

    assert answer.status_code == 400
    assert _still_scheduled(subscription, plans)


def test_change_cannot_be_cancelled_while_a_retry_is_charging_for_it(plans, gateway):
    subscription = _priced_for_an_upgrade(plans)
    log = failed_renewal(subscription, gateway)  # declined
    answers = []
    gateway.during_charge = lambda: answers.append(_cancel_the_change(subscription))

    with mock.patch.object(retry_billing_cycle, "apply_async"):
        retry_billing_cycle(log.pk)

    assert [answer.status_code for answer in answers] == [400]
    subscription.refresh_from_db()
    assert subscription.plan_id == plans.premium.pk  # the retry paid for it
    assert gateway.taken == [PREMIUM_PRICE]


def test_change_can_be_cancelled_after_the_charge_for_it_was_refused(plans, gateway):
    subscription = _priced_for_an_upgrade(plans)
    failed_renewal(subscription, gateway, "declined")

    answer = _cancel_the_change(subscription)

    assert answer.status_code == 200, answer.content
    subscription.refresh_from_db()
    assert subscription.scheduled_plan_change == {}
