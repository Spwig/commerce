"""
Hosted plan charges on Spwig HQ: each is paid once, whatever the provider answers.

Hosted billing read a charge as paid only when the provider's answer carried
``success``, a key no subscription provider returns (Airwallex answers
``status: "succeeded"``), and sent no idempotency key, so the Airwallex component
made up a new request id each time. A paid renewal was recorded as failed and
charged again 2, 4 and 8 hours later; a paid reactivation or switch to annual
billing told the merchant it failed, and each new try charged again.

Now the answer is read as core subscriptions read it: "succeeded" is paid, a
definite refusal is failed, anything else is unknown and confirmed under the same
key. Each attempt's key is fixed per cycle (a new one only after a refusal) and is
recorded, with what it sends, before it is sent.

The fake provider below answers like the Airwallex component: one charge per key,
and a key sent again gets the first answer back without a second charge.

These apps load only when SPWIG_IS_HQ is set; elsewhere the module is skipped.
"""

from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.conf import settings

if not getattr(settings, "SPWIG_IS_HQ", False):
    pytest.skip("Spwig HQ apps are not installed (SPWIG_IS_HQ is off)", allow_module_level=True)

from django.urls import reverse  # noqa: E402
from django.utils import timezone, translation  # noqa: E402
from djmoney.money import Money  # noqa: E402
from rest_framework.test import APIClient  # noqa: E402

from license_checkout import billing  # noqa: E402
from license_checkout.models import HostedBillingLog, HostedPlan, HostedSubscription  # noqa: E402
from license_checkout.tasks import (  # noqa: E402
    process_due_billing,
    process_grace_periods,
    retry_hosted_billing,
)
from tests.factories import UserFactory  # noqa: E402

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

CONSENT = "cst_hq_test_1"


class FakeAirwallex:
    """A subscription provider that answers like the Airwallex component.

    ``script`` says what happens to each new key: "paid", "declined", "pending" (taken
    later: asked again, the key answers paid) or "lost" (taken, but the call raised).
    A key sent again gets its answer back and is never charged twice.
    """

    def __init__(self):
        self.script = []
        self.calls = []
        self.charges = []
        self.answers = {}

    def charge_payment_token(self, token_id, amount, currency, description, metadata=None):
        key = (metadata or {}).get("idempotency_key")
        self.calls.append({"key": key, "amount": amount, "currency": currency, "token": token_id})
        if key in self.answers:
            return dict(self.answers[key])
        paid = {
            "transaction_id": f"int_{len(self.calls)}",
            "status": "succeeded",
            "provider_status": "SUCCEEDED",
            "amount": amount,  # a Decimal, as the component returns it
            "currency": currency,
            "error_message": "",
            "error_code": "",
        }
        step = self.script.pop(0)
        if step == "paid":
            self.charges.append(key)
            self.answers[key] = paid
            return dict(paid)
        if step == "declined":
            refused = {
                **paid,
                "status": "failed",
                "provider_status": "REQUIRES_PAYMENT_METHOD",
                "error_message": "Payment status: REQUIRES_PAYMENT_METHOD",
                "error_code": "REQUIRES_PAYMENT_METHOD",
            }
            self.answers[key] = refused
            return dict(refused)
        if step == "pending":
            self.charges.append(key)
            self.answers[key] = paid  # it completes; asked again, the key says so
            return {**paid, "status": "pending", "provider_status": "PROCESSING"}
        if step == "lost":
            self.charges.append(key)
            self.answers[key] = paid
            raise ConnectionError("read timed out")
        raise AssertionError(f"unexpected step {step}")


@pytest.fixture
def provider():
    fake = FakeAirwallex()
    with mock.patch.object(billing, "get_provider", return_value=fake):
        yield fake


@pytest.fixture
def outbox():
    """What hosted billing tells merchants, schedules and notifies, recorded."""
    sent = {"billing": [], "hosting": [], "notified": [], "retries": [], "confirmations": []}
    with (
        mock.patch(
            "license_checkout.tasks._send_billing_email",
            side_effect=lambda sub, template, context, tags=None: sent["billing"].append(template),
        ),
        mock.patch(
            "license_checkout.tasks._notify_status_change",
            side_effect=lambda sub, status: sent["notified"].append(status),
        ),
        mock.patch(
            "license_checkout.services._send_hosting_email",
            side_effect=lambda **kwargs: sent["hosting"].append(kwargs["template_type"]),
        ),
        mock.patch(
            "license_checkout.services.notify_update_server_subscription",
            side_effect=lambda **kwargs: sent["notified"].append(kwargs),
        ),
        mock.patch(
            "license_checkout.tasks.retry_hosted_billing.apply_async",
            side_effect=lambda **kwargs: sent["retries"].append(kwargs),
        ),
        mock.patch(
            "license_checkout.tasks.confirm_hosted_charge_task.apply_async",
            side_effect=lambda **kwargs: sent["confirmations"].append(kwargs),
        ),
    ):
        yield sent


@pytest.fixture
def payment_account(admin_user):
    from component_updates.models import ComponentRegistry
    from payment_providers.models import PaymentProviderAccount

    component, _ = ComponentRegistry.objects.get_or_create(
        slug="airwallex",
        component_type="payment_provider",
        defaults={"name": "Airwallex", "current_version": "1.0.0", "author": "Spwig"},
    )
    return PaymentProviderAccount.objects.create(
        component=component,
        user=admin_user,
        is_active=True,
        connection_status="connected",
        checkout_mode="hosted",
    )


@pytest.fixture
def merchant():
    return UserFactory(username="hosted_merchant", email="merchant@example.com")


@pytest.fixture
def hosted(payment_account, merchant):
    """An active monthly hosted subscription whose second cycle is due now."""
    plan = HostedPlan.objects.create(
        slug="starter",
        name="Starter",
        monthly_price=Money(Decimal("29.00"), "EUR"),
        annual_price=Money(Decimal("24.00"), "EUR"),
        infra_tier=HostedPlan.InfraTier.SHARED,
        intro_monthly_discount_cycles=0,
        intro_annual_discount_cycles=0,
    )
    now = timezone.now()
    return HostedSubscription.objects.create(
        hosted_plan=plan,
        billing_interval=HostedSubscription.BillingInterval.MONTHLY,
        email=merchant.email,
        user=merchant,
        store_name="Merchant Store",
        store_slug="merchant-store",
        region="eu-central",
        license_key="LIC-HOSTED-0001",
        payment_provider_account=payment_account,
        airwallex_consent_id=CONSENT,
        status=HostedSubscription.Status.ACTIVE,
        current_period_start=now - timedelta(days=30),
        current_period_end=now - timedelta(minutes=1),
        next_billing_date=now - timedelta(minutes=1),
        billing_cycle_count=1,
    )


def _key(subscription, cycle, tag="", attempt=1):
    base = f"hosted:{subscription.pk.hex}:{cycle}{tag}"
    return base if attempt == 1 else f"{base}:a{attempt}"


def _time_passes(log):
    """The log's next confirmation or retry is due now."""
    HostedBillingLog.objects.filter(pk=log.pk).update(
        next_retry_date=timezone.now() - timedelta(minutes=30)
    )


def _only_log(subscription, **filters):
    return HostedBillingLog.objects.get(subscription=subscription, **filters)


# ============================================================
# Reading the provider's answer
# ============================================================


@pytest.mark.parametrize(
    "answer,outcome",
    [
        ({"status": "succeeded"}, "succeeded"),
        ({"success": True}, "unknown"),  # the key hosted billing used to read
        ({"status": "pending"}, "unknown"),
        ({}, "unknown"),
        ({"status": "failed", "error_code": "exception"}, "unknown"),
        ({"status": "failed", "error_code": "REQUIRES_PAYMENT_METHOD"}, "declined"),
        ({"status": "failed", "error_code": "card_declined"}, "declined"),
        ({"status": "failed", "error_code": "card_declined", "definitive": False}, "unknown"),
        ({"status": "failed", "error_code": "", "definitive": True}, "declined"),
    ],
)
def test_a_charge_is_read_paid_refused_or_unknown_as_core_subscriptions_read_it(answer, outcome):
    assert billing.charge_outcome(answer) == outcome


def test_the_longest_key_fits_an_airwallex_request_id(hosted):
    log = HostedBillingLog(
        subscription=hosted,
        purpose=HostedBillingLog.Purpose.INTERVAL_CHANGE,
        cycle_number=9999,
    )

    assert len("sub-charge-" + billing.hosted_charge_key(log, 99)) <= 64


# ============================================================
# Renewals
# ============================================================


def test_a_renewal_paid_at_once_is_charged_once_and_recorded_paid(hosted, provider, outbox):
    old_end = hosted.current_period_end
    provider.script = ["paid"]

    stats = process_due_billing()
    process_due_billing()  # the next hour: nothing is due

    assert provider.charges == [_key(hosted, 2)]
    assert len(provider.calls) == 1
    assert provider.calls[0]["token"] == CONSENT
    assert provider.calls[0]["amount"] == Decimal("29.00")
    assert stats["successful"] == 1 and stats["failed"] == 0
    log = _only_log(hosted)
    assert log.status == HostedBillingLog.Status.SUCCESSFUL
    assert log.purpose == HostedBillingLog.Purpose.RENEWAL
    assert log.provider_response["amount"] == "29.00"  # stored, Decimal and all
    hosted.refresh_from_db()
    assert hosted.status == HostedSubscription.Status.ACTIVE
    assert hosted.billing_cycle_count == 2
    assert hosted.current_period_start == old_end
    assert hosted.next_billing_date > timezone.now() + timedelta(days=27)
    assert outbox["billing"] == ["hosted_payment_receipt"]
    assert outbox["retries"] == []


@pytest.mark.parametrize("first_answer", ["pending", "lost"])
def test_a_renewal_with_no_answer_is_confirmed_under_the_same_key_and_charged_once(
    hosted, provider, outbox, first_answer
):
    provider.script = [first_answer]

    process_due_billing()

    log = _only_log(hosted)
    assert log.status == HostedBillingLog.Status.PROCESSING
    assert log.charge_attempt["outcome"] == "unknown"
    hosted.refresh_from_db()
    assert hosted.status == HostedSubscription.Status.ACTIVE  # not failed, not past due
    assert outbox["billing"] == []  # no failure email for a payment that may have gone through
    assert outbox["retries"] == []
    assert len(outbox["confirmations"]) == 1

    process_due_billing()  # an hour on, before the confirmation is due
    assert len(provider.calls) == 1

    _time_passes(log)
    process_due_billing()

    assert [call["key"] for call in provider.calls] == [_key(hosted, 2)] * 2
    assert provider.calls[1]["amount"] == provider.calls[0]["amount"]
    assert provider.calls[1]["token"] == CONSENT
    assert provider.charges == [_key(hosted, 2)]
    log.refresh_from_db()
    assert log.status == HostedBillingLog.Status.SUCCESSFUL
    hosted.refresh_from_db()
    assert hosted.billing_cycle_count == 2
    assert outbox["billing"] == ["hosted_payment_receipt"]


def test_a_refused_renewal_is_retried_under_a_new_key_only_after_the_refusal(
    hosted, provider, outbox
):
    provider.script = ["declined", "paid"]

    process_due_billing()

    log = _only_log(hosted)
    assert log.status == HostedBillingLog.Status.RETRYING
    assert provider.charges == []
    hosted.refresh_from_db()
    assert hosted.status == HostedSubscription.Status.PAST_DUE
    assert outbox["billing"] == ["hosted_payment_failed"]
    assert outbox["notified"] == ["past_due"]
    retry_at = outbox["retries"][0]["eta"]
    assert timedelta(hours=1, minutes=55) < retry_at - timezone.now() <= timedelta(hours=2)

    process_due_billing()  # the cycle awaits its retry: not charged again
    assert retry_hosted_billing(str(log.pk)) == "not_due"  # a retry fired early
    assert len(provider.calls) == 1

    _time_passes(log)
    assert retry_hosted_billing(str(log.pk)) == "succeeded"

    assert [call["key"] for call in provider.calls] == [_key(hosted, 2), _key(hosted, 2, attempt=2)]
    assert provider.charges == [_key(hosted, 2, attempt=2)]
    log.refresh_from_db()
    assert log.status == HostedBillingLog.Status.SUCCESSFUL
    assert [a["outcome"] for a in log.charge_attempt["history"]] == ["declined"]
    hosted.refresh_from_db()
    assert hosted.status == HostedSubscription.Status.ACTIVE
    assert hosted.billing_cycle_count == 2
    assert outbox["billing"][-1] == "hosted_payment_recovered"

    retry_hosted_billing(str(log.pk))  # the same retry delivered twice
    assert len(provider.calls) == 2


def test_a_crash_between_the_charge_and_its_record_is_confirmed_not_charged_again(
    hosted, provider, outbox
):
    provider.script = ["paid"]
    real_record = billing._record_result
    with mock.patch.object(
        billing, "_record_result", side_effect=RuntimeError("worker lost")
    ) as crash:
        process_due_billing()  # the money is taken; the worker dies before recording it
    assert crash.called
    assert provider.charges == [_key(hosted, 2)]

    # What was sent was written down before it was sent
    log = _only_log(hosted)
    assert log.status == HostedBillingLog.Status.PROCESSING
    attempt = log.charge_attempt
    assert attempt["key"] == _key(hosted, 2)
    assert attempt["outcome"] == "unknown"
    assert attempt["sent"]["amount"] == "29.00"
    assert attempt["sent"]["currency"] == "EUR"
    assert attempt["sent"]["consent"] == CONSENT

    process_due_billing()  # the next hour, before the confirmation is due
    assert len(provider.calls) == 1

    _time_passes(log)
    assert billing._record_result is real_record
    process_due_billing()

    assert [call["key"] for call in provider.calls] == [_key(hosted, 2)] * 2
    assert provider.charges == [_key(hosted, 2)]
    log.refresh_from_db()
    assert log.status == HostedBillingLog.Status.SUCCESSFUL
    hosted.refresh_from_db()
    assert hosted.billing_cycle_count == 2


def test_a_paid_charge_that_could_not_be_settled_is_settled_without_asking_again(
    hosted, provider, outbox
):
    provider.script = ["paid"]
    with mock.patch.object(
        billing, "settle_paid_billing_log", side_effect=RuntimeError("database went away")
    ):
        stats = process_due_billing()

    assert stats["successful"] == 0
    log = _only_log(hosted)
    assert log.status == HostedBillingLog.Status.PROCESSING
    assert log.charge_attempt["outcome"] == "succeeded"

    process_due_billing()  # the sweep settles it

    assert len(provider.calls) == 1
    log.refresh_from_db()
    assert log.status == HostedBillingLog.Status.SUCCESSFUL
    hosted.refresh_from_db()
    assert hosted.billing_cycle_count == 2


def test_a_charge_never_answered_while_the_key_is_kept_is_left_for_staff(hosted, provider, outbox):
    provider.script = ["pending"]
    process_due_billing()
    log = _only_log(hosted)
    attempt = dict(log.charge_attempt)
    attempt["at"] = (timezone.now() - timedelta(hours=21)).isoformat()
    HostedBillingLog.objects.filter(pk=log.pk).update(charge_attempt=attempt)
    _time_passes(log)

    assert billing.confirm_hosted_charge(log.pk) == "left_for_staff"
    process_due_billing()

    assert len(provider.calls) == 1  # never sent again past the key's window
    log.refresh_from_db()
    assert log.status == HostedBillingLog.Status.PROCESSING
    assert log.error_code == "unconfirmed"
    assert log.charge_attempt["left_for_staff"]
    hosted.refresh_from_db()
    assert hosted.status == HostedSubscription.Status.ACTIVE  # the store keeps running


def test_a_retry_of_a_charge_made_before_the_fix_is_never_sent(hosted, provider, outbox):
    # Recorded by the old code: no key, every answer read as a failure
    legacy = HostedBillingLog.objects.create(
        subscription=hosted,
        cycle_number=2,
        billing_date=timezone.now() - timedelta(hours=3),
        amount=Money(Decimal("29.00"), "EUR"),
        status=HostedBillingLog.Status.RETRYING,
        retry_count=1,
        next_retry_date=timezone.now() - timedelta(minutes=5),
        error_code="exception",
    )
    HostedSubscription.objects.filter(pk=hosted.pk).update(
        status=HostedSubscription.Status.PAST_DUE
    )

    assert retry_hosted_billing(str(legacy.pk)) == "left_for_staff"
    process_due_billing()

    assert provider.calls == []
    legacy.refresh_from_db()
    assert legacy.status == HostedBillingLog.Status.PROCESSING
    assert legacy.charge_attempt["left_for_staff"]


# ============================================================
# Card update, reactivation, switch to annual billing
# ============================================================


def test_a_card_update_pays_the_overdue_renewal_and_its_queued_retry_charges_nothing(
    hosted, provider, outbox
):
    provider.script = ["declined", "paid"]
    process_due_billing()
    log = _only_log(hosted)
    hosted.airwallex_consent_id = "cst_new_card"
    hosted.save(update_fields=["airwallex_consent_id"])

    assert billing.recover_overdue_renewal(hosted) == "succeeded"
    _time_passes(log)
    retry_hosted_billing(str(log.pk))  # the retry queued after the refusal fires

    assert [call["key"] for call in provider.calls] == [_key(hosted, 2), _key(hosted, 2, attempt=2)]
    assert provider.calls[1]["token"] == "cst_new_card"
    assert provider.charges == [_key(hosted, 2, attempt=2)]
    log.refresh_from_db()
    assert log.status == HostedBillingLog.Status.SUCCESSFUL
    hosted.refresh_from_db()
    assert hosted.status == HostedSubscription.Status.ACTIVE
    assert hosted.billing_cycle_count == 2


def test_a_card_update_while_the_renewal_is_being_confirmed_charges_nothing(
    hosted, provider, outbox
):
    provider.script = ["pending"]
    process_due_billing()
    HostedSubscription.objects.filter(pk=hosted.pk).update(
        status=HostedSubscription.Status.PAST_DUE
    )
    hosted.refresh_from_db()

    assert billing.recover_overdue_renewal(hosted) == "in_flight"
    assert len(provider.calls) == 1


def test_a_store_is_not_suspended_while_its_payment_is_being_confirmed(hosted, provider, outbox):
    provider.script = ["declined", "pending"]
    process_due_billing()
    assert billing.recover_overdue_renewal(hosted) == "unknown"
    HostedSubscription.objects.filter(pk=hosted.pk).update(
        grace_period_end_date=timezone.now() - timedelta(hours=1)
    )

    process_grace_periods()

    hosted.refresh_from_db()
    assert hosted.status == HostedSubscription.Status.PAST_DUE
    assert "hosted_suspended" not in outbox["billing"]

    _time_passes(_only_log(hosted))
    process_due_billing()  # confirmed: it was paid

    assert provider.charges == [_key(hosted, 2, attempt=2)]
    hosted.refresh_from_db()
    assert hosted.status == HostedSubscription.Status.ACTIVE
    assert hosted.grace_period_end_date is None


def _suspended(subscription):
    HostedSubscription.objects.filter(pk=subscription.pk).update(
        status=HostedSubscription.Status.SUSPENDED,
        next_billing_date=timezone.now() + timedelta(days=3),
    )
    subscription.refresh_from_db()
    return subscription


def test_reactivating_twice_while_the_first_charge_is_being_confirmed_charges_once(
    hosted, provider, outbox, client, merchant
):
    _suspended(hosted)
    provider.script = ["pending"]
    client.force_login(merchant, backend="django.contrib.auth.backends.ModelBackend")
    with translation.override("en"):
        url = reverse("accounts:hosting_reactivate")

    first = client.post(url)
    second = client.post(url)  # a double click, or a retry after "being confirmed"

    assert first.status_code == second.status_code == 302
    assert len(provider.calls) == 1
    hosted.refresh_from_db()
    assert hosted.status == HostedSubscription.Status.SUSPENDED  # active once confirmed
    assert outbox["hosting"] == []

    log = _only_log(hosted, purpose=HostedBillingLog.Purpose.REACTIVATION)
    _time_passes(log)
    process_due_billing()

    assert [call["key"] for call in provider.calls] == [_key(hosted, 2, "r")] * 2
    assert provider.charges == [_key(hosted, 2, "r")]
    hosted.refresh_from_db()
    assert hosted.status == HostedSubscription.Status.ACTIVE
    assert hosted.billing_cycle_count == 2
    assert outbox["hosting"] == ["hosted_reactivation_confirmed"]


def test_a_refused_reactivation_is_tried_again_under_a_new_key(hosted, provider, outbox, merchant):
    _suspended(hosted)
    provider.script = ["declined", "paid"]
    api = APIClient()
    api.force_authenticate(merchant)

    refused = api.post("/api/hq/account/hosting/reactivate/")
    paid = api.post("/api/hq/account/hosting/reactivate/")

    assert refused.status_code == 402
    assert paid.status_code == 200
    assert paid.json()["data"]["amount_charged"] == "29.00"
    assert [call["key"] for call in provider.calls] == [
        _key(hosted, 2, "r"),
        _key(hosted, 2, "r", attempt=2),
    ]
    assert provider.charges == [_key(hosted, 2, "r", attempt=2)]
    hosted.refresh_from_db()
    assert hosted.status == HostedSubscription.Status.ACTIVE


def test_switching_to_annual_while_its_charge_is_being_confirmed_charges_nothing_more(
    hosted, provider, outbox, merchant
):
    now = timezone.now()
    HostedSubscription.objects.filter(pk=hosted.pk).update(
        current_period_start=now - timedelta(days=10),
        current_period_end=now + timedelta(days=20),
        next_billing_date=now + timedelta(days=20),
    )
    provider.script = ["pending"]
    api = APIClient()
    api.force_authenticate(merchant)

    first = api.post("/api/hq/account/hosting/change-interval/")
    second = api.post("/api/hq/account/hosting/change-interval/")

    assert first.status_code == 202 and first.json()["pending"] is True
    assert second.status_code == 409
    assert len(provider.calls) == 1
    hosted.refresh_from_db()
    assert hosted.billing_interval == HostedSubscription.BillingInterval.MONTHLY

    log = _only_log(hosted, purpose=HostedBillingLog.Purpose.INTERVAL_CHANGE)
    _time_passes(log)
    process_due_billing()

    assert provider.charges == [_key(hosted, 2, "i")]
    hosted.refresh_from_db()
    assert hosted.billing_interval == HostedSubscription.BillingInterval.ANNUAL
    assert hosted.next_billing_date > now + timedelta(days=360)
    assert outbox["hosting"] == ["hosted_interval_changed"]


# ============================================================
# Nothing destructive while a charge is being confirmed
# ============================================================


def _cancelled_past_its_countdown(subscription):
    HostedSubscription.objects.filter(pk=subscription.pk).update(
        status=HostedSubscription.Status.CANCELLED,
        cancellation_type=HostedSubscription.CancellationType.END_OF_PERIOD,
        termination_scheduled_at=timezone.now() - timedelta(hours=1),
        next_billing_date=timezone.now() + timedelta(days=3),
    )
    subscription.refresh_from_db()
    return subscription


def test_a_cancelled_store_is_not_terminated_while_its_reactivation_is_being_confirmed(
    hosted, provider, outbox
):
    from license_checkout.tasks import process_terminations

    _cancelled_past_its_countdown(hosted)
    provider.script = ["pending"]
    assert billing.reactivate_hosted_subscription(hosted) == "unknown"

    process_terminations()

    hosted.refresh_from_db()
    assert hosted.status == HostedSubscription.Status.CANCELLED
    assert "hosted_terminated" not in outbox["billing"]

    _time_passes(_only_log(hosted, purpose=HostedBillingLog.Purpose.REACTIVATION))
    process_due_billing()  # confirmed: it was paid

    hosted.refresh_from_db()
    assert hosted.status == HostedSubscription.Status.ACTIVE
    assert hosted.termination_scheduled_at is None


def test_a_terminated_store_is_not_revived_by_a_late_confirmation_but_left_for_a_refund(
    hosted, provider, outbox
):
    _cancelled_past_its_countdown(hosted)
    provider.script = ["pending"]
    billing.reactivate_hosted_subscription(hosted)
    HostedSubscription.objects.filter(pk=hosted.pk).update(
        status=HostedSubscription.Status.TERMINATED
    )
    log = _only_log(hosted, purpose=HostedBillingLog.Purpose.REACTIVATION)
    _time_passes(log)

    process_due_billing()

    hosted.refresh_from_db()
    log.refresh_from_db()
    assert hosted.status == HostedSubscription.Status.TERMINATED
    assert log.status == HostedBillingLog.Status.PROCESSING
    assert log.error_code == "paid_after_termination"
    assert log.charge_attempt["left_for_staff"]["reason"].endswith("refund due")
    assert outbox["hosting"] == []


def test_a_renewal_confirmed_after_an_interval_change_settles_the_interval_it_was_charged_for(
    hosted, provider, outbox
):
    HostedSubscription.objects.filter(pk=hosted.pk).update(
        billing_interval=HostedSubscription.BillingInterval.ANNUAL
    )
    provider.script = ["pending"]
    process_due_billing()
    # Annual to monthly takes effect at the next renewal, and is allowed meanwhile
    HostedSubscription.objects.filter(pk=hosted.pk).update(
        billing_interval=HostedSubscription.BillingInterval.MONTHLY
    )
    log = _only_log(hosted, purpose=HostedBillingLog.Purpose.RENEWAL)
    assert log.charge_attempt["interval"] == "annual"
    assert log.charge_attempt["kind"] == HostedBillingLog.Purpose.RENEWAL

    _time_passes(log)
    process_due_billing()  # confirmed: it was paid

    hosted.refresh_from_db()
    assert hosted.billing_cycle_count == 2
    assert hosted.billing_interval == HostedSubscription.BillingInterval.MONTHLY
    assert hosted.next_billing_date - hosted.current_period_start > timedelta(days=360)


def test_cancelling_while_an_annual_conversion_is_confirmed_keeps_the_year_that_was_paid_for(
    hosted, provider, outbox
):
    now = timezone.now()
    HostedSubscription.objects.filter(pk=hosted.pk).update(
        current_period_start=now - timedelta(days=10),
        current_period_end=now + timedelta(days=20),
        next_billing_date=now + timedelta(days=20),
    )
    hosted.refresh_from_db()
    provider.script = ["pending"]
    assert billing.switch_to_annual_billing(hosted, Decimal("250.00")) == "unknown"
    # The merchant cancels meanwhile: access until the old period end, then 30 days
    HostedSubscription.objects.filter(pk=hosted.pk).update(
        status=HostedSubscription.Status.CANCELLED,
        cancellation_type=HostedSubscription.CancellationType.END_OF_PERIOD,
        cancelled_at=now,
        termination_scheduled_at=now + timedelta(days=50),
    )
    log = _only_log(hosted, purpose=HostedBillingLog.Purpose.INTERVAL_CHANGE)
    _time_passes(log)

    process_due_billing()  # confirmed: the year was paid

    hosted.refresh_from_db()
    assert hosted.status == HostedSubscription.Status.CANCELLED
    assert hosted.billing_interval == HostedSubscription.BillingInterval.ANNUAL
    assert hosted.termination_scheduled_at == hosted.current_period_end + timedelta(days=30)
    assert hosted.termination_scheduled_at > now + timedelta(days=390)
