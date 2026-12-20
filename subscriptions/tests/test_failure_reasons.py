"""
Customers are told a plain reason for a failed payment, never the provider's own text.

Known decline codes get their own reason ("Your card has insufficient funds."); a refusal
with a code of its own gets a generic one. The provider's text is kept for staff. The same
goes for the billing history, the payment-failed email (its event), retries and dunning,
and a plan upgrade whose prorated charge is refused. A failure with no known refusal (no
code, a provider error) has no outcome yet: the customer is told it is being confirmed,
and no failure is announced.
"""

from unittest import mock

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from subscriptions.events import SubscriptionEventType
from subscriptions.manager import SubscriptionManager
from subscriptions.tasks import confirm_unsettled_charge, process_due_subscriptions
from subscriptions.tests.billing_steps import Plans, dunning, failed_renewal, retry
from subscriptions.tests.fake_gateway import fake_gateway

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

RAW = "Provider raw text 9981: issuer said no (acct 4000-00)"
GENERIC = str(SubscriptionManager.FAILED_PAYMENT_REASON)
BEING_CONFIRMED = str(SubscriptionManager.UNCONFIRMED_PAYMENT_REASON)
REASONS = [
    ("card_declined", "Your card was declined."),
    ("do_not_honor", "Your card was declined."),
    ("insufficient_funds", "Your card has insufficient funds."),
    ("expired_card", "Your card has expired."),
]


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def plans():
    return Plans()


def _refusal(code, **more):
    return {"status": "failed", "error_code": code, "error_message": RAW, **more}


def _history(subscription):
    return _client(subscription.user).get(
        reverse(
            "subscriptions_api:subscription-billing-history",
            kwargs={"subscription_id": subscription.subscription_id},
        )
    )


def _client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.parametrize("code, reason", REASONS)
def test_customer_is_told_a_plain_reason_and_staff_keep_the_providers_text(
    plans, gateway, code, reason
):
    subscription = plans.subscription(plans.standard)
    gateway.answer(_refusal(code))

    with mock.patch("subscriptions.tasks._emit_fallback_event") as events:
        process_due_subscriptions()

    log = subscription.billing_logs.get()
    assert log.error_message == reason
    assert RAW in log.billing_breakdown["error_detail"]
    history = _client(subscription.user).get(
        reverse(
            "subscriptions_api:subscription-billing-history",
            kwargs={"subscription_id": subscription.subscription_id},
        )
    )
    assert history.json()[0]["error_message"] == reason
    assert RAW not in history.content.decode()
    (failed,) = [
        c for c in events.call_args_list if c.args[1] == SubscriptionEventType.PAYMENT_FAILED
    ]
    assert failed.kwargs["error_message"] == reason


def test_refusal_with_a_code_of_its_own_gets_the_generic_reason(plans, gateway):
    subscription = plans.subscription(plans.standard)
    gateway.answer(_refusal("issuer_policy_7", definitive=True))  # final, by its own say

    with mock.patch("subscriptions.tasks._emit_fallback_event"):
        process_due_subscriptions()

    log = subscription.billing_logs.get()
    assert (log.status, log.error_message) == ("failed", GENERIC)
    assert _history(subscription).json()[0]["error_message"] == GENERIC


@pytest.mark.parametrize("code", ["PROVIDER_ERROR", ""])
def test_customer_is_told_a_payment_without_an_outcome_is_being_confirmed(plans, gateway, code):
    """No known refusal: the money may have been taken. No failure email, the billing
    history says it is being confirmed, and staff keep the provider's text."""
    subscription = plans.subscription(plans.standard)
    gateway.answer(_refusal(code))

    with (
        mock.patch("subscriptions.tasks._emit_fallback_event") as events,
        mock.patch.object(confirm_unsettled_charge, "apply_async"),
    ):
        process_due_subscriptions()

    log = subscription.billing_logs.get()
    assert (log.status, log.error_message) == ("processing", BEING_CONFIRMED)
    assert RAW in log.billing_breakdown["error_detail"]
    (shown,) = _history(subscription).json()
    assert (shown["status"], shown["error_message"]) == ("processing", BEING_CONFIRMED)
    assert RAW not in str(shown)
    assert events.call_args_list == []


@pytest.mark.parametrize("recovery", ["retry", "dunning"])
def test_a_recovery_that_fails_tells_the_customer_a_plain_reason(plans, gateway, recovery):
    subscription = plans.subscription(plans.standard)
    log = failed_renewal(subscription, gateway, "declined")
    gateway.answer(_refusal("insufficient_funds"))

    if recovery == "retry":
        retry(log)
    else:
        dunning(subscription, log)

    log.refresh_from_db()
    assert log.error_message == "Your card has insufficient funds."
    assert RAW in log.billing_breakdown["error_detail"]


def test_refused_upgrade_charge_tells_the_customer_a_plain_reason(plans, gateway):
    subscription = plans.subscription(plans.standard, due=False)
    gateway.answer(_refusal("card_declined"))

    answer = _client(subscription.user).post(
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

    assert answer.status_code == 400
    assert answer.json()["error"] == "Your card was declined."
    assert RAW not in answer.content.decode()
    subscription.refresh_from_db()
    assert subscription.plan_id == plans.standard.pk
