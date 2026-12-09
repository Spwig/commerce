"""
POS Orders API views.

Order listing, detail, receipt data, refund, and void operations.
All endpoints require staff authentication and a valid POS license.
"""

import time
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal
from functools import wraps

from django.core.cache import cache
from django.db import transaction
from django.db.models import F, Prefetch, Q
from django.db.models.functions import Greatest
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response

from admin_api.authentication import MobileTokenAuthentication
from core.api.api_descriptions import (
    AUTH_REQUIRED,
    NO_OPEN_SHIFT,
    ORDER_NOT_FOUND,
    POS_LICENSE_REQUIRED,
)
from orders.services.refund_totals import (
    RefundInProgress,
    finish_full_refund,
    give_up,
    is_paid,
    lock_for_refund,
    record_refunded,
    refund_totals,
    refunding,
    transactions_of,
)
from orders.services.tender_refund_allocator import RefundAllocationError, RefundUnclear
from pos_api.permissions import IsStaffUser, check_pos_permission
from pos_api.serializers.order import (
    POSOrderListSerializer,
    POSOrderSerializer,
    POSReceiptSerializer,
    POSRefundRequestSerializer,
)
from pos_api.views.checkout import _serialize_order
from pos_api.views.utils import get_open_shift, get_terminal


def _get_order_thumbnails(order, request, limit=4):
    """Get absolute thumbnail URLs for order items.

    Uses prefetched items with product__images to avoid N+1 queries.
    """
    thumbnails = []
    # Use prefetch cache if available (from order_list query)
    prefetched_items = getattr(order, "_prefetched_objects_cache", {}).get("items", None)
    items = (
        list(prefetched_items)[:limit]
        if prefetched_items is not None
        else order.items.all()[:limit]
    )

    for item in items:
        if not item.product:
            continue
        # Check for prefetched images on the product
        prefetched_images = getattr(item.product, "_prefetched_objects_cache", {}).get(
            "images", None
        )
        if prefetched_images is not None:
            # Find primary image or fall back to first
            primary = next((i for i in prefetched_images if i.is_primary), None)
            if not primary and prefetched_images:
                primary = prefetched_images[0]
            if primary and primary.media_asset:
                thumb_url = primary.media_asset.get_thumbnail("product_thumbnail")
                if thumb_url:
                    thumbnails.append(request.build_absolute_uri(thumb_url))
        elif item.product.primary_image:
            # Fallback to property (will trigger query if not prefetched)
            thumb_url = item.product.primary_image.get_thumbnail("product_thumbnail")
            if thumb_url:
                thumbnails.append(request.build_absolute_uri(thumb_url))
    return thumbnails


@extend_schema(
    summary=_("List POS orders"),
    description=_(
        "Returns orders with advanced filtering for date range, origin, customer, "
        "cashier, and search. Supports viewing web orders for return scenarios. "
        "Default: today's orders from this terminal only. "
        "Search mode: When 'search' is provided, date/origin/cashier filters are "
        "bypassed to find any order by number, customer name, email, or phone. "
        "Requires staff authentication and valid POS license."
    ),
    parameters=[
        OpenApiParameter(
            "date_from",
            OpenApiTypes.DATE,
            description=_(
                "Start date for range filter (ISO format, default: today). Ignored when search is provided."
            ),
        ),
        OpenApiParameter(
            "date_to",
            OpenApiTypes.DATE,
            description=_(
                "End date for range filter (ISO format, default: today). Ignored when search is provided."
            ),
        ),
        OpenApiParameter(
            "origin",
            OpenApiTypes.STR,
            enum=["this_terminal", "all_pos", "all"],
            description=_(
                "Order origin filter: this_terminal (default), all_pos, all (includes web). Ignored when search is provided."
            ),
        ),
        OpenApiParameter(
            "customer_id",
            OpenApiTypes.INT,
            description=_("Filter by customer user ID. Ignored when search is provided."),
        ),
        OpenApiParameter(
            "cashier_id",
            OpenApiTypes.INT,
            description=_("Filter by cashier staff ID. Ignored when search is provided."),
        ),
        OpenApiParameter(
            "search",
            OpenApiTypes.STR,
            description=_(
                "Search across ALL orders by order number, customer name, email, or phone. Bypasses date/origin filters."
            ),
        ),
        OpenApiParameter(
            "status",
            OpenApiTypes.STR,
            description=_("Filter by order status (applies in both modes)"),
        ),
        OpenApiParameter("page", OpenApiTypes.INT, description=_("Page number (default: 1)")),
        OpenApiParameter(
            "page_size", OpenApiTypes.INT, description=_("Items per page (default: 20, max: 100)")
        ),
    ],
    responses={
        200: POSOrderListSerializer(many=True),
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=POS_LICENSE_REQUIRED),
    },
    tags=["POS - Orders"],
)
@api_view(["GET"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
def order_list(request):
    """List POS orders with advanced filtering."""
    from orders.models import Order

    terminal, err = get_terminal(request)
    if err:
        return err

    # Check for search query - when searching, bypass date/origin filters
    # This allows finding any order by number/customer regardless of current filters
    search = request.query_params.get("search", "").strip()

    # Date range filter (defaults to today)
    today_str = str(date.today())
    date_from_str = request.query_params.get("date_from", today_str)
    date_to_str = request.query_params.get("date_to", today_str)
    try:
        filter_date_from = date.fromisoformat(date_from_str)
    except ValueError:
        filter_date_from = date.today()
    try:
        filter_date_to = date.fromisoformat(date_to_str)
    except ValueError:
        filter_date_to = date.today()

    origin = request.query_params.get("origin", "this_terminal")

    order_status = request.query_params.get("status")

    if search:
        # Search mode: search across ALL orders (bypass date/origin filters)
        # This is for finding orders by number/customer when customer walks in
        orders = Order.objects.filter(
            Q(order_number__icontains=search)
            | Q(user__first_name__icontains=search)
            | Q(user__last_name__icontains=search)
            | Q(user__email__icontains=search)
            | Q(user__profile__phone__icontains=search)
        ).order_by("-created_at")
        # Status filter applies in search mode too
        if order_status:
            if order_status == "refunded":
                orders = orders.filter(
                    Q(status="refunded") | Q(payment_status="partially_refunded")
                )
            else:
                orders = orders.filter(status=order_status)

    elif order_status in ("refunded", "cancelled"):
        # Refunded/Voided tabs: filter by REFUND date and terminal, not order date
        from django.db.models import Max

        from orders.models import Refund

        # Build refund queryset scoped to date range
        refund_qs = Refund.objects.filter(
            status="completed",
            processed_at__date__gte=filter_date_from,
            processed_at__date__lte=filter_date_to,
        )

        # Origin filter: which terminal processed the refund
        if origin == "this_terminal":
            refund_qs = refund_qs.filter(pos_terminal=terminal)
        elif origin == "all_pos":
            refund_qs = refund_qs.filter(pos_terminal__isnull=False)
        # else 'all': no terminal filter

        # Cashier filter: who processed the refund
        cashier_id = request.query_params.get("cashier_id")
        if cashier_id:
            refund_qs = refund_qs.filter(processed_by_id=cashier_id)

        # Get order IDs from matching refunds
        refund_order_ids = refund_qs.values_list("order_id", flat=True)

        # Filter orders by status and matching refund IDs
        if order_status == "refunded":
            orders = Order.objects.filter(
                id__in=refund_order_ids,
            ).filter(Q(status="refunded") | Q(payment_status="partially_refunded"))
        else:  # 'cancelled' (voided)
            orders = Order.objects.filter(
                id__in=refund_order_ids,
                status="cancelled",
            )

        # Sort by most recent refund date
        orders = (
            orders.annotate(latest_refund_at=Max("refunds__processed_at"))
            .order_by("-latest_refund_at")
            .distinct()
        )

    else:
        # All / Completed / other tabs: filter by order creation date
        if origin == "this_terminal":
            orders = Order.objects.filter(channel="pos", pos_terminal=terminal)
        elif origin == "all_pos":
            orders = Order.objects.filter(channel="pos")
        else:  # 'all' - include web orders for return scenarios
            orders = Order.objects.all()

        # Apply date range on order creation date
        orders = orders.filter(
            created_at__date__gte=filter_date_from,
            created_at__date__lte=filter_date_to,
        ).order_by("-created_at")

        # Customer filter
        customer_id = request.query_params.get("customer_id")
        if customer_id:
            orders = orders.filter(user_id=customer_id)

        # Cashier filter
        cashier_id = request.query_params.get("cashier_id")
        if cashier_id:
            orders = orders.filter(cashier_id=cashier_id)

        # Status filter for completed/other
        if order_status:
            orders = orders.filter(status=order_status)

    # Pagination — validate strictly so bad params return a controlled 400
    # instead of raising ValueError / ZeroDivisionError / negative-slice errors.
    try:
        page = int(request.query_params.get("page", 1))
        page_size = int(request.query_params.get("page_size", 20))
    except (TypeError, ValueError):
        return Response(
            {
                "success": False,
                "error": {
                    "code": "INVALID_PAGINATION",
                    "message": "page and page_size must be integers.",
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )
    if page < 1 or page_size < 1:
        return Response(
            {
                "success": False,
                "error": {
                    "code": "INVALID_PAGINATION",
                    "message": "page and page_size must be positive integers.",
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )
    # Cap oversized page sizes rather than rejecting them, preserving the
    # previous min(page_size, 100) behaviour for existing clients.
    page_size = min(page_size, 100)
    start = (page - 1) * page_size
    end = start + page_size

    total = orders.count()

    # Prefetch for performance - primary_image is a property that uses images relation
    from catalog.models import ProductImage
    from orders.models import OrderItem

    orders_page = orders.prefetch_related(
        Prefetch(
            "items",
            queryset=OrderItem.objects.select_related("product").prefetch_related(
                Prefetch(
                    "product__images",
                    queryset=ProductImage.objects.select_related("media_asset").order_by(
                        "-is_primary", "position"
                    ),
                )
            ),
        ),
        "pos_payments",
    ).select_related("user", "cashier", "pos_terminal")[start:end]

    results = []
    for o in orders_page:
        # Get payment methods
        payment_methods = []
        for p in list(o.pos_payments.all())[:3]:
            method_info = {"method": p.method, "display": p.get_method_display()}
            if p.card_last_four:
                method_info["last_four"] = p.card_last_four
            payment_methods.append(method_info)

        results.append(
            {
                "id": o.id,
                "order_number": o.order_number,
                "status": o.status,
                "payment_status": o.payment_status,
                "channel": o.channel,
                "total": str(o.total_amount.amount),
                "currency": str(o.total_amount.currency),
                "item_count": o.total_item_quantity,
                "customer_name": o.user.get_full_name() if o.user else None,
                "customer_email": o.user.email if o.user else None,
                "cashier_name": o.cashier.get_full_name() if o.cashier else None,
                "terminal_name": o.pos_terminal.name if o.pos_terminal else None,
                "payment_methods": payment_methods,
                "item_thumbnails": _get_order_thumbnails(o, request, limit=4),
                "created_at": o.created_at.isoformat(),
            }
        )

    return Response(
        {
            "success": True,
            "results": results,
            "count": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size,
            "date_from": str(filter_date_from),
            "date_to": str(filter_date_to),
            "origin": origin,
        }
    )


@extend_schema(
    summary=_("Get order details"),
    description=_(
        "Returns full order details including items and payment breakdown. "
        "Supports both POS and web orders (for return scenarios). "
        "Requires staff authentication and valid POS license."
    ),
    responses={
        200: POSOrderSerializer,
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=POS_LICENSE_REQUIRED),
        404: OpenApiResponse(description=ORDER_NOT_FOUND),
    },
    tags=["POS - Orders"],
)
@api_view(["GET"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
def order_detail(request, order_id):
    """Get full order details (POS or web orders for return scenarios)."""
    from orders.models import Order

    try:
        order = (
            Order.objects.prefetch_related(
                "items",
                "pos_payments",
                "refunds",
                "refunds__processed_by",
            )
            .select_related(
                "user",
                "cashier",
                "pos_terminal",
            )
            .get(id=order_id)
        )
    except Order.DoesNotExist:
        return Response(
            {"success": False, "error": {"code": "NOT_FOUND", "message": "Order not found."}},
            status=status.HTTP_404_NOT_FOUND,
        )

    return Response({"success": True, "order": _serialize_order(order)})


@extend_schema(
    summary=_("Get receipt data for printing"),
    description=_(
        "Returns receipt-formatted data for a POS order including store info, "
        "items, payments, and footer text. Designed for ESC/POS thermal printers. "
        "Requires staff authentication and valid POS license."
    ),
    responses={
        200: POSReceiptSerializer,
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=POS_LICENSE_REQUIRED),
        404: OpenApiResponse(description=ORDER_NOT_FOUND),
    },
    tags=["POS - Orders"],
)
@api_view(["GET"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
def order_receipt(request, order_id):
    """Get receipt data for printing."""
    from core.models import SiteSettings
    from orders.models import Order

    try:
        order = (
            Order.objects.prefetch_related(
                "items",
                "pos_payments",
            )
            .select_related(
                "user",
                "cashier",
                "pos_terminal",
            )
            .get(id=order_id, channel="pos")
        )
    except Order.DoesNotExist:
        return Response(
            {"success": False, "error": {"code": "NOT_FOUND", "message": "Order not found."}},
            status=status.HTTP_404_NOT_FOUND,
        )

    settings = SiteSettings.objects.first()

    # Build store info
    store_name = settings.site_name if settings else "Store"
    store_address_parts = []
    if settings:
        for part in [
            getattr(settings, "address_line_1", ""),
            getattr(settings, "city", ""),
            getattr(settings, "state_province", ""),
            getattr(settings, "postal_code", ""),
            getattr(settings, "country", ""),
        ]:
            if part:
                store_address_parts.append(str(part))
    store_address = ", ".join(store_address_parts)
    store_phone = str(getattr(settings, "phone_number", "")) if settings else ""

    # Items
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

    # Payments
    payments = []
    total_change = Decimal("0")
    for p in order.pos_payments.all():
        change = Decimal("0")
        if p.change_given:
            change = (
                p.change_given.amount
                if hasattr(p.change_given, "amount")
                else Decimal(str(p.change_given))
            )
            total_change += change

        # Handle both MoneyField (.amount attr) and plain DecimalField values
        amount_val = p.amount.amount if hasattr(p.amount, "amount") else p.amount
        tendered_val = None
        if p.amount_tendered:
            tendered_val = (
                p.amount_tendered.amount
                if hasattr(p.amount_tendered, "amount")
                else p.amount_tendered
            )

        payments.append(
            {
                "method": p.method,
                "method_display": p.get_method_display(),
                "amount": str(amount_val),
                "amount_tendered": str(tendered_val) if tendered_val is not None else None,
                "change_given": str(change) if change else None,
                "card_last_four": p.card_last_four or "",
            }
        )

    # Get receipt template for the terminal's warehouse
    template_data = None
    from pos_app.models import ReceiptTemplate

    warehouse = order.pos_terminal.warehouse if order.pos_terminal else None
    template = None
    if warehouse:
        try:
            template = ReceiptTemplate.objects.select_related("logo").get(warehouse=warehouse)
        except ReceiptTemplate.DoesNotExist:
            pass
    if not template:
        try:
            template = ReceiptTemplate.objects.select_related("logo").get(warehouse__isnull=True)
        except ReceiptTemplate.DoesNotExist:
            pass

    if template:
        logo_url = ""
        if template.logo and template.logo.file:
            logo_url = request.build_absolute_uri(template.logo.file.url)
        template_data = {
            "paper_width": template.paper_width,
            "logo_url": logo_url,
            "header_text": template.get_effective_header(),
            "show_store_address": template.show_store_address,
            "address": template.get_effective_address(),
            "show_store_phone": template.show_store_phone,
            "phone": template.get_effective_phone(),
            "show_store_email": template.show_store_email,
            "email": template.get_effective_email(),
            "tax_id_label": template.tax_id_label,
            "tax_id_number": template.tax_id_number,
            "business_registration": template.business_registration,
            "show_sku": template.show_sku,
            "show_cashier": template.show_cashier,
            "show_terminal_name": template.show_terminal_name,
            "footer_text": template.footer_text,
            "return_policy": template.return_policy,
            "qr_enabled": template.qr_enabled,
            "qr_url": template.qr_url,
            "qr_label": template.qr_label,
            "show_powered_by": template.show_powered_by,
        }

    receipt = {
        "order_number": order.order_number,
        "store_name": template.get_effective_header() if template else store_name,
        "store_address": template.get_effective_address() if template else store_address,
        "store_phone": template.get_effective_phone() if template else store_phone,
        "terminal_name": order.pos_terminal.name if order.pos_terminal else "",
        "cashier_name": order.cashier.get_full_name() if order.cashier else "",
        "items": items,
        "subtotal": str(order.subtotal.amount),
        "tax_amount": str(order.tax_amount.amount),
        "discount_amount": str(order.discount_amount.amount),
        "total": str(order.total_amount.amount),
        "currency": str(order.total_amount.currency),
        "payments": payments,
        "change_given": str(total_change) if total_change else None,
        "date": order.created_at.isoformat(),
        "footer_text": template.footer_text if template else "Thank you for your purchase!",
        "template": template_data,
    }

    return Response({"success": True, "receipt": receipt})


import logging

logger = logging.getLogger(__name__)


def _one_refund_at_a_time(view):
    """Refuse to refund or void an order while someone is already refunding it."""

    @wraps(view)
    def guarded(request, order_id):
        try:
            with refunding(order_id):
                return view(request, order_id)
        except RefundInProgress as e:
            return _refuse("REFUND_IN_PROGRESS", str(e), status.HTTP_409_CONFLICT)
        except _Refused as e:
            return e.response

    return guarded


class _Refused(Exception):
    """Undoes the open transaction, and answers the till."""

    def __init__(self, code, message, http_status=status.HTTP_400_BAD_REQUEST):
        self.response = _refuse(code, message, http_status)


def _refuse(code, message, http_status=status.HTTP_400_BAD_REQUEST):
    return Response(
        {"success": False, "error": {"code": code, "message": message}}, status=http_status
    )


def _left_is_confirmed(order, left, user) -> bool:
    """
    Whether a cashier has seen that only ``left`` can be refunded, and asks again.

    The till shows the whole total for a full refund, and the prices before a discount for
    items. If we lowered the amount at once, a cashier who pays in cash would still hand out
    what the screen says. So the first request is refused and names the amount. A second one
    within two minutes refunds it, unless it comes so fast that nobody can have read it.
    """
    key, now = f"pos-refund-left:{order.pk}:{user.pk}", time.time()
    asked = cache.get(key)
    if asked and asked[0] == str(left) and now - asked[1] >= 1.5:
        cache.delete(key)
        return True
    cache.set(key, (str(left), now), timeout=120)
    return False


def _process_provider_refund_pos(
    order, refund_amount, reason, currency, refund=None, remember=None
):
    """Pay back to the card that was used on a connected terminal. Returns error string or None."""
    from djmoney.money import Money

    from payment_providers.models import PaymentTransaction
    from payment_providers.services.refund_service import RefundService
    from pos_api.views.terminal_provider import _get_provider_instance

    other_way = "Refund it on the card terminal itself, and record it here as Card (Manual)."
    payments = order.pos_payments.filter(method="terminal_card").exclude(provider_payment_id="")
    if not payments:
        return f"This order was not paid on a card terminal that Spwig can reach. {other_way}"
    provider, _account, error = _get_provider_instance(order.pos_terminal)
    if error or not provider:
        return f"The card terminal provider is not available. {other_way}"

    def key(payment):
        return f"rfnd:pos-{payment.pk}:{refund.pk}"

    sent = {
        row.transaction_id: row.amount.amount
        for row in PaymentTransaction.objects.filter(
            order=order, transaction_id__startswith="rfnd:pos-", status__in=("pending", "completed")
        )
    }

    def left_on(payment):
        return payment.amount - sum(
            amount for id, amount in sent.items() if id.startswith(f"rfnd:pos-{payment.pk}:")
        )

    # A sale can be paid with several cards. Continue with those of an earlier attempt first.
    parts = {payment: sent[key(payment)] for payment in payments if key(payment) in sent}
    rest = refund_amount - sum(parts.values())
    for payment in payments:
        part = min(rest, left_on(payment))
        if payment not in parts and part > 0:
            parts[payment] = part
            rest -= part
    if rest > 0:
        return f"Only {currency} {refund_amount - rest:.2f} is left of what was paid by card."

    repeatable = RefundService._callable_accepts_kwarg(provider.refund_payment, "idempotency_key")

    def pay(payment, part):
        def call(row):
            options = {"idempotency_key": row.metadata["provider_key"]} if repeatable else {}
            return provider.refund_payment(payment.provider_payment_id, amount=part, **options)

        return RefundService.pay_out(
            call,
            order_id=order.pk,
            transaction_id=key(payment),
            amount=Money(part, currency),
            settlement=Money(part, currency),
            repeatable=repeatable,
            check=lambda: "This refund is paid." if is_paid(refund.pk) else "",
            metadata={"refund_reason": reason, "pos_payment": payment.pk, **(remember or {})},
            tender_type="terminal_card",
        )

    done = 0
    for payment, part in parts.items():
        success, paid, message = pay(payment, part)
        if not success:
            problem = _problem(paid, message)
            if done:
                problem = f"{currency} {done:.2f} was paid back, but not the rest: {problem}"
            return problem
        done += part
    return None


def _problem(paid, message) -> str:
    """Return why a provider has not paid. If that is unclear, the refund stays open."""
    if paid:
        raise RefundUnclear(message)
    return str(message)


def _refund_to_gift_card(order, amount, refund, user) -> None:
    """Pay back to the gift cards that an order was paid with."""
    from django.core.exceptions import ValidationError
    from djmoney.money import Money

    from catalog.models import GiftCard
    from catalog.services.gift_card_tender_service import GiftCardTenderError, GiftCardTenderService
    from orders.services.tender_refund_allocator import TenderRefundAllocator

    currency, rest = order.total_amount.currency, amount
    try:
        # Online orders
        for capture in TenderRefundAllocator.captures_for(order):
            part = min(rest, TenderRefundAllocator.refundable_on(capture).amount)
            if capture.tender_type == "gift_card" and part > 0:
                GiftCardTenderService.refund_to_card(
                    capture, amount=Money(part, currency), refund_ref=refund.pk
                )
                rest -= part
        # Sales at the till. Earlier refunds went to the first cards.
        earlier = order.refunds.filter(refund_method="gift_card", status="completed")
        back = sum((refund.total_amount.amount for refund in earlier), Decimal("0"))
        for payment in order.pos_payments.filter(method="gift_card").order_by("pk"):
            used = min(back, payment.amount)
            back -= used
            part = min(rest, payment.amount - used)
            if part > 0:
                code = payment.gift_card_code.strip()  # as the cashier typed it
                card = GiftCard.objects.filter(code__iexact=code).first()
                if not card or not card.is_active or card.is_expired:
                    raise GiftCardTenderError("The gift card is no longer valid.")
                card.adjust_balance(
                    Money(part, currency), f"Refund of order {order.order_number}", user
                )
                rest -= part
    except (GiftCardTenderError, ValidationError) as e:
        raise _Refused("GIFT_CARD_REFUND_FAILED", f"{e} Choose another way to refund.") from e
    if rest:
        raise _Refused(
            "NOT_PAID_BY_GIFT_CARD",
            f"Only {currency} {amount - rest:.2f} can go back to a gift card, because no more "
            "was paid with one. Choose another way to refund.",
        )


def _process_provider_refund_web(
    order, refund_method, refund_amount, reason, currency, refund=None, remember=None
):
    """Trigger a provider refund for a web payment transaction. Returns error string or None."""
    from payment_providers.models import PaymentTransaction
    from payment_providers.services.refund_service import RefundService

    # Extract provider slug from refund_method (e.g. "provider_airwallex" → "airwallex")
    provider_slug = refund_method.replace("provider_", "", 1)

    # Find the charge transaction for this order + provider
    try:
        original_txn = PaymentTransaction.objects.select_related("provider_account__component").get(
            order=order,
            transaction_type="charge",
            # "completed" is the live vocabulary; "succeeded" is not in
            # PaymentTransaction.STATUS_CHOICES and matched zero rows, so this
            # lookup always missed and the web refund route was dead.
            status="completed",
            provider_account__component__slug=provider_slug,
        )
    except PaymentTransaction.DoesNotExist:
        return f"No payment transaction found for provider '{provider_slug}'."
    except PaymentTransaction.MultipleObjectsReturned:
        # Multiple charges — use the most recent
        original_txn = (
            PaymentTransaction.objects.select_related("provider_account__component")
            .filter(
                order=order,
                transaction_type="charge",
                status="completed",
                provider_account__component__slug=provider_slug,
            )
            .order_by("-created_at")
            .first()
        )

    success, paid, message = RefundService.create_refund(
        original_transaction=original_txn,
        refund_amount=refund_amount,
        reason=reason,
        idempotency_key=refund.pk if refund else None,
        remember=remember,
    )
    return None if success else _problem(paid, message)


@extend_schema(
    summary=_("Process order refund"),
    description=_(
        "Process a full or partial refund for a POS order. For partial refunds, "
        "specify the items and quantities to refund. Creates a Refund record and "
        "updates the order and shift totals. "
        "Requires an open shift on the terminal. "
        "Requires staff authentication and valid POS license."
    ),
    request={
        "application/json": {
            "type": "object",
            "properties": {
                "refund_type": {
                    "type": "string",
                    "enum": ["full", "partial"],
                    "description": "Full or partial refund",
                },
                "items": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "order_item_id": {"type": "integer"},
                            "quantity": {"type": "integer"},
                        },
                        "required": ["order_item_id", "quantity"],
                    },
                    "description": "Items to refund (for partial refunds)",
                },
                "reason": {
                    "type": "string",
                    "enum": [
                        "customer_request",
                        "damaged",
                        "wrong_item",
                        "defective",
                        "not_as_described",
                        "other",
                    ],
                    "description": "Reason for the refund",
                },
                "notes": {"type": "string", "description": "Staff notes"},
            },
            "required": ["refund_type", "reason"],
        },
    },
    responses={
        200: OpenApiResponse(description=_("Refund processed successfully")),
        400: OpenApiResponse(description=_("Invalid refund request or order already refunded")),
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=POS_LICENSE_REQUIRED),
        404: OpenApiResponse(description=ORDER_NOT_FOUND),
        409: OpenApiResponse(description=NO_OPEN_SHIFT),
    },
    tags=["POS - Orders"],
)
@api_view(["POST"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
@_one_refund_at_a_time
def refund_order(request, order_id):
    """Process a refund for a POS order."""
    from djmoney.money import Money

    from orders.models import Order, Refund

    # Check POS refund permission
    err = check_pos_permission(request, "pos_refund")
    if err:
        return err

    terminal, err = get_terminal(request)
    if err:
        return err
    shift, err = get_open_shift(request, terminal)
    if err:
        return err

    try:
        order = Order.objects.prefetch_related("items").get(id=order_id)
    except Order.DoesNotExist:
        return Response(
            {"success": False, "error": {"code": "NOT_FOUND", "message": "Order not found."}},
            status=status.HTTP_404_NOT_FOUND,
        )

    data = POSRefundRequestSerializer(data=request.data)
    if not data.is_valid():
        field, problems = next(iter(data.errors.items()))
        return _refuse("INVALID_REQUEST", f"{field}: {problems[0]}")
    refund_type = data.validated_data["refund_type"]
    refund_items = data.validated_data["items"]
    refund_method = data.validated_data["refund_method"]

    currency = str(order.total_amount.currency)

    earlier = _earlier_attempt(order, request.user, terminal, data.validated_data)
    if earlier and earlier.status == "completed":
        return _refunded(order.pk, earlier.total_amount.amount, again=True)
    if not earlier and order.status == "refunded":
        return _refuse("ALREADY_REFUNDED", "Order is already fully refunded.")

    # Calculate refund amount before the atomic block (for item validation)
    totals = refund_totals(order)
    money_left = totals.left
    if not earlier and not totals.paid and order.total_amount.amount:
        return _refuse("NOT_PAID", "This order was not paid, so there is nothing to refund.")
    if not earlier and totals.paid and not money_left:
        return _refuse("ALREADY_REFUNDED", "Order is already fully refunded.")
    units_before = _with_bundle_parts(order, _refunded_units(order))
    if refund_type == "full":
        refund_amount = order.total_amount.amount
        items_json = []
    else:
        refund_amount = Decimal("0")
        items_json = []
        refunded_units = dict(units_before)
        for ri in refund_items:
            try:
                order_item = order.items.get(id=ri["order_item_id"])
            except Exception:
                return Response(
                    {
                        "success": False,
                        "error": {
                            "code": "ITEM_NOT_FOUND",
                            "message": f"Order item {ri.get('order_item_id')} not found.",
                        },
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            requested = ri.get("quantity")
            already_refunded = refunded_units.get(str(order_item.id), 0)
            left = order_item.quantity - already_refunded
            # Refused, not lowered: the till has already shown the cashier the amount.
            if type(requested) is not int or requested < 1 or requested > left:
                return Response(
                    {
                        "success": False,
                        "error": {
                            "code": "INVALID_QUANTITY",
                            "message": (
                                f"{order_item.product_name}: choose a quantity from 1 to {left}."
                                if left > 0
                                else f"{order_item.product_name} is already refunded."
                            ),
                        },
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            qty = requested
            refunded_units[str(order_item.id)] = already_refunded + qty
            item_refund = order_item.unit_price.amount * qty
            refund_amount += item_refund
            items_json.append(
                {
                    "order_item_id": order_item.id,
                    "quantity": qty,
                    "amount": str(item_refund),
                }
            )

    if not earlier and refund_amount > money_left:
        if not _left_is_confirmed(order, money_left, request.user):
            return _refuse(
                "ONLY_A_PART_IS_LEFT",
                f"Only {currency} {money_left:.2f} of this order is left to refund. "
                f"To refund {currency} {money_left:.2f}, confirm again.",
            )
        refund_amount = money_left
        for item in items_json:  # so that they add up to what is refunded
            item["amount"] = str(min(Decimal(item["amount"]), money_left))
            money_left -= Decimal(item["amount"])

    by_provider = refund_method == "terminal_card" or refund_method.startswith("provider_")
    # Cash is handed out, or a gift card credited, together with everything else. What a provider
    # pays is recorded first, so that it is never sent twice.
    with transaction.atomic(durable=True):
        order = lock_for_refund(order.pk)
        refund = earlier
        if not refund:
            if refund_totals(order).left != totals.left:
                raise _Refused(
                    "JUST_REFUNDED",
                    "Someone else has just refunded this order or a part of it. Check what is "
                    "left, and try again.",
                    status.HTTP_409_CONFLICT,
                )
            refund = Refund.objects.create(
                order=order,
                processed_by=request.user,
                pos_terminal=terminal,
                refund_type=refund_type,
                reason=data.validated_data["reason"],
                status="processing",
                refund_method=refund_method,
                refund_method_display=data.validated_data["refund_method_display"],
                total_amount=Money(refund_amount, currency),
                items_json=items_json,
                staff_notes=data.validated_data["notes"],
                processed_at=timezone.now(),
            )
        if not by_provider:
            _finish_refund(order, refund, shift, terminal, data.validated_data, request.user)

    if by_provider:
        try:
            _pay_by_provider(order, refund, shift, terminal, data.validated_data)
        except RefundUnclear as e:
            raise _Refused("REFUND_UNCLEAR", str(e), status.HTTP_409_CONFLICT) from e
        except RefundAllocationError as e:
            raise _Refused("PROVIDER_REFUND_FAILED", str(e)) from e
        with transaction.atomic():
            order = lock_for_refund(order.pk)
            _finish_refund(order, refund, shift, terminal, data.validated_data, request.user)
    return _refunded(order.pk, refund.total_amount.amount)


def _earlier_attempt(order, user, terminal, data):
    """
    Return the refund that this request repeats, if it does.

    The till sends every request again if it was answered with an error, or not at all. A refund
    that was started is continued then. One that was finished a moment ago is not made again: two
    units that are refunded one by one take a cashier longer.

    Raises:
        _Refused: If another refund of the order has to be finished first
    """

    def lines(items):
        return sorted(f"{item.get('order_item_id')} x {item.get('quantity')}" for item in items)

    wanted = lines(data["items"])

    def same(refund):
        items = lines(refund.items_json)
        return (refund.refund_type, refund.refund_method, items) == (
            data["refund_type"],
            data["refund_method"],
            wanted if data["refund_type"] == "partial" else [],
        )

    for refund in order.refunds.filter(status="processing"):
        # Others wait in the admin, and nothing was paid for them yet
        if refund.pos_terminal_id or transactions_of(refund).exists():
            if same(refund) and refund.pos_terminal_id:
                return refund
            raise _Refused(
                "REFUND_UNFINISHED",
                f"A refund of {refund.total_amount} is not finished. Repeat that one, or finish it "
                "in the list of refunds in the admin.",
                status.HTTP_409_CONFLICT,
            )
    a_moment_ago = timezone.now() - timedelta(seconds=6)
    done = order.refunds.filter(
        status="completed", processed_by=user, pos_terminal=terminal, processed_at__gt=a_moment_ago
    ).first()
    return done if done and same(done) else None


def continue_for_till(refund, till: dict) -> None:
    """
    Go on with a refund that a till has started, for staff in the admin.

    Args:
        refund: The refund
        till: What ``_pay_by_provider`` has saved

    Raises:
        RefundUnclear: If the payment provider may have paid, or not
        RefundAllocationError: If it has refused
    """
    from pos_app.models import POSShift, POSTerminal

    order = refund.order
    shift = POSShift.objects.filter(pk=till["shift"]).first()
    terminal = POSTerminal.objects.filter(pk=till["terminal"]).first()
    _pay_by_provider(order, refund, shift, terminal, till)
    with transaction.atomic():
        order = lock_for_refund(refund.order_id)
        _finish_refund(order, refund, shift, terminal, till, refund.processed_by)


def _pay_by_provider(order, refund, shift, terminal, data) -> None:
    """
    Let the payment provider pay a refund, unless it has done so in an earlier attempt.

    Raises:
        RefundUnclear, RefundAllocationError: The same as ``continue_for_till``
    """
    from djmoney.money import Money

    amount, currency = refund.total_amount.amount, str(refund.total_amount.currency)
    till = {
        "shift": str(shift.pk) if shift else None,
        "terminal": str(terminal.pk) if terminal else None,
        "return_to_stock": data["return_to_stock"],
    }
    remember = {"till": till}
    if refund.refund_method == "terminal_card":
        problem = _process_provider_refund_pos(
            order, amount, refund.reason, currency, refund, remember
        )
    else:
        problem = _process_provider_refund_web(
            order, refund.refund_method, amount, refund.reason, currency, refund, remember
        )
    if not problem:
        return
    give_up(refund, problem)
    # Of several cards, some may have their money. That is a refund of its own. The goods and the
    # rest of the money are for the next one.
    done = transactions_of(refund).filter(status="completed")
    if done:
        with transaction.atomic():
            order = lock_for_refund(order.pk)
            refund.refresh_from_db()
            paid = sum(row.settlement_amount.amount for row in done)
            refund.total_amount = Money(paid, currency)
            refund.refund_type, refund.items_json, refund.status = "partial", [], "processing"
            refund.save()
            nothing_back = {"return_to_stock": False}
            _finish_refund(order, refund, shift, terminal, nothing_back, refund.processed_by)
    raise RefundAllocationError(problem)


def _finish_refund(order, refund, shift, terminal, data, user) -> None:
    """Record a refund that is paid: on the order, in the shift and in the stock."""
    warehouse_id = terminal.warehouse_id if terminal else None
    _lock_goods(order, warehouse_id)
    refund.refresh_from_db()
    if refund.status == "completed":  # by someone in the admin
        return
    before, amount = refund_totals(order), refund.total_amount.amount
    units_before = _with_bundle_parts(order, _refunded_units(order))
    if refund.refund_method == "gift_card":
        _refund_to_gift_card(order, amount, refund, user)

    refund.status, refund.processed_at = "completed", timezone.now()
    refund.compute_base_amounts()
    refund.save()
    paid = transactions_of(refund).filter(status="completed")
    # A provider's refund is in the amount already
    added = amount if refund.refund_method == "gift_card" or not paid.exists() else 0
    all_is_back = record_refunded(order, before.refunded + added)
    parts = [
        {
            "tender_type": refund.refund_method,
            "amount": refund.total_amount,
            "name": refund.refund_method_display,
        }
    ]
    refund.tell_customer(parts if refund.refund_method else [])

    # An online order stays shipped, or cancelled, when a part of it is refunded
    if all_is_back or order.channel == "pos":
        order.status = "refunded" if all_is_back else "processing"
        order.save(update_fields=["status", "updated_at"])
    finish_full_refund(order)
    if shift:
        type(shift).objects.filter(pk=shift.pk).update(total_refunds=F("total_refunds") + amount)

    if data["return_to_stock"] and warehouse_id:
        units = Counter()
        for item in refund.items_json:  # the same one can be in there twice
            units[str(item["order_item_id"])] += item["quantity"]
        units = _with_bundle_parts(order, units)
        for item in order.items.all():  # no more than earlier refunds left over
            left_over = item.quantity - units_before.get(str(item.pk), 0)
            if refund.refund_type == "full" or units.get(str(item.pk), 0) > left_over:
                units[str(item.pk)] = left_over
        _return_refund_stock(order, units, warehouse_id, user)


def _refunded(order_id, amount, again=False) -> Response:
    """Tell the till that an order was refunded, now or by the same request a moment ago."""
    from orders.models import Order

    answer = {
        "success": True,
        "message": f"Refund of {amount} {'was already ' if again else ''}processed.",
        "refund_amount": str(amount),
    }
    try:
        order = (
            Order.objects.prefetch_related(
                "items", "pos_payments", "refunds", "refunds__processed_by"
            )
            .select_related("user", "cashier", "pos_terminal")
            .get(id=order_id)
        )
        answer["order"] = _serialize_order(order)
    except Exception:
        # The money is out, so it would be wrong to say that something failed
        logger.exception(f"Could not describe order {order_id} after its refund")
    return Response(answer)


@extend_schema(
    summary=_("Void a POS order"),
    description=_(
        "Cancel a POS order from the current shift. Only orders placed during "
        "the current open shift can be voided. This creates a full refund and "
        "reverses all payment and inventory changes. "
        "Requires an open shift on the terminal. "
        "Requires staff authentication and valid POS license."
    ),
    responses={
        200: OpenApiResponse(description=_("Order voided successfully")),
        400: OpenApiResponse(description=_("Order cannot be voided (not from current shift)")),
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=POS_LICENSE_REQUIRED),
        404: OpenApiResponse(description=ORDER_NOT_FOUND),
        409: OpenApiResponse(description=NO_OPEN_SHIFT),
    },
    tags=["POS - Orders"],
)
@api_view(["POST"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
@_one_refund_at_a_time
def void_order(request, order_id):
    """Void a POS order from the current shift."""
    from djmoney.money import Money

    from orders.models import Order, Refund

    # Check POS void permission
    err = check_pos_permission(request, "pos_void")
    if err:
        return err

    terminal, err = get_terminal(request)
    if err:
        return err
    shift, err = get_open_shift(request, terminal)
    if err:
        return err

    try:
        order = Order.objects.get(id=order_id, channel="pos")
    except Order.DoesNotExist:
        return Response(
            {"success": False, "error": {"code": "NOT_FOUND", "message": "Order not found."}},
            status=status.HTTP_404_NOT_FOUND,
        )

    # Only allow voiding orders from the current shift
    order_payments = order.pos_payments.filter(shift=shift)
    if not order_payments.exists():
        return Response(
            {
                "success": False,
                "error": {
                    "code": "NOT_CURRENT_SHIFT",
                    "message": "Only orders from the current shift can be voided.",
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    if order.status == "cancelled":
        return Response(
            {
                "success": False,
                "error": {"code": "ALREADY_VOIDED", "message": "Order is already voided."},
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    if order.status == "refunded":
        return _refuse("ALREADY_REFUNDED", "Order is already fully refunded.")
    if order.pos_payments.filter(method__in=("terminal_card", "gift_card")).exists():
        return _refuse(
            "REFUND_INSTEAD",
            "This sale was paid by card terminal or gift card. Refund it, so that the customer "
            "gets the money back.",
        )

    currency = str(order.total_amount.currency)
    refund_amount = order.total_amount.amount

    with transaction.atomic():
        order = lock_for_refund(order.pk)
        totals = refund_totals(order)
        if totals.refunded or totals.waiting:
            raise _Refused(
                "PARTLY_REFUNDED", "A part of this order was refunded. Refund the rest instead."
            )

        # Create void refund
        void_refund = Refund.objects.create(
            order=order,
            processed_by=request.user,
            pos_terminal=terminal,
            refund_type="full",
            reason="other",
            status="completed",
            total_amount=Money(refund_amount, currency),
            staff_notes="Voided at POS",
            processed_at=timezone.now(),
        )
        void_refund.compute_base_amounts()
        void_refund.save(
            update_fields=[
                "total_amount_base",
                "shipping_refund_amount_base",
                "tax_refund_amount_base",
            ]
        )
        record_refunded(order, refund_amount)
        order.status, order.payment_status = "cancelled", "refunded"
        order.save(update_fields=["status", "payment_status", "updated_at"])

        # The sale never happened, so it is not a refund as well
        type(shift).objects.filter(pk=shift.pk).update(
            total_sales=Greatest(F("total_sales") - refund_amount, Decimal("0")),
            total_transactions=Greatest(F("total_transactions") - 1, 0),
        )

        # Return stock
        _return_pos_stock(order, terminal.warehouse_id)

    return Response(
        {
            "success": True,
            "message": "Order voided.",
            "order": _serialize_order(order),
        }
    )


def _return_pos_stock(order, warehouse_id):
    """Return stock to warehouse for voided/refunded orders.

    Uses atomic F() update to prevent lost updates under concurrency
    (two simultaneous refunds could otherwise both read the same on_hand
    and the last .save() would win, losing one increment).
    """
    from django.db.models import F

    from catalog.models import StockItem

    for item in order.items.all():
        if not item.product.track_inventory:
            continue
        StockItem.objects.filter(
            product=item.product,
            variant=item.variant,
            warehouse_id=warehouse_id,
        ).update(on_hand=F("on_hand") + item.quantity)


def _refunded_units(order) -> dict[str, int]:
    """Count the units of each order item that completed refunds have already covered."""
    units: dict[str, int] = {}
    for items in order.refunds.filter(status="completed").values_list("items_json", flat=True):
        for item in items or []:
            item_id, quantity = str(item.get("order_item_id")), item.get("quantity")
            if isinstance(quantity, int) and quantity > 0:
                units[item_id] = units.get(item_id, 0) + quantity
    return units


def _lock_goods(order, warehouse_id) -> None:
    """
    Lock an order, its items and all their stock that a refund can change.

    Closing an order frees what it reserved, and returned goods go into the stock of the till's
    warehouse. Locking both at once, in one order, keeps two refunds from waiting for each other.
    """
    from catalog.services import fulfillment_service

    list(type(order).objects.select_for_update().filter(pk=order.pk).values("pk"))
    items = order.items.select_for_update(of=("self",)).order_by("pk")
    fulfillment_service.lock_stock(
        (item.product_id, item.variant_id, place)
        for item in items
        for place in (warehouse_id, item.warehouse_id)
        if place
    )


def _with_bundle_parts(order, units) -> dict[str, int]:
    """Add the parts of refunded bundles to units that are counted by order item ID."""
    units = dict(units)
    for part in order.items.filter(parent_bundle__isnull=False).select_related("parent_bundle"):
        bundles, sold = units.get(str(part.parent_bundle_id), 0), part.parent_bundle.quantity
        if bundles and sold:
            more = part.quantity * bundles // sold
            units[str(part.pk)] = min(units.get(str(part.pk), 0) + more, part.quantity)
    return units


def _return_refund_stock(order, units, warehouse_id, user):
    """Return refunded items to stock with audit trail. ``units`` are counted by order item ID."""
    from catalog.services import fulfillment_service

    for item in order.items.select_related("product", "variant").order_by("pk"):
        if units.get(str(item.pk), 0) > 0:
            item.order = order
            fulfillment_service.return_refunded(item, units[str(item.pk)], warehouse_id, user)


@extend_schema(
    summary=_("List POS cashiers"),
    description=_(
        "Returns list of staff members who have processed POS orders. "
        "Used to populate the cashier filter dropdown. "
        "Requires staff authentication and valid POS license."
    ),
    responses={
        200: OpenApiResponse(
            description=_("List of cashiers"),
            examples=[
                OpenApiExample(
                    "Success",
                    value={
                        "success": True,
                        "cashiers": [
                            {"id": 1, "first_name": "Jane", "last_name": "Doe"},
                            {"id": 2, "first_name": "John", "last_name": "Smith"},
                        ],
                    },
                )
            ],
        ),
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=POS_LICENSE_REQUIRED),
    },
    tags=["POS - Orders"],
)
@api_view(["GET"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
def cashier_list(request):
    """List cashiers who have processed POS orders."""
    from django.contrib.auth import get_user_model

    User = get_user_model()

    terminal, err = get_terminal(request)
    if err:
        return err

    cashiers = (
        User.objects.filter(pos_orders__isnull=False)
        .distinct()
        .values("id", "first_name", "last_name")
    )

    return Response({"success": True, "cashiers": list(cashiers)})
