"""
The provider decides whether a payment succeeded; nothing else may.

A customer who was charged used to be left with an unpaid order, or a payment
marked failed, when:

- the payment had no card digits (GrabPay, PayPal): saving it broke on a null;
- the browser had already completed it, so the provider refused our confirm;
- the status lookup itself failed (provider unreachable for a moment);
- it was paid on a second attempt after a decline;
- the customer left before the store checked, and only a webhook reported it.

The reverse must hold too: no order is paid without its own captured payment.

Provider responses below have the shapes the Stripe and PayPal components return.
"""

import uuid
from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.db import connection
from django.utils import timezone
from djmoney.money import Money

from payment_providers.models import PaymentIntent, PaymentTransaction, PaymentWebhook
from payment_providers.services.payment_orchestration_service import (
    PaymentOrchestrationService,
    clean_client_metadata,
)
from payment_providers.services.webhook_service import WebhookService
from tests.factories import (
    CartItemFactory,
    CheckoutSessionFactory,
    OrderFactory,
    PaymentProviderAccountFactory,
    ProductFactory,
    UserFactory,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.checkout]

GET_PROVIDER = "payment_providers.models.PaymentProviderAccount.get_provider_instance"
REGISTRY = "payment_providers.services.webhook_service.ProviderRegistry.get_provider"

PAID = {
    "success": True,
    "status": "succeeded",
    "provider_status": "succeeded",
    "requires_action": False,
    "payment_method_type": "card",
    "payment_method_last4": "4242",
    "error": None,
}
NOT_PAID = {
    **PAID,
    "status": "requires_payment_method",
    "provider_status": "requires_payment_method",
    "payment_method_type": None,
    "payment_method_last4": None,
}
# What the Stripe component returns when Stripe refuses a confirm, or any call fails.
REFUSED = {
    "success": False,
    "status": "failed",
    "requires_action": False,
    "message": "You cannot confirm this PaymentIntent because it has already succeeded.",
    "error": {"code": "stripe_error", "message": "You cannot confirm this PaymentIntent"},
}
LOOKUP_FAILED = {
    "success": False,
    "status": "failed",
    "provider_status": None,
    "requires_action": False,
    "error": {"code": "stripe_error", "message": "Connection to Stripe timed out"},
}


@pytest.fixture
def order():
    return OrderFactory(payment_status="unpaid", amount_paid=Decimal("0.00"))


@pytest.fixture
def intent(order):
    return PaymentIntent.objects.create(
        checkout_session=CheckoutSessionFactory(),
        provider_account=PaymentProviderAccountFactory(),
        order=order,
        provider_intent_id="pi_follow_provider_1",
        amount=Money(Decimal("114.87"), "USD"),
        status="created",
        expires_at=timezone.now() + timedelta(hours=1),
    )


@pytest.fixture
def provider():
    """The intent's provider. By default it says the payment has not been made."""
    stub = mock.MagicMock()
    stub.capabilities = {"reliable_payment_status": True}
    stub.retrieve_payment_intent.return_value = NOT_PAID
    stub.confirm_payment_intent.return_value = REFUSED
    stub.translate_subscription_webhook.return_value = None
    with mock.patch(GET_PROVIDER, return_value=stub), mock.patch(REGISTRY):
        yield stub


def _assert_paid(intent, order):
    intent.refresh_from_db()
    order.refresh_from_db()
    assert intent.status == "succeeded"
    assert order.payment_status == "paid"
    assert order.amount_paid == intent.amount
    assert PaymentTransaction.objects.filter(order=order, status="completed").count() == 1


def _assert_still_open(intent, order, status="created"):
    intent.refresh_from_db()
    order.refresh_from_db()
    assert intent.status == status
    assert order.payment_status == "unpaid"
    assert not PaymentTransaction.objects.filter(order=order).exists()


class TestPaymentsWithoutCardDetails:
    @pytest.mark.parametrize(
        "details,saved_type,saved_last4",
        [
            ({"payment_method_type": "grabpay", "payment_method_last4": None}, "grabpay", ""),
            ({"payment_method_type": "paypal", "payment_method_last4": None}, "paypal", ""),
            ({"payment_method_type": None, "payment_method_last4": None}, "", ""),
            ({}, "", ""),
            (
                {"payment_method_type": "x" * 80, "payment_method_last4": "**** 4242"},
                "x" * 50,
                "4242",
            ),
        ],
    )
    def test_payment_without_usable_card_details_still_pays_the_order(
        self, intent, order, details, saved_type, saved_last4
    ):
        ok, _ = PaymentOrchestrationService.handle_payment_success(
            intent, {"status": "succeeded", **details}
        )
        assert ok
        _assert_paid(intent, order)
        txn = PaymentTransaction.objects.get(order=order)
        assert (txn.payment_method_type, txn.payment_method_last4) == (saved_type, saved_last4)
        assert (order.payment_method_last4 or "") == saved_last4


class TestConfirm:
    def test_payment_the_browser_already_completed_is_confirmed(self, intent, order, provider):
        """Stripe refuses to confirm it again; that must not turn it into a failure."""
        provider.retrieve_payment_intent.return_value = PAID
        ok, message = PaymentOrchestrationService.confirm_payment_intent(intent)
        assert ok, message
        _assert_paid(intent, order)

    def test_confirm_after_a_webhook_settled_the_payment_reports_success(
        self, intent, order, provider
    ):
        PaymentOrchestrationService.handle_payment_success(intent, PAID)
        intent.refresh_from_db()
        ok, message = PaymentOrchestrationService.confirm_payment_intent(intent)
        assert ok, message
        provider.confirm_payment_intent.assert_not_called()
        _assert_paid(intent, order)

    def test_declined_payment_is_marked_failed_with_the_reason(self, intent, order, provider):
        provider.confirm_payment_intent.return_value = {
            **REFUSED,
            "message": "Your card was declined.",
            "error": {"code": "card_declined", "message": "Your card was declined."},
        }
        ok, message = PaymentOrchestrationService.confirm_payment_intent(intent)
        assert (ok, message) == (False, "Your card was declined.")
        _assert_still_open(intent, order, status="failed")
        assert intent.error_code == "card_declined"

    def test_payment_stays_open_when_the_provider_cannot_be_reached(self, intent, order, provider):
        """Not knowing is not a failure: a later check can still settle it."""
        provider.retrieve_payment_intent.return_value = LOOKUP_FAILED
        ok, message = PaymentOrchestrationService.confirm_payment_intent(intent)
        assert not ok
        _assert_still_open(intent, order)

        provider.retrieve_payment_intent.return_value = PAID
        PaymentOrchestrationService.verify_and_sync_payment_status(intent)
        _assert_paid(intent, order)

    def test_payment_still_processing_is_not_failed(self, intent, order, provider):
        provider.retrieve_payment_intent.return_value = {**NOT_PAID, "status": "processing"}
        ok, message = PaymentOrchestrationService.confirm_payment_intent(intent)
        assert ok, message
        _assert_still_open(intent, order, status="processing")

    def test_refused_attempt_the_customer_can_repeat_stays_open(self, intent, order, provider):
        """PayPal: the chosen card was declined, the order still waits for the customer."""
        provider.confirm_payment_intent.return_value = {**REFUSED, "message": "Declined"}
        provider.retrieve_payment_intent.return_value = {
            **NOT_PAID,
            "status": "requires_action",
            "requires_action": True,
            "action": None,
        }
        ok, message = PaymentOrchestrationService.confirm_payment_intent(intent)
        assert (ok, message) == (False, "Declined")
        _assert_still_open(intent, order, status="requires_action")

    def test_decline_stands_if_the_providers_status_is_not_reliable(
        self, client, intent, order, provider
    ):
        """PayPal component up to 1.3.0: the order is COMPLETED, its capture was DECLINED."""
        provider.capabilities = {}
        provider.confirm_payment_intent.return_value = {
            **REFUSED,
            "message": "",
            "error": {"code": "capture_failed", "message": "Payment capture failed"},
        }
        provider.retrieve_payment_intent.return_value = {**PAID, "payment_method_type": "paypal"}
        ok, _ = PaymentOrchestrationService.confirm_payment_intent(intent)
        assert not ok
        _assert_still_open(intent, order, status="failed")

        assert client.get(f"/api/payments/intents/{intent.pk}/").json()["status"] == "failed"
        assert not PaymentOrchestrationService.confirm_payment_intent(intent)[0]
        _assert_still_open(intent, order, status="failed")

    def test_crashed_confirmation_needs_a_reliable_status_to_count_as_paid(
        self, intent, order, provider
    ):
        provider.capabilities = {}
        provider.confirm_payment_intent.side_effect = TimeoutError()
        provider.retrieve_payment_intent.return_value = PAID
        assert not PaymentOrchestrationService.confirm_payment_intent(intent)[0]
        _assert_still_open(intent, order)

    def test_old_stripe_component_is_understood_without_the_declaration(
        self, intent, order, provider
    ):
        provider.capabilities = {}
        provider.confirm_payment_intent.return_value = {**REFUSED}
        provider.retrieve_payment_intent.return_value = PAID
        ok, message = PaymentOrchestrationService.confirm_payment_intent(intent)
        assert ok, message
        _assert_paid(intent, order)

    def test_waiting_for_3d_secure_is_not_failed(self, intent, order, provider):
        """Stripe component up to 1.5.1 reports this with success=False."""
        provider.confirm_payment_intent.return_value = {
            **REFUSED,
            "status": "requires_action",
            "requires_action": True,
            "action": {"type": "use_stripe_sdk", "url": None, "data": {"id": "x"}},
            "error": None,
        }
        ok, message = PaymentOrchestrationService.confirm_payment_intent(intent)
        assert ok, message
        _assert_still_open(intent, order, status="requires_action")

    @pytest.mark.parametrize("stale_answer", ["processing", "requires_action", "refused"])
    def test_webhook_settling_during_confirm_is_not_overwritten(
        self, intent, order, provider, stale_answer
    ):
        """Our answer was fetched just before the webhook; it arrives after it."""

        def confirm(**kwargs):
            PaymentOrchestrationService.handle_payment_success(
                PaymentIntent.objects.get(pk=intent.pk), PAID
            )
            if stale_answer == "refused":
                return REFUSED
            return {
                **NOT_PAID,
                "status": stale_answer,
                "requires_action": stale_answer == "requires_action",
            }

        provider.confirm_payment_intent.side_effect = confirm
        ok, message = PaymentOrchestrationService.confirm_payment_intent(intent)
        assert ok, message
        assert intent.status == "succeeded"
        _assert_paid(intent, order)

    def test_paid_on_a_second_attempt_after_a_decline(self, intent, order, provider):
        intent.mark_failed(error_code="card_declined", error_message="Declined")
        provider.retrieve_payment_intent.return_value = PAID
        ok, message = PaymentOrchestrationService.confirm_payment_intent(intent)
        assert ok, message
        provider.confirm_payment_intent.assert_not_called()
        _assert_paid(intent, order)

    def test_provider_error_settles_by_status_and_hides_internal_details(
        self, client, intent, order, provider
    ):
        provider.confirm_payment_intent.side_effect = TypeError("secret internals")
        url = f"/api/payments/intents/{intent.pk}/confirm/"
        resp = client.post(url, {}, content_type="application/json")
        assert resp.status_code == 400
        assert "secret internals" not in resp.content.decode()
        _assert_still_open(intent, order)

        provider.retrieve_payment_intent.return_value = PAID
        resp = client.post(url, {}, content_type="application/json")
        assert resp.status_code == 200
        assert resp.json()["status"] == "succeeded"
        _assert_paid(intent, order)


class TestStatusCheck:
    def test_failed_lookup_does_not_fail_the_payment(self, client, intent, order, provider):
        provider.retrieve_payment_intent.return_value = LOOKUP_FAILED
        resp = client.get(f"/api/payments/intents/{intent.pk}/")
        assert resp.json()["status"] == "created"
        _assert_still_open(intent, order)

    def test_provider_reporting_a_failed_payment_marks_it_failed(self, intent, order, provider):
        provider.retrieve_payment_intent.return_value = {**NOT_PAID, "status": "failed"}
        PaymentOrchestrationService.verify_and_sync_payment_status(intent)
        _assert_still_open(intent, order, status="failed")

    def test_bank_payment_in_progress_is_remembered(self, intent, order, provider):
        provider.retrieve_payment_intent.return_value = {**NOT_PAID, "status": "processing"}
        PaymentOrchestrationService.verify_and_sync_payment_status(intent)
        _assert_still_open(intent, order, status="processing")
        provider.retrieve_payment_intent.return_value = PAID
        PaymentOrchestrationService.verify_and_sync_payment_status(intent)
        _assert_paid(intent, order)

    def test_payment_canceled_at_the_provider_is_closed(self, intent, order, provider):
        provider.retrieve_payment_intent.return_value = {**NOT_PAID, "status": "canceled"}
        PaymentOrchestrationService.verify_and_sync_payment_status(intent)
        _assert_still_open(intent, order, status="canceled")
        assert order.status != "cancelled"

    def test_payment_wrongly_marked_failed_is_settled(self, client, intent, order, provider):
        """Recovers orders the old code marked failed although the customer had paid."""
        intent.mark_failed(error_code="stripe_error", error_message="Refused")
        provider.retrieve_payment_intent.return_value = PAID
        resp = client.get(f"/api/payments/intents/{intent.pk}/")
        assert resp.json()["status"] == "succeeded"
        _assert_paid(intent, order)

    def test_late_failure_does_not_undo_a_paid_intent(self, intent, order):
        stale = PaymentIntent.objects.get(pk=intent.pk)
        PaymentOrchestrationService.handle_payment_success(intent, PAID)
        PaymentOrchestrationService.handle_payment_failure(stale, "card_declined", "Declined")
        assert stale.status == "succeeded"
        _assert_paid(intent, order)


class TestWebhooks:
    """Events whose result has no payment_intent_id, like the Stripe component's."""

    def _deliver(self, intent, provider, event_type, result, event_id="evt_1"):
        provider.process_webhook.return_value = {"success": True, "raw_event": {}, **result}
        return WebhookService.process_webhook(
            provider_slug=intent.provider_account.component.slug,
            payload={"id": event_id, "type": event_type},
            headers={},
            raw_payload=b"{}",
            provider_account=intent.provider_account,
        )

    def _succeeded(self, intent):
        return {
            "action": "payment_completed",
            "transaction_id": intent.provider_intent_id,
            "status": "completed",
            "amount": Decimal("114.87"),
            "currency": "USD",
        }

    def test_webhook_pays_the_order_when_the_customer_never_came_back(
        self, intent, order, provider
    ):
        provider.retrieve_payment_intent.return_value = PAID
        ok, message = self._deliver(
            intent, provider, "payment_intent.succeeded", self._succeeded(intent)
        )
        assert ok, message
        _assert_paid(intent, order)
        assert PaymentWebhook.objects.get(event_id="evt_1").processed

    def test_hosted_checkout_webhook_is_matched_by_its_session(self, intent, order, provider):
        PaymentIntent.objects.filter(pk=intent.pk).update(provider_intent_id="cs_hosted_1")
        provider.retrieve_payment_intent.return_value = PAID
        ok, message = self._deliver(
            intent,
            provider,
            "checkout.session.completed",
            {**self._succeeded(intent), "transaction_id": "pi_other", "session_id": "cs_hosted_1"},
        )
        assert ok, message
        _assert_paid(intent, order)

    def test_provider_delivers_again_when_the_payment_could_not_be_checked(
        self, client, intent, order, provider
    ):
        """Only an error response makes a provider send the event again."""
        provider.retrieve_payment_intent.return_value = LOOKUP_FAILED
        provider.process_webhook.return_value = {"success": True, **self._succeeded(intent)}
        payload = {"id": "evt_1", "type": "payment_intent.succeeded"}
        with mock.patch(
            "payment_providers.views.handlers._load_verified_webhook",
            return_value=(payload, b"{}", {}, "", intent.provider_account),
        ):
            resp = client.post("/webhooks/payments/stripe/", payload, "application/json")
        assert resp.status_code == 500
        _assert_still_open(intent, order)
        assert not PaymentWebhook.objects.filter(event_id="evt_1").exists()

        provider.retrieve_payment_intent.return_value = PAID
        ok, message = self._deliver(
            intent, provider, "payment_intent.succeeded", self._succeeded(intent)
        )
        assert ok, message
        _assert_paid(intent, order)

    def test_declined_attempt_leaves_the_payment_open_for_another_card(
        self, intent, order, provider
    ):
        ok, _ = self._deliver(
            intent,
            provider,
            "payment_intent.payment_failed",
            {"action": "payment_failed", "transaction_id": intent.provider_intent_id},
        )
        assert ok
        _assert_still_open(intent, order)

    def test_webhook_about_a_failed_bank_debit(
        self, intent, order, provider, django_capture_on_commit_callbacks
    ):
        """Days later, and Stripe says that the payment waits for another method."""
        type(order).objects.filter(pk=order.pk).update(status="pending")
        provider.cancel_payment_intent.return_value = {"success": True}
        long_ago = (timezone.now() - timedelta(days=3)).isoformat()
        PaymentIntent.objects.filter(pk=intent.pk).update(
            status="processing",
            client_secret="secret",
            checkout_session=None,
            metadata={"checkout": {}, "contents": [], "in_progress_since": long_ago},
        )
        with django_capture_on_commit_callbacks(execute=True):
            ok, message = self._deliver(
                intent,
                provider,
                "payment_intent.payment_failed",
                {"transaction_id": intent.provider_intent_id, "status": "failed"},
            )
        assert ok, message
        order.refresh_from_db()
        assert order.status == "cancelled"
        provider.cancel_payment_intent.assert_called_with(intent_id=intent.provider_intent_id)

    def test_late_decline_event_does_not_undo_a_paid_order(self, intent, order, provider):
        """Stripe doesn't deliver events in order: a decline can arrive after the success."""
        PaymentOrchestrationService.handle_payment_success(intent, PAID)
        provider.retrieve_payment_intent.return_value = PAID
        ok, _ = self._deliver(
            intent,
            provider,
            "payment_intent.payment_failed",
            {"action": "payment_failed", "transaction_id": intent.provider_intent_id},
        )
        assert ok
        _assert_paid(intent, order)

    def test_canceled_payment_that_was_paid_after_all_is_recorded(self, intent, order, provider):
        PaymentIntent.objects.filter(pk=intent.pk).update(status="canceled")
        provider.retrieve_payment_intent.return_value = PAID
        ok, message = self._deliver(
            intent, provider, "payment_intent.succeeded", self._succeeded(intent)
        )
        assert ok, message
        _assert_paid(intent, order)

    def test_payment_for_a_cancelled_order_is_pointed_out_to_staff(self, intent, order, provider):
        PaymentOrchestrationService.cancel_payment_intent(intent)
        provider.retrieve_payment_intent.return_value = PAID
        self._deliver(intent, provider, "payment_intent.succeeded", self._succeeded(intent))
        _assert_paid(intent, order)
        assert order.status == "cancelled"
        assert "arrived after this order was cancelled" in order.order_notes.get().note

    def test_event_without_a_payment_needs_a_reliable_status(self, intent, order, provider):
        """PayPal component up to 1.3.0: "approved" arrives late, the capture was declined."""
        provider.capabilities = {}
        provider.retrieve_payment_intent.return_value = PAID
        approved = {"action": "order_approved", "transaction_id": intent.provider_intent_id}
        ok, message = self._deliver(intent, provider, "CHECKOUT.ORDER.APPROVED", approved)
        assert ok, message
        _assert_still_open(intent, order)

    def test_webhook_for_an_already_used_payment_is_not_requested_again(
        self, intent, order, provider
    ):
        PaymentOrchestrationService.handle_payment_success(intent, PAID)
        second = OrderFactory(payment_status="unpaid", amount_paid=Decimal("0.00"))
        replay = PaymentIntent.objects.get(pk=intent.pk)
        replay.pk, replay.order, replay.status = None, second, "created"
        replay.id = uuid.uuid4()
        replay.checkout_session = None
        replay.save(force_insert=True)
        PaymentIntent.objects.filter(pk=replay.pk).update(
            created_at=intent.created_at - timedelta(minutes=1)
        )
        provider.retrieve_payment_intent.return_value = PAID
        ok, message = self._deliver(
            intent, provider, "payment_intent.succeeded", self._succeeded(intent)
        )
        assert ok, message
        _assert_still_open(replay, second)

    def test_database_error_in_a_side_effect_does_not_undo_the_payment(
        self, intent, order, provider
    ):
        def broken(order):
            with connection.cursor() as cursor:
                cursor.execute("SELECT no_such_column FROM orders_order")

        provider.retrieve_payment_intent.return_value = PAID
        with mock.patch("loyalty.services.award_order_points", side_effect=broken):
            ok, message = self._deliver(
                intent, provider, "payment_intent.succeeded", self._succeeded(intent)
            )
        assert ok, message
        _assert_paid(intent, order)

    def test_event_the_provider_has_no_use_for_is_not_a_failure(self, intent, order, provider):
        # As BaseProvider.process_webhook() returns it for the Stripe component
        unknown = {"action": "unknown", "handled": False, "success": False}
        ok, message = self._deliver(intent, provider, "refund.created", unknown)
        assert ok, message
        webhook = PaymentWebhook.objects.get(event_id="evt_1")
        assert webhook.processed and not webhook.processing_error
        _assert_still_open(intent, order)

    def test_event_about_a_subscription_is_passed_on(self, intent, provider):
        """The payment part of a component doesn't know these events, its subscription part does."""
        unknown = {"action": "unknown", "handled": False, "success": False}
        event = mock.Mock()
        provider.translate_subscription_webhook.return_value = event
        with mock.patch(
            "subscriptions.event_processor.SubscriptionEventProcessor.process_event",
            return_value=(True, ""),
        ) as process_event:
            ok, message = self._deliver(intent, provider, "invoice.payment_succeeded", unknown)
        assert ok, message
        process_event.assert_called_once_with(event)

    def test_event_that_really_failed_stays_a_failure(self, intent, provider):
        failed = {"success": False, "message": "Could not read the event"}
        ok, message = self._deliver(intent, provider, "charge.refunded", failed)
        assert (ok, message) == (False, "Could not read the event")
        assert not PaymentWebhook.objects.get(event_id="evt_1").processed

    def test_another_accounts_webhook_cannot_touch_the_payment(self, intent, order, provider):
        provider.retrieve_payment_intent.return_value = PAID
        other = PaymentProviderAccountFactory()
        provider.process_webhook.return_value = {"success": True, **self._succeeded(intent)}
        WebhookService.process_webhook(
            provider_slug=other.component.slug,
            payload={"id": "evt_other", "type": "payment_intent.succeeded"},
            headers={},
            raw_payload=b"{}",
            provider_account=other,
        )
        _assert_still_open(intent, order)


class TestCancel:
    UNSUPPORTED = {"success": False, "message": "Not supported"}

    def test_payment_that_went_through_is_settled_instead_of_canceled(
        self, client, intent, order, provider
    ):
        provider.cancel_payment_intent.return_value = self.UNSUPPORTED
        provider.retrieve_payment_intent.return_value = PAID
        resp = client.post(f"/api/payments/intents/{intent.pk}/cancel/", {}, "application/json")
        assert resp.status_code == 400
        _assert_paid(intent, order)

    def test_webhook_settling_during_cancel_wins(self, intent, order, provider):
        def cancel(**kwargs):
            PaymentOrchestrationService.handle_payment_success(
                PaymentIntent.objects.get(pk=intent.pk), PAID
            )
            return {"success": True}

        provider.cancel_payment_intent.side_effect = cancel
        assert not PaymentOrchestrationService.cancel_payment_intent(intent)[0]
        _assert_paid(intent, order)
        assert order.status != "cancelled"

    @pytest.mark.parametrize(
        "answer",
        [
            LOOKUP_FAILED,
            {**NOT_PAID, "status": "processing"},
            {**NOT_PAID, "status": "authorized"},
            {**NOT_PAID, "status": "unknown"},
        ],
    )
    def test_payment_that_may_still_arrive_is_not_canceled(self, intent, order, provider, answer):
        provider.cancel_payment_intent.side_effect = TimeoutError()
        provider.retrieve_payment_intent.return_value = answer
        assert not PaymentOrchestrationService.cancel_payment_intent(intent)[0]
        finished = answer["status"] in ("processing", "authorized")
        _assert_still_open(intent, order, status=answer["status"] if finished else "created")

    def test_unpaid_payment_is_canceled_even_if_the_provider_cannot(self, intent, order, provider):
        provider.cancel_payment_intent.return_value = self.UNSUPPORTED
        ok, message = PaymentOrchestrationService.cancel_payment_intent(intent)
        assert ok, message
        intent.refresh_from_db()
        order.refresh_from_db()
        assert (intent.status, order.status) == ("canceled", "cancelled")


class TestOnePaymentOneOrder:
    def test_a_payment_cannot_pay_for_a_second_order(self, client, intent, order, provider):
        second = OrderFactory(payment_status="unpaid", amount_paid=Decimal("0.00"))
        replay = PaymentIntent.objects.create(
            provider_account=intent.provider_account,
            order=second,
            provider_intent_id=intent.provider_intent_id,
            amount=intent.amount,
            status="created",
            expires_at=intent.expires_at,
        )
        provider.retrieve_payment_intent.return_value = PAID
        provider.confirm_payment_intent.return_value = PAID
        assert PaymentOrchestrationService.confirm_payment_intent(intent)[0]
        assert not PaymentOrchestrationService.confirm_payment_intent(replay)[0]
        assert client.get(f"/api/payments/intents/{replay.pk}/").json()["status"] == "created"
        _assert_paid(intent, order)
        _assert_still_open(replay, second)

    def test_storefront_cannot_set_internal_payment_fields(self):
        """An idempotency key makes Stripe return an earlier, already paid payment."""
        sent = {
            "email": "a@example.com",
            "idempotency_key": "K",
            "order_id": "x",
            "channel": "pos",
            "marketplace": True,
            "gift_note": "Hi",
        }
        cleaned = clean_client_metadata(sent)
        assert cleaned.pop("custom") == {k: v for k, v in sent.items() if k != "email"}
        assert cleaned == {"email": "a@example.com"}
        assert clean_client_metadata(["not", "a", "dict"]) == {}

    def test_provider_gets_our_order_and_nothing_custom(self, provider, site_settings, warehouse):
        from tests.tier2.test_gateway_scenario_matrix import _ready_session

        account = PaymentProviderAccountFactory()
        provider.create_payment_intent_for_checkout.return_value = {
            "success": True,
            "provider_intent_id": "pi_new",
            "status": "created",
        }
        with mock.patch(
            "payment_providers.services.payment_orchestration_service.ProviderRegistry.get_provider"
        ):
            ok, created, message = PaymentOrchestrationService.create_payment_intent(
                _ready_session(account),
                account,
                "https://example.test/return",
                "https://example.test/cancel",
                metadata={"order_id": "x", "email": "a@example.com", "custom": {"a": 1}},
            )
        assert ok, message
        sent = provider.create_payment_intent_for_checkout.call_args.kwargs["metadata"]
        assert sent["order_id"] == str(created.order_id)
        assert "custom" not in sent

    def test_guest_cannot_pay_from_someone_elses_checkout(self, client, intent):
        """It would also open that order's confirmation page to them."""
        session = intent.checkout_session
        body = {
            "checkout_session_id": session.pk,
            "return_url": "https://example.test/return",
            "cancel_url": "https://example.test/cancel",
        }
        with mock.patch.object(
            PaymentOrchestrationService, "create_payment_intent", return_value=(False, None, "x")
        ) as create:
            client.session.save()
            assert (
                client.post("/api/payments/intents/", body, "application/json").status_code == 404
            )
            create.assert_not_called()

            browser = client.session
            browser["a"] = 1
            browser.save()
            client.cookies["sessionid"] = browser.session_key
            type(session.cart).objects.filter(pk=session.cart_id).update(
                user=None, session_key=browser.session_key
            )
            client.post("/api/payments/intents/", body, "application/json")
            create.assert_called_once()


class TestGiftCardHolds:
    """A hold on a checkout reduces one payment, so it may pay towards one order only."""

    @pytest.fixture
    def checkout(self, provider, site_settings, warehouse):
        """A 100.00 checkout and a function that starts a payment for it."""
        from tests.tier2.test_gateway_scenario_matrix import _ready_session

        account = PaymentProviderAccountFactory()
        session = _ready_session(account, price="100.00")
        numbers = iter(range(1, 10))
        provider.create_payment_intent_for_checkout.side_effect = lambda **kwargs: {
            "success": True,
            "provider_intent_id": f"pi_{next(numbers)}",
            "status": "created",
        }

        def start_payment():
            with mock.patch(
                "payment_providers.services.payment_orchestration_service"
                ".ProviderRegistry.get_provider"
            ):
                ok, intent, message = PaymentOrchestrationService.create_payment_intent(
                    session, account, "https://e.test/r", "https://e.test/c"
                )
            assert ok, message
            return intent

        return session, start_payment

    def _hold(self, session, value):
        from catalog.services.gift_card_tender_service import GiftCardTenderService
        from tests.integration.test_checkout_session_tenders import _card

        card = _card(ProductFactory(product_type="gift_card", status="published"), value)
        GiftCardTenderService.authorize_for_session(
            session, card.code, amount=Money(Decimal(value), "USD")
        )
        return card

    def _add_item(self, session, price):
        product = ProductFactory(digital=True, price=Decimal(price))
        CartItemFactory(cart=session.cart, product=product, quantity=1)

    def _settle(self, intent, capture_on_commit):
        with capture_on_commit(execute=True):
            assert PaymentOrchestrationService.handle_payment_success(intent, PAID)[0]
        return type(intent.order).objects.get(pk=intent.order_id)

    def test_one_hold_cannot_pay_for_several_orders(
        self, checkout, django_capture_on_commit_callbacks
    ):
        session, start_payment = checkout
        self._hold(session, "90.00")
        first = start_payment()
        self._add_item(session, "1.00")
        second = start_payment()
        assert (first.amount.amount, second.amount.amount) == (Decimal("10"), Decimal("11"))

        latest = self._settle(second, django_capture_on_commit_callbacks)
        earlier = self._settle(first, django_capture_on_commit_callbacks)
        assert (latest.payment_status, latest.amount_paid.amount) == ("paid", Decimal("101"))
        assert (earlier.payment_status, earlier.amount_paid.amount) == (
            "partially_paid",
            Decimal("10"),
        )
        assert earlier.paid_at is None
        note = earlier.order_notes.get().note
        assert "only partly paid" in note and "90.00 is still owed" in note
        assert f"placed order {latest.order_number} instead" in note

    def test_paying_the_replaced_order_first_does_not_take_the_hold(
        self, checkout, django_capture_on_commit_callbacks
    ):
        session, start_payment = checkout
        self._hold(session, "90.00")
        first = start_payment()
        self._add_item(session, "1.00")
        second = start_payment()
        earlier = self._settle(first, django_capture_on_commit_callbacks)
        latest = self._settle(second, django_capture_on_commit_callbacks)
        assert (earlier.payment_status, latest.payment_status) == ("partially_paid", "paid")

    @pytest.mark.parametrize("first_status", ["created", "failed"])
    def test_late_payment_for_a_replaced_order_leaves_the_new_checkout_alone(
        self, checkout, first_status, django_capture_on_commit_callbacks
    ):
        session, start_payment = checkout
        first = start_payment()
        PaymentIntent.objects.filter(pk=first.pk).update(status=first_status)
        self._add_item(session, "1.00")
        second = start_payment()
        first.refresh_from_db()
        self._settle(first, django_capture_on_commit_callbacks)
        second.refresh_from_db()
        assert second.checkout_session_id == session.pk
        assert session.cart.items.count() == 2
        assert self._settle(second, django_capture_on_commit_callbacks).payment_status == "paid"

    def test_payment_started_before_the_upgrade_is_checked_too(
        self, checkout, django_capture_on_commit_callbacks
    ):
        """Those did not record yet what gift cards were counted for."""
        session, start_payment = checkout
        self._hold(session, "40.00")
        first = start_payment()
        first.metadata.pop("tendered_amount")
        first.save(update_fields=["metadata"])
        self._add_item(session, "1.00")
        start_payment()
        first.refresh_from_db()
        order = self._settle(first, django_capture_on_commit_callbacks)
        assert order.payment_status == "partially_paid"

    def test_full_payment_from_before_the_upgrade_is_still_a_full_payment(
        self, checkout, django_capture_on_commit_callbacks
    ):
        """It was started before the gift card was applied to the same order."""
        session, start_payment = checkout
        full = start_payment()
        self._hold(session, "40.00")
        start_payment()
        for old in PaymentIntent.objects.filter(order=full.order):
            old.metadata.pop("tendered_amount")
            old.save(update_fields=["metadata"])
        self._add_item(session, "1.00")
        start_payment()
        full.refresh_from_db()
        assert self._settle(full, django_capture_on_commit_callbacks).payment_status == "paid"

    def test_two_part_payments_can_pay_an_order_in_full(
        self, checkout, django_capture_on_commit_callbacks
    ):
        session, start_payment = checkout
        self._hold(session, "40.00")
        sixty = start_payment()
        PaymentTransaction.objects.filter(order=sixty.order).update(status="voided")
        self._hold(session, "60.00")
        forty = start_payment()
        assert forty.order_id == sixty.order_id
        PaymentTransaction.objects.filter(order=sixty.order).update(status="voided")

        order = self._settle(sixty, django_capture_on_commit_callbacks)
        assert (order.payment_status, order.amount_paid.amount) == ("partially_paid", Decimal("60"))
        order = self._settle(forty, django_capture_on_commit_callbacks)
        assert (order.payment_status, order.amount_paid.amount) == ("paid", Decimal("100"))

    @pytest.mark.parametrize(
        "first_status,reliable,settled",
        [
            ("created", True, True),
            ("failed", True, True),
            ("created", False, True),
            ("failed", False, False),  # "paid" can also mean declined, or refunded since
            ("processing", False, False),  # or not captured yet
        ],
    )
    def test_money_already_paid_for_a_replaced_order_is_recorded(
        self,
        checkout,
        provider,
        first_status,
        reliable,
        settled,
        django_capture_on_commit_callbacks,
    ):
        session, start_payment = checkout
        first = start_payment()
        PaymentIntent.objects.filter(pk=first.pk).update(status=first_status)
        self._add_item(session, "1.00")
        provider.capabilities = {"reliable_payment_status": reliable}
        provider.cancel_payment_intent.return_value = {"success": False, "message": "Succeeded"}
        provider.retrieve_payment_intent.return_value = PAID
        if settled:
            with pytest.raises(AssertionError, match="went through"):
                start_payment()
        elif first_status == "processing":
            with pytest.raises(AssertionError, match="no longer in your cart"):
                start_payment()
            assert start_payment().order_id != first.order_id  # another purchase
        else:
            start_payment()
        first.refresh_from_db()
        assert (first.status == "succeeded") is settled

    @pytest.mark.parametrize("ended_by", ["clean-up", "cancel"])
    def test_expired_hold_of_an_old_payment_is_not_forgotten(
        self, checkout, ended_by, django_capture_on_commit_callbacks
    ):
        """Started before the upgrade, paid after its gift card was released."""
        from catalog.services.gift_card_tender_service import GiftCardTenderService

        session, start_payment = checkout
        self._hold(session, "40.00")
        old = start_payment()
        old.metadata.pop("tendered_amount")
        old.save(update_fields=["metadata"])
        if ended_by == "cancel":
            assert PaymentOrchestrationService.cancel_payment_intent(old)[0]
        else:
            PaymentIntent.objects.filter(pk=old.pk).update(expires_at=timezone.now())
            self._age_holds()
            assert GiftCardTenderService.expire_stale_holds() == 1
        old.refresh_from_db()
        order = self._settle(old, django_capture_on_commit_callbacks)
        assert order.payment_status == "partially_paid"

    def test_same_payment_is_not_counted_twice_for_one_order(
        self, checkout, django_capture_on_commit_callbacks
    ):
        session, start_payment = checkout
        self._hold(session, "40.00")
        first = start_payment()
        second = start_payment()
        PaymentIntent.objects.filter(pk=second.pk).update(
            provider_intent_id=first.provider_intent_id
        )
        PaymentTransaction.objects.filter(order=first.order).update(status="voided")
        self._settle(first, django_capture_on_commit_callbacks)
        second.refresh_from_db()
        order = self._settle(second, django_capture_on_commit_callbacks)
        assert (order.payment_status, order.amount_paid.amount) == ("partially_paid", Decimal("60"))
        assert order.payment_transactions.filter(transaction_type="charge").count() == 1

    def test_cancelled_order_without_online_payment_releases_its_holds(self, checkout):
        from catalog.services.gift_card_tender_service import GiftCardTenderService

        session, _ = checkout
        self._hold(session, "40.00")
        order = OrderFactory(payment_status="unpaid", status="pending")
        PaymentTransaction.objects.update(order=order)
        self._age_holds()
        assert GiftCardTenderService.expire_stale_holds() == 0  # cash may still come
        type(order).objects.filter(pk=order.pk).update(status="cancelled")
        assert GiftCardTenderService.expire_stale_holds() == 1

    def test_rest_of_a_gift_card_is_released_from_a_part_payment(
        self, checkout, django_capture_on_commit_callbacks
    ):
        session, start_payment = checkout
        self._hold(session, "20.00")
        self._hold(session, "30.00")
        intent = start_payment()
        holds = PaymentTransaction.objects.filter(order=intent.order, status="authorized")
        holds.filter(settlement_amount=Decimal("30.00")).update(status="voided")
        order = self._settle(intent, django_capture_on_commit_callbacks)
        assert (order.payment_status, order.amount_paid.amount) == ("partially_paid", Decimal("50"))
        assert not holds.exists()
        assert "50.00 is still owed" in order.order_notes.get().note

    def test_gift_card_applied_after_a_first_attempt_is_collected(
        self, checkout, django_capture_on_commit_callbacks
    ):
        session, start_payment = checkout
        first = start_payment()
        card = self._hold(session, "40.00")
        second = start_payment()
        assert second.order_id == first.order_id  # same total, same order
        order = self._settle(second, django_capture_on_commit_callbacks)
        assert (order.payment_status, order.amount_paid.amount) == ("paid", Decimal("100"))
        card.refresh_from_db()
        assert card.current_balance.amount == 0

    def _age_holds(self):
        PaymentTransaction.objects.filter(transaction_type="authorize").update(
            created_at=timezone.now() - timedelta(days=2)
        )

    @pytest.mark.parametrize("tender_type", ["gift_card", "wallet"])
    def test_holds_last_until_the_payment_is_over(self, checkout, tender_type):
        """Both clean-up jobs: not while the customer is paying, but not for ever either."""
        from catalog.services.gift_card_tender_service import GiftCardTenderService
        from wallet.models import CustomerWallet
        from wallet.tender_service import WalletTenderService

        sweep = {"gift_card": GiftCardTenderService, "wallet": WalletTenderService}[tender_type]
        session, start_payment = checkout
        self._hold(session, "40.00")
        if tender_type == "wallet":
            PaymentTransaction.objects.update(
                tender_type=tender_type,
                gift_card=None,
                wallet=CustomerWallet.objects.create(customer=session.cart.user),
            )
        intent = start_payment()
        payments = PaymentIntent.objects.filter(pk=intent.pk)
        self._age_holds()
        assert sweep.expire_stale_holds() == 0

        payments.update(expires_at=timezone.now() - timedelta(minutes=1), status="processing")
        assert sweep.expire_stale_holds() == 0
        payments.update(expires_at=timezone.now() - timedelta(days=15))  # never came
        assert sweep.expire_stale_holds() == 1

        PaymentTransaction.objects.update(status="authorized")
        payments.update(expires_at=timezone.now() - timedelta(minutes=1), status="created")
        assert sweep.expire_stale_holds() == 1

    def test_canceling_gives_the_gift_card_back_to_the_checkout(self, checkout, provider):
        session, start_payment = checkout
        self._hold(session, "40.00")
        first = start_payment()
        assert PaymentOrchestrationService.cancel_payment_intent(first)[0]
        assert not PaymentTransaction.objects.filter(order=first.order).exists()
        assert session.amount_due.amount == Decimal("60")

    def test_second_gift_card_that_covers_the_rest_pays_the_order(
        self, checkout, django_capture_on_commit_callbacks
    ):
        """Nothing is left to pay online, so the storefront completes the checkout directly."""
        from cart.services.checkout_service import CheckoutService

        session, start_payment = checkout
        cards = [self._hold(session, "90.00")]
        first = start_payment()
        cards.append(self._hold(session, "10.00"))
        with django_capture_on_commit_callbacks(execute=True):
            ok, message, order = CheckoutService.create_order(session)
        assert ok, message
        order.refresh_from_db()
        assert (order.payment_status, order.amount_paid.amount) == ("paid", Decimal("100"))
        for card in cards:
            card.refresh_from_db()
            assert card.current_balance.amount == 0
        first.refresh_from_db()
        assert first.status == "canceled"

    def test_replaced_payment_is_closed_at_the_provider(
        self, checkout, provider, django_capture_on_commit_callbacks
    ):
        session, start_payment = checkout
        start_payment()
        self._add_item(session, "1.00")
        with django_capture_on_commit_callbacks(execute=True):
            start_payment()
        provider.cancel_payment_intent.assert_called_once_with(intent_id="pi_1")


@pytest.mark.parametrize("payment_status", ["paid", "partially_refunded", "refunded"])
def test_extra_payment_changes_nothing_but_is_pointed_out(intent, order, payment_status):
    type(order).objects.filter(pk=order.pk).update(payment_status=payment_status)
    PaymentOrchestrationService.handle_payment_success(intent, PAID)
    order.refresh_from_db()
    assert order.payment_status == payment_status
    assert intent.provider_intent_id in order.order_notes.get().note


class TestConfirmationPage:
    def _visit(self, client, order):
        client.force_login(order.user, backend="django.contrib.auth.backends.ModelBackend")
        return client.get(f"/en/checkout/confirmation/{order.order_number}/")

    def test_landing_on_the_confirmation_page_settles_the_payment(
        self, client, intent, order, provider
    ):
        """After an embedded payment the browser comes straight here, and nothing else checks."""
        provider.retrieve_payment_intent.return_value = PAID
        assert self._visit(client, order).status_code == 200
        _assert_paid(intent, order)

    def test_confirmation_page_opens_when_the_provider_is_down(
        self, client, intent, order, provider
    ):
        for number in range(2):
            PaymentIntent.objects.create(
                provider_account=intent.provider_account,
                order=order,
                provider_intent_id=f"pi_older_{number}",
                amount=intent.amount,
                status="created",
                expires_at=intent.expires_at,
            )
        provider.retrieve_payment_intent.side_effect = TimeoutError()
        assert self._visit(client, order).status_code == 200
        assert self._visit(client, order).status_code == 200  # reloading asks no more
        provider.retrieve_payment_intent.assert_called_once()
        _assert_still_open(intent, order)

    def test_second_payment_of_a_partly_paid_order_is_found(self, intent, order, provider):
        paid_before = PaymentIntent.objects.create(
            provider_account=intent.provider_account,
            order=order,
            provider_intent_id="pi_first_part",
            amount=Money(Decimal("1.00"), "USD"),
            status="succeeded",
            expires_at=intent.expires_at,
        )
        assert paid_before.created_at > intent.created_at
        type(order).objects.filter(pk=order.pk).update(
            payment_status="partially_paid", amount_paid=Decimal("1.00")
        )
        order.refresh_from_db()
        provider.retrieve_payment_intent.return_value = PAID
        assert PaymentOrchestrationService.check_unpaid_order(order)
        assert order.amount_paid.amount == intent.amount.amount + 1

    def test_pending_payment_is_left_alone_without_a_reliable_status(self, intent, order, provider):
        provider.capabilities = {}
        provider.retrieve_payment_intent.return_value = PAID
        PaymentIntent.objects.filter(pk=intent.pk).update(status="processing")
        assert not PaymentOrchestrationService.check_unpaid_order(order)
        _assert_still_open(intent, order, status="processing")


def test_staff_can_record_the_rest_of_a_partly_paid_order(client, order):
    """The staff note says to collect what is owed, so the order page must allow recording it."""
    owner = UserFactory(is_staff=True, is_superuser=True)
    client.force_login(owner, backend="django.contrib.auth.backends.ModelBackend")
    type(order).objects.filter(pk=order.pk).update(
        payment_status="partially_paid", amount_paid=Decimal("1.00")
    )
    url = f"/en/admin/orders/order/{order.pk}/change/"
    assert b'value="mark_as_paid"' in client.get(url).content
    client.post(url, {"action": "mark_as_paid", "payment_method": "cash"})
    order.refresh_from_db()
    assert (order.payment_status, order.amount_paid) == ("paid", order.total_amount)
