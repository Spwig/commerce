"""
A failed renewal is charged again only as a new attempt after a known refusal, only for a
subscription that is still live, and one left for staff doesn't keep access for ever.

- A refusal is an allowlist: known decline codes, or the provider saying so itself
  (``definitive``). Any other failure (a provider error, a 5xx, a reused key) is an
  unknown outcome: the money may have been taken, so it is no failure. Its confirmation
  repeats the attempt under its key, never re-keyed.
- An attempt with no outcome is never repeated to another card: if the customer changed
  card since, it is left for staff.
- A retry skips a subscription canceled, paused or expired since it was scheduled.
- A past-due subscription whose cycle is left for staff gets a grace period end (the
  plan's, or seven days), so access ends if nobody settles it.
- Celery keeps a scheduled retry or confirmation from being handed out twice.
"""

from datetime import timedelta

import pytest
from django.conf import settings
from django.utils import timezone

from membership.models import Membership, MembershipTier
from subscriptions.models import CustomerSubscription
from subscriptions.tasks import (
    CONFIRM_BACKOFF_MINUTES,
    process_grace_period_expirations,
)
from subscriptions.tests.billing_steps import (
    STANDARD_PRICE,
    Plans,
    confirm,
    failed_renewal,
    manager_for,
    older_by,
    renew,
    retry,
    unanswered_renewal,
)
from subscriptions.tests.fake_gateway import fake_gateway
from tests.factories import OrderFactory, PaymentTokenFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def plans():
    return Plans()


def _failure(code, **more):
    return {"status": "failed", "error_code": code, "error_message": "Provider says no", **more}


def _key(subscription, attempt=None):
    key = f"{subscription.subscription_id}:2"
    return f"{key}:attempt{attempt}" if attempt else key


# --- what counts as a refusal -----------------------------------------------------------


@pytest.mark.parametrize(
    "code", ["PROVIDER_ERROR", "api_error", "500", "idempotency_error", "rate_limit"]
)
def test_failure_without_a_known_decline_code_is_repeated_under_its_key(plans, gateway, code):
    subscription = plans.subscription(plans.standard)
    log = unanswered_renewal(subscription, gateway, _failure(code))

    confirm(log)

    assert gateway.keys == [_key(subscription)] * 2
    assert gateway.attempts == [STANDARD_PRICE] * 2


@pytest.mark.parametrize(
    "code",
    ["card_declined", "insufficient_funds", "expired_card", "do_not_honor", "DECLINED"],
)
def test_known_decline_is_tried_again_as_a_new_attempt(plans, gateway, code):
    subscription = plans.subscription(plans.standard)
    log = failed_renewal(subscription, gateway, _failure(code))

    retry(log)

    assert gateway.keys == [_key(subscription), _key(subscription, attempt=2)]


@pytest.mark.parametrize(
    "answer, new_attempt",
    [
        (_failure("something_new", definitive=True), True),
        (_failure("card_declined", definitive=False), False),
    ],
    ids=["final by its own say", "not final by its own say"],
)
def test_provider_may_say_itself_whether_a_failure_is_final(plans, gateway, answer, new_attempt):
    subscription = plans.subscription(plans.standard)
    gateway.answer(answer)
    log = renew(subscription)
    # Final: failed, and retried as a new attempt. Not final: confirmed under its key.
    assert log.status == ("failed" if new_attempt else "processing")

    retry(log) if new_attempt else confirm(log)

    expected = _key(subscription, attempt=2) if new_attempt else _key(subscription)
    assert gateway.keys == [_key(subscription), expected]


# --- the card it is repeated to -------------------------------------------------------------


def _new_card(subscription):
    card = PaymentTokenFactory(
        user=subscription.user, provider_account=subscription.payment_provider_account
    )
    manager_for(subscription).update_payment_method(subscription, card)
    return card


def test_unanswered_charge_is_never_repeated_to_a_new_card(plans, gateway):
    subscription = plans.subscription(plans.standard)
    first_card = subscription.payment_token.gateway_token_id
    log = unanswered_renewal(subscription, gateway)
    _new_card(subscription)

    result = confirm(log)

    assert result == {"status": "too_late"}
    assert [charge["token"] for charge in gateway.charges] == [first_card]
    assert log.status == "processing"  # still unconfirmed: for staff
    subscription.refresh_from_db()
    assert subscription.status == "past_due"
    assert subscription.grace_period_end_date is not None  # left for staff, with an end


def test_after_a_refusal_the_new_card_is_charged(plans, gateway):
    """The control for the test above: nothing was taken, so the next attempt may use it."""
    subscription = plans.subscription(plans.standard)
    log = failed_renewal(subscription, gateway, "declined")
    card = _new_card(subscription)

    retry(log)

    assert gateway.charges[-1]["token"] == card.gateway_token_id
    assert log.status == "successful"


def test_confirmation_is_never_sent_to_a_new_card(plans, gateway):
    """A reactivation charge left pending; the customer changes card meanwhile."""
    from unittest import mock

    from subscriptions.tasks import confirm_unsettled_charge

    now = timezone.now()
    subscription = plans.subscription(
        plans.standard,
        status="canceled",
        cancellation_type="immediate",
        canceled_at=now - timedelta(days=2),
        reactivation_deadline=now + timedelta(days=10),
    )
    gateway.answer("pending")
    with mock.patch.object(confirm_unsettled_charge, "apply_async"):
        with pytest.raises(ValueError):
            manager_for(subscription).reactivate_subscription(subscription)
        log = subscription.billing_logs.get(cycle_number=2)
        _new_card(subscription)

        result = confirm_unsettled_charge(str(log.pk))

    assert result == {"status": "too_late"}
    assert len(gateway.charges) == 1
    log.refresh_from_db()
    assert log.status == "processing"


# --- only a live subscription ----------------------------------------------------------------


@pytest.mark.parametrize("change", ["canceled", "paused", "expired"])
def test_retry_skips_a_subscription_no_longer_live(plans, gateway, change):
    subscription = plans.subscription(plans.standard)
    log = failed_renewal(subscription, gateway, "declined")
    if change == "canceled":
        manager_for(subscription).cancel_subscription(subscription, immediately=True)
    else:  # by staff, or the expiry sweep
        CustomerSubscription.objects.filter(pk=subscription.pk).update(status=change)

    retry(log)

    assert len(gateway.charges) == 1
    assert log.status == "failed"


# --- an end to access while staff look at it --------------------------------------------------


@pytest.mark.parametrize("grace_days, deadline_days", [(0, 7), (3, 3)])
def test_cycle_left_for_staff_gets_a_review_deadline(plans, gateway, grace_days, deadline_days):
    plans.standard.grace_period_days = grace_days
    plans.standard.save()
    subscription = plans.subscription(plans.standard)
    log = unanswered_renewal(subscription, gateway)
    older_by(log, 21)  # too old to repeat (its confirmations were held up)
    before = timezone.now()

    assert confirm(log) == {"status": "too_late"}

    subscription.refresh_from_db()
    assert subscription.status == "past_due"
    end = subscription.grace_period_end_date
    assert before + timedelta(days=deadline_days) <= end
    assert end <= timezone.now() + timedelta(days=deadline_days)


def test_review_deadline_does_not_extend_a_grace_period_already_running(plans, gateway):
    subscription = plans.subscription(plans.standard)
    log = unanswered_renewal(subscription, gateway)
    soon = timezone.now() + timedelta(days=1)
    CustomerSubscription.objects.filter(pk=subscription.pk).update(grace_period_end_date=soon)
    older_by(log, 21)

    confirm(log)

    subscription.refresh_from_db()
    assert subscription.grace_period_end_date == soon


def test_access_ends_when_nobody_settles_the_cycle_left_for_staff(plans, gateway):
    MembershipTier.objects.create(
        name="Silver", slug="silver", is_paid=True, subscription_plan=plans.standard
    )
    subscription = plans.subscription(plans.standard)
    order = OrderFactory(user=subscription.user, payment_status="paid")
    CustomerSubscription.objects.filter(pk=subscription.pk).update(originating_order=order)
    subscription.refresh_from_db()
    subscription.save()  # paid for: a member
    assert Membership.objects.get(customer=subscription.user).is_active_member
    log = unanswered_renewal(subscription, gateway)
    assert Membership.objects.get(customer=subscription.user).is_active_member  # meanwhile
    older_by(log, 21)
    confirm(log)
    # The review period passes and nobody settled it
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        grace_period_end_date=timezone.now() - timedelta(minutes=1)
    )

    process_grace_period_expirations()

    subscription.refresh_from_db()
    assert subscription.status == "canceled"
    assert not Membership.objects.get(customer=subscription.user).is_active_member
    assert len(gateway.charges) == 1


# --- the broker ----------------------------------------------------------------------------------


def test_broker_hands_out_a_scheduled_billing_task_once():
    """A task scheduled further ahead than the visibility timeout is handed to a second
    worker: a retry 8 hours ahead could charge twice."""
    longest_retry = 2**3 * 3600  # the third retry, 8 hours on
    longest_confirmation = max(CONFIRM_BACKOFF_MINUTES) * 60
    timeout = settings.CELERY_BROKER_TRANSPORT_OPTIONS["visibility_timeout"]
    assert timeout > max(longest_retry, longest_confirmation)
