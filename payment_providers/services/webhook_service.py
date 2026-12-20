"""
Webhook Service - Handles payment provider webhook events
Processes and routes webhook notifications from payment providers
"""

import json
import logging
import uuid
from typing import Any

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from payment_providers.models import (
    PaymentIntent,
    PaymentProviderAccount,
    PaymentTransaction,
    PaymentWebhook,
)
from payment_providers.providers.registry import ProviderRegistry

logger = logging.getLogger(__name__)


class PaymentNotSyncedError(Exception):
    """
    A payment a webhook reported on could not be checked or settled.

    Leaves process_webhook, unlike other errors: nothing is stored and the request
    fails, so that the provider delivers the event again later.
    """


class WebhookService:
    """
    Service for processing payment provider webhooks
    """

    @staticmethod
    def verify_webhook_signature(
        provider_account: PaymentProviderAccount,
        payload: bytes,
        signature: str,
        headers: dict[str, str],
    ) -> bool:
        """
        Verify webhook signature from provider

        Args:
            provider_account: Payment provider account
            payload: Raw webhook payload
            signature: Webhook signature from provider
            headers: Request headers

        Returns:
            True if signature is valid
        """
        try:
            provider_class = ProviderRegistry.get_provider(provider_account.component.slug)
            if not provider_class:
                logger.error(f"Provider not found: {provider_account.component.slug}")
                return False

            # Construct via the account's own factory: it decrypts the stored
            # credentials and passes them as `credentials=` (the provider's real
            # __init__ contract). Handing the account MODEL to provider_class()
            # raised TypeError inside _select_credentials, and the try/except
            # swallowed it into a silent False — so signature verification failed
            # closed and every inbound webhook was rejected with a 400.
            provider_instance = provider_account.get_provider_instance()

            # Delegate signature verification to provider
            is_valid = provider_instance.verify_webhook_signature(
                payload=payload, signature=signature, headers=headers
            )

            return is_valid

        except Exception as e:
            logger.error(f"Error verifying webhook signature: {str(e)}", exc_info=True)
            return False

    @staticmethod
    @transaction.atomic
    def process_webhook(
        provider_slug: str,
        payload: dict[str, Any],
        headers: dict[str, str],
        raw_payload: bytes,
        signature: str | None = None,
        provider_account: PaymentProviderAccount | None = None,
    ) -> tuple[bool, str]:
        """
        Process incoming webhook from payment provider

        Args:
            provider_slug: Provider identifier
            payload: Parsed webhook payload
            headers: Request headers
            raw_payload: Raw request body
            signature: Webhook signature (if provided)
            provider_account: The account whose secret already verified the
                signature upstream. When given it is used as-is so processing
                runs against the same credentials/context that verified the
                request instead of an arbitrary first active account.

        Returns:
            Tuple of (success: bool, message: str)
        """
        # Extract event information. Providers put the stable event identifier
        # under different keys, so try each in turn. A random-UUID fallback would
        # defeat idempotency: the same delivery would be assigned a fresh id every
        # time and re-apply its payment mutations. Reject events with no stable id
        # instead of inventing one.
        event_id = payload.get("id") or payload.get("event_id") or payload.get("txn_id")
        if not event_id:
            logger.error(f"Webhook from {provider_slug} has no stable event identifier")
            return False, _("Webhook missing a stable event identifier")

        event_type = payload.get("type", payload.get("event_type", "unknown"))
        idempotency_key = f"{provider_slug}:{event_id}"

        # Prefer the account the caller already verified the signature against.
        # Falling back to the first active account here would process an event
        # with different credentials than the ones that authenticated it.
        if provider_account is None:
            provider_accounts = PaymentProviderAccount.objects.filter(
                component__slug=provider_slug, is_active=True
            )

            if not provider_accounts.exists():
                logger.error(f"No active provider account found for: {provider_slug}")
                return False, _("Provider account not found")

            # Use first active account (in production, you'd identify the specific account)
            provider_account = provider_accounts.first()

        # Verify signature if provided
        signature_verified = False
        if signature:
            signature_verified = WebhookService.verify_webhook_signature(
                provider_account=provider_account,
                payload=raw_payload,
                signature=signature,
                headers=headers,
            )

            if not signature_verified:
                logger.warning(f"Webhook signature verification failed: {event_id}")
                # Continue processing but log the verification failure
                # Some providers send test webhooks without valid signatures

        # Idempotent, retry-safe persistence. retry_failed_webhook() re-invokes
        # this method with the same (provider_slug, event_id) after a failure left
        # processed=False; a plain create() would hit the unique constraint and
        # raise IntegrityError, so the failed event could never be retried. Use
        # get_or_create() to reuse the existing row (tolerating a concurrent
        # insert), then lock it so two simultaneous deliveries of the same event
        # can't both apply its mutations.
        webhook, created = PaymentWebhook.objects.get_or_create(
            provider_slug=provider_slug,
            event_id=event_id,
            defaults={
                "provider_account": provider_account,
                "event_type": event_type,
                "payload": payload,
                "headers": headers,
                "signature_verified": signature_verified,
                "idempotency_key": idempotency_key,
                "processed": False,
            },
        )

        if not created:
            webhook = PaymentWebhook.objects.select_for_update().get(pk=webhook.pk)
            if webhook.processed:
                logger.info(f"Duplicate webhook ignored: {event_id}")
                return True, _("Webhook already processed")

        try:
            # Get provider instance
            provider_class = ProviderRegistry.get_provider(provider_slug)
            if not provider_class:
                raise Exception(f"Provider not found in registry: {provider_slug}")

            # Same fix as verify_webhook_signature: the account factory is the
            # credential-aware constructor. provider_class(provider_account) blew
            # up in _select_credentials, breaking webhook processing entirely.
            provider_instance = provider_account.get_provider_instance()

            # Process webhook through provider
            processing_result = provider_instance.process_webhook(payload, event_type)

            # An event that the provider has no use for is not a failure: accounts often
            # report more events than they need. It may still be about a subscription,
            # which comes further down.
            ignored = processing_result.get("handled") is False
            if not processing_result.get("success") and not ignored:
                raise Exception(processing_result.get("message", "Webhook processing failed"))

            # Handle payment intent events for orchestration flow
            intent_handled = False
            provider_intent_id = processing_result.get("payment_intent_id")
            if provider_intent_id and event_type.startswith("payment_intent."):
                intent_handled = WebhookService._handle_payment_intent_event(
                    provider_account=provider_account,
                    provider_intent_id=provider_intent_id,
                    event_type=event_type,
                    event_data=processing_result,
                )
            if not intent_handled:
                intent_handled = WebhookService._sync_intent_from_webhook(
                    provider_account, event_type, processing_result
                )

            # Update related transaction if event contains transaction data (legacy flow)
            transaction_id = processing_result.get("transaction_id")
            if transaction_id and not intent_handled:
                WebhookService._update_transaction_from_webhook(
                    transaction_id=transaction_id,
                    event_type=event_type,
                    event_data=processing_result.get("data", {}),
                )

            # Route subscription events
            try:
                with transaction.atomic():
                    WebhookService._handle_subscription_event(
                        provider_instance, event_type, payload
                    )
            except Exception as sub_err:
                logger.warning(f"Subscription event processing failed: {sub_err}", exc_info=True)

            # Mark webhook as processed
            webhook.processed = True
            webhook.processed_at = timezone.now()
            # Providers return amounts as Decimal, which a JSON column rejects
            webhook.processing_result = PaymentIntent._json_safe(processing_result)
            webhook.save()

            logger.info(
                f"Webhook processed successfully: {event_id} "
                f"type: {event_type} provider: {provider_slug}"
            )

            return True, _("Webhook processed successfully")

        except PaymentNotSyncedError as e:
            logger.warning(f"Webhook {event_id} must be delivered again: {e}")
            raise

        except Exception as e:
            logger.error(f"Error processing webhook {event_id}: {str(e)}", exc_info=True)
            webhook.processing_error = str(e)
            webhook.save()
            return False, str(e)

    @staticmethod
    def _handle_subscription_event(provider_instance, event_type: str, payload: dict[str, Any]):
        """
        Route subscription-related webhook events to the subscription event processor.
        Non-subscription events are silently skipped.

        Uses the component provider's translate_subscription_webhook() method
        directly, keeping all provider-specific logic in the component package.
        """
        from subscriptions.event_processor import SubscriptionEventProcessor

        event = provider_instance.translate_subscription_webhook(event_type, payload)
        if event is None:
            return  # Not a subscription event

        success, message = SubscriptionEventProcessor.process_event(event)
        logger.info(
            f"Subscription event {event.event_type.value}: success={success}, message={message}"
        )

    @staticmethod
    def _update_transaction_from_webhook(
        transaction_id: str, event_type: str, event_data: dict[str, Any]
    ):
        """
        Update transaction based on webhook event

        Args:
            transaction_id: Transaction ID (provider transaction ID)
            event_type: Webhook event type
            event_data: Event data from webhook
        """
        try:
            # Lock the transaction row for the whole update.
            #
            # The amount_paid accumulation below reads a captured-before-mutation
            # `already_completed` flag as its replay guard. Without a row lock,
            # two concurrent deliveries of the same event both read the row as
            # not-yet-completed and both add the amount — double-counting
            # amount_paid. The lock is held until this method's caller
            # (process_webhook, which is @transaction.atomic) commits, so the
            # second delivery blocks, then sees the first's committed status and
            # skips. (Not itself a refund leak — refunds cap on the capture
            # ledger, not amount_paid — but an inflated amount_paid mis-sizes a
            # "full" refund default.)
            transaction = (
                PaymentTransaction.objects.select_for_update()
                .filter(provider_transaction_id=transaction_id)
                .first()
            )

            if not transaction:
                logger.warning(f"Transaction not found for webhook: {transaction_id}")
                return

            # Update transaction based on event type
            if event_type in ["payment_intent.succeeded", "charge.succeeded", "payment.captured"]:
                # Captured BEFORE mutating: the replay guard below needs to know
                # whether this webhook has already been applied.
                already_completed = transaction.status == "completed"
                transaction.status = "completed"
                transaction.completed_at = timezone.now()

                # Update order
                if transaction.order_id:
                    # Lock the order row for the read-modify-write on amount_paid.
                    # Without it, two completed transactions for the same order can
                    # read the same amount_paid and overwrite each other's
                    # increment. The lock is held until process_webhook (which is
                    # @transaction.atomic) commits.
                    from orders.models import Order

                    order = Order.objects.select_for_update().get(pk=transaction.order_id)
                    order.payment_status = "paid"
                    # ACCUMULATE, do not assign.
                    #
                    # Assigning erased gift card tender already credited by
                    # catalog/signals.py when the tender was captured, so a
                    # split-tender order settled by webhook read as paying only
                    # the gateway leg — understating amount_paid and, since
                    # RefundService caps refunds on it, silently blocking
                    # refunds of money the customer really handed over (I2).
                    #
                    # Credit from settlement_amount — the tender's value in the
                    # ORDER's currency — never from `amount`, which is denominated
                    # in the tender's own currency (a EUR gift card against a GBP
                    # order keeps EUR there). The model invariant is explicit
                    # (PaymentTransaction.settlement_amount: "incremented from this
                    # field, never from `amount`"), and the settle path skips
                    # null-settlement rows rather than falling back to `amount`
                    # (catalog/signals.py). A row with no settlement_amount cannot
                    # be credited, so reject it and let the webhook fail loudly
                    # rather than record a wrong or foreign-currency figure.
                    #
                    # Guarded against replay: a webhook redelivery for a
                    # transaction already marked completed must not add twice.
                    if not already_completed:
                        settlement = transaction.settlement_amount
                        if settlement is None:
                            raise ValueError(
                                f"Transaction {transaction.transaction_id} has no "
                                f"settlement_amount; refusing to credit amount_paid "
                                f"from the tender-currency amount"
                            )
                        order.amount_paid = (order.amount_paid or 0) + settlement
                    order.paid_at = order.paid_at or timezone.now()
                    # amount_paid_currency is a separate column; omitting it from
                    # update_fields would persist the new figure under the old
                    # currency label.
                    order.save(
                        update_fields=[
                            "payment_status",
                            "amount_paid",
                            "amount_paid_currency",
                            "paid_at",
                        ]
                    )

            elif event_type in ["payment_intent.payment_failed", "charge.failed", "payment.failed"]:
                transaction.status = "failed"
                transaction.error_message = event_data.get("error_message", "Payment failed")
                transaction.error_code = event_data.get("error_code", "")

                # Update order
                if transaction.order:
                    transaction.order.payment_status = "failed"
                    transaction.order.save(update_fields=["payment_status"])

            elif event_type in ["payment_intent.canceled", "charge.canceled", "payment.cancelled"]:
                transaction.status = "voided"
                transaction.completed_at = timezone.now()

                # Update order
                if transaction.order:
                    transaction.order.payment_status = "cancelled"
                    transaction.order.save(update_fields=["payment_status"])

            elif event_type in ["charge.refunded", "refund.succeeded", "payment.refunded"]:
                # Refund webhooks are usually handled separately via RefundService
                # This is just to update metadata
                refund_amount = event_data.get("refund_amount")
                if refund_amount and transaction.order:
                    # Note: Actual refund transactions should be created via RefundService
                    pass

            # Save transaction with updated webhook data
            transaction.metadata["last_webhook_event"] = {
                "type": event_type,
                "timestamp": timezone.now().isoformat(),
                "data": event_data,
            }
            transaction.save()

            logger.info(
                f"Transaction updated from webhook: {transaction.transaction_id} "
                f"event: {event_type} status: {transaction.status}"
            )

        except Exception as e:
            # Re-raise so the failure propagates to process_webhook: the webhook
            # stays processed=False (retryable) instead of being acked despite a
            # missing or partially applied payment mutation, and the enclosing
            # atomic transaction is not committed with partial state.
            logger.error(f"Error updating transaction from webhook: {str(e)}", exc_info=True)
            raise

    @staticmethod
    def _sync_intent_from_webhook(
        provider_account: PaymentProviderAccount,
        event_type: str,
        processing_result: dict[str, Any],
    ) -> bool:
        """
        Bring the payment intent a webhook is about up to date with the provider.

        Settles orders whose customer paid and left before the store checked.
        Providers name their events and identifiers differently and deliver events
        out of order, so the event is only a reason to ask the provider for the
        payment's current status.

        Args:
            provider_account: The verified account that owns the event. Identifiers
                are only unique per account.
            event_type: Webhook event type
            processing_result: The provider's reading of the event

        Returns:
            True if the event is about an intent of this account

        Raises:
            PaymentNotSyncedError: If the payment could not be checked or settled
        """
        if "refund" in event_type.lower():
            return False

        identifiers = {
            processing_result.get(key)
            for key in ("payment_intent_id", "transaction_id", "session_id", "order_id")
        }
        intent = (
            PaymentIntent.objects.filter(
                provider_account=provider_account,
                provider_intent_id__in=[i for i in identifiers if i],
            )
            .select_related("order", "provider_account", "checkout_session")
            .order_by("created_at")
            .first()
        )
        if intent is None:
            return False

        # Import here to avoid circular imports
        from payment_providers.services.payment_orchestration_service import (
            PaymentOrchestrationService,
        )

        # Act on two signals: the provider's status, and either its promise that this
        # status is reliable or an event that itself reports the payment.
        reports_payment = processing_result.get(
            "action"
        ) == "payment_completed" or processing_result.get("status") in ("succeeded", "completed")
        if not reports_payment and not PaymentOrchestrationService.can_rely_on(provider_account):
            return True

        # A canceled payment can still have been paid, for example on a page the
        # customer had open. Record the money rather than lose track of it.
        result = PaymentOrchestrationService.verify_and_sync_payment_status(
            intent, include_canceled=True
        )
        if result.get("error"):
            raise PaymentNotSyncedError(f"payment intent {intent.id}: {result['error']}")
        return True

    @staticmethod
    def _handle_payment_intent_event(
        provider_account: PaymentProviderAccount,
        provider_intent_id: str,
        event_type: str,
        event_data: dict[str, Any],
    ) -> bool:
        """
        Handle payment intent webhook events for the orchestration flow.

        This updates the PaymentIntent model and triggers the appropriate
        actions in the PaymentOrchestrationService.

        Args:
            provider_account: The verified account that owns this intent. Scoping
                the lookup to it is required because provider_intent_id is not
                unique across accounts/providers.
            provider_intent_id: Provider's payment intent ID
            event_type: Webhook event type (e.g., 'payment_intent.succeeded')
            event_data: Processed event data from provider

        Returns:
            True if intent was found and updated, False otherwise
        """
        try:
            # Find the PaymentIntent by provider intent ID, scoped to the verified
            # account. provider_intent_id is only unique per account, so filtering
            # on it alone could update an arbitrary intent — and a different
            # customer's order — when two accounts issue the same identifier.
            intent = (
                PaymentIntent.objects.filter(
                    provider_account=provider_account, provider_intent_id=provider_intent_id
                )
                .select_related("order", "provider_account", "checkout_session")
                .first()
            )

            if not intent:
                logger.warning(f"PaymentIntent not found for webhook: {provider_intent_id}")
                return False

            logger.info(f"Processing payment intent event: {event_type} for intent: {intent.id}")

            # Import here to avoid circular imports
            from payment_providers.services.payment_orchestration_service import (
                PaymentOrchestrationService,
            )

            if event_type == "payment_intent.succeeded":
                # Payment succeeded - update order to paid
                success, message = PaymentOrchestrationService.handle_payment_success(
                    intent=intent, provider_data=event_data
                )
                if not success:
                    logger.error(f"Failed to handle payment success: {message}")
                return True

            elif event_type in ["payment_intent.failed", "payment_intent.payment_failed"]:
                # Payment failed
                error_code = event_data.get("error", {}).get("code", "payment_failed")
                error_message = event_data.get("error", {}).get(
                    "message", event_data.get("message", "Payment failed")
                )
                PaymentOrchestrationService.handle_payment_failure(
                    intent=intent, error_code=error_code, error_message=error_message
                )
                return True

            elif event_type in ["payment_intent.cancelled", "payment_intent.canceled"]:
                # Its order stays: we cancel a payment ourselves when the customer starts
                # another one for the same order. Abandoned orders are cancelled by
                # cancel_abandoned_orders.
                PaymentOrchestrationService._mark_canceled(intent)
                return True

            elif event_type == "payment_intent.requires_action":
                # Customer action required (3DS, etc.)
                action = {"type": "redirect", **(event_data.get("action") or {})}
                PaymentOrchestrationService.record_progress(
                    intent, {"requires_action": True, "action": action}
                )
                return True

            elif event_type == "payment_intent.requires_capture":
                # The store captures the money later. The provider's current status decides
                # whether it is still reserved.
                result = PaymentOrchestrationService.sync_authorization(intent)
                if result.get("error"):
                    raise PaymentNotSyncedError(f"payment intent {intent.id}: {result['error']}")
                return True

            else:
                # Unknown event type, just log it
                logger.info(f"Unhandled payment intent event type: {event_type}")
                return False

        except PaymentNotSyncedError:
            raise  # so that the provider delivers the event again
        except Exception as e:
            logger.error(f"Error handling payment intent event: {str(e)}", exc_info=True)
            return False

    @staticmethod
    def handle_payment_intent_succeeded(
        provider_account: PaymentProviderAccount,
        provider_intent_id: str,
        event_data: dict[str, Any],
    ) -> bool:
        """
        Handle a successful payment intent.

        This is a convenience method that can be called directly
        without going through the full webhook processing flow.

        Args:
            provider_account: The account that owns this intent (scopes the
                non-unique provider_intent_id to the right customer's order)
            provider_intent_id: Provider's payment intent ID
            event_data: Event data from provider

        Returns:
            True if handled successfully
        """
        return WebhookService._handle_payment_intent_event(
            provider_account=provider_account,
            provider_intent_id=provider_intent_id,
            event_type="payment_intent.succeeded",
            event_data=event_data,
        )

    @staticmethod
    def handle_payment_intent_failed(
        provider_account: PaymentProviderAccount,
        provider_intent_id: str,
        error_data: dict[str, Any],
    ) -> bool:
        """
        Handle a failed payment intent.

        Args:
            provider_account: The account that owns this intent (scopes the
                non-unique provider_intent_id to the right customer's order)
            provider_intent_id: Provider's payment intent ID
            error_data: Error data from provider

        Returns:
            True if handled successfully
        """
        return WebhookService._handle_payment_intent_event(
            provider_account=provider_account,
            provider_intent_id=provider_intent_id,
            event_type="payment_intent.failed",
            event_data={"error": error_data},
        )

    @staticmethod
    def get_webhook_history(
        provider_account: PaymentProviderAccount | None = None,
        event_type: str | None = None,
        processed: bool | None = None,
        limit: int = 100,
    ) -> list:
        """
        Get webhook history with optional filters

        Args:
            provider_account: Filter by provider account
            event_type: Filter by event type
            processed: Filter by processed status
            limit: Maximum number of results

        Returns:
            List of webhook records
        """
        queryset = PaymentWebhook.objects.all()

        if provider_account:
            queryset = queryset.filter(provider_account=provider_account)

        if event_type:
            queryset = queryset.filter(event_type=event_type)

        if processed is not None:
            queryset = queryset.filter(processed=processed)

        return queryset.order_by("-created_at")[:limit]

    @staticmethod
    @transaction.atomic
    def retry_failed_webhook(webhook_id: uuid.UUID) -> tuple[bool, str]:
        """
        Retry processing a failed webhook

        Args:
            webhook_id: Webhook UUID

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            webhook = PaymentWebhook.objects.get(id=webhook_id)

            if webhook.processed:
                return False, _("Webhook already processed successfully")

            # Retry processing. Reuse the account the original delivery verified
            # against (stored on the row) so the retry runs with the same
            # credentials instead of falling back to the first active account.
            success, message = WebhookService.process_webhook(
                provider_slug=webhook.provider_slug,
                payload=webhook.payload,
                headers=webhook.headers,
                raw_payload=json.dumps(webhook.payload).encode("utf-8"),
                signature=None,  # Signature already verified
                provider_account=webhook.provider_account,
            )

            return success, message

        except PaymentWebhook.DoesNotExist:
            return False, _("Webhook not found")
        except Exception as e:
            logger.error(f"Error retrying webhook: {str(e)}", exc_info=True)
            return False, str(e)
