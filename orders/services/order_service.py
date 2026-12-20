"""
Order Service - Business logic for order operations
"""

from datetime import timedelta
from typing import TYPE_CHECKING, Any, Optional

from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from core.utils import get_default_currency
from staff_roles.permissions import staff_has_category

from ..models import Order
from .order_release import UNPAID, release_stock_of_order, release_unpaid_order
from .order_shipping import choose_status

if TYPE_CHECKING:
    from cart.models import Cart


class OrderService:
    """Service class for order operations"""

    # Order statuses that allow cancellation
    CANCELABLE_STATUSES = ["pending", "processing"]

    # Order statuses that are considered "completed"
    COMPLETED_STATUSES = ["delivered"]

    # Time window for cancellation (in hours)
    CANCELLATION_WINDOW_HOURS = 24

    @staticmethod
    def get_order_history(user, status: str | None = None, limit: int | None = None) -> QuerySet:
        """
        Get order history for user

        Args:
            user: User instance
            status: Filter by order status (optional)
            limit: Limit number of results (optional)

        Returns:
            QuerySet of Order objects
        """
        queryset = (
            Order.objects.filter(user=user)
            .select_related("user")
            .prefetch_related("items__product", "items__variant")
        )

        if status:
            queryset = queryset.filter(status=status)

        if limit:
            queryset = queryset[:limit]

        return queryset

    @staticmethod
    def get_order_detail(order_number: str, user, level: str = "view") -> Order | None:
        """
        Get detailed order information

        Args:
            order_number: Order number
            user: User instance (for permission check)
            level: Orders access staff need for someone else's order. Pass "full"
                when the caller is about to change it.

        Returns:
            Order instance or None
        """
        try:
            order = (
                Order.objects.select_related("user")
                .prefetch_related("items__product", "items__variant")
                .get(order_number=order_number)
            )

            # Check permission - user must own the order or be staff
            if order.user != user and not staff_has_category(user, "orders", level=level):
                return None

            return order

        except Order.DoesNotExist:
            return None

    @staticmethod
    def get_order_statistics(user) -> dict[str, Any]:
        """
        Get order statistics for user

        Args:
            user: User instance

        Returns:
            Dict with order statistics
        """
        orders = Order.objects.filter(user=user)

        total_orders = orders.count()
        # Sum in the store's base currency so orders placed in different
        # customer currencies are actually additive. total_amount_base holds each
        # order's total converted to the base currency. It is NULL only for
        # cross-currency orders with no captured exchange rate (see
        # Order.compute_base_amounts); those cannot be converted, so exclude them
        # rather than add a raw foreign-currency amount into a base-currency sum.
        base_currency = get_default_currency()
        convertible_totals = [
            order.total_amount_base for order in orders if order.total_amount_base is not None
        ]
        total_spent = float(sum(convertible_totals))

        # Get status breakdown
        status_counts = {}
        for status, _label in Order.STATUS_CHOICES:
            count = orders.filter(status=status).count()
            if count > 0:
                status_counts[status] = count

        # Get recent orders
        recent_orders = orders.order_by("-created_at")[:5]

        # Calculate average order value over the orders that actually
        # contributed to total_spent. Dividing by total_orders would understate
        # the average whenever some orders were excluded for lacking a
        # convertible base-currency amount.
        convertible_orders = len(convertible_totals)
        avg_order_value = total_spent / convertible_orders if convertible_orders > 0 else 0

        return {
            "total_orders": total_orders,
            "total_spent": total_spent,
            "currency": base_currency,
            "average_order_value": avg_order_value,
            "status_breakdown": status_counts,
            "recent_orders": [
                {
                    "order_number": order.order_number,
                    "total_amount": float(order.total_amount.amount),
                    "status": order.status,
                    "created_at": order.created_at.isoformat(),
                }
                for order in recent_orders
            ],
        }

    @staticmethod
    def cancel_order(
        order: Order, user, reason: str = "", restore_stock: bool = True
    ) -> tuple[bool, str]:
        """
        Cancel an order

        An unpaid order is closed at the payment provider first, so that the customer
        cannot pay for it any more.

        Args:
            order: Order instance
            user: User requesting cancellation (for permission check)
            reason: Cancellation reason (optional)
            restore_stock: Whether to restore product stock (default: True)

        Returns:
            Tuple of (success: bool, message: str)
        """
        refused = OrderService._cannot_cancel(order, user)
        if refused:
            return False, refused

        with transaction.atomic():
            payment_closed, just_paid = OrderService._close_and_lock(order)
            if just_paid:
                return False, _(
                    "This order has just been paid. Check it before you decide to cancel it."
                )
            refused = OrderService._cannot_cancel(order, user)
            if refused:
                return False, refused

            if order.payment_status in UNPAID:
                release_unpaid_order(order, payment_closed=payment_closed, stock=restore_stock)
            elif restore_stock:
                release_stock_of_order(order)
            order.status = "cancelled"

            # Store cancellation reason in notes
            if reason:
                cancellation_note = (
                    f"\n\n[Cancelled by {user.username} on {timezone.now()}]\nReason: {reason}"
                )
                order.notes += cancellation_note

            order.save()

        return True, _("Order cancelled successfully")

    @staticmethod
    def cancel_by_staff(order: Order, note: str = "") -> bool:
        """
        Cancel an order from the admin, and free its stock.

        An unpaid order also gives back everything else it holds. A paid one is for staff to
        refund.

        Returns:
            False if the order turned out to have been paid just now. It is not cancelled.
        """
        with transaction.atomic():
            payment_closed, just_paid = OrderService._close_and_lock(order)
            if just_paid:
                return False
            if order.payment_status in UNPAID:
                release_unpaid_order(order, payment_closed=payment_closed)
            else:
                release_stock_of_order(order)
            order.status = "cancelled"
            if note:
                order.notes = f"{order.notes}\n\n{note}".strip()
            order.save()
        return True

    @staticmethod
    def _close_and_lock(order: Order) -> tuple[bool, bool]:
        """
        Close an unpaid order's payments, then lock and refresh the order.

        Call it in the transaction that cancels the order. The caller's own instance is
        refreshed in place, so that what it saves is based on the current order. Two
        cancellations cannot both release the same stock.

        Returns:
            Whether the order can no longer be paid, and whether it has been paid since
            the caller read it
        """
        from payment_providers.services import checkout_attempts

        was_unpaid = order.payment_status in UNPAID
        payment_closed = False
        if was_unpaid:
            checkout_attempts.lock_checkout_of(order)
            # Settles the order if it turns out to be paid
            closing = checkout_attempts.close_order_payments(order, undo_authorization=True)
            payment_closed = closing is checkout_attempts.Closing.CLOSED
        order.refresh_from_db(from_queryset=Order.objects.select_for_update())
        just_paid = was_unpaid and order.payment_status not in (*UNPAID, "cancelled")
        return payment_closed, just_paid

    @staticmethod
    def _cannot_cancel(order: Order, user) -> str:
        """Return why ``user`` may not cancel the order, or an empty string."""
        is_staff = staff_has_category(user, "orders", level="full")
        if order.user != user and not is_staff:
            return _("You don't have permission to cancel this order")
        if order.status not in OrderService.CANCELABLE_STATUSES:
            return _("Order cannot be cancelled in current status: {status}").format(
                status=order.get_status_display()
            )
        # The time window is for customers only
        time_since_order = timezone.now() - order.created_at
        if not is_staff and time_since_order > timedelta(
            hours=OrderService.CANCELLATION_WINDOW_HOURS
        ):
            return _("Cancellation window has expired. Please contact support.")
        return ""

    @staticmethod
    @transaction.atomic
    def reorder(order: Order, user) -> tuple[bool, str, Optional["Cart"]]:
        """
        Create a new cart from a previous order

        Args:
            order: Order instance to reorder
            user: User instance (for permission check)

        Returns:
            Tuple of (success: bool, message: str, cart: Cart or None)
        """
        from cart.services import CartService

        # Check permission
        if order.user != user and not staff_has_category(user, "orders", level="full"):
            return False, _("You don't have permission to reorder this order"), None

        # Get or create cart for user
        cart = CartService.get_or_create_cart(user=user)

        items_added = 0
        items_unavailable = []

        for order_item in order.items.all():
            # Check if product still exists and is available
            if not order_item.product:
                items_unavailable.append(order_item.product_name)
                continue

            # Check if variant still exists (if applicable)
            variant = order_item.variant
            if order_item.variant_name and not variant:
                items_unavailable.append(f"{order_item.product_name} - {order_item.variant_name}")
                continue

            # Check stock availability using multi-location inventory
            product = order_item.product
            if product.track_inventory:
                from catalog.services import fulfillment_service

                # Check stock availability in user's region
                region = None
                if user and hasattr(user, "sales_region"):
                    region = user.sales_region

                availability = fulfillment_service.check_stock_availability(
                    product=product, quantity=order_item.quantity, region=region, variant=variant
                )

                # Pre-order/backorder products can be re-ordered without stock.
                if not availability["available"] and not product.can_sell_without_stock():
                    if variant:
                        items_unavailable.append(
                            f"{order_item.product_name} - {order_item.variant_name} (out of stock)"
                        )
                    else:
                        items_unavailable.append(f"{order_item.product_name} (out of stock)")
                    continue

            # Add item to cart
            success, message, cart_item = CartService.add_item(
                cart=cart,
                product_id=order_item.product.id,
                quantity=order_item.quantity,
                variant_id=variant.id if variant else None,
                customizations=order_item.customizations,
            )

            if success:
                items_added += 1
            else:
                items_unavailable.append(f"{order_item.product_name} ({message})")

        # Prepare response message
        if items_added == 0:
            message = _("No items could be added to cart")
            if items_unavailable:
                message += ". " + _("Unavailable items: {items}").format(
                    items=", ".join(items_unavailable)
                )
            return False, message, None

        message = _("{count} items added to cart").format(count=items_added)
        if items_unavailable:
            message += ". " + _("Unavailable items: {items}").format(
                items=", ".join(items_unavailable)
            )

        return True, message, cart

    @staticmethod
    @transaction.atomic
    def update_order_status(
        order: Order, new_status: str, user, tracking_number: str = "", notes: str = ""
    ) -> tuple[bool, str]:
        """
        Update order status (staff only)

        Args:
            order: Order instance
            new_status: New status value
            user: User making the update (must be staff)
            tracking_number: Tracking number (optional)
            notes: Status update notes (optional)

        Returns:
            Tuple of (success: bool, message: str)
        """
        # Check permission - must be staff
        if not staff_has_category(user, "orders", level="full"):
            return False, _("Only staff can update order status")

        # Validate status
        valid_statuses = [status[0] for status in Order.STATUS_CHOICES]
        if new_status not in valid_statuses:
            return False, _("Invalid order status")

        old_status = order.status
        choose_status(order, new_status)

        # Update tracking number if provided
        if tracking_number:
            order.tracking_number = tracking_number

        # Add status update note
        if notes:
            status_note = f"\n\n[Status updated by {user.username} on {timezone.now()}]\n{old_status} → {new_status}\n{notes}"
            order.notes = (order.notes or "") + status_note

        order.save()

        return True, _("Order status updated successfully")

    @staticmethod
    def get_tracking_info(order: Order, user) -> dict[str, Any] | None:
        """
        Get order tracking information

        Args:
            order: Order instance
            user: User instance (for permission check)

        Returns:
            Dict with tracking info or None
        """
        # Check permission
        if order.user != user and not staff_has_category(user, "orders"):
            return None

        # Use the order's stored estimated delivery date if available
        estimated_delivery = None
        if order.status == "shipped" and order.tracking_number and order.estimated_delivery_date:
            estimated_delivery = order.estimated_delivery_date.isoformat()

        return {
            "order_number": order.order_number,
            "status": order.status,
            "status_display": order.get_status_display(),
            "tracking_number": order.tracking_number,
            "estimated_delivery": estimated_delivery,
            "shipping_address": {
                "name": order.shipping_name,
                "address1": order.shipping_address1,
                "address2": order.shipping_address2,
                "city": order.shipping_city,
                "state": order.shipping_state,
                "postal_code": order.shipping_postal_code,
                "country": order.shipping_country,
            },
            "timeline": [
                {"status": "pending", "date": order.created_at.isoformat(), "completed": True},
                {
                    "status": "processing",
                    "date": order.updated_at.isoformat() if order.status != "pending" else None,
                    "completed": order.status in ["processing", "shipped", "delivered"],
                },
                {
                    "status": "shipped",
                    "date": order.updated_at.isoformat()
                    if order.status in ["shipped", "delivered"]
                    else None,
                    "completed": order.status in ["shipped", "delivered"],
                },
                {
                    "status": "delivered",
                    "date": order.updated_at.isoformat() if order.status == "delivered" else None,
                    "completed": order.status == "delivered",
                },
            ],
        }

    @staticmethod
    def can_cancel_order(order: Order, user) -> tuple[bool, str]:
        """
        Check if order can be cancelled

        Args:
            order: Order instance
            user: User instance

        Returns:
            Tuple of (can_cancel: bool, reason: str)
        """
        # Check permission
        if order.user != user and not staff_has_category(user, "orders", level="full"):
            return False, _("You don't have permission to cancel this order")

        # Check status
        if order.status not in OrderService.CANCELABLE_STATUSES:
            return False, _("Order cannot be cancelled in current status")

        # Check time window (only for customers)
        if not staff_has_category(user, "orders", level="full"):
            time_since_order = timezone.now() - order.created_at
            if time_since_order > timedelta(hours=OrderService.CANCELLATION_WINDOW_HOURS):
                return False, _("Cancellation window has expired")

        return True, _("Order can be cancelled")
