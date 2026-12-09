"""
When an order counts as placed.

Checkout creates the order, unpaid, as soon as the payment form opens. Many of those are
never paid, or are replaced because the customer changes the cart. Whatever a customer or
merchant is told about a new order therefore waits for ``order_placed``, not for the
creation of the order.
"""

import logging

from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import Signal, receiver
from django.utils import timezone

from orders.models import Order, OrderNote, OrderPlacement
from orders.services.order_shipping import move_stock_with_status

logger = logging.getLogger(__name__)

# Sent once for each order, after the transaction that placed it. Argument: order
order_placed = Signal()

# Staff accept an order by working on it, paid or not
ACCEPTED = ("processing", "shipped", "delivered")


def mark_placed(order, *, tell: bool = True) -> bool:
    """
    Record that an order is placed and, the first time, send ``order_placed``.

    A webhook and the customer's own browser can report the same payment at the same
    moment. The unique row lets one of them through. If the transaction is rolled back,
    the row goes with it and nothing is sent.

    Args:
        order: The order
        tell: Whether to send ``order_placed``. False for orders placed elsewhere, such
            as imported ones.

    Returns:
        Whether the order was not recorded as placed before
    """
    with transaction.atomic():
        _placement, created = OrderPlacement.objects.get_or_create(
            order_id=order.pk,
            defaults={"placed_at": timezone.now() if tell else order.created_at},
        )
    if created and tell:
        transaction.on_commit(lambda: _send_order_placed(order.pk))
    return created


@transaction.atomic
def set_accepted_status(orders, status: str, user=None) -> int:
    """
    Give orders a status that means staff are working on them, without saving each one.

    ``QuerySet.update()`` alone tells nobody: no signals are sent, customers whose order was
    not placed yet would never get their confirmation, and shipped goods would stay in stock.

    Args:
        orders: Queryset of the orders
        status: The new status
        user: Who chose it. Each order gets a private note that says so.

    Returns:
        How many orders were changed
    """
    ids = list(orders.values_list("pk", flat=True))
    # Locked, so that nobody ships one of them between this and the update
    locked = Order.objects.select_for_update().filter(pk__in=ids).order_by("pk")
    changing = {pk: old for pk, old in locked.values_list("pk", "status") if old != status}
    changed = Order.objects.filter(pk__in=ids).update(status=status)
    for order in Order.objects.filter(pk__in=ids, placement=None):
        mark_placed(order)
    if user:
        names = dict(Order.STATUS_CHOICES)
        OrderNote.objects.bulk_create(
            OrderNote(
                order_id=pk,
                author=user,
                note=f'Order status changed from "{names.get(old, old)}" to "{names[status]}"',
                is_customer_note=False,
            )
            for pk, old in changing.items()
        )
    move_stock_with_status(list(changing), status, by_staff=True)
    return changed


def _send_order_placed(order_id) -> None:
    order = Order.objects.filter(pk=order_id).first()
    if order is None:
        return
    for receiver_function, result in order_placed.send_robust(sender=Order, order=order):
        if isinstance(result, Exception):
            logger.error(
                f"{receiver_function.__qualname__} failed for order {order.order_number}",
                exc_info=result,
            )


@receiver(post_save, sender=Order, dispatch_uid="orders_place_order")
def place_order(sender, instance, raw=False, **kwargs):
    """Mark an order as placed when it is paid, or when staff start working on it."""
    if raw:
        return
    if instance.migration_job_id or getattr(instance, "copied_from_another_store", False):
        mark_placed(instance, tell=False)
        return
    # A payment for a cancelled order is for staff to sort out: refund or reinstate it
    if instance.status in ("cancelled", "refunded"):
        return
    # Partly paid: the customer has paid what they were asked for. Staff see what is missing.
    if instance.payment_status in ("paid", "partially_paid") or instance.status in ACCEPTED:
        mark_placed(instance)
