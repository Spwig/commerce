"""
Earlier, unpaid attempts to pay for a checkout.

Starting a payment places an unpaid order. It holds stock, a use of each voucher and
gift cards. When the customer pays again, after a decline or after changing something,
that order is either used again or closed first. Otherwise it stands in the way of the
customer's own new order, and both could be paid.
"""

import hashlib
import json
import logging
import uuid
from collections import Counter
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal
from enum import IntEnum

from django.db import transaction
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone, translation
from django.utils.dateparse import parse_datetime
from django.utils.translation import gettext_lazy as _

from cart.models import CheckoutSession
from orders.models import Order, OrderNote, OrderPlacement
from orders.services.order_release import UNPAID, release_unpaid_order
from payment_providers.models import PaymentIntent, PaymentProviderAccount, PaymentTransaction
from payment_providers.services.tender_holds import detach_holds, live_holds

logger = logging.getLogger(__name__)

# Statuses of an order that has not left the store
NOT_SHIPPED = ("pending", "processing")

# Provider statuses in which the customer has not paid yet, but still can
WAITING_FOR_CUSTOMER = frozenset(
    {"created", "requires_payment_method", "requires_confirmation", "requires_action"}
)

# Provider statuses in which the customer has finished: the money is held for the store
# (manual capture) or on its way (bank debits)
IN_PROGRESS = frozenset({"processing", "authorized"})

# These providers cannot cancel a payment, but take the money only when we confirm it.
# We never confirm a canceled payment, so canceling it here is enough.
CHARGED_ONLY_ON_CONFIRM = frozenset({"paypal_checkout"})

# For these it is true until we have confirmed it once. After that the provider may keep it
# pending without saying so. And only for their form in the store, not for payment links.
FORM_NOT_CHARGED_BEFORE_CONFIRM = frozenset({"square"})

# These providers say "created" if a payment in progress has come to nothing and waits for
# the customer again. Others also say so while the money is on its way.
WAITS_AGAIN_AS_CREATED = frozenset({"revolut"})

# This component reports a cancellation as successful without canceling anything
CANNOT_CANCEL = frozenset({"razorpay"})

# How long a confirmation can be under way. PayPal's can take three minutes.
LONGEST_CONFIRMATION = timedelta(minutes=5)

# How long a card payment can be "processing" while the customer waits for it
BRIEF = timedelta(seconds=30)

# How long a customer may stay on the page after a payment in progress has failed, and try
# again there. Some cards are "processing" for a moment; bank debits take days.
TIME_TO_TRY_AGAIN = timedelta(hours=1)

# How long abandoned orders are looked at. One that could not be closed by then never will.
ABANDONED_FOR = timedelta(days=14)

# Added to the session's metadata while its order is placed
_SET_BY_PLACEMENT = ("is_guest_order", "prompt_account_creation")

_ADDRESS_FIELDS = (
    "name",
    "address1",
    "address2",
    "city",
    "state",
    "postal_code",
    "country",
    "phone",
    "email",
)


class Closing(IntEnum):
    """What came of closing a payment. Of several payments, the highest counts."""

    CLOSED = 0  # it can no longer be paid
    OPEN = 1  # not paid, but the provider cannot close it, so it still can be
    UNKNOWN = 2  # the provider did not say
    PROCESSING = 3  # the customer has finished, the money is held or on its way
    CONFIRMING = 4  # we are asking the provider to take the money right now
    PAID = 5  # it had been paid, and its order is settled now


@dataclass(frozen=True)
class Refusal:
    """Why a checkout may not start another payment."""

    message: str
    paid_intent: PaymentIntent | None = None


def checkout_fingerprint(session) -> dict[str, str]:
    """
    Identify what an order placed from this checkout would contain.

    ``items`` covers the cart and its vouchers, ``details`` everything else: customer,
    addresses, delivery and totals. Recalculate the session's totals first.
    """
    cart = session.cart
    items = {
        "lines": sorted(
            [
                identity,
                line.quantity,
                _amount(line.unit_price),
                _amount(line.total_price),
                line.notes or "",
            ]
            for line, identity in _identified_lines(cart)
        ),
        "vouchers": sorted(
            f"{applied.voucher_id} {_amount(applied.discount_amount)}"
            for applied in cart.applied_vouchers.all()
        ),
    }
    details = {
        "customer": cart.user_id,
        "metadata": {
            key: value
            for key, value in (session.metadata or {}).items()
            if key not in _SET_BY_PLACEMENT
        },
        "shipping_address": _address(session.shipping_address or session.shipping_address_data),
        "billing_address": _address(session.billing_address or session.billing_address_data),
        "billing_same_as_shipping": session.billing_same_as_shipping,
        "shipping_method": session.selected_shipping_method_id,
        "totals": [
            _amount(session.subtotal),
            _amount(session.tax_amount),
            _amount(session.shipping_cost),
            _amount(session.discount_amount),
            _amount(session.total_amount),
        ],
    }
    return {"items": _digest(items), "details": _digest(details)}


def cart_contents(cart) -> list[dict]:
    """List what an order placed from this cart contains, to find it there again later."""
    return [
        {"line": identity, "quantity": line.quantity} for line, identity in _identified_lines(cart)
    ]


def _identified_lines(cart) -> list[tuple]:
    """
    Return the lines of a cart, each with what makes it different from another line.

    That is everything but quantity, price and notes. Parts of a bundle belong to its line.
    """
    lines = list(cart.items.order_by("pk"))
    parts = {}
    for line in lines:
        if line.parent_bundle_id:
            part = [line.product_id, line.variant_id, line.customizations, line.quantity]
            parts.setdefault(line.parent_bundle_id, []).append(part)
    quantities = {line.pk: line.quantity for line in lines}
    for parent, its_parts in parts.items():
        for part in its_parts:
            part[3] = part[3] / (quantities.get(parent) or 1)  # per bundle
    return [
        (
            line,
            _digest(
                [
                    line.product_id,
                    line.variant_id,
                    line.customizations or {},
                    line.gift_card_data or {},
                    line.booking_data or {},
                    [line.is_subscription, line.subscription_plan_id, line.pricing_tier_id],
                    sorted(
                        json.dumps(p, sort_keys=True, default=str) for p in parts.get(line.pk, [])
                    ),
                ]
            ),
        )
        for line in lines
        if not line.parent_bundle_id
    ]


def _address(address) -> list[str]:
    if not address:
        return []
    if isinstance(address, dict):
        return [str(address.get(field) or "") for field in _ADDRESS_FIELDS]
    return [str(getattr(address, field, "") or "") for field in _ADDRESS_FIELDS]


def _amount(money) -> str:
    """Write an amount the same way whether it was just calculated or read back."""
    if money is None:
        return ""
    currency = getattr(money, "currency", "")
    return f"{Decimal(getattr(money, 'amount', money)).quantize(Decimal('0.0001'))} {currency}"


def _digest(data) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()


def orders_being_paid(cart_id):
    """Return the unpaid orders that this cart's checkout has placed and not replaced."""
    attempts = PaymentIntent.objects.filter(checkout_session__cart_id=cart_id)
    return Order.objects.filter(
        pk__in=attempts.values("order_id"), status__in=NOT_SHIPPED, payment_status__in=UNPAID
    )


def reusable_order(session, fingerprint: dict[str, str]) -> Order | None:
    """Return the checkout's unpaid order if it is still exactly what the customer wants."""
    latest = (
        PaymentIntent.objects.filter(
            checkout_session=session,
            order__in=orders_being_paid(session.cart_id),
        )
        .select_related("order")
        .order_by("-created_at")
        .first()
    )
    if latest is None or (latest.metadata or {}).get("checkout") != fingerprint:
        return None
    # Staff may have changed the order since
    return latest.order if latest.order.total_amount == session.total_amount else None


def resumable_payment(session, order, provider_account, amount, urls) -> PaymentIntent | None:
    """
    Return the order's open payment if the customer can simply go on with it.

    Asked for twice (a double click, a page opened again), the same payment is handed
    out twice, so that there is only one to pay.
    """
    from payment_providers.services.payment_orchestration_service import (
        PaymentOrchestrationService,
    )

    intent = (
        PaymentIntent.objects.filter(
            checkout_session=session,
            order=order,
            provider_account=provider_account,
            status__in=WAITING_FOR_CUSTOMER,
            expires_at__gt=timezone.now(),
        )
        .order_by("-created_at")
        .first()
    )
    if intent is None or intent.amount != amount or intent.metadata.get("urls") != urls:
        return None
    if intent.provider_intent_id:
        remote = PaymentOrchestrationService.get_payment_intent_status(intent)
        if not remote.get("success") or remote.get("status") not in WAITING_FOR_CUSTOMER:
            return None
    return intent


def is_offline(intent: PaymentIntent) -> bool:
    """
    Whether the customer has nothing to pay online: cash or a bank transfer.

    The storefront decides it the same way: there is no page, no form and no secret for
    one. Such an order is complete once it is placed, although it is unpaid.
    """
    if intent.checkout_url or intent.client_secret:
        return False
    if not intent.provider_intent_id:
        return True
    return _has_form(intent.provider_account) is False


def _has_form(provider_account) -> bool | None:
    """Whether a provider has a payment form in the store. None if its component is gone."""
    manifest = provider_account.component.get_manifest()
    if manifest is None:
        return None
    return bool((manifest.get("frontend") or {}).get("checkout_handler"))


def fell_back(intent: PaymentIntent, status: str | None) -> bool:
    """Whether ``status`` says that a payment in progress waits for the customer again."""
    return intent.status in IN_PROGRESS and (
        status == "requires_payment_method"
        or (
            status == "created" and intent.provider_account.component.slug in WAITS_AGAIN_AS_CREATED
        )
    )


def close_payment(intent: PaymentIntent, undo_authorization: bool = False) -> Closing:
    """
    Make sure that a payment can no longer be made, or find out that it has been.

    Asks the provider for its status first: canceling would undo a payment that the
    customer has authorized and the store wants to capture. Some providers cannot cancel
    at all, and all refuse it for a payment that is complete.

    Args:
        intent: The payment to close
        undo_authorization: Also give back money that is reserved for the store. Only for
            an order that somebody cancels on purpose.
    """
    intent.refresh_from_db(fields=["status", "metadata"])
    metadata = intent.metadata or {}
    if intent.status == "succeeded":
        return Closing.PAID
    if intent.status == "canceled" and metadata.get("closed"):
        # Without that, it was only canceled here, and the provider may still take it
        return Closing.CLOSED
    if is_offline(intent):
        return _closed(intent)
    if _confirmations_under_way(intent):
        return Closing.CONFIRMING

    slug = intent.provider_account.component.slug
    only_by_us = slug in CHARGED_ONLY_ON_CONFIRM
    waits_for_us = only_by_us or (
        slug in FORM_NOT_CHARGED_BEFORE_CONFIRM and not intent.checkout_url
    )
    confirmations = metadata.get("confirmations", 0)
    never_charged = not confirmations and intent.status not in IN_PROGRESS
    if waits_for_us and "contents" in metadata and never_charged:
        # Never confirmed, so never charged. Good to know, because the provider forgets
        # payments that nobody made. Payments without "contents" are older than the count.
        return _close_unconfirmed(intent, confirmations)

    found = _look_up(intent, record_progress=not undo_authorization)
    if found is None or (undo_authorization and found is Closing.PROCESSING):
        if slug not in CANNOT_CANCEL and _cancel_at_provider(intent):
            return _closed(intent)
        found = _look_up(intent, record_progress=False)  # it may have been paid since
    if found is not None:
        return found
    return _close_unconfirmed(intent, confirmations) if only_by_us else Closing.OPEN


def _look_up(intent: PaymentIntent, record_progress: bool) -> Closing | None:
    """
    Ask the provider what became of a payment. None if it waits for the customer.

    Args:
        intent: The payment
        record_progress: If the customer has finished, record that: they may have closed
            the page before we heard of it. Not for an order that is being cancelled.
    """
    from payment_providers.services.payment_orchestration_service import (
        PaymentOrchestrationService,
    )

    remote = PaymentOrchestrationService.get_payment_intent_status(intent)
    status = remote.get("status") if remote.get("success") else None
    if status == "succeeded":
        was_open = not intent.is_terminal() and intent.status != "processing"
        still_payable = (intent.metadata or {}).get("still_payable")
        if not (remote.get("reliable") or was_open or still_payable):
            # Such a "paid" can also mean declined, refunded or not captured yet
            if intent.status != "processing":
                return Closing.OPEN
            if record_progress:
                PaymentOrchestrationService.finish_if_in_progress(intent, remote["provider_data"])
            return Closing.PROCESSING
        settled, _message = PaymentOrchestrationService.handle_payment_success(
            intent, remote["provider_data"]
        )
        intent.refresh_from_db()
        # Not settled: it has paid for another order already, so not for this one
        return Closing.PAID if settled else Closing.CLOSED
    if status == "canceled":
        return _closed(intent)
    if status in IN_PROGRESS:
        if record_progress:
            PaymentOrchestrationService.record_progress(
                intent, {**remote["provider_data"], "status": status, "requires_action": False}
            )
        return Closing.PROCESSING
    if status == "created" and intent.status in IN_PROGRESS and not fell_back(intent, status):
        # The money may be on its way
        if record_progress:
            PaymentOrchestrationService.finish_if_in_progress(intent, remote["provider_data"])
        return Closing.PROCESSING
    if status in WAITING_FOR_CUSTOMER or status == "failed":
        return None
    return Closing.UNKNOWN


def _cancel_at_provider(intent: PaymentIntent) -> bool:
    """Ask the provider to cancel a payment. Returns whether it says that it did."""
    try:
        provider = intent.provider_account.get_provider_instance()
        if not hasattr(provider, "cancel_payment_intent"):
            return False
        response = provider.cancel_payment_intent(intent_id=intent.provider_intent_id)
    except Exception as e:
        response = {"success": False, "message": str(e)}
    if response.get("success") is True:
        return True
    logger.warning(f"Provider did not cancel intent {intent.id}: {response.get('message')}")
    return False


def _closed(intent: PaymentIntent) -> Closing:
    """Record a payment as canceled, unless it was settled in the meantime."""
    from payment_providers.services.payment_orchestration_service import (
        PaymentOrchestrationService,
    )

    PaymentOrchestrationService._mark_canceled(intent)
    return Closing.PAID if intent.status == "succeeded" else Closing.CLOSED


@transaction.atomic
def begin_confirmation(intent: PaymentIntent) -> str | None:
    """
    Note that we are about to confirm a payment, unless it is paid or canceled.

    Under the same lock as ``_close_unconfirmed``: either that finds the note, or this
    finds the payment canceled.

    Returns:
        What to pass to ``end_confirmation``, or None if the payment must not be confirmed
    """
    current = PaymentIntent.objects.select_for_update().get(pk=intent.pk)
    if current.status in ("succeeded", "canceled"):
        intent.refresh_from_db()
        return None
    # Each has its own note: the customer may have clicked twice
    confirmation = uuid.uuid4().hex
    metadata = current.metadata or {}
    current.metadata = {
        **metadata,
        "confirmations": metadata.get("confirmations", 0) + 1,
        "confirming": {
            **_confirmations_under_way(current),
            confirmation: timezone.now().isoformat(),
        },
    }
    current.save(update_fields=["metadata", "updated_at"])
    return confirmation


@transaction.atomic
def end_confirmation(intent: PaymentIntent, confirmation: str) -> None:
    """Remove the note of one ``begin_confirmation``."""
    current = PaymentIntent.objects.select_for_update().get(pk=intent.pk)
    if (current.metadata or {}).get("confirming", {}).pop(confirmation, None):
        current.save(update_fields=["metadata", "updated_at"])


def _confirmations_under_way(intent: PaymentIntent) -> dict[str, str]:
    """Return the notes of confirmations that have not ended and can still be running."""
    oldest = timezone.now() - LONGEST_CONFIRMATION
    notes = (intent.metadata or {}).get("confirming", {})
    return {key: since for key, since in notes.items() if parse_datetime(since) > oldest}


@transaction.atomic
def _close_unconfirmed(intent: PaymentIntent, confirmations: int) -> Closing:
    """
    Close a payment that only our confirmation can charge.

    Args:
        intent: The payment, which had not been made when the caller looked
        confirmations: How many times it had been confirmed by then
    """
    current = PaymentIntent.objects.select_for_update().get(pk=intent.pk)
    if (current.metadata or {}).get("confirmations", 0) != confirmations:
        return Closing.CONFIRMING  # the customer has clicked "pay" since
    return _closed(intent)


def lock_checkout_of_payment(intent: PaymentIntent) -> None:
    """Lock the checkout a payment belongs to. Always before the payment itself."""
    sessions = CheckoutSession.objects.filter(payment_intents=intent.pk)
    list(sessions.select_for_update(of=("self",)))


def lock_checkout_of(order: Order) -> None:
    """
    Keep the customer from starting another payment for an order until this transaction ends.

    Call it before closing the order's payments. A payment started in between would stay
    payable after the order has given back its stock and voucher uses.
    """
    sessions = CheckoutSession.objects.filter(payment_intents__order=order)
    list(sessions.select_for_update(of=("self",)).order_by("pk"))


@transaction.atomic
def give_up_payment(intent: PaymentIntent) -> None:
    """
    Mark a payment canceled that the provider cannot close.

    It can still be paid there. ``still_payable`` keeps it being checked, so that the
    money is noticed. After a decline, an unreliable "paid" would prove nothing.
    """
    current = PaymentIntent.objects.select_for_update().get(pk=intent.pk)
    if current.status not in ("succeeded", "canceled"):
        current.metadata = {
            **(current.metadata or {}),
            "still_payable": current.status != "failed",
        }
        current.status = "canceled"
        current.save(update_fields=["status", "metadata", "updated_at"])
    intent.refresh_from_db()


def close_order_payments(order: Order, undo_authorization: bool = False) -> Closing:
    """Close every payment of an order that has not been made. See ``close_payment``."""
    intents = order.payment_intents.select_related("provider_account__component", "order")
    return max(
        (close_payment(intent, undo_authorization) for intent in intents), default=Closing.CLOSED
    )


def close_attempt(order: Order) -> Closing:
    """
    Close an order's payments for a customer who wants to pay again.

    A provider that does not answer stands in the way only until its payment expires.
    Otherwise a removed provider would lock the customer out for good.
    """
    closing = close_order_payments(order)
    if closing is Closing.UNKNOWN:
        payable = order.payment_intents.exclude(status__in=["canceled", "succeeded"])
        if not payable.filter(expires_at__gt=timezone.now()).exists():
            return Closing.OPEN
    return closing


def refuse_after(closing: Closing, order: Order) -> Refusal | None:
    """Return why no other payment may be started after ``closing`` this order's payments."""
    if closing is Closing.PAID:
        return Refusal(
            _("Your earlier payment went through, so order %(order)s is paid.")
            % {"order": order.order_number},
            order.payment_intents.filter(status="succeeded").first(),
        )
    if closing is Closing.CONFIRMING:
        return Refusal(
            _(
                "Your payment for order %(order)s is being completed right now. "
                "Please wait a moment before you try again."
            )
            % {"order": order.order_number}
        )
    if closing is Closing.PROCESSING:
        return Refusal(
            _(
                "Your payment for order %(order)s is still being processed. "
                "You don't need to pay again."
            )
            % {"order": order.order_number}
        )
    if closing is Closing.UNKNOWN:
        return Refusal(
            _("We could not check your earlier payment. Please try again in a few minutes.")
        )
    return None


def close_earlier_attempts(session) -> Refusal | None:
    """
    Close the unpaid orders of a checkout that is about to place another one.

    What they held goes back to the checkout: stock, voucher uses and gift cards. Call it
    in the transaction that places the order, with the session locked, before anything is
    checked or reserved for the new order.

    Returns:
        Why no order may be placed, or None. Commit either way: payments may have been
        closed or settled.
    """
    items = checkout_fingerprint(session)["items"]
    for order in orders_being_paid(session.cart_id).order_by("pk"):
        payments = list(
            order.payment_intents.filter(checkout_session=session).select_related(
                "provider_account__component"
            )
        )
        if any(is_offline(payment) for payment in payments):
            # Placed for good, to be paid in cash or by bank transfer
            live_holds(order=order).update(checkout_session=None)
            order.payment_intents.update(checkout_session=None)
            continue

        had_tenders = live_holds(order=order, checkout_session=session).exists()
        closing = close_attempt(order)
        recorded = (payments[0].metadata or {}).get("checkout") or {}
        if closing is Closing.PROCESSING:
            if order.payment_intents.filter(
                checkout_session=session, status__in=IN_PROGRESS, metadata__has_key="contents"
            ).exists():
                # A card that is being processed. Its items are still in the cart.
                return refuse_after(Closing.CONFIRMING, order)
            # What the customer has ordered there may have left the cart just now
            if not CheckoutSession.objects.filter(pk=session.pk).exists():
                return refuse_after(closing, order)
            session.refresh_from_db()
            session.recalculate_totals()
            if checkout_fingerprint(session)["items"] != items:
                return _refuse_once(order, session, had_tenders)
        if closing in (Closing.PROCESSING, Closing.UNKNOWN) and recorded.get("items") != items:
            # Another purchase. The earlier order keeps what it holds.
            if had_tenders:
                live_holds(order=order).update(checkout_session=None)
                return _refuse_once(order, session, had_tenders, items_left=False)
            continue
        refusal = refuse_after(closing, order)
        if refusal:
            return refusal
        cancel_unpaid_order(order, payment_closed=closing is Closing.CLOSED, cart=session.cart)
    return None


def _refuse_once(order: Order, session, had_tenders: bool, items_left: bool = True) -> Refusal:
    """
    Tell the customer what is due now that an earlier order has kept some of it.

    The page still shows another amount. They pay the new one only after trying again.
    """
    reasons = []
    if items_left:
        reasons.append(
            _(
                "Your payment for order %(order)s is being processed, so its items are no "
                "longer in your cart."
            )
        )
    if had_tenders:
        reasons.append(
            _(
                "Your gift card or store credit is being used for your earlier order "
                "%(order)s, so it can't pay for this one as well."
            )
        )
    reasons.append(_("%(amount)s is due now. Please continue if you agree."))
    message = " ".join(str(reason) for reason in reasons)
    return Refusal(message % {"order": order.order_number, "amount": session.amount_due})


def replace_earlier_attempts(session, order: Order) -> None:
    """
    Make ``order`` the only order its checkout is paying for.

    Call it when a checkout has placed an order, in the same transaction. A payment that
    could not be closed keeps its order, but must not use up the new cart if it is paid.
    """
    # Left on an earlier order, gift cards would reduce the new payment without ever
    # being collected
    detach_holds(live_holds(checkout_session=session, order__isnull=False))
    earlier = PaymentIntent.objects.filter(checkout_session=session).exclude(order=order)
    for intent in earlier.exclude(status="succeeded"):
        intent.merge_metadata(replaced_by=order.order_number)
        intent.checkout_session = None
        intent.save(update_fields=["checkout_session", "updated_at"])


def finish_checkout(intent: PaymentIntent, order: Order) -> None:
    """
    Take what an order contains out of the cart it was placed from.

    Call it, with the checkout locked, once the customer has finished: the order is paid,
    the money is on its way, or the order is placed without an online payment. What they
    have added to the cart since stays there. If this goes wrong, the order stays as it is.
    Calling it again changes nothing.
    """
    session = CheckoutSession.objects.filter(payment_intents=intent.pk).first()
    if session is None:
        return
    contents = (intent.metadata or {}).get("contents")
    if contents is None:
        # Started before 1.9.1, which is when we began to record it
        contents = cart_contents(session.cart)
    ordered = Counter()
    for content in contents:
        ordered[content["line"]] += content["quantity"]

    left_over = {}
    for line, identity in _identified_lines(session.cart):
        quantity = min(line.quantity, ordered[identity])
        if quantity:
            ordered[identity] -= quantity
            left_over[line.pk] = line.quantity - quantity

    # Gift cards and store credit stay with the order
    live_holds(order=order).update(checkout_session=None)
    try:
        with transaction.atomic():
            _empty_cart(session, order, left_over)
    except Exception:
        logger.exception(f"Could not clear the cart of order {order.order_number}")
    # Also if the cart could not be cleared: this order has nothing to do with it any more
    order.payment_intents.update(checkout_session=None)
    intent.checkout_session = None


def _empty_cart(session, order: Order, left_over: dict[int, int]) -> None:
    """
    Remove bought lines from a checkout's cart, and the checkout if nothing is left.

    Args:
        session: The checkout
        order: The order they are on
        left_over: How many units of each bought line stay in the cart
    """
    from catalog.services.stock_reservation import StockReservationService

    cart = session.cart
    for line in cart.items.filter(pk__in=left_over):
        left = left_over[line.pk]
        if left:
            _keep_rest_of_line(line, left)
            continue
        for part in line.component_items.all():
            StockReservationService.release_reservation(part)
        StockReservationService.release_reservation(line)
        line.delete()

    if cart.items.exists():
        cart.applied_vouchers.filter(voucher__uses__order=order).delete()
        cart.recalculate_voucher_discounts()
        session.refresh_from_db()
        session.recalculate_totals()
    else:
        cart.applied_vouchers.all().delete()
        session.delete()


def _keep_rest_of_line(line, left: int) -> None:
    """
    Reduce a cart line, and the parts of a bundle with it, to what was not bought.

    Not through CartService.update_item, which refuses if there is not enough stock for
    the rest. The customer hears that when they order it.
    """
    from catalog.services.stock_reservation import StockReservationService

    ordered_from = line.quantity
    for item in [*line.component_items.all(), line]:
        item.quantity = item.quantity * left // ordered_from
        item.save(update_fields=["quantity"])
        if item.stock_reservations.exists():
            StockReservationService.reserve_stock(item, item.quantity)


def find_finished_checkout(session_id) -> tuple[bool, PaymentIntent | None, str]:
    """
    Answer a request to pay for a checkout that is no longer there.

    Its payment arrived, or its order was placed, while the request waited.
    """
    intent = (
        PaymentIntent.objects.filter(
            metadata__checkout_session_id=str(session_id),
            created_at__gt=timezone.now() - timedelta(days=7),
        )
        .select_related("order", "provider_account__component")
        .order_by("-created_at")
        .first()
    )
    if intent and intent.status == "succeeded":
        refusal = refuse_after(Closing.PAID, intent.order)
        return False, refusal.paid_intent, refusal.message
    if intent and is_offline(intent):
        return True, intent, _("Payment intent created successfully")
    return False, None, _("This checkout is no longer active. Please start again from your cart.")


@transaction.atomic
def cancel_unpaid_order(order: Order, payment_closed: bool, cart=None) -> bool:
    """
    Cancel an unpaid order and give back what it holds.

    If it can still be paid, it does not give back its voucher uses. A payment that
    arrives then is recorded, and staff are told.

    Args:
        order: The order to cancel
        payment_closed: Whether it can no longer be paid
        cart: The cart it was placed from, if that is about to be ordered again. It gets
            the stock.

    Returns:
        False if it has been paid or cancelled in the meantime
    """
    order.refresh_from_db(from_queryset=Order.objects.select_for_update())
    if order.status not in NOT_SHIPPED or order.payment_status not in UNPAID:
        return False
    if not payment_closed:
        for intent in order.payment_intents.all():
            give_up_payment(intent)
    release_unpaid_order(order, payment_closed=payment_closed, cart=cart)
    order.status = "cancelled"
    order.payment_status = "cancelled"
    order.save(update_fields=["status", "payment_status", "updated_at"])
    logger.info(f"Cancelled unpaid order {order.order_number}")
    return True


def abandoned_orders():
    """
    Return unpaid orders from a checkout whose online payments have all expired.

    "Unpaid" alone says little: imported orders are unpaid for ever, and orders paid in
    cash or by bank transfer for days. So every payment of the order must have been
    started by a checkout that records what it is for, which none did before 1.9.1, and
    must have had a page or a form to pay on. Orders that staff have dealt with are theirs.

    A payment that was in progress and then failed need not expire first. Its checkout is
    gone, so the customer cannot come back to it. Debits can take weeks to fail.
    """
    from admin_api.models import AdminAPIAuditLog

    now = timezone.now()
    payments = PaymentIntent.objects.filter(order=OuterRef("pk"))
    left = Q(metadata__customer_left=True) | Q(
        metadata__in_progress_since__lt=(now - TIME_TO_TRY_AGAIN).isoformat()
    )
    over = left & Q(
        status__in=["requires_payment_method", "failed", "canceled"],
        checkout_session__isnull=True,
        metadata__has_key="in_progress_since",
    )
    without_form = [
        account.pk
        for account in PaymentProviderAccount.objects.select_related("component")
        if not _has_form(account)
    ]
    in_the_way = payments.filter(
        (Q(expires_at__gt=now) & ~over)
        | Q(status__in=["succeeded", *IN_PROGRESS])
        | Q(provider_intent_id="")
        | Q(client_secret="", checkout_url="", provider_account__in=without_form)
        | ~Q(metadata__has_key="checkout")
    )
    money = PaymentTransaction.objects.filter(order=OuterRef("pk")).exclude(
        transaction_type="authorize"
    )
    notes = OrderNote.objects.filter(order=OuterRef("pk"), author__isnull=False)
    changes = AdminAPIAuditLog.objects.filter(
        resource_type="order", resource_id=OuterRef("order_number")
    )
    return Order.objects.filter(
        Exists(payments),
        ~Exists(in_the_way),
        ~Exists(money),
        ~Exists(notes),
        ~Exists(changes),
        # Cancelled before, and set back to pending by staff
        ~Q(metadata__has_key="released"),
        status="pending",
        payment_status__in=UNPAID,
        migration_job__isnull=True,
        shipments__isnull=True,
        refunds__isnull=True,
    ).filter(Q(created_at__gt=now - ABANDONED_FOR) | Exists(payments.filter(over)))


def _in_progress_for(intent: PaymentIntent, time: timedelta) -> bool:
    """Whether a payment has been in progress for this long, or is one that takes time."""
    metadata = intent.metadata or {}
    since = metadata.get("in_progress_since")
    if since is None or metadata.get("customer_left"):
        return True
    return parse_datetime(since) < timezone.now() - time


def has_finished(intent: PaymentIntent) -> bool:
    """Whether the customer of a payment in progress is done, and does not wait for it."""
    return _in_progress_for(intent, BRIEF)


def customer_has_left(intent: PaymentIntent) -> bool:
    """Whether nobody can try again on the page if a payment in progress has failed."""
    return _in_progress_for(intent, TIME_TO_TRY_AGAIN)


def undecided_payments():
    """
    Return payments that the provider has to be asked about, because nobody else will.

    They have been in progress for hours, or were given up without being closed there. A
    webhook normally tells us how they end, but it can get lost. Or the customer closed the
    page while a card was being processed, so nobody has finished their checkout.
    """
    now = timezone.now()
    some_time_ago = Q(updated_at__lt=now - timedelta(hours=6))
    in_progress = Q(status__in=IN_PROGRESS, created_at__gt=now - timedelta(days=60))
    given_up = Q(
        status="canceled",
        metadata__has_key="still_payable",
        created_at__gt=now - ABANDONED_FOR,
    )
    unfinished = Q(
        checkout_session__isnull=False,
        metadata__has_key="contents",
        updated_at__lt=now - timedelta(minutes=2),
    )
    return PaymentIntent.objects.filter(
        (some_time_ago & (in_progress | given_up)) | (in_progress & unfinished),
        order__payment_status__in=[*UNPAID, "cancelled"],
    ).exclude(provider_intent_id="")


def cancel_abandoned_order(order: Order) -> bool:
    """Cancel an abandoned order if its provider confirms that it can no longer be paid."""
    with transaction.atomic():
        lock_checkout_of(order)
        if not abandoned_orders().filter(pk=order.pk).exists():
            return False
        if close_order_payments(order) is not Closing.CLOSED:
            return False
        # Staff may have accepted the order while we asked the provider
        Order.objects.select_for_update().get(pk=order.pk)
        if not abandoned_orders().filter(pk=order.pk).exists():
            return False
        cancelled = cancel_unpaid_order(order, payment_closed=True)
        if cancelled and OrderPlacement.objects.filter(order=order).exists():
            _tell_about_failed_payment(order)
        return cancelled


def _tell_about_failed_payment(order: Order) -> None:
    """Tell the customer and staff that a confirmed order is cancelled after all."""
    from email_system.signals import send_order_cancelled_email
    from email_system.utils.language import get_order_email_language

    OrderNote.objects.create(
        order=order,
        note=str(
            _(
                "This order had been confirmed to the customer, but the payment failed. It "
                "was cancelled, and the customer was told by email."
            )
        ),
    )
    with translation.override(get_order_email_language(order)):
        reason = str(_("Your payment could not be completed."))
    transaction.on_commit(lambda: send_order_cancelled_email(order, reason), robust=True)
