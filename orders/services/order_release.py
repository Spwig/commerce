"""Giving back what an unpaid order holds when it is cancelled."""

import logging
from datetime import timedelta

from django.db import transaction
from django.db.models import F, Value
from django.db.models.functions import Greatest
from django.utils import timezone

logger = logging.getLogger(__name__)

# Payment statuses of an order that nobody has paid anything for
UNPAID = ("unpaid", "pending", "failed")


@transaction.atomic
def release_unpaid_order(order, *, payment_closed: bool, stock: bool = True, cart=None) -> None:
    """
    Give back the stock, booked times, gift cards and voucher uses of an unpaid order.

    Call it with the order locked. Calling it again changes nothing.

    Args:
        order: The order that is being cancelled
        payment_closed: Whether it is certain that the order can no longer be paid. Only
            then are voucher uses given back: otherwise a customer could use a
            single-use code again and still pay for the first order.
        stock: Whether to give back the stock
        cart: The cart the order was placed from, if that is about to be ordered again.
            Then the units go back to its lines.
    """
    from payment_providers.services.tender_holds import release_holds_of_order

    # Noted on the order, so that it is left alone if staff set it back to pending
    order.metadata = {**(order.metadata or {}), "released": True}
    type(order).objects.filter(pk=order.pk).update(metadata=order.metadata)
    if stock:
        if cart is None:
            release_stock_of_order(order)
        else:
            return_stock_to_cart(order, cart)
        order.bookings.filter(status__in=["pending_confirmation", "confirmed"]).update(
            status="cancelled", cancellation_reason="Order was not paid"
        )
    if payment_closed:
        give_back_voucher_uses(order)
    release_holds_of_order(order)


def _allocated_items(order):
    """Lock and return the order lines that hold stock which has not been shipped."""
    return list(
        order.items.select_for_update(of=("self",))
        .filter(stock_allocated=True, stock_fulfilled=False, warehouse__isnull=False)
        .select_related("product", "variant", "warehouse")
        .order_by("pk")
    )


def return_stock_to_cart(order, cart) -> None:
    """
    Turn the units an unpaid order holds into reservations of the cart it came from.

    They stay allocated, so the stock itself is not touched. That matters because this
    runs while a checkout waits for its payment provider, and with the stock locked all
    other shoppers would wait too. What the cart does not need is released right after.
    """
    from catalog.models import StockItem, StockReservation
    from catalog.services import fulfillment_service
    from catalog.services.stock_reservation import RESERVATION_TTL, StockReservationService

    reserved = {
        reservation.cart_item_id: reservation.quantity
        for reservation in StockReservationService._lock(
            StockReservation.objects.filter(cart_item__cart=cart)
        )
    }
    # A line can have fewer units reserved than it wants, because this order has the rest
    lines = [line for line in cart.items.order_by("pk") if reserved.get(line.pk) != line.quantity]
    for item in _allocated_items(order):
        if not item.product.track_inventory:
            # It holds nothing, even if there is a stock record
            item.stock_allocated = False
            item.save(update_fields=["stock_allocated"])
            continue
        same = [
            line
            for line in lines
            if (line.product_id, line.variant_id) == (item.product_id, item.variant_id)
        ]
        exact = next(
            (line for line in same if line.quantity == item.quantity and line.pk not in reserved),
            None,
        )
        stock_item = StockItem.objects.filter(
            product=item.product_id, variant=item.variant_id, warehouse=item.warehouse_id
        ).first()
        if exact and stock_item:
            StockReservation.objects.create(
                stock_item=stock_item,
                cart_item=exact,
                quantity=item.quantity,
                warehouse=item.warehouse,
                expires_at=timezone.now() + RESERVATION_TTL["web"],
            )
            lines.remove(exact)
            item.stock_allocated, item.stock_released = False, True
            item.save(update_fields=["stock_allocated", "stock_released"])
        elif same:
            # The cart wants a different number. These units may be the last ones, so it
            # needs them back now. Placing the order changes other stock afterwards. Lock
            # that too, so that nothing is locked in two steps.
            products = {
                *cart.items.values_list("product_id", flat=True),
                *order.items.values_list("product_id", flat=True),
            }
            fulfillment_service.lock_stock(
                [], also=StockItem.objects.filter(product__in=products).values_list("pk", flat=True)
            )
            release_stock_of_order(order)
            return
    # An error here is logged and not shown to the customer, whose new order is placed.
    # release_forgotten_stock tries again.
    transaction.on_commit(lambda: release_stock_of_order(order), robust=True)


@transaction.atomic
def release_stock_of_order(order) -> None:
    """Release the stock allocated to an order and not shipped yet."""
    from catalog.services import fulfillment_service

    items = _allocated_items(order)
    # All at once and in one order, so that two checkouts cannot wait for each other
    fulfillment_service.lock_stock(
        (item.product_id, item.variant_id, item.warehouse_id) for item in items
    )
    for item in items:
        fulfillment_service.release_stock(order_item=item, warehouse=item.warehouse)
        item.stock_allocated, item.stock_released = False, True
        item.save(update_fields=["stock_allocated", "stock_released"])
        logger.info(f"Released stock for {item.sku} (Order: {order.order_number})")


def release_forgotten_stock() -> int:
    """
    Release stock of cancelled, unpaid orders that was not released when they were replaced.

    That happens right after the replacement is saved, and a restart can get in between.
    """
    from orders.models import Order

    now = timezone.now()
    orders = Order.objects.filter(
        status="cancelled",
        payment_status="cancelled",
        metadata__has_key="released",
        items__stock_allocated=True,
        items__stock_fulfilled=False,
        updated_at__range=(now - timedelta(days=14), now - timedelta(minutes=10)),
    ).distinct()
    released = 0
    for order in orders:
        try:
            release_stock_of_order(order)
            released += 1
        except Exception:
            logger.exception(f"Could not release the stock of order {order.order_number}")
    return released


@transaction.atomic
def give_back_voucher_uses(order) -> int:
    """
    Undo the voucher uses recorded for an order, so that the codes can be used again.

    Returns:
        How many uses were given back. Each is given back once, also if two
        cancellations run at the same time.
    """
    from vouchers.models import VoucherCode, VoucherUsage

    uses = VoucherUsage.objects.filter(order=order)
    given_back = 0
    for voucher_id in sorted(set(uses.values_list("voucher_id", flat=True))):
        # Checkout counts and records uses under this lock too
        voucher = VoucherCode.objects.select_for_update().get(pk=voucher_id)
        deleted, _details = uses.filter(voucher=voucher).delete()
        if deleted:
            VoucherCode.objects.filter(pk=voucher_id).update(
                current_uses=Greatest(F("current_uses") - deleted, Value(0))
            )
            given_back += deleted
            logger.info(f"Gave back voucher {voucher.code} of order {order.order_number}")
    return given_back
