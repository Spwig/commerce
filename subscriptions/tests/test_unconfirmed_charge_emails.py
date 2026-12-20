"""
A charge with no outcome yet is never emailed as a failed payment.

The money may have been taken, so the customer gets no payment-failed email while the
charge is being confirmed, however many times billing runs meanwhile. Once the
confirmation finds the outcome, the customer gets the one email that fits: payment
received, or payment failed with a plain reason (never the provider's own text), once.

The emails are checked where they are sent, through the real subscription events.
"""

from unittest import mock

import pytest

from subscriptions.tasks import (
    confirm_unsettled_charge,
    process_due_subscriptions,
    retry_billing_cycle,
)
from subscriptions.tests.billing_steps import STANDARD_PRICE, Plans
from subscriptions.tests.fake_gateway import fake_gateway

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

RAW = "Issuer said 05 (raw provider text 7723)"
FAILED = "subscription_payment_failed"
PAID = "subscription_payment_success"


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def plans():
    return Plans()


@pytest.fixture
def emails():
    """The emails sent, as the email service is asked to send them."""
    with (
        mock.patch(
            "email_system.services.email_sender.EmailSendingService.send_template_email"
        ) as send,
        mock.patch.object(confirm_unsettled_charge, "apply_async"),
        mock.patch.object(retry_billing_cycle, "apply_async"),
    ):
        yield send


def _sent(emails, template):
    return [
        call.kwargs for call in emails.call_args_list if call.kwargs["template_type"] == template
    ]


def _no_outcome_then(plans, gateway, emails):
    """A renewal charged with no outcome, while billing runs again an hour later."""
    subscription = plans.subscription(plans.standard)
    gateway.answer({"status": "failed", "error_code": "PROVIDER_ERROR", "error_message": RAW})
    process_due_subscriptions()
    process_due_subscriptions()  # an hour later
    log = subscription.billing_logs.get()
    assert log.status == "processing"
    assert _sent(emails, FAILED) == []
    assert _sent(emails, PAID) == []
    return subscription, log


def test_charge_without_an_outcome_is_not_emailed_as_failed(plans, gateway, emails):
    subscription, _log = _no_outcome_then(plans, gateway, emails)

    subscription.refresh_from_db()
    assert subscription.status == "active"  # not past due: it may have been paid
    assert len(gateway.charges) == 1


def test_refusal_found_by_the_confirmation_is_emailed_once_with_a_plain_reason(
    plans, gateway, emails
):
    subscription, log = _no_outcome_then(plans, gateway, emails)
    gateway.answer({"status": "failed", "error_code": "insufficient_funds", "error_message": RAW})

    confirm_unsettled_charge(str(log.pk))
    confirm_unsettled_charge(str(log.pk), 1)  # a round delivered twice

    (failed,) = _sent(emails, FAILED)
    assert failed["to_email"] == subscription.user.email
    assert failed["context"]["failure_reason"] == "Your card has insufficient funds."
    assert RAW not in str(failed["context"])
    assert _sent(emails, PAID) == []
    subscription.refresh_from_db()
    assert subscription.status == "past_due"
    assert len(gateway.charges) == 2  # asked once more, under the same key


def test_payment_found_by_the_confirmation_is_emailed_as_received_only(plans, gateway, emails):
    subscription, log = _no_outcome_then(plans, gateway, emails)

    confirm_unsettled_charge(str(log.pk))  # the provider says it was paid

    assert len(_sent(emails, PAID)) == 1
    assert _sent(emails, FAILED) == []
    log.refresh_from_db()
    assert log.status == "successful"
    assert gateway.taken == [STANDARD_PRICE]
