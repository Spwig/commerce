"""
Payment Orchestration Service

Orchestrates payment flows between checkout and payment providers.
This is the main entry point for initiating payments from checkout.

Flow:
1. create_payment_intent() → Creates Order (unpaid) + PaymentIntent
2. Customer pays via provider (hosted/embedded)
3. handle_payment_success() → Updates Order to 'paid'
"""

import logging
import time
from contextlib import nullcontext
from datetime import timedelta
from decimal import Decimal
from typing import Any

from django.conf import settings
from django.core.cache import cache
from django.db import DatabaseError, transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from djmoney.money import Money

from cart.models import CheckoutSession
from orders.models import Order, OrderNote
from payment_providers.models import (
    PaymentIntent,
    PaymentProviderAccount,
    PaymentTransaction,
)
from payment_providers.providers.registry import ProviderRegistry
from payment_providers.services.checkout_attempts import (
    IN_PROGRESS,
    Closing,
    begin_confirmation,
    cancel_abandoned_order,
    cancel_unpaid_order,
    cart_contents,
    checkout_fingerprint,
    close_attempt,
    close_earlier_attempts,
    close_order_payments,
    close_payment,
    customer_has_left,
    end_confirmation,
    fell_back,
    find_finished_checkout,
    finish_checkout,
    give_up_payment,
    has_finished,
    is_offline,
    lock_checkout_of,
    lock_checkout_of_payment,
    refuse_after,
    replace_earlier_attempts,
    resumable_payment,
    reusable_order,
)
from payment_providers.services.tender_holds import (
    collect_tenders,
    collected_amount,
    counted_tenders,
    flag_not_collected,
    live_holds,
    lock_what_holds_draw_on,
    not_collected_note,
)
from subscriptions.order_subscriptions import record_subscriptions

logger = logging.getLogger(__name__)

# Default payment intent expiry (24 hours)
DEFAULT_INTENT_EXPIRY_HOURS = 24

# Shown when we cannot tell whether the provider took the money.
PAYMENT_UNCONFIRMED = _(
    "We could not confirm your payment yet. Please check your order before you pay again."
)


# Payment methods that are decided while the customer waits
QUICK_METHODS = frozenset(
    {"card", "credit_card", "debit_card", "link", "apple_pay", "google_pay", "digital_wallet"}
)

# Seconds after which a refused confirmation is taken for one without an answer
CONFIRM_TIMEOUT = 25

# Seconds between two checks of the same unpaid order from a page
UNPAID_ORDER_CHECK_INTERVAL = 10

# Error code Stripe components before 1.5.2 return for every refusal that is not a
# decline, including "this payment is already complete".
LEGACY_REFUSAL_CODES = frozenset({"stripe_error"})

# Metadata a storefront may set. The rest has a meaning to us or to the provider
# (which order this is for, what to provision, request IDs), so it is ours to set.
CLIENT_METADATA_KEYS = ("email", "contact_name", "language")


def clean_client_metadata(metadata: Any) -> dict[str, Any]:
    """
    Reduce metadata sent by a storefront to what it may set.

    Anything else it sends is kept under ``custom``, where nothing interprets it
    and it is not passed to the payment provider.
    """
    if not isinstance(metadata, dict):
        return {}
    cleaned = {key: metadata[key] for key in CLIENT_METADATA_KEYS if key in metadata}
    custom = {key: value for key, value in metadata.items() if key not in cleaned}
    if custom:
        cleaned["custom"] = custom
    return cleaned


def _has_reliable_status(provider) -> bool:
    """Whether the provider's "succeeded" may overrule an earlier failure (see base class)."""
    capabilities = getattr(provider, "capabilities", None)
    return isinstance(capabilities, dict) and capabilities.get("reliable_payment_status") is True


def _takes_time(response: dict[str, Any]) -> bool:
    """
    Whether a payment in progress is one that the customer does not wait for.

    The money is reserved and the store collects it later, or it comes from a bank account,
    which takes days. Cards are processed within seconds. Without knowing the method, we
    assume one.
    """
    raw = response.get("raw_response")
    raw_status = raw.get("status") if isinstance(raw, dict) else None
    # "succeeded" is here because some providers say so before they have the money
    reserved = response.get("status") in ("authorized", "succeeded") or "requires_capture" in (
        response.get("provider_status"),
        raw_status,
    )
    method = str(response.get("payment_method_type") or "card")
    return reserved or method not in QUICK_METHODS


def _is_answer(response: dict[str, Any], seconds: float) -> bool:
    """
    Whether a provider's component passes on an answer, and not that there was none.

    Components say "refused" for both. Newer ones add ``outcome_unknown``. For the others,
    a refusal that took this long is their timeout, which is 30 seconds.
    """
    if response.get("success") or response.get("requires_action"):
        return True
    return not response.get("outcome_unknown") and seconds < CONFIRM_TIMEOUT


def _savepoint():
    """
    Isolate a side effect's database errors from a surrounding transaction.

    Catching such an error is not enough inside a transaction: the database
    refuses everything that follows, and the payment is rolled back too.
    """
    return transaction.atomic() if transaction.get_connection().in_atomic_block else nullcontext()


def _payment_method_details(provider_data: dict[str, Any]) -> tuple[str, str]:
    """
    Return the payment method's type and last four digits, safe to store.

    Many methods have no digits (GrabPay, PayPal) and providers send None for
    them. Display details must never stop a payment from being recorded.
    """
    method_type = str(provider_data.get("payment_method_type") or "")
    last4 = str(provider_data.get("payment_method_last4") or "")
    max_length = PaymentTransaction._meta.get_field("payment_method_type").max_length
    return method_type[:max_length], last4[-4:]


def _error_details(response: dict[str, Any]) -> tuple[str, str]:
    """Return a provider response's error code and message, wherever it puts them."""
    error = response.get("error")
    if not isinstance(error, dict):
        error = {"message": error}
    code = response.get("error_code") or error.get("code") or ""
    message = response.get("message") or error.get("message") or ""
    max_length = PaymentIntent._meta.get_field("error_code").max_length
    return str(code)[:max_length], str(message)


class PaymentOrchestrationService:
    """
    Orchestrates payment flows for checkout.

    Responsibilities:
    - Create orders and payment intents
    - Handle payment success/failure callbacks
    - Manage payment intent lifecycle
    """

    @staticmethod
    @transaction.atomic
    def create_payment_intent(
        checkout_session: CheckoutSession,
        provider_account: PaymentProviderAccount,
        return_url: str,
        cancel_url: str,
        saved_method_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        expected_total=None,
    ) -> tuple[bool, PaymentIntent | None, str]:
        """
        Create order and payment intent for checkout.

        This method:
        1. Validates checkout session is complete
        2. Creates Order with payment_status='unpaid' (stock allocated)
        3. Calls provider to create payment intent
        4. Creates PaymentIntent record linked to Order
        5. Returns intent with checkout_url or client_secret

        Args:
            checkout_session: Valid CheckoutSession with all steps complete
            provider_account: Payment provider to use
            return_url: URL to redirect after successful payment
            cancel_url: URL to redirect on payment cancellation
            saved_method_id: Optional saved payment method ID
            metadata: Optional additional metadata. It is trusted: pass anything a
                client sent through clean_client_metadata() first.

        Returns:
            Tuple of (success, PaymentIntent or None, message). Without success, an
            intent means that this earlier payment turned out to have been made.
        """

        # Validate provider is active and connected
        if not provider_account.is_active:
            return False, None, _("Payment provider is not active")

        if provider_account.connection_status != "connected":
            return False, None, _("Payment provider is not properly configured")

        # Serialize concurrent intent creation for this session. Without a lock,
        # a double-clicked "Pay" (two requests in flight at once) can both find
        # no existing intent and each create a separate order + provider intent
        # — double charge, double stock allocation. Locking the session row here
        # (inside the surrounding atomic block) makes the second request wait for
        # the first to commit, after which the existing-intent reuse below kicks
        # in. Re-fetch to actually take the row lock.
        session_id = checkout_session.pk
        checkout_session = CheckoutSession.objects.select_for_update().filter(pk=session_id).first()
        if checkout_session is None:
            return find_finished_checkout(session_id)

        # Store metadata (including email) in checkout session for order creation
        if metadata:
            checkout_session.metadata = {**(checkout_session.metadata or {}), **metadata}
            checkout_session.save(update_fields=["metadata"])

        # A price changed since a line was added is not charged at the old one. The
        # cart is updated and kept (no rollback), so the customer sees the new
        # prices; nothing is placed or charged this time. Before anything else, so
        # an earlier order at the old prices is not paid either.
        from cart.services.cart_service import PRICES_CHANGED, CartService

        if CartService.reprice(checkout_session.cart):
            return False, None, PRICES_CHANGED

        checkout_session.recalculate_totals()
        fingerprint = checkout_fingerprint(checkout_session)
        urls = [return_url, cancel_url]

        # An earlier attempt at this checkout has placed an order already. If it is still
        # what the customer wants, pay for that one.
        order = reusable_order(checkout_session, fingerprint)
        if order:
            from cart.services.checkout_service import CheckoutService

            # Its vouchers were checked against the payment method chosen when it was
            # placed. One only for some methods can't be paid for with another.
            refused = CheckoutService.voucher_refusal_for_payment(
                checkout_session.cart, provider_account
            )
            if refused:
                return False, None, refused

            # A gift card applied since the order was raised is not on it yet
            CheckoutService._attach_tenders_to_order(checkout_session, order)
            # And they may have chosen another card for a subscription
            record_subscriptions(order, checkout_session.cart)
            open_payment = resumable_payment(
                checkout_session, order, provider_account, checkout_session.amount_due, urls
            )
            if open_payment:
                return True, open_payment, _("Payment intent created successfully")
            refusal = refuse_after(close_attempt(order), order)
            logger.info(f"Reusing existing order {order.order_number} for retry payment")
        else:
            refusal = close_earlier_attempts(checkout_session)
        if refusal:
            return False, refusal.paid_intent, refusal.message

        if not order:
            # Create new order with payment_status='unpaid'.
            # Pass clear_session=False to keep session active. Routed through the
            # placement facade so the drift gate re-prices the cart before an
            # order — and then a payment intent for its amount_due — is created
            # against it. Warn-only by default (SPWIG_ENFORCE_QUOTE_DRIFT), so
            # behaviour is identical to create_order until the flag is flipped.
            from commerce import OrderPlacementService, PlacementRequest

            # Carry the sales channel through so an agent-placed order is
            # attributed as such on the Order. The channel is stamped into the
            # session metadata by the caller (the agentic checkout binding); the
            # web/POS paths leave it unset and default to "web".
            session_channel = (checkout_session.metadata or {}).get("channel", "web")

            # expected_total, when the caller asserts one (an agent attesting a
            # price), is enforced by the drift gate INSIDE the locked placement —
            # it raises QuoteDriftError if the fresh price differs, closing the
            # TOCTOU window between an agent's price check and this charge.
            result = OrderPlacementService.place_order(
                PlacementRequest(
                    session=checkout_session,
                    clear_session=False,
                    channel=session_channel,
                    expected_total=expected_total,
                    earlier_attempts_closed=True,
                    payment_provider=provider_account,
                )
            )
            success, message, order = result.ok, result.message, result.order

            if not success:
                # An earlier attempt closed above is closed at the provider for good.
                # The next attempt finds that out and gives back what it held.
                transaction.set_rollback(True)
                return False, None, message

        # Every failure return from here on rolls back this function's atomic
        # block. place_order above has already committed-in-transaction a new
        # unpaid order, its VoucherUsage rows, voucher current_uses and stock
        # allocation; returning False without rolling back left that order
        # orphaned with no PaymentIntent. The customer's retry then raised a
        # fresh order, and the per-customer voucher re-check counted the
        # orphan's usage and refused the code permanently. The customer never
        # received a client secret on these paths, so nothing can pay the
        # discarded order.

        # Get provider instance
        try:
            provider_class = ProviderRegistry.get_provider(provider_account.component.slug)
            if not provider_class:
                transaction.set_rollback(True)
                return False, None, _("Payment provider not found")

            provider = provider_account.get_provider_instance()
        except Exception as e:
            logger.error(f"Failed to get provider instance: {e}")
            transaction.set_rollback(True)
            return False, None, _("Failed to initialize payment provider")

        # Charge the gateway what is still OWED, not the gross order total.
        #
        # Gift card and wallet tenders are money the customer has already
        # handed over, held against this session. Asking the gateway for
        # `total_amount` bills them a second time for the tendered portion and
        # the card is then debited too on settlement: a 100 order with a 40
        # gift card charged 100 to the card on file AND took 40 off the gift
        # card — 140 collected for a 100 order.
        #
        # `amount_due` is total minus authorized tenders, floored at zero.
        amount_due = checkout_session.amount_due
        amount = amount_due.amount
        currency = str(amount_due.currency)

        # Build metadata. Our own keys come last, so that a caller cannot change
        # which order the payment is for.
        intent_metadata = {
            **(metadata or {}),
            "order_id": str(order.id),
            "order_number": order.order_number,
            "checkout_session_id": str(checkout_session.id),
        }
        provider_metadata = {k: v for k, v in intent_metadata.items() if k != "custom"}

        # Get customer email and name.
        # Digital-only orders have no shipping (and usually no billing)
        # address, so fall back to the account holder's name — providers
        # validating like real PSPs (e.g. the Test Gateway in strict mode)
        # reject nameless customers, and real PSPs (Stripe/PayPal) want a
        # billing name for fraud screening and dispute evidence.
        customer_email = order.email or (order.user.email if order.user else None)
        customer_name = order.shipping_name or order.billing_name or ""
        if not customer_name and order.metadata:
            customer_name = (order.metadata.get("contact_name") or "").strip()
        if not customer_name and order.user:
            customer_name = (order.user.get_full_name() or "").strip()

        # Physical deliveries need a carrier-reachable phone number; pass it
        # so providers validating like real PSPs (Test Gateway strict mode)
        # can enforce it. order.phone mirrors the shipping phone at order
        # creation, with billing phone as fallback.
        customer_phone = order.shipping_phone or order.phone or order.billing_phone or ""
        order_requires_shipping = bool(
            checkout_session.cart.requires_shipping if checkout_session.cart_id else False
        )

        # Get customer country from shipping/billing address
        from core.utils import get_default_country

        customer_country = order.shipping_country or order.billing_country or get_default_country()

        # Look up enabled payment methods for customer's country.
        # Country-specific config takes priority; falls back to _global config.
        # If neither exists, pass None so providers show all available methods.
        enabled_methods = (
            provider_account.get_enabled_methods_for_country(customer_country)
            if customer_country
            else []
        )
        payment_method_types = enabled_methods if enabled_methods else None

        # Call provider to create payment intent
        try:
            if hasattr(provider, "create_payment_intent_for_checkout"):
                # customer_phone / order_requires_shipping land in **kwargs
                # for providers that don't consume them (all bundled
                # providers accept **kwargs).
                provider_response = provider.create_payment_intent_for_checkout(
                    amount=amount,
                    currency=currency,
                    return_url=return_url,
                    cancel_url=cancel_url,
                    customer_email=customer_email,
                    customer_name=customer_name,
                    customer_country=customer_country,
                    customer_phone=customer_phone,
                    order_requires_shipping=order_requires_shipping,
                    payment_method_types=payment_method_types,
                    metadata=provider_metadata,
                )
            else:
                # Fallback to standard create_payment_intent if method not implemented
                provider_response = provider.create_payment_intent(
                    amount=float(amount),
                    currency=currency,
                    order_id=order.id,
                    metadata=provider_metadata,
                )
        except Exception as e:
            logger.error(f"Provider create_payment_intent failed: {e}")
            transaction.set_rollback(True)
            return (
                False,
                None,
                _("Failed to create payment with provider: {error}").format(error=str(e)),
            )

        if not provider_response.get("success"):
            error_msg = provider_response.get("message", "Payment intent creation failed")
            transaction.set_rollback(True)
            return False, None, error_msg

        # Calculate expiry
        expires_at = timezone.now() + timedelta(hours=DEFAULT_INTENT_EXPIRY_HOURS)
        if provider_response.get("expires_at"):
            expires_at = provider_response["expires_at"]

        # Determine status based on provider response
        status = "created"
        if provider_response.get("requires_action"):
            status = "requires_action"
        elif provider_response.get("status"):
            # Map provider status to our status
            status_map = {
                "requires_payment_method": "requires_payment_method",
                "requires_confirmation": "requires_confirmation",
                "requires_action": "requires_action",
                "processing": "processing",
                "succeeded": "succeeded",
                "canceled": "canceled",
                "failed": "failed",
            }
            status = status_map.get(provider_response["status"], "created")

        # Create PaymentIntent record
        # Safely extract action data (handle case where 'action' key exists but is None)
        action = provider_response.get("action") or {}

        # `.get(key, default)` only returns the default when the key is
        # absent — a present `None` slips through. Providers (e.g. Stripe's
        # embedded-PaymentElement branch) intentionally set
        # `checkout_url`/`client_secret` to `None` when no hosted URL or
        # secret applies. These fields are non-nullable on the model
        # (`CharField`/`URLField` with `blank=True` only), so a `None`
        # would raise NotNullViolation at insert time. Coalesce here.
        payment_intent = PaymentIntent.objects.create(
            checkout_session=checkout_session,
            provider_account=provider_account,
            order=order,
            provider_intent_id=provider_response.get("provider_intent_id") or "",
            client_secret=provider_response.get("client_secret") or "",
            checkout_url=provider_response.get("checkout_url") or "",
            status=status,
            # The amount actually requested from the provider — see above.
            # Order.amount_paid reconciles against settlement rows, so this
            # must be the net figure or the gateway leg reads as an overpay.
            amount=amount_due,
            requires_action=provider_response.get("requires_action", False),
            action_type=action.get("type") or "",
            action_url=action.get("url") or "",
            action_data=action.get("data") or {},
            metadata={
                **intent_metadata,
                # What gift cards and the wallet were counted for. Checked when the
                # payment arrives; see _is_covered.
                "tendered_amount": str((checkout_session.total_amount - amount_due).amount),
                # What the order is for, and where the customer returns to. Compared when
                # the customer tries again; see checkout_attempts.
                "checkout": fingerprint,
                "contents": cart_contents(checkout_session.cart),
                "urls": urls,
            },
            provider_response=PaymentIntent._json_safe(
                provider_response.get("raw_response", provider_response)
            ),
            expires_at=expires_at,
        )

        logger.info(
            f"Created PaymentIntent {payment_intent.id} for order {order.order_number} "
            f"via {provider_account.display_name}"
        )

        if is_offline(payment_intent):
            # Cash or a bank transfer: the customer is done. Left in the cart, the order
            # would be taken for an earlier attempt at their next purchase.
            finish_checkout(payment_intent, order)
            PaymentOrchestrationService._mark_placed(order)

        return True, payment_intent, _("Payment intent created successfully")

    @staticmethod
    def _mark_placed(order: Order) -> None:
        """Record that the customer has finished with an order, although it is unpaid."""
        from orders.services.placement import mark_placed

        mark_placed(order)

    @staticmethod
    def replace_earlier_attempts(checkout_session: CheckoutSession, order: Order) -> None:
        """Make ``order`` the only order its checkout is paying for."""
        replace_earlier_attempts(checkout_session, order)

    @staticmethod
    def get_payment_intent_status(intent: PaymentIntent) -> dict[str, Any]:
        """
        Get current payment intent status from provider.

        Args:
            intent: PaymentIntent to check

        Returns:
            Dict with status information. ``success`` is False when the lookup
            itself failed, which says nothing about the payment.
        """
        try:
            provider = intent.provider_account.get_provider_instance()

            if hasattr(provider, "retrieve_payment_intent"):
                status_response = provider.retrieve_payment_intent(
                    intent_id=intent.provider_intent_id
                )
            else:
                status_response = provider.get_payment_status(
                    transaction_id=intent.provider_intent_id
                )

            # Providers report a lookup they could not complete (network error,
            # bad key) as success=False, some with status="failed". That is not a
            # failed payment.
            if not status_response.get("success", True):
                error_message = _error_details(status_response)[1]
                logger.warning(f"Status lookup failed for intent {intent.id}: {error_message}")
                return {"success": False, "error": error_message or "Status lookup failed"}

            status = status_response.get("status")
            if (
                intent.provider_account.component.slug == "razorpay"
                and status_response.get("provider_status") == "attempted"
            ):
                # Its component up to 1.0.0 calls this "processing". But an order is
                # "attempted" from the first declined card on, until one is accepted.
                status = "requires_payment_method"

            return {
                "success": True,
                "status": status,
                "provider_status": status_response.get("provider_status"),
                "requires_action": status_response.get("requires_action", False),
                "error": status_response.get("error"),
                "provider_data": status_response,
                "reliable": _has_reliable_status(provider),
            }

        except Exception as e:
            logger.error(f"Error getting payment intent status: {e}")
            return {"success": False, "error": str(e) or type(e).__name__}

    @staticmethod
    def verify_and_sync_payment_status(
        intent: PaymentIntent, include_canceled: bool = False, accept_paid: bool = True
    ) -> dict[str, Any]:
        """
        Verify payment status with the provider and settle or fail the payment
        if the remote status differs from local. Safe to call on any intent —
        returns immediately for settled intents and intents without provider data.

        A failed intent is checked again if the provider's status is reliable: the
        customer can still pay it with another card after a decline. A canceled one
        only with ``include_canceled``, for when the provider says something happened, or
        if the provider could not close it.

        With ``accept_paid=False``, "paid" is not acted on, for when that can come before
        the money.

        Use this from status-polling endpoints to handle delayed/missing webhooks.

        Returns:
            Dict with 'status', 'synced' (bool), and optionally 'error'
        """
        unchanged = {"status": intent.status, "synced": False}
        # Given up without being closed at the provider. It was open then, or declined.
        given_up = "still_payable" in (intent.metadata or {})
        still_payable = (intent.metadata or {}).get("still_payable") is True
        if intent.status == "succeeded" or (
            intent.status == "canceled" and not (include_canceled or given_up)
        ):
            return unchanged

        if not intent.provider_intent_id or not intent.provider_account:
            return unchanged

        try:
            if (
                intent.is_terminal()
                and not still_payable
                and not PaymentOrchestrationService.can_rely_on(intent.provider_account)
            ):
                return unchanged

            remote = PaymentOrchestrationService.get_payment_intent_status(intent)
            if not remote.get("success"):
                return {**unchanged, "error": remote.get("error")}

            remote_status = remote.get("status", "")

            if remote_status == "succeeded" and not accept_paid:
                # But the customer has finished
                PaymentOrchestrationService.finish_if_in_progress(intent, remote["provider_data"])
                return unchanged

            if remote_status == "succeeded":
                logger.info(
                    f"Payment verification: provider reports succeeded for intent {intent.id}, "
                    f"triggering payment success handling"
                )
                settled, _message = PaymentOrchestrationService.handle_payment_success(
                    intent, remote["provider_data"]
                )
                intent.refresh_from_db()
                # Not settled = used for another order. Asking again will not change that.
                return {"status": intent.status, "synced": settled}

            # A bank debit that fails waits for another payment method again
            waits_again = fell_back(intent, remote_status)
            if waits_again and not customer_has_left(intent):
                error_code, error_message = _error_details(remote["provider_data"])
                PaymentOrchestrationService.record_progress(
                    intent,
                    {
                        **remote["provider_data"],
                        "status": "requires_payment_method",
                        "requires_action": False,
                        "error_code": error_code or "payment_failed",
                        "message": error_message or "Payment failed",
                    },
                )
                return {"status": intent.status, "synced": True}

            if waits_again or (remote_status == "failed" and not intent.is_terminal()):
                logger.info(f"Payment verification: provider reports failed for intent {intent.id}")
                error_code, error_message = _error_details(remote["provider_data"])
                PaymentOrchestrationService.handle_payment_failure(
                    intent,
                    error_code=error_code or "payment_failed",
                    error_message=error_message or "Payment failed",
                )
                intent.refresh_from_db()
                return {"status": intent.status, "synced": True}

            if intent.status in IN_PROGRESS and remote_status in (intent.status, "created"):
                # Recorded before. The customer may have left since.
                PaymentOrchestrationService.finish_if_in_progress(intent, remote["provider_data"])
                return unchanged

            if remote_status in IN_PROGRESS:
                # Bank payments take days, and some stores capture the money later.
                # Remembered, so that the order keeps its gift card until then.
                PaymentOrchestrationService.record_progress(
                    intent, {**remote["provider_data"], "requires_action": False}
                )
                return {"status": intent.status, "synced": True}

            if remote_status == "canceled" and not intent.is_terminal():
                # It can no longer be paid. The order stays: the customer may try again.
                # Unless they had finished, and it was given up long after.
                was_in_progress = intent.status in IN_PROGRESS
                PaymentOrchestrationService._mark_canceled(intent)
                if was_in_progress:
                    PaymentOrchestrationService._cancel_order_if_customer_left(intent)
                return {"status": intent.status, "synced": True}

            return unchanged

        except Exception as e:
            logger.warning(f"Payment verification failed for intent {intent.id}: {e}")
            return {**unchanged, "error": str(e) or type(e).__name__}

    @staticmethod
    def sync_authorization(intent: PaymentIntent) -> dict[str, Any]:
        """
        Check a payment that an event reports as authorized. Events can arrive late.

        A declined payment can be authorized with another card. So this also asks about a
        failed one, whatever the provider: unlike "paid", "authorized" is never ambiguous.

        Returns:
            As ``verify_and_sync_payment_status``
        """
        if intent.status == "failed":
            remote = PaymentOrchestrationService.get_payment_intent_status(intent)
            if not remote.get("success"):
                return {"status": intent.status, "synced": False, "error": remote.get("error")}
            if remote["status"] in IN_PROGRESS:
                PaymentOrchestrationService.record_progress(
                    intent,
                    {
                        **remote["provider_data"],
                        "status": remote["status"],
                        "requires_action": False,
                    },
                )
                return {"status": intent.status, "synced": True}
        return PaymentOrchestrationService.verify_and_sync_payment_status(intent)

    @staticmethod
    def check_unpaid_order(order: Order) -> bool:
        """
        Ask the provider whether an unpaid order has been paid, and settle it if so.

        For pages a customer lands on right after paying: embedded and redirect
        payments finish at the provider, and a webhook may come later or not at all.

        Returns:
            True if the order is paid
        """
        if order.payment_status in (
            "unpaid",
            "partially_paid",
            "pending",
            "failed",
        ) and cache.add(f"payment-check:{order.pk}", 1, UNPAID_ORDER_CHECK_INTERVAL):
            unsettled = order.payment_intents.exclude(status__in=["canceled", "succeeded"])
            for intent in unsettled[:3]:  # newest first
                # "Processing" is the provider's own answer. Without a reliable status
                # it can read as paid before the money is there.
                if intent.status == "processing" and not PaymentOrchestrationService.can_rely_on(
                    intent.provider_account
                ):
                    continue
                result = PaymentOrchestrationService.verify_and_sync_payment_status(intent)
                order.refresh_from_db()
                if result.get("error") or order.payment_status == "paid":
                    break
        return order.payment_status == "paid"

    @staticmethod
    def can_rely_on(provider_account: PaymentProviderAccount) -> bool:
        """Whether this account's provider declares a reliable payment status."""
        try:
            return _has_reliable_status(provider_account.get_provider_instance())
        except Exception as e:
            logger.warning(f"Could not load provider of account {provider_account.pk}: {e}")
            return False

    @staticmethod
    def confirm_payment_intent(
        intent: PaymentIntent, confirmation_data: dict[str, Any] | None = None
    ) -> tuple[bool, str]:
        """
        Confirm payment intent after 3DS or other action.

        Safe to call for a payment that the browser has already completed or a
        webhook has already settled: both report success. The payment is only
        marked failed when the provider says that it was not paid.

        Args:
            intent: PaymentIntent to confirm
            confirmation_data: Optional provider-specific confirmation data

        Returns:
            Tuple of (success, message)
        """
        if intent.status == "failed":
            # Declined first, then maybe paid with another card in the browser
            PaymentOrchestrationService.verify_and_sync_payment_status(intent)
        if intent.status == "succeeded":
            return True, _("Payment already processed")
        if intent.is_terminal():
            return False, _("Payment intent is already in terminal state")

        # Never charge the gateway for an order that is already paid. Two intents
        # can point at one order (the create-time reuse path mints a fresh intent
        # against an existing order); without this, confirming the second one
        # after the first settled would charge the card a second time.
        order = intent.order
        if order is not None and order.payment_status == "paid":
            return False, _("Order already paid")
        if order is not None and order.status == "cancelled":
            # It may have been paid in the browser already
            PaymentOrchestrationService.verify_and_sync_payment_status(intent)
            if intent.status == "succeeded":
                return True, _("Payment already processed")
            return False, _("This order has been cancelled. Please start again from your cart.")

        confirmation = begin_confirmation(intent)
        if not confirmation:
            if intent.status == "succeeded":
                return True, _("Payment already processed")
            return False, _("Payment intent is already in terminal state")
        return PaymentOrchestrationService._confirm_at_provider(
            intent, confirmation_data, confirmation
        )

    @staticmethod
    def _confirm_at_provider(
        intent: PaymentIntent, confirmation_data: dict[str, Any] | None, confirmation: str
    ) -> tuple[bool, str]:
        """
        Confirm an open payment and record what the provider says about it.

        Without an answer, the provider may still be taking the money. Then the note about
        this confirmation stays until it expires, and the payment is not taken for closed.
        """
        outcome_known = True
        try:
            provider = intent.provider_account.get_provider_instance()

            if not hasattr(provider, "confirm_payment_intent"):
                return False, _("Provider does not support payment confirmation")

            started = time.monotonic()
            try:
                outcome_known = False
                response = provider.confirm_payment_intent(
                    intent_id=intent.provider_intent_id, confirmation_data=confirmation_data
                )
                outcome_known = _is_answer(response, time.monotonic() - started)
            except Exception:
                logger.exception(f"Provider could not confirm payment intent {intent.id}")
                return PaymentOrchestrationService._resolve_unconfirmed_payment(intent)

            if response.get("success") or response.get("requires_action"):
                return PaymentOrchestrationService._accept_provider_status(intent, response)
            return PaymentOrchestrationService._resolve_unconfirmed_payment(intent, response)

        except Exception:
            logger.exception(f"Error confirming payment intent {intent.id}")
            return False, PAYMENT_UNCONFIRMED
        finally:
            if outcome_known:
                end_confirmation(intent, confirmation)

    @staticmethod
    def _accept_provider_status(
        intent: PaymentIntent, response: dict[str, Any]
    ) -> tuple[bool, str]:
        """Settle a payment the provider reports as paid, or record how far it is."""
        if response.get("status") == "succeeded":
            # handle_payment_success marks the intent succeeded AND
            # settles the order/transaction/session atomically.
            # Marking it succeeded here first would trip its
            # already-processed guard and leave the order unpaid.
            settled, message = PaymentOrchestrationService.handle_payment_success(intent, response)
            if not settled:
                return False, message
        else:
            PaymentOrchestrationService.record_progress(intent, response)
        return True, _("Payment confirmed")

    @staticmethod
    def _lock_unless_closed(intent: PaymentIntent) -> bool:
        """
        Lock an intent that is about to get a new status, unless it is paid or canceled.

        Call it in a transaction, before saving anything but a success. A webhook or
        status check may have settled the intent while the caller waited for the
        provider, and an older answer must not overwrite that. Returns False, with
        ``intent`` re-read, when there is nothing left to change.
        """
        current = PaymentIntent.objects.select_for_update().get(pk=intent.pk)
        failed_since = current.status == "failed" and intent.status != "failed"
        if current.status not in ("succeeded", "canceled") and not failed_since:
            return True
        logger.info(f"Payment intent {intent.id} is already {current.status}; keeping that")
        intent.refresh_from_db()
        return False

    @staticmethod
    @transaction.atomic
    def _mark_canceled(intent: PaymentIntent) -> None:
        """Record that a payment is canceled at the provider, unless it has been settled."""
        current = PaymentIntent.objects.select_for_update().get(pk=intent.pk)
        if current.status != "succeeded":
            current.status = "canceled"
            current.metadata = {**(current.metadata or {}), "closed": True}
            current.metadata.pop("still_payable", None)
            current.save(update_fields=["status", "metadata", "updated_at"])
        intent.refresh_from_db()

    @staticmethod
    @transaction.atomic
    def record_progress(intent: PaymentIntent, response: dict[str, Any]) -> None:
        """Record a provider's answer about a payment that is still under way."""
        lock_checkout_of_payment(intent)
        if not PaymentOrchestrationService._lock_unless_closed(intent):
            return

        if response.get("requires_action"):
            action = response.get("action") or {}
            intent.mark_requires_action(
                action_type=action.get("type", ""),
                action_url=action.get("url", ""),
                action_data=action.get("data"),
            )
        else:
            started = intent.status not in IN_PROGRESS
            intent.status = response.get("status") or "processing"
            intent.provider_response = PaymentIntent._json_safe(response)
            update_fields = ["status", "provider_response", "updated_at"]
            # Soft declines (e.g. requires_payment_method after a card
            # decline) carry the reason so the UI can show it while
            # the intent stays retryable
            if response.get("error_code"):
                intent.error_code = response.get("error_code", "")
                intent.error_message = response.get("message", "")
                update_fields += ["error_code", "error_message"]
            intent.save(update_fields=update_fields)
            if response.get("status") in IN_PROGRESS:
                if started:
                    intent.merge_metadata(
                        in_progress_since=timezone.now().isoformat(), customer_left=False
                    )
                PaymentOrchestrationService.finish_if_in_progress(intent, response)

    @staticmethod
    @transaction.atomic
    def finish_if_in_progress(intent: PaymentIntent, response: dict[str, Any]) -> None:
        """
        Let go of the customer once the money is reserved or on its way. Safe to repeat.

        Not yet if a card may only be "processing" for a moment, and then be declined. The
        customer is still on the page then. If they are not, a later check gets here again.

        The items leave the cart and the order counts as placed, which confirms it to the
        customer. It is not paid: a bank debit can still fail, and licence keys wait for
        the money. Nothing happens if the payment has failed or the order was cancelled
        since the provider answered.
        """
        lock_checkout_of_payment(intent)
        current = PaymentIntent.objects.select_for_update().get(pk=intent.pk)
        intent.metadata = current.metadata
        if current.status not in IN_PROGRESS:
            return
        order = Order.objects.select_for_update().get(pk=current.order_id)
        if order.status == "cancelled":
            return
        if "in_progress_since" not in (current.metadata or {}):
            intent.merge_metadata(in_progress_since=current.updated_at.isoformat())
        if not (current.metadata or {}).get("customer_left") and _takes_time(response):
            intent.merge_metadata(customer_left=True)
        if not has_finished(intent):
            return
        if "contents" in (current.metadata or {}):
            # Older payments need the cart when they are settled, to start subscriptions
            finish_checkout(intent, order)
        PaymentOrchestrationService._mark_placed(order)

    @staticmethod
    def _resolve_unconfirmed_payment(
        intent: PaymentIntent, refusal: dict[str, Any] | None = None
    ) -> tuple[bool, str]:
        """
        Decide what a confirmation that did not go through means for the payment.

        A refusal does not prove that the customer was not charged: providers also
        refuse a payment that is already complete. So ask for the payment's status.
        Without an answer the intent stays open, and a later status check or
        webhook settles it.

        "Paid" only overrules a refusal if the provider's status is reliable. Some
        providers report an order as complete although its payment was declined.

        Args:
            intent: PaymentIntent whose confirmation did not go through
            refusal: The provider's answer, or None if the call raised an error
        """
        remote = PaymentOrchestrationService.get_payment_intent_status(intent)
        if not remote.get("success"):
            return False, PAYMENT_UNCONFIRMED

        error_code, error_message = _error_details(refusal or {})
        error_message = error_message or _("Confirmation failed")
        status = remote.get("status")
        paid_overrules = remote.get("reliable") or error_code in LEGACY_REFUSAL_CODES
        if status in IN_PROGRESS or (status == "succeeded" and paid_overrules):
            return PaymentOrchestrationService._accept_provider_status(
                intent, remote["provider_data"]
            )

        if status == "requires_action":
            # Not over: the customer can finish it or use another card. Say why it
            # did not go through this time.
            PaymentOrchestrationService.record_progress(intent, remote["provider_data"])
        elif refusal is not None:
            PaymentOrchestrationService.handle_payment_failure(
                intent, error_code=error_code, error_message=error_message, provider_data=refusal
            )
        if intent.status == "succeeded":  # settled by a webhook in the meantime
            return True, _("Payment already processed")
        return False, error_message if refusal is not None else PAYMENT_UNCONFIRMED

    @staticmethod
    def handle_payment_success(
        intent: PaymentIntent, provider_data: dict[str, Any]
    ) -> tuple[bool, str]:
        """
        Handle successful payment.

        This method:
        1. (atomic) Updates Order.payment_status to 'paid'
        2. (atomic) Updates PaymentIntent.status to 'succeeded'
        3. (atomic) Creates PaymentTransaction record
        4. (atomic) Clears checkout session
        5. (non-atomic) Triggers post-payment flows (email, provisioning, etc.)

        Post-payment flows run outside the atomic block so that failures
        in emails, SalesBell logging, or license provisioning don't roll
        back the core payment success.
        """
        # --- Atomic block: core payment state ---
        with transaction.atomic():
            # A checkout that starts another payment locks its session first, then its
            # payments. In the same order here, the two cannot block each other.
            lock_checkout_of_payment(intent)

            # One payment at the provider pays for one order. Lock every intent that
            # refers to it, so that two orders cannot both claim it at once.
            same_payment = []
            if intent.provider_intent_id:
                same_payment = list(
                    PaymentIntent.objects.select_for_update()
                    .filter(
                        provider_account_id=intent.provider_account_id,
                        provider_intent_id=intent.provider_intent_id,
                    )
                    .order_by("pk")
                )

            # Re-fetch with row lock to prevent duplicate processing from concurrent polls
            intent = (
                PaymentIntent.objects.select_for_update(of=("self",))
                .select_related("order", "provider_account", "checkout_session")
                .get(pk=intent.pk)
            )

            if intent.status == "succeeded":
                logger.info(f"Payment intent {intent.id} already marked as succeeded")
                return True, _("Payment already processed")

            used_for = {i.order_id for i in same_payment if i.status == "succeeded"}
            if intent.order_id in used_for:
                # Another intent for the same payment: it has been counted already
                intent.mark_succeeded(provider_data)
                return True, _("Payment already processed")
            if used_for:
                logger.error(
                    "Payment %s already paid for another order; not settling order %s",
                    intent.provider_intent_id,
                    intent.order_id,
                )
                return False, _("This payment has already been used for another order")

            order = intent.order

            # Lock the ORDER row too: two distinct intents settling the same order
            # concurrently only serialise if they contend on the order, not just
            # their own (distinct) intent rows.
            if order is not None:
                from orders.models import Order

                order = Order.objects.select_for_update().get(pk=order.pk)
                intent.order = order

            # Order-level idempotency: if a DIFFERENT intent already settled this
            # order, record this intent as succeeded but do NOT settle again (no
            # second PaymentTransaction, no amount_paid overwrite). The per-intent
            # guard above cannot catch this — the two intents are distinct rows.
            if order is not None and order.payment_status in (
                "paid",
                "partially_refunded",
                "refunded",
            ):
                intent.mark_succeeded(provider_data)
                PaymentOrchestrationService._note_for_staff(
                    order,
                    _(
                        "Another payment of %(amount)s (%(payment)s) arrived for this order, "
                        "which had already been paid. It is not part of the order's payments "
                        "here. Check it with your payment provider and refund it there."
                    )
                    % {"amount": intent.amount, "payment": intent.provider_intent_id},
                )
                return True, _("Order already paid")

            # Update intent status
            intent.mark_succeeded(provider_data)

            if "contents" not in (intent.metadata or {}) and intent.checkout_session:
                # Started before 1.9.1, when subscriptions were not noted on the order
                record_subscriptions(order, intent.checkout_session.cart)

            # Update order payment status
            received = intent.amount
            if order.payment_status == "partially_paid":
                # By figure: both are in the order's currency, whatever the label says
                received = Money(received.amount + order.amount_paid.amount, received.currency)
            fully_paid = PaymentOrchestrationService._is_covered(intent, order, received)

            # Extract payment method info from provider response
            payment_method_type, payment_method_last4 = _payment_method_details(provider_data)

            # Create PaymentTransaction record. Before the gift cards and store credit are
            # collected below: they take only what the order still owes after it.
            PaymentTransaction.objects.create(
                provider_account=intent.provider_account,
                order=order,
                transaction_id=f"txn_{intent.id.hex[:16]}",
                provider_transaction_id=intent.provider_intent_id,
                amount=intent.amount,
                status="completed",
                transaction_type="charge",
                customer_email=order.email,
                customer_name=order.shipping_name,
                payment_method_type=payment_method_type,
                payment_method_last4=payment_method_last4,
                provider_response=PaymentIntent._json_safe(provider_data),
                metadata=intent.metadata,
                completed_at=timezone.now(),
            )

            # Gift cards and store credit are debited before the order counts as paid:
            # paid sets off gift card issuance, licences and subscriptions. The provider's
            # status decided this payment, and a card that cannot be charged does not undo
            # it. The order is part paid then, for staff to collect the rest.
            not_collected = None
            if fully_paid:
                had_holds = live_holds(
                    order=order, tender_type__in=PaymentTransaction.INTERNAL_TENDERS
                ).exists()
                collected, not_collected = PaymentOrchestrationService._collect_tenders(order)
                received = Money(received.amount + collected, received.currency)
                # And what they took has to make up the rest, or it is a part payment
                fully_paid = not_collected is None and (
                    not had_holds or received.amount >= order.total_amount.amount
                )

            order.payment_status = "paid" if fully_paid else "partially_paid"
            if fully_paid:
                order.paid_at = timezone.now()
            order.amount_paid = received
            order.payment_provider = intent.provider_account
            if not_collected is not None:
                flag_not_collected(order, not_collected)

            # Compute base-currency equivalent for amount_paid
            if (
                order.customer_currency
                and order.customer_currency != order.base_currency
                and order.exchange_rate_used
            ):
                rate = order.exchange_rate_used
                if rate and rate != 0:
                    order.amount_paid_base = (received.amount / rate).quantize(Decimal("0.01"))
            else:
                order.amount_paid_base = received.amount

            if payment_method_type:
                order.payment_method_type = payment_method_type
            if payment_method_last4:
                order.payment_method_last4 = payment_method_last4

            order.save(
                update_fields=[
                    "payment_status",
                    "paid_at",
                    "amount_paid",
                    "amount_paid_base",
                    "payment_provider",
                    "payment_method_type",
                    "payment_method_last4",
                    "metadata",
                    "updated_at",
                ]
            )

            PaymentOrchestrationService._tell_staff_if_unusual(intent, order, not_collected)
            if not fully_paid:
                # What is left of the holds is not collected for a part payment
                live_holds(order=order).update(status="voided")
                return True, _("Payment processed successfully")

            finish_checkout(intent, order)

        # --- Outside atomic: post-payment side effects ---
        # These must not roll back the payment if they fail.
        PaymentOrchestrationService._trigger_post_payment_flows(order)

        logger.info(f"Payment success handled for order {order.order_number}")
        return True, _("Payment processed successfully")

    @staticmethod
    def _is_covered(intent: PaymentIntent, order: Order, received) -> bool:
        """
        Whether an order is paid in full now that ``received`` has come in for it.

        A payment is raised for the total less the gift cards and store credit held on
        the checkout. If those holds are gone, for instance because the customer went on
        to pay for a changed cart with them, the payment alone does not cover the order.
        """
        expected = counted_tenders(intent)
        if expected <= 0:
            return True
        # Locked until the order is settled, so that a hold cannot be removed after it
        # was counted and before it is collected. Cards and wallets first, as when a hold
        # is placed, so that the two cannot deadlock.
        lock_what_holds_draw_on(order)
        amounts = (
            live_holds(order=order).select_for_update().values_list("settlement_amount", flat=True)
        )
        held = sum((amount for amount in amounts if amount is not None), Decimal("0"))
        return held >= expected or received.amount + held >= order.total_amount.amount

    @staticmethod
    def _collect_tenders(order: Order) -> tuple[Decimal, Exception | None]:
        """
        Debit the gift cards and store credit held for an order that is being paid.

        Returns what they took, in the order's currency, or the refusal that stopped them.
        After a refusal nothing is taken from any of them. A database error is raised.
        """
        try:
            with transaction.atomic():
                captures = collect_tenders(order)
        except DatabaseError:
            # A lock timeout or a deadlock says nothing about the card. The confirmation
            # rolls back as a whole, and the next check of the payment settles it.
            raise
        except Exception as exc:  # noqa: BLE001 - the payment stands; the order is part paid
            logger.exception(
                f"Could not charge the gift cards or store credit of order {order.order_number}"
            )
            return Decimal("0"), exc
        return collected_amount(captures), None

    @staticmethod
    def _tell_staff_if_unusual(
        intent: PaymentIntent, order: Order, not_collected: Exception | None = None
    ) -> None:
        """Leave a private note on a paid order that someone has to look at."""
        reasons = []
        if not_collected is not None:
            reasons.append(not_collected_note(order, not_collected))
        elif order.payment_status == "partially_paid":
            reasons.append(
                _(
                    "This order is only partly paid: %(amount)s is still owed. A gift card or "
                    "store credit that was counted towards it has since been used for another "
                    "order or removed. Collect the rest or refund the payment."
                )
                % {"amount": order.total_amount - order.amount_paid}
            )
        if order.status == "cancelled":
            reasons.append(
                _(
                    "A payment of %(amount)s arrived after this order was cancelled. "
                    "Refund it, or reinstate the order."
                )
                % {"amount": intent.amount}
            )
        replaced_by = (intent.metadata or {}).get("replaced_by")
        if replaced_by:
            reasons.append(
                _(
                    "The customer had changed their cart and placed order %(order)s instead when "
                    "this payment arrived. Check whether they paid for both."
                )
                % {"order": replaced_by}
            )
            if "contents" not in intent.metadata:
                reasons.append(_("If this order contains a subscription, it has not been started."))
        if reasons:
            PaymentOrchestrationService._note_for_staff(
                order, " ".join(str(reason) for reason in reasons)
            )

    @staticmethod
    def _note_for_staff(order: Order, text: str) -> None:
        """Leave a private note on an order that someone has to look at."""
        logger.error(f"Order {order.order_number} needs attention: {text}")
        OrderNote.objects.create(order=order, note=str(text))

    @staticmethod
    def handle_payment_failure(
        intent: PaymentIntent,
        error_code: str = "",
        error_message: str = "",
        provider_data: dict[str, Any] | None = None,
    ) -> None:
        """
        Handle payment failure.

        Updates intent status to 'failed'.
        Order remains with payment_status='unpaid' for retry. If the payment had been in
        progress for long, the customer's checkout is gone. Then the order is cancelled, so
        that they can use their voucher and the stock for another one.
        An intent that has been paid stays paid: failures can be reported late.

        Args:
            intent: PaymentIntent that failed
            error_code: Error code from provider
            error_message: Error message from provider
            provider_data: Optional full provider response
        """
        with transaction.atomic():
            if not PaymentOrchestrationService._lock_unless_closed(intent):
                return
            was_in_progress = intent.status in IN_PROGRESS
            intent.mark_failed(
                error_code=error_code, error_message=error_message, provider_data=provider_data
            )
            if was_in_progress:
                PaymentOrchestrationService._cancel_order_if_customer_left(intent)

        logger.warning(f"Payment failed for intent {intent.id}: {error_code} - {error_message}")

    @staticmethod
    def _cancel_order_if_customer_left(intent: PaymentIntent) -> None:
        """
        Cancel the order of a payment in progress that came to nothing.

        If that happened quickly, the customer may still be on the page and try again
        there. Then the clean-up task cancels the order later, unless it is paid.
        """
        if customer_has_left(intent):
            transaction.on_commit(lambda: cancel_abandoned_order(intent.order), robust=True)

    @staticmethod
    def check_undecided_payment(intent: PaymentIntent) -> None:
        """
        Find out what became of a payment that nobody has told us about for long.

        Without a reliable status, "paid" can come before the money. Then only a payment
        that came to nothing is acted on.
        """
        accept_paid = intent.status != "processing" or PaymentOrchestrationService.can_rely_on(
            intent.provider_account
        )
        PaymentOrchestrationService.verify_and_sync_payment_status(intent, accept_paid=accept_paid)

    @staticmethod
    def cancel_payment_intent(intent: PaymentIntent) -> tuple[bool, str]:
        """
        Cancel payment intent and optionally cancel the order.

        A payment that has already gone through is settled instead.

        Args:
            intent: PaymentIntent to cancel

        Returns:
            Tuple of (success, message)
        """
        if intent.is_terminal():
            return False, _("Payment intent is already in terminal state")

        try:
            with transaction.atomic():
                lock_checkout_of(intent.order)
                intent.refresh_from_db()
                closing = close_payment(intent)
                if closing not in (Closing.CLOSED, Closing.OPEN):
                    return False, _("This payment can no longer be canceled")
                return PaymentOrchestrationService._cancel_locally(intent, closing)
        except Exception:
            logger.exception(f"Error cancelling payment intent {intent.id}")
            return False, _("The payment could not be canceled. Please try again.")

    @staticmethod
    def _cancel_locally(intent: PaymentIntent, closing: Closing) -> tuple[bool, str]:
        """Mark the intent canceled and, if no other intent is open, cancel its order."""
        if closing is Closing.OPEN:
            give_up_payment(intent)
            if intent.status == "succeeded":  # settled by a webhook in the meantime
                return False, _("Payment intent is already in terminal state")

        order = intent.order
        other_intents = order.payment_intents.exclude(id=intent.id)
        if not other_intents.exclude(status__in=["canceled", "failed"]).exists():
            closing = close_order_payments(order)
            if closing in (Closing.CLOSED, Closing.OPEN):
                cancel_unpaid_order(order, payment_closed=closing is Closing.CLOSED)

        logger.info(f"Payment intent {intent.id} cancelled")
        return True, _("Payment cancelled")

    @staticmethod
    def _trigger_post_payment_flows(order: Order) -> None:
        """
        Trigger post-payment flows after successful payment.

        Args:
            order: Order that was paid
        """
        # Note: Order confirmation email is sent via post_save signal on Order
        # creation (email_system/signals.py). License orders are skipped there
        # and use their own templates via license_checkout.services.

        # Trigger outbound webhooks
        try:
            with _savepoint():
                from webhooks.services import trigger_webhook

                trigger_webhook("order.paid", instance=order)
        except Exception as e:
            logger.error(f"Failed to trigger order.paid webhook: {e}")

        # Award loyalty points if applicable
        try:
            with _savepoint():
                from loyalty.services import award_order_points

                award_order_points(order)
        except Exception as e:
            logger.error(f"Failed to award loyalty points: {e}")

        # Update product sales statistics
        try:
            with _savepoint():
                from orders.services.sales_stats_service import update_product_sales_counts

                update_product_sales_counts(order)
        except Exception as e:
            logger.error(
                f"Failed to update product sales counts for order {order.order_number}: {e}"
            )

        # Update customer metrics (skip guest orders)
        if order.user and not order.user.username.startswith("guest_"):
            try:
                with _savepoint():
                    from customers.models import CustomerMetrics

                    CustomerMetrics.calculate_for_user(order.user)
            except Exception as e:
                logger.error(
                    f"Failed to update customer metrics for order {order.order_number}: {e}"
                )

        # Log to Sales Bell (HQ only)
        if getattr(settings, "SPWIG_IS_HQ", False):
            try:
                with _savepoint():
                    from core.models import SalesBellEvent

                    meta = order.metadata or {}
                    if meta.get("marketplace"):
                        subtype = "marketplace"
                    elif meta.get("dev_license_purchase"):
                        subtype = "dev_license"
                    else:
                        subtype = "license"
                    SalesBellEvent.log_sale(order, subtype=subtype)
            except Exception as e:
                logger.error(f"Failed to log sales bell event: {e}")

        # Grant marketplace component entitlement (HQ only)
        if getattr(settings, "SPWIG_IS_HQ", False) and order.metadata.get("marketplace"):
            try:
                with _savepoint():
                    from marketplace_checkout.services import grant_component_entitlement

                    grant_component_entitlement(order)
            except Exception as e:
                logger.error(f"Failed to grant marketplace entitlement: {e}")
                # Flag the order and schedule retry via Celery
                order.metadata["entitlement_grant_failed"] = True
                order.metadata["entitlement_grant_error"] = str(e)[:500]
                order.save(update_fields=["metadata"])
                try:
                    from marketplace_checkout.tasks import retry_grant_entitlement

                    retry_grant_entitlement.delay(str(order.id))
                except Exception as task_err:
                    logger.error(f"Failed to schedule entitlement retry: {task_err}")

        # Provision developer license after purchase (HQ only)
        if getattr(settings, "SPWIG_IS_HQ", False) and order.metadata.get("dev_license_purchase"):
            try:
                with _savepoint():
                    from developer_portal.services.license_provisioning import (
                        provision_paid_dev_license,
                    )

                    provision_paid_dev_license(order)
            except Exception as e:
                logger.error(f"Failed to provision dev license: {e}")
                order.metadata["dev_license_provision_failed"] = True
                order.metadata["dev_license_provision_error"] = str(e)[:500]
                order.save(update_fields=["metadata"])

        # Provision license checkout purchase (HQ only)
        if getattr(settings, "SPWIG_IS_HQ", False) and order.metadata.get("license_checkout"):
            try:
                with _savepoint():
                    from license_checkout.services import provision_paid_license

                    provision_paid_license(order)
            except Exception as e:
                logger.error(f"Failed to provision license checkout: {e}")
                order.metadata["license_provision_failed"] = True
                order.metadata["license_provision_error"] = str(e)[:500]
                order.save(update_fields=["metadata"])

        # Provision hosted subscription purchase (HQ only)
        if getattr(settings, "SPWIG_IS_HQ", False) and order.metadata.get("hosted_checkout"):
            try:
                with _savepoint():
                    from license_checkout.services import provision_hosted_subscription

                    provision_hosted_subscription(order)
            except Exception as e:
                logger.error(f"Failed to provision hosted subscription: {e}")
                order.metadata["hosted_provision_failed"] = True
                order.metadata["hosted_provision_error"] = str(e)[:500]
                order.save(update_fields=["metadata"])
