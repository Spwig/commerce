"""
A charge with no outcome is asked about again only while the provider keeps its key.

Repeating a charge under its idempotency key is safe only while the provider remembers
the key; after that the same key is a new payment. A provider says how long it keeps keys
(IDEMPOTENCY_KEY_WINDOW_SECONDS on its class); an attempt with no outcome is repeated only
up to that window less a fifth (at most an hour), and never past 20 hours. Confirmation
rounds are timed to fall inside that limit. A round that runs late (a worker held up)
sends nothing, and the cycle is left for staff, past due with an end to its access.
"""

from unittest import mock

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from subscriptions.tasks import confirm_unsettled_charge
from subscriptions.tests.billing_steps import (
    Plans,
    confirm,
    older_by,
    unanswered_renewal,
)
from subscriptions.tests.fake_gateway import Gateway, fake_gateway
from tests.factories import UserFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

FIVE_HOURS = 5 * 3600
TEN_MINUTES = 10 * 60


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def plans():
    return Plans()


@pytest.fixture
def scheduled():
    """The confirmation rounds scheduled (there is no worker: a test runs them itself)."""
    with mock.patch.object(confirm_unsettled_charge, "apply_async") as apply_async:
        yield apply_async


def _keeps_keys_for(seconds):
    return mock.patch.object(Gateway, "IDEMPOTENCY_KEY_WINDOW_SECONDS", seconds, create=True)


def _left_for_staff(subscription, client):
    """Past due with an end to its access, and listed for staff (a charge counts as not
    confirmed once UNSETTLED_AFTER has passed since its log last changed)."""
    subscription.refresh_from_db()
    assert subscription.status == "past_due"
    assert subscription.grace_period_end_date is not None
    older_by(subscription.billing_logs.get(), 0.3)  # 18 minutes on
    client.force_login(UserFactory(staff=True), backend="django.contrib.auth.backends.ModelBackend")
    listed = client.get(
        reverse("subscriptions:filter_customer_subscriptions"),
        {"first-order": "unconfirmed"},
        headers={"X-Requested-With": "XMLHttpRequest"},
    ).json()
    assert subscription.user.email in listed["html"]


def _key(subscription):
    return f"{subscription.subscription_id}:2"


# --- a provider that keeps keys for five hours (repeats up to four) ----------------------


def test_five_hour_key_is_asked_about_again_inside_four_hours(plans, gateway, scheduled):
    subscription = plans.subscription(plans.standard)
    with _keeps_keys_for(FIVE_HOURS):
        log = unanswered_renewal(subscription, gateway)
        assert scheduled.call_args.kwargs["countdown"] == 15 * 60  # as for any provider
        older_by(log, 3.75)

        result = confirm(log, 3)

    assert result == {"status": "succeeded"}
    assert gateway.keys == [_key(subscription)] * 2


def test_late_round_past_a_five_hour_keys_limit_sends_nothing(plans, gateway, scheduled, client):
    """Within 20 hours, but past what this provider keeps: nothing is sent again."""
    subscription = plans.subscription(plans.standard)
    with _keeps_keys_for(FIVE_HOURS):
        log = unanswered_renewal(subscription, gateway)
        older_by(log, 4.25)  # the round was held up

        result = confirm(log, 3)

    assert result == {"status": "too_late"}
    assert len(gateway.charges) == 1
    assert log.status == "processing"
    _left_for_staff(subscription, client)


# --- a provider that keeps keys for ten minutes (repeats up to eight) ---------------------


def test_ten_minute_key_is_first_asked_about_before_it_is_gone(plans, gateway, scheduled):
    subscription = plans.subscription(plans.standard)
    with _keeps_keys_for(TEN_MINUTES):
        log = unanswered_renewal(subscription, gateway)
        countdown = scheduled.call_args.kwargs["countdown"]
        assert 0 < countdown <= 7 * 60  # not the usual 15 minutes: the key would be gone
        older_by(log, 5 / 60)  # the round, run on time

        result = confirm(log)

    assert result == {"status": "succeeded"}
    assert gateway.keys == [_key(subscription)] * 2


def test_late_round_past_a_ten_minute_keys_limit_sends_nothing(plans, gateway, scheduled, client):
    subscription = plans.subscription(plans.standard)
    with _keeps_keys_for(TEN_MINUTES):
        log = unanswered_renewal(subscription, gateway)
        older_by(log, 9 / 60)  # the worker was busy: nine minutes on

        result = confirm(log)

    assert result == {"status": "too_late"}
    assert len(gateway.charges) == 1
    _left_for_staff(subscription, client)


# --- a provider that keeps no key ------------------------------------------------------------


def test_charge_to_a_provider_keeping_no_key_is_never_asked_about_again(
    plans, gateway, scheduled, client
):
    subscription = plans.subscription(plans.standard)
    with _keeps_keys_for(0):
        log = unanswered_renewal(subscription, gateway)
        scheduled.assert_not_called()  # no round could run in time

        result = confirm(log)  # a stray round

    assert result == {"status": "too_late"}
    assert len(gateway.charges) == 1
    _left_for_staff(subscription, client)


def test_upgrade_charge_to_a_provider_keeping_no_key_is_not_repeated(plans, gateway):
    subscription = plans.subscription(plans.standard, due=False)
    client = APIClient()
    client.force_authenticate(user=subscription.user)
    url = reverse(
        "subscriptions_api:subscription-change-plan",
        kwargs={"subscription_id": subscription.subscription_id},
    )
    data = {
        "new_plan_id": str(plans.premium.plan_id),
        "new_tier_id": str(plans.premium_tier.tier_id),
        "mode": "immediate",
    }
    gateway.answer("unknown")

    with _keeps_keys_for(0):
        assert client.post(url, data, format="json").status_code == 400
        again = client.post(url, data, format="json")

    assert again.status_code == 400
    assert "contact the store" in again.json()["error"]
    assert len(gateway.charges) == 1
    subscription.refresh_from_db()
    assert subscription.plan_id == plans.standard.pk
