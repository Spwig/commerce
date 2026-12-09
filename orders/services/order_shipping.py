"""
Keeping the stock in line with the status of orders.

Checkout reserves the goods of an order. They leave the stock when it is shipped, and are free
again when it is cancelled or refunded first. Staff can also take a status back.
"""

import logging

from django.db import OperationalError, transaction
from django.db.models import Q
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils.translation import gettext as _

from orders.models import Order, OrderItem, OrderNote

logger = logging.getLogger(__name__)

# The goods have left the warehouse
SHIPPED = ("shipped", "delivered")
# The goods are still there, and wait for this order
WAITING = ("pending", "processing")
# No goods will be sent any more
CLOSED = ("cancelled", "refunded")


def _lock_items(order_ids, statuses, *conditions, **which) -> list[OrderItem]:
    """
    Lock orders, then some of their lines, then the stock of those.

    The status is read again under the lock, so two people who change an order at the same
    moment cannot both move its stock. Sales at the till and imported orders are left out: the
    till takes goods out of stock by itself, and imported stock was counted afterwards.

    Args:
        order_ids: IDs of the orders
        statuses: Leave out orders that do not have one of these
        conditions, which: Which lines, as a filter
    """
    from catalog.services import fulfillment_service

    lines = OrderItem.objects.filter(
        *conditions, warehouse__isnull=False, order__migration_job__isnull=True, **which
    ).exclude(order__channel="pos")
    # Nearly every save of an order ends here, without locking anything
    if not lines.filter(order__in=order_ids).exists():
        return []
    orders = Order.objects.select_for_update().filter(pk__in=order_ids, status__in=statuses)
    items = list(
        lines.select_for_update(of=("self",))
        .filter(order__in=list(orders.order_by("pk").values_list("pk", flat=True)))
        .select_related("order", "product", "variant", "warehouse")
        .order_by("pk")
    )
    if items:
        fulfillment_service.lock_stock(
            (item.product_id, item.variant_id, item.warehouse_id) for item in items
        )
    return items


@transaction.atomic
def deduct_shipped_stock(order_ids) -> int:
    """
    Take the goods of shipped orders out of stock, and record each movement.

    What can be sold stays the same: the goods were reserved, and now they are gone. Goods that
    could not be reserved, because they were on backorder, leave the stock too. Calling it again
    changes nothing.

    Returns:
        How many order lines were deducted
    """
    from catalog.services import fulfillment_service

    items = _lock_items(order_ids, SHIPPED, stock_fulfilled=False)
    for item in items:
        fulfillment_service.fulfill_stock(
            order_item=item, warehouse=item.warehouse, reserved=item.stock_allocated
        )
        item.stock_fulfilled = True
        item.save(update_fields=["stock_fulfilled"])
    return len(items)


@transaction.atomic
def return_unshipped_stock(order_ids) -> int:
    """
    Put goods back in stock, reserved, for orders that turn out not to have been shipped.

    Only for when staff say so. Other code also sets shipped orders back to these statuses, for
    example after a partial refund at the till, and their goods are still gone.

    Returns:
        How many order lines were put back
    """
    from catalog.services import fulfillment_service

    items = _lock_items(order_ids, WAITING, stock_fulfilled=True)
    for item in items:
        fulfillment_service.undo_fulfillment(order_item=item, warehouse=item.warehouse)
        item.stock_fulfilled = False
        item.stock_allocated = True
        item.save(update_fields=["stock_fulfilled", "stock_allocated"])
    return len(items)


@transaction.atomic
def reserve_reopened_stock(order_ids) -> int:
    """
    Reserve the goods of orders again that were cancelled or refunded, and now are open.

    Their goods were free in the meantime. If too few are left, the order gets a private
    note, because staff have to decide what to do.

    Returns:
        How many order lines were reserved
    """
    from catalog.services import fulfillment_service
    from catalog.services.fulfillment import InsufficientStockError

    items = _lock_items(
        order_ids,
        (*WAITING, *SHIPPED),
        stock_released=True,
        stock_allocated=False,
        stock_fulfilled=False,
    )
    reserved, missing = 0, {}
    for item in items:
        item.stock_released = False
        item.save(update_fields=["stock_released"])
        if not item.product.track_inventory:
            continue
        try:
            fulfillment_service.allocate_stock(order_item=item, warehouse=item.warehouse)
        except InsufficientStockError:
            if not item.product.can_sell_without_stock():
                missing.setdefault(item.order, []).append(
                    f"{item.units_to_send} × {item.product_name}"
                )
            continue
        item.stock_allocated = True
        item.save(update_fields=["stock_allocated"])
        reserved += 1
    for order, names in missing.items():
        OrderNote.objects.create(
            order=order,
            note=_("There is not enough stock left for this order: %(items)s")
            % {"items": ", ".join(names)},
            is_customer_note=False,
        )
    return reserved


@transaction.atomic
def release_closed_stock(order_ids) -> int:
    """
    Free the goods that cancelled or refunded orders reserved and never got.

    Returns:
        How many order lines were freed
    """
    from catalog.services import fulfillment_service

    items = _lock_items(order_ids, CLOSED, stock_allocated=True, stock_fulfilled=False)
    for item in items:
        fulfillment_service.release_stock(order_item=item, warehouse=item.warehouse)
        item.stock_allocated, item.stock_released = False, True
        item.save(update_fields=["stock_allocated", "stock_released"])
    return len(items)


def move_stock_with_status(order_ids, status: str, *, by_staff=False) -> None:
    """
    Bring the stock of orders in line with the status they have just been given.

    An error is logged and does not undo the status: the parcel has left either way. The
    next change of the status tries again.

    Args:
        order_ids: IDs of the orders
        status: Their new status
        by_staff: Whether staff changed it, so that it also says whether the goods are still
            there
    """
    for last_attempt in (False, False, True):
        try:
            _move_stock(order_ids, status, by_staff)
            return
        except OperationalError as error:
            # A sale or a cart can lock the same stock in another order. The database then stops
            # one of the two. This gave its locks back, so the other one goes on.
            if not last_attempt:
                logger.info(f"Trying to move the stock of {list(order_ids)} again: {error}")
                continue
            logger.exception(f"Could not move the stock of orders {list(order_ids)} ({status})")
        except Exception:
            logger.exception(f"Could not move the stock of orders {list(order_ids)} ({status})")
            return


@transaction.atomic
def _move_stock(order_ids, status: str, by_staff: bool) -> None:
    """Do the work of ``move_stock_with_status``, or nothing of it."""
    # Both steps below lock the stock they change. Lock all of it at once, or two people who
    # change several orders at the same moment could wait for each other.
    if status in SHIPPED:
        _lock_items(order_ids, SHIPPED, stock_fulfilled=False)
    elif status in WAITING and by_staff:
        _lock_items(order_ids, WAITING, Q(stock_fulfilled=True) | Q(stock_released=True))
    if status not in CLOSED:
        reserve_reopened_stock(order_ids)
    if status in SHIPPED:
        deduct_shipped_stock(order_ids)
    elif status in WAITING and by_staff:
        return_unshipped_stock(order_ids)
    # A checkout that replaces an order cancels it, and frees its stock later. See order_release.
    elif status == "refunded" or (status == "cancelled" and by_staff):
        release_closed_stock(order_ids)


def choose_status(order, status: str) -> None:
    """
    Give an order the status that staff chose. Save the order in the same transaction.

    Someone else can have shipped or refunded it since it was read. So it is read again, and kept
    locked until it is saved. Change other fields after this, not before.
    """
    order.refresh_from_db(from_queryset=Order.objects.select_for_update())
    order.status_set_by_staff = order.status != status
    order.status = status


@receiver(post_save, sender=Order, dispatch_uid="orders_move_stock")
def follow_order_status(sender, instance, created=False, raw=False, update_fields=None, **kwargs):
    """
    Move an order's stock when its status says where the goods are.

    Use ``choose_status`` for a status that staff choose.
    """
    if raw or created or (update_fields is not None and "status" not in update_fields):
        return
    if getattr(instance, "copied_from_another_store", False):  # its stock is copied too
        return
    move_stock_with_status(
        [instance.pk],
        instance.status,
        by_staff=getattr(instance, "status_set_by_staff", False),
    )
