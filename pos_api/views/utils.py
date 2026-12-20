"""
POS API shared utilities.

Common helpers used across POS view modules for terminal resolution,
shift management, and cart serialization.
"""

from rest_framework import status
from rest_framework.response import Response


def get_terminal(request):
    """
    Get POSTerminal from X-Terminal-UUID header.

    Returns:
        Tuple of (terminal, error_response). On success error_response is None.
        On failure terminal is None and error_response is a Response.
    """
    import uuid as uuid_lib

    terminal_uuid = request.headers.get("X-Terminal-UUID")
    if not terminal_uuid:
        return None, Response(
            {
                "success": False,
                "error": {
                    "code": "TERMINAL_REQUIRED",
                    "message": "X-Terminal-UUID header is required.",
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Validate UUID format before DB query to return clean 400 instead of 500
    try:
        uuid_lib.UUID(terminal_uuid)
    except (ValueError, AttributeError):
        return None, Response(
            {
                "success": False,
                "error": {
                    "code": "INVALID_UUID",
                    "message": "Invalid terminal UUID format.",
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    from pos_app.models import POSTerminal

    try:
        terminal = POSTerminal.objects.select_related("warehouse").get(
            uuid=terminal_uuid, is_active=True
        )
        return terminal, None
    except POSTerminal.DoesNotExist:
        return None, Response(
            {
                "success": False,
                "error": {
                    "code": "TERMINAL_NOT_FOUND",
                    "message": "Terminal not found or inactive.",
                },
            },
            status=status.HTTP_404_NOT_FOUND,
        )


def get_warehouse_id(request):
    """Extract warehouse ID from terminal UUID header or query param."""
    warehouse_id = request.query_params.get("warehouse_id")
    if warehouse_id:
        try:
            return int(warehouse_id)
        except ValueError:
            return None

    terminal_uuid = request.headers.get("X-Terminal-UUID")
    if terminal_uuid:
        from pos_app.models import POSTerminal

        try:
            terminal = POSTerminal.objects.get(uuid=terminal_uuid, is_active=True)
            return terminal.warehouse_id
        except POSTerminal.DoesNotExist:
            pass

    return None


def get_open_shift(request, terminal):
    """
    Get the open shift for the current cashier on the given terminal.

    Returns:
        Tuple of (shift, error_response). On success error_response is None.
        On failure shift is None and error_response is a Response.
    """
    from pos_app.models import POSShift

    shift = POSShift.objects.filter(
        terminal=terminal,
        cashier=request.user,
        ended_at__isnull=True,
    ).first()

    if not shift:
        return None, Response(
            {
                "success": False,
                "error": {
                    "code": "NO_OPEN_SHIFT",
                    "message": "No open shift found. Please open a shift first.",
                },
            },
            status=status.HTTP_409_CONFLICT,
        )

    return shift, None


def get_terminal_currency(request):
    """Get effective currency for the terminal making this request."""
    terminal_uuid = request.headers.get("X-Terminal-UUID")
    if terminal_uuid:
        from pos_app.models import POSTerminal

        try:
            terminal = POSTerminal.objects.get(uuid=terminal_uuid, is_active=True)
            return terminal.effective_currency
        except POSTerminal.DoesNotExist:
            pass
    from core.models import SiteSettings

    settings = SiteSettings.objects.first()
    return str(settings.default_currency) if settings else "EUR"


def serialize_cart(cart, currency=None, request=None):
    """
    Build full cart response dict for POS endpoints.

    Returns a dict compatible with POSCartSerializer.
    When ``request`` is provided, tax is calculated via TaxService using
    the terminal's warehouse location.
    """
    if not currency:
        from core.models import SiteSettings

        settings = SiteSettings.objects.first()
        currency = str(settings.default_currency) if settings else "EUR"

    # The price the till charges: manual discounts, vouchers and tax, as checkout works
    # them out, so what is shown is what is paid
    from pos_app.services.till_pricing import manual_discount_amount, price_till_cart

    terminal = None
    if request:
        try:
            terminal, _err = get_terminal(request)
        except Exception:
            terminal = None
    price = price_till_cart(
        cart,
        list(cart.items.select_related("product", "variant").filter(parent_bundle__isnull=True)),
        terminal,
    )

    items_data = []
    for item in (
        cart.items.select_related("product", "variant")
        .filter(parent_bundle__isnull=True)
        .order_by("id")
    ):
        image = None
        if hasattr(item.product, "images") and item.product.images.exists():
            primary = (
                item.product.images.select_related("media_asset").filter(is_primary=True).first()
                or item.product.images.select_related("media_asset").first()
            )
            if primary and primary.media_asset:
                image = primary.media_asset.get_thumbnail("medium")

        # Calculate item manual discount
        item_manual_discount = None
        if hasattr(item, "manual_discount_type") and item.manual_discount_type != "none":
            item_line_total = item.unit_price.amount * item.quantity if item.unit_price else 0
            calculated_discount = manual_discount_amount(
                item.manual_discount_type, item.manual_discount_value, item_line_total
            )
            item_manual_discount = {
                "type": item.manual_discount_type,
                "value": str(item.manual_discount_value),
                "calculated_amount": str(calculated_discount),
                "reason": item.manual_discount_reason or "",
                "applied_by": (
                    item.manual_discount_applied_by.get_full_name()
                    or item.manual_discount_applied_by.username
                )
                if item.manual_discount_applied_by
                else None,
                "approved_by": (
                    item.manual_discount_approved_by.get_full_name()
                    or item.manual_discount_approved_by.username
                )
                if item.manual_discount_approved_by
                else None,
                "approved_by_id": item.manual_discount_approved_by_id,
            }

        item_dict = {
            "id": item.id,
            "product_id": item.product_id,
            "product_name": str(item.product.name),
            "variant_id": item.variant_id,
            "variant_name": item.variant.name if item.variant else "",
            "sku": item.variant.sku
            if item.variant and item.variant.sku
            else (item.product.sku or ""),
            "quantity": item.quantity,
            "unit_price": str(item.unit_price.amount) if item.unit_price else "0.00",
            "line_total": str(item.total_price.amount) if item.total_price else "0.00",
            "image": image,
            "manual_discount": item_manual_discount,
        }

        # Include component breakdown for configurable/bundle products
        child_items = cart.items.filter(parent_bundle=item).select_related(
            "product", "variant", "variant__image_asset"
        )
        if child_items.exists():
            is_bundle = item.product.product_type == "bundle"
            children_data = []
            for child in child_items:
                child_image = None
                if child.variant and child.variant.image_asset:
                    child_image = child.variant.image_asset.get_thumbnail("medium")
                if (
                    not child_image
                    and hasattr(child.product, "images")
                    and child.product.images.exists()
                ):
                    child_primary = (
                        child.product.images.select_related("media_asset")
                        .filter(is_primary=True)
                        .first()
                        or child.product.images.select_related("media_asset").first()
                    )
                    if child_primary and child_primary.media_asset:
                        child_image = child_primary.media_asset.get_thumbnail("medium")
                children_data.append(
                    {
                        "id": child.id,
                        "product_name": str(child.product.name),
                        "variant_name": child.variant.name if child.variant else "",
                        "quantity": child.quantity,
                        "unit_price": str(child.unit_price.amount) if child.unit_price else "0.00",
                        "image": child_image,
                    }
                )
            if is_bundle:
                item_dict["is_bundle"] = True
            else:
                item_dict["is_configurable"] = True
            item_dict["components"] = children_data

        items_data.append(item_dict)

    subtotal = str(cart.subtotal.amount) if hasattr(cart.subtotal, "amount") else str(cart.subtotal)
    (str(cart.grand_total.amount) if hasattr(cart.grand_total, "amount") else str(cart.grand_total))

    discount_amount = "0.00"
    if hasattr(cart, "voucher_discount_amount") and cart.voucher_discount_amount:
        discount_amount = str(
            cart.voucher_discount_amount.amount
            if hasattr(cart.voucher_discount_amount, "amount")
            else cart.voucher_discount_amount
        )

    voucher_code = None
    if hasattr(cart, "applied_vouchers"):
        first_voucher = cart.applied_vouchers.first()
        if first_voucher:
            voucher_code = (
                first_voucher.voucher.code
                if hasattr(first_voucher, "voucher")
                else str(first_voucher)
            )

    # Build cart-level manual discount
    cart_manual_discount = None
    if hasattr(cart, "pos_manual_discount_type") and cart.pos_manual_discount_type != "none":
        from decimal import Decimal

        # Of the lines after their own discounts, as charged
        calculated_discount = price.sale_discount
        cart_manual_discount = {
            "type": cart.pos_manual_discount_type,
            "value": str(cart.pos_manual_discount_value),
            "calculated_amount": str(calculated_discount),
            "reason": cart.pos_manual_discount_reason or "",
            "applied_by": (
                cart.pos_manual_discount_applied_by.get_full_name()
                or cart.pos_manual_discount_applied_by.username
            )
            if cart.pos_manual_discount_applied_by
            else None,
            "approved_by": (
                cart.pos_manual_discount_approved_by.get_full_name()
                or cart.pos_manual_discount_approved_by.username
            )
            if cart.pos_manual_discount_approved_by
            else None,
            "approved_by_id": cart.pos_manual_discount_approved_by_id,
        }

    from decimal import Decimal

    tax_amount_decimal = price.tax
    tax_rate_display = Decimal("0")
    taxed = sum((amount for _product, _quantity, amount in price.taxable), Decimal("0"))
    if taxed > 0:
        # Effective rate for display
        tax_rate_display = (tax_amount_decimal / taxed).quantize(Decimal("0.0001"))
    total_decimal = price.total

    return {
        "id": cart.id,
        "items": items_data,
        "item_count": len(items_data),
        "subtotal": subtotal,
        "tax_amount": str(tax_amount_decimal),
        "tax_rate": str(tax_rate_display),
        "discount_amount": discount_amount,
        # Line and sale manual discounts together, as taken off the total
        "manual_discount_amount": str(price.manual_discount),
        "total": str(total_decimal),
        "currency": currency,
        "voucher_code": voucher_code,
        "manual_discount": cart_manual_discount,
    }
