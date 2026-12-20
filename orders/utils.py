import logging
from decimal import ROUND_HALF_UP, Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F, Q
from django.db.models.functions import Greatest
from django.utils.translation import gettext_lazy as _
from djmoney.money import Money

from .models import Address, Order, OrderItem, OrderNote

logger = logging.getLogger(__name__)

ZERO = Decimal("0")


def validate_order_editable(order):
    """
    Check if an order can be edited based on its status
    Returns tuple: (is_editable, reason)
    """
    # Allow editing for draft, pending and processing orders
    editable_statuses = ["draft", "pending", "processing"]

    if order.status in editable_statuses:
        return True, None

    # For other statuses, provide specific reasons
    status_messages = {
        "shipped": _("Cannot edit order - already shipped. Please create a return/refund instead."),
        "delivered": _(
            "Cannot edit order - already delivered. Please create a return/refund instead."
        ),
        "cancelled": _("Cannot edit cancelled order. Please create a new order instead."),
        "refunded": _("Cannot edit refunded order."),
    }

    return False, status_messages.get(order.status, _("This order cannot be edited"))


def _tax_by_rates(order):
    """Calculate the tax of an order like checkout does, with the tax rates of the store."""
    from cart.services.tax_service import TaxService

    lines = order.items.filter(parent_bundle=None).select_related("product")
    return TaxService.calculate_tax(
        items=[(item.product, item.quantity, item.total_price.amount) for item in lines],
        shipping_cost=order.shipping_cost.amount if order.shipping_cost else ZERO,
        country=order.shipping_country or "",
        state=order.shipping_state or "",
        city=order.shipping_city or "",
        postal_code=order.shipping_postal_code or "",
    )[0]


def _goods_lines(order):
    """The lines a voucher can take something off: not gift cards, which are money."""
    lines = order.items.filter(parent_bundle=None, exclude_from_vouchers=False)
    return lines.exclude(product__product_type="gift_card").select_related("product", "variant")


def voucher_goods_total(order, voucher):
    """What an order's goods come to for a voucher's minimum order, as for a cart."""
    goods = sum(
        (
            item.total_price.amount
            for item in _goods_lines(order)
            if not (voucher.exclude_sale_items and _on_sale(item))
        ),
        ZERO,
    )
    return Money(goods, order.subtotal.currency)


def _voucher_discount(order, voucher):
    """
    Calculate what a voucher takes off an order, with the same rules as in the cart.

    Returns:
        tuple: (discount, amount of the goods it is for)
    """
    lines = _goods_lines(order)
    if voucher.application_scope == "products":
        lines = lines.filter(product__in=voucher.eligible_products.all())
    elif voucher.application_scope == "categories":
        lines = lines.filter(product__category__in=voucher.eligible_categories.all())
    goods = sum(
        (
            item.total_price.amount
            for item in lines
            if not (voucher.exclude_sale_items and _on_sale(item))
        ),
        ZERO,
    )
    if voucher.discount_type == "percentage":
        discount = goods * voucher.discount_value / 100
        if voucher.max_discount_amount:
            discount = min(discount, voucher.max_discount_amount.amount)
    elif voucher.discount_type == "fixed":
        discount = min(voucher.discount_value, goods)
    else:
        discount = ZERO
    return _cents(discount), goods


def _regular_price(product, variant, currency):
    """Return the price without a sale in a currency, as the shop has it. None if it has none."""
    try:
        # A variant without a price of its own has the product's
        if variant and variant.price is not None:
            price = product._money_in_currency(variant.price, str(currency))
        else:
            price = product._regular_price_in_currency(str(currency))
    except Exception as error:
        logger.warning(f"No price in {currency} for product {product.pk}: {error}")
        return None
    return price if price is not None and price.currency == currency else None


def _on_sale(item):
    # Checkout doesn't save the regular price
    regular = item.base_price
    if regular is None:
        regular = _regular_price(item.product, item.variant, item.unit_price.currency)
    return regular is not None and item.unit_price < regular


def _cents(amount):
    return Decimal(amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _vouchers_of(order):
    """Return the records of the vouchers on an order: from checkout, and added by staff."""
    from vouchers.models import AppliedVoucher, VoucherUsage

    by_staff = list(
        AppliedVoucher.objects.filter(order=order)
        .exclude(voucher__discount_type="gift_card")
        .select_related("voucher")
    )
    # A voucher staff added also has a use recorded: its discount is counted once
    return [
        *VoucherUsage.objects.filter(order=order)
        .exclude(voucher__discount_type="gift_card")
        .exclude(voucher_id__in=[row.voucher_id for row in by_staff])
        .select_related("voucher"),
        *by_staff,
    ]


def _measure(order):
    """Return what tax and discounts of an order would be by the rules, and the goods they are for."""
    return {
        "tax": (_tax_by_rates(order), _subtotal(order)),
        **{
            (type(row), row.pk): _voucher_discount(order, row.voucher)
            for row in _vouchers_of(order)
        },
    }


def _subtotal(order):
    # The price of a bundle includes its parts
    lines = order.items.filter(parent_bundle=None)
    return sum((item.total_price.amount for item in lines), ZERO)


def _follow(amount, before, after):
    """
    Return what an amount of an order is after its lines were edited.

    If the rules of the store explain it, they say so again. Otherwise it was imported, entered by
    hand, or the rules have changed since. Then it keeps its share, so nothing is made up.
    """
    (expected, goods_before), (calculated, goods_after) = before, after
    if amount == expected:
        return calculated
    return _cents(amount * goods_after / goods_before) if goods_before else amount


def recalculate_order_totals(order):
    """
    Recalculate subtotal, discounts, tax and total of an order

    After the lines were edited, the discounts and the tax follow them (see ``_follow``). For that,
    ``_lock_for_editing`` has to be called before. Discounts that staff entered by hand stay.

    Returns: Updated order instance (not saved - caller must save)
    """
    currency = order.subtotal.currency
    after = _measure(order)
    # Without an edit, everything stays as it is
    before = order.__dict__.pop("before_edit", None) or after
    subtotal = _subtotal(order)

    by_hand, discount = order.discount_amount.amount, ZERO
    for row in _vouchers_of(order):
        key, old = (type(row), row.pk), row.discount_amount.amount
        by_hand -= old
        new = _follow(old, before[key], after[key]) if key in before else old
        discount += new
        if new != old:
            row.discount_amount = Money(new, row.discount_amount.currency)
            row.save(update_fields=["discount_amount"])

    new_order = not order.subtotal.amount and not order.tax_amount.amount
    if new_order:
        tax = after["tax"][0]
    elif before is after:
        tax = order.tax_amount.amount
    else:
        tax = _follow(order.tax_amount.amount, before["tax"], after["tax"])

    order.subtotal = Money(subtotal, currency)
    order.discount_amount = Money(min(discount + max(by_hand, ZERO), subtotal), currency)
    order.tax_amount = Money(tax, currency)
    if not order.shipping_cost:
        order.shipping_cost = Money(0, currency)
    order.total_amount = (
        order.subtotal
        + order.tax_amount
        + order.shipping_cost
        - order.discount_amount
        - order.gift_card_discount
    )

    # Ensure total is never negative
    if order.total_amount.amount < 0:
        order.total_amount = Money(0, currency)

    return order


def set_manual_discount(order, discount):
    """Give an order a discount besides its vouchers, instead of an earlier one. Saves the order."""
    with transaction.atomic():
        _lock_for_editing(order)
        vouchers = sum((row.discount_amount.amount for row in _vouchers_of(order)), ZERO)
        order.discount_amount = Money(vouchers, discount.currency) + discount
        recalculate_order_totals(order).save()


def apply_voucher_to_order(order, voucher_code_str):
    """
    Apply a voucher code to an order

    Args:
        order: Order instance
        voucher_code_str: Voucher code string

    Returns:
        tuple: (success, message, voucher or None)

    Raises:
        ValidationError: If voucher is invalid
    """
    from django.utils import timezone

    from vouchers.models import AppliedVoucher, VoucherCode, VoucherUsage

    # Normalize code
    code = voucher_code_str.strip().upper()

    # Get voucher
    try:
        voucher = VoucherCode.objects.get(code=code)
    except VoucherCode.DoesNotExist:
        raise ValidationError(_("Invalid voucher code"))

    # Check if already applied, by staff or by the customer at checkout
    if AppliedVoucher.objects.filter(order=order, voucher=voucher).exists() or any(
        row.voucher_id == voucher.pk for row in _vouchers_of(order)
    ):
        raise ValidationError(_("This voucher is already applied to this order"))

    # Specific messages for the common timing failures. These are for the
    # merchant's benefit only — enforcement is the delegated call below, which
    # re-checks all of this. Do not add new *rules* here.
    now = timezone.now()

    if voucher.start_date and voucher.start_date > now:
        raise ValidationError(_("This voucher is not yet active"))

    if voucher.end_date and voucher.end_date < now:
        raise ValidationError(_("This voucher has expired"))

    if voucher.max_uses_total and voucher.current_uses >= voucher.max_uses_total:
        raise ValidationError(_("This voucher has reached its usage limit"))

    if voucher.min_order_value and voucher_goods_total(order, voucher) < voucher.min_order_value:
        raise ValidationError(
            _("Minimum order value of %(amount)s required for this voucher")
            % {"amount": voucher.min_order_value}
        )

    # Authoritative validation. This path used to re-implement the rules inline
    # and never call the model, so anything added to can_be_used_by_customer was
    # silently unenforced here — including issued_to, which binds a loyalty or
    # referral reward to the customer who earned it. Without this, a referral
    # code (REF + 8 chars, single use) could be applied to anyone's order by
    # whoever learned the string.
    #
    # The order is known in full, so every VoucherRestriction rule (shipping
    # country, payment method, day/time, user group, email domain) is checked.
    can_use, message = voucher.can_be_used_by_customer(
        order.user,
        order_total=voucher_goods_total(order, voucher),
        context=voucher_context_for_order(order),
        others=vouchers_on_order(order),
        currency=str(order.subtotal.currency),
    )
    if not can_use:
        raise ValidationError(message)

    # Check application scope
    if voucher.application_scope == "products":
        # Validate that order contains eligible products
        if hasattr(voucher, "eligible_products"):
            eligible_product_ids = voucher.eligible_products.values_list("id", flat=True)
            order_product_ids = order.items.values_list("product_id", flat=True)

            if not any(pid in eligible_product_ids for pid in order_product_ids):
                raise ValidationError(_("This voucher is not valid for products in your cart"))

    elif voucher.application_scope == "categories":
        # Validate that order contains products from eligible categories
        if hasattr(voucher, "eligible_categories"):
            eligible_category_ids = voucher.eligible_categories.values_list("id", flat=True)
            order_categories = order.items.values_list("product__category_id", flat=True)

            if not any(cid in eligible_category_ids for cid in order_categories):
                raise ValidationError(_("This voucher is not valid for products in your cart"))

    # All validations passed - apply the voucher
    try:
        with transaction.atomic():
            _lock_for_editing(order)
            currency = order.subtotal.currency
            if voucher.discount_type == "gift_card":
                amount = Money(voucher.discount_value, currency)
            else:
                amount = Money(_voucher_discount(order, voucher)[0], currency)
            # Nothing off (only gift cards or excluded lines): refused, as checkout
            # refuses it, so that it uses up nothing
            if amount.amount <= 0:
                raise ValidationError(_("This voucher takes nothing off this order"))
            # Counted as checkout counts it, under the same lock: the cap, and the
            # customer's own uses, every order they placed with it, paid or not
            locked = _use_voucher_on(order, voucher)
            if voucher.discount_type == "gift_card":
                order.gift_card_discount += amount
            else:
                order.discount_amount += amount
            AppliedVoucher.objects.create(order=order, voucher=voucher, discount_amount=amount)
            VoucherUsage.objects.create(
                voucher=locked,
                user=order.user,
                order=order,
                discount_amount=amount,
                cart_total=order.subtotal,
            )

            # Recalculate totals
            order = recalculate_order_totals(order)
            order.save()

            return True, _("Voucher applied successfully"), voucher

    except ValidationError:
        raise
    except Exception as e:
        logger.error(f"Error applying voucher {code} to order {order.order_number}: {e}")
        raise ValidationError(_("Error applying voucher. Please try again."))


def vouchers_on_order(order):
    """The vouchers already on an order, from checkout or added by staff."""
    from vouchers.models import VoucherCode

    return list(
        VoucherCode.objects.filter(Q(uses__order=order) | Q(appliedvoucher__order=order)).distinct()
    )


def voucher_context_for_order(order):
    """
    What voucher restrictions are checked against for an order staff are editing.

    As at checkout (CheckoutService.order_country): the country it ships to when
    it ships, its billing country when nothing does, with no fallback between
    them, so a shipping address left on a digital order doesn't decide; the
    provider and type of payment; its email; and who the customer is is settled,
    even without an account.
    """
    from vouchers.models import payment_method_names

    ships = order.items.filter(product__requires_shipping=True).exists()
    # An order billed to its shipping address has no billing fields of its own
    billing_country = order.billing_country
    if not billing_country and order.billing_same_as_shipping:
        billing_country = order.shipping_country
    return {
        "shipping_country": (order.shipping_country if ships else billing_country) or "",
        "payment_method": payment_method_names(order.payment_provider, order.payment_method_type),
        "email": order.email,
        "user": order.user,
        "customer_known": True,
    }


def _use_voucher_on(order, voucher):
    """
    Lock the voucher and count one more use of it, for an order staff are editing.

    Raises:
        ValidationError: it has been used up, in all or by this customer.
    """
    from vouchers.models import VoucherCode

    locked = VoucherCode.objects.select_for_update().get(pk=voucher.pk)
    if locked.max_uses_total and locked.current_uses >= locked.max_uses_total:
        raise ValidationError(_("This voucher has reached its usage limit"))
    per_customer = locked.max_uses_per_customer
    if locked.first_time_customers_only:
        per_customer = 1
    if per_customer and (order.user is not None or order.email):
        if locked.count_uses_for_order(order.user, order.email) >= per_customer:
            raise ValidationError(_("This customer has reached the usage limit for this voucher"))
    VoucherCode.objects.filter(pk=locked.pk).update(current_uses=F("current_uses") + 1)
    return locked


def remove_voucher_from_order(order, voucher):
    """
    Remove a voucher from an order

    Args:
        order: Order instance
        voucher: VoucherCode instance

    Returns:
        tuple: (success, message)
    """
    from vouchers.models import AppliedVoucher, VoucherUsage

    try:
        with transaction.atomic():
            _lock_for_editing(order)
            removed = 0
            for applied in AppliedVoucher.objects.filter(order=order, voucher=voucher):
                if voucher.discount_type == "gift_card":
                    order.gift_card_discount -= applied.discount_amount
                else:
                    order.discount_amount -= applied.discount_amount
                applied.delete()
                removed += 1

            # Staff applied it here, so the use recorded with it is given back too
            if removed:
                from vouchers.models import VoucherCode

                VoucherCode.objects.select_for_update().get(pk=voucher.pk)
                uses, _details = VoucherUsage.objects.filter(order=order, voucher=voucher).delete()
                if uses:
                    VoucherCode.objects.filter(pk=voucher.pk).update(
                        current_uses=Greatest(F("current_uses") - uses, 0)
                    )

            # Recalculate totals
            order = recalculate_order_totals(order)
            order.save()

            return True, _("Voucher removed successfully")

    except Exception as e:
        logger.error(f"Error removing voucher from order {order.order_number}: {e}")
        raise ValidationError(_("Error removing voucher. Please try again."))


def sync_address_to_customer(customer, address_data, address_type="shipping"):
    """
    Save order address to customer's address book

    Args:
        customer: User instance
        address_data: Dict with address fields
        address_type: 'shipping' or 'billing'

    Returns:
        Address instance
    """
    # Check if customer already has a matching address
    existing = Address.objects.filter(
        user=customer,
        name=address_data.get("name"),
        address1=address_data.get("address1"),
        city=address_data.get("city"),
        postal_code=address_data.get("postal_code"),
    ).first()

    if existing:
        # Update existing address
        for key, value in address_data.items():
            setattr(existing, key, value)
        existing.address_type = address_type
        existing.save()
        return existing

    # Create new address
    address = Address.objects.create(
        user=customer,
        address_type=address_type,
        is_default=False,  # Don't override existing default
        **address_data,
    )

    return address


def find_or_create_customer_for_email(email):
    """
    Find the account an order's email belongs to, or make a checkout guest for it.

    The email matches in any letter case. Only an account whose owner confirmed the
    address gets the order: anyone can sign up with someone else's address, and the
    order would then show in their account. Several accounts can share the address
    (checkout leaves a guest beside the full account the customer made later), so a
    confirmed full account comes first, newest first, then a checkout guest. With
    neither, a checkout guest is made, as at checkout: a guest_ username and no
    password.
    """
    from allauth.account.models import EmailAddress
    from django.contrib.auth import get_user_model

    from accounts.services.account_creation_service import AccountCreationService
    from accounts.services.email_matching import accounts_with_email, same_email
    from accounts.services.guest_accounts import guest_accounts

    User = get_user_model()
    email = email.strip()
    matches = accounts_with_email(User.objects.order_by("-date_joined", "-pk"), email)
    pks = [user.pk for user in matches]
    guest_pks = set(guest_accounts(User.objects.filter(pk__in=pks)).values_list("pk", flat=True))
    confirmed_pks = {
        user_id
        for user_id, address in EmailAddress.objects.filter(
            user_id__in=pks, email__iexact=email, verified=True
        ).values_list("user_id", "email")
        if same_email(address, email)
    }
    for user in matches:
        if user.pk not in guest_pks and user.pk in confirmed_pks:
            return user
    for user in matches:
        if user.pk in guest_pks:
            return user
    return AccountCreationService.create_guest_user(email)


def update_order_customer(order, new_user=None, guest_email=None, guest_phone=None):
    """
    Change the customer associated with an order

    Args:
        order: Order instance
        new_user: User instance (for existing customer) or None for guest
        guest_email: Email for guest checkout
        guest_phone: Phone for guest checkout

    Returns:
        Updated order instance
    """
    with transaction.atomic():
        if new_user:
            # Assign to existing customer
            order.user = new_user
            order.email = new_user.email
            order.phone = guest_phone or getattr(new_user, "phone", "")
        else:
            # Guest checkout - create or get guest user
            if not guest_email:
                raise ValidationError(_("Guest email is required"))

            guest_user = find_or_create_customer_for_email(guest_email)

            order.user = guest_user
            order.email = guest_email
            order.phone = guest_phone or ""

        order.save()

        # Log the change
        OrderNote.objects.create(
            order=order,
            note=_("Customer changed to %(email)s") % {"email": order.email},
            is_customer_note=False,
        )

        return order


def validate_order_item_stock(product, variant=None, quantity=1):
    """
    Check if sufficient stock is available for an order item

    Args:
        product: Product instance
        variant: ProductVariant instance (optional)
        quantity: Quantity requested

    Returns:
        tuple: (available, stock_count, message)
    """
    from catalog.services import fulfillment_service

    if not product.track_inventory:
        return True, None, _("Stock tracking disabled")

    stock = fulfillment_service.check_stock_availability(product, quantity, variant=variant)
    available_stock = max(stock["quantity_available"], 0)
    if not stock["available"] and not product.can_sell_without_stock():
        return (
            False,
            available_stock,
            _("Insufficient stock. Only %(available)d available.") % {"available": available_stock},
        )

    return True, available_stock, _("Stock available")


def _lock_for_editing(order):
    """Read an order again and lock it, so that nobody ships or cancels it during the edit."""
    order.refresh_from_db(from_queryset=Order.objects.select_for_update())
    is_editable, reason = validate_order_editable(order)
    if not is_editable:
        raise ValidationError(reason)
    order.before_edit = _measure(order)


def _reserve_new_item(item):
    """Reserve the goods of a line that was added to an order, as checkout does."""
    from catalog.services import fulfillment_service
    from catalog.services.fulfillment import InsufficientStockError

    # The stock of till sales and imported orders doesn't follow their status
    if item.order.channel == "pos" or item.order.migration_job_id:
        return
    if not item.product.track_inventory:
        return
    line = {"product": item.product, "variant": item.variant, "quantity": item.quantity}
    try:
        item.warehouse = fulfillment_service.select_warehouse_for_order(item.order, [line])[0]
        with transaction.atomic():
            fulfillment_service.allocate_stock(order_item=item, warehouse=item.warehouse)
        item.stock_allocated = True
    except InsufficientStockError as error:
        # On backorder, or no single warehouse has enough
        logger.warning(f"Could not reserve {item.sku} for order {item.order_id}: {error}")
    item.save(update_fields=["warehouse", "stock_allocated"])


def _change_reserved(items, quantity):
    """
    Change how many units order lines reserve.

    Args:
        items: Queryset of the lines
        quantity: Their new quantity
    """
    from catalog.models import StockItem
    from catalog.services import fulfillment_service

    items = list(
        items.select_for_update(of=("self",))
        .filter(
            stock_allocated=True,
            stock_fulfilled=False,
            warehouse__isnull=False,
            product__track_inventory=True,
        )
        .select_related("product")
        .order_by("pk")
    )
    if not items:
        return
    fulfillment_service.lock_stock((i.product_id, i.variant_id, i.warehouse_id) for i in items)
    for item in items:
        more = max(quantity - item.stock_refunded, 0) - item.units_to_send
        stock = StockItem.objects.filter(
            product=item.product_id, variant=item.variant_id, warehouse=item.warehouse_id
        )
        free = max(sum(s.available for s in stock), 0)
        if more > free and not item.product.can_sell_without_stock():
            raise ValidationError(
                _("Insufficient stock. Only %(available)d available.")
                % {"available": item.quantity + free}
            )
        stock.update(allocated=Greatest(F("allocated") + more, 0))


def add_order_item(order, product, variant=None, quantity=1, unit_price=None, customizations=None):
    """
    Add an item to an order

    Args:
        order: Order instance
        product: Product instance
        variant: ProductVariant instance (optional)
        quantity: Quantity to add
        unit_price: Override price (optional, uses product price if not provided)
        customizations: Dict of customization options

    Returns:
        OrderItem instance
    """
    # Validate stock
    stock_available, stock_count, message = validate_order_item_stock(product, variant, quantity)
    if not stock_available:
        raise ValidationError(message)

    # Determine price (captures promotional prices if active)
    if unit_price is None:
        currency = order.subtotal.currency
        unit_price = _regular_price(product, variant, currency)
        if unit_price is None:
            raise ValidationError(
                _("Enter the price in the currency of the order, %(currency)s.")
                % {"currency": currency}
            )

    # Capture base price from product (for discount tracking)
    # This will be the same as unit_price for new items unless a discount is applied
    base_price = unit_price

    # Create order item
    with transaction.atomic():
        _lock_for_editing(order)

        # Snapshot product details
        product_name = product.name
        variant_name = variant.name if variant else ""
        sku = variant.sku if variant and hasattr(variant, "sku") else product.sku

        # Calculate total
        total_price = unit_price * quantity

        # Create item
        item = OrderItem.objects.create(
            order=order,
            product=product,
            variant=variant,
            product_name=product_name,
            variant_name=variant_name,
            sku=sku,
            quantity=quantity,
            unit_price=unit_price,
            base_price=base_price,
            total_price=total_price,
            discount_type="none",
            discount_value=0,
            discount_reason="",
            exclude_from_vouchers=False,
            customizations=customizations or {},
        )
        _reserve_new_item(item)

        # Recalculate order totals
        order = recalculate_order_totals(order)
        order.save()

        # Log the addition
        OrderNote.objects.create(
            order=order,
            note=_("Added item: %(name)s (qty: %(qty)d)") % {"name": product_name, "qty": quantity},
            is_customer_note=False,
        )

        return item


def update_order_item(
    item,
    quantity=None,
    unit_price=None,
    discount_type=None,
    discount_value=None,
    discount_reason=None,
    exclude_from_vouchers=None,
):
    """
    Update an existing order item

    Args:
        item: OrderItem instance
        quantity: New quantity (optional)
        unit_price: New unit price (optional)
        discount_type: Discount type (optional)
        discount_value: Discount value (optional)
        discount_reason: Reason for discount (optional)
        exclude_from_vouchers: Exclude from order-level vouchers (optional)

    Returns:
        Updated OrderItem instance
    """
    from decimal import Decimal

    with transaction.atomic():
        order = item.order
        _lock_for_editing(order)
        item.refresh_from_db()
        item.order = order  # reading the item again has dropped it, with what was measured
        changed = False
        # What the customer's choices cost per unit, on top of the price
        extra = ZERO
        if item.quantity:
            # Less than a cent per unit comes from rounding
            extra = _cents(item.total_price.amount / item.quantity - item.unit_price.amount)

        if quantity is not None and quantity < 1:
            raise ValidationError(_("Invalid quantity"))
        if quantity is not None and quantity != item.quantity:
            # A line that reserves its goods is checked in its warehouse by the next step. Any
            # other has none yet, so all of its units have to be there.
            if quantity > item.quantity and not item.stock_allocated:
                stock_available, stock_count, message = validate_order_item_stock(
                    item.product, item.variant, max(quantity - item.stock_refunded, 0)
                )
                if not stock_available:
                    raise ValidationError(message)

            _change_reserved(OrderItem.objects.filter(pk=item.pk), quantity)
            item.quantity = quantity
            changed = True

        # Handle discount updates
        if discount_type is not None or discount_value is not None:
            # Explicit discount was provided
            if discount_type is not None:
                item.discount_type = discount_type
                changed = True
            if discount_value is not None:
                item.discount_value = Decimal(str(discount_value))
                changed = True
            if discount_reason is not None:
                item.discount_reason = discount_reason
                changed = True

            # Recalculate unit_price based on discount
            if item.discount_type != "none" and item.discount_value > 0:
                item.base_price = item.base_price or item.unit_price
                discount_amount = item.get_discount_amount()
                item.unit_price = max(
                    item.base_price - discount_amount, Money(0, item.base_price.currency)
                )
                changed = True
                unit_price = None  # The form also sends the price from before the discount
            else:
                # Remove discount - restore base price
                if item.base_price:
                    item.unit_price = item.base_price
                    changed = True

        # Handle price updates with auto-discount detection
        if unit_price is not None and unit_price != item.unit_price:
            # Ensure base_price is set
            if not item.base_price:
                # Set base_price to the current product price
                regular = _regular_price(item.product, item.variant, item.unit_price.currency)
                item.base_price = regular or item.unit_price

            # Auto-detect discount if price is lower than base price
            if unit_price.amount < item.base_price.amount and discount_type is None:
                # Calculate discount automatically
                discount_amount = item.base_price - unit_price
                discount_percentage = (discount_amount.amount / item.base_price.amount) * 100

                item.discount_type = "percentage"
                item.discount_value = Decimal(str(round(discount_percentage, 2)))
                item.unit_price = unit_price
                changed = True
            else:
                item.unit_price = unit_price
                changed = True

        # Handle exclude_from_vouchers flag
        if (
            exclude_from_vouchers is not None
            and exclude_from_vouchers != item.exclude_from_vouchers
        ):
            item.exclude_from_vouchers = exclude_from_vouchers
            changed = True

        if changed:
            price, currency = _cents(item.unit_price.amount), item.unit_price.currency
            item.unit_price = Money(price, currency)
            item.total_price = Money((price + extra) * item.quantity, currency)
            item.save()

            # Recalculate order totals
            order = recalculate_order_totals(item.order)
            order.save()

            # Log the update
            discount_info = (
                f", discount: {item.get_discount_percentage()}%" if item.has_discount() else ""
            )
            OrderNote.objects.create(
                order=item.order,
                note=_("Updated item: %(name)s (qty: %(qty)d, price: %(price)s%(discount)s)")
                % {
                    "name": item.product_name,
                    "qty": item.quantity,
                    "price": item.unit_price,
                    "discount": discount_info,
                },
                is_customer_note=False,
            )

        return item


def remove_order_item(item):
    """
    Remove an item from an order

    Args:
        item: OrderItem instance

    Returns:
        None
    """
    order = item.order
    product_name = item.product_name
    quantity = item.quantity

    with transaction.atomic():
        _lock_for_editing(order)
        # The parts of a bundle are deleted with it
        _change_reserved(order.items.filter(Q(pk=item.pk) | Q(parent_bundle=item.pk)), 0)
        item.delete()

        # Recalculate order totals
        order = recalculate_order_totals(order)
        order.save()

        # Log the removal
        OrderNote.objects.create(
            order=order,
            note=_("Removed item: %(name)s (qty: %(qty)d)")
            % {"name": product_name, "qty": quantity},
            is_customer_note=False,
        )
