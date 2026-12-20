"""
Billing and the customer's changes never undo each other, and an unrecorded payment is safe.

A copy of a subscription loaded earlier (at the start of a request, or by the billing
sweep) must not write stale billing fields back, nor be charged after the customer
canceled or paused. A row that was set back behind its paid cycle is moved forward,
with no charge and no repeated "payment received". A charge whose outcome could not be
recorded stays "processing": it is never charged or announced as failed again, the
customer sees a plain reason (never an exception), and a reactivation in that state
stays claimed.
"""

from datetime import timedelta
from unittest import mock

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from subscriptions.events import SubscriptionEventType
from subscriptions.manager import SubscriptionManager
from subscriptions.models import CustomerSubscription
from subscriptions.tasks import confirm_unsettled_charge, process_due_subscriptions
from subscriptions.tests.billing_steps import STANDARD_PRICE, Plans, manager_for, renew
from subscriptions.tests.fake_gateway import fake_gateway
from tests.factories import BillingCycleLogFactory, PaymentTokenFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

SECRET = "4711"  # in the text of the exception the fake gateway raises


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def plans():
    return Plans()


@pytest.fixture
def events():
    """The subscription events the billing tasks announce (emails go out from these)."""
    with mock.patch("subscriptions.tasks._emit_fallback_event") as emit:
        yield emit


def _announced(events, event_type):
    return [call for call in events.call_args_list if call.args[1] == event_type]


def _billing(subscription):
    subscription.refresh_from_db()
    return (
        subscription.billing_cycle_count,
        subscription.current_period_start,
        subscription.current_period_end,
        subscription.next_billing_date,
    )


def _recording_fails():
    """The charge goes through, but recording it fails (and is rolled back)."""
    return mock.patch.object(
        SubscriptionManager, "settle_paid_cycle", side_effect=RuntimeError("lost connection")
    )


def _client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


# --- a stale copy -------------------------------------------------------------


@pytest.mark.parametrize("change", ["cancel at period end", "pause", "new card"])
def test_change_saved_from_a_stale_copy_does_not_set_billing_back(plans, gateway, change):
    subscription = plans.subscription(plans.standard)
    stale = CustomerSubscription.objects.get(pk=subscription.pk)  # the request's copy
    renew(subscription)  # billed meanwhile
    billed = _billing(subscription)
    assert billed[0] == 2

    manager = manager_for(stale)
    if change == "cancel at period end":
        manager.cancel_subscription(stale, immediately=False)
    elif change == "pause":
        manager.pause_subscription(stale)
    else:
        card = PaymentTokenFactory(
            user=subscription.user, provider_account=subscription.payment_provider_account
        )
        manager.update_payment_method(stale, card)

    assert _billing(subscription) == billed
    # and the change itself was made
    if change == "cancel at period end":
        assert subscription.cancellation_type == "end_of_period"
    elif change == "pause":
        assert subscription.status == "paused"
    else:
        assert subscription.payment_token_id == card.pk


@pytest.mark.parametrize("change", ["cancel now", "cancel at period end", "pause"])
def test_subscription_changed_after_the_sweep_selected_it_is_not_charged(plans, gateway, change):
    subscription = plans.subscription(plans.standard)
    selected = CustomerSubscription.objects.get(pk=subscription.pk)  # the sweep's copy
    manager = manager_for(subscription)
    if change == "pause":
        manager.pause_subscription(subscription)
    else:
        manager.cancel_subscription(subscription, immediately=change == "cancel now")

    assert manager_for(selected).process_billing_cycle(selected) is None

    assert gateway.attempts == []
    assert not subscription.billing_logs.exists()


def test_row_set_back_behind_its_paid_cycle_moves_forward_without_a_charge_or_emails(
    plans, gateway, events
):
    subscription = plans.subscription(plans.standard)
    before = _billing(subscription)
    log = renew(subscription)
    paid = _billing(subscription)
    order = log.order_id
    # A stale save (before 1.9.2) wrote the old billing fields back
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        billing_cycle_count=before[0],
        current_period_start=before[1],
        current_period_end=before[2],
        next_billing_date=before[3],
    )

    for _ in range(2):  # hourly
        process_due_subscriptions()

    assert gateway.attempts == [STANDARD_PRICE]  # the first, paid charge only
    assert _billing(subscription) == paid
    assert subscription.next_billing_date > timezone.now()
    assert events.call_args_list == []
    log.refresh_from_db()
    assert log.order_id == order  # no second order for the cycle


# --- a payment that was not recorded ------------------------------------------


def test_charge_that_could_not_be_recorded_is_left_processing_and_never_charged_again(
    plans, gateway, events
):
    subscription = plans.subscription(plans.standard)

    with _recording_fails():
        process_due_subscriptions()
    process_due_subscriptions()  # an hour later

    log = subscription.billing_logs.get()
    assert log.status == "processing"
    assert gateway.attempts == [STANDARD_PRICE]
    assert log.error_message == str(SubscriptionManager.UNCONFIRMED_PAYMENT_REASON)
    assert "lost connection" in log.billing_breakdown["error_detail"]  # for staff
    subscription.refresh_from_db()
    assert subscription.status == "active"  # not past due: the money may have been taken


def test_no_failure_is_announced_while_a_cycle_is_processing(plans, gateway, events):
    """Another worker is charging the cycle: the sweep neither charges nor announces it."""
    subscription = plans.subscription(plans.standard)  # due for cycle 2
    BillingCycleLogFactory(subscription=subscription, cycle_number=2, status="processing")

    process_due_subscriptions()

    assert gateway.attempts == []
    assert events.call_args_list == []


def test_charge_that_could_not_be_recorded_is_not_announced_as_failed(plans, gateway, events):
    plans.subscription(plans.standard)

    with _recording_fails():
        process_due_subscriptions()

    assert gateway.taken == [STANDARD_PRICE]
    assert _announced(events, SubscriptionEventType.PAYMENT_FAILED) == []


def test_customer_sees_a_plain_reason_for_a_charge_that_raised(plans, gateway, events):
    """A charge that raised may have been sent: not a failure, but being confirmed."""
    subscription = plans.subscription(plans.standard)
    gateway.answer("raises")

    with mock.patch.object(confirm_unsettled_charge, "apply_async") as scheduled:
        process_due_subscriptions()

    log = subscription.billing_logs.get()
    assert log.status == "processing"
    scheduled.assert_called_once()  # asked again under the same key
    assert SECRET in log.billing_breakdown["error_detail"]  # kept for staff
    history = _client(subscription.user).get(
        reverse(
            "subscriptions_api:subscription-billing-history",
            kwargs={"subscription_id": subscription.subscription_id},
        )
    )
    assert history.status_code == 200
    (shown,) = history.json()
    assert shown["error_message"] == str(SubscriptionManager.UNCONFIRMED_PAYMENT_REASON)
    assert SECRET not in history.content.decode()
    assert _announced(events, SubscriptionEventType.PAYMENT_FAILED) == []
    subscription.refresh_from_db()
    assert subscription.status == "active"  # not past due: the money may have been taken


def test_reactivation_whose_charge_was_not_recorded_stays_claimed(plans, gateway):
    now = timezone.now()
    subscription = plans.subscription(
        plans.standard,
        status="canceled",
        cancellation_type="immediate",
        canceled_at=now - timedelta(days=2),
        reactivation_deadline=now + timedelta(days=10),
    )
    client = _client(subscription.user)
    url = reverse(
        "subscriptions_api:subscription-reactivate",
        kwargs={"subscription_id": subscription.subscription_id},
    )

    with _recording_fails():
        answer = client.post(url, {}, format="json")

    assert answer.status_code == 400
    assert answer.json()["error"] == str(SubscriptionManager.UNCONFIRMED_PAYMENT_REASON)
    subscription.refresh_from_db()
    assert subscription.status == "canceled"
    assert subscription.reactivation_deadline is None  # claimed: not for the customer to retry
    assert "reactivation_unconfirmed" in subscription.metadata
    assert subscription.billing_logs.get().status == "processing"

    again = client.post(url, {}, format="json")

    assert again.status_code == 400
    assert gateway.attempts == [STANDARD_PRICE]  # never charged twice


@pytest.mark.parametrize("outcome", ["pending", "unknown"])
def test_reactivation_whose_charge_has_no_outcome_yet_stays_claimed(plans, gateway, outcome):
    now = timezone.now()
    subscription = plans.subscription(
        plans.standard,
        status="canceled",
        cancellation_type="immediate",
        canceled_at=now - timedelta(days=2),
        reactivation_deadline=now + timedelta(days=10),
    )
    gateway.answer(outcome)

    answer = _client(subscription.user).post(
        reverse(
            "subscriptions_api:subscription-reactivate",
            kwargs={"subscription_id": subscription.subscription_id},
        ),
        {},
        format="json",
    )

    assert answer.status_code == 400
    assert answer.json()["error"] == str(SubscriptionManager.UNCONFIRMED_PAYMENT_REASON)
    subscription.refresh_from_db()
    assert subscription.status == "canceled"
    assert subscription.reactivation_deadline is None
