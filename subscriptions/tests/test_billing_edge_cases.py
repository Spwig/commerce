"""
Billing edge cases from the final code review of 1.9.2.

Each test names the rule it holds. The money is counted by a fake gateway
(``fake_gateway``); no real one is called.
"""

import threading
from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.db import connection
from django.urls import reverse
from django.utils import timezone
from djmoney.money import Money
from rest_framework.test import APIClient

from subscriptions.events import SubscriptionEventType
from subscriptions.manager import SubscriptionManager
from subscriptions.models import BillingCycleLog, CustomerSubscription
from subscriptions.provider_base import _PROVIDER_REGISTRY
from subscriptions.tasks import (
    CONFIRM_BACKOFF_MINUTES,
    confirm_proration_charge,
    confirm_unsettled_charge,
    process_due_subscriptions,
    process_grace_period_expirations,
    process_subscription_expirations,
    process_trial_expirations,
    retry_billing_cycle,
)
from subscriptions.tests.billing_steps import (
    PREMIUM_PRICE,
    STANDARD_PRICE,
    Plans,
    confirm,
    dunning,
    failed_renewal,
    no_worker,
    older_by,
    renew,
    retry,
    unanswered_renewal,
)
from subscriptions.tests.fake_gateway import fake_gateway
from tests.factories import (
    ComponentRegistryFactory,
    CustomerSubscriptionFactory,
    OrderFactory,
    PlanPricingTierFactory,
    ProductFactory,
    SubscriptionPlanFactory,
    UserFactory,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def plans():
    return Plans()


# --- a cycle that couldn't be priced is never waived ---------------------------------------------


def _cycle_without_a_product(plans):
    """A due renewal whose product is gone: the engine logs a placeholder, at zero."""
    subscription = plans.subscription(plans.standard)
    CustomerSubscription.objects.filter(pk=subscription.pk).update(product=None)
    subscription.refresh_from_db()
    log = renew(subscription)
    assert log.status == "failed" and log.total_amount.amount == 0
    subscription.refresh_from_db()
    return subscription, log


@pytest.mark.parametrize("recovery", ["retry", "dunning"])
def test_cycle_without_a_product_is_left_for_staff_not_waived(plans, gateway, recovery):
    subscription, log = _cycle_without_a_product(plans)

    if recovery == "retry":
        retry(log)
    else:
        dunning(subscription, log)

    log.refresh_from_db()
    subscription.refresh_from_db()
    assert log.status == "failed"  # not "successful" for a charge that never was
    assert subscription.status == "past_due"
    assert subscription.billing_cycle_count == 1  # no period started for free
    assert subscription.grace_period_end_date is not None  # an end, for staff
    assert gateway.attempts == []


def test_older_zero_placeholder_without_a_price_on_record_is_not_waived(plans, gateway):
    """A zero-total failed cycle with no price on record (before 1.9.2) is not a price."""
    subscription, log = _cycle_without_a_product(plans)
    # As logged before 1.9.2: no marker. The product is back, but the cycle never priced.
    BillingCycleLog.objects.filter(pk=log.pk).update(billing_breakdown={})
    CustomerSubscription.objects.filter(pk=subscription.pk).update(product=plans.product)

    retry(log)

    log.refresh_from_db()
    assert log.status == "failed"
    assert gateway.attempts == []


# --- a scheduled change and its renewal: one lock --------------------------------------------------


@pytest.mark.django_db(transaction=True)
def test_change_cancelled_while_its_renewal_is_priced_is_never_cancelled_and_charged(
    plans, gateway
):
    """The renewal reads and prices the scheduled upgrade under the lock that cancelling it
    takes: a cancellation arriving then waits, and is refused while the charge priced for
    it is unconfirmed. It can't succeed while billing goes on to charge the upgrade."""
    subscription = plans.subscription(plans.standard)  # due for its renewal
    plans.schedule(subscription, plans.premium)
    seen = {}

    def cancel():
        try:
            CustomerSubscription.objects.get(pk=subscription.pk).cancel_scheduled_plan_change()
            seen["cancel"] = "cancelled"
        except ValueError:
            seen["cancel"] = "refused"
        finally:
            connection.close()

    read_change = SubscriptionManager._renewal_plan_change

    def read_then_cancel(manager, current):
        change = read_change(manager, current)
        seen["thread"] = threading.Thread(target=cancel)
        seen["thread"].start()
        seen["thread"].join(timeout=2)  # the customer cancels now, while it is priced
        return change

    with mock.patch.object(SubscriptionManager, "_renewal_plan_change", read_then_cancel):
        renew(subscription)
    seen["thread"].join(timeout=30)
    assert not seen["thread"].is_alive()

    subscription.refresh_from_db()
    assert seen["cancel"] == "refused"
    assert gateway.taken == [PREMIUM_PRICE]
    assert subscription.plan_id == plans.premium.pk  # paid for, so installed


# --- a newer scheduled change survives the renewal of an older one --------------------------------


def test_newer_change_scheduled_during_a_renewal_survives_its_settlement(plans, gateway):
    """The renewal of a change to the monthly tier is being charged when the customer asks
    for the yearly tier of the same plan. Settling the paid cycle installs the monthly tier
    and keeps the newer request: they are told apart by the change, not the plan."""
    yearly = PlanPricingTierFactory(plan=plans.premium, billing_cycle="annual")
    subscription = plans.subscription(plans.standard)  # due for its renewal
    plans.schedule(subscription, plans.premium)  # the monthly tier
    manager = SubscriptionManager(subscription.payment_provider_account)
    # Its renewal, priced for that change, is being charged (no outcome yet)
    change = manager._renewal_plan_change(subscription)
    log = BillingCycleLog.objects.create(
        subscription=subscription,
        cycle_number=2,
        billing_date=timezone.now(),
        base_amount=Money(PREMIUM_PRICE, "USD"),
        total_amount=Money(PREMIUM_PRICE, "USD"),
        status="processing",
        billing_breakdown={
            "priced_tier_id": str(plans.premium_tier.tier_id),
            "plan_change": manager._plan_change_record(subscription, change),
        },
    )
    manager.change_plan(subscription, plans.premium, yearly, mode="at_renewal")

    manager.settle_paid_cycle(subscription, log)

    subscription.refresh_from_db()
    assert subscription.pricing_tier_id == plans.premium_tier.pk  # the change paid for
    assert subscription.scheduled_plan_change["new_tier_id"] == str(yearly.tier_id)  # kept


# --- a partial refund is not a refund of the period ------------------------------------------------


def test_reactivation_after_a_goodwill_refund_carries_on_in_the_paid_period(plans, gateway):
    """$1 back on a $40 period: the rest of the period is still paid for. Reactivating
    carries on in it, uncharged, and bills at the period end as before."""
    now = timezone.now()
    subscription = plans.subscription(
        plans.standard,
        due=False,
        status="canceled",
        cancellation_type="immediate",
        canceled_at=now - timedelta(days=1),
        reactivation_deadline=now + timedelta(days=7),
    )
    CustomerSubscription.objects.filter(pk=subscription.pk).update(billing_cycle_count=0)
    subscription.refresh_from_db()
    order = subscription.originating_order
    order.payment_status = "partially_refunded"
    order.amount_paid = Money(Decimal("40.00"), "USD")
    order.amount_refunded = Money(Decimal("1.00"), "USD")
    order.save()
    period_end = subscription.current_period_end

    SubscriptionManager(subscription.payment_provider_account).reactivate_subscription(subscription)

    subscription.refresh_from_db()
    assert subscription.status == "active"
    assert gateway.attempts == []
    assert subscription.current_period_end == period_end
    assert subscription.next_billing_date == period_end


def test_reactivation_after_refunding_the_whole_amount_charges(plans, gateway):
    """Refunded in full, whatever the status says: the period is unpaid."""
    now = timezone.now()
    subscription = plans.subscription(
        plans.standard,
        due=False,
        status="canceled",
        cancellation_type="immediate",
        canceled_at=now - timedelta(days=1),
        reactivation_deadline=now + timedelta(days=7),
    )
    CustomerSubscription.objects.filter(pk=subscription.pk).update(billing_cycle_count=0)
    subscription.refresh_from_db()
    order = subscription.originating_order
    order.payment_status = "partially_refunded"
    order.amount_paid = Money(Decimal("40.00"), "USD")
    order.amount_refunded = Money(Decimal("40.00"), "USD")
    order.save()

    SubscriptionManager(subscription.payment_provider_account).reactivate_subscription(subscription)

    assert len(gateway.taken) == 1


# --- a charge with no outcome is no failure ----------------------------------------------------


@pytest.fixture
def events():
    """The subscription events announced (the payment-failed email goes out from these)."""
    with mock.patch("subscriptions.tasks._emit_fallback_event") as emit:
        yield emit


@pytest.fixture
def scheduled():
    """The confirmations scheduled (there is no worker: a test runs them with ``confirm``)."""
    with mock.patch.object(confirm_unsettled_charge, "apply_async") as apply_async:
        yield apply_async


@pytest.fixture
def retries():
    """The retries scheduled."""
    with mock.patch.object(retry_billing_cycle, "apply_async") as apply_async:
        yield apply_async


def _announced(events):
    return [call.args[1] for call in events.call_args_list]


BEING_CONFIRMED = str(SubscriptionManager.UNCONFIRMED_PAYMENT_REASON)


@pytest.mark.parametrize("outcome", ["unknown", "pending", "exception", "raises"])
def test_renewal_without_an_outcome_is_not_failed_and_sends_no_failure_email(
    plans, gateway, events, scheduled, retries, outcome
):
    """No answer, pending, a provider error, or the call raised: the money may have been
    taken. The cycle is left processing, "being confirmed", with no PAYMENT_FAILED (the
    failure email) and the subscription not past due; its confirmation is scheduled."""
    subscription = plans.subscription(plans.standard)
    gateway.answer(outcome)

    process_due_subscriptions()

    log = subscription.billing_logs.get(cycle_number=2)
    subscription.refresh_from_db()
    assert (log.status, log.error_message) == ("processing", BEING_CONFIRMED)
    assert log.billing_breakdown["last_attempt"]["outcome"] == "unknown"
    assert SubscriptionEventType.PAYMENT_FAILED not in _announced(events)
    assert subscription.status == "active"
    assert scheduled.call_args == mock.call(args=[str(log.pk)], countdown=15 * 60)
    retries.assert_not_called()  # confirmed under its key, not retried


def test_billing_history_shows_a_charge_without_an_outcome_as_being_confirmed(
    plans, gateway, scheduled, client, admin_user
):
    """The customer's account page and the staff's subscription page both show it as
    processing, with the "being confirmed" reason, and never as failed."""
    subscription = plans.subscription(plans.standard)
    unanswered_renewal(subscription, gateway)
    confirming = "The payment could not be confirmed yet."  # before the escaped apostrophe

    client.force_login(subscription.user, backend="django.contrib.auth.backends.ModelBackend")
    page = client.get(reverse("accounts:subscription_detail", args=[subscription.subscription_id]))
    assert page.status_code == 200
    html = page.content.decode()
    assert "subscription-billing-badge--processing" in html
    assert "subscription-billing-badge--failed" not in html
    assert confirming in html

    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")
    page = client.get(
        reverse("admin:subscriptions_customersubscription_change", args=[subscription.pk])
    )
    assert page.status_code == 200
    html = page.content.decode()
    assert "Processing" in html
    assert confirming in html


def test_refusal_found_by_the_confirmation_is_announced_and_retried(
    plans, gateway, events, retries
):
    subscription = plans.subscription(plans.standard)
    log = unanswered_renewal(subscription, gateway)
    gateway.answer("declined")

    assert confirm(log) == {"status": "declined"}

    subscription.refresh_from_db()
    assert log.status == "failed"
    assert log.error_message == "Your card was declined."
    assert subscription.status == "past_due"
    assert _announced(events) == [SubscriptionEventType.PAYMENT_FAILED]
    assert retries.call_args == mock.call(args=[log.id], countdown=3600)  # as at the time


def test_payment_found_by_the_confirmation_is_announced_as_paid_only(plans, gateway, events):
    subscription = plans.subscription(plans.standard)
    log = unanswered_renewal(subscription, gateway)
    gateway.answer("succeeded")

    assert confirm(log) == {"status": "succeeded"}

    subscription.refresh_from_db()
    assert log.status == "successful"
    assert subscription.billing_cycle_count == 2
    assert _announced(events) == [SubscriptionEventType.PAYMENT_SUCCEEDED]
    assert gateway.keys == [f"{subscription.subscription_id}:2"] * 2  # the same attempt


def test_dunning_attempt_without_an_outcome_sends_no_failure_email(
    plans, gateway, events, scheduled, retries
):
    subscription = plans.subscription(plans.standard)
    log = failed_renewal(subscription, gateway)  # declined: dunning charges it again
    gateway.answer("unknown")

    dunning(subscription, log)

    assert (log.status, log.error_message) == ("processing", BEING_CONFIRMED)
    assert _announced(events) == []
    scheduled.assert_called_once()

    gateway.answer("declined")  # the confirmation finds it refused
    confirm(log)

    assert log.status == "failed"
    assert _announced(events) == [SubscriptionEventType.PAYMENT_FAILED]
    retries.assert_not_called()  # dunning charges it again on its own interval


def test_retry_without_an_outcome_is_confirmed_then_retried_if_refused(
    plans, gateway, events, scheduled, retries
):
    subscription = plans.subscription(plans.standard)
    log = failed_renewal(subscription, gateway)  # declined
    gateway.answer("unknown")

    assert retry(log)["status"] == "unconfirmed"

    assert (log.status, log.error_message) == ("processing", BEING_CONFIRMED)
    scheduled.assert_called_once()
    gateway.answer("declined")
    confirm(log)

    assert log.status == "failed"
    # A refused retry is not announced (as at the time); the next one is scheduled
    assert _announced(events) == []
    assert retries.call_args == mock.call(args=[log.id], countdown=2**log.retry_count * 3600)


def test_renewal_still_without_an_outcome_after_the_last_round_gets_an_end_for_staff(
    plans, gateway, events
):
    """Never confirmed: past due, with the review deadline, still not announced as failed."""
    subscription = plans.subscription(plans.standard)
    log = unanswered_renewal(subscription, gateway)
    gateway.answer(*["pending"] * len(CONFIRM_BACKOFF_MINUTES))
    for round_number in range(1, len(CONFIRM_BACKOFF_MINUTES) + 1):
        confirm(log, round_number)

    subscription.refresh_from_db()
    assert log.status == "processing"
    assert subscription.status == "past_due"
    assert subscription.grace_period_end_date is not None
    assert SubscriptionEventType.PAYMENT_FAILED not in _announced(events)


def test_staff_can_open_and_save_a_subscription_with_paid_cycles(
    plans, gateway, client, admin_user
):
    """The staff's subscription page lists its billing cycles (it crashed on any billing
    log), and saving the page leaves them as they were."""
    from subscriptions.tests.test_admin_change_form import _scrape_form_data

    subscription = plans.subscription(plans.standard)
    assert renew(subscription).status == "successful"
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")
    url = reverse("admin:subscriptions_customersubscription_change", args=[subscription.pk])

    page = client.get(url)

    assert page.status_code == 200
    assert "Successful" in page.content.decode()
    data = _scrape_form_data(page.content.decode(), "customersubscription_form")
    data["_continue"] = "1"
    saved = client.post(url, data)
    assert saved.status_code == 302, saved.content.decode()[:2000]
    log = subscription.billing_logs.get(cycle_number=2)
    assert (log.status, log.total_amount) == ("successful", Money(STANDARD_PRICE, "USD"))


# --- a provider that keeps idempotency keys briefly -------------------------------------------
#
# A repeat under a key the provider has forgotten is a new charge. A provider may say how
# long it keeps a key (IDEMPOTENCY_KEY_WINDOW_SECONDS on its class); an attempt with no
# outcome is then repeated only up to that window, less a fifth (at most an hour).

KEY_WINDOW = 5 * 3600  # as PayPal Checkout declares
REPEAT_HOURS = 4  # its window, less an hour


def _keeps_keys_for(gateway, seconds):
    return mock.patch.object(type(gateway), "IDEMPOTENCY_KEY_WINDOW_SECONDS", seconds, create=True)


@pytest.fixture
def short_window(gateway):
    with _keeps_keys_for(gateway, KEY_WINDOW):
        yield gateway


def _payment_not_confirmed(client, admin_user):
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")
    answer = client.get(
        reverse("subscriptions:filter_customer_subscriptions"),
        {"first-order": "unconfirmed"},
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    assert answer.status_code == 200, answer.content
    return answer.json()["html"]


@pytest.mark.parametrize(
    "window, limit",
    [
        (None, SubscriptionManager.MAX_REPEAT_AGE),  # says nothing: 20 hours
        (KEY_WINDOW, timedelta(hours=REPEAT_HOURS)),
        (10 * 60, timedelta(minutes=8)),  # less a fifth
        (30 * 24 * 3600, SubscriptionManager.MAX_REPEAT_AGE),  # never longer than 20 hours
        (0, timedelta(0)),  # keeps no key: never repeated
    ],
)
def test_repeat_limit_follows_the_providers_key_window(plans, gateway, window, limit):
    subscription = plans.subscription(plans.standard, due=False)
    if window is None:
        manager = SubscriptionManager(subscription.payment_provider_account)
        assert manager.repeat_limit() == limit
        return
    with _keeps_keys_for(gateway, window):
        manager = SubscriptionManager(subscription.payment_provider_account)
        assert manager.repeat_limit() == limit


@pytest.mark.parametrize(
    "hours, repeated", [(REPEAT_HOURS - 0.5, True), (REPEAT_HOURS + 0.5, False)]
)
def test_renewal_is_confirmed_only_inside_the_providers_key_window(
    plans, short_window, client, admin_user, hours, repeated
):
    """4.5 hours on is well inside 20 hours, but past this provider's window: nothing is
    sent, and the cycle is left for staff under "Payment not confirmed"."""
    gateway = short_window
    subscription = plans.subscription(plans.standard)
    log = unanswered_renewal(subscription, gateway)
    older_by(log, hours)

    result = confirm(log, 2)

    subscription.refresh_from_db()
    if repeated:
        assert result == {"status": "succeeded"}
        assert gateway.keys == [f"{subscription.subscription_id}:2"] * 2
    else:
        assert result == {"status": "too_late"}
        assert len(gateway.charges) == 1  # never sent again
        assert log.status == "processing"
        assert (subscription.status, subscription.grace_period_end_date is not None) == (
            "past_due",
            True,
        )
        assert subscription.user.email in _payment_not_confirmed(client, admin_user)


def test_confirmation_rounds_stay_inside_the_providers_key_window(plans, short_window, scheduled):
    """The fourth round would come 4 hours on, past the window: it runs just before it
    instead, and when no time is left no further round is scheduled."""
    gateway = short_window
    subscription = plans.subscription(plans.standard)
    log = unanswered_renewal(subscription, gateway)
    assert scheduled.call_args.kwargs["countdown"] == 15 * 60  # the first, as always
    older_by(log, REPEAT_HOURS - 0.5)
    gateway.answer("pending")

    confirm(log, 3)  # would schedule the next round 240 minutes on

    countdown = scheduled.call_args.kwargs["countdown"]
    assert 25 * 60 < countdown <= 29 * 60  # half an hour left, less a minute
    assert len(gateway.charges) == 2

    older_by(log, 0.49)  # under a minute left
    gateway.answer("pending")
    confirm(log, 1)  # an early round by the backoff, but no time is left for the next

    assert len(gateway.charges) == 3
    assert scheduled.call_count == 2  # no round after it
    subscription.refresh_from_db()
    assert (subscription.status, subscription.grace_period_end_date is not None) == (
        "past_due",
        True,
    )


def test_provider_keeping_keys_under_a_minute_leaves_the_charge_for_staff_at_once(
    plans, gateway, scheduled
):
    subscription = plans.subscription(plans.standard)
    with _keeps_keys_for(gateway, 60):
        log = unanswered_renewal(subscription, gateway)

    scheduled.assert_not_called()  # no confirmation could run in time
    subscription.refresh_from_db()
    assert log.status == "processing"
    assert subscription.status == "past_due"
    assert subscription.grace_period_end_date is not None


def test_retry_past_the_providers_key_window_sends_nothing(plans, short_window):
    """A cycle recorded failed with an unknown outcome (older data) is retried under its
    key only inside the window, too."""
    gateway = short_window
    subscription = plans.subscription(plans.standard)
    log = unanswered_renewal(subscription, gateway)
    BillingCycleLog.objects.filter(pk=log.pk).update(status="failed")
    older_by(log, REPEAT_HOURS + 0.5)

    assert retry(log) == {"status": "left_for_staff"}
    assert len(gateway.charges) == 1


@pytest.mark.parametrize(
    "hours, repeated", [(REPEAT_HOURS - 0.5, True), (REPEAT_HOURS + 0.5, False)]
)
def test_upgrade_charge_is_repeated_only_inside_the_providers_key_window(
    plans, short_window, hours, repeated
):
    from subscriptions.tests.test_upgrade_charge_attempts import (
        _hours_pass,
        _unanswered_upgrade,
        _upgrade,
    )

    gateway = short_window
    subscription = _unanswered_upgrade(plans, gateway)
    _hours_pass(subscription, hours)

    answer = _upgrade(subscription, plans)

    if repeated:
        assert answer.status_code == 200, answer.content
        assert len(set(gateway.keys)) == 1
    else:
        assert answer.status_code == 400
        assert "contact the store" in answer.json()["error"]
        assert len(gateway.charges) == 1


# --- a cycle left for staff is listed at once ------------------------------------------------
#
# "Payment not confirmed" lists a charge still processing once it has sat unchanged for
# UNSETTLED_AFTER (15 minutes): its confirmation may yet settle it. One explicitly left for
# staff gets nothing more sent for it, so it is listed straight away.


@pytest.mark.parametrize(
    "window, left",
    [
        (60, True),  # the key is kept too briefly to ask again: left for staff
        (None, False),  # control: its confirmation is 15 minutes away
    ],
)
def test_charge_left_for_staff_at_once_is_listed_at_once(
    plans, gateway, scheduled, client, admin_user, window, left
):
    subscription = plans.subscription(plans.standard)
    if window is None:
        log = unanswered_renewal(subscription, gateway)
    else:
        with _keeps_keys_for(gateway, window):
            log = unanswered_renewal(subscription, gateway)

    listed = subscription.user.email in _payment_not_confirmed(client, admin_user)

    log.refresh_from_db()
    assert listed is left
    assert ("left_for_staff" in log.billing_breakdown) is left
    if left:
        assert log.billing_breakdown["left_for_staff"]["reason"] == "too_late"


def test_charge_left_for_staff_by_a_late_round_is_listed_at_once(
    plans, short_window, scheduled, client, admin_user
):
    """The last round the key allows asks the provider (the log changes now) and still has
    no answer: left for staff, and listed now, not 15 minutes later."""
    gateway = short_window
    subscription = plans.subscription(plans.standard)
    log = unanswered_renewal(subscription, gateway)
    older_by(log, REPEAT_HOURS - 0.01)  # under a minute of the window left
    gateway.answer("pending")

    confirm(log, 1)

    assert log.status == "processing"
    assert log.updated_at > timezone.now() - timedelta(minutes=1)  # just changed
    assert log.billing_breakdown["left_for_staff"]["reason"] == "unconfirmed"
    assert subscription.user.email in _payment_not_confirmed(client, admin_user)


# --- a provider that keeps no key: Revolut ---------------------------------------------------
#
# Revolut ignores the request id: a repeat is always a new charge. Its components declare no
# window (they predate 1.9.2), so core knows it by its component slug. A charge with no
# outcome (Revolut's usual "authorisation passed" is pending) is sent once, never again,
# and left for staff at once.


def _known_to_core_as(subscription, slug):
    account = subscription.payment_provider_account
    account.component = ComponentRegistryFactory(slug=slug, name=slug.replace("_", " ").title())
    account.save(update_fields=["component"])
    subscription.refresh_from_db()


@pytest.fixture
def known_as(gateway):
    """The fake gateway, under the component slug a test gives its account."""

    def use(subscription, slug):
        _PROVIDER_REGISTRY[slug] = type(gateway)  # undone when the test ends
        _known_to_core_as(subscription, slug)

    with mock.patch.dict(_PROVIDER_REGISTRY):
        yield use


@pytest.mark.parametrize(
    "slug, limit",
    [
        ("revolut", timedelta(0)),  # ignores the request id
        ("paypal_checkout", timedelta(hours=5)),  # about 6 hours kept, less an hour
    ],
)
def test_components_that_declare_no_window_get_the_known_one(plans, gateway, known_as, slug, limit):
    subscription = plans.subscription(plans.standard, due=False)
    with mock.patch.dict(_PROVIDER_REGISTRY, {slug: type(gateway)}):
        _known_to_core_as(subscription, slug)
        manager = SubscriptionManager(subscription.payment_provider_account)
        assert manager.repeat_limit() == limit


def test_component_that_declares_its_window_overrides_the_known_one(plans, gateway):
    subscription = plans.subscription(plans.standard, due=False)
    with (
        mock.patch.dict(_PROVIDER_REGISTRY, {"revolut": type(gateway)}),
        _keeps_keys_for(gateway, KEY_WINDOW),
    ):
        _known_to_core_as(subscription, "revolut")
        manager = SubscriptionManager(subscription.payment_provider_account)
        assert manager.repeat_limit() == timedelta(hours=REPEAT_HOURS)


@pytest.mark.parametrize("answer", ["pending", "unknown", "raises"])
def test_revolut_charge_without_an_outcome_is_sent_once_and_left_for_staff(
    plans, gateway, known_as, scheduled, events, client, admin_user, answer
):
    subscription = plans.subscription(plans.standard)
    known_as(subscription, "revolut")
    gateway.answer(answer)

    process_due_subscriptions()

    log = subscription.billing_logs.get(cycle_number=2)
    subscription.refresh_from_db()
    assert len(gateway.charges) == 1
    assert (log.status, log.billing_breakdown["left_for_staff"]["reason"]) == (
        "processing",
        "too_late",
    )
    scheduled.assert_not_called()  # no confirmation: it would charge again
    assert SubscriptionEventType.PAYMENT_FAILED not in _announced(events)
    assert (subscription.status, subscription.grace_period_end_date is not None) == (
        "past_due",
        True,
    )
    assert subscription.user.email in _payment_not_confirmed(client, admin_user)

    # Whatever runs for it later sends nothing: a confirmation, the sweep, a retry
    assert confirm(log) == {"status": "too_late"}
    process_due_subscriptions()
    BillingCycleLog.objects.filter(pk=log.pk).update(status="failed")  # as if recorded so
    assert retry(log) == {"status": "left_for_staff"}
    assert len(gateway.charges) == 1


def test_revolut_reactivation_without_an_outcome_is_charged_once(
    plans, gateway, known_as, scheduled
):
    now = timezone.now()
    subscription = plans.subscription(
        plans.standard,
        status="canceled",
        cancellation_type="immediate",
        canceled_at=now - timedelta(days=2),
        reactivation_deadline=now + timedelta(days=10),
    )
    known_as(subscription, "revolut")
    gateway.answer("pending")

    with pytest.raises(ValueError):
        SubscriptionManager(subscription.payment_provider_account).reactivate_subscription(
            subscription
        )

    log = subscription.billing_logs.get(cycle_number=2)
    assert len(gateway.charges) == 1
    scheduled.assert_not_called()
    assert log.billing_breakdown["left_for_staff"]["reason"] == "too_late"
    assert confirm(log) == {"status": "too_late"}
    assert len(gateway.charges) == 1


def test_revolut_upgrade_charge_without_an_outcome_is_never_repeated(plans, gateway, known_as):
    from subscriptions.tests.test_upgrade_charge_attempts import _mid_period, _upgrade

    subscription = _mid_period(plans)
    known_as(subscription, "revolut")
    gateway.answer("unknown")
    first = _upgrade(subscription, plans)
    assert first.status_code == 400

    again = _upgrade(subscription, plans)

    assert again.status_code == 400
    assert "contact the store" in again.json()["error"]
    assert len(gateway.charges) == 1
    subscription.refresh_from_db()
    assert subscription.plan_id == plans.standard.pk


# --- going again after a pause, a hold or a long trial: one period, not a burst ---------------


def _hourly_sweeps(times=5):
    with no_worker(confirm_unsettled_charge, retry_billing_cycle):
        for _ in range(times):
            process_due_subscriptions()


def _overdue_by(subscription, days, **more):
    now = timezone.now()
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        current_period_start=now - timedelta(days=days + 30),
        current_period_end=now - timedelta(days=days),
        next_billing_date=now - timedelta(days=days),
        **more,
    )
    subscription.refresh_from_db()


def _starts_one_period_now(subscription, before):
    subscription.refresh_from_db()
    assert subscription.current_period_start >= before
    assert subscription.next_billing_date > before + timedelta(days=27)  # a month on


def test_resumed_long_after_its_period_ended_is_charged_one_period_from_now(plans, gateway):
    """Paused 10 days before its period ended and resumed 80 days later: one charge, for
    a period starting now, not one for every month the pause covered."""
    subscription = plans.subscription(plans.premium, due=False)
    _overdue_by(subscription, 70, status="paused", paused_at=timezone.now() - timedelta(days=80))
    before = timezone.now()

    SubscriptionManager(subscription.payment_provider_account).resume_subscription(subscription)
    assert subscription.next_billing_date >= before  # due now, from where it resumed
    assert subscription.current_period_end >= before
    _hourly_sweeps()

    assert gateway.taken == [PREMIUM_PRICE]
    _starts_one_period_now(subscription, before)


def test_resumed_inside_its_paid_period_keeps_its_dates(plans, gateway):
    """The control: a pause inside the paid period changes nothing."""
    subscription = plans.subscription(plans.premium, due=False)
    CustomerSubscription.objects.filter(pk=subscription.pk).update(status="paused")
    subscription.refresh_from_db()
    due = subscription.next_billing_date

    SubscriptionManager(subscription.payment_provider_account).resume_subscription(subscription)
    _hourly_sweeps()

    subscription.refresh_from_db()
    assert gateway.taken == []
    assert subscription.next_billing_date == due


def test_released_from_a_long_review_hold_is_charged_one_period_from_now(plans, gateway):
    """Held for review 70 days past its due date; staff fix the pairing and set it going."""
    subscription = plans.subscription(plans.premium, due=False)
    _overdue_by(
        subscription,
        70,
        metadata={"held_for_review": {"reason": "plan_not_offered", "cycle_number": 2}},
    )
    before = timezone.now()

    _hourly_sweeps()

    assert gateway.taken == [PREMIUM_PRICE]
    _starts_one_period_now(subscription, before)
    assert "held_for_review" not in subscription.metadata


def test_trial_longer_than_one_interval_is_charged_once_from_its_end(gateway):
    """A 30-day trial on a weekly plan: one charge when it ends, for the week after it."""
    now = timezone.now()
    plan = SubscriptionPlanFactory(name="Weekly", trial_period_days=30)
    tier = PlanPricingTierFactory(plan=plan, billing_cycle="weekly")
    product = ProductFactory(
        price=Decimal("10.00"), is_subscription_enabled=True, subscription_plans=[plan]
    )
    user = UserFactory()
    trial_end = now - timedelta(minutes=1)
    subscription = CustomerSubscriptionFactory(
        user=user,
        plan=plan,
        pricing_tier=tier,
        product=product,
        originating_order=OrderFactory(user=user, payment_status="paid"),
        status="trial",
        # as create_subscription leaves a trial: its period is the first week
        current_period_start=now - timedelta(days=30),
        current_period_end=now - timedelta(days=23),
        next_billing_date=trial_end,
        trial_end_date=trial_end,
    )

    with no_worker(confirm_unsettled_charge, retry_billing_cycle):
        process_trial_expirations()
    _hourly_sweeps()

    subscription.refresh_from_db()
    assert gateway.taken == [Decimal("10.00")]
    assert subscription.current_period_start == trial_end
    assert subscription.next_billing_date == trial_end + timedelta(weeks=1)


def test_period_left_far_behind_is_charged_once_and_starts_now(plans, gateway):
    """The backstop, whatever left the dates behind: a period already over when paid for
    starts now, so it is not billed again at once."""
    subscription = plans.subscription(plans.premium, due=False)
    _overdue_by(subscription, 70)
    before = timezone.now()

    _hourly_sweeps()

    assert gateway.taken == [PREMIUM_PRICE]
    _starts_one_period_now(subscription, before)


# --- an upgrade charge with no outcome is confirmed, and nothing else is charged meanwhile -----


@pytest.fixture
def upgrade_confirmations():
    """The upgrade-charge confirmations scheduled (a test runs them itself)."""
    with mock.patch.object(confirm_proration_charge, "apply_async") as apply_async:
        yield apply_async


def _unanswered_upgrade_charge(plans, gateway):
    from subscriptions.tests.test_upgrade_charge_attempts import _unanswered_upgrade

    return _unanswered_upgrade(plans, gateway)


def _confirm_upgrade(subscription, round_number=0):
    with no_worker(confirm_proration_charge):
        result = confirm_proration_charge(str(subscription.pk), round_number)
    subscription.refresh_from_db()
    return result


def test_no_other_change_is_charged_while_an_upgrade_charge_has_no_outcome(
    plans, gateway, upgrade_confirmations
):
    """The first charge may have gone through: another target, under a new key, would
    charge again and lose track of it."""
    other_tier = PlanPricingTierFactory(plan=plans.premium, tier_name="Premium B")
    subscription = _unanswered_upgrade_charge(plans, gateway)
    client = APIClient()
    client.force_authenticate(user=subscription.user)

    answer = client.post(
        reverse(
            "subscriptions_api:subscription-change-plan",
            kwargs={"subscription_id": subscription.subscription_id},
        ),
        {
            "new_plan_id": str(plans.premium.plan_id),
            "new_tier_id": str(other_tier.tier_id),
            "mode": "immediate",
        },
        format="json",
    )

    assert answer.status_code == 400
    assert answer.json()["error"] == BEING_CONFIRMED
    assert len(gateway.charges) == 1


def test_upgrade_charge_without_an_outcome_is_confirmed_and_the_change_made(
    plans, gateway, upgrade_confirmations
):
    subscription = _unanswered_upgrade_charge(plans, gateway)
    assert upgrade_confirmations.call_args == mock.call(
        args=[str(subscription.pk)], countdown=15 * 60
    )
    gateway.answer("succeeded")  # it went through

    assert _confirm_upgrade(subscription) == {"status": "succeeded"}

    assert len(set(gateway.keys)) == 1  # the same attempt, asked again
    assert gateway.attempts[1] == gateway.attempts[0]
    assert (subscription.plan_id, subscription.pricing_tier_id) == (
        plans.premium.pk,
        plans.premium_tier.pk,
    )
    assert "proration_attempt" not in subscription.metadata
    assert subscription.metadata["last_proration_charge"]["amount"] == str(gateway.attempts[0])


def test_upgrade_charge_refused_on_confirmation_can_be_tried_again(
    plans, gateway, upgrade_confirmations
):
    from subscriptions.tests.test_upgrade_charge_attempts import _upgrade

    subscription = _unanswered_upgrade_charge(plans, gateway)
    gateway.answer("declined")

    assert _confirm_upgrade(subscription) == {"status": "declined"}
    assert subscription.plan_id == plans.standard.pk

    answer = _upgrade(subscription, plans)  # a new attempt, a new key

    assert answer.status_code == 200, answer.content
    assert len(set(gateway.keys)) == 2
    subscription.refresh_from_db()
    assert subscription.plan_id == plans.premium.pk


def test_upgrade_charge_still_without_an_outcome_is_asked_again_then_left_for_staff(
    plans, gateway, upgrade_confirmations, client, admin_user
):
    subscription = _unanswered_upgrade_charge(plans, gateway)
    gateway.answer("pending")

    assert _confirm_upgrade(subscription) == {"status": "unknown"}
    assert upgrade_confirmations.call_args == mock.call(
        args=[str(subscription.pk), 1], countdown=30 * 60
    )
    # Its confirmations were held up past the window: never sent again, for staff
    attempt = dict(subscription.metadata["proration_attempt"])
    attempt["at"] = (timezone.now() - timedelta(hours=21)).isoformat()
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        metadata={**subscription.metadata, "proration_attempt": attempt}
    )

    assert _confirm_upgrade(subscription, 1) == {"status": "too_late"}

    assert len(gateway.charges) == 2
    assert subscription.metadata["proration_attempt"]["left_for_staff"]["reason"] == "too_late"
    assert subscription.user.email in _payment_not_confirmed(client, admin_user)
    assert subscription.plan_id == plans.standard.pk


@pytest.mark.parametrize("minutes, listed", [(0, False), (16, True)])
def test_upgrade_charge_without_an_outcome_is_listed_for_staff(
    plans, gateway, upgrade_confirmations, client, admin_user, minutes, listed
):
    subscription = _unanswered_upgrade_charge(plans, gateway)
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        updated_at=timezone.now() - timedelta(minutes=minutes)
    )

    assert (subscription.user.email in _payment_not_confirmed(client, admin_user)) is listed


def test_revolut_upgrade_charge_without_an_outcome_goes_to_staff_at_once(
    plans, gateway, known_as, upgrade_confirmations, client, admin_user
):
    from subscriptions.tests.test_upgrade_charge_attempts import _mid_period, _upgrade

    subscription = _mid_period(plans)
    known_as(subscription, "revolut")
    gateway.answer("pending")

    assert _upgrade(subscription, plans).status_code == 400

    subscription.refresh_from_db()
    upgrade_confirmations.assert_not_called()
    assert subscription.metadata["proration_attempt"]["left_for_staff"]["reason"] == "too_late"
    assert subscription.user.email in _payment_not_confirmed(client, admin_user)
    assert _confirm_upgrade(subscription) == {"status": "already_settled"}
    assert len(gateway.charges) == 1


# --- a cycle being confirmed is not ended under it; one paid after the end is refunded --------


def test_set_to_end_while_its_renewal_is_confirmed_waits_and_gets_the_paid_period(
    plans, gateway, scheduled
):
    """The customer cancels at period end while the renewal charge is being confirmed.
    The expiry sweep waits; the charge turns out paid, so it has its new period."""
    subscription = plans.subscription(plans.premium)
    log = unanswered_renewal(subscription, gateway)
    manager = SubscriptionManager(subscription.payment_provider_account)
    manager.cancel_subscription(subscription, immediately=False)

    process_subscription_expirations()
    subscription.refresh_from_db()
    assert subscription.status == "active"  # waits for the confirmation

    gateway.answer("succeeded")
    assert confirm(log) == {"status": "succeeded"}

    subscription.refresh_from_db()
    assert (subscription.status, subscription.cancellation_type) == ("active", "end_of_period")
    assert subscription.current_period_end > timezone.now() + timedelta(days=27)
    assert "refund_due" not in log.billing_breakdown
    assert log.order is not None  # fulfilled: it was paid for a period it gets


def test_set_to_end_and_refused_on_confirmation_expires_without_recovery(
    plans, gateway, scheduled, events, retries
):
    subscription = plans.subscription(plans.premium)
    log = unanswered_renewal(subscription, gateway)
    SubscriptionManager(subscription.payment_provider_account).cancel_subscription(
        subscription, immediately=False
    )
    gateway.answer("declined")

    assert confirm(log) == {"status": "declined"}
    process_subscription_expirations()

    subscription.refresh_from_db()
    assert subscription.status == "expired"
    retries.assert_not_called()
    assert SubscriptionEventType.PAYMENT_FAILED not in _announced(events)


def test_grace_period_end_waits_for_a_retry_in_flight(plans, gateway):
    subscription = plans.subscription(plans.premium)
    log = failed_renewal(subscription, gateway)
    BillingCycleLog.objects.filter(pk=log.pk).update(status="retrying")
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        status="past_due", grace_period_end_date=timezone.now() - timedelta(minutes=1)
    )

    process_grace_period_expirations()

    subscription.refresh_from_db()
    assert subscription.status == "past_due"


def test_cycle_paid_after_the_subscription_was_canceled_is_flagged_for_refund(
    plans, gateway, scheduled, client, admin_user
):
    """Canceled at once while its renewal charge was being confirmed; the charge turns
    out paid. The money is not kept silently: no renewal order is fulfilled, the order
    that started it gets a note, and staff find it under "Paid after it ended"."""
    from orders.models import OrderNote

    subscription = plans.subscription(plans.premium)
    log = unanswered_renewal(subscription, gateway)
    SubscriptionManager(subscription.payment_provider_account).cancel_subscription(
        subscription, immediately=True
    )
    gateway.answer("succeeded")

    assert confirm(log) == {"status": "succeeded"}

    subscription.refresh_from_db()
    assert subscription.status == "canceled"
    assert log.status == "successful"
    assert log.billing_breakdown["refund_due"]["reason"] == "paid_after_canceled"
    assert log.order is None  # not fulfilled
    note = OrderNote.objects.get(order=subscription.originating_order)
    assert "refund" in note.note and not note.is_customer_note
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")
    answer = client.get(
        reverse("subscriptions:filter_customer_subscriptions"),
        {"first-order": "refund_due"},
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    assert subscription.user.email in answer.json()["html"]


# --- a confirmation that never ran is restarted by the hourly sweep -----------------------------


def _minutes_ago(log, minutes):
    BillingCycleLog.objects.filter(pk=log.pk).update(
        updated_at=timezone.now() - timedelta(minutes=minutes)
    )
    log.refresh_from_db()


def test_confirmation_that_could_not_be_scheduled_is_restarted_by_the_sweep(plans, gateway):
    """The broker was down when the renewal's charge got no answer: the sweep finds the
    charge 15 minutes on and asks again under its key; it was paid, so it is settled."""
    subscription = plans.subscription(plans.premium)
    gateway.answer("unknown")
    with mock.patch.object(
        confirm_unsettled_charge, "apply_async", side_effect=OSError("broker down")
    ):
        log = SubscriptionManager(subscription.payment_provider_account).process_billing_cycle(
            subscription
        )
    assert log.status == "processing"
    _minutes_ago(log, 16)

    with mock.patch.object(confirm_unsettled_charge, "apply_async") as scheduled:
        _hourly_sweeps(1)
    assert scheduled.call_args == mock.call(args=[str(log.pk)], countdown=0)
    gateway.answer("succeeded")
    confirm(log)

    subscription.refresh_from_db()
    assert log.status == "successful"
    assert gateway.keys == [f"{subscription.subscription_id}:2"] * 2  # one attempt
    assert gateway.taken == [PREMIUM_PRICE]


def test_confirmation_on_its_way_is_not_doubled_by_the_sweep(plans, gateway, scheduled):
    subscription = plans.subscription(plans.premium)
    log = unanswered_renewal(subscription, gateway)
    _minutes_ago(log, 16)  # unchanged since, but its confirmation is due in 15 minutes
    scheduled.reset_mock()

    _hourly_sweeps(1)

    scheduled.assert_not_called()


def test_lost_confirmation_too_late_to_repeat_is_left_for_staff_by_the_sweep(
    plans, gateway, scheduled
):
    subscription = plans.subscription(plans.premium)
    gateway.answer("unknown")
    with mock.patch.object(confirm_unsettled_charge, "apply_async", side_effect=OSError("down")):
        log = SubscriptionManager(subscription.payment_provider_account).process_billing_cycle(
            subscription
        )
    older_by(log, 21)  # never asked again; its key may be gone

    _hourly_sweeps(1)

    subscription.refresh_from_db()
    log.refresh_from_db()
    assert log.billing_breakdown["left_for_staff"]["reason"] == "unconfirmed"
    assert (subscription.status, subscription.grace_period_end_date is not None) == (
        "past_due",
        True,
    )
    assert len(gateway.charges) == 1


def test_worker_dying_between_recording_and_sending_the_charge_charges_once(plans, gateway):
    """The attempt is recorded with the log, before it is sent. The worker dies before
    sending it: the sweep confirms it under the recorded key, which charges it once."""
    subscription = plans.subscription(plans.premium)
    with mock.patch.object(type(gateway), "charge_payment_token", side_effect=SystemExit):
        with pytest.raises(SystemExit):
            SubscriptionManager(subscription.payment_provider_account).process_billing_cycle(
                subscription
            )
    log = subscription.billing_logs.get(cycle_number=2)
    attempt = log.billing_breakdown["last_attempt"]
    assert (log.status, attempt["outcome"], attempt["key"]) == (
        "processing",
        "unknown",
        f"{subscription.subscription_id}:2",
    )
    assert Decimal(attempt["sent"]["amount"]) == PREMIUM_PRICE
    _minutes_ago(log, 16)

    with no_worker(confirm_unsettled_charge):
        _hourly_sweeps(1)
    confirm(log)

    assert log.status == "successful"
    assert gateway.taken == [PREMIUM_PRICE]


def test_retry_whose_worker_died_is_confirmed_under_its_key(plans, gateway, scheduled):
    subscription = plans.subscription(plans.premium)
    log = failed_renewal(subscription, gateway)  # declined: the retry is a new attempt
    started = SubscriptionManager(subscription.payment_provider_account).begin_recovery_attempt(
        subscription, log, retry=True
    )  # ... and the worker dies here, before sending it
    log.refresh_from_db()
    assert (log.status, log.billing_breakdown["last_attempt"]["outcome"]) == (
        "retrying",
        "unknown",
    )
    _minutes_ago(log, 16)

    _hourly_sweeps(1)
    log.refresh_from_db()
    assert log.status == "processing"
    confirm(log)

    assert log.status == "successful"
    assert gateway.keys[-1] == started["key"]
    assert gateway.taken == [PREMIUM_PRICE]


# --- a paid charge that can't be settled keeps the provider's answer ---------------------------


@pytest.mark.parametrize("recovery", ["retry", "dunning"])
def test_paid_recovery_that_cant_be_settled_keeps_the_providers_answer_for_staff(
    plans, gateway, scheduled, client, admin_user, recovery
):
    """The subscription moved to another tier while the retry was charged: the cycle is
    held for staff (CycleHeldForReview), and the provider's answer, with its transaction
    id, is kept on its log."""
    subscription = plans.subscription(plans.standard)
    log = failed_renewal(subscription, gateway)  # declined
    other = PlanPricingTierFactory(plan=plans.standard, tier_name="Other")
    gateway.during_charge = lambda: CustomerSubscription.objects.filter(pk=subscription.pk).update(
        pricing_tier=other
    )

    if recovery == "retry":
        retry(log)
    else:
        dunning(subscription, log)

    log.refresh_from_db()
    assert log.status == "processing"
    assert log.provider_response["status"] == "succeeded"
    assert log.provider_response["transaction_id"].startswith("txn_fake_")
    assert log.billing_breakdown["left_for_staff"]["reason"] == "held_for_review"
    assert subscription.user.email in _payment_not_confirmed(client, admin_user)
    gateway.during_charge = None
    assert confirm(log) == {"status": "too_late"}  # nothing more is sent for it
    assert len(gateway.taken) == 1


# --- a cycle recorded failed before 1.9.2 ------------------------------------------------------


def _failed_before_1_9_2(subscription, error_code):
    """As 1.9.1 recorded a failed renewal: no attempt on record."""
    log = BillingCycleLog.objects.create(
        subscription=subscription,
        cycle_number=2,
        billing_date=timezone.now() - timedelta(days=3),
        base_amount=Money(PREMIUM_PRICE, "USD"),
        total_amount=Money(PREMIUM_PRICE, "USD"),
        status="failed",
        error_code=error_code,
        billing_breakdown={"priced_tier_id": str(subscription.pricing_tier.tier_id)},
    )
    CustomerSubscription.objects.filter(pk=subscription.pk).update(status="past_due")
    subscription.refresh_from_db()
    return log


@pytest.mark.parametrize("error_code", ["exception", ""])
def test_old_failure_with_no_known_refusal_is_left_for_staff_not_repeated(
    plans, gateway, error_code
):
    """It may have taken the money, under a key of unknown age: nothing is sent."""
    subscription = plans.subscription(plans.premium)
    log = _failed_before_1_9_2(subscription, error_code)

    assert retry(log) == {"status": "left_for_staff"}
    assert retry(log) == {"status": "left_for_staff"}  # and again, straight after
    dunning(subscription, log)

    assert gateway.attempts == []
    assert log.billing_breakdown["left_for_staff"]["reason"] == "too_late"
    subscription.refresh_from_db()
    assert subscription.grace_period_end_date is not None


def test_old_refusal_is_tried_again_as_a_new_attempt(plans, gateway):
    subscription = plans.subscription(plans.premium)
    log = _failed_before_1_9_2(subscription, "card_declined")

    retry(log)

    assert gateway.keys == [f"{subscription.subscription_id}:2:attempt2"]
    assert log.status == "successful"


# --- what customers are told ---------------------------------------------------------------------


SOMETHING_WENT_WRONG = (
    "Something went wrong. Please try again, or contact the store if it keeps happening."
)


@pytest.mark.parametrize(
    "action, method",
    [
        ("pause", "pause_subscription"),
        ("cancel", "cancel_subscription"),
        ("reactivate", "reactivate_subscription"),
    ],
)
def test_an_unexpected_error_is_never_shown_to_customers(plans, gateway, action, method):
    subscription = plans.subscription(plans.standard, due=False)
    client = APIClient()
    client.force_authenticate(user=subscription.user)

    with mock.patch.object(
        SubscriptionManager, method, side_effect=RuntimeError("gateway node-7 secret 4711")
    ):
        answer = client.post(
            reverse(
                f"subscriptions_api:subscription-{action}",
                kwargs={"subscription_id": subscription.subscription_id},
            ),
            {},
            format="json",
        )

    assert answer.status_code == 400
    assert answer.json()["error"] == SOMETHING_WENT_WRONG
    assert "4711" not in answer.content.decode()


def test_our_own_refusal_is_still_told_as_it_is(plans, gateway):
    subscription = plans.subscription(plans.standard, due=False, status="paused")
    CustomerSubscription.objects.filter(pk=subscription.pk).update(status="canceled")
    client = APIClient()
    client.force_authenticate(user=subscription.user)

    answer = client.post(
        reverse(
            "subscriptions_api:subscription-pause",
            kwargs={"subscription_id": subscription.subscription_id},
        ),
        {},
        format="json",
    )

    assert answer.status_code == 400
    assert answer.json()["error"] == "Can only pause active or trial subscriptions"


def test_reactivation_while_the_last_charge_is_being_confirmed_says_so(plans, gateway, scheduled):
    """Not "did not go through": that charge may still go through."""
    subscription = plans.subscription(plans.standard)
    unanswered_renewal(subscription, gateway)
    now = timezone.now()
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        status="canceled",
        cancellation_type="immediate",
        canceled_at=now,
        reactivation_deadline=now + timedelta(days=7),
    )
    subscription.refresh_from_db()

    with pytest.raises(ValueError) as refusal:
        SubscriptionManager(subscription.payment_provider_account).reactivate_subscription(
            subscription
        )

    assert str(refusal.value) == BEING_CONFIRMED
    assert len(gateway.charges) == 1


# --- design notes: a downgrade credits what was paid; a refund within rounding is full -------


@pytest.mark.parametrize("paid", [Decimal("0.00"), PREMIUM_PRICE])
def test_downgrade_credits_at_most_what_was_paid_for_the_days_left(plans, gateway, paid):
    """A period paid with a 100% voucher earns no credit for its unused days; one paid in
    full earns the list-price difference."""
    end = timezone.now() + timedelta(days=20, minutes=30)
    subscription = plans.subscription(
        plans.premium,
        due=False,
        current_period_start=end - timedelta(days=30),
        current_period_end=end,
        next_billing_date=end,
    )
    order = subscription.originating_order
    order.amount_paid = Money(paid, "USD")
    order.save()
    manager = SubscriptionManager(subscription.payment_provider_account)
    list_credit = abs(
        manager._calculate_proration(subscription, plans.standard, plans.standard_tier)[
            "proration_amount"
        ].amount
    )
    assert list_credit > 0

    manager.change_plan(subscription, plans.standard, plans.standard_tier, mode="immediate")

    subscription.refresh_from_db()
    assert subscription.plan_id == plans.standard.pk
    expected = Decimal("0.00") if paid == 0 else list_credit
    assert subscription.proration_credit.amount == expected


@pytest.mark.parametrize(
    "refunded, charged",
    [
        (Decimal("39.99"), True),  # all of it, within rounding
        (Decimal("39.50"), False),  # a partial refund
    ],
)
def test_refund_of_the_whole_amount_within_rounding_counts_as_full(
    plans, gateway, refunded, charged
):
    now = timezone.now()
    subscription = plans.subscription(
        plans.standard,
        due=False,
        status="canceled",
        cancellation_type="immediate",
        canceled_at=now - timedelta(days=1),
        reactivation_deadline=now + timedelta(days=7),
    )
    CustomerSubscription.objects.filter(pk=subscription.pk).update(billing_cycle_count=0)
    subscription.refresh_from_db()
    order = subscription.originating_order
    order.payment_status = "partially_refunded"
    order.amount_paid = Money(Decimal("40.00"), "USD")
    order.amount_refunded = Money(refunded, "USD")
    order.save()

    SubscriptionManager(subscription.payment_provider_account).reactivate_subscription(subscription)

    assert (len(gateway.taken) == 1) is charged


def test_upgrade_charge_is_confirmed_with_the_description_it_was_first_sent_with(
    plans, gateway, upgrade_confirmations
):
    subscription = _unanswered_upgrade_charge(plans, gateway)
    gateway.answer("succeeded")

    assert _confirm_upgrade(subscription) == {"status": "succeeded"}

    first, again = gateway.charges
    assert again["metadata"]["idempotency_key"] == first["metadata"]["idempotency_key"]
    assert again["description"] == first["description"]
    assert "->" in first["description"]


def test_confirming_an_upgrade_keeps_a_change_scheduled_after_it_was_asked_for(
    plans, gateway, upgrade_confirmations
):
    subscription = _unanswered_upgrade_charge(plans, gateway)
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        scheduled_plan_change={
            "change_id": "newer",
            "new_plan_id": str(plans.standard.plan_id),
            "new_tier_id": str(plans.standard_tier.tier_id),
            "scheduled_at": (timezone.now() + timedelta(minutes=5)).isoformat(),
        }
    )
    gateway.answer("succeeded")

    assert _confirm_upgrade(subscription) == {"status": "succeeded"}

    assert subscription.plan_id == plans.premium.pk
    assert subscription.scheduled_plan_change["change_id"] == "newer"


def test_confirming_an_upgrade_drops_a_change_scheduled_before_it_was_asked_for(
    plans, gateway, upgrade_confirmations
):
    subscription = _unanswered_upgrade_charge(plans, gateway)
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        scheduled_plan_change={
            "change_id": "older",
            "scheduled_at": (timezone.now() - timedelta(days=1)).isoformat(),
        }
    )
    gateway.answer("succeeded")

    assert _confirm_upgrade(subscription) == {"status": "succeeded"}

    assert not subscription.scheduled_plan_change


def test_downgrade_credit_includes_an_upgrade_paid_in_the_same_period(plans, gateway):
    """The period's own payment was free (a 100% voucher), but the customer paid a
    proration when upgrading; downgrading again credits what that paid for."""
    end = timezone.now() + timedelta(days=20, minutes=30)
    subscription = plans.subscription(
        plans.premium,
        due=False,
        current_period_start=end - timedelta(days=30),
        current_period_end=end,
        next_billing_date=end,
    )
    order = subscription.originating_order
    order.amount_paid = Money(Decimal("0.00"), "USD")
    order.save()
    subscription.metadata = {
        **(subscription.metadata or {}),
        "last_proration_charge": {
            "amount": "5.00",
            "currency": "USD",
            "charged_at": timezone.now().isoformat(),
        },
    }
    subscription.save(update_fields=["metadata"])
    manager = SubscriptionManager(subscription.payment_provider_account)

    manager.change_plan(subscription, plans.standard, plans.standard_tier, mode="immediate")

    subscription.refresh_from_db()
    assert subscription.proration_credit.amount == Decimal("5.00")


def test_reactivating_after_a_renewal_was_paid_post_cancel_fulfils_it_and_clears_the_refund_flag(
    plans, gateway, scheduled
):
    subscription = plans.subscription(plans.premium)
    log = unanswered_renewal(subscription, gateway)
    manager = SubscriptionManager(subscription.payment_provider_account)
    manager.cancel_subscription(subscription, immediately=True)
    gateway.answer("succeeded")
    assert confirm(log) == {"status": "succeeded"}
    assert "refund_due" in log.billing_breakdown and log.order is None
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        reactivation_deadline=timezone.now() + timedelta(days=7)
    )
    subscription.refresh_from_db()
    assert subscription.status == "canceled"
    charges = len(gateway.charges)

    manager.reactivate_subscription(subscription)

    log.refresh_from_db()
    subscription.refresh_from_db()
    assert subscription.status == "active"
    assert len(gateway.charges) == charges  # paid already: nothing charged again
    assert "refund_due" not in log.billing_breakdown
    assert log.order is not None
