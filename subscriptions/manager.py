"""
Subscription Manager
Unified API for subscription operations that works with both native and fallback providers.
"""

import logging
import uuid
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy as _lazy

from .models import BillingCycleLog, CustomerSubscription, PaymentToken, SubscriptionPlan
from .provider_base import get_provider, is_subscription_supported

logger = logging.getLogger(__name__)

# Error codes that mean the provider refused a charge: a new attempt may follow (with a
# new idempotency key). Every provider returns errors as "failed" rather than raising,
# so the code is the only sign, and any other code (none, "exception", a key in use, a
# 5xx, an error code it maps loosely) is an unknown outcome: the attempt is repeated as
# it was, never re-keyed, since the money may have been taken. A provider may also say
# so itself with ``definitive`` in its result. Compared in lower case.
DEFINITIVE_DECLINE_CODES = frozenset(
    {
        # Stripe card error codes
        "card_declined",
        "insufficient_funds",
        "expired_card",
        "incorrect_cvc",
        "invalid_cvc",
        "incorrect_number",
        "invalid_number",
        "invalid_expiry_month",
        "invalid_expiry_year",
        "incorrect_zip",
        "card_not_supported",
        "currency_not_supported",
        "authentication_required",
        "payment_intent_authentication_failure",
        "lost_card",
        "stolen_card",
        "fraudulent",
        "generic_decline",
        "do_not_honor",
        # Final statuses Airwallex (payment intent) and PayPal (order or capture) report
        "requires_payment_method",
        "cancelled",
        "voided",
        "declined",
        "failed",
    }
)


class CycleHeldForReview(Exception):
    """A paid cycle that can't be settled as charged: left for staff.

    Raised by settle_paid_cycle (its transaction rolls back) when the subscription would
    start a period on a tier other than the one the cycle was priced at. The billing log
    keeps the payment ("processing") for staff to settle.
    """


class ProrationNotCharged(ValueError):
    """An immediate plan change whose proration charge did not go through.

    Raised once the attempt is recorded (committed), so the next try knows whether to
    repeat it under the same key (outcome unknown) or make a new attempt (refused).
    """


def current_period_refunded(subscription) -> bool:
    """Whether the payment for a subscription's current period was refunded in full.

    That payment is the order of its latest paid billing cycle (a renewal order) or,
    before any, the order that started it. Refunded in full, the period is unpaid and
    reactivating charges a new one. A partial refund (goodwill, say) leaves the period
    paid for: reactivating carries on in it without a charge, as for any paid period.
    """
    order = None
    if subscription.billing_cycle_count:
        log = (
            subscription.billing_logs.filter(
                cycle_number=subscription.billing_cycle_count, status="successful"
            )
            .select_related("order")
            .first()
        )
        order = log.order if log else None
    else:
        order = subscription.originating_order
    if order is None:
        return False
    if order.payment_status == "refunded":
        return True
    refunded = getattr(order, "amount_refunded", None)
    paid = getattr(order, "amount_paid", None)
    if refunded is None or paid is None or paid.amount <= 0:
        return False
    # The whole amount, within rounding (39.99 back of 40.00 is a full refund)
    rounding = max(Decimal("0.01"), (paid.amount * Decimal("0.001")).quantize(Decimal("0.01")))
    return refunded.amount >= paid.amount - rounding


class SubscriptionManager:
    """
    High-level subscription management API.
    Automatically handles routing to native vs fallback providers.
    """

    # What customers see on a billing log when something other than the provider's own
    # answer stopped a payment (the details are kept for staff, never shown)
    FAILED_PAYMENT_REASON = _lazy("The payment could not be completed.")
    UNCONFIRMED_PAYMENT_REASON = _lazy(
        "The payment could not be confirmed yet. The store will check it; please don't pay again."
    )
    # A payment still "processing" after this long needs a person to look at it
    UNSETTLED_AFTER = timedelta(minutes=15)
    # How long an attempt whose outcome is unknown may be repeated under its key. A
    # provider answers a repeated key with the original result only while it keeps the
    # key; after that the same key is a new charge. Stripe keeps keys at least 24 hours
    # (then "treats the request as new"). So 20 hours at most. There is no lookup that
    # doesn't charge, so past this the attempt is left to staff.
    MAX_REPEAT_AGE = timedelta(hours=20)
    # A provider that keeps keys for less says so on its provider class, in seconds
    # (PayPal no longer documents how long it keeps a PayPal-Request-Id; older docs said
    # 6 hours). Repeats then stop well inside its window: see repeat_limit.
    IDEMPOTENCY_WINDOW_ATTRIBUTE = "IDEMPOTENCY_KEY_WINDOW_SECONDS"
    # The window of payment components that don't declare one (installed before 1.9.2),
    # by the name core knows them by (their component slug). PayPal kept a
    # PayPal-Request-Id about 6 hours (older Orders docs). Revolut ignores the request id
    # altogether (its order and payment calls have no idempotency): any repeat is a new
    # charge, so a charge with no outcome is never repeated. Core has no status lookup
    # that can't charge, so such a charge is left for staff at once.
    KNOWN_KEY_WINDOWS = {"paypal_checkout": 6 * 3600, "revolut": 0}
    # Kept back from a provider's window, for clocks and queues: a fifth of it, at most
    # an hour
    MAX_WINDOW_MARGIN = timedelta(hours=1)
    # The last confirmation runs at least this long before the repeat limit
    CONFIRMATION_LEAD = timedelta(minutes=1)

    def __init__(self, provider_account):
        """
        Initialize manager with payment provider account.

        Args:
            provider_account: PaymentProviderAccount instance
        """
        if not is_subscription_supported(provider_account):
            raise ValueError(
                f"Payment provider '{provider_account.component.name}' does not support subscriptions"
            )

        self.provider_account = provider_account
        self.provider = get_provider(provider_account)
        self.is_native = self.provider.capabilities["native_subscriptions"]
        self._repeat_limit = None

    # ===========================
    # Idempotency key window
    # ===========================

    def idempotency_window(self) -> timedelta | None:
        """How long the provider keeps an idempotency key, if known (None if not).

        Read from its subscription provider class, then from the payment component's
        provider class (IDEMPOTENCY_KEY_WINDOW_SECONDS), then from KNOWN_KEY_WINDOWS for a
        component that declares nothing.
        """
        classes = [type(self.provider)]
        try:
            from payment_providers.providers.registry import ProviderRegistry

            payment_class = ProviderRegistry.get_provider(self.provider_account.component.slug)
            if payment_class is not None:
                classes.append(payment_class)
        except Exception:
            pass  # no payment component to ask: the subscription provider's word stands
        for provider_class in classes:
            seconds = getattr(provider_class, self.IDEMPOTENCY_WINDOW_ATTRIBUTE, None)
            if seconds is None:
                continue
            try:
                return timedelta(seconds=max(float(seconds), 0))
            except (TypeError, ValueError):
                logger.error(
                    f"{provider_class.__name__}.{self.IDEMPOTENCY_WINDOW_ATTRIBUTE} is not a "
                    f"number of seconds: {seconds!r}; ignored"
                )
        try:
            from .provider_base import _resolve_gateway_name

            name = _resolve_gateway_name(self.provider_account)
        except Exception:
            return None
        if name in self.KNOWN_KEY_WINDOWS:
            return timedelta(seconds=self.KNOWN_KEY_WINDOWS[name])
        return None

    def repeat_limit(self) -> timedelta:
        """How long after it was first sent an attempt with no outcome may be repeated
        under its key: MAX_REPEAT_AGE, or less for a provider that keeps keys for less
        (its window, less a margin). Past it the attempt is left for staff, never sent
        again: the provider could take a forgotten key as a new charge.
        """
        if self._repeat_limit is None:
            window = self.idempotency_window()
            if window is None:
                self._repeat_limit = self.MAX_REPEAT_AGE
            else:
                margin = min(self.MAX_WINDOW_MARGIN, window / 5)
                self._repeat_limit = max(timedelta(0), min(self.MAX_REPEAT_AGE, window - margin))
        return self._repeat_limit

    def repeat_deadline(self, billing_log):
        """Until when the cycle's last attempt, outcome unknown, may be repeated under its
        key (repeat_limit after it was first sent), or None if there is no such attempt."""
        from django.utils.dateparse import parse_datetime

        last = (billing_log.billing_breakdown or {}).get("last_attempt") or {}
        if last.get("outcome") != "unknown":
            return None
        sent = parse_datetime(last["at"]) if last.get("at") else billing_log.billing_date
        if sent is None:
            return timezone.now()  # no time on record: already too late
        return sent + self.repeat_limit()

    def _attempt_countdown(self, first_sent_at, wanted: float) -> float | None:
        """When to ask again about an attempt first sent at ``first_sent_at`` (ISO text or
        datetime): in ``wanted`` seconds or sooner, CONFIRMATION_LEAD before repeat_limit
        runs out. None when there is no time left."""
        from django.utils.dateparse import parse_datetime

        sent = parse_datetime(first_sent_at) if isinstance(first_sent_at, str) else first_sent_at
        if sent is None:
            return None
        deadline = sent + self.repeat_limit()
        left = (deadline - timezone.now() - self.CONFIRMATION_LEAD).total_seconds()
        if left <= 0:
            return None
        return min(wanted, left)

    def confirmation_countdown(self, billing_log, wanted: float) -> float | None:
        """When to ask the provider again about a charge with no outcome: in ``wanted``
        seconds, or sooner so it is asked while its key is kept (CONFIRMATION_LEAD before
        repeat_deadline). None when there is no time left: it is for staff."""
        if (billing_log.provider_response or {}).get("status") == "succeeded":
            return wanted  # paid, only not recorded: confirming it sends nothing
        deadline = self.repeat_deadline(billing_log)
        if deadline is None:  # nothing to repeat
            return wanted
        left = (deadline - timezone.now() - self.CONFIRMATION_LEAD).total_seconds()
        if left <= 0:
            return None
        return min(wanted, left)

    # ===========================
    # Customer & Payment Methods
    # ===========================

    def create_customer_token(
        self, user, payment_method_data: dict[str, Any], set_as_default: bool = True
    ) -> PaymentToken:
        """
        Create a payment token for recurring billing.

        Args:
            user: Django User instance
            payment_method_data: Provider-specific payment data
            set_as_default: Set as default payment method

        Returns:
            PaymentToken: Created token instance
        """
        # Some providers mint the provider customer during begin_setup (so the
        # SDK can tokenise a method scoped to it) and the client passes that
        # customer id back — honour it so setup and finalize agree on the same
        # customer (e.g. Airwallex payment consents). Otherwise create/reuse one.
        # Note: the id only ever binds the requester's own new PaymentToken to a
        # provider customer, so a spoofed value cannot access or charge another
        # user's data; the provider also validates the method↔customer pairing.
        gateway_customer_id = payment_method_data.get(
            "customer_id"
        ) or self._get_or_create_provider_customer(user)

        # Create token at provider
        token_data = self.provider.create_payment_token(
            customer_id=gateway_customer_id, payment_method_data=payment_method_data
        )

        # Create PaymentToken record
        payment_token = PaymentToken.objects.create(
            user=user,
            provider_account=self.provider_account,
            gateway_customer_id=gateway_customer_id,
            gateway_token_id=token_data["token_id"],
            payment_method_type=token_data.get("payment_method_type", "card"),
            card_brand=token_data.get("card_brand", ""),
            card_last4=token_data.get("card_last4", ""),
            card_exp_month=token_data.get("card_exp_month"),
            card_exp_year=token_data.get("card_exp_year"),
            is_default=set_as_default,
            is_active=True,
            is_verified=True,
        )

        logger.info(f"Created payment token {payment_token.token_id} for user {user.id}")
        return payment_token

    def supports_reusable_setup(self) -> bool:
        """Whether this provider can capture a reusable method at checkout."""
        return self.provider.supports_reusable_setup()

    def begin_customer_setup(self, user, options: dict[str, Any] | None = None) -> dict[str, Any]:
        """
        Server side of provider-agnostic reusable-method capture: ask the
        provider for the client params its ``initializeSetup`` handler needs.
        Returns the provider-specific ``client_params`` (or ``{}`` when no server
        init is needed).

        The provider owns customer creation. Providers that reuse a customer at
        finalize (e.g. those whose ``create_payment_token`` needs the same
        customer) create/persist it in ``begin_setup``; providers like Stripe use
        a customer-less SetupIntent and attach the method to a
        finalize-time customer, so we deliberately do NOT pre-create a customer
        here — that would orphan an empty provider customer on every call.
        """
        return self.provider.begin_setup(user, dict(options or {}))

    def _get_or_create_provider_customer(self, user) -> str:
        """
        Get or create customer at payment provider.

        Args:
            user: Django User instance

        Returns:
            str: Provider's customer ID
        """
        # Check if we already have a customer ID stored
        existing_token = PaymentToken.objects.filter(
            user=user, provider_account=self.provider_account
        ).first()

        if existing_token and existing_token.gateway_customer_id:
            return existing_token.gateway_customer_id

        # Create new customer at provider
        customer_data = self.provider.create_customer(
            user=user, email=user.email, metadata={"user_id": str(user.id)}
        )

        return customer_data["customer_id"]

    # ===========================
    # Pricing Calculations
    # ===========================

    @staticmethod
    def calculate_subscription_price(product, variant, pricing_tier, quantity=1):
        """
        Calculate subscription price from product and pricing tier.

        Args:
            product: Product instance
            variant: Optional ProductVariant instance
            pricing_tier: PlanPricingTier instance
            quantity: Subscription quantity (for per-seat pricing)

        Returns:
            Money: Calculated subscription price
        """
        # Get base price with discount applied
        base_price = pricing_tier.calculate_price(product, variant)

        # Apply quantity multiplier if needed
        if quantity > 1:
            from djmoney.money import Money

            return Money(base_price.amount * quantity, base_price.currency)

        return base_price

    # ===========================
    # Subscription Creation
    # ===========================

    @transaction.atomic
    def create_subscription(
        self,
        user,
        plan: SubscriptionPlan,
        pricing_tier,
        payment_token: PaymentToken,
        product,
        variant=None,
        quantity: int = 1,
        trial_override_days: int | None = None,
        originating_order=None,
        use_native_provider: bool = False,
    ) -> CustomerSubscription:
        """
        Create a new subscription.

        Billing runs through the platform's OWN engine (provider_mode="fallback")
        for every provider by default: the storefront charges cycle 1 at checkout,
        and the engine charges cycle 2+ off-session via the saved token. This is
        the single, uniform billing path and structurally avoids the native
        double-charge — a provider-managed subscription would bill cycle 1 again
        on top of the checkout charge. Pass use_native_provider=True to opt a
        subscription into provider-managed (native) billing; the storefront never
        does.

        Args:
            user: Django User instance
            plan: SubscriptionPlan instance (template)
            pricing_tier: PlanPricingTier instance (defines billing cycle + discount)
            payment_token: PaymentToken instance
            product: Product instance (REQUIRED - provides base price)
            variant: Optional ProductVariant instance
            quantity: Subscription quantity (for per-seat pricing)
            trial_override_days: Override plan's trial period
            originating_order: Optional Order instance that triggered this subscription
            use_native_provider: Opt into provider-managed native billing (native
                providers only). Default False → the platform fallback engine.

        Returns:
            CustomerSubscription: Created subscription
        """
        # Validate product is provided (required for pricing)
        if not product:
            raise ValueError("Product is required for subscription pricing")

        # Validate payment token
        if payment_token.user != user:
            raise ValueError("Payment token does not belong to this user")

        if payment_token.provider_account != self.provider_account:
            raise ValueError("Payment token is for a different provider account")

        if not payment_token.is_active:
            raise ValueError("Payment token is not active")

        # Idempotency: one subscription per order line. If this order already
        # produced a subscription for this product+plan, return it rather than
        # creating a duplicate (protects checkout retries and the two settlement
        # paths — sync create_order and orchestration handle_payment_success).
        if originating_order is not None:
            existing = CustomerSubscription.objects.filter(
                originating_order=originating_order, product=product, variant=variant, plan=plan
            ).first()
            if existing is not None:
                logger.info(
                    f"Subscription already exists for order {originating_order.pk} "
                    f"product {product.pk} plan {plan.plan_id}; returning existing"
                )
                return existing

        # Calculate trial end date
        trial_end = self._calculate_trial_end(plan, trial_override_days)

        # Calculate billing dates
        # A trial is the first period: checkout charged its trial price, and the first full
        # cycle, charged when it ends, pays for the period that starts then
        # (subscriptions.trials). Without one, checkout paid for the first period.
        now = timezone.now()
        current_period_start = now
        current_period_end = trial_end or self._calculate_next_billing_date(now, pricing_tier)
        next_billing_date = current_period_end

        # Default to the platform's fallback billing engine for EVERY provider
        # (see docstring). Native provider-managed billing is opt-in only.
        native = use_native_provider and self.is_native
        provider_mode = "native" if native else "fallback"

        # Create the subscription at the provider only for opt-in native billing.
        provider_subscription_id = ""
        if native:
            # provider_key lives in the component manifest (defaults to the slug);
            # ComponentRegistry has no such column, so resolve via the slug.
            provider_key = (
                getattr(self.provider_account.component, "provider_key", None)
                or self.provider_account.component.slug
            )
            provider_plan_id = plan.get_provider_plan_id(provider_key)
            if not provider_plan_id:
                raise ValueError(
                    f"Plan '{plan.name}' is not configured for provider '{provider_key}'"
                )

            subscription_data = self.provider.create_subscription(
                customer_id=payment_token.gateway_customer_id,
                plan_id=provider_plan_id,
                payment_token_id=payment_token.gateway_token_id,
                trial_end=trial_end,
                metadata={
                    "plan_id": str(plan.plan_id),
                    "user_id": str(user.id),
                },
            )

            provider_subscription_id = subscription_data["subscription_id"]
            # Use the provider's dates when present, else keep the computed ones.
            # `or` (not .get(key, default)) so a provider that returns the key as
            # None does not null out a NOT NULL column.
            current_period_start = (
                subscription_data.get("current_period_start") or current_period_start
            )
            current_period_end = subscription_data.get("current_period_end") or current_period_end
            next_billing_date = subscription_data.get("next_billing_date") or next_billing_date

        # Create CustomerSubscription record
        subscription = CustomerSubscription.objects.create(
            user=user,
            plan=plan,
            pricing_tier=pricing_tier,
            product=product,
            variant=variant,
            originating_order=originating_order,
            quantity=quantity,
            payment_provider_account=self.provider_account,
            payment_token=payment_token,
            provider_mode=provider_mode,
            provider_subscription_id=provider_subscription_id,
            status="trial" if trial_end else "active",
            current_period_start=current_period_start,
            current_period_end=current_period_end,
            next_billing_date=next_billing_date,
            trial_end_date=trial_end,
        )

        logger.info(
            f"Created subscription {subscription.subscription_id} "
            f"for user {user.id} in {provider_mode} mode"
        )

        return subscription

    def _calculate_trial_end(
        self, plan: SubscriptionPlan, override_days: int | None
    ) -> datetime | None:
        """Calculate trial end date"""
        trial_days = override_days if override_days is not None else plan.trial_period_days

        if trial_days > 0:
            return timezone.now() + timedelta(days=trial_days)

        return None

    @staticmethod
    def _calculate_next_billing_date(from_date: datetime, pricing_tier) -> datetime:
        """
        Calculate the next billing date based on the pricing tier cycle.

        Uses calendar arithmetic (relativedelta) rather than fixed day counts so
        a monthly subscription bills on the same day each month and the anchor
        date does not drift earlier every cycle (the old 30/91/182/365-day
        approximations lost ~5 days a year on monthly plans).
        """
        from dateutil.relativedelta import relativedelta

        interval = pricing_tier.billing_interval
        cycle = pricing_tier.billing_cycle

        if cycle == "daily":
            return from_date + relativedelta(days=interval)
        elif cycle == "weekly":
            return from_date + relativedelta(weeks=interval)
        elif cycle == "monthly":
            return from_date + relativedelta(months=interval)
        elif cycle == "quarterly":
            return from_date + relativedelta(months=3 * interval)
        elif cycle == "semiannual":
            return from_date + relativedelta(months=6 * interval)
        elif cycle == "annual":
            return from_date + relativedelta(years=interval)
        else:
            raise ValueError(f"Unknown billing cycle: {pricing_tier.billing_cycle}")

    # ===========================
    # Subscription Management
    # ===========================

    @staticmethod
    def _locked(subscription: CustomerSubscription) -> CustomerSubscription:
        """The subscription's row, re-read and locked until the transaction ends.

        Every change to a subscription is made on this copy and saved with update_fields:
        a copy loaded earlier (at the start of a request, or by a sweep) must never write
        back stale fields over what billing or another request saved meanwhile.
        """
        return CustomerSubscription.objects.select_for_update(of=("self",)).get(pk=subscription.pk)

    @transaction.atomic
    def cancel_subscription(
        self, subscription: CustomerSubscription, immediately: bool = False, reason: str = ""
    ) -> CustomerSubscription:
        """
        Cancel a subscription.

        Args:
            subscription: CustomerSubscription instance
            immediately: If True, cancel immediately; otherwise at period end
            reason: Cancellation reason

        Returns:
            CustomerSubscription: Updated subscription
        """
        locked = self._locked(subscription)
        if locked.status in ["canceled", "expired"]:
            raise ValueError("Subscription is already canceled or expired")

        # Cancel at provider (if native)
        if locked.provider_mode == "native" and locked.provider_subscription_id:
            self.provider.cancel_subscription(
                subscription_id=locked.provider_subscription_id, immediately=immediately
            )

        # Update subscription
        fields = ["cancellation_type", "cancellation_reason", "scheduled_plan_change"]
        if immediately:
            locked.status = "canceled"
            locked.canceled_at = timezone.now()
            locked.cancellation_type = "immediate"
            fields += ["status", "canceled_at"]
        else:
            locked.cancellation_type = "end_of_period"

        locked.cancellation_reason = reason
        locked.scheduled_plan_change = {}

        # Set reactivation deadline if plan allows
        if locked.plan.reactivation_period_days > 0:
            locked.reactivation_deadline = timezone.now() + timedelta(
                days=locked.plan.reactivation_period_days
            )
        else:
            locked.reactivation_deadline = None

        locked.save(update_fields=[*fields, "reactivation_deadline", "updated_at"])
        subscription.refresh_from_db()

        logger.info(
            f"Canceled subscription {subscription.subscription_id} "
            f"({'immediately' if immediately else 'at period end'})"
        )

        return subscription

    @transaction.atomic
    def pause_subscription(
        self,
        subscription: CustomerSubscription,
        reason: str = "",
        auto_resume_date: datetime | None = None,
    ) -> CustomerSubscription:
        """
        Pause a subscription.

        Args:
            subscription: CustomerSubscription instance
            reason: Pause reason
            auto_resume_date: Optional date to automatically resume

        Returns:
            CustomerSubscription: Updated subscription
        """
        locked = self._locked(subscription)
        if locked.status not in ["active", "trial"]:
            raise ValueError("Can only pause active or trial subscriptions")

        # Pause at provider (if native)
        if locked.provider_mode == "native" and locked.provider_subscription_id:
            self.provider.pause_subscription(subscription_id=locked.provider_subscription_id)

        # Update subscription
        locked.status = "paused"
        locked.paused_at = timezone.now()
        locked.pause_reason = reason
        locked.auto_resume_date = auto_resume_date
        locked.save(
            update_fields=["status", "paused_at", "pause_reason", "auto_resume_date", "updated_at"]
        )
        subscription.refresh_from_db()

        logger.info(f"Paused subscription {subscription.subscription_id}")

        return subscription

    @transaction.atomic
    def resume_subscription(self, subscription: CustomerSubscription) -> CustomerSubscription:
        """
        Resume a paused subscription.

        Args:
            subscription: CustomerSubscription instance

        Returns:
            CustomerSubscription: Updated subscription
        """
        locked = self._locked(subscription)
        if locked.status != "paused":
            raise ValueError("Can only resume paused subscriptions")
        if "held_for_review" in (locked.metadata or {}) and locked.needs_offer_review():
            raise ValueError(
                _("This subscription is held for review by the store. Please contact the store.")
            )

        # Resume at provider (if native)
        if locked.provider_mode == "native" and locked.provider_subscription_id:
            self.provider.resume_subscription(subscription_id=locked.provider_subscription_id)

        # Update subscription
        locked.status = "active"
        locked.paused_at = None
        locked.pause_reason = ""
        locked.auto_resume_date = None
        fields = ["status", "paused_at", "pause_reason", "auto_resume_date", "updated_at"]
        fields += self._restart_overdue_period(locked)
        locked.save(update_fields=fields)
        subscription.refresh_from_db()

        logger.info(f"Resumed subscription {subscription.subscription_id}")

        return subscription

    def reactivate_subscription(
        self, subscription: CustomerSubscription, payment_token: PaymentToken | None = None
    ) -> CustomerSubscription:
        """
        Reactivate a canceled subscription within the reactivation window.

        Platform-billed (fallback) subscriptions never get time they have not paid for:

        * While its next charge is not due yet and no charge is unpaid, the subscription
          carries on where it was (period or trial). No new period starts and nothing is
          charged; billing resumes on the date it was due.
        * Otherwise (a charge is due, as at the end of a period or a trial) the next
          period is charged first, through the billing engine
          (``process_billing_cycle``). The subscription reactivates only if that charge
          succeeds; otherwise it stays canceled and ValueError says why. A cycle whose
          charge already failed is not charged again.

        Native (provider-billed) subscriptions get a new provider subscription (Stripe
        doesn't support un-canceling); the provider bills it on its own terms and its
        dates are used.

        Every path first takes the reactivation window under a row lock, so two requests
        at once reactivate (and charge, or create a provider subscription) only once.

        Args:
            subscription: CustomerSubscription instance (must be canceled)
            payment_token: Optional new PaymentToken (uses existing if not provided)

        Returns:
            CustomerSubscription: Reactivated subscription

        Raises:
            ValueError: If it cannot be reactivated, or the charge for a new period fails
        """
        if not subscription.can_reactivate():
            raise ValueError(
                "Subscription cannot be reactivated. "
                "It may not be canceled or the reactivation window has expired."
            )

        # Determine effective payment token
        effective_token = payment_token or subscription.payment_token

        if not effective_token:
            raise ValueError("No payment token available for reactivation")

        if not effective_token.is_active:
            raise ValueError("Payment token is not active")

        if effective_token.is_expired():
            raise ValueError("Payment token has expired. Please provide a new payment method.")

        if effective_token.user != subscription.user:
            raise ValueError("Payment token does not belong to subscription owner")

        if effective_token.provider_account_id != subscription.payment_provider_account_id:
            raise ValueError("Payment token is for a different provider account")

        if subscription.provider_mode != "native" and subscription.needs_offer_review():
            raise ValueError(
                _("This subscription is held for review by the store. Please contact the store.")
            )

        # Store previous cancellation date for event context
        previous_canceled_at = subscription.canceled_at

        now = timezone.now()
        charge_log = None
        if subscription.provider_mode == "native":
            self._reactivate_native(subscription, effective_token, now)
        elif self._nothing_due(subscription, now):
            self._resume_paid_period(subscription, effective_token, now)
            self._keep_cycle_paid_after_cancellation(subscription)
        else:
            charge_log = self._charge_for_reactivation(subscription, effective_token, now)

        logger.info(
            f"Reactivated subscription {subscription.subscription_id} "
            f"for user {subscription.user.id}"
        )

        # Emit reactivation event
        from .events import SubscriptionEventType
        from .tasks import _emit_fallback_event

        if charge_log is not None:
            # A receipt, as for any other cycle the engine charges
            _emit_fallback_event(
                subscription,
                SubscriptionEventType.PAYMENT_SUCCEEDED,
                amount=charge_log.total_amount.amount if charge_log.total_amount else None,
                currency=str(charge_log.total_amount.currency) if charge_log.total_amount else "",
            )

        _emit_fallback_event(
            subscription,
            SubscriptionEventType.REACTIVATED,
            extra_data={
                "previous_cancellation_date": (
                    previous_canceled_at.isoformat() if previous_canceled_at else ""
                ),
            },
        )

        return subscription

    @staticmethod
    def _clear_cancellation(subscription: CustomerSubscription) -> None:
        """Forget a subscription's cancellation (in memory; the caller saves)."""
        subscription.canceled_at = None
        subscription.cancellation_type = "none"
        subscription.cancellation_reason = ""
        subscription.reactivation_deadline = None
        subscription.scheduled_plan_change = {}

    @staticmethod
    def _nothing_due(subscription: CustomerSubscription, now) -> bool:
        """Whether a canceled subscription has no charge due yet and none left unpaid."""
        # Judged by when the next charge is due, not by the period: the two differ in a
        # trial. A trial longer than the billing interval ends after its first period
        # (nothing due until the trial ends); a shorter one ends before it (the first
        # charge is due although the period runs on).
        due = subscription.next_billing_date or subscription.current_period_end
        if due is None or due <= now:
            return False
        # Nor may a charge have failed: past due when canceled
        if subscription.last_billing_status == "failed":
            return False
        next_cycle = subscription.billing_cycle_count + 1
        if subscription.billing_logs.filter(cycle_number=next_cycle).exists():
            return False
        # Nor may the payment for the current period have been refunded: then it is
        # unpaid, and reactivating charges for it
        return not current_period_refunded(subscription)

    @staticmethod
    def _claim_reactivation(subscription: CustomerSubscription, check=None, **changes):
        """Lock a canceled subscription and take its reactivation window, so a second
        request is refused. Returns the row as it was before.

        ``check(locked)`` may raise to refuse; ``changes`` are written with the claim.
        """
        with transaction.atomic():
            locked = CustomerSubscription.objects.select_for_update().get(pk=subscription.pk)
            if not locked.can_reactivate():
                raise ValueError(
                    "Subscription cannot be reactivated. "
                    "It may not be canceled or the reactivation window has expired."
                )
            if check is not None:
                check(locked)
            CustomerSubscription.objects.filter(pk=locked.pk).update(
                reactivation_deadline=None, updated_at=timezone.now(), **changes
            )
        return locked

    @staticmethod
    def _release_reactivation(subscription: CustomerSubscription, **restore) -> None:
        """Give a claimed subscription back as it was: canceled, within its window."""
        # update(), so nothing reacts to a status that only lasted for the attempt
        CustomerSubscription.objects.filter(pk=subscription.pk).update(
            status="canceled", updated_at=timezone.now(), **restore
        )
        subscription.refresh_from_db()

    def _reactivate_native(self, subscription, effective_token, now) -> None:
        """Reactivate a provider-billed subscription with a new provider subscription."""
        period_start = now
        period_end = self._calculate_next_billing_date(now, subscription.pricing_tier)
        next_billing_date = period_end

        # provider_key lives in the component manifest (defaults to the slug);
        # ComponentRegistry has no such column, so resolve via the slug.
        provider_key = (
            getattr(self.provider_account.component, "provider_key", None)
            or self.provider_account.component.slug
        )
        provider_plan_id = subscription.plan.get_provider_plan_id(provider_key)
        if not provider_plan_id:
            raise ValueError(
                f"Plan '{subscription.plan.name}' is not configured for provider '{provider_key}'"
            )

        # Claimed first, so two requests can't create two provider subscriptions
        before = self._claim_reactivation(subscription)
        try:
            subscription_data = self.provider.create_subscription(
                customer_id=effective_token.gateway_customer_id,
                plan_id=provider_plan_id,
                payment_token_id=effective_token.gateway_token_id,
                metadata={
                    "plan_id": str(subscription.plan.plan_id),
                    "user_id": str(subscription.user.id),
                    "reactivated_from": str(subscription.subscription_id),
                },
            )
        except Exception:
            self._release_reactivation(
                subscription, reactivation_deadline=before.reactivation_deadline
            )
            raise

        # Store old provider subscription ID in metadata
        old_provider_id = subscription.provider_subscription_id
        if old_provider_id:
            prev_ids = subscription.metadata.get("previous_provider_subscription_ids", [])
            prev_ids.append(old_provider_id)
            subscription.metadata["previous_provider_subscription_ids"] = prev_ids

        subscription.provider_subscription_id = subscription_data["subscription_id"]
        # Use the provider's dates when present. `or`, not .get(key, default): a provider
        # that returns a key as None must not null out a NOT NULL column.
        subscription.current_period_start = (
            subscription_data.get("current_period_start") or period_start
        )
        subscription.current_period_end = subscription_data.get("current_period_end") or period_end
        subscription.next_billing_date = (
            subscription_data.get("next_billing_date") or next_billing_date
        )
        subscription.status = "active"
        subscription.payment_token = effective_token
        self._clear_cancellation(subscription)
        subscription.save(update_fields=[*self._REACTIVATION_FIELDS, "provider_subscription_id"])

    # What a reactivation writes (the rest of the row was claimed and is left alone)
    _REACTIVATION_FIELDS = (
        "status",
        "payment_token",
        "current_period_start",
        "current_period_end",
        "next_billing_date",
        "canceled_at",
        "cancellation_type",
        "cancellation_reason",
        "reactivation_deadline",
        "scheduled_plan_change",
        "metadata",
        "updated_at",
    )

    def _resume_paid_period(self, subscription, effective_token, now) -> None:
        """Reactivate a subscription inside the period it was canceled in, charging nothing."""

        def nothing_due(locked):
            if not self._nothing_due(locked, now):
                raise ValueError(
                    "Subscription cannot be reactivated. "
                    "It may not be canceled or the reactivation window has expired."
                )

        self._claim_reactivation(subscription, check=nothing_due)
        # The period is not restarted, so no time is added. Billing resumes when it was
        # due: at the end of the trial, or of the period.
        in_trial = bool(subscription.trial_end_date and subscription.trial_end_date > now)
        subscription.status = "trial" if in_trial else "active"
        subscription.payment_token = effective_token
        if subscription.next_billing_date is None:
            subscription.next_billing_date = subscription.current_period_end
        self._clear_cancellation(subscription)
        subscription.save(update_fields=list(self._REACTIVATION_FIELDS))

    def _keep_cycle_paid_after_cancellation(self, subscription) -> None:
        """Take up a renewal paid after the subscription was canceled, now it is reactivated.

        Its period is paid for and the customer has it back, so the refund flag is lifted
        and the cycle is fulfilled (its renewal order created) like any paid cycle.
        """
        with transaction.atomic():
            log = (
                BillingCycleLog.objects.select_for_update()
                .filter(
                    subscription=subscription,
                    cycle_number=subscription.billing_cycle_count,
                    status="successful",
                    order__isnull=True,
                )
                .first()
            )
            if log is None or "refund_due" not in (log.billing_breakdown or {}):
                return
            log.billing_breakdown = {
                name: value for name, value in log.billing_breakdown.items() if name != "refund_due"
            }
            log.save(update_fields=["billing_breakdown", "updated_at"])
        self.fulfil_paid_cycle(subscription, log)

    def _charge_for_reactivation(self, subscription, effective_token, now) -> BillingCycleLog:
        """Charge a new period for a canceled subscription whose period is over, and reactivate it.

        Returns the successful BillingCycleLog. If the charge does not succeed, the
        subscription is put back as it was, still canceled, and ValueError is raised. A
        failed charge stays on record for its cycle, so the customer subscribes again
        rather than retrying.

        Deliberately not one transaction: once the card is charged, the billing log and
        renewal order recording it must stay, whatever happens after.
        """
        if subscription.product is None:
            raise ValueError(
                _(
                    "The product of this subscription is no longer available, so it cannot "
                    "be reactivated."
                )
            )

        def no_failed_cycle(locked):
            charged = locked.billing_logs.filter(cycle_number=locked.billing_cycle_count + 1)
            if charged.filter(status__in=["processing", "retrying"]).exists():
                # A charge for this cycle has no outcome yet: it may still go through
                raise ValueError(str(self.UNCONFIRMED_PAYMENT_REASON))
            if charged.exists():
                # A charge for this cycle already failed: before it was canceled, or on an
                # earlier try to reactivate it. The engine bills each cycle once.
                raise ValueError(
                    _(
                        "An earlier payment for this subscription did not go through, so it "
                        "cannot be reactivated. Please subscribe again."
                    )
                )

        # The new period starts now, so the engine charges it now
        before = self._claim_reactivation(
            subscription,
            check=no_failed_cycle,
            payment_token=effective_token,
            current_period_end=now,
            next_billing_date=now,
        )
        cycle_number = before.billing_cycle_count + 1

        subscription.refresh_from_db()
        try:
            billing_log = self.process_billing_cycle(subscription, reactivate=True)
        except Exception:
            # Raised before any charge: process_billing_cycle catches what follows one
            logger.exception(
                f"Billing the reactivation of subscription {subscription.subscription_id} failed"
            )
            billing_log = None
        if (
            billing_log is not None
            and billing_log.cycle_number == cycle_number
            and billing_log.status == "successful"
        ):
            # Paid: settle_paid_cycle made it active, lifted the cancellation and
            # started the period now, in one transaction with the payment
            return billing_log

        if (
            billing_log is not None
            and billing_log.cycle_number == cycle_number
            and billing_log.status == "processing"
        ):
            # Charged but not recorded, or no outcome yet (pending, no answer): the money
            # may have been taken. Kept claimed (canceled, no reactivation window), so it
            # is not charged again, with a note, until confirmed under the same key.
            with transaction.atomic():
                locked = self._locked(subscription)
                locked.metadata = {
                    **(locked.metadata or {}),
                    "reactivation_unconfirmed": {
                        "cycle_number": cycle_number,
                        "billing_log_id": str(billing_log.pk),
                        "at": timezone.now().isoformat(),
                    },
                }
                locked.save(update_fields=["metadata", "updated_at"])
            subscription.refresh_from_db()
            logger.critical(
                f"Reactivation of subscription {subscription.subscription_id}: the charge "
                f"for cycle {cycle_number} is not confirmed; left canceled and claimed until "
                f"it is"
            )
            # Asked again later under the same key, which settles it (or staff do)
            self.schedule_confirmation(billing_log)
            raise ValueError(str(self.UNCONFIRMED_PAYMENT_REASON))

        # Not paid: back as it was
        self._release_reactivation(
            subscription,
            reactivation_deadline=before.reactivation_deadline,
            payment_token=before.payment_token,
            current_period_start=before.current_period_start,
            current_period_end=before.current_period_end,
            next_billing_date=before.next_billing_date,
        )
        logger.warning(
            f"Reactivation of subscription {subscription.subscription_id} refused: the "
            f"charge for a new period did not succeed"
        )
        raise ValueError(
            _(
                "A new period could not be charged, so the subscription was not "
                "reactivated. Please subscribe again."
            )
        )

    @transaction.atomic
    def update_payment_method(
        self, subscription: CustomerSubscription, payment_token: PaymentToken
    ) -> CustomerSubscription:
        """
        Update subscription payment method.

        Args:
            subscription: CustomerSubscription instance
            payment_token: New PaymentToken instance

        Returns:
            CustomerSubscription: Updated subscription
        """
        locked = self._locked(subscription)
        # Validate payment token
        if payment_token.user_id != locked.user_id:
            raise ValueError("Payment token does not belong to subscription owner")

        if payment_token.provider_account_id != locked.payment_provider_account_id:
            raise ValueError("Payment token is for a different provider account")

        # Update at provider (if native)
        if locked.provider_mode == "native" and locked.provider_subscription_id:
            self.provider.update_subscription(
                subscription_id=locked.provider_subscription_id,
                payment_token_id=payment_token.gateway_token_id,
            )

        # Update subscription
        locked.payment_token = payment_token
        locked.save(update_fields=["payment_token", "updated_at"])
        subscription.refresh_from_db()

        logger.info(f"Updated payment method for subscription {subscription.subscription_id}")

        return subscription

    # ===========================
    # Plan Changes & Proration
    # ===========================

    @staticmethod
    def _calculate_proration(
        subscription: CustomerSubscription,
        new_plan: SubscriptionPlan,
        new_tier,
    ) -> dict:
        """
        Calculate proration for a plan change.

        Returns:
            dict: {
                'days_remaining': int,
                'total_days': int,
                'old_price': Money,
                'new_price': Money,
                'proration_amount': Money,  # positive=charge, negative=credit
                'change_type': 'upgrade' | 'downgrade',
            }
        """
        from djmoney.money import Money

        now = timezone.now()
        period_start = subscription.current_period_start
        period_end = subscription.current_period_end
        quantity = Decimal(subscription.quantity or 1)

        total_days = max((period_end - period_start).days, 1)
        days_remaining = max((period_end - now).days, 0)
        # Each tier's price is for its own billing period: a day of it costs its price
        # over that period's length (the current period's, when both tiers bill alike)
        old_tier = subscription.pricing_tier
        if (new_tier.billing_cycle, new_tier.billing_interval) == (
            old_tier.billing_cycle,
            old_tier.billing_interval,
        ):
            new_period_days = total_days
        else:
            new_period_days = max(
                (
                    SubscriptionManager._calculate_next_billing_date(period_start, new_tier)
                    - period_start
                ).days,
                1,
            )

        old_unit = subscription.pricing_tier.calculate_price(
            subscription.product, subscription.variant
        )
        new_unit = new_tier.calculate_price(subscription.product, subscription.variant)
        # The whole subscription, every seat, as renewals charge it
        old_price = Money(old_unit.amount * quantity, old_unit.currency)
        new_price = Money(new_unit.amount * quantity, new_unit.currency)

        old_daily_rate = old_price.amount / Decimal(str(total_days))
        new_daily_rate = new_price.amount / Decimal(str(new_period_days))

        proration_raw = (new_daily_rate - old_daily_rate) * Decimal(str(days_remaining))
        change_type = "upgrade" if new_daily_rate > old_daily_rate else "downgrade"

        return {
            "days_remaining": days_remaining,
            "total_days": total_days,
            "old_price": old_price,
            "new_price": new_price,
            "proration_amount": Money(proration_raw.quantize(Decimal("0.01")), old_price.currency),
            "change_type": change_type,
        }

    def change_plan(
        self,
        subscription: CustomerSubscription,
        new_plan: SubscriptionPlan,
        new_tier,
        mode: str = "auto",
        unlisted_ok: bool = False,
    ) -> CustomerSubscription:
        """
        Change subscription plan (upgrade or downgrade).

        A proration charge that doesn't go through raises ValueError after its attempt
        is recorded (see _apply_immediate_plan_change).
        """
        caller, not_charged = self._change_plan(subscription, new_plan, new_tier, mode, unlisted_ok)
        if not_charged is not None:
            raise not_charged
        return caller

    @transaction.atomic
    def _change_plan(
        self,
        subscription: CustomerSubscription,
        new_plan: SubscriptionPlan,
        new_tier,
        mode: str = "auto",
        unlisted_ok: bool = False,
    ):
        """
        Change subscription plan (upgrade or downgrade), in one transaction.

        Returns ``(subscription, None)``, or ``(subscription, ProrationNotCharged)`` when
        the proration charge didn't go through: its attempt record is then committed
        with this transaction, and the caller raises it.

        Args:
            subscription: CustomerSubscription instance
            new_plan: Target SubscriptionPlan
            new_tier: Target PlanPricingTier
            mode: 'immediate', 'at_renewal', or 'auto' (uses plan config)
            unlisted_ok: Allow a plan that isn't public (staff who manage payments)

        Returns:
            CustomerSubscription: Updated subscription
        """
        # Locked for the whole change: a second submit waits, then finds the plan
        # already changed; billing can't save over it meanwhile
        caller, subscription = subscription, self._locked(subscription)
        if subscription.status not in ("active", "trial"):
            raise ValueError("Can only change plan for active or trial subscriptions")

        if new_plan == subscription.plan and new_tier == subscription.pricing_tier:
            raise ValueError("New plan/tier is the same as current")

        if not new_plan.is_active:
            raise ValueError("Target plan is not active")

        if not new_tier.is_active:
            raise ValueError("Target pricing tier is not active")

        if new_tier.plan != new_plan:
            raise ValueError("Pricing tier does not belong to the specified plan")

        # Renewals are priced from the subscription's product, so the new plan must be
        # one that product is sold with, public unless allowed, with an active tier, for
        # a variant still sold. Raises PlanNotOffered (a ValueError).
        from .offers import ensure_plan_offered

        ensure_plan_offered(
            subscription.product,
            new_plan,
            tier=new_tier,
            tier_required=True,
            variant=subscription.variant,
            unlisted_ok=unlisted_ok,
        )

        proration = self._calculate_proration(subscription, new_plan, new_tier)
        change_type = proration["change_type"]

        requested = mode
        if mode == "auto":
            if change_type == "upgrade":
                mode = new_plan.upgrade_behavior
            else:
                mode = subscription.plan.downgrade_behavior

        native = subscription.provider_mode == "native"
        if native and mode == "at_renewal":
            # Spwig can't schedule a change with the provider, and the provider bills
            # by its own plan: a change kept here alone would never be billed
            if requested == "at_renewal":
                raise ValueError(
                    _("This subscription's plan can only be changed right away, not at renewal.")
                )
            mode = "immediate"

        # A tier billed over another period (monthly to yearly) can't be prorated into the
        # current period: it starts with the next one
        other_period = (new_tier.billing_cycle, new_tier.billing_interval) != (
            subscription.pricing_tier.billing_cycle,
            subscription.pricing_tier.billing_interval,
        )
        if not native and other_period and mode != "at_renewal":
            if requested == "immediate":
                raise ValueError(
                    _(
                        "A plan billed over a different period can only start at renewal. "
                        "Choose a change at renewal."
                    )
                )
            mode = "at_renewal"

        # A renewal that is due, or being charged, is priced at the current plan. A change
        # now would be free (the period is over, nothing to prorate) and the next period
        # would start on the new plan at the old price. It waits for the renewal after.
        if not native and mode != "at_renewal" and self._renewal_in_flight(subscription):
            if requested == "immediate":
                raise ValueError(
                    _(
                        "Your renewal is being charged. Please change your plan once it has "
                        "gone through, or choose a change at renewal."
                    )
                )
            mode = "at_renewal"

        # A trial is not prorated (nothing is charged for an upgrade during it), so an
        # upgrade that took effect now would hand over the dearer plan before it is paid
        # for. It starts at renewal instead, which charges the new price. The provider
        # prorates native subscriptions itself.
        if (
            mode != "at_renewal"
            and change_type == "upgrade"
            and subscription.status == "trial"
            and subscription.provider_mode != "native"
        ):
            mode = "at_renewal"

        # An upgrade charge with no outcome yet may have been taken: until it is confirmed,
        # the only immediate change is that one again (repeated under its key). Another
        # would charge under a new key, losing track of the first.
        pending = (subscription.metadata or {}).get("proration_attempt") or {}
        if (
            mode != "at_renewal"
            and pending.get("outcome") == "unknown"
            and pending.get("target") != str(new_tier.tier_id)
        ):
            raise ValueError(str(self.UNCONFIRMED_PAYMENT_REASON))

        old_plan = subscription.plan
        old_tier = subscription.pricing_tier

        not_charged = None
        if mode == "at_renewal":
            self._schedule_plan_change(
                subscription, new_plan, new_tier, proration, change_type, unlisted_ok
            )
        else:
            try:
                self._apply_immediate_plan_change(
                    subscription, old_plan, old_tier, new_plan, new_tier, proration, change_type
                )
            except ProrationNotCharged as e:
                not_charged = e  # its attempt record is kept: this transaction commits
        caller.refresh_from_db()
        return caller, not_charged

    @staticmethod
    def _renewal_in_flight(subscription: CustomerSubscription) -> bool:
        """Whether a renewal is due, or its cycle has a log that isn't paid yet."""
        if subscription.next_billing_date and subscription.next_billing_date <= timezone.now():
            return True
        return (
            subscription.billing_logs.filter(cycle_number=subscription.billing_cycle_count + 1)
            .exclude(status="successful")
            .exists()
        )

    def _schedule_plan_change(
        self, subscription, new_plan, new_tier, proration, change_type, unlisted_ok=False
    ):
        """Schedule plan change for next renewal."""
        subscription.scheduled_plan_change = {
            # Whether a plan the store doesn't show was allowed (staff): checked again
            # when the change is applied
            "unlisted_ok": bool(unlisted_ok),
            # This request's identity: a renewal priced for it, once paid, clears this
            # schedule and no newer one (scheduled_change_matches)
            "change_id": uuid.uuid4().hex,
            "new_plan_id": str(new_plan.plan_id),
            "new_tier_id": str(new_tier.tier_id),
            "change_type": change_type,
            "old_plan_id": str(subscription.plan.plan_id),
            "old_tier_id": str(subscription.pricing_tier.tier_id),
            "old_plan_name": subscription.plan.name,
            "new_plan_name": new_plan.name,
            "scheduled_at": timezone.now().isoformat(),
            "effective_date": (
                subscription.current_period_end.isoformat()
                if subscription.current_period_end
                else ""
            ),
        }
        subscription.save(update_fields=["scheduled_plan_change", "updated_at"])

        logger.info(
            f"Scheduled {change_type} for subscription {subscription.subscription_id} "
            f"from {subscription.plan.name} to {new_plan.name} at renewal"
        )

        # Emit event for email notification
        self._emit_plan_change_event(
            subscription,
            change_type,
            proration,
            new_plan,
            new_tier,
            scheduled=True,
        )

        return subscription

    @staticmethod
    def _proration_paid_this_period(subscription: CustomerSubscription, currency) -> Decimal:
        """What an upgrade paid in the current period charged, in ``currency`` (else 0)."""
        from django.utils.dateparse import parse_datetime

        charge = (subscription.metadata or {}).get("last_proration_charge") or {}
        charged_at = parse_datetime(charge.get("charged_at") or "")
        started = subscription.current_period_start
        if (
            charged_at is None
            or (started is not None and charged_at < started)
            or charge.get("currency") != str(currency)
        ):
            return Decimal("0.00")
        try:
            return max(Decimal(str(charge.get("amount"))), Decimal("0.00"))
        except ArithmeticError:
            return Decimal("0.00")

    @staticmethod
    def _paid_for_current_period(subscription: CustomerSubscription):
        """What was actually paid for the current period (Money), if known: its paid
        billing cycle, or before any, the order that started the subscription."""
        log = subscription.billing_logs.filter(
            cycle_number=subscription.billing_cycle_count, status="successful"
        ).first()
        if log is not None:
            return log.total_amount
        order = subscription.originating_order
        if order is not None and getattr(order, "amount_paid", None) is not None:
            return order.amount_paid
        return None

    def _apply_immediate_plan_change(
        self, subscription, old_plan, old_tier, new_plan, new_tier, proration, change_type
    ):
        """Apply plan change immediately with proration handling."""
        from djmoney.money import Money

        if subscription.provider_mode == "native" and subscription.provider_subscription_id:
            # Native provider path (e.g., Stripe) — provider handles proration
            # provider_key lives in the component manifest (defaults to the slug);
            # ComponentRegistry has no such column, so resolve via the slug.
            provider_key = (
                getattr(self.provider_account.component, "provider_key", None)
                or self.provider_account.component.slug
            )
            new_provider_plan_id = new_plan.get_provider_plan_id(provider_key)
            if not new_provider_plan_id:
                raise ValueError(
                    f"Plan '{new_plan.name}' not configured for provider '{provider_key}'"
                )

            self.provider.update_subscription(
                subscription_id=subscription.provider_subscription_id,
                plan_id=new_provider_plan_id,
                proration_behavior="create_prorations",
            )
        else:
            # Fallback provider path — we handle proration
            is_trial = subscription.status == "trial"

            if (
                not is_trial
                and change_type == "upgrade"
                and proration["proration_amount"].amount > 0
            ):
                # Charge proration difference immediately. The idempotency key repeats an
                # attempt whose outcome is unknown (so a charge that went through is not
                # taken twice), and is new after a refusal (or the provider would replay
                # its stored decline): the row's updated_at moves when a refusal is
                # recorded. A resubmit after a crash, with nothing recorded, gets the
                # same key. The row is locked, so a double submit waits, then finds the
                # plan changed.
                target = str(new_tier.tier_id)
                previous = (subscription.metadata or {}).get("proration_attempt") or {}
                sent_at = None
                if previous.get("target") == target and previous.get("outcome") == "unknown":
                    from django.utils.dateparse import parse_datetime

                    # The same attempt again: exactly what it sent (the proration falls day
                    # by day), to the same card, while the provider still keeps its key.
                    # Otherwise it is not this attempt: refused, for the store to look at.
                    sent_at = previous.get("at")
                    first_sent = parse_datetime(sent_at) if sent_at else None
                    sent = previous.get("sent") or {}
                    if (
                        first_sent is None
                        or previous.get("left_for_staff")
                        or timezone.now() - first_sent >= self.repeat_limit()
                        or not sent
                        or not self.same_card(subscription, sent)
                    ):
                        raise ValueError(
                            _(
                                "A previous payment for this change could not be confirmed. "
                                "Please contact the store."
                            )
                        )
                    key = previous["key"]
                else:
                    key = (
                        f"{subscription.subscription_id}:proration:{target}:"
                        f"{subscription.updated_at.isoformat()}"
                    )
                    sent = self.charge_params(subscription, proration["proration_amount"])
                # Sent again word for word: a provider refuses a repeat of its key with
                # other parameters
                description = previous.get("description") if sent_at else None
                description = description or (
                    f"Plan upgrade proration: {old_plan.name} -> {new_plan.name}"
                )
                try:
                    charge_result = self.provider.charge_payment_token(
                        token_id=sent["token"],
                        amount=Decimal(sent["amount"]),
                        currency=sent["currency"],
                        description=description,
                        metadata={
                            "subscription_id": str(subscription.subscription_id),
                            "proration": True,
                            "change_type": change_type,
                            "idempotency_key": key,
                            "customer_id": sent["customer"],
                        },
                    )
                except Exception as e:  # no answer: the outcome is unknown
                    logger.exception("Proration charge raised")
                    charge_result = {"status": "failed", "error_code": "exception", "error": str(e)}

                if charge_result["status"] != "succeeded":
                    definitive = self.charge_failed_definitively(charge_result)
                    attempt_record = {
                        "target": target,
                        "key": key,
                        "outcome": "declined" if definitive else "unknown",
                        "at": sent_at or timezone.now().isoformat(),
                        # What it sent, to repeat exactly (amount, currency, card, customer)
                        "sent": sent,
                        "description": description,
                        # The change it pays for, applied if it turns out paid
                        "from_tier": str(old_tier.tier_id),
                        "new_price": str(proration["new_price"]),
                        "old_plan_name": old_plan.name,
                    }
                    countdown = None
                    if not definitive:
                        # Asked again under the same key while the provider keeps it, or
                        # left for staff at once (a provider that keeps no key)
                        countdown = self._attempt_countdown(
                            attempt_record["at"], self.UNSETTLED_AFTER.total_seconds()
                        )
                        if countdown is None:
                            attempt_record["left_for_staff"] = {
                                "reason": "too_late",
                                "at": timezone.now().isoformat(),
                            }
                    subscription.metadata = {
                        **(subscription.metadata or {}),
                        "proration_attempt": attempt_record,
                    }
                    subscription.save(update_fields=["metadata", "updated_at"])
                    if definitive:
                        logger.info(
                            f"Proration charge for {subscription.subscription_id} refused: "
                            f"{charge_result.get('error_message', '')}"
                        )
                        raise ProrationNotCharged(self.customer_failure_reason(charge_result))
                    if countdown is not None:
                        self._schedule_proration_confirmation(subscription, countdown)
                    raise ProrationNotCharged(str(self.UNCONFIRMED_PAYMENT_REASON))

                # Paid: the attempt is over
                subscription.metadata = {
                    name: value
                    for name, value in (subscription.metadata or {}).items()
                    if name != "proration_attempt"
                }

                # Store proration charge in metadata for audit trail: what was charged
                subscription.metadata["last_proration_charge"] = {
                    "amount": sent["amount"],
                    "currency": sent["currency"],
                    "transaction_id": charge_result.get("transaction_id", ""),
                    "old_plan": old_plan.name,
                    "new_plan": new_plan.name,
                    "charged_at": timezone.now().isoformat(),
                }

            elif (
                not is_trial
                and change_type == "downgrade"
                and proration["proration_amount"].amount < 0
            ):
                # Store credit for next billing: the unused days of the current period,
                # at most what was actually paid for them (a period paid with a 100%
                # voucher earns no credit)
                currency = proration["proration_amount"].currency
                credit_amount = abs(proration["proration_amount"].amount)
                paid = self._paid_for_current_period(subscription)
                if paid is not None and str(paid.currency) == str(currency):
                    total_days = Decimal(str(proration["total_days"] or 0))
                    if total_days > 0:
                        paid_share = (
                            paid.amount * Decimal(str(proration["days_remaining"])) / total_days
                        ).quantize(Decimal("0.01"))
                        # An upgrade paid for in this period is paid for the days left too
                        paid_share += self._proration_paid_this_period(subscription, currency)
                        credit_amount = min(credit_amount, max(paid_share, Decimal("0.00")))
                subscription.proration_credit = Money(credit_amount, currency)
                # The credit the customer is told about is the one given
                proration = {**proration, "proration_amount": Money(-credit_amount, currency)}

        # Update subscription record
        subscription.plan = new_plan
        subscription.pricing_tier = new_tier
        subscription.scheduled_plan_change = {}
        subscription.save(
            update_fields=[
                "plan",
                "pricing_tier",
                "scheduled_plan_change",
                "metadata",
                "proration_credit",
                "proration_credit_currency",
                "updated_at",
            ]
        )

        logger.info(
            f"Applied immediate {change_type} for subscription "
            f"{subscription.subscription_id}: {old_plan.name} -> {new_plan.name}"
        )

        # Emit event for email notification
        self._emit_plan_change_event(
            subscription,
            change_type,
            proration,
            new_plan,
            new_tier,
            scheduled=False,
            old_plan=old_plan,
        )

        return subscription

    def _renewal_plan_change(self, subscription: CustomerSubscription):
        """The plan change scheduled for the next renewal, or None.

        Returns ``{"plan", "tier", "change_type"}``. A change whose plan or tier is gone
        or no longer active, or that is no longer on offer with the product (checked as
        the cart and change_plan check it), is dropped (saved), and None is returned.
        """
        from django.core.exceptions import ValidationError

        from .models import PlanPricingTier

        change = subscription.scheduled_plan_change or {}
        if not change.get("new_plan_id"):
            return None
        try:
            new_plan = SubscriptionPlan.objects.filter(plan_id=change["new_plan_id"]).first()
            new_tier = PlanPricingTier.objects.filter(tier_id=change.get("new_tier_id")).first()
        except (ValidationError, ValueError):
            new_plan = new_tier = None
        reason = None
        if new_plan is None or new_tier is None or new_tier.plan_id != new_plan.pk:
            reason = "plan or tier not found"
        elif not new_plan.is_active or not new_tier.is_active:
            reason = "plan or tier no longer active"
        else:
            # Still on offer with the product, as when it was scheduled. A change
            # scheduled through the old API may never have been.
            from .offers import PlanNotOffered, ensure_plan_offered

            try:
                ensure_plan_offered(
                    subscription.product,
                    new_plan,
                    tier=new_tier,
                    unlisted_ok=bool(change.get("unlisted_ok")),
                )
            except PlanNotOffered as e:
                reason = f"not on offer with the product ({e.message})"
        if reason:
            logger.warning(
                f"Dropping the scheduled plan change of {subscription.subscription_id}: {reason}"
            )
            subscription.scheduled_plan_change = {}
            subscription.save(update_fields=["scheduled_plan_change", "updated_at"])
            return None
        return {
            "plan": new_plan,
            "tier": new_tier,
            "change_type": change.get("change_type", "upgrade"),
            "change_id": change.get("change_id"),
        }

    def _emit_renewal_plan_change(self, subscription, old_plan, change_type, credit=None):
        """Tell the customer their plan changed at renewal (PLAN_UPGRADED/DOWNGRADED)."""
        from .events import SubscriptionEventType
        from .tasks import _emit_fallback_event

        new_plan = subscription.plan
        extra_data = {
            "old_plan_name": old_plan.name,
            "new_plan_name": new_plan.name,
            "old_plan_id": str(old_plan.plan_id),
            "new_plan_id": str(new_plan.plan_id),
            "change_type": change_type,
            "applied_at_renewal": True,
        }
        if credit is not None:
            extra_data["credit_amount"] = str(credit)
        _emit_fallback_event(
            subscription,
            SubscriptionEventType.PLAN_UPGRADED
            if change_type == "upgrade"
            else SubscriptionEventType.PLAN_DOWNGRADED,
            extra_data=extra_data,
        )
        logger.info(
            f"Applied scheduled plan change for {subscription.subscription_id}: "
            f"{old_plan.name} -> {new_plan.name}"
        )

    def drop_legacy_scheduled_change(self, subscription: CustomerSubscription) -> bool:
        """Drop a plan change scheduled before 1.9.2 on a provider-billed subscription.

        Applying it here would change the plan in Spwig only: the provider would go on
        billing the old plan (an upgrade given away, or a downgrade's benefits taken while
        the dearer plan is still charged). Since 1.9.2 such changes can't be scheduled at
        all. The change is noted on the subscription (metadata
        dropped_scheduled_change) for staff to make with the provider if wanted.
        """
        with transaction.atomic():
            locked = self._locked(subscription)
            change = locked.scheduled_plan_change or {}
            if not change:
                return False
            locked.metadata = {
                **(locked.metadata or {}),
                "dropped_scheduled_change": {
                    **change,
                    "dropped_at": timezone.now().isoformat(),
                    "reason": "provider_billed",
                },
            }
            locked.scheduled_plan_change = {}
            locked.save(update_fields=["metadata", "scheduled_plan_change", "updated_at"])
        subscription.refresh_from_db()
        logger.warning(
            f"Dropped the plan change scheduled for provider-billed subscription "
            f"{subscription.subscription_id}: it would not be billed by the provider"
        )
        return True

    def switch_to_cycle_plan(self, subscription: CustomerSubscription, billing_log):
        """Move a subscription onto the plan its paid billing cycle was priced at.

        Call when a cycle is first marked paid (the engine, retry or dunning), before
        working out the next period: the cycle's billing log records the plan change
        it was priced with. Changes the subscription in memory; the caller saves it.
        Returns ``(old_plan, change_type)`` when it switched, else None.
        """
        from .models import PlanPricingTier

        change = (billing_log.billing_breakdown or {}).get("plan_change")
        if not change:
            return None
        new_plan = SubscriptionPlan.objects.filter(plan_id=change["new_plan_id"]).first()
        new_tier = PlanPricingTier.objects.filter(tier_id=change["new_tier_id"]).first()
        if new_plan is None or new_tier is None:
            logger.error(
                f"Cycle {billing_log.cycle_number} of subscription "
                f"{subscription.subscription_id} was paid at a plan that no longer exists; "
                f"left on its plan"
            )
            return None
        # Only the change this cycle was priced for: a newer request (another tier of the
        # same plan, say) stays scheduled for the renewal after
        if self.scheduled_change_matches(subscription.scheduled_plan_change or {}, change):
            subscription.scheduled_plan_change = {}
        if subscription.plan_id == new_plan.pk and subscription.pricing_tier_id == new_tier.pk:
            return None
        old_plan = subscription.plan
        subscription.plan = new_plan
        subscription.pricing_tier = new_tier
        return old_plan, change.get("change_type", "upgrade")

    def _emit_plan_change_event(
        self,
        subscription,
        change_type,
        proration,
        new_plan,
        new_tier,
        scheduled=False,
        old_plan=None,
    ):
        """Emit a PLAN_UPGRADED or PLAN_DOWNGRADED event."""
        from .event_processor import SubscriptionEventProcessor
        from .events import SubscriptionEvent, SubscriptionEventType

        event_type = (
            SubscriptionEventType.PLAN_UPGRADED
            if change_type == "upgrade"
            else SubscriptionEventType.PLAN_DOWNGRADED
        )

        event_data = {
            "internal_subscription_id": str(subscription.subscription_id),
            "old_plan_name": (
                old_plan.name
                if old_plan
                else subscription.scheduled_plan_change.get("old_plan_name", "")
            ),
            "new_plan_name": new_plan.name,
            "change_type": change_type,
            "new_price": str(proration["new_price"]),
            "billing_period": new_tier.get_billing_display(),
            "scheduled": scheduled,
        }

        if scheduled and subscription.current_period_end:
            event_data["effective_date"] = subscription.current_period_end.isoformat()

        if change_type == "upgrade" and proration["proration_amount"].amount > 0:
            event_data["prorated_charge"] = str(proration["proration_amount"])
        elif change_type == "downgrade" and proration["proration_amount"].amount < 0:
            event_data["credit_amount"] = str(abs(proration["proration_amount"].amount))

        try:
            event = SubscriptionEvent(
                event_type=event_type,
                event_id=SubscriptionEvent.generate_fallback_event_id(
                    str(subscription.subscription_id), event_type.value
                ),
                source="fallback",
                provider_subscription_id=subscription.provider_subscription_id or "",
                data=event_data,
            )
            SubscriptionEventProcessor.process_event(event)
        except Exception as e:
            logger.warning(
                f"Failed to emit plan change event for {subscription.subscription_id}: {e}"
            )

    # ===========================
    # Fallback Billing Engine
    # ===========================

    def charge_subscription_addon(self, subscription, currency):
        """
        Sum the per-cycle add-ons active on a subscription for one billing cycle.

        Returns the total (Money, in the cycle ``currency``) to fold into the
        cycle charge and record on ``BillingCycleLog.addons_amount``. Only
        ``per_cycle`` add-ons recur here; ``one_time`` add-ons are a
        subscription-start charge, not a recurring one. An add-on priced in a
        different currency than the cycle is skipped and logged rather than
        silently mixed (a wallet holds one currency; a cycle charges one too).
        """
        from djmoney.money import Money

        total = Decimal("0.00")
        addons = subscription.active_addons.filter(is_active=True).select_related("addon")
        for active in addons:
            # A merchant deactivating the PlanAddon stops billing it for existing
            # subscribers too — deactivation should not silently keep charging.
            if not active.addon.is_active:
                continue
            if active.addon.billing_frequency != "per_cycle":
                continue
            if str(active.addon.price.currency) != str(currency):
                logger.warning(
                    "Add-on %s is priced in %s but subscription %s bills in %s; "
                    "skipping it this cycle rather than mixing currencies.",
                    active.addon_id,
                    active.addon.price.currency,
                    subscription.subscription_id,
                    currency,
                )
                continue
            total += active.calculate_cost()
        return Money(total, currency)

    def apply_subscription_discount(self, subscription, base_amount):
        """
        Compute the discount to apply to a cycle's base amount.

        Sums every active discount on the subscription against ``base_amount``,
        capping the running total so a cycle can never discount below zero, and
        returns ``(discount_amount: Money, applied_discounts: list)``. This is the
        pure calculation used to price the cycle and populate
        ``BillingCycleLog.discount_amount``; the returned discounts are *consumed*
        (remaining-cycle decrement / deactivation) only after the charge actually
        succeeds — see ``_consume_applied_discounts`` — so a skipped or failed
        cycle never burns a customer's remaining discount cycles.

        Currency note: ``SubscriptionDiscount.value`` has no currency (a bare
        Decimal). ``percentage`` is currency-neutral; ``fixed_amount`` /
        ``fixed_price_override`` are read in the cycle currency, so "$10 off"
        authored on a USD plan reads as "10 off" on a EUR cycle. It is capped at
        the base (never negative), so it can mis-price but not corrupt. TODO: add a
        currency to SubscriptionDiscount (or pin fixed-value discounts to the plan
        currency, skip-with-log like add-ons) to close this model gap.
        """
        from djmoney.money import Money

        now = timezone.now()
        base = base_amount.amount
        total = Decimal("0.00")
        applied = []
        for discount in subscription.discounts.filter(is_active=True).order_by("applied_at"):
            if discount.expires_at and discount.expires_at <= now:
                continue  # expired; priced as inactive (left for a cleanup pass)
            # Each discount is computed against the ORIGINAL base and the results
            # are summed (then capped below) — NOT compounded on the remaining
            # balance, which would silently under-apply stacked discounts (two 10%
            # would give 19 off a 100 cycle instead of 20).
            amount = Decimal(str(discount.calculate_discount_amount(base)))
            # Quantize to the minor unit BEFORE it can reach the gateway: a
            # percentage discount (e.g. 10% of 9.99) is otherwise sub-cent, and
            # the charged amount would not match the 2dp value the log stores.
            amount = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if amount <= 0:
                # A discount that reduces the charge by nothing this cycle (a 0%
                # coupon, or a tiny percentage that rounds to zero on a low-priced
                # plan) is NOT recorded as applied — so a limited once/repeating
                # discount is never burned for a cycle it gave no benefit on.
                continue
            total += amount
            applied.append(discount)
        # The summed discount can never take a cycle below zero.
        total = min(total, base)
        return Money(total, base_amount.currency), applied

    def consume_cycle_discounts(self, subscription, billing_log):
        """
        Burn one cycle of each discount that priced THIS cycle.

        Consumes exactly the discounts recorded on the log at pricing time
        (``billing_breakdown["applied_discount_ids"]``) — NOT the subscription's
        current active discounts. Tying it to the log's own record means a discount
        added or removed between a failed attempt and its recovery is never
        mis-consumed: the recovery charges the amount the log stored, and burns only
        the discounts that produced it. Call on whichever path first marks the cycle
        successfully charged (initial engine run, ``retry_billing_cycle``, or
        dunning); a cycle only becomes successful once, so each is burned exactly
        one cycle.
        """
        from .models import BillingCycleLog, SubscriptionDiscount

        if billing_log is None:
            return
        # Lock the log row and gate on a one-shot marker so two workers recovering
        # the SAME cycle (a scheduled retry racing the dunning sweep, or a
        # duplicated task) can never burn a repeating discount twice for one billed
        # cycle. The loser blocks on the lock, then sees the marker and skips.
        with transaction.atomic():
            log = BillingCycleLog.objects.select_for_update().get(pk=billing_log.pk)
            breakdown = log.billing_breakdown or {}
            if breakdown.get("discounts_consumed"):
                return
            ids = breakdown.get("applied_discount_ids") or []
            if ids:
                # Lock the discount rows too, so a different cycle's concurrent
                # recovery can't lost-update the same remaining_cycles counter.
                discounts = list(
                    SubscriptionDiscount.objects.select_for_update().filter(
                        id__in=ids, is_active=True
                    )
                )
                self._consume_applied_discounts(discounts)
            breakdown["discounts_consumed"] = True
            log.billing_breakdown = breakdown
            log.save(update_fields=["billing_breakdown"])
            billing_log.billing_breakdown = breakdown

    def _consume_applied_discounts(self, applied_discounts):
        """
        Burn one cycle of each applied discount — call ONLY after a cycle's charge
        succeeds. ``forever`` discounts are untouched; ``once``/``repeating`` ones
        decrement their remaining cycles (seeding a ``repeating`` counter from
        ``duration_months`` on first use) and deactivate when exhausted.
        """
        for discount in applied_discounts:
            if discount.duration_type == "forever":
                continue
            if discount.remaining_cycles is None:
                if discount.duration_type == "repeating" and discount.duration_months:
                    discount.remaining_cycles = max(0, discount.duration_months - 1)
                    discount.is_active = discount.remaining_cycles > 0
                else:  # "once", or a repeating discount with no configured length
                    discount.is_active = False
                discount.save(update_fields=["remaining_cycles", "is_active"])
            else:
                discount.remaining_cycles = max(0, discount.remaining_cycles - 1)
                discount.is_active = discount.remaining_cycles > 0
                discount.save(update_fields=["remaining_cycles", "is_active"])

    def _price_cycle(self, subscription: CustomerSubscription, pricing_tier) -> dict:
        """Price one billing cycle of a subscription at ``pricing_tier`` (charges nothing).

        Returns base_amount, addons_amount, discount_amount, applied_discounts,
        proration_adjustment, charge_amount and remaining_credit (None when no
        proration credit was used).
        """
        from djmoney.money import Money

        # Per-unit tier price × quantity. calculate_price returns the per-unit
        # price; the fallback engine must multiply by quantity or a multi-seat
        # subscription is under-charged (the checkout order already charges
        # unit × quantity, so renewals must match).
        quantity = subscription.quantity or 1
        unit_price = pricing_tier.calculate_price(subscription.product, subscription.variant)
        base_amount = Money(unit_price.amount * quantity, unit_price.currency)

        # Recurring add-ons and active discounts fold into the cycle price before
        # any downgrade proration credit. Discount computation is pure here — the
        # discounts are only *consumed* (remaining-cycle decrement) after the
        # charge succeeds, so a skipped/failed cycle never burns them.
        addons_amount = self.charge_subscription_addon(subscription, base_amount.currency)
        discount_amount, applied_discounts = self.apply_subscription_discount(
            subscription, base_amount
        )
        pre_proration_amount = Money(
            max(
                Decimal("0.00"),
                base_amount.amount + addons_amount.amount - discount_amount.amount,
            ),
            base_amount.currency,
        )

        # Apply proration credit from downgrade if available
        proration_adjustment = Money(Decimal("0.00"), base_amount.currency)
        charge_amount = pre_proration_amount
        remaining_credit = None

        if subscription.proration_credit and subscription.proration_credit.amount > 0:
            credit = subscription.proration_credit
            if credit.amount >= pre_proration_amount.amount:
                # Credit covers entire bill
                proration_adjustment = Money(-pre_proration_amount.amount, base_amount.currency)
                remaining_credit = Money(
                    credit.amount - pre_proration_amount.amount, credit.currency
                )
                charge_amount = Money(Decimal("0.00"), base_amount.currency)
            else:
                # Partial credit
                proration_adjustment = Money(-credit.amount, credit.currency)
                charge_amount = Money(
                    pre_proration_amount.amount - credit.amount, base_amount.currency
                )
                remaining_credit = Money(Decimal("0.00"), credit.currency)

        return {
            "base_amount": base_amount,
            "addons_amount": addons_amount,
            "discount_amount": discount_amount,
            "applied_discounts": applied_discounts,
            "proration_adjustment": proration_adjustment,
            "charge_amount": charge_amount,
            "remaining_credit": remaining_credit,
        }

    @staticmethod
    def _plan_change_record(subscription, plan_change) -> dict:
        """What a billing log keeps about the plan change its cycle is priced for."""
        return {
            "new_plan_id": str(plan_change["plan"].plan_id),
            "new_tier_id": str(plan_change["tier"].tier_id),
            "old_plan_id": str(subscription.plan.plan_id),
            "old_tier_id": str(subscription.pricing_tier.tier_id),
            "change_type": plan_change["change_type"],
            "change_id": plan_change.get("change_id"),
        }

    @staticmethod
    def scheduled_change_matches(scheduled: dict, recorded: dict) -> bool:
        """Whether a scheduled change is the one a cycle was priced for (not a newer one).

        By its change_id; for one scheduled before 1.9.2 (no id), by plan and tier.
        """
        if not scheduled or not recorded:
            return False
        if scheduled.get("change_id") or recorded.get("change_id"):
            return scheduled.get("change_id") == recorded.get("change_id")
        return scheduled.get("new_plan_id") == recorded.get("new_plan_id") and scheduled.get(
            "new_tier_id"
        ) == recorded.get("new_tier_id")

    def reprice_failed_cycle(self, subscription: CustomerSubscription, billing_log) -> bool:
        """Before a failed cycle is charged again, price it at the plan the subscription is on.

        A cycle priced for a scheduled plan change keeps its price only while that change
        still stands. If the customer cancelled it, or its plan or tier has gone or been
        deactivated, the cycle is re-priced at the current plan (or at a scheduled change
        that replaced it), so a retry never charges for a plan that will not be installed.
        Only after a definitive failure (declined and the like): then nothing was taken,
        so the amount may change, and the next attempt has a key of its own anyway
        (``next_charge_key``). After an attempt whose outcome is not known, the money
        may have been taken at the recorded price, so that attempt is repeated as it was,
        with its key and its amount. Returns True when it re-priced.
        """
        with transaction.atomic():
            log = BillingCycleLog.objects.select_for_update().get(pk=billing_log.pk)
            breakdown = dict(log.billing_breakdown or {})
            recorded = breakdown.get("plan_change")
            if not recorded or log.status == "successful":
                return False
            if (breakdown.get("last_attempt") or {}).get("outcome") != "declined":
                return False
            current = self._renewal_plan_change(subscription)  # drops a change that is gone
            if current and self.scheduled_change_matches(
                subscription.scheduled_plan_change or {}, recorded
            ):
                return False

            pricing_tier = current["tier"] if current else subscription.pricing_tier
            priced = self._price_cycle(subscription, pricing_tier)
            breakdown.pop("plan_change")
            if current:
                breakdown["plan_change"] = self._plan_change_record(subscription, current)
            breakdown["applied_discount_ids"] = [str(d.id) for d in priced["applied_discounts"]]
            breakdown["priced_tier_id"] = str(pricing_tier.tier_id)
            history = list(breakdown.get("repriced", []))
            history.append(
                {
                    "total_amount": str(log.total_amount.amount),
                    "currency": str(log.total_amount.currency),
                    "plan_change": recorded,
                    "at": timezone.now().isoformat(),
                }
            )
            breakdown["repriced"] = history
            log.base_amount = priced["base_amount"]
            log.addons_amount = priced["addons_amount"]
            log.discount_amount = priced["discount_amount"]
            log.proration_amount = priced["proration_adjustment"]
            log.total_amount = priced["charge_amount"]
            log.billing_breakdown = breakdown
            log.save()

        for field in (
            "base_amount",
            "addons_amount",
            "discount_amount",
            "proration_amount",
            "total_amount",
            "billing_breakdown",
        ):
            setattr(billing_log, field, getattr(log, field))
        logger.info(
            f"Re-priced cycle {log.cycle_number} of subscription "
            f"{subscription.subscription_id} at {pricing_tier.plan.name} before charging it "
            f"again: its scheduled plan change no longer stands"
        )
        return True

    def begin_recovery_attempt(
        self, subscription: CustomerSubscription, billing_log, *, retry: bool = False
    ):
        """Start charging a failed cycle again: re-priced if due, then marked in flight.

        Done under the subscription row's lock, the one cancelling a scheduled change
        takes: either the customer cancels first, and re-pricing sees it, or the attempt
        is in flight ("retrying") first, and cancelling the change it is priced for is
        refused until its outcome is known. ``retry`` counts it as a retry.

        Returns ``{"key", "number", "sent", "waive"}`` for the charge (``sent``: what to
        send, see charge_params; ``waive``: priced at nothing, settle without a charge), or
        ``{"skip": reason}`` when it must not be charged now: no longer failed, the
        subscription no longer past due or active, a cycle never priced (no product), or an
        unknown outcome too old to repeat under its key, or whose card has changed since
        (left for staff).
        """
        with transaction.atomic():
            # Everything below reads the locked row, never the caller's (stale) copy
            locked = self._locked(subscription)
            log = BillingCycleLog.objects.select_for_update().get(pk=billing_log.pk)
            if log.status != "failed":
                return {"skip": "not_failed"}
            # Canceled, paused or expired since: not charged
            if locked.status not in ("past_due", "active"):
                return {"skip": "not_billable"}
            # On a pairing marked for review (the old API, or the 1.9.1 plan change): held,
            # as at renewal, instead of recovering it at the cheap product's price
            if locked.needs_offer_review():
                self.hold_for_offer_review(locked)
                return {"skip": "held"}
            # A cycle that couldn't be priced (its product is gone) has no amount to charge
            # or waive: for staff
            breakdown = log.billing_breakdown or {}
            if locked.product is None or breakdown.get("unpriceable"):
                logger.critical(
                    f"Cycle {log.cycle_number} of subscription {locked.subscription_id} "
                    f"couldn't be priced (no product); left for staff"
                )
                self._mark_left_for_staff(log, "unpriced")
                self._set_review_deadline(locked)
                return {"skip": "unpriced"}
            # Recorded failed before 1.9.2, with no attempt on record. A known refusal was
            # attempt 1: the next is a new attempt. Anything else (an exception, no code)
            # may have taken the money, under a key of unknown age: never sent again, for
            # staff (as an unknown outcome with no time left).
            if not (log.billing_breakdown or {}).get("last_attempt"):
                base = f"{locked.subscription_id}:{log.cycle_number}"
                if str(log.error_code or "").lower() in DEFINITIVE_DECLINE_CODES:
                    self.record_charge_attempt(log, base, 1, "declined")
                else:
                    logger.critical(
                        f"Cycle {log.cycle_number} of subscription {locked.subscription_id} "
                        f"failed before 1.9.2 with no known refusal "
                        f"({log.error_code or 'no code'}); left for staff"
                    )
                    # An unknown attempt with no time left: never repeated, whoever asks
                    log.billing_breakdown = {
                        **(log.billing_breakdown or {}),
                        "last_attempt": {
                            "key": base,
                            "number": 1,
                            "outcome": "unknown",
                            "at": (
                                timezone.now() - self.MAX_REPEAT_AGE - timedelta(days=1)
                            ).isoformat(),
                        },
                    }
                    self._mark_left_for_staff(log, "too_late")
                    self._set_review_deadline(locked)
                    return {"skip": "too_late"}
            # Charged at the plan it will be on: a plan change the cycle was priced for
            # may have been cancelled, or its plan withdrawn, since the attempt failed
            self.reprice_failed_cycle(locked, log)
            if self.too_late_to_repeat(log):
                logger.critical(
                    f"Cycle {log.cycle_number} of subscription {locked.subscription_id}: "
                    f"the last charge's outcome is unknown and too old to repeat under its "
                    f"key; left for staff"
                )
                self._mark_left_for_staff(log, "too_late")
                self._set_review_deadline(locked)
                return {"skip": "too_late"}
            # A new attempt after a refusal; the same attempt again if its outcome is
            # unknown (next_charge_key), sending exactly what it sent, to the same card
            key, number = self.next_charge_key(locked, log)
            last = (log.billing_breakdown or {}).get("last_attempt") or {}
            if last.get("outcome") == "unknown" and last.get("key") == key:
                sent = last.get("sent") or self.charge_params(locked, log.total_amount)
                if not self.same_card(locked, sent):
                    logger.critical(
                        f"Cycle {log.cycle_number} of subscription "
                        f"{locked.subscription_id}: its charge's outcome is unknown and the "
                        f"card has changed since; left for staff, never charged to the new "
                        f"card"
                    )
                    self._mark_left_for_staff(log, "card_changed")
                    self._set_review_deadline(locked)
                    return {"skip": "card_changed"}
            else:
                sent = self.charge_params(locked, log.total_amount)
            # Waived only when it was priced, at nothing (a credit covers it). A zero
            # amount on a cycle never priced (older placeholders) is not a price: for staff.
            priced = bool((log.billing_breakdown or {}).get("priced_tier_id"))
            if Decimal(sent["amount"]) <= 0 and not priced:
                logger.critical(
                    f"Cycle {log.cycle_number} of subscription {locked.subscription_id} has "
                    f"no price on record; left for staff"
                )
                self._mark_left_for_staff(log, "unpriced")
                self._set_review_deadline(locked)
                return {"skip": "unpriced"}
            log.status = "retrying"
            if retry:
                log.retry_count += 1
            if Decimal(sent["amount"]) > 0:
                # In flight, recorded before it is sent (see process_billing_cycle)
                self.record_charge_attempt(log, key, number, "unknown", sent)
            log.save()
        subscription.refresh_from_db()
        billing_log.refresh_from_db()
        return {
            "key": key,
            "number": number,
            "sent": sent,
            "waive": Decimal(sent["amount"]) <= 0,
        }

    # How long a past-due subscription whose cycle is left for staff keeps access, when
    # its plan has no grace period of its own
    STAFF_REVIEW_DAYS = 7

    def _set_review_deadline(self, locked: CustomerSubscription) -> None:
        """Give a subscription whose cycle is left for staff an end to its access.

        Without a grace period end it would keep paid access with nothing to end it. It
        is past due (a renewal whose charge was never confirmed left it active), and the
        plan's grace period (or STAFF_REVIEW_DAYS) is set, so grace expiry cancels it if
        nobody settles the cycle first. A canceled or paused one is left as it is. Call
        with the row locked.
        """
        if locked.status not in ("active", "trial", "past_due"):
            return
        fields = []
        if locked.status != "past_due":
            locked.status = "past_due"
            fields.append("status")
        if locked.grace_period_end_date is None:
            days = locked.plan.grace_period_days or self.STAFF_REVIEW_DAYS
            locked.grace_period_end_date = timezone.now() + timedelta(days=days)
            fields.append("grace_period_end_date")
        if fields:
            locked.save(update_fields=[*fields, "updated_at"])

    def leave_for_staff(
        self, subscription: CustomerSubscription, billing_log=None, reason: str = ""
    ) -> None:
        """Leave a cycle for staff: its subscription gets a review deadline, and its log
        is marked (left_for_staff, with ``reason``), so it is listed under "Payment not
        confirmed" at once rather than once it has sat unchanged for UNSETTLED_AFTER.
        """
        with transaction.atomic():
            locked = self._locked(subscription)  # the subscription first, as everywhere
            if billing_log is not None:
                log = BillingCycleLog.objects.select_for_update().get(pk=billing_log.pk)
                self._mark_left_for_staff(log, reason)
            self._set_review_deadline(locked)
        subscription.refresh_from_db()
        if billing_log is not None:
            billing_log.refresh_from_db()

    @staticmethod
    def _mark_left_for_staff(log, reason: str) -> None:
        """Note on a (locked) billing log that it is left for staff, and why: no charge
        will be sent for it again. Staff see it under "Payment not confirmed" at once."""
        log.billing_breakdown = {
            **(log.billing_breakdown or {}),
            "left_for_staff": {"reason": reason, "at": timezone.now().isoformat()},
        }
        log.save(update_fields=["billing_breakdown", "updated_at"])

    @classmethod
    def customer_failure_reason(cls, charge_result) -> str:
        """What customers are told about a failed charge: plain, never the provider's text.

        Known decline codes get their own reason ("Your card was declined."); anything
        else the generic one.
        """
        code = str((charge_result or {}).get("error_code") or "").lower()
        reasons = {
            "insufficient_funds": _("Your card has insufficient funds."),
            "expired_card": _("Your card has expired."),
            "incorrect_cvc": _("Your card's security code is incorrect."),
            "invalid_cvc": _("Your card's security code is incorrect."),
            "incorrect_number": _("Your card details are incorrect."),
            "invalid_number": _("Your card details are incorrect."),
            "invalid_expiry_month": _("Your card details are incorrect."),
            "invalid_expiry_year": _("Your card details are incorrect."),
            "incorrect_zip": _("Your card details are incorrect."),
            "authentication_required": _(
                "Your bank asked to confirm this payment. Please update your payment method."
            ),
            "payment_intent_authentication_failure": _(
                "Your bank asked to confirm this payment. Please update your payment method."
            ),
            "card_not_supported": _("Your card can't be used for this payment."),
            "currency_not_supported": _("Your card can't be used for this payment."),
        }
        if code in reasons:
            return str(reasons[code])
        if code in DEFINITIVE_DECLINE_CODES:
            return str(_("Your card was declined."))
        return str(cls.FAILED_PAYMENT_REASON)

    @classmethod
    def note_failure(cls, billing_log, charge_result) -> None:
        """Note a failed charge on its log (in memory): a plain reason for the customer in
        error_message, the provider's own text for staff in billing_breakdown.error_detail.
        """
        billing_log.error_message = cls.customer_failure_reason(charge_result)
        billing_log.error_code = str((charge_result or {}).get("error_code") or "")
        detail = (charge_result or {}).get("error_message") or ""
        if detail:
            billing_log.billing_breakdown = {
                **(billing_log.billing_breakdown or {}),
                "error_detail": str(detail)[:500],
            }

    @staticmethod
    def charge_failed_definitively(charge_result) -> bool:
        """Whether the provider refused a charge (declined, insufficient funds and the like)."""
        if (charge_result or {}).get("status") != "failed":
            return False  # succeeded, or still pending: not a refusal
        if "definitive" in charge_result:  # the provider says so itself
            return bool(charge_result["definitive"])
        return str(charge_result.get("error_code") or "").lower() in DEFINITIVE_DECLINE_CODES

    @staticmethod
    def charge_params(subscription: CustomerSubscription, amount) -> dict:
        """What a charge of ``amount`` sends: kept with its attempt, to repeat it exactly."""
        token = subscription.payment_token
        return {
            "amount": str(amount.amount),
            "currency": str(amount.currency),
            "token": token.gateway_token_id,
            "customer": token.gateway_customer_id,
        }

    @staticmethod
    def same_card(subscription: CustomerSubscription, sent: dict) -> bool:
        """Whether the subscription still pays with the card an attempt was sent to."""
        token = subscription.payment_token
        return bool(token and token.is_active and token.gateway_token_id == sent.get("token"))

    @staticmethod
    def record_charge_attempt(
        billing_log, key: str, number: int, outcome: str, sent: dict | None = None
    ) -> None:
        """Note on a cycle's billing log the key its latest charge used and how it ended.

        ``outcome`` is "succeeded", "declined" (a definitive failure) or "unknown"; ``sent``
        what the charge sent (charge_params), so an unknown attempt is repeated exactly.
        Changes the log in memory; the caller saves it.
        """
        # When the key was first sent: the provider keeps it from then. Repeating the
        # same attempt keeps that time, and what it sent.
        previous = (billing_log.billing_breakdown or {}).get("last_attempt") or {}
        same = previous.get("key") == key
        attempt = {
            "key": key,
            "number": number,
            "outcome": outcome,
            "at": (previous.get("at") if same else None) or timezone.now().isoformat(),
        }
        sent = sent or (previous.get("sent") if same else None)
        if sent:
            attempt["sent"] = sent
        billing_log.billing_breakdown = {
            **(billing_log.billing_breakdown or {}),
            "last_attempt": attempt,
        }

    def too_late_to_repeat(self, billing_log) -> bool:
        """Whether the cycle's last attempt, outcome unknown, is too old to repeat safely
        (past repeat_limit, which a provider's own key window can shorten).

        Repeated under its key after the provider has dropped the key, a charge that
        went through would be taken twice. Such a cycle is left to staff.
        """
        deadline = self.repeat_deadline(billing_log)
        # At the deadline already counts: a provider that keeps no key (repeat_limit 0)
        # is never sent the same charge again
        return deadline is not None and timezone.now() >= deadline

    @staticmethod
    def next_charge_key(subscription: CustomerSubscription, billing_log) -> tuple[str, int]:
        """The idempotency key, and attempt number, for charging a failed cycle again.

        After a definitive failure the next charge is a new attempt with a key of its own
        (``<subscription>:<cycle>:attemptN``): reusing the key would only replay the stored
        decline. While the last outcome is not known, the same attempt is repeated with
        the same key, so a charge that went through is not taken twice.
        """
        base = f"{subscription.subscription_id}:{billing_log.cycle_number}"
        last = (billing_log.billing_breakdown or {}).get("last_attempt") or {}
        key, number = last.get("key") or base, last.get("number") or 1
        if last.get("outcome") == "declined":
            number += 1
            key = f"{base}:attempt{number}"
        return key, number

    def settle_paid_cycle(self, subscription: CustomerSubscription, billing_log, **options):
        """Record a billing cycle as paid and move its subscription on (_settle_paid_cycle).

        The provider's answer (``charge_result``, with its transaction id) is kept on the
        log first, whatever happens next. A cycle that can't be settled as charged
        (CycleHeldForReview: the subscription moved to another tier meanwhile) is left
        processing for staff, with that answer, and the exception raised.
        """
        import json

        charge_result = options.get("charge_result")
        if charge_result is not None:
            BillingCycleLog.objects.filter(pk=billing_log.pk).update(
                provider_response=json.loads(json.dumps(charge_result, default=str))
            )
        try:
            return self._settle_paid_cycle(subscription, billing_log, **options)
        except CycleHeldForReview:
            with transaction.atomic():
                log = BillingCycleLog.objects.select_for_update().get(pk=billing_log.pk)
                if log.status in ("processing", "retrying"):
                    log.status = "processing"
                    log.error_message = str(self.UNCONFIRMED_PAYMENT_REASON)
                    log.save(update_fields=["status", "error_message", "updated_at"])
            self.leave_for_staff(subscription, billing_log, "held_for_review")
            raise

    def _settle_paid_cycle(
        self,
        subscription: CustomerSubscription,
        billing_log,
        *,
        charge_result=None,
        attempt=None,
        billing_date=None,
        notes=None,
        reactivate=False,
    ):
        """Record a billing cycle as paid and move its subscription on, in one transaction.

        The one place a paid cycle is settled, whoever charged it (the engine, a retry,
        dunning): it marks the log successful, burns the discounts that priced the cycle,
        switches to the plan it was priced at, uses up the proration credit it took
        (``abs(log.proration_amount)``, never below 0) and starts the next period. Once
        that is committed, it creates the cycle's paid renewal order
        (``fulfil_paid_cycle``). The
        subscription row is locked and re-read, and only these fields are written, so a
        change saved meanwhile (a cancellation, a new card) is kept: a subscription
        canceled or paused meanwhile keeps that status.

        Args:
            charge_result: The provider's answer, kept on the log.
            attempt: ``(key, number)`` of the charge that paid it, recorded on the log.
            billing_date: When it was paid, if not when the log was made.
            notes: Extra entries for the log's billing_breakdown.
            reactivate: Also lift the cancellation (a reactivation paid for this cycle).

        Returns:
            None if the cycle was already settled; else ``{"switched": ...}``, the
            ``(old_plan, change_type)`` of a plan switch or None, for the caller's events.
        """
        import json

        from djmoney.money import Money

        now = timezone.now()
        with transaction.atomic():
            locked = CustomerSubscription.objects.select_for_update().get(pk=subscription.pk)
            log = BillingCycleLog.objects.select_for_update().get(pk=billing_log.pk)
            if locked.billing_cycle_count >= log.cycle_number:
                return None  # settled already: the row has moved past this cycle

            log.status = "successful"
            if charge_result is not None:
                log.provider_response = json.loads(json.dumps(charge_result, default=str))
            if notes:
                log.billing_breakdown = {**(log.billing_breakdown or {}), **notes}
            if attempt is not None:
                self.record_charge_attempt(log, attempt[0], attempt[1], "succeeded")
            if billing_date is not None:
                log.billing_date = billing_date
            log.save()

            # Burn one cycle of each discount that priced this charge, as recorded on
            # the log (so a recovery burns exactly those)
            self.consume_cycle_discounts(locked, log)

            # The plan the cycle was priced at, before the next period is worked out
            # from its tier
            switched = self.switch_to_cycle_plan(locked, log)
            # Never start a period on a tier other than the one this cycle was priced at
            # (a change slipped in while it was being charged): staff settle it
            priced_tier_id = (log.billing_breakdown or {}).get("priced_tier_id")
            if priced_tier_id and str(locked.pricing_tier.tier_id) != priced_tier_id:
                logger.critical(
                    f"Cycle {log.cycle_number} of subscription {locked.subscription_id} was "
                    f"priced at tier {priced_tier_id}, but the subscription is now on "
                    f"{locked.pricing_tier.tier_id}; held for staff"
                )
                raise CycleHeldForReview(
                    f"cycle {log.cycle_number} priced at another tier than the subscription's"
                )

            # The proration credit the cycle used
            used = abs(log.proration_amount.amount) if log.proration_amount else Decimal("0")
            if used and locked.proration_credit and locked.proration_credit.amount > 0:
                locked.proration_credit = Money(
                    max(Decimal("0.00"), locked.proration_credit.amount - used),
                    locked.proration_credit.currency,
                )

            locked.billing_cycle_count = log.cycle_number
            locked.last_billing_date = now
            locked.last_billing_status = "successful"
            locked.grace_period_end_date = None
            # The paid period starts where the last one ended, or where the trial ended
            # if that is later (a trial can run longer than one billing interval)
            start = locked.current_period_end or now
            if locked.trial_end_date and locked.trial_end_date > start:
                start = locked.trial_end_date
            end = self._calculate_next_billing_date(start, locked.pricing_tier)
            if end <= now:
                # Already over when paid for (dates left behind by a pause, a hold or a
                # lost update): it would be billed again at once, period after period.
                # One period, starting now.
                logger.critical(
                    f"Cycle {log.cycle_number} of subscription {locked.subscription_id} "
                    f"would start a period that ended {end.isoformat()}; it starts now"
                )
                start = now
                end = self._calculate_next_billing_date(now, locked.pricing_tier)
            locked.current_period_start = start
            locked.current_period_end = end
            locked.next_billing_date = end
            fields = [
                "billing_cycle_count",
                "last_billing_date",
                "last_billing_status",
                "grace_period_end_date",
                "current_period_start",
                "current_period_end",
                "next_billing_date",
                "plan",
                "pricing_tier",
                "scheduled_plan_change",
                "proration_credit",
                "proration_credit_currency",
                "status",
                "updated_at",
            ]
            if reactivate:
                locked.status = "active"
                self._clear_cancellation(locked)
                fields += [
                    "canceled_at",
                    "cancellation_type",
                    "cancellation_reason",
                    "reactivation_deadline",
                ]
            elif locked.status in ("active", "trial", "past_due"):
                locked.status = "active"
            else:
                logger.warning(
                    f"Subscription {locked.subscription_id} was {locked.status} while its "
                    f"cycle {log.cycle_number} was charged; the payment is recorded, the "
                    f"status kept"
                )
            refund_due = not reactivate and locked.status in ("canceled", "expired")
            if refund_due:
                # Paid after it ended (its charge confirmed after the cancellation or
                # expiry): the money is not kept silently. Not fulfilled, and flagged for
                # staff to refund (or reactivate it).
                log.billing_breakdown = {
                    **(log.billing_breakdown or {}),
                    "refund_due": {"reason": f"paid_after_{locked.status}", "at": now.isoformat()},
                }
                log.save(update_fields=["billing_breakdown", "updated_at"])
            locked.save(update_fields=fields)

        # Bring the caller's copies up to date
        subscription.refresh_from_db()
        billing_log.refresh_from_db()
        if refund_due:
            self._note_refund_due(subscription, billing_log)
        else:
            # Every paid cycle is fulfilled, whoever charged it
            self.fulfil_paid_cycle(subscription, billing_log)
        return {"switched": switched}

    def _note_refund_due(self, subscription: CustomerSubscription, billing_log) -> None:
        """Tell staff, on the order that started the subscription, about a cycle paid
        after it ended: listed under "Paid after it ended (refund due)" as well."""
        logger.critical(
            f"Cycle {billing_log.cycle_number} of subscription {subscription.subscription_id} "
            f"was paid after it was {subscription.status}; refund due"
        )
        order = subscription.originating_order
        if order is None:
            return
        try:
            from orders.models import OrderNote

            OrderNote.objects.create(
                order=order,
                note=_(
                    "A subscription renewal payment of %(amount)s (cycle %(cycle)s) was "
                    "taken after the subscription was %(status)s. It has not been "
                    "fulfilled: refund it, or reactivate the subscription."
                )
                % {
                    "amount": billing_log.total_amount,
                    "cycle": billing_log.cycle_number,
                    "status": subscription.get_status_display().lower(),
                },
                is_customer_note=False,
            )
        except Exception:
            logger.exception(f"Could not note the refund due on order {order.pk}")

    def fulfil_paid_cycle(self, subscription: CustomerSubscription, billing_log) -> None:
        """Create the paid renewal order of a settled billing cycle, once per cycle.

        Stock and shipping (physical) and licence or download grants (digital) run off a
        paid order, so a cycle without one delivers nothing. Called after the cycle is
        settled and committed, whichever path charged it (the engine, a retry, dunning,
        a reactivation). The log row is locked and its order checked, so a cycle gets
        one order even if two paths get here. A failure here never undoes the payment:
        it is logged for manual fulfilment.
        """
        try:
            with transaction.atomic():
                log = BillingCycleLog.objects.select_for_update().get(pk=billing_log.pk)
                if log.status == "successful" and log.order_id is None:
                    self._create_renewal_order(subscription, log)
        except Exception:
            logger.exception(
                f"Renewal order creation failed for subscription "
                f"{subscription.subscription_id} (charge succeeded); cycle "
                f"{billing_log.cycle_number} will need manual fulfilment."
            )
        billing_log.refresh_from_db()

    def _leave_unconfirmed(
        self, billing_log, key, charge_result, provider_response, sent=None, number=1
    ) -> None:
        """Leave a cycle whose charge has no outcome yet "processing", attempt unknown.

        Not a failure: the money may have been taken. Customers see the cycle as
        processing, with UNCONFIRMED_PAYMENT_REASON (don't pay again), and nothing is
        announced until the outcome is known.
        """
        billing_log.status = "processing"
        billing_log.error_message = str(self.UNCONFIRMED_PAYMENT_REASON)
        billing_log.error_code = str(charge_result.get("error_code") or "")
        if provider_response is not None:
            billing_log.provider_response = provider_response
        detail = charge_result.get("error_detail") or charge_result.get("error_message")
        if detail:
            billing_log.billing_breakdown = {
                **(billing_log.billing_breakdown or {}),
                "error_detail": str(detail)[:500],
            }
        self.record_charge_attempt(billing_log, key, number, "unknown", sent)
        billing_log.save()

    @staticmethod
    def _schedule_proration_confirmation(subscription, countdown, round_number=0) -> None:
        """Ask the provider again, in ``countdown`` seconds, how an upgrade charge ended."""
        try:
            from .tasks import confirm_proration_charge

            if round_number:
                confirm_proration_charge.apply_async(
                    args=[str(subscription.pk), round_number], countdown=countdown
                )
            else:
                confirm_proration_charge.apply_async(
                    args=[str(subscription.pk)], countdown=countdown
                )
        except Exception:
            logger.exception(
                f"Could not schedule the confirmation of the upgrade charge of "
                f"{subscription.subscription_id}; staff see it under Payment not confirmed"
            )

    @staticmethod
    def note_confirmation_due(billing_log, countdown: float) -> None:
        """Note on a log when its next confirmation is due, so the hourly sweep can tell a
        confirmation on its way from one that was lost (restart_lost_confirmation)."""
        with transaction.atomic():
            log = BillingCycleLog.objects.select_for_update().get(pk=billing_log.pk)
            log.billing_breakdown = {
                **(log.billing_breakdown or {}),
                "confirmation_due_at": (timezone.now() + timedelta(seconds=countdown)).isoformat(),
            }
            # Not updated_at: "Payment not confirmed" counts from the last real change
            log.save(update_fields=["billing_breakdown"])

    def restart_lost_confirmation(self, billing_log) -> str:
        """Restart the confirmation of a charge with no outcome whose confirmation never
        ran: scheduling it failed, the task was lost, or the worker died between recording
        the attempt and sending it (or during a retry).

        Paid but not recorded, or its attempt still inside repeat_limit: asked again now,
        under the same key. Otherwise: left for staff. Returns "rescheduled" or
        "left_for_staff".
        """
        with transaction.atomic():
            log = BillingCycleLog.objects.select_for_update().get(pk=billing_log.pk)
            if log.status not in ("processing", "retrying"):
                return "settled"
            if log.status == "retrying":
                # A retry or dunning attempt that never finished: its outcome is unknown
                log.status = "processing"
                log.error_message = str(self.UNCONFIRMED_PAYMENT_REASON)
                log.save(update_fields=["status", "error_message", "updated_at"])
        billing_log.refresh_from_db()
        paid = (billing_log.provider_response or {}).get("status") == "succeeded"
        askable = paid or self.repeat_deadline(billing_log) is not None
        if askable and self.confirmation_countdown(billing_log, 0) is not None:
            logger.warning(f"Billing log {billing_log.pk}: its confirmation never ran; asked again")
            self.schedule_confirmation(billing_log, wanted=0)
            return "rescheduled"
        logger.critical(
            f"Billing log {billing_log.pk}: its confirmation never ran and its attempt can't "
            f"be repeated; left for staff"
        )
        self.leave_for_staff(billing_log.subscription, billing_log, "unconfirmed")
        return "left_for_staff"

    def proration_confirmation_countdown(self, subscription, wanted: float) -> float | None:
        """When to ask again about the subscription's upgrade charge with no outcome (see
        _attempt_countdown), or None if there is none to ask about or no time left."""
        attempt = (subscription.metadata or {}).get("proration_attempt") or {}
        if attempt.get("outcome") != "unknown" or attempt.get("left_for_staff"):
            return None
        return self._attempt_countdown(attempt.get("at"), wanted)

    def leave_proration_for_staff(self, subscription, reason: str) -> None:
        """Leave an upgrade charge with no outcome for staff: never sent again. Listed under
        "Payment not confirmed"; other immediate plan changes stay refused meanwhile."""
        with transaction.atomic():
            locked = self._locked(subscription)
            attempt = dict((locked.metadata or {}).get("proration_attempt") or {})
            if attempt.get("outcome") != "unknown":
                return
            attempt["left_for_staff"] = {"reason": reason, "at": timezone.now().isoformat()}
            locked.metadata = {**(locked.metadata or {}), "proration_attempt": attempt}
            locked.save(update_fields=["metadata", "updated_at"])
        subscription.refresh_from_db()

    def confirm_proration_attempt(self, subscription: CustomerSubscription) -> str:
        """Settle an upgrade charge left with no outcome, asking the provider again under
        the same key, with exactly what it sent, to the same card.

        Paid: the change it paid for is made (if the subscription is still on the plan it
        was changed from; otherwise it is left for staff). Refused: the attempt is over,
        and the customer may try again. Still unknown: it stays. Too old to ask again
        under its key (repeat_limit), or the card changed: left for staff, nothing sent.

        Returns "succeeded", "declined", "unknown", "too_late" or "already_settled".
        """
        import json

        from django.utils.dateparse import parse_datetime
        from djmoney.money import Money

        from .models import PlanPricingTier

        with transaction.atomic():
            # Locked while the provider is asked: no plan change slips in meanwhile
            locked = self._locked(subscription)
            attempt = dict((locked.metadata or {}).get("proration_attempt") or {})
            if attempt.get("outcome") != "unknown" or attempt.get("left_for_staff"):
                return "already_settled"
            first_sent = parse_datetime(attempt["at"]) if attempt.get("at") else None
            sent = attempt.get("sent") or {}
            reason = None
            if first_sent is None or not sent or timezone.now() - first_sent >= self.repeat_limit():
                reason = "too_late"
            elif not self.same_card(locked, sent):
                reason = "card_changed"
            if reason:
                attempt["left_for_staff"] = {"reason": reason, "at": timezone.now().isoformat()}
                locked.metadata = {**(locked.metadata or {}), "proration_attempt": attempt}
                locked.save(update_fields=["metadata", "updated_at"])
                logger.critical(
                    f"Upgrade charge of subscription {locked.subscription_id}: outcome "
                    f"unknown, {reason}; left for staff"
                )
                return "too_late"
            try:
                result = self.provider.charge_payment_token(
                    token_id=sent["token"],
                    amount=Decimal(sent["amount"]),
                    currency=sent["currency"],
                    # What the first request sent (attempts recorded before it was
                    # stored were sent with the short form)
                    description=attempt.get("description") or "Plan upgrade proration",
                    metadata={
                        "subscription_id": str(locked.subscription_id),
                        "proration": True,
                        "change_type": "upgrade",
                        "idempotency_key": attempt["key"],
                        "customer_id": sent.get("customer"),
                    },
                )
            except Exception:
                logger.exception("Confirming a proration charge raised")
                return "unknown"

            if result.get("status") == "succeeded":
                tier = (
                    PlanPricingTier.objects.select_related("plan")
                    .filter(tier_id=attempt.get("target"))
                    .first()
                )
                metadata = dict(locked.metadata or {})
                metadata["last_proration_charge"] = {
                    "amount": sent["amount"],
                    "currency": sent["currency"],
                    "transaction_id": result.get("transaction_id", ""),
                    "old_plan": attempt.get("old_plan_name", ""),
                    "new_plan": tier.plan.name if tier else "",
                    "charged_at": timezone.now().isoformat(),
                }
                applies = tier is not None and str(locked.pricing_tier.tier_id) == attempt.get(
                    "from_tier"
                )
                if not applies:
                    # Paid for a change that can't be made now: staff refund or apply it
                    attempt["outcome"] = "succeeded"
                    attempt["left_for_staff"] = {
                        "reason": "paid_not_applied",
                        "at": timezone.now().isoformat(),
                    }
                    metadata["proration_attempt"] = attempt
                    locked.metadata = metadata
                    locked.save(update_fields=["metadata", "updated_at"])
                    logger.critical(
                        f"Upgrade charge of subscription {locked.subscription_id} was paid, "
                        f"but its change can no longer be made; left for staff"
                    )
                    return "succeeded"
                metadata.pop("proration_attempt", None)
                old_plan = locked.plan
                locked.metadata = metadata
                locked.plan = tier.plan
                locked.pricing_tier = tier
                # A change scheduled for renewal before the upgrade is superseded by
                # it; one asked for after it is the customer's newer request: kept
                scheduled_at = parse_datetime(
                    (locked.scheduled_plan_change or {}).get("scheduled_at") or ""
                )
                if scheduled_at is None or first_sent is None or scheduled_at <= first_sent:
                    locked.scheduled_plan_change = {}
                locked.save(
                    update_fields=[
                        "metadata",
                        "plan",
                        "pricing_tier",
                        "scheduled_plan_change",
                        "updated_at",
                    ]
                )
            elif self.charge_failed_definitively(result):
                attempt["outcome"] = "declined"
                attempt["provider_response"] = json.loads(json.dumps(result, default=str))
                locked.metadata = {**(locked.metadata or {}), "proration_attempt": attempt}
                locked.save(update_fields=["metadata", "updated_at"])
                return "declined"
            else:
                return "unknown"

        subscription.refresh_from_db()
        self._emit_plan_change_event(
            subscription,
            "upgrade",
            {
                "new_price": attempt.get("new_price", ""),
                "proration_amount": Money(Decimal(sent["amount"]), sent["currency"]),
            },
            tier.plan,
            tier,
            scheduled=False,
            old_plan=old_plan,
        )
        return "succeeded"

    def leave_unconfirmed(
        self, billing_log, key, number, charge_result, provider_response, sent=None
    ) -> None:
        """Leave a charge with no outcome yet (no answer, pending, a provider error) to be
        confirmed: "processing", nothing announced, the subscription not marked past due,
        and the provider asked again under the same key (confirm_unsettled_charge).

        Its confirmation then settles it if paid, or records the refusal (a failure
        announced as such, and recovered by retries or dunning as any other).
        """
        self._leave_unconfirmed(
            billing_log, key, charge_result, provider_response, sent, number=number
        )
        self.schedule_confirmation(billing_log)

    def schedule_confirmation(self, billing_log, wanted: float | None = None) -> None:
        """Ask the provider again, UNSETTLED_AFTER from now (or in ``wanted`` seconds;
        sooner if its key would be gone by then), how a charge ended. With no time left,
        it is left for staff."""
        if wanted is None:
            wanted = self.UNSETTLED_AFTER.total_seconds()
        countdown = self.confirmation_countdown(billing_log, wanted)
        if countdown is None:
            logger.critical(
                f"Billing log {billing_log.pk}: the provider keeps its key too briefly to "
                f"ask again about a charge with no outcome; left for staff"
            )
            self.leave_for_staff(billing_log.subscription, billing_log, "too_late")
            return
        try:
            from .tasks import confirm_unsettled_charge

            confirm_unsettled_charge.apply_async(args=[str(billing_log.pk)], countdown=countdown)
            self.note_confirmation_due(billing_log, countdown)
        except Exception:
            logger.exception(
                f"Could not schedule the confirmation of billing log {billing_log.pk}; "
                f"staff see it under Payment not confirmed"
            )

    def confirm_unsettled_cycle(self, subscription: CustomerSubscription, billing_log) -> str:
        """Settle a cycle left "processing" once its charge's outcome is known.

        A charge the provider reported paid, but that could not be recorded, is settled
        without charging. One whose outcome was unknown is asked again with the same
        idempotency key and amount, only while the provider keeps the key (repeat_limit), so the provider answers for the same attempt (never
        a second charge): paid, it is settled (a reactivation lifts its cancellation
        with it); refused, the cycle is recorded as failed (a renewal's subscription is
        then past due); still unknown, it stays.

        Returns "succeeded" (settled by this call), "declined", "unknown", "too_late"
        when the attempt can't be repeated as it was (too old to repeat under its key,
        repeat_limit, or its card has changed): nothing is charged, the cycle is left to
        staff, or "already_settled" when there was nothing
        to do: the cycle was settled elsewhere or isn't waiting any more (a confirmation
        delivered twice). Only "succeeded" is news for the customer.
        """
        import json

        billing_log.refresh_from_db()
        subscription.refresh_from_db()
        if billing_log.status != "processing":
            return "already_settled"
        if "left_for_staff" in (billing_log.billing_breakdown or {}):
            return "too_late"  # left for staff: nothing more is sent or settled here
        note = (subscription.metadata or {}).get("reactivation_unconfirmed") or {}
        reactivate = note.get("billing_log_id") == str(billing_log.pk)
        last = (billing_log.billing_breakdown or {}).get("last_attempt") or {}
        attempt = None

        if (billing_log.provider_response or {}).get("status") == "succeeded":
            result = billing_log.provider_response  # paid; only recording it failed
        elif last.get("outcome") == "unknown" and last.get("key"):
            if self.too_late_to_repeat(billing_log):
                logger.critical(
                    f"Cycle {billing_log.cycle_number} of subscription "
                    f"{subscription.subscription_id}: the charge's outcome is still unknown "
                    f"and too old to ask again under its key; left for staff"
                )
                self.leave_for_staff(subscription, billing_log, "too_late")
                return "too_late"
            attempt = (last["key"], last.get("number") or 1)
            # Exactly what the attempt sent, to the same card, or it is not this attempt
            sent = last.get("sent") or self.charge_params(subscription, billing_log.total_amount)
            if not self.same_card(subscription, sent):
                logger.critical(
                    f"Cycle {billing_log.cycle_number} of subscription "
                    f"{subscription.subscription_id}: the card has changed since its charge, "
                    f"whose outcome is unknown; left for staff"
                )
                self.leave_for_staff(subscription, billing_log, "card_changed")
                return "too_late"
            result = self.provider.charge_payment_token(
                token_id=sent["token"],
                amount=Decimal(sent["amount"]),
                currency=sent["currency"],
                description=f"Subscription billing - {subscription.plan.name}",
                metadata={
                    "subscription_id": str(subscription.subscription_id),
                    "cycle_number": billing_log.cycle_number,
                    "idempotency_key": attempt[0],
                    "customer_id": sent["customer"],
                },
            )
        else:
            return "unknown"  # nothing to ask the provider about: for staff

        if result.get("status") == "succeeded":
            settled = self.settle_paid_cycle(
                subscription,
                billing_log,
                charge_result=result,
                attempt=attempt,
                reactivate=reactivate,
            )
            if reactivate:
                self._forget_reactivation_note(subscription)
            # None: another path settled it meanwhile, and announced it
            return "succeeded" if settled is not None else "already_settled"

        safe = json.loads(json.dumps(result, default=str))
        if self.charge_failed_definitively(result):
            billing_log.status = "failed"
            self.note_failure(billing_log, result)
            billing_log.provider_response = safe
            if attempt:
                self.record_charge_attempt(billing_log, attempt[0], attempt[1], "declined")
            billing_log.save()
            if reactivate:
                # Refused: no reactivation. It stays canceled; the failed cycle tells the
                # customer to subscribe again if they try.
                self._forget_reactivation_note(subscription)
            elif subscription.cancellation_type == "end_of_period":
                # Set to end with its period while this charge was being confirmed: it is
                # not recovered, and the expiry sweep ends it
                logger.info(
                    f"Cycle {billing_log.cycle_number} of subscription "
                    f"{subscription.subscription_id} refused after it was set to end; it "
                    f"expires"
                )
            else:
                # A renewal (or a retry or dunning attempt) refused: past due, as for a
                # refusal at the time. The caller announces it and carries on recovering.
                self._mark_past_due(subscription)
            return "declined"

        billing_log.provider_response = safe
        billing_log.save(update_fields=["provider_response", "updated_at"])
        return "unknown"

    def _forget_reactivation_note(self, subscription: CustomerSubscription) -> None:
        """Remove the note of an unconfirmed reactivation charge, now settled."""
        with transaction.atomic():
            locked = self._locked(subscription)
            metadata = dict(locked.metadata or {})
            if metadata.pop("reactivation_unconfirmed", None) is not None:
                locked.metadata = metadata
                locked.save(update_fields=["metadata", "updated_at"])
        subscription.refresh_from_db()

    def hold_for_offer_review(self, subscription: CustomerSubscription) -> None:
        """Hold a subscription on a plan its product isn't sold with, for the store to review.

        It is not charged: it is paused (which suspends its paid membership) and marked
        held_for_review, and the customer can't resume it while the pairing stands. Staff
        fix the plan or product and set it active again, or approve the pairing as
        grandfathered (approve_grandfathered_pairing).
        """
        with transaction.atomic():
            locked = self._locked(subscription)
            previous_status = locked.status
            locked.status = "paused"
            locked.paused_at = timezone.now()
            locked.pause_reason = "Held for review: plan not offered with its product"
            locked.auto_resume_date = None
            locked.metadata = {
                **(locked.metadata or {}),
                "held_for_review": {
                    "reason": "plan_not_offered",
                    "at": timezone.now().isoformat(),
                    "cycle_number": locked.billing_cycle_count + 1,
                    # What it goes back to once approved (past due: held during recovery)
                    "previous_status": previous_status,
                },
            }
            locked.save(
                update_fields=[
                    "status",
                    "paused_at",
                    "pause_reason",
                    "auto_resume_date",
                    "metadata",
                    "updated_at",
                ]
            )
        subscription.refresh_from_db()
        logger.warning(
            f"Subscription {subscription.subscription_id} held for review: its plan isn't "
            f"offered with its product (a pairing the old API allowed)"
        )

    def approve_grandfathered_pairing(
        self, subscription: CustomerSubscription, approved_by
    ) -> bool:
        """Approve a subscription's plan and product as grandfathered: it renews on that
        pairing from now on, and a review hold is lifted.

        The review mark is replaced by a record of who approved which pairing, and when.
        A held subscription goes back to what it was: active (starting one new period now
        if it was held past its due date), or past due, its unpaid cycle charged again
        (a retry, or dunning in its grace period). Returns False if there was nothing
        to approve.
        """
        with transaction.atomic():
            locked = self._locked(subscription)
            metadata = dict(locked.metadata or {})
            review = metadata.pop("offer_review", None)
            held = metadata.pop("held_for_review", None)
            if review is None and held is None:
                return False
            metadata["grandfathered"] = {
                "approved_by": getattr(approved_by, "pk", None),
                "approved_at": timezone.now().isoformat(),
                "plan_id": str(locked.plan.plan_id),
                "product_id": locked.product_id,
                "review": review,
            }
            locked.metadata = metadata
            fields = ["metadata", "updated_at"]
            if held is not None and locked.status == "paused":
                previous = held.get("previous_status") or "active"
                locked.status = (
                    previous if previous in ("active", "trial", "past_due") else "active"
                )
                locked.paused_at = None
                locked.pause_reason = ""
                fields += ["status", "paused_at", "pause_reason"]
                if locked.status != "past_due":
                    fields += self._restart_overdue_period(locked)
            if (
                held is not None
                and locked.status == "past_due"
                and locked.grace_period_end_date is not None
                and locked.grace_period_end_date <= timezone.now()
            ):
                # Held past its grace deadline: the hold ate the customer's recovery
                # window. A new one starts now (the recovery below sets it), or the
                # next grace sweep would expire it with no retry.
                locked.grace_period_end_date = None
                fields.append("grace_period_end_date")
            locked.save(update_fields=fields)
        subscription.refresh_from_db()
        if subscription.status == "past_due":
            self._recover_after_hold(subscription)
        logger.warning(
            f"Subscription {subscription.subscription_id}: plan {subscription.plan_id} with "
            f"product {subscription.product_id} approved as grandfathered by "
            f"{getattr(approved_by, 'pk', None)}"
        )
        return True

    def _recover_after_hold(self, subscription: CustomerSubscription) -> None:
        """A past-due subscription released from a hold: its unpaid cycle is charged again,
        by a retry (if it has retries left) or by dunning, with an end to its access."""
        log = (
            subscription.billing_logs.filter(
                cycle_number=subscription.billing_cycle_count + 1, status="failed"
            )
            .order_by("-billing_date")
            .first()
        )
        if log is not None and log.can_retry() and subscription.grace_period_end_date is None:
            try:
                from .tasks import retry_billing_cycle

                retry_billing_cycle.apply_async(args=[log.id], countdown=60)
                return
            except Exception:
                logger.exception(f"Could not schedule a retry of billing log {log.pk}")
        self.leave_for_staff(subscription)  # a grace period end: dunning, then an end

    def _release_offer_hold(self, subscription: CustomerSubscription) -> None:
        """Forget a review hold once the pairing is fixed (staff set it going again).

        Held past its due date, it starts one new period now (see _restart_overdue_period).
        """
        if "held_for_review" not in (subscription.metadata or {}):
            return
        with transaction.atomic():
            locked = self._locked(subscription)
            metadata = dict(locked.metadata or {})
            metadata.pop("held_for_review", None)
            locked.metadata = metadata
            fields = ["metadata", "updated_at", *self._restart_overdue_period(locked)]
            locked.save(update_fields=fields)
        subscription.refresh_from_db()

    @staticmethod
    def _restart_overdue_period(locked: CustomerSubscription) -> list[str]:
        """For a platform-billed subscription going again past its due date (a pause or a
        review hold), make the period it is charged for start now.

        Otherwise billing picks up where it stopped: the next period would start at the
        old period end, and every period the pause covered would be charged in turn, one
        sweep after another. Changes the locked row in memory; returns the fields to save.
        """
        now = timezone.now()
        if locked.provider_mode == "native" or not locked.next_billing_date:
            return []
        if locked.next_billing_date > now:
            return []  # its paid period (or trial) isn't over: it carries on
        locked.current_period_end = now
        locked.next_billing_date = now
        return ["current_period_end", "next_billing_date"]

    def _mark_past_due(self, subscription: CustomerSubscription) -> None:
        """Mark a subscription past due after a failed charge, as it is now (locked).

        Only a subscription that is still billable becomes past due: one canceled or
        paused while it was being charged keeps that status.
        """
        with transaction.atomic():
            locked = self._locked(subscription)
            locked.last_billing_status = "failed"
            fields = ["last_billing_status", "updated_at"]
            if locked.status in ("active", "trial", "past_due"):
                locked.status = "past_due"
                fields.append("status")
            locked.save(update_fields=fields)
        subscription.refresh_from_db()

    def process_billing_cycle(
        self, subscription: CustomerSubscription, *, reactivate: bool = False
    ) -> BillingCycleLog:
        """
        Process a billing cycle for fallback subscriptions.
        Called by Celery task for fallback providers.

        Args:
            subscription: CustomerSubscription instance
            reactivate: Bill a canceled subscription that is being reactivated, and
                lift its cancellation with the payment

        Returns:
            BillingCycleLog: Created billing log
        """
        # Gate on the SUBSCRIPTION's mode, not the provider's capability: a
        # native-capable provider (Stripe/PayPal) drives storefront subscriptions
        # in fallback mode, so the engine must bill them here.
        if subscription.provider_mode == "native":
            raise ValueError(
                "process_billing_cycle should only be called for fallback-mode subscriptions"
            )

        from djmoney.money import Money

        # Re-read the volatile fields: another scheduler (the hourly due-sweep and
        # the daily trial-expiry sweep can both select the same subscription) may
        # already have billed and advanced this subscription. If it is no longer
        # due, skip rather than charging the next cycle early. Truly concurrent
        # runs are additionally caught by the (subscription, cycle_number) unique
        # constraint when the billing log row is created below.
        # Everything is re-read: a copy loaded by a sweep may predate a cancellation, a
        # new card, a plan change or another worker's billing.
        subscription.refresh_from_db()
        from django.db import IntegrityError

        now = timezone.now()
        if subscription.next_billing_date and subscription.next_billing_date > now:
            logger.info(
                f"Subscription {subscription.subscription_id} is no longer due "
                f"(next billing in the future); skipping duplicate billing."
            )
            # ALWAYS return without charging — never fall through to bill the
            # next cycle early. None means "nothing billed": the caller must not
            # announce a payment (or a failure) for an earlier cycle again.
            return None

        # Canceled, paused or set to end at period end since it was selected: not billed
        # (a reactivation bills a canceled one on purpose)
        if not reactivate and (
            subscription.status not in ("active", "trial", "past_due")
            or subscription.cancellation_type != "none"
        ):
            logger.info(
                f"Subscription {subscription.subscription_id} is {subscription.status} "
                f"(cancellation {subscription.cancellation_type}); not billed."
            )
            return None

        # product FK is SET_NULL; without it the cycle cannot be priced.
        if subscription.product is None:
            logger.error(
                f"Subscription {subscription.subscription_id} has no product; cannot bill. "
                f"Marking past_due."
            )
            zero = Money(Decimal("0.00"), "USD")
            try:
                # Savepoint so a concurrent duplicate doesn't poison an outer txn.
                with transaction.atomic():
                    billing_log = BillingCycleLog.objects.create(
                        subscription=subscription,
                        cycle_number=subscription.billing_cycle_count + 1,
                        billing_date=now,
                        base_amount=zero,
                        total_amount=zero,
                        status="failed",
                        error_message="Subscription product is no longer available",
                        # A placeholder, not a price: never waived as a zero charge
                        billing_breakdown={"unpriceable": True},
                    )
            except IntegrityError:
                return subscription.billing_logs.order_by("-cycle_number").first()
            subscription.status = "past_due"
            subscription.last_billing_status = "failed"
            subscription.save(update_fields=["status", "last_billing_status", "updated_at"])
            return billing_log

        # A pairing the old API allowed (a dear plan on a cheap product): held for the
        # store's review instead of renewing cheaply, its paid membership suspended
        if not reactivate and subscription.needs_offer_review():
            self.hold_for_offer_review(subscription)
            return None
        self._release_offer_hold(subscription)

        # Membership purchase gate (pre-charge). A product with an EXPLICIT
        # members-only policy (purchase_blocked / view_blocked) sold as a
        # subscription must stop renewing once the customer's membership lapses —
        # checked BEFORE charging so no payment is taken for a now-blocked product.
        # Deliberately scoped to products carrying their own policy: the store-wide
        # default must NOT retroactively block existing subscribers (that would
        # mass-past_due unrelated subscriptions when a merchant toggles the store
        # members-only), and products with no policy skip this entirely.
        _mship_policy = getattr(subscription.product, "membership_policy", None)
        if _mship_policy is not None and _mship_policy.members_only_mode != "off":
            from membership.pricing import is_purchasable, resolve_access_context

            gate_ctx = resolve_access_context(subscription.user)
            if not is_purchasable(subscription.product, gate_ctx):
                logger.warning(
                    "Subscription %s: members-only product no longer purchasable for this "
                    "member; skipping renewal charge and marking past_due.",
                    subscription.subscription_id,
                )
                subscription.status = "past_due"
                subscription.last_billing_status = "failed"
                subscription.save(update_fields=["status", "last_billing_status", "updated_at"])
                return None  # nothing was charged

        # Read and price the scheduled plan change, and insert this cycle's log, under the
        # subscription's row lock, the one cancelling a scheduled change takes: a change
        # cancelled before is not charged, and one cancelled after is refused while this
        # charge is unconfirmed (has_unconfirmed_charge_for_scheduled_change).
        created = False
        with transaction.atomic():
            self._locked(subscription)
            subscription.refresh_from_db()
            # Checked again on the locked row: billed by another worker meanwhile (not
            # due any more), or canceled or paused since the checks above
            if subscription.next_billing_date and subscription.next_billing_date > timezone.now():
                return None
            if not reactivate and (
                subscription.status not in ("active", "trial", "past_due")
                or subscription.cancellation_type != "none"
            ):
                return None
            # This is the renewal a scheduled plan change waits for. The cycle is priced at
            # the new plan, which is recorded on its billing log; the subscription moves to
            # it only once the cycle is paid (switch_to_cycle_plan), so a declined charge
            # never hands over the new plan, or its membership. (The daily
            # process_scheduled_plan_changes only handles native subscriptions.)
            plan_change = self._renewal_plan_change(subscription)
            pricing_tier = plan_change["tier"] if plan_change else subscription.pricing_tier

            cycle_number = subscription.billing_cycle_count + 1

            priced = self._price_cycle(subscription, pricing_tier)
            base_amount = priced["base_amount"]
            addons_amount = priced["addons_amount"]
            discount_amount = priced["discount_amount"]
            applied_discounts = priced["applied_discounts"]
            proration_adjustment = priced["proration_adjustment"]
            charge_amount = priced["charge_amount"]

            # The cycle's first attempt, and what it sends (retries follow next_charge_key).
            # Recorded with the log, before it is sent: if the worker dies between the two,
            # the attempt is confirmed under its key, never sent anew under another.
            first_key = f"{subscription.subscription_id}:{cycle_number}"
            first_sent = self.charge_params(subscription, charge_amount)
            in_flight = (
                {
                    "last_attempt": {
                        "key": first_key,
                        "number": 1,
                        "outcome": "unknown",
                        "at": timezone.now().isoformat(),
                        "sent": first_sent,
                    }
                }
                if charge_amount.amount > 0
                else {}
            )

            # Create billing log. The (subscription, cycle_number) unique constraint
            # is the race guard: if another worker is billing this exact cycle
            # concurrently, its row wins and ours raises IntegrityError BEFORE any
            # charge — so we skip rather than double-charge.
            try:
                # Savepoint so the IntegrityError rolls back only this insert and
                # leaves any surrounding transaction usable for the follow-up query.
                with transaction.atomic():
                    billing_log = BillingCycleLog.objects.create(
                        subscription=subscription,
                        cycle_number=cycle_number,
                        billing_date=timezone.now(),
                        base_amount=base_amount,
                        addons_amount=addons_amount,
                        discount_amount=discount_amount,
                        proration_amount=proration_adjustment,
                        total_amount=charge_amount,
                        status="processing",
                        # Record WHICH discounts priced this cycle, so a later retry /
                        # dunning recovery burns exactly those — never a discount added
                        # to the subscription after this attempt failed.
                        billing_breakdown={
                            "applied_discount_ids": [str(d.id) for d in applied_discounts],
                            # The tier this cycle is priced at: settlement starts the next
                            # period on no other (settle_paid_cycle)
                            "priced_tier_id": str(pricing_tier.tier_id),
                            # The plan this cycle is priced at, if it changes at this renewal.
                            # Whichever path settles the cycle switches to it.
                            **(
                                {"plan_change": self._plan_change_record(subscription, plan_change)}
                                if plan_change
                                else {}
                            ),
                            **in_flight,
                        },
                    )
            except IntegrityError:
                existing = None
            else:
                created = True

        if not created:
            # This cycle already has a log: another worker is billing it, it failed and
            # is left to retries, or it was paid. Nothing is charged, and None is
            # returned, so no payment (or failure) is announced for it again.
            existing = subscription.billing_logs.filter(cycle_number=cycle_number).first()
            if existing is not None and existing.status == "successful":
                # Paid, yet the subscription is still due for it: its row was set back
                # (a stale save). Move it forward, or billing stops for good.
                logger.critical(
                    f"Subscription {subscription.subscription_id} is behind its paid cycle "
                    f"{cycle_number}; moving it forward"
                )
                self.settle_paid_cycle(subscription, existing)
            else:
                logger.info(
                    f"Cycle {cycle_number} of subscription {subscription.subscription_id} is "
                    f"already being billed ({existing.status if existing else 'unknown'}); "
                    f"skipping a duplicate charge."
                )
            return None

        charged = settled = False
        charge_result = {}
        try:
            if charge_amount.amount <= 0:
                # Credit covers full bill — no charge needed. Recorded as paid with the
                # rest of the success path below.
                # Merge, don't overwrite — the applied_discount_ids recorded at
                # creation must survive for consume_cycle_discounts.
                billing_log.billing_breakdown = {
                    **(billing_log.billing_breakdown or {}),
                    "proration_credit_applied": str(abs(proration_adjustment.amount)),
                    "charge_waived": True,
                }
                charge_result = {"status": "succeeded"}
            else:
                # Charge payment token
                charge_result = self.provider.charge_payment_token(
                    token_id=first_sent["token"],
                    amount=charge_amount.amount,
                    currency=str(charge_amount.currency),
                    description=f"Subscription billing - {subscription.plan.name}",
                    metadata={
                        "subscription_id": str(subscription.subscription_id),
                        "cycle_number": cycle_number,
                        # Stable per-cycle key: providers pass this through as
                        # their idempotency key so a retry after a lost response
                        # never charges the same cycle twice.
                        "idempotency_key": first_key,
                        # Provider customer id — needed by providers whose
                        # off-session charge is scoped to a customer (Revolut).
                        "customer_id": first_sent["customer"],
                    },
                )

            # Providers may return Decimal / date objects in the raw result;
            # make it JSON-safe before it lands in the provider_response JSONField.
            import json as _json

            provider_response_safe = _json.loads(_json.dumps(charge_result, default=str))

            if charge_result["status"] == "succeeded":
                charged = True
                # One transaction (settle_paid_cycle): the cycle recorded as paid, its
                # discounts burned, its proration credit used up, the subscription moved
                # onto the plan it was priced at and on to its next period, all or
                # nothing. If any of it fails, none of it is kept and the log stays
                # "processing" (see the except below).
                waived = charge_amount.amount <= 0
                settled_cycle = self.settle_paid_cycle(
                    subscription,
                    billing_log,
                    charge_result=None if waived else charge_result,
                    attempt=None if waived else (first_key, 1),
                    notes={
                        key: billing_log.billing_breakdown[key]
                        for key in ("proration_credit_applied", "charge_waived")
                        if key in (billing_log.billing_breakdown or {})
                    },
                    reactivate=reactivate,
                )
                settled = True
                switched = settled_cycle["switched"] if settled_cycle else None

                if switched:
                    self._emit_renewal_plan_change(subscription, *switched)

                # The cycle's paid renewal order (fulfilment) was created by
                # settle_paid_cycle, as for a cycle recovered by a retry or dunning

                logger.info(f"Successfully billed subscription {subscription.subscription_id}")

            elif not self.charge_failed_definitively(charge_result):
                # No outcome yet (pending, no answer, a provider error): the money may have
                # been taken, so this is no failure. Left processing, not announced and not
                # past due, until the provider is asked again under the same key
                # (confirm_unsettled_charge). A reactivation stays claimed meanwhile, and
                # _charge_for_reactivation schedules that confirmation.
                if reactivate:
                    self._leave_unconfirmed(
                        billing_log, first_key, charge_result, provider_response_safe, first_sent
                    )
                else:
                    self.leave_unconfirmed(
                        billing_log, first_key, 1, charge_result, provider_response_safe, first_sent
                    )
            else:
                # Refused by the provider (charge_failed_definitively): failed
                billing_log.status = "failed"
                self.note_failure(billing_log, charge_result)
                billing_log.provider_response = provider_response_safe
                self.record_charge_attempt(billing_log, first_key, 1, "declined", first_sent)
                billing_log.save()

                # Update subscription status. Its plan stays as it was, and a plan
                # change scheduled for this renewal keeps waiting: the new plan comes
                # only with a paid cycle.
                self._mark_past_due(subscription)

                logger.error(
                    f"Failed to bill subscription {subscription.subscription_id}: "
                    f"{charge_result.get('error_message')}"
                )

        except Exception as e:
            if settled:
                # Paid and recorded; only something after that went wrong
                logger.exception(f"Error after billing subscription {subscription.subscription_id}")
            elif charged:
                # The money was taken, but recording it failed and was rolled back. Never
                # record it as failed (a failed cycle is charged again by retries). The log
                # stays "processing", which the hourly sweep never charges again, with the
                # provider's answer, the error, and the plan it was priced at, for staff.
                billing_log.refresh_from_db()
                billing_log.error_message = str(self.UNCONFIRMED_PAYMENT_REASON)
                billing_log.provider_response = _json.loads(_json.dumps(charge_result, default=str))
                billing_log.billing_breakdown = {
                    **(billing_log.billing_breakdown or {}),
                    "error_detail": str(e)[:500],
                }
                billing_log.save(
                    update_fields=[
                        "error_message",
                        "provider_response",
                        "billing_breakdown",
                        "updated_at",
                    ]
                )
                logger.critical(
                    f"Subscription {subscription.subscription_id} was charged for cycle "
                    f"{cycle_number}, but the charge could not be recorded; its billing log "
                    f"is left processing for manual settlement",
                    exc_info=True,
                )
            else:
                # The charge raised: it may have been sent, so its outcome is not known. As
                # for a pending one, it is left processing until confirmed under the same
                # key (a reactivation stays claimed meanwhile). Start from what is stored:
                # an attempt that changed the subscription in memory must not be saved.
                # Customers see the plain "being confirmed" reason; staff the exception.
                billing_log.refresh_from_db()
                if reactivate:
                    self._leave_unconfirmed(
                        billing_log, first_key, {"error_detail": str(e)[:500]}, None, first_sent
                    )
                else:
                    self.leave_unconfirmed(
                        billing_log, first_key, 1, {"error_detail": str(e)[:500]}, None, first_sent
                    )
                logger.exception(f"Exception billing subscription {subscription.subscription_id}")

        return billing_log

    def _create_renewal_order(self, subscription: CustomerSubscription, billing_log):
        """
        Create a paid Order for a successful renewal cycle so recurring
        fulfilment runs.

        Renewals otherwise only charge the card; without an Order the
        paid-order fulfilment receivers (stock/shipping for physical goods,
        licence/download grants for digital goods) never fire again after the
        first cycle, so a subscription would take the customer's money and
        deliver nothing. This builds a one-line paid Order for the
        subscription's product — copying the shipping/billing details from the
        order that started the subscription — and lets the existing fulfilment
        pipeline take over.

        Idempotent: returns the existing order if this billing cycle already
        produced one. Physical renewals enter the normal fulfilment queue (they
        are deliberately NOT stock-allocated inline, so a stock shortfall can
        never fail a charge that already succeeded); digital licences re-grant
        automatically via the paid-order signal.
        """
        # Idempotency — one order per billing cycle.
        if billing_log.order_id:
            return billing_log.order

        product = subscription.product
        if product is None:
            logger.error(
                f"Cannot create renewal order for subscription "
                f"{subscription.subscription_id}: product is no longer available."
            )
            return None

        from djmoney.money import Money

        from core.models import SiteSettings
        from orders.models import Order, OrderItem

        origin = subscription.originating_order
        quantity = subscription.quantity or 1
        # `gross` is the cycle's line value BEFORE reductions: the product line
        # (unit × quantity) plus any recurring add-ons folded onto it — add-ons
        # have no product of their own and OrderItem requires a product, so they
        # ride on the fulfilment line rather than a separate row. `charged` is what
        # the engine actually took (gross minus discounts and any proration
        # credit). Representing the reductions as an order discount keeps the order
        # internally consistent AND matched to the charge:
        # subtotal(gross) - discount == total_amount == amount_paid == charged.
        unit_price = subscription.pricing_tier.calculate_price(product, subscription.variant)
        line_total = Money(unit_price.amount * quantity, unit_price.currency)
        addons_amount = billing_log.addons_amount or Money(Decimal("0.00"), line_total.currency)
        if str(addons_amount.currency) != str(line_total.currency):
            addons_amount = Money(Decimal("0.00"), line_total.currency)
        gross = Money(line_total.amount + addons_amount.amount, line_total.currency)
        # Explicit None check, NOT `or`: a fully-discounted / credit-covered cycle
        # has total_amount == Money(0), which is falsy — `or gross` would record a
        # nonzero renewal-order total for a charge that was actually waived.
        charged = billing_log.total_amount if billing_log.total_amount is not None else gross
        discount_amt = gross - charged
        if discount_amt.amount < 0:
            discount_amt = Money(Decimal("0.00"), line_total.currency)

        def _copy(field, default=""):
            return getattr(origin, field, default) if origin is not None else default

        channel = "subscription" if "subscription" in dict(Order.CHANNEL_CHOICES) else "web"

        order = Order.objects.create(
            user=subscription.user,
            email=subscription.user.email,
            phone=_copy("phone"),
            # Shipping address copied from the order that started the subscription.
            shipping_name=_copy("shipping_name"),
            shipping_address1=_copy("shipping_address1"),
            shipping_address2=_copy("shipping_address2"),
            shipping_city=_copy("shipping_city"),
            shipping_state=_copy("shipping_state"),
            shipping_postal_code=_copy("shipping_postal_code"),
            shipping_country=_copy("shipping_country"),
            shipping_phone=_copy("shipping_phone"),
            billing_same_as_shipping=True,
            billing_name=_copy("billing_name") or _copy("shipping_name"),
            billing_address1=_copy("billing_address1"),
            billing_address2=_copy("billing_address2"),
            billing_city=_copy("billing_city"),
            billing_state=_copy("billing_state"),
            billing_postal_code=_copy("billing_postal_code"),
            billing_country=_copy("billing_country"),
            subtotal=gross,
            discount_amount=discount_amt,
            total_amount=charged,
            channel=channel,
            metadata={
                "is_subscription_renewal": True,
                "subscription_id": str(subscription.subscription_id),
                "subscription_cycle": billing_log.cycle_number,
                "addons_amount": str(addons_amount.amount),
            },
        )

        # Currency bookkeeping. Subscriptions bill in the tier's own currency;
        # mirror the single-currency default.
        settings = SiteSettings.get_settings()
        order.base_currency = settings.default_currency
        order.customer_currency = str(charged.currency)

        item = OrderItem.objects.create(
            order=order,
            product=product,
            variant=subscription.variant,
            product_name=product.name,
            variant_name=subscription.variant.name if subscription.variant else "",
            sku=subscription.variant.sku if subscription.variant else product.sku,
            quantity=quantity,
            unit_price=unit_price,
            # Fulfilment line carries the cycle's add-ons (they have no product of
            # their own), so the item total matches the order subtotal (gross).
            total_price=gross,
        )

        # Link the cycle to the order for the audit trail.
        billing_log.order = order
        billing_log.save(update_fields=["order"])

        # Set the paid state BEFORE computing base amounts, so amount_paid_base
        # derives from the real amount_paid rather than the default 0. The engine
        # already charged the card, so this order is genuinely paid.
        order.payment_status = "paid"
        order.paid_at = timezone.now()
        order.amount_paid = charged
        order.payment_provider = subscription.payment_provider_account
        try:
            order.compute_base_amounts()
        except Exception:
            logger.exception(f"Renewal order {order.order_number}: base-amount computation failed")

        # Order-item base amounts (single-currency default: base == amount).
        if order.base_currency == order.customer_currency:
            item.unit_price_base = unit_price.amount
            item.total_price_base = gross.amount
            item.save(update_fields=["unit_price_base", "total_price_base"])

        # Full save LAST so the paid-order fulfilment receivers fire with the
        # order item already present.
        order.save()

        logger.info(
            f"Created renewal order {order.order_number} for subscription "
            f"{subscription.subscription_id} cycle {billing_log.cycle_number}"
        )
        return order
