"""
POS Checkout API views.

Handles payment processing and order creation for POS transactions.
Creates Order directly from cart without the web checkout flow.
All endpoints require staff authentication, valid POS license, and an open shift.
"""

from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from djmoney.money import Money
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response

from admin_api.authentication import MobileTokenAuthentication
from core.api.api_descriptions import AUTH_REQUIRED, NO_OPEN_SHIFT, POS_LICENSE_REQUIRED
from pos_api.permissions import IsStaffUser, check_pos_permission
from pos_api.serializers.order import POSOrderSerializer
from pos_api.serializers.payment import (
    POSCardPaymentSerializer,
    POSCashPaymentSerializer,
    POSGiftCardPaymentSerializer,
    POSSplitTenderSerializer,
)
from pos_api.serializers.terminal_provider import POSTerminalCardPaymentSerializer
from pos_api.views.utils import get_open_shift, get_terminal


def _get_pos_order_language():
    """Get language for POS orders (uses site default since POS is merchant-facing)."""
    try:
        from core.models import SiteSettings

        return SiteSettings.get_settings().default_language or "en"
    except Exception:
        return "en"


def _resolve_customer(request):
    """Resolve optional customer_id from request data to the User the sale goes to.

    An account that can sign in but never confirmed its email gets no sale: the sale
    goes to the store's own record for that email instead (see customer_for_sale).
    """
    from django.contrib.auth import get_user_model

    from pos_api.views.customer import customer_for_sale

    User = get_user_model()

    customer_id = request.data.get("customer_id")
    if not customer_id:
        return None
    try:
        return customer_for_sale(User.objects.get(pk=customer_id))
    except User.DoesNotExist:
        return None


def _award_loyalty_points(order, customer_user):
    """
    Try to award loyalty points for this order. Non-blocking — never prevents a sale.
    Returns the number of points awarded, or 0.
    """
    if not customer_user:
        return 0
    try:
        member = customer_user.loyalty_member
        if not member or not member.is_active:
            return 0
        from loyalty.services.points_engine import PointsEngine

        engine = PointsEngine()
        txn = engine.award_order_points(order, member)
        return txn.points if txn else 0
    except Exception:
        return 0


def _get_loyalty_points_awarded(order):
    """Check if loyalty points were awarded for this order and return the amount."""
    try:
        from loyalty.models import LoyaltyTransaction

        txn = LoyaltyTransaction.objects.filter(
            related_object_type="order",
            related_object_id=str(order.id),
            transaction_type="earn",
        ).first()
        return txn.points if txn else 0
    except Exception:
        return 0


def _get_cart_for_checkout(user, paid_on_reader=False):
    """
    Get the user's cart and validate it has items the till may still sell.

    Args:
        user: The cashier
        paid_on_reader: The card reader has taken the money already. The sale then goes
            through whatever is in the cart, and the caller tells staff: refusing it
            would leave the customer charged for nothing.
    """
    from cart.services.cart_service import CartService

    cart = CartService.get_or_create_cart(user=user)
    items = cart.items.filter(parent_bundle__isnull=True)
    if not items.exists():
        return (
            None,
            None,
            Response(
                {
                    "success": False,
                    "error": {"code": "EMPTY_CART", "message": "Cart is empty."},
                },
                status=status.HTTP_400_BAD_REQUEST,
            ),
        )
    if not paid_on_reader:
        refusal = _refuse_unavailable(items)
        if refusal:
            return None, None, refusal
    return cart, items, None


def _unavailable_at_till(items):
    """
    Return the cart lines the till may no longer sell, each with the product's name.

    A product unpublished, deleted or made online-only after it went into the till's
    cart, or a variant switched off, would otherwise still be sold: the till does not run
    the web checkout's checks. Bundle and configurator parts are not checked: they sell
    as part of their line.
    """
    unavailable = []
    for item in items.select_related("product", "variant"):
        if not item.product.sellable_on("pos"):
            unavailable.append((item, str(item.product.name)))
        elif item.variant_id and not item.variant.is_active:
            unavailable.append((item, f"{item.product.name} - {item.variant.name}"))
    return unavailable


def _refuse_unavailable(items):
    """
    Refuse a sale with a line the till may no longer sell, naming the products.

    Before any payment is taken: on every tender at checkout, and before a card reader is
    asked for the money.

    Returns:
        A 400 response, or None when everything may be sold.
    """
    unavailable = _unavailable_at_till(items)
    if not unavailable:
        return None
    message = " ".join(
        str(
            _('"%(product)s" is no longer sold in store. Remove it from the sale.')
            % {"product": name}
        )
        for _item, name in unavailable
    )
    return Response(
        {
            "success": False,
            "error": {
                "code": "PRODUCT_UNAVAILABLE",
                "message": message,
                "cart_item_ids": [item.pk for item, _name in unavailable],
            },
        },
        status=status.HTTP_400_BAD_REQUEST,
    )


def _note_sold_unavailable(order, unavailable):
    """
    Tell staff a card-reader sale included products no longer sold in store.

    The reader had taken the money, so the sale went through. Returns the till's warning.
    """
    from orders.models import OrderNote

    note = str(
        _(
            "The card reader had already taken the payment when the till found that these "
            "products are no longer sold in store (unpublished, deleted, online only or a "
            "variant switched off): %(products)s. The sale went through. Check it."
        )
        % {"products": ", ".join(name for _item, name in unavailable)}
    )
    OrderNote.objects.create(order=order, note=note, is_customer_note=False)
    return {"code": "PRODUCT_UNAVAILABLE", "message": note}


def _refuses_vouchers(view):
    """
    Answer a voucher that can't be used on the sale with a 400, naming it.

    record_till_voucher_use raises inside the sale's transaction, so nothing of the sale
    is kept: no order, stock or gift card debit.
    """
    import functools

    from cart.services.checkout_service import VoucherNoLongerValid

    @functools.wraps(view)
    def wrapper(request, *args, **kwargs):
        try:
            return view(request, *args, **kwargs)
        except VoucherNoLongerValid as refused:
            message = _("%(reason)s Remove it from the sale.") % {"reason": refused}
            return Response(
                {"success": False, "error": {"code": "VOUCHER_INVALID", "message": str(message)}},
                status=status.HTTP_400_BAD_REQUEST,
            )

    return wrapper


def _note_voucher_problems(order, problems):
    """
    Tell staff a card-reader sale used a voucher it should not have.

    The reader had taken the money, so the sale and the voucher's use stand. Returns the
    till's warning.
    """
    from orders.models import OrderNote

    note = str(
        _(
            "The card reader had already taken the payment when the till found that a "
            "voucher on this sale could not be used: %(problems)s Its use is recorded. "
            "Check the sale."
        )
        % {"problems": " ".join(problems)}
    )
    OrderNote.objects.create(order=order, note=note, is_customer_note=False)
    return {"code": "VOUCHER_INVALID", "message": note}


def _confirm_reader_payment(provider_instance, provider_payment_id, terminal=None, currency=None):
    """
    Ask the provider whether a card reader payment succeeded, and what it took.

    An SDK reader (Stripe Terminal) is asked through capture_payment_intent. A cloud
    reader (Adyen, Square, SumUp, Zettle, Revolut) implements check_payment_status
    instead, and its payment counts only once its status is "succeeded".

    Returns:
        (refusal, taken, result): a response refusing the sale, or None; the amount the
        provider says was taken, or None when it does not say; and its whole answer.
    """
    import logging

    cloud = getattr(provider_instance, "integration_mode", "sdk") == "cloud"
    try:
        if cloud:
            result = provider_instance.check_payment_status(provider_payment_id)
        else:
            result = provider_instance.capture_payment_intent(provider_payment_id)
    except Exception:
        # The provider's own words stay in the log: they can carry its internals
        logging.getLogger(__name__).exception("Terminal card verification error")
        return (
            Response(
                {
                    "success": False,
                    "error": {
                        "code": "VERIFICATION_ERROR",
                        "message": "Could not verify the card reader payment.",
                    },
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            ),
            None,
            {},
        )
    if not result.get("success") or (cloud and result.get("status") != "succeeded"):
        return (
            Response(
                {
                    "success": False,
                    "error": {
                        "code": "PAYMENT_NOT_CONFIRMED",
                        "message": f"Terminal payment not confirmed: {result.get('status', 'unknown')}",
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            ),
            None,
            {},
        )
    # A payment raised for another till, or in another currency, does not pay this sale.
    # Checked as far as the provider says: one that reports neither is not checked.
    paid_in = str(result.get("currency") or "").upper()
    made_on = (result.get("metadata") or {}).get("terminal_uuid")
    if (currency and paid_in and paid_in != str(currency).upper()) or (
        terminal is not None and made_on and str(made_on) != str(terminal.uuid)
    ):
        return (
            Response(
                {
                    "success": False,
                    "error": {
                        "code": "PAYMENT_MISMATCH",
                        "message": "This card reader payment was made for another till or in another currency.",
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            ),
            None,
            {},
        )
    # A provider that does not say what it took leaves the amount unchecked
    taken = Decimal(str(result["amount"])) if result.get("amount") is not None else None
    return None, taken, result


def _reader_payment_used(payment_ids):
    """The till payment that already used one of these reader payment ids, or None."""
    from pos_app.models import POSPayment

    ids = [pid for pid in payment_ids if pid]
    if not ids:
        return None
    return POSPayment.objects.filter(provider_payment_id__in=ids).select_related("order").first()


def _payment_already_used():
    return Response(
        {
            "success": False,
            "error": {
                "code": "PAYMENT_ALREADY_USED",
                "message": "This card reader payment has already paid for another sale.",
            },
        },
        status=status.HTTP_409_CONFLICT,
    )


def _answer_used_reader_payment(request, terminal, used):
    """
    Answer a sale that brings a card reader payment some sale already used.

    The till sending the same sale again, after losing the first answer (same till and
    cashier, and its cart cleared by the first), gets that sale back. Anything else is
    another sale trying to be paid with the same money, and is refused.
    """
    from cart.services.cart_service import CartService

    order = used.order
    retry = (
        order.pos_terminal_id == terminal.pk
        and order.cashier_id == request.user.pk
        and not CartService.get_or_create_cart(user=request.user).items.exists()
    )
    if retry:
        return Response(
            {"success": True, "order": _serialize_order(order), "already_recorded": True}
        )
    return _payment_already_used()


def _lock_reader_payments(payment_ids):
    """
    Lock these reader payment ids until the sale's transaction ends, and refuse used ones.

    Two requests bringing the same new id would both find it unused; the lock makes the
    second wait for the first and then see it. The unique index on
    POSPayment.provider_payment_id stands behind it.
    """
    from pos_api.views.sync import _advisory_xact_lock

    for pid in sorted({pid for pid in payment_ids if pid}):
        _advisory_xact_lock(f"pos_reader_payment:{pid}")
    if _reader_payment_used(payment_ids) is not None:
        raise _ReaderNotConfirmed(_payment_already_used())


class _ReaderNotConfirmed(Exception):
    """A card reader payment did not go through: the sale is rolled back and refused."""

    def __init__(self, response):
        super().__init__("card reader payment not confirmed")
        self.response = response


def _note_card_not_charged(order, gc_pmt, problem, currency):
    """
    Tell staff a split's gift card could not pay, after the card reader took its money.

    Returns the till's warning.
    """
    from orders.models import OrderNote

    note = str(
        _(
            "Gift card %(card)s could not pay its %(amount)s of this split payment "
            "(%(problem)s). The card reader had already taken its payment, so the sale went "
            "through, partly paid. Collect the %(amount)s from the customer."
        )
        % {
            "card": "\u2022\u2022\u2022\u2022" + gc_pmt["code"][-4:],
            "amount": Money(gc_pmt["amount"], currency),
            "problem": problem,
        }
    )
    OrderNote.objects.create(order=order, note=note, is_customer_note=False)
    return {"code": "GIFT_CARD_SHORTFALL", "message": note}


def _note_reader_amount(order, taken, total, currency, leg=False):
    """
    Tell staff the card reader took another amount than it was asked for.

    Less leaves the order partly paid, to collect the rest; more is to be refunded.
    ``total`` is the sale's total, or with ``leg`` what a split put on the card.
    Returns the till's warning.
    """
    from orders.models import OrderNote

    if taken < total and leg:
        text = _(
            "The card reader took %(taken)s, less than the %(total)s put on the card in this "
            "split payment, so the order is only partly paid. Collect the %(rest)s still owed."
        )
    elif taken < total:
        text = _(
            "The card reader took %(taken)s, less than the total of %(total)s, so the order "
            "is only partly paid. Collect the %(rest)s still owed."
        )
    elif leg:
        text = _(
            "The card reader took %(taken)s, more than the %(total)s put on the card in this "
            "split payment. Refund the %(rest)s the customer paid too much."
        )
    else:
        text = _(
            "The card reader took %(taken)s, more than the total of %(total)s. Refund the "
            "%(rest)s the customer paid too much."
        )
    note = str(
        text
        % {
            "taken": Money(taken, currency),
            "total": Money(total, currency),
            "rest": Money(abs(total - taken), currency),
        }
    )
    OrderNote.objects.create(order=order, note=note, is_customer_note=False)
    return {"code": "READER_AMOUNT_MISMATCH", "message": note}


def _to_decimal(value):
    """
    Safely convert a value to Decimal.
    Handles Money objects, Decimals, floats, strings, and formatted currency strings.
    """
    import re

    if value is None:
        return Decimal("0")
    # Money object - use .amount attribute
    if hasattr(value, "amount"):
        return Decimal(str(value.amount))
    # Already a Decimal
    if isinstance(value, Decimal):
        return value
    # String that might be formatted (e.g., "$42.00", "€1,234.56", "42.00")
    if isinstance(value, str):
        # Strip thousand separators, then extract numeric portion
        cleaned = value.replace(",", "")
        match = re.search(r"-?\d+\.?\d*", cleaned)
        if match:
            return Decimal(match.group())
        return Decimal("0")
    # Float or int
    return Decimal(str(value))


def _calculate_payable_total(cart, cart_items, terminal):
    """Return the total the customer must pay at POS, from the one till price.

    Returns ``(subtotal, discount, tax_amount, payable_total)``: the lines, everything
    taken off them (manual discounts and vouchers), tax, and what is charged. See
    pos_app.services.till_pricing: every payment path validates and collects against
    it, and _create_pos_order records it, so tendered checks, change, POSPayment
    amounts and shift totals all agree with the order.
    """
    from pos_app.services.till_pricing import price_till_cart

    price = price_till_cart(cart, cart_items, terminal)
    return price.subtotal, price.discount, price.tax, price.total


def _record_shift_sale(shift, amount):
    """Add one sale to the shift totals under a row lock to avoid lost updates.

    Must be called inside an open ``transaction.atomic`` block. Reloads the shift
    with ``select_for_update`` so concurrent checkouts cannot overwrite each
    other's running totals.
    """
    from pos_app.models import POSShift

    locked_shift = POSShift.objects.select_for_update().get(pk=shift.pk)
    locked_shift.total_sales = (locked_shift.total_sales or Decimal("0")) + amount
    locked_shift.total_transactions = (locked_shift.total_transactions or 0) + 1
    locked_shift.save(update_fields=["total_sales", "total_transactions"])


@transaction.atomic
def _create_pos_order(
    request,
    cart,
    cart_items,
    terminal,
    shift,
    tax_amount=None,
    customer_user=None,
    currency=None,
    amount_paid=None,
):
    """
    Create an Order from the POS cart.

    Args:
        amount_paid: What was really taken, when it is not the total. Less makes the
            order partly paid.

    Returns the created Order instance.
    """
    from djmoney.money import Money

    from orders.models import Order, OrderItem

    if not currency:
        currency = terminal.effective_currency
    order_user = customer_user or request.user

    # The same price the caller validated and collected against (see
    # _calculate_payable_total), manual discounts included.
    subtotal, discount, tax_amount, total = _calculate_payable_total(cart, cart_items, terminal)
    paid = total if amount_paid is None else amount_paid

    from core.license import is_sandbox_mode

    order = Order(
        user=order_user,
        email=order_user.email or request.user.email,
        status="processing",
        channel="pos",
        pos_terminal=terminal,
        cashier=request.user,
        subtotal=Money(subtotal, currency),
        tax_amount=Money(tax_amount, currency),
        shipping_cost=Money(0, currency),
        discount_amount=Money(discount, currency),
        total_amount=Money(total, currency),
        payment_status="paid" if paid >= total else "partially_paid",
        paid_at=timezone.now() if paid >= total else None,
        amount_paid=Money(paid, currency),
        shipping_name=order_user.get_full_name() or "Walk-in Customer",
        shipping_address1="In-store purchase",
        shipping_city="",
        shipping_state="",
        shipping_postal_code="",
        shipping_country="",
        is_test_order=is_sandbox_mode(),
        language=_get_pos_order_language(),
    )
    order.save()

    # Create order items from cart
    for item in cart_items:
        unit_price = (
            item.unit_price.amount
            if hasattr(item.unit_price, "amount")
            else Decimal(str(item.unit_price))
        )
        line_total = (
            item.total_price.amount
            if hasattr(item.total_price, "amount")
            else Decimal(str(item.total_price))
        )

        OrderItem.objects.create(
            order=order,
            product=item.product,
            variant=item.variant,
            product_name=str(item.product.name),
            variant_name=item.variant.name if item.variant else "",
            sku=(item.variant.sku if item.variant and item.variant.sku else item.product.sku) or "",
            quantity=item.quantity,
            unit_price=Money(unit_price, currency),
            total_price=Money(line_total, currency),
            # Without this an in-store gift card sale mints nothing: issuance
            # reads OrderItem.gift_card_data and refuses to create a card with
            # no recipient. POS builds its own OrderItems rather than going
            # through CheckoutService, so the web path's copy does not cover it.
            gift_card_data=item.gift_card_data,
        )

    # Allocate stock from terminal's warehouse
    _allocate_pos_stock(cart_items, terminal.warehouse_id)

    return order


def _allocate_pos_stock(cart_items, warehouse_id):
    """
    Fulfill stock from the terminal's warehouse for POS items.

    POS items leave the warehouse immediately at sale time.
    If a cart-level stock reservation exists, converts it to fulfillment.
    Otherwise, does direct fulfillment with proper row-level locking.
    """
    import logging

    from django.db.models import F

    from catalog.models import StockItem, Warehouse
    from catalog.services.stock_reservation import StockReservationService

    logger = logging.getLogger(__name__)
    warehouse = Warehouse.objects.get(pk=warehouse_id)

    for item in cart_items:
        if not item.product.track_inventory:
            continue

        # Try reservation-based fulfillment first
        converted = StockReservationService.convert_pos_reservation_to_fulfillment(
            cart_item=item,
            warehouse=warehouse,
        )
        if converted:
            continue

        # No reservation — direct fulfillment with proper locking
        try:
            stock_query = StockItem.objects.select_for_update().filter(
                product=item.product,
                warehouse_id=warehouse_id,
            )
            if item.variant:
                stock_query = stock_query.filter(variant=item.variant)
            else:
                stock_query = stock_query.filter(variant__isnull=True)

            stock = stock_query.get()

            if stock.available < item.quantity:
                # POS policy: never block a sale due to stock. Log warning and
                # allow on_hand to go negative. Negative stock is reconciled
                # during inventory counts. This prevents lost sales when stock
                # records are inaccurate (common in retail environments).
                logger.warning(
                    f"Insufficient stock for POS sale: {item.product.sku} "
                    f"at warehouse {warehouse_id} "
                    f"(need {item.quantity}, available {stock.available})"
                )

            StockItem.objects.filter(pk=stock.pk).update(on_hand=F("on_hand") - item.quantity)

        except StockItem.DoesNotExist:
            logger.warning(
                f"No stock record for {item.product.sku} "
                f"(variant: {item.variant}) at warehouse {warehouse_id}"
            )


def _get_refund_methods(order):
    """Build available refund methods: order's payments (suggested) + other POS methods."""
    from pos_app.models import POSPayment

    methods = []
    seen = set()

    # 1. Order's original POS payments (suggested/default)
    for p in order.pos_payments.all():
        if p.method not in seen:
            methods.append(
                {
                    "key": p.method,
                    "label": p.get_method_display(),
                    "suggested": True,
                    "has_provider": bool(p.provider_payment_id),
                    "card_last_four": p.card_last_four or "",
                }
            )
            seen.add(p.method)

    # 2. Web payment transactions (for web orders returned at POS)
    if order.channel == "web":
        from payment_providers.models import PaymentTransaction

        for t in PaymentTransaction.objects.filter(
            order=order, transaction_type="charge", status="completed"
        ).select_related("provider_account__component"):
            key = f"provider_{t.provider_account.component.slug}"
            if key not in seen:
                methods.append(
                    {
                        "key": key,
                        "label": t.provider_account.display_name
                        or t.provider_account.component.name,
                        "suggested": True,
                        "has_provider": True,
                        "card_last_four": t.payment_method_last4 or "",
                    }
                )
                seen.add(key)

    # 3. Other standard POS methods as alternatives
    for value, label in POSPayment.PAYMENT_METHODS:
        if value not in seen:
            methods.append(
                {
                    "key": value,
                    "label": str(label),
                    "suggested": False,
                    "has_provider": False,
                }
            )
            seen.add(value)

    return methods


def _serialize_order(order):
    """Build POS order response dict."""
    currency = str(order.total_amount.currency)

    items = []
    for item in order.items.all():
        items.append(
            {
                "id": item.id,
                "product_name": item.product_name,
                "variant_name": item.variant_name,
                "sku": item.sku,
                "quantity": item.quantity,
                "unit_price": str(item.unit_price.amount),
                "line_total": str(item.total_price.amount),
            }
        )

    payments = []
    for p in order.pos_payments.all():
        payments.append(
            {
                "id": p.id,
                "method": p.method,
                "method_display": p.get_method_display(),
                "amount": str(p.amount.amount) if hasattr(p.amount, "amount") else str(p.amount),
                "amount_tendered": str(p.amount_tendered.amount)
                if p.amount_tendered and hasattr(p.amount_tendered, "amount")
                else None,
                "change_given": str(p.change_given.amount)
                if p.change_given and hasattr(p.change_given, "amount")
                else None,
                "card_last_four": p.card_last_four or "",
                "card_brand": p.card_brand or "",
                "has_provider": bool(p.provider_payment_id),
            }
        )

    # Web order payment transactions (for return/refund scenarios)
    web_payments = []
    if order.channel == "web":
        from payment_providers.models import PaymentTransaction

        txns = PaymentTransaction.objects.filter(
            order=order, transaction_type="charge", status="completed"
        ).select_related("provider_account__component")
        for t in txns:
            web_payments.append(
                {
                    "id": t.id,
                    "provider_name": t.provider_account.display_name
                    or t.provider_account.component.name,
                    "provider_slug": t.provider_account.component.slug,
                    "amount": str(t.amount.amount)
                    if hasattr(t.amount, "amount")
                    else str(t.amount),
                    "last4": t.payment_method_last4 or "",
                    "provider_transaction_id": t.provider_transaction_id,
                    "can_refund": True,
                }
            )

    # Refund history
    refunds = []
    if hasattr(order, "refunds"):
        for r in order.refunds.all():
            if r.status != "completed":  # the till shows each of these as money that went back
                continue
            refunds.append(
                {
                    "id": r.id,
                    "refund_type": r.refund_type,
                    "refund_method": r.refund_method,
                    "refund_method_display": r.refund_method_display,
                    "reason": r.reason,
                    "total_amount": str(r.total_amount.amount),
                    "items": r.items_json,
                    "created_at": r.created_at.isoformat(),
                    "processed_by": r.processed_by.get_full_name() if r.processed_by else None,
                }
            )

    # Available refund methods (original payments suggested, plus other POS methods)
    available_refund_methods = _get_refund_methods(order)

    data = {
        "id": order.id,
        "order_number": order.order_number,
        "status": order.status,
        "payment_status": order.payment_status,
        "channel": order.channel,
        "items": items,
        "payments": payments,
        "subtotal": str(order.subtotal.amount),
        "tax_amount": str(order.tax_amount.amount),
        "discount_amount": str(order.discount_amount.amount),
        "total": str(order.total_amount.amount),
        "currency": currency,
        "customer_name": order.user.get_full_name() if order.user else None,
        "customer_email": order.email or None,
        "cashier_name": order.cashier.get_full_name() if order.cashier else None,
        "terminal_name": order.pos_terminal.name if order.pos_terminal else None,
        "created_at": order.created_at.isoformat(),
        "refunds": refunds,
        "available_refund_methods": available_refund_methods,
    }
    if web_payments:
        data["web_payments"] = web_payments

    return data


@extend_schema(
    summary=_("Process cash payment"),
    description=_(
        "Complete a POS transaction with cash payment. Validates that the amount "
        "tendered covers the order total and calculates change. "
        "Creates an Order with channel='pos' and a POSPayment record. "
        "Requires an open shift on the terminal. "
        "Requires staff authentication and valid POS license."
    ),
    request=POSCashPaymentSerializer,
    responses={
        200: POSOrderSerializer,
        400: OpenApiResponse(description=_("Empty cart or insufficient cash tendered")),
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=POS_LICENSE_REQUIRED),
        409: OpenApiResponse(description=NO_OPEN_SHIFT),
    },
    tags=["POS - Checkout"],
)
@api_view(["POST"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
@_refuses_vouchers
def checkout_cash(request):
    """Process a cash payment for the current cart."""
    from cart.services.cart_service import CartService
    from pos_app.models import POSPayment
    from pos_app.services.voucher_usage import record_till_voucher_use

    terminal, err = get_terminal(request)
    if err:
        return err
    shift, err = get_open_shift(request, terminal)
    if err:
        return err

    serializer = POSCashPaymentSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    amount_tendered = serializer.validated_data["amount_tendered"]

    cart, cart_items, err = _get_cart_for_checkout(request.user)
    if err:
        return err

    _, _, tax_amount, order_total = _calculate_payable_total(cart, cart_items, terminal)

    if amount_tendered < order_total:
        return Response(
            {
                "success": False,
                "error": {
                    "code": "INSUFFICIENT_PAYMENT",
                    "message": f"Amount tendered ({amount_tendered}) is less than total ({order_total}).",
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    change = amount_tendered - order_total
    currency = terminal.effective_currency

    customer_user = _resolve_customer(request)

    with transaction.atomic():
        order = _create_pos_order(
            request,
            cart,
            cart_items,
            terminal,
            shift,
            tax_amount=tax_amount,
            customer_user=customer_user,
            currency=currency,
        )
        record_till_voucher_use(cart, order, customer_user, ["cash"])

        POSPayment.objects.create(
            order=order,
            shift=shift,
            method="cash",
            amount=order_total,
            amount_tendered=amount_tendered,
            change_given=change,
        )

        _record_shift_sale(shift, order_total)

        CartService.clear_cart(cart)

    # Award loyalty points after commit (non-blocking)
    loyalty_pts = _award_loyalty_points(order, customer_user)

    resp = {
        "success": True,
        "order": _serialize_order(order),
        "change_given": str(change),
    }
    if loyalty_pts:
        resp["loyalty_points_earned"] = loyalty_pts
    return Response(resp)


@extend_schema(
    summary=_("Process card payment"),
    description=_(
        "Complete a POS transaction with card payment. Card processing is assumed "
        "to be handled by an external card terminal. This endpoint records the "
        "card reference and last four digits. "
        "Requires an open shift on the terminal. "
        "Requires staff authentication and valid POS license."
    ),
    request=POSCardPaymentSerializer,
    responses={
        200: POSOrderSerializer,
        400: OpenApiResponse(description=_("Empty cart")),
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=POS_LICENSE_REQUIRED),
        409: OpenApiResponse(description=NO_OPEN_SHIFT),
    },
    tags=["POS - Checkout"],
)
@api_view(["POST"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
@_refuses_vouchers
def checkout_card(request):
    """Process a card payment for the current cart."""
    from cart.services.cart_service import CartService
    from pos_app.models import POSPayment
    from pos_app.services.voucher_usage import record_till_voucher_use

    terminal, err = get_terminal(request)
    if err:
        return err
    shift, err = get_open_shift(request, terminal)
    if err:
        return err

    serializer = POSCardPaymentSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    cart, cart_items, err = _get_cart_for_checkout(request.user)
    if err:
        return err

    _, _, tax_amount, order_total = _calculate_payable_total(cart, cart_items, terminal)
    currency = terminal.effective_currency

    customer_user = _resolve_customer(request)

    with transaction.atomic():
        order = _create_pos_order(
            request,
            cart,
            cart_items,
            terminal,
            shift,
            tax_amount=tax_amount,
            customer_user=customer_user,
            currency=currency,
        )
        record_till_voucher_use(cart, order, customer_user, ["card"])

        POSPayment.objects.create(
            order=order,
            shift=shift,
            method="card",
            amount=order_total,
            card_last_four=data.get("card_last_four", ""),
            card_reference=data.get("card_reference", ""),
        )

        _record_shift_sale(shift, order_total)

        CartService.clear_cart(cart)

    loyalty_pts = _award_loyalty_points(order, customer_user)

    resp = {"success": True, "order": _serialize_order(order)}
    if loyalty_pts:
        resp["loyalty_points_earned"] = loyalty_pts
    return Response(resp)


@extend_schema(
    summary=_("Check gift card balance"),
    description=_(
        "Check the balance of a gift card for POS checkout. "
        "Returns the current balance if valid, or an error message if invalid. "
        "Requires staff authentication."
    ),
    request={
        "application/json": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "Gift card code"},
            },
            "required": ["code"],
        }
    },
    responses={
        200: OpenApiResponse(description=_("Gift card balance info")),
        400: OpenApiResponse(description=_("Invalid gift card or missing code")),
    },
    tags=["POS - Checkout"],
)
@api_view(["POST"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
def check_gift_card_balance(request):
    """Check gift card balance for POS checkout."""
    from catalog.services.gift_card_service import GiftCardService
    from pos_api.views.utils import get_terminal_currency

    err = check_pos_permission(request, "pos_gift_card_balance")
    if err:
        return err

    code = (request.data.get("code") or "").strip().upper()
    if not code:
        return Response(
            {"success": False, "error": "Gift card code is required"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        currency = get_terminal_currency(request)
        is_valid, balance_or_error = GiftCardService.validate_card(code, currency)
        if not is_valid:
            return Response(
                {"success": False, "error": balance_or_error},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "success": True,
                "code": code,
                "balance": str(balance_or_error),
                "currency": currency,
            }
        )
    except Exception as e:
        return Response(
            {"success": False, "error": str(e)},
            status=status.HTTP_400_BAD_REQUEST,
        )


@extend_schema(
    summary=_("Process gift card payment"),
    description=_(
        "Complete a POS transaction using a gift card. Validates the gift card "
        "has sufficient balance. If the gift card balance is less than the order "
        "total, use the split tender endpoint instead. "
        "Requires an open shift on the terminal. "
        "Requires staff authentication and valid POS license."
    ),
    request=POSGiftCardPaymentSerializer,
    responses={
        200: POSOrderSerializer,
        400: OpenApiResponse(
            description=_("Empty cart, invalid gift card, or insufficient balance")
        ),
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=POS_LICENSE_REQUIRED),
        409: OpenApiResponse(description=NO_OPEN_SHIFT),
    },
    tags=["POS - Checkout"],
)
@api_view(["POST"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
@_refuses_vouchers
def checkout_gift_card(request):
    """Process a gift card payment for the current cart."""
    from cart.services.cart_service import CartService
    from catalog.models import GiftCardTransaction
    from catalog.services.gift_card_service import GiftCardService
    from pos_app.models import POSPayment
    from pos_app.services.voucher_usage import record_till_voucher_use

    terminal, err = get_terminal(request)
    if err:
        return err
    shift, err = get_open_shift(request, terminal)
    if err:
        return err

    serializer = POSGiftCardPaymentSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    gift_card_code = data["gift_card_code"]
    payment_amount = data.get("amount")

    cart, cart_items, err = _get_cart_for_checkout(request.user)
    if err:
        return err

    _, _, tax_amount, order_total = _calculate_payable_total(cart, cart_items, terminal)
    currency = terminal.effective_currency

    # A gift card cannot buy another gift card. POS never calls
    # GiftCardTenderService.authorize_for_session, where the web path enforces
    # this, so without an explicit check the till would sell a gift card paid
    # for with another gift card — converting a traceable instrument into a
    # fresh one with a reset expiry and no chain back to the original purchase.
    if GiftCardService.cart_contains_gift_card(cart.items):
        return Response(
            {
                "success": False,
                "error": {
                    "code": "GIFT_CARD_CANNOT_BUY_GIFT_CARD",
                    "message": "A gift card cannot be used to buy another gift card.",
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Validate gift card
    try:
        gc_valid, gc_balance = GiftCardService.validate_card(gift_card_code, currency)
    except Exception:
        return Response(
            {
                "success": False,
                "error": {"code": "GIFT_CARD_INVALID", "message": "Invalid gift card code."},
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not gc_valid:
        return Response(
            {
                "success": False,
                "error": {
                    "code": "GIFT_CARD_INVALID",
                    # Why: expired, used up, or in another currency than the till's
                    "message": str(gc_balance),
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    # A single gift-card tender must settle the exact order total: only that
    # amount is recorded as payment, so redeeming more would silently consume
    # stored value. Partial gift-card payments go through split tender.
    if payment_amount is not None and payment_amount != order_total:
        return Response(
            {
                "success": False,
                "error": {
                    "code": "INVALID_PAYMENT_AMOUNT",
                    "message": "Gift card amount must equal the order total. Use split tender for partial payments.",
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )
    charge_amount = order_total
    if charge_amount > gc_balance:
        return Response(
            {
                "success": False,
                "error": {
                    "code": "INSUFFICIENT_BALANCE",
                    "message": f"Gift card balance ({gc_balance}) is less than amount ({charge_amount}). Use split tender.",
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    customer_user = _resolve_customer(request)

    try:
        with transaction.atomic():
            # The card first, then the order and its stock: the same order as a split
            # payment, so that two till sales can't lock them the other way round. A
            # failure later in this block gives the card its money back.
            # As Money in the till's currency, so that a card in another is refused
            ledger, problem = GiftCardService.charge(gift_card_code, Money(charge_amount, currency))
            if ledger is None:
                raise ValueError(problem)

            order = _create_pos_order(
                request,
                cart,
                cart_items,
                terminal,
                shift,
                tax_amount=tax_amount,
                customer_user=customer_user,
                currency=currency,
            )
            GiftCardTransaction.objects.filter(pk=ledger.pk).update(order=order)
            record_till_voucher_use(cart, order, customer_user, ["gift_card"])

            POSPayment.objects.create(
                order=order,
                shift=shift,
                method="gift_card",
                amount=order_total,
                gift_card_code=gift_card_code,
            )

            _record_shift_sale(shift, order_total)

            CartService.clear_cart(cart)
    except ValueError as e:
        return Response(
            {
                "success": False,
                "error": {"code": "GIFT_CARD_DEDUCT_FAILED", "message": str(e)},
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    loyalty_pts = _award_loyalty_points(order, customer_user)

    resp = {"success": True, "order": _serialize_order(order)}
    if loyalty_pts:
        resp["loyalty_points_earned"] = loyalty_pts
    return Response(resp)


@extend_schema(
    summary=_("Process split tender payment"),
    description=_(
        "Complete a POS transaction using multiple payment methods (split tender). "
        "The total of all payments must cover the order total. Change is calculated "
        "on the last cash payment if the total exceeds the order amount. "
        "Requires an open shift on the terminal. "
        "Requires staff authentication and valid POS license."
    ),
    request=POSSplitTenderSerializer,
    responses={
        200: POSOrderSerializer,
        400: OpenApiResponse(description=_("Empty cart, invalid payments, or insufficient total")),
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=POS_LICENSE_REQUIRED),
        409: OpenApiResponse(description=NO_OPEN_SHIFT),
    },
    tags=["POS - Checkout"],
)
@api_view(["POST"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
@_refuses_vouchers
def checkout_split(request):
    """Process a split tender payment for the current cart."""
    from cart.services.cart_service import CartService
    from catalog.models import GiftCardTransaction
    from catalog.services.gift_card_service import GiftCardService
    from payment_providers.services.tender_holds import lock_gift_cards
    from pos_app.models import POSPayment
    from pos_app.services.voucher_usage import record_till_voucher_use

    terminal, err = get_terminal(request)
    if err:
        return err
    shift, err = get_open_shift(request, terminal)
    if err:
        return err

    serializer = POSSplitTenderSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    payments_data = serializer.validated_data["payments"]

    # One reader payment pays for one leg of one sale
    reader_ids = [
        p.get("provider_payment_id", "") for p in payments_data if p["method"] == "terminal_card"
    ]
    if len({pid for pid in reader_ids if pid}) < len([pid for pid in reader_ids if pid]):
        return Response(
            {
                "success": False,
                "error": {
                    "code": "DUPLICATE_PAYMENT_ID",
                    "message": "The same card reader payment is given for two legs of this sale.",
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )
    used = _reader_payment_used(reader_ids)
    if used is not None:
        return _answer_used_reader_payment(request, terminal, used)

    # A card reader leg has taken its money already (see _get_cart_for_checkout), but only
    # a reader whose provider confirms it counts. With no reader provider, or the manual
    # one, the leg is the till's word, and the sale is checked like a manual card's.
    reader = None
    if reader_ids:
        from pos_api.views.terminal_provider import _get_provider_instance

        provider_instance, provider_account, provider_err = _get_provider_instance(terminal)
        if provider_err:
            return provider_err
        if provider_instance and provider_account and provider_account.provider_key != "manual":
            reader = provider_instance
    paid_on_reader = reader is not None
    cart, cart_items, err = _get_cart_for_checkout(request.user, paid_on_reader=paid_on_reader)
    if err:
        return err
    unavailable = _unavailable_at_till(cart_items) if paid_on_reader else []

    _, _, tax_amount, order_total = _calculate_payable_total(cart, cart_items, terminal)
    currency = terminal.effective_currency

    # Every tender must be a positive amount. A negative leg could otherwise be
    # offset by a larger positive one and still pass the aggregate check, writing
    # negative POSPayment ledger entries.
    for pmt in payments_data:
        if Decimal(str(pmt["amount"])) <= 0:
            return Response(
                {
                    "success": False,
                    "error": {
                        "code": "INVALID_PAYMENT_AMOUNT",
                        "message": "Each payment amount must be greater than zero.",
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

    # Validate total payments cover order
    payment_sum = sum(Decimal(str(p["amount"])) for p in payments_data)
    if payment_sum < order_total:
        return Response(
            {
                "success": False,
                "error": {
                    "code": "INSUFFICIENT_PAYMENT",
                    "message": f"Total payments ({payment_sum}) do not cover order total ({order_total}).",
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Over-tender is only valid as cash change. The overage is deducted from the
    # last cash payment, so that payment must exist and be large enough to absorb
    # it; otherwise the recorded tenders would not sum to the order total (e.g. an
    # over-paid card would be recorded as a negative cash leg).
    overage = payment_sum - order_total
    if overage > 0:
        last_cash_amount = None
        for pmt in payments_data:
            if pmt["method"] == "cash":
                last_cash_amount = Decimal(str(pmt["amount"]))
        if last_cash_amount is None or last_cash_amount < overage:
            return Response(
                {
                    "success": False,
                    "error": {
                        "code": "OVERPAYMENT_NOT_ALLOWED",
                        "message": "Over-tender is only allowed as cash change, and the cash payment must cover the excess.",
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

    # Same rule as the single gift card path — see checkout_gift_card.
    if any(p["method"] == "gift_card" for p in payments_data):
        from catalog.services.gift_card_service import GiftCardService

        if GiftCardService.cart_contains_gift_card(cart.items):
            return Response(
                {
                    "success": False,
                    "error": {
                        "code": "GIFT_CARD_CANNOT_BUY_GIFT_CARD",
                        "message": "A gift card cannot be used to buy another gift card.",
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

    # Pre-validate all gift card payments before creating order
    gift_card_payments = []
    for pmt_index, pmt in enumerate(payments_data):
        if pmt["method"] == "gift_card":
            gc_code = (pmt.get("gift_card_code") or "").strip().upper()
            gc_amount = Decimal(str(pmt["amount"]))
            if paid_on_reader:
                # The reader may have the customer's money already: a card that can't
                # pay is not refused here but left owing when it is charged below.
                gift_card_payments.append({"leg": pmt_index, "code": gc_code, "amount": gc_amount})
                continue
            if not gc_code:
                return Response(
                    {
                        "success": False,
                        "error": {
                            "code": "MISSING_GIFT_CARD_CODE",
                            "message": "Gift card code is required for gift card payments.",
                        },
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            try:
                gc_valid, gc_balance = GiftCardService.validate_card(gc_code, currency)
            except Exception:
                gc_valid = False
                gc_balance = "Invalid gift card code."
            if not gc_valid:
                return Response(
                    {
                        "success": False,
                        "error": {
                            "code": "GIFT_CARD_INVALID",
                            "message": f"Gift card {gc_code}: {gc_balance}",
                        },
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if gc_amount > gc_balance:
                return Response(
                    {
                        "success": False,
                        "error": {
                            "code": "INSUFFICIENT_BALANCE",
                            "message": f"Gift card {gc_code} balance ({gc_balance}) is less than payment amount ({gc_amount}).",
                        },
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            gift_card_payments.append({"leg": pmt_index, "code": gc_code, "amount": gc_amount})

    customer_user = _resolve_customer(request)

    try:
        with transaction.atomic():
            # Gift cards first, all locked in one order so that two tills cannot
            # deadlock on them. Then the card reader. A reader payment that did not go
            # through rolls the gift cards back, so nothing is taken. Once the reader is
            # known to hold the money, the sale is never refused: a gift card that could
            # not be charged (a web checkout's hold landed after the check above) leaves
            # it part paid instead. Without a reader leg, that refuses the sale.
            _lock_reader_payments(reader_ids)
            lock_gift_cards(gc_pmt["code"] for gc_pmt in gift_card_payments)
            card_ledgers, cards_short = {}, []
            for gc_pmt in gift_card_payments:
                # As Money in the till's currency, so that a card in another is refused
                ledger, problem = GiftCardService.charge(
                    gc_pmt["code"], Money(gc_pmt["amount"], currency)
                )
                if ledger is not None:
                    card_ledgers[gc_pmt["leg"]] = ledger
                elif paid_on_reader:
                    cards_short.append((gc_pmt, problem))
                else:
                    raise ValueError(f"Gift card deduction failed for {gc_pmt['code']}: {problem}")

            # Card reader legs are confirmed with their provider, as on the terminal card
            # checkout. One that took another amount is recorded at what it took.
            reader_taken = {}
            if reader is not None:
                for i, pmt in enumerate(payments_data):
                    if pmt["method"] != "terminal_card":
                        continue
                    refusal, taken, _result = _confirm_reader_payment(
                        reader, pmt.get("provider_payment_id", ""), terminal, currency
                    )
                    if refusal:
                        raise _ReaderNotConfirmed(refusal)
                    if taken is not None:
                        reader_taken[i] = taken
            reader_difference = sum(
                (
                    taken - Decimal(str(payments_data[i]["amount"]))
                    for i, taken in reader_taken.items()
                ),
                Decimal("0"),
            )
            cards_not_paid = sum((gc_pmt["amount"] for gc_pmt, _p in cards_short), Decimal("0"))
            paid_difference = reader_difference - cards_not_paid

            order = _create_pos_order(
                request,
                cart,
                cart_items,
                terminal,
                shift,
                tax_amount=tax_amount,
                customer_user=customer_user,
                currency=currency,
                # Less than the total is a part payment, never a paid order
                amount_paid=order_total + paid_difference if paid_difference else None,
            )
            if card_ledgers:
                GiftCardTransaction.objects.filter(
                    pk__in=[ledger.pk for ledger in card_ledgers.values()]
                ).update(order=order)
            # Refused unless a card reader has taken its money already
            voucher_problems = record_till_voucher_use(
                cart,
                order,
                customer_user,
                [p["method"] for p in payments_data],
                refuse=not paid_on_reader,
            )

            # Change is returned on the last cash payment (validated above to
            # cover the overage).
            change_given = Decimal("0")

            for i, pmt in enumerate(payments_data):
                amount = Decimal(str(pmt["amount"]))
                method = pmt["method"]

                is_last_cash = (
                    method == "cash"
                    and overage > 0
                    and not any(p["method"] == "cash" for p in payments_data[i + 1 :])
                )

                payment_kwargs = {
                    "order": order,
                    "shift": shift,
                    "method": method,
                    "amount": amount if not is_last_cash else amount - overage,
                }

                if method == "cash":
                    payment_kwargs["amount_tendered"] = amount
                    if is_last_cash:
                        change_given = overage
                        payment_kwargs["change_given"] = overage
                elif method == "card":
                    payment_kwargs["card_last_four"] = pmt.get("card_last_four", "")
                    payment_kwargs["card_reference"] = pmt.get("card_reference", "")
                elif method == "terminal_card":
                    payment_kwargs["provider_payment_id"] = pmt.get("provider_payment_id", "")
                    payment_kwargs["card_last_four"] = pmt.get("card_last_four", "")
                    payment_kwargs["card_brand"] = pmt.get("card_brand", "")
                    if i in reader_taken:
                        payment_kwargs["amount"] = reader_taken[i]  # what the reader took
                elif method == "gift_card":
                    payment_kwargs["gift_card_code"] = pmt.get("gift_card_code", "")
                    if i not in card_ledgers:
                        payment_kwargs["amount"] = Decimal("0")  # the card could not pay

                POSPayment.objects.create(**payment_kwargs)

            _record_shift_sale(shift, order_total)
            warnings = [_note_sold_unavailable(order, unavailable)] if unavailable else []
            if voucher_problems:
                warnings.append(_note_voucher_problems(order, voucher_problems))
            for i, taken in reader_taken.items():
                asked = Decimal(str(payments_data[i]["amount"]))
                if taken != asked:
                    warnings.append(_note_reader_amount(order, taken, asked, currency, leg=True))
            for gc_pmt, problem in cards_short:
                warnings.append(_note_card_not_charged(order, gc_pmt, problem, currency))

            CartService.clear_cart(cart)
    except _ReaderNotConfirmed as refused:
        return refused.response
    except ValueError as e:
        return Response(
            {
                "success": False,
                "error": {"code": "GIFT_CARD_DEDUCT_FAILED", "message": str(e)},
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    loyalty_pts = _award_loyalty_points(order, customer_user)

    response_data = {"success": True, "order": _serialize_order(order)}
    if warnings:
        response_data["warnings"] = warnings
    if change_given > 0:
        response_data["change_given"] = str(change_given)
    if loyalty_pts:
        response_data["loyalty_points_earned"] = loyalty_pts
    return Response(response_data)


@extend_schema(
    summary=_("Process terminal card payment"),
    description=_(
        "Complete a POS transaction with an integrated card terminal payment. "
        "The frontend must have already collected payment via the terminal SDK "
        "and obtained a provider_payment_id (e.g. Stripe PaymentIntent). "
        "This endpoint verifies the payment succeeded before creating the order. "
        "Requires an open shift on the terminal. "
        "Requires staff authentication and valid POS license."
    ),
    request=POSTerminalCardPaymentSerializer,
    responses={
        200: POSOrderSerializer,
        400: OpenApiResponse(description=_("Empty cart or payment verification failed")),
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=POS_LICENSE_REQUIRED),
        409: OpenApiResponse(description=NO_OPEN_SHIFT),
    },
    tags=["POS - Checkout"],
)
@api_view(["POST"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
@_refuses_vouchers
def checkout_terminal_card(request):
    """Process a terminal card payment for the current cart."""
    from cart.services.cart_service import CartService
    from pos_api.views.terminal_provider import _get_provider_instance
    from pos_app.models import POSPayment
    from pos_app.services.voucher_usage import record_till_voucher_use

    terminal, err = get_terminal(request)
    if err:
        return err
    shift, err = get_open_shift(request, terminal)
    if err:
        return err

    serializer = POSTerminalCardPaymentSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    provider_payment_id = data["provider_payment_id"]

    # One reader payment pays for one sale
    used = _reader_payment_used([provider_payment_id])
    if used is not None:
        return _answer_used_reader_payment(request, terminal, used)

    # Verify the payment actually succeeded via the provider
    provider_instance, provider_account, provider_err = _get_provider_instance(terminal)
    if provider_err:
        return provider_err
    # A reader whose provider confirms it has taken the money: the sale goes through, and
    # staff are told what is wrong with it. With no reader provider, or the manual one,
    # the payment is the till's word, and the sale is checked like a manual card's.
    paid_on_reader = bool(
        provider_instance and provider_account and provider_account.provider_key != "manual"
    )
    cart, cart_items, err = _get_cart_for_checkout(request.user, paid_on_reader=paid_on_reader)
    if err:
        return err
    unavailable = _unavailable_at_till(cart_items) if paid_on_reader else []

    _, _, tax_amount, order_total = _calculate_payable_total(cart, cart_items, terminal)
    currency = terminal.effective_currency
    card_last_four = data.get("card_last_four", "")
    card_brand = data.get("card_brand", "")
    taken = None

    if provider_instance and provider_account and provider_account.provider_key != "manual":
        refusal, taken, capture_result = _confirm_reader_payment(
            provider_instance, provider_payment_id, terminal, currency
        )
        if refusal:
            return refusal
        # Use card details from provider if not supplied by frontend
        if not card_last_four and capture_result.get("last4"):
            card_last_four = capture_result["last4"]
        if not card_brand and capture_result.get("card_brand"):
            card_brand = capture_result["card_brand"]

    customer_user = _resolve_customer(request)

    try:
        with transaction.atomic():
            _lock_reader_payments([provider_payment_id])
            order = _create_pos_order(
                request,
                cart,
                cart_items,
                terminal,
                shift,
                tax_amount=tax_amount,
                customer_user=customer_user,
                currency=currency,
                # Less than the total is a part payment, never a paid order
                amount_paid=taken,
            )
            # A confirmed reader has the money: the use is recorded, and staff told what
            # failed. Otherwise a voucher that fails refuses the sale, as for a manual card.
            voucher_problems = record_till_voucher_use(
                cart, order, customer_user, ["terminal_card"], refuse=not paid_on_reader
            )

            POSPayment.objects.create(
                order=order,
                shift=shift,
                method="terminal_card",
                amount=order_total if taken is None else taken,
                provider_payment_id=provider_payment_id,
                card_last_four=card_last_four,
                card_brand=card_brand,
            )

            _record_shift_sale(shift, order_total)
            warnings = [_note_sold_unavailable(order, unavailable)] if unavailable else []
            if voucher_problems:
                warnings.append(_note_voucher_problems(order, voucher_problems))
            if taken is not None and taken != order_total:
                warnings.append(_note_reader_amount(order, taken, order_total, currency))

            CartService.clear_cart(cart)
    except _ReaderNotConfirmed as refused:
        return refused.response

    loyalty_pts = _award_loyalty_points(order, customer_user)

    resp = {"success": True, "order": _serialize_order(order)}
    if warnings:
        resp["warnings"] = warnings
    if loyalty_pts:
        resp["loyalty_points_earned"] = loyalty_pts
    return Response(resp)
