"""
A failed renewal is charged again at the plan the customer will be on, with the right key.

A renewal priced for a scheduled upgrade keeps that price on its billing log. If the
charge was declined and the customer then cancels the upgrade, or the upgrade's plan or
tier is withdrawn, a retry or a dunning attempt charges the plan the customer keeps. An
upgrade that still stands is charged and installed.

Each charge after a refusal is a new attempt with a key of its own
(``<subscription>:<cycle>:attemptN``): the first key would only replay the stored decline.
While an attempt's outcome is unknown (no answer, a pending payment) it is no failure: its
confirmation repeats it with the same key and amount, so a charge that went through is
not taken twice.
"""

import pytest
from django.urls import reverse
from djmoney.money import Money
from rest_framework.test import APIClient

from subscriptions.tests.billing_steps import (
    PREMIUM_PRICE,
    STANDARD_PRICE,
    Plans,
    confirm,
    dunning,
    failed_renewal,
    retry,
    unanswered_renewal,
)
from subscriptions.tests.fake_gateway import fake_gateway

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

RECOVERIES = {"retry": lambda subscription, log: retry(log), "dunning": dunning}


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def plans():
    return Plans()


def _declined_upgrade(plans, gateway, outcome="declined"):
    """A due renewal priced for a scheduled upgrade, whose charge failed as ``outcome``
    (or, for "unknown", got no outcome)."""
    subscription = plans.subscription(plans.standard)
    plans.schedule(subscription, plans.premium)
    if outcome == "unknown":
        log = unanswered_renewal(subscription, gateway, outcome)
    else:
        log = failed_renewal(subscription, gateway, outcome)
    assert log.total_amount == Money(PREMIUM_PRICE, "USD")
    assert subscription.plan_id == plans.standard.pk  # the new plan only once paid
    return subscription, log


def _cancel_the_upgrade(subscription, expected=200):
    """The customer backs out of the scheduled change."""
    client = APIClient()
    client.force_authenticate(user=subscription.user)
    answer = client.post(
        reverse(
            "subscriptions_api:subscription-cancel-scheduled-change",
            kwargs={"subscription_id": subscription.subscription_id},
        ),
        {},
        format="json",
    )
    assert answer.status_code == expected, answer.content
    return answer


def _key(subscription, cycle, attempt=None):
    key = f"{subscription.subscription_id}:{cycle}"
    return f"{key}:attempt{attempt}" if attempt else key


# --- re-pricing -----------------------------------------------------------------


@pytest.mark.parametrize("recovery", RECOVERIES)
def test_cancelled_upgrade_is_not_charged_when_the_declined_renewal_is_recovered(
    plans, gateway, recovery
):
    subscription, log = _declined_upgrade(plans, gateway)
    _cancel_the_upgrade(subscription)

    RECOVERIES[recovery](subscription, log)

    subscription.refresh_from_db()
    assert gateway.taken == [STANDARD_PRICE]
    assert log.status == "successful"
    assert log.total_amount == Money(STANDARD_PRICE, "USD")
    assert subscription.plan_id == plans.standard.pk
    assert subscription.pricing_tier_id == plans.standard_tier.pk
    assert subscription.billing_cycle_count == 2


@pytest.mark.parametrize(
    "withdrawal", ["plan deactivated", "tier deactivated", "plan deleted", "tier deleted"]
)
def test_withdrawn_upgrade_is_dropped_and_the_retry_charges_the_current_plan(
    plans, gateway, withdrawal
):
    subscription, log = _declined_upgrade(plans, gateway)
    if withdrawal == "plan deactivated":
        plans.premium.is_active = False
        plans.premium.save()
    elif withdrawal == "tier deactivated":
        plans.premium_tier.is_active = False
        plans.premium_tier.save()
    elif withdrawal == "plan deleted":
        plans.premium.delete()
    else:
        plans.premium_tier.delete()

    retry(log)

    subscription.refresh_from_db()
    assert gateway.taken == [STANDARD_PRICE]
    assert log.status == "successful"
    assert subscription.plan_id == plans.standard.pk
    assert subscription.scheduled_plan_change == {}


@pytest.mark.parametrize("recovery", RECOVERIES)
def test_upgrade_that_still_stands_is_charged_and_installed(plans, gateway, recovery):
    subscription, log = _declined_upgrade(plans, gateway)

    RECOVERIES[recovery](subscription, log)

    subscription.refresh_from_db()
    assert gateway.taken == [PREMIUM_PRICE]
    assert gateway.keys[-1] == _key(subscription, 2, attempt=2)
    assert (subscription.plan_id, subscription.pricing_tier_id) == (
        plans.premium.pk,
        plans.premium_tier.pk,
    )
    assert subscription.scheduled_plan_change == {}


def test_upgrade_whose_charge_had_no_answer_is_confirmed_with_its_first_key(plans, gateway):
    """The first attempt may have taken the money: the same key, the same amount."""
    subscription, log = _declined_upgrade(plans, gateway, outcome="unknown")

    confirm(log)

    subscription.refresh_from_db()
    assert gateway.keys == [_key(subscription, 2)] * 2
    assert gateway.attempts == [PREMIUM_PRICE] * 2
    assert subscription.plan_id == plans.premium.pk


def test_upgrade_cannot_be_cancelled_while_its_charge_has_no_outcome(plans, gateway):
    """An unanswered charge may have gone through at the upgrade's price: backing out is
    refused until it is known, and the confirmation repeats it at that price, same key."""
    subscription, log = _declined_upgrade(plans, gateway, outcome="unknown")

    answer = _cancel_the_upgrade(subscription, expected=400)

    assert "still being confirmed" in answer.json()["error"]
    subscription.refresh_from_db()
    assert subscription.scheduled_plan_change["new_plan_id"] == str(plans.premium.plan_id)

    confirm(log)

    assert gateway.keys == [_key(subscription, 2)] * 2
    assert gateway.attempts == [PREMIUM_PRICE] * 2
    subscription.refresh_from_db()
    assert subscription.plan_id == plans.premium.pk  # paid for, so installed


# --- idempotency keys -------------------------------------------------------------


def test_each_retry_after_a_refusal_is_a_new_attempt_with_its_own_key(plans, gateway):
    subscription = plans.subscription(plans.standard)
    log = failed_renewal(subscription, gateway)
    gateway.answer("declined", "declined", "succeeded")

    for _ in range(3):
        retry(log)

    assert gateway.keys == [
        _key(subscription, 2),
        _key(subscription, 2, attempt=2),
        _key(subscription, 2, attempt=3),
        _key(subscription, 2, attempt=4),
    ]
    assert gateway.taken == [STANDARD_PRICE]
    assert log.status == "successful"


@pytest.mark.parametrize("unknown", ["unknown", "exception", "key in use", "pending"])
def test_confirming_an_unknown_outcome_repeats_the_same_key_and_amount(plans, gateway, unknown):
    subscription = plans.subscription(plans.standard)
    log = unanswered_renewal(subscription, gateway, outcome=unknown)
    gateway.answer(unknown, "succeeded")

    confirm(log)  # still no outcome
    confirm(log, 1)  # the next round

    assert gateway.keys == [_key(subscription, 2)] * 3
    assert gateway.attempts == [STANDARD_PRICE] * 3
    assert gateway.taken == [STANDARD_PRICE]
    assert log.status == "successful"


def test_unknown_outcome_after_a_refusal_keeps_that_attempts_key(plans, gateway):
    subscription = plans.subscription(plans.standard)
    log = failed_renewal(subscription, gateway)  # attempt 1, declined
    gateway.answer("unknown", "succeeded")

    assert retry(log)["status"] == "unconfirmed"  # attempt 2, no answer
    confirm(log)  # attempt 2 again

    assert gateway.keys == [
        _key(subscription, 2),
        _key(subscription, 2, attempt=2),
        _key(subscription, 2, attempt=2),
    ]


def test_dunning_sends_the_attempts_key_and_the_customer(plans, gateway):
    """Dunning runs two days apart, so it never repeats an unanswered attempt: by then
    its key may be gone (see test_unknown_outcome_too_old_to_repeat)."""
    subscription = plans.subscription(plans.standard)
    log = failed_renewal(subscription, gateway)
    gateway.answer("declined", "succeeded")

    for _ in range(2):
        dunning(subscription, log)

    assert gateway.keys == [
        _key(subscription, 2),
        _key(subscription, 2, attempt=2),
        _key(subscription, 2, attempt=3),
    ]
    customer = subscription.payment_token.gateway_customer_id
    assert {charge["metadata"]["customer_id"] for charge in gateway.charges} == {customer}
    assert gateway.taken == [STANDARD_PRICE]
    assert log.status == "successful"
    assert subscription.status == "active"
