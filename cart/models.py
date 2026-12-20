import logging
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import models
from django.utils.translation import gettext_lazy as _
from djmoney.models.fields import MoneyField

from design.models import DesignMixin

User = get_user_model()

logger = logging.getLogger(__name__)


class Cart(DesignMixin):
    """Shopping cart with design customization and shipping integration"""

    # Session-based or user-based cart
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, null=True, blank=True, verbose_name=_("User")
    )
    session_key = models.CharField(
        max_length=255, null=True, blank=True, verbose_name=_("Session Key")
    )

    # Cart currency — tracks which currency this cart operates in.
    # Set when the first item is added. All items in the cart must share
    # this currency. If empty, defaults to the store's base currency.
    currency = models.CharField(
        max_length=3,
        blank=True,
        default="",
        verbose_name=_("Cart Currency"),
        help_text=_(
            "Currency code for all items in this cart (e.g. EUR, NZD). "
            "Empty means store default currency."
        ),
    )

    # Cart customization
    CART_LAYOUTS = [
        ("default", _("Default Layout")),
        ("compact", _("Compact View")),
        ("detailed", _("Detailed View")),
        ("minimal", _("Minimal View")),
        ("sidebar", _("Sidebar Cart")),
        ("overlay", _("Overlay Cart")),
    ]

    cart_layout = models.CharField(
        max_length=20,
        choices=CART_LAYOUTS,
        default="default",
        help_text=_("How the cart is displayed"),
        verbose_name=_("Cart Layout"),
    )

    # Cart behavior
    show_product_images = models.BooleanField(default=True, verbose_name=_("Show Product Images"))
    show_product_variants = models.BooleanField(
        default=True, verbose_name=_("Show Product Variants")
    )
    show_remove_button = models.BooleanField(default=True, verbose_name=_("Show Remove Button"))
    show_quantity_controls = models.BooleanField(
        default=True, verbose_name=_("Show Quantity Controls")
    )

    # Pricing display
    show_item_totals = models.BooleanField(default=True, verbose_name=_("Show Item Totals"))
    show_cart_summary = models.BooleanField(default=True, verbose_name=_("Show Cart Summary"))
    show_savings = models.BooleanField(default=True, verbose_name=_("Show Savings"))

    # Checkout process design
    checkout_flow = models.CharField(
        max_length=20,
        choices=[
            ("single_page", _("Single Page Checkout")),
            ("multi_step", _("Multi-Step Checkout")),
            ("accordion", _("Accordion Style")),
            ("wizard", _("Wizard Style")),
        ],
        default="multi_step",
        verbose_name=_("Checkout Flow"),
    )

    # Shipping information (set during checkout)
    shipping_address = models.ForeignKey(
        "orders.Address",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="carts_as_shipping",
        verbose_name=_("Shipping Address"),
    )

    shipping_method = models.ForeignKey(
        "ShippingMethod",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name=_("Shipping Method"),
    )

    shipping_cost = MoneyField(
        max_digits=10,
        decimal_places=2,
        default_currency="USD",
        default=0,
        help_text=_("Calculated shipping cost"),
        verbose_name=_("Shipping Cost"),
    )

    estimated_delivery_date = models.DateField(
        null=True, blank=True, verbose_name=_("Estimated Delivery Date")
    )

    shipping_notes = models.TextField(blank=True, verbose_name=_("Shipping Notes"))

    # POS manual cart-level discount (staff-applied discounts)
    DISCOUNT_TYPE_CHOICES = [
        ("none", _("None")),
        ("percentage", _("Percentage")),
        ("fixed", _("Fixed Amount")),
    ]
    pos_manual_discount_type = models.CharField(
        _("POS manual discount type"), max_length=10, choices=DISCOUNT_TYPE_CHOICES, default="none"
    )
    pos_manual_discount_value = models.DecimalField(
        _("POS manual discount value"),
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text=_("Discount value (percentage or fixed amount)"),
    )
    pos_manual_discount_applied_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pos_cart_discounts",
        verbose_name=_("POS discount applied by"),
    )
    pos_manual_discount_approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pos_cart_discount_approvals",
        verbose_name=_("POS discount approved by"),
        help_text=_("Manager who approved the discount if it exceeded staff limit"),
    )
    pos_manual_discount_reason = models.CharField(
        _("POS discount reason"), max_length=200, blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Created At"))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_("Updated At"))

    class Meta:
        verbose_name = _("Shopping Cart")
        verbose_name_plural = _("Shopping Carts")
        # Anonymous visitors get exactly one cart per session_key.
        # PostgreSQL `unique_together` cannot enforce this when user_id is
        # NULL (NULL != NULL for unique constraints), so we use a partial
        # unique index instead.
        #
        # We deliberately do NOT enforce one-cart-per-user — license_checkout,
        # marketplace_checkout, and developer_portal create separate user-bound
        # carts on purpose (each holds its own OneToOne CheckoutSession). The
        # "regular shopping cart" for a user is the one with session_key IS NULL,
        # which CartService.get_or_create_cart looks up specifically.
        constraints = [
            models.UniqueConstraint(
                fields=["session_key"],
                condition=models.Q(user__isnull=True) & ~models.Q(session_key=""),
                name="cart_unique_anon_per_session",
            ),
        ]
        indexes = [
            models.Index(fields=["user"]),
            models.Index(fields=["session_key"]),
            models.Index(fields=["updated_at"]),
            models.Index(fields=["shipping_method", "shipping_address"]),
        ]

    def __str__(self):
        if self.user:
            return _("Cart for {username}").format(username=self.user.username)
        return _("Cart (Session: {session})").format(
            session=self.session_key[:8] if self.session_key else "N/A"
        )

    @property
    def effective_currency(self):
        """Get the cart's operating currency (stored currency or store default)."""
        if self.currency:
            return self.currency
        from core.utils import get_default_currency

        return get_default_currency()

    @property
    def total_items(self):
        """Total number of items in cart (excludes bundle component items)"""
        return sum(item.quantity for item in self.items.all() if item.parent_bundle_id is None)

    @property
    def total_amount(self):
        """Total cart value before voucher discounts (excludes bundle component items).

        The `currency` fallback ensures an empty cart returns Money(0, cart_currency)
        rather than Money(0, site_default_currency), so downstream arithmetic against
        item-priced Money values doesn't crash when the two disagree.
        """
        from core.utils import safe_money_sum

        return safe_money_sum(
            (item.total_price for item in self.items.all() if item.parent_bundle_id is None),
            currency=self.effective_currency,
        )

    @property
    def total_savings(self):
        """Total savings from product discounts (not voucher discounts, excludes bundle components)"""
        from core.utils import safe_money_sum

        return safe_money_sum(
            (item.savings for item in self.items.all() if item.parent_bundle_id is None),
            currency=self.effective_currency,
        )

    @property
    def voucher_discount_amount(self):
        """Total discount from applied vouchers"""
        from core.utils import safe_money_sum

        return safe_money_sum(
            (voucher.discount_amount for voucher in self.applied_vouchers.all()),
            currency=self.effective_currency,
        )

    @property
    def final_amount(self):
        """
        Cart total after DISCOUNTS. Gift cards are not discounts.

        A gift card no longer reduces this; it pays against it at checkout.
        Anything wanting "what will actually be charged" wants
        `CheckoutSession.amount_due`.
        """
        from djmoney.money import Money

        result = self.total_amount - self.voucher_discount_amount
        # Ensure we don't return negative amounts
        if result.amount < 0:
            return Money(0, result.currency)
        return result

    @property
    def total_all_savings(self):
        """
        Savings from product discounts and vouchers.

        Gift cards are deliberately excluded. A customer spending their own
        prepaid money is not saving anything, and counting it here overstated
        discounts and understated margin in every report that used it.
        """
        return self.total_savings + self.voucher_discount_amount

    @property
    def requires_shipping(self):
        """Check if cart contains physical products requiring shipping"""
        return any(
            item.product.requires_shipping for item in self.items.select_related("product").all()
        )

    @property
    def total_weight(self):
        """
        Calculate total cart weight for shipping calculation.
        Uses variant weights when available, falls back to product weight.
        """
        total = Decimal("0.00")
        for item in self.items.select_related("product", "variant").all():
            # Use variant weight if available, otherwise fall back to product weight
            weight = item.variant.get_effective_weight() if item.variant else item.product.weight

            if weight:
                total += weight * item.quantity
        return total

    @property
    def shipping_dimensions(self):
        """
        Get shipping dimensions (for API-based rate calculation)
        Returns dict with weight, items_count, requires_shipping
        """
        return {
            "weight": float(self.total_weight),
            "items_count": self.total_items,
            "requires_shipping": self.requires_shipping,
        }

    def calculate_required_packages(self, optimize_for: str = "cost"):
        """
        Calculate optimal shipping packages for cart items using bin-packing algorithm.

        Args:
            optimize_for: Optimization strategy:
                - 'cost': Minimize total shipping cost (default)
                - 'volume': Maximize volume utilization
                - 'count': Minimize number of packages

        Returns:
            List of PackingResult instances, or empty list if:
            - Cart has no items requiring shipping
            - No shipping packages are defined
            - Items don't have dimensions/weight

        Example:
            >>> cart = Cart.objects.get(id=123)
            >>> packages = cart.calculate_required_packages()
            >>> for pkg in packages:
            >>>     print(f"{pkg.package.name}: {len(pkg.items)} items, {pkg.total_weight}kg")
        """
        if not self.requires_shipping:
            return []

        # Get items that require shipping
        shippable_items = self.items.filter(product__requires_shipping=True).select_related(
            "product", "variant"
        )

        if not shippable_items.exists():
            return []

        # Use packing algorithm
        from shipping.utils.packing import pack_cart_items

        return pack_cart_items(shippable_items, optimize_for=optimize_for)

    def get_shipping_parcels(self):
        """
        Get parcels array formatted for shipping provider APIs.

        Returns:
            List of parcel dictionaries with format:
            [
                {
                    'length': 10,    # cm
                    'width': 10,     # cm
                    'height': 5,     # cm
                    'weight': 500,   # grams
                    'package_name': 'Small Box',
                    'items_count': 3
                }
            ]

        Falls back to item dimensions if no packages are configured.
        """
        packages = self.calculate_required_packages()

        if packages:
            # Use calculated packages with external dimensions for carriers
            parcels = []
            for pkg_result in packages:
                # Get external dimensions (internal + wall thickness)
                # Shipping carriers need external dimensions for rate calculations
                external_dims = pkg_result.package.get_external_dimensions()

                parcels.append(
                    {
                        "length": float(external_dims["length"]),
                        "width": float(external_dims["width"]),
                        "height": float(external_dims["height"]),
                        "weight": float(pkg_result.total_weight * 1000),  # Convert kg to grams
                        "package_name": pkg_result.package.name,
                        "items_count": len(pkg_result.items),
                    }
                )
            return parcels

        # Fallback: use individual item dimensions
        parcels = []
        for item in self.items.filter(product__requires_shipping=True).select_related(
            "product", "variant"
        ):
            if item.variant:
                dims = item.variant.get_shipping_dimensions()
                weight = item.variant.get_shipping_weight()
            else:
                dims = {
                    "length": item.product.length,
                    "width": item.product.width,
                    "height": item.product.height,
                }
                weight = item.product.weight

            if all([dims.get("length"), dims.get("width"), dims.get("height"), weight]):
                parcels.append(
                    {
                        "length": float(dims["length"]),
                        "width": float(dims["width"]),
                        "height": float(dims["height"]),
                        "weight": float(weight * 1000 * item.quantity),  # kg to grams * quantity
                        "package_name": None,
                        "items_count": item.quantity,
                    }
                )

        return parcels

    @property
    def subtotal(self):
        """Subtotal before shipping and tax (alias for total_amount)"""
        return self.total_amount

    @property
    def tax_amount(self):
        """Tax amount (calculated during checkout)"""
        # Will be calculated by TaxService
        return getattr(self, "_calculated_tax", Decimal("0.00"))

    @property
    def grand_total(self):
        """Final total including shipping, tax, minus discounts"""
        from djmoney.money import Money

        final = self.final_amount
        shipping = self.shipping_cost
        # Normalize shipping currency to match cart items currency (shipping_cost field
        # defaults to USD but the store may use a different currency)
        if shipping.currency != final.currency:
            shipping = Money(shipping.amount, final.currency)
        return final + shipping + self.tax_amount

    def calculate_shipping(self, shipping_address=None, shipping_method=None, user=None):
        """
        Calculate shipping cost for cart with rule engine integration

        Args:
            shipping_address: Address object or dict for destination
            shipping_method: ShippingMethod object (if None, returns available methods)
            user: User instance (optional, for customer-specific rules)

        Returns:
            dict with shipping_cost, estimated_delivery, available_methods, rules_applied
        """
        if not self.requires_shipping:
            from djmoney.money import Money

            from core.utils import get_default_currency

            return {
                "shipping_cost": Money(0, get_default_currency()),
                "estimated_delivery": None,
                "message": _("No shipping required"),
                "rules_applied": [],
            }

        # If no shipping address provided, cannot calculate
        if not shipping_address:
            return {
                "shipping_cost": None,
                "estimated_delivery": None,
                "available_methods": [],
                "message": _("Shipping address required"),
                "rules_applied": [],
            }

        # If no shipping method specified, return available methods
        if not shipping_method:
            available_methods = []
            for method in ShippingMethod.objects.filter(is_active=True):
                # Check if method is available for this cart and address
                cart_available, _reason = method.is_available_for_cart(
                    self, address=shipping_address
                )
                address_available, _reason = method.is_available_for_address(shipping_address)

                if cart_available and address_available:
                    # Calculate cost with rules
                    from shipping.services import ShippingRuleService
                    from shipping.services.carrier_rates import CarrierRateUnavailable

                    try:
                        calculation = ShippingRuleService.calculate_shipping_for_cart(
                            cart=self, shipping_method=method, address=shipping_address, user=user
                        )
                    except CarrierRateUnavailable:
                        continue  # a carrier method without a rate is not offered

                    available_methods.append(
                        {
                            "id": method.id,
                            "name": method.name,
                            "description": method.description,
                            "cost": calculation["final_cost"],
                            "base_cost": calculation["base_cost"],
                            "min_delivery_days": method.min_delivery_days,
                            "max_delivery_days": method.max_delivery_days,
                            "estimated_delivery": method.get_estimated_delivery_date(),
                            "rules_applied": calculation["rules_applied"],
                            "total_discount": calculation["total_discount"],
                            "total_surcharge": calculation["total_surcharge"],
                        }
                    )

            return {
                "shipping_cost": None,
                "estimated_delivery": None,
                "available_methods": available_methods,
                "message": _("Available shipping methods retrieved"),
                "rules_applied": [],
            }

        # Calculate shipping for specific method with rule engine
        from shipping.services import ShippingRuleService

        calculation = ShippingRuleService.calculate_shipping_for_cart(
            cart=self, shipping_method=shipping_method, address=shipping_address, user=user
        )

        return {
            "shipping_cost": calculation["final_cost"],
            "base_cost": calculation["base_cost"],
            "estimated_delivery": shipping_method.get_estimated_delivery_date(),
            "method_name": calculation["method_name"],
            "method_type": calculation["method_type"],
            "rules_applied": calculation["rules_applied"],
            "total_discount": calculation["total_discount"],
            "total_surcharge": calculation["total_surcharge"],
            "calculation_breakdown": calculation["calculation_breakdown"],
            "message": _("Shipping calculated successfully"),
        }

    def set_shipping_method(self, shipping_method, shipping_cost=None):
        """
        Set shipping method and update cart totals

        Args:
            shipping_method: ShippingMethod instance
            shipping_cost: Calculated shipping cost (optional if method has flat rate)
        """
        self.shipping_method = shipping_method

        if shipping_cost is not None:
            self.shipping_cost = shipping_cost
        elif shipping_method and hasattr(shipping_method, "flat_rate_cost"):
            self.shipping_cost = shipping_method.flat_rate_cost
        else:
            self.shipping_cost = Decimal("0.00")

        self.save(update_fields=["shipping_method", "shipping_cost"])

    def clear_shipping(self):
        """Clear shipping information (useful when address changes)"""
        self.shipping_method = None
        self.shipping_cost = Decimal("0.00")
        self.estimated_delivery_date = None
        self.save(update_fields=["shipping_method", "shipping_cost", "estimated_delivery_date"])

    def clear(self):
        """Clear all items from cart"""
        self.items.all().delete()

    def apply_voucher(self, voucher_code, user=None):
        """
        Apply a voucher to the cart
        Returns (success: bool, message: str, discount_amount: Decimal)
        """
        from decimal import Decimal

        from vouchers.models import AppliedVoucher, VoucherCode

        try:
            voucher = VoucherCode.objects.get(code=voucher_code, is_active=True)
        except VoucherCode.DoesNotExist:
            return False, "Invalid voucher code", Decimal("0.00")

        # Check if voucher is already applied
        if self.applied_vouchers.filter(voucher=voucher).exists():
            return False, "Voucher already applied", Decimal("0.00")

        # Check if user can use this voucher on this cart: every rule it has, the
        # restrictions whose inputs are known so far, and its use limits.
        #
        # Called unconditionally, including for guests: this used to be guarded
        # by `if user:`, so an anonymous cart skipped issued_to,
        # first_time_customers_only and max_uses_per_customer entirely — which
        # made checking out as a guest a one-click bypass of every per-customer
        # rule. can_be_used_by_customer treats a missing identity as failing
        # any rule that requires one.
        own_uses = self.voucher_uses_held(voucher)
        can_use, message = voucher.can_be_used_by_customer(
            user, own_uses=own_uses, cart=self, context=self.voucher_context()
        )
        if not can_use:
            return False, message, Decimal("0.00")

        # Calculate eligible amount for discount
        eligible_amount = self._calculate_eligible_amount_for_voucher(voucher)

        from djmoney.money import Money

        if eligible_amount == Money(0, eligible_amount.currency):
            return False, "No eligible items for this voucher", Decimal("0.00")

        # Calculate discount
        discount_amount = voucher.calculate_discount(
            self.total_amount, eligible_amount, own_uses=own_uses
        )

        if discount_amount == Money(0, discount_amount.currency):
            return False, "Voucher provides no discount", Decimal("0.00")

        # Apply the voucher
        AppliedVoucher.objects.create(cart=self, voucher=voucher, discount_amount=discount_amount)

        return True, "Voucher applied successfully", discount_amount

    def remove_voucher(self, voucher_code):
        """Remove a voucher from the cart"""
        removed = self.applied_vouchers.filter(voucher__code=voucher_code).delete()[0]
        return removed > 0

    def _calculate_eligible_amount_for_voucher(self, voucher):
        """
        Calculate the amount eligible for voucher discount.

        **Gift cards are never eligible.** A gift card is stored value sold at
        face value, not merchandise: discounting it hands the customer more
        value than they paid for, repeatably. A 20%-off cart voucher against a
        100 gift card costs 80 and yields a card worth 100 — a money printer
        bounded only by how many times the voucher can be used.

        The `cart` scope was the live hole: it took `self.total_amount`
        wholesale and only iterated items when `exclude_sale_items` was set.
        """
        from djmoney.money import Money

        from core.utils import safe_money_sum

        def eligible_items():
            return self._voucher_eligible_items(voucher)

        if voucher.application_scope == "cart":
            eligible_amount = safe_money_sum(
                (item.total_price for item in eligible_items()),
                currency=self.effective_currency,
            )

        elif voucher.application_scope == "products":
            eligible_products = voucher.eligible_products.all()
            eligible_amount = safe_money_sum(
                (
                    item.total_price
                    for item in eligible_items()
                    if item.product in eligible_products
                ),
                currency=self.effective_currency,
            )

        elif voucher.application_scope == "categories":
            eligible_categories = voucher.eligible_categories.all()
            eligible_amount = safe_money_sum(
                (
                    item.total_price
                    for item in eligible_items()
                    if item.product.category in eligible_categories
                ),
                currency=self.effective_currency,
            )

        else:
            eligible_amount = Money(0, self.effective_currency)

        return eligible_amount

    def _voucher_eligible_items(self, voucher):
        """Top-level, non-gift-card items, honouring exclude_sale_items."""
        from djmoney.money import Money

        for item in self.items.all():
            if item.parent_bundle_id is not None:
                continue
            if item.product.product_type == "gift_card":
                continue
            if voucher.exclude_sale_items and item.savings != Money(0, item.savings.currency):
                continue
            yield item

    def voucher_goods_total(self, voucher):
        """
        What the cart's goods come to for a voucher's minimum order: the lines it
        could discount, before its scope. Gift cards are money, not goods.
        """
        from core.utils import safe_money_sum

        return safe_money_sum(
            (item.total_price for item in self._voucher_eligible_items(voucher)),
            currency=self.effective_currency,
        )

    def voucher_uses_held(self, voucher):
        """
        Count the uses of a voucher that this cart's own unpaid order holds.

        Starting to pay uses the voucher. If the customer then changes the cart, the next
        order replaces that one and gets its uses, so they must not stand in its way.
        """
        from payment_providers.services.checkout_attempts import orders_being_paid

        return voucher.uses.filter(order__in=orders_being_paid(self.pk)).count()

    def voucher_context(self):
        """
        What is known so far about this cart's order, for voucher restrictions.

        The country (shipping, or billing when nothing ships) once the checkout has
        it. Not the email typed at checkout: anyone can type one, and a rule checked
        against it would tell them something about that address. It and the payment
        method are checked when the order is placed.
        """
        from cart.services.checkout_service import CheckoutService

        context = {}
        if self.pk is None:
            return context
        session = (
            CheckoutSession.objects.filter(cart=self)
            .select_related("shipping_address", "billing_address")
            .first()
        )
        if session is not None:
            country = CheckoutService.order_country(session)
            if country:
                context["shipping_country"] = country
        return context

    def recalculate_voucher_discounts(self, customer=None):
        """
        Check the applied vouchers again after the cart changed, and re-price them.

        A voucher that no longer qualifies is taken off: it expired or was switched
        off, the cart fell below its minimum, a sale item came in, or it can't be
        combined with a voucher applied before it. Who the customer is doesn't
        change with the cart, so
        those rules are checked again only for ``customer``, given when a cart
        is merged into theirs at sign-in.

        Returns:
            list: why each voucher was taken off, for the customer. They are also
            kept for the cart's next response, see pop_voucher_notices.
        """
        notices = []
        kept = []
        context = None
        for applied_voucher in self.applied_vouchers.select_related("voucher").order_by(
            "applied_at", "pk"
        ):
            voucher = applied_voucher.voucher
            if context is None:
                context = self.voucher_context()
            reason = voucher.date_problem() or voucher.check_rules(
                cart=self,
                customer=customer,
                context=context,
                others=kept,
                check_customer=customer is not None,
            )
            if reason:
                applied_voucher.delete()
                notices.append(
                    str(
                        _("%(code)s was removed from your cart. %(reason)s")
                        % {"code": voucher.code, "reason": reason}
                    )
                )
                continue
            kept.append(voucher)

            eligible_amount = self._calculate_eligible_amount_for_voucher(voucher)
            new_discount = voucher.calculate_discount(
                self.total_amount, eligible_amount, own_uses=self.voucher_uses_held(voucher)
            )

            if new_discount != applied_voucher.discount_amount:
                applied_voucher.discount_amount = new_discount
                applied_voucher.save()

        if notices:
            self._keep_voucher_notices(notices)
        return notices

    def _voucher_notices_key(self):
        return f"cart:{self.pk}:voucher_notices"

    def _keep_voucher_notices(self, notices):
        """Hold the notices until the customer's next look at the cart."""
        from django.core.cache import cache

        try:
            held = cache.get(self._voucher_notices_key()) or []
            # Each notice once, the latest few: a cart changed over and over
            # must not grow the list without end
            kept = list(dict.fromkeys(reversed([*held, *notices])))[:5]
            cache.set(self._voucher_notices_key(), kept[::-1], timeout=60 * 60 * 24)
        except Exception:
            logger.warning("Could not keep voucher notices for cart %s", self.pk, exc_info=True)

    def pop_voucher_notices(self):
        """Why vouchers were taken off this cart since it was last shown, once."""
        from django.core.cache import cache

        try:
            notices = cache.get(self._voucher_notices_key()) or []
            if notices:
                cache.delete(self._voucher_notices_key())
            return notices
        except Exception:
            logger.warning("Could not read voucher notices for cart %s", self.pk, exc_info=True)
            return []

    def get_voucher_summary(self):
        """Get summary of applied vouchers for display"""
        return [
            {
                "code": av.voucher.code,
                "name": av.voucher.name,
                "discount_amount": av.discount_amount,
                "discount_type": av.voucher.discount_type,
                "description": av.voucher.description,
            }
            for av in self.applied_vouchers.select_related("voucher").all()
        ]


class CartItem(models.Model):
    """Individual items in shopping cart"""

    cart = models.ForeignKey(
        Cart, related_name="items", on_delete=models.CASCADE, verbose_name=_("Cart")
    )

    # Product references
    product = models.ForeignKey(
        "catalog.Product", on_delete=models.CASCADE, verbose_name=_("Product")
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name=_("Variant"),
    )

    # Quantity and pricing
    quantity = models.PositiveIntegerField(default=1, verbose_name=_("Quantity"))
    unit_price = MoneyField(
        max_digits=10, decimal_places=2, default_currency="USD", verbose_name=_("Unit Price")
    )
    base_unit_price = MoneyField(
        max_digits=10,
        decimal_places=2,
        default_currency="USD",
        null=True,
        blank=True,
        verbose_name=_("Base Unit Price"),
        help_text=_(
            "Immutable price anchor in the currency the line was originally "
            "priced in. Currency syncs always convert from this value in a "
            "single hop — never from the last converted price, which would "
            "accumulate rounding/spread drift."
        ),
    )

    # Customization options (for personalized products)
    customizations = models.JSONField(
        default=dict,
        blank=True,
        help_text=_(
            "Product customizations with calculated prices: {customization_option_id: {'value': '...', 'calculated_price': '10.00'}}"
        ),
        verbose_name=_("Customizations"),
    )

    # Subscription configuration (for subscription products)
    is_subscription = models.BooleanField(
        default=False,
        verbose_name=_("Is Subscription"),
        help_text=_("Whether this item will be purchased as a subscription"),
    )
    subscription_plan = models.ForeignKey(
        "subscriptions.SubscriptionPlan",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name=_("Subscription Plan"),
        help_text=_("Selected subscription plan for recurring billing"),
    )
    pricing_tier = models.ForeignKey(
        "subscriptions.PlanPricingTier",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name=_("Pricing Tier"),
        help_text=_("Selected pricing tier (billing frequency) for subscription"),
    )
    payment_token = models.ForeignKey(
        "subscriptions.PaymentToken",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name=_("Payment Token"),
        help_text=_("Saved payment method for subscription billing (required for subscriptions)"),
    )

    # Bundle tracking
    parent_bundle = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="component_items",
        verbose_name=_("Parent Bundle"),
        help_text=_("If this is a bundle component, reference to bundle CartItem"),
    )

    # Booking data (for booking products)
    booking_data = models.JSONField(
        default=dict,
        blank=True,
        help_text=_(
            "Booking details: {start_datetime, end_datetime, resource_id, persons, timezone}"
        ),
        verbose_name=_("Booking Data"),
    )

    # Gift card purchase details (for gift_card products)
    #
    # Deliberately NOT stored in `customizations`: that field is validated by
    # CartService._validate_customizations, which rejects any payload when the
    # product has allow_customization=False and reshapes every value into
    # {option_id: {value, calculated_price}} — so a recipient email would read
    # back as a dict, not a string.
    #
    # Unlike booking_data (an unvalidated passthrough at cart/serializers.py),
    # this is validated by GiftCardDataSerializer before it lands here: the
    # values are interpolated into an email sent to a third party.
    gift_card_data = models.JSONField(
        default=dict,
        blank=True,
        help_text=_(
            "Gift card purchase details: {recipient_email, recipient_name, "
            "sender_name, message, scheduled_send_at, amount}"
        ),
        verbose_name=_("Gift Card Data"),
    )

    # Cart item notes
    notes = models.TextField(
        blank=True, help_text=_("Customer notes for this item"), verbose_name=_("Notes")
    )

    # POS manual item-level discount (staff-applied discounts)
    DISCOUNT_TYPE_CHOICES = [
        ("none", _("None")),
        ("percentage", _("Percentage")),
        ("fixed", _("Fixed Amount")),
    ]
    manual_discount_type = models.CharField(
        _("manual discount type"), max_length=10, choices=DISCOUNT_TYPE_CHOICES, default="none"
    )
    manual_discount_value = models.DecimalField(
        _("manual discount value"),
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text=_("Discount value (percentage or fixed amount)"),
    )
    manual_discount_applied_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pos_item_discounts",
        verbose_name=_("discount applied by"),
    )
    manual_discount_approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pos_item_discount_approvals",
        verbose_name=_("discount approved by"),
        help_text=_("Manager who approved the discount if it exceeded staff limit"),
    )
    manual_discount_reason = models.CharField(_("discount reason"), max_length=200, blank=True)

    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Created At"))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_("Updated At"))

    class Meta:
        verbose_name = _("Cart Item")
        verbose_name_plural = _("Cart Items")
        # Note: No unique_together constraint to allow multiple items with same product but different customizations
        # Deduplication logic is handled in cart service layer
        indexes = [
            models.Index(fields=["cart"]),
            models.Index(fields=["product"]),
        ]

    def __str__(self):
        variant_info = f" - {self.variant.name}" if self.variant else ""
        return f"{self.quantity}x {self.product.name}{variant_info}"

    @property
    def customization_price(self):
        """Total customization price (per unit)"""
        from decimal import Decimal

        from djmoney.money import Money

        if not self.customizations:
            return Money(0, self.unit_price.currency)

        total = Decimal("0.00")
        for _option_id, customization_data in self.customizations.items():
            if isinstance(customization_data, dict):
                price = customization_data.get("calculated_price", 0)
                total += Decimal(str(price))

        return Money(total, self.unit_price.currency)

    @property
    def total_price(self):
        """Total price for this line item (including customizations)"""
        return (self.unit_price + self.customization_price) * self.quantity

    @property
    def savings(self):
        """Savings from product discount (difference between regular price and unit price)"""
        from djmoney.money import Money

        regular = self.product.price
        if str(regular.currency) != str(self.unit_price.currency):
            # Regular price lives in the product's base currency; convert it
            # before comparing — django-money raises on cross-currency
            # comparisons, and a display nicety must never break checkout.
            try:
                from exchange_rates.services.exchange_service import ExchangeRateService

                regular = Money(
                    ExchangeRateService().convert(
                        regular.amount, str(regular.currency), str(self.unit_price.currency)
                    ),
                    self.unit_price.currency,
                )
            except Exception:
                logger.debug(
                    "savings: could not convert %s to %s for cart item %s; showing zero",
                    regular.currency,
                    self.unit_price.currency,
                    self.pk,
                )
                return Money(0, self.unit_price.currency)
        if regular > self.unit_price:
            return (regular - self.unit_price) * self.quantity
        return Money(0, self.unit_price.currency)

    @property
    def requires_shipping(self):
        """Check if this item requires shipping"""
        return self.product.requires_shipping

    @property
    def item_weight(self):
        """Total weight for this line item"""
        if self.product.weight:
            return self.product.weight * self.quantity
        return Decimal("0.00")

    @property
    def shipping_class(self):
        """Get shipping class for rate calculation"""
        return getattr(self.product, "shipping_class", None)

    def save(self, *args, **kwargs):
        # Set unit price from product/variant if not set. A subscription line priced at
        # nothing (a free trial, see subscriptions.trials) is set: a zero Money is falsy.
        if self.unit_price is None or (not self.unit_price and not self.is_subscription):
            # Use the cart's operating currency for price lookup
            cart_currency = self.cart.effective_currency if self.cart_id else None
            base_currency = str(self.product.price.currency) if self.product.price else None

            if cart_currency and base_currency and cart_currency != base_currency:
                self.unit_price = self.product.get_price_in_currency(cart_currency)
            elif self.variant:
                # Sale-aware effective price — matches CartService.add_item and the
                # display tags. The deprecated get_price() ignored active sales, so
                # this stale fallback could price variants above what was shown.
                self.unit_price = self.variant.get_effective_price()
            else:
                self.unit_price = self.product.get_effective_price()
        # Anchor the as-priced value once; currency syncs convert from this,
        # never from a previously converted unit_price
        if self.base_unit_price is None and self.unit_price is not None:
            self.base_unit_price = self.unit_price
            if (
                "update_fields" in kwargs
                and kwargs["update_fields"] is not None
                and "base_unit_price" not in kwargs["update_fields"]
            ):
                # Both columns: MoneyField splits amount and currency
                kwargs["update_fields"] = list(kwargs["update_fields"]) + [
                    "base_unit_price",
                    "base_unit_price_currency",
                ]
        super().save(*args, **kwargs)
        # Keep the parent cart's updated_at as a reliable "last activity" timestamp so
        # the cart-abandonment detector can find genuinely-idle carts: the item's own
        # auto_now doesn't move the cart, and it's mutated through several services.
        if self.cart_id:
            from django.utils import timezone

            Cart.objects.filter(pk=self.cart_id).update(updated_at=timezone.now())

    def delete(self, *args, **kwargs):
        # Removing an item is activity too — bump the cart so it isn't wrongly judged
        # idle-since-the-last-add.
        cart_id = self.cart_id
        result = super().delete(*args, **kwargs)
        if cart_id:
            from django.utils import timezone

            Cart.objects.filter(pk=cart_id).update(updated_at=timezone.now())
        return result


class Wishlist(DesignMixin):
    """Customer wishlist with design customization"""

    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name=_("User"))
    name = models.CharField(max_length=200, default=_("My Wishlist"), verbose_name=_("Name"))

    # Wishlist display options
    WISHLIST_LAYOUTS = [
        ("grid", _("Grid Layout")),
        ("list", _("List Layout")),
        ("compact", _("Compact View")),
        ("detailed", _("Detailed View")),
    ]

    wishlist_layout = models.CharField(
        max_length=20,
        choices=WISHLIST_LAYOUTS,
        default="grid",
        help_text=_("How wishlist items are displayed"),
        verbose_name=_("Wishlist Layout"),
    )

    # Privacy and sharing
    is_public = models.BooleanField(default=False, verbose_name=_("Is Public"))
    share_slug = models.SlugField(unique=True, null=True, blank=True, verbose_name=_("Share Slug"))

    # Display preferences
    show_prices = models.BooleanField(default=True, verbose_name=_("Show Prices"))
    show_availability = models.BooleanField(default=True, verbose_name=_("Show Availability"))
    show_add_to_cart = models.BooleanField(default=True, verbose_name=_("Show Add to Cart"))

    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Created At"))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_("Updated At"))

    class Meta:
        verbose_name = _("Wishlist")
        verbose_name_plural = _("Wishlists")
        unique_together = ["user", "name"]

    def __str__(self):
        return f"{self.name} - {self.user.username}"

    @property
    def total_items(self):
        """Total number of items in wishlist"""
        return self.items.count()

    @property
    def total_value(self):
        """Total value of wishlist items"""
        from core.utils import safe_money_sum

        return safe_money_sum(item.product.price for item in self.items.all())


class WishlistItem(models.Model):
    """Individual items in wishlist"""

    wishlist = models.ForeignKey(
        Wishlist, related_name="items", on_delete=models.CASCADE, verbose_name=_("Wishlist")
    )
    product = models.ForeignKey(
        "catalog.Product", on_delete=models.CASCADE, verbose_name=_("Product")
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name=_("Variant"),
    )

    # Item notes and preferences
    notes = models.TextField(blank=True, verbose_name=_("Notes"))
    priority = models.CharField(
        max_length=10,
        choices=[
            ("low", _("Low")),
            ("medium", _("Medium")),
            ("high", _("High")),
        ],
        default="medium",
        verbose_name=_("Priority"),
    )

    # Notifications
    notify_when_available = models.BooleanField(
        default=False, verbose_name=_("Notify When Available")
    )
    notify_when_on_sale = models.BooleanField(default=False, verbose_name=_("Notify When On Sale"))

    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Created At"))

    class Meta:
        verbose_name = _("Wishlist Item")
        verbose_name_plural = _("Wishlist Items")
        unique_together = ["wishlist", "product", "variant"]

    def __str__(self):
        variant_info = f" - {self.variant.name}" if self.variant else ""
        return f"{self.product.name}{variant_info}"


class RecentlyViewed(models.Model):
    """Track recently viewed products for personalization"""

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, null=True, blank=True, verbose_name=_("User")
    )
    session_key = models.CharField(
        max_length=255, null=True, blank=True, verbose_name=_("Session Key")
    )
    product = models.ForeignKey(
        "catalog.Product", on_delete=models.CASCADE, verbose_name=_("Product")
    )

    viewed_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Viewed At"))
    view_count = models.PositiveIntegerField(default=1, verbose_name=_("View Count"))

    class Meta:
        verbose_name = _("Recently Viewed Product")
        verbose_name_plural = _("Recently Viewed Products")
        unique_together = ["user", "session_key", "product"]
        ordering = ["-viewed_at"]
        indexes = [
            models.Index(fields=["user", "-viewed_at"]),
            models.Index(fields=["session_key", "-viewed_at"]),
        ]

    def __str__(self):
        user_info = (
            self.user.username
            if self.user
            else _("Session: {session}").format(
                session=self.session_key[:8] if self.session_key else "N/A"
            )
        )
        return _("{product} viewed by {user}").format(product=self.product.name, user=user_info)


class ShippingMethod(DesignMixin):
    """
    Shipping methods available for checkout
    Supports various pricing types and eligibility rules
    Will be moved to dedicated shipping app in future
    """

    name = models.CharField(max_length=200, verbose_name=_("Name"))
    description = models.TextField(blank=True, verbose_name=_("Description"))

    # Method type
    METHOD_TYPES = [
        ("flat_rate", _("Flat Rate")),
        ("real_time", _("Real-Time Carrier Rates")),
        ("local_pickup", _("Local Pickup")),
        ("table_rate", _("Table Rate")),
    ]
    method_type = models.CharField(
        max_length=20, choices=METHOD_TYPES, verbose_name=_("Method Type")
    )

    # Pricing
    flat_rate_cost = MoneyField(
        max_digits=10,
        decimal_places=2,
        default_currency="USD",
        null=True,
        blank=True,
        help_text=_("Fixed shipping cost (for flat_rate type)"),
        verbose_name=_("Flat Rate Cost"),
    )

    # Shipping zones (zone-based geographic configuration)
    zones = models.ManyToManyField(
        "shipping.ShippingZone",
        blank=True,
        related_name="shipping_methods",
        verbose_name=_("Shipping Zones"),
        help_text=_(
            "Zones where this shipping method is available. If empty, legacy country/state restrictions apply."
        ),
    )

    # Pickup locations (for local_pickup method type)
    pickup_locations = models.ManyToManyField(
        "shipping.Location",
        blank=True,
        related_name="pickup_methods",
        verbose_name=_("Pickup Locations"),
        help_text=_(
            "Locations where customers can pick up orders using this shipping method. Only applies to 'local_pickup' method type."
        ),
    )

    # Delivery time
    min_delivery_days = models.PositiveIntegerField(
        default=3,
        help_text=_("Minimum delivery time in business days"),
        verbose_name=_("Minimum Delivery Days"),
    )

    max_delivery_days = models.PositiveIntegerField(
        default=7,
        help_text=_("Maximum delivery time in business days"),
        verbose_name=_("Maximum Delivery Days"),
    )

    # Display
    icon = models.CharField(
        max_length=50,
        blank=True,
        help_text=_("Font Awesome icon class (e.g., 'fa-truck', 'fa-box')"),
        verbose_name=_("Icon"),
    )

    image = models.ForeignKey(
        "media_library.MediaAsset",
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="shipping_method_uses",
        help_text=_(
            "Custom shipping method image from media library. If provided, this takes priority over icon."
        ),
        verbose_name=_("Image"),
    )

    sort_order = models.IntegerField(default=0, verbose_name=_("Sort Order"))
    is_active = models.BooleanField(default=True, verbose_name=_("Is Active"))

    # Carrier integration (for real-time rates)
    CARRIER_CHOICES = [
        ("usps", "USPS"),
        ("fedex", "FedEx"),
        ("ups", "UPS"),
        ("dhl", "DHL"),
        ("custom", _("Custom Carrier")),
    ]
    carrier = models.CharField(
        max_length=50, blank=True, choices=CARRIER_CHOICES, verbose_name=_("Carrier")
    )

    carrier_service_code = models.CharField(
        max_length=100,
        blank=True,
        help_text=_("Carrier-specific service code"),
        verbose_name=_("Carrier Service Code"),
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Created At"))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_("Updated At"))

    class Meta:
        verbose_name = _("Shipping Method")
        verbose_name_plural = _("Shipping Methods")
        ordering = ["sort_order", "name"]
        indexes = [
            models.Index(fields=["is_active", "sort_order"]),
            models.Index(fields=["method_type", "is_active"]),
        ]

    def __str__(self):
        return self.name

    def is_available_for_cart(self, cart, address=None):
        """
        Check if this shipping method is available for given cart

        Args:
            cart: Cart instance
            address: Where the cart goes (Address or dict), when known. A method
                shown only by a promotion limited to some zones needs it.

        Returns:
            tuple: (is_available: bool, reason: str)
        """
        if not self.is_active:
            return False, _("Shipping method is not active")

        # Check if cart requires shipping
        if not cart.requires_shipping and self.method_type != "local_pickup":
            return False, _("Cart contains only digital products")

        # Check visibility promotions (controls_visibility=True)
        from shipping.models import ShippingPromotion

        visibility_promotions = ShippingPromotion.objects.filter(
            is_active=True,
            controls_visibility=True,
            shipping_methods=self,
        )
        if visibility_promotions.exists():
            # At least one visibility promotion targets this method
            # The method is only shown if ANY visibility promotion's conditions are met
            any_match = False
            for promo in visibility_promotions:
                user = cart.user if cart.user_id else None
                applies, _reason = promo.applies_to_cart(
                    cart=cart,
                    address=address,
                    shipping_method=self,
                    user=user,
                )
                if applies:
                    any_match = True
                    break
            if not any_match:
                return False, _("Not available for this cart")

        return True, _("Available")

    def is_available_for_address(self, address):
        """
        Check if this shipping method is available for given address

        Checks zones first (Phase 2), then falls back to legacy restrictions.

        Args:
            address: Address instance or dict with country and state

        Returns:
            tuple: (is_available: bool, reason: str)
        """
        # Handle both model instances and dicts (from JSONField)
        if hasattr(address, "country"):
            country = address.country
        else:
            country = address.get("country") if address else None
            address.get("state", "") if address else ""
            address.get("postal_code", "") if address else ""

        if not country:
            return True, _("No geographic restrictions")

        # Check if method has zones assigned
        zones = self.zones.filter(is_active=True)
        if zones.exists():
            # If zones are assigned, check if address matches any zone
            for zone in zones:
                if zone.matches_address(address):
                    return True, _("Available in {zone}").format(zone=zone.name)

            # Address doesn't match any assigned zone
            return False, _("Not available in your location")

        # No zones assigned - available worldwide
        return True, _("Available worldwide")

    def calculate_cost(self, cart, address=None):
        """
        Calculate base shipping cost for this method

        Returns base cost only. For final cost with promotions applied,
        use ShippingPromotionService.calculate_shipping_for_cart().

        Args:
            cart: Cart instance
            address: Address instance (optional)

        Returns:
            Decimal: Base shipping cost (before rules)

        Raises:
            CarrierRateUnavailable: A real-time carrier method with no rate for the cart
        """
        base_cost = Decimal("0.00")

        if self.method_type == "flat_rate":
            base_cost = self.flat_rate_cost.amount if self.flat_rate_cost else Decimal("0.00")

        elif self.method_type == "table_rate":
            # Use rate tables (weight, price, or quantity based)
            from shipping.services import ShippingRuleService

            rate = ShippingRuleService.calculate_rate_table_cost(
                shipping_method=self, cart=cart, address=address
            )
            base_cost = rate.amount if rate else Decimal("0.00")

        elif self.method_type == "real_time":
            # The carrier's live rate. Raises CarrierRateUnavailable when there is none:
            # the method is then not offered, never priced at 0.
            from shipping.services.carrier_rates import quote_carrier_rate
            from shipping.services.rule_service import ShippingPromotionService

            currency = ShippingPromotionService._resolve_currency(self)
            base_cost = quote_carrier_rate(self, cart, address, currency).amount

        elif self.method_type == "local_pickup":
            base_cost = Decimal("0.00")

        return base_cost

    def get_estimated_delivery_date(self):
        """Get estimated delivery date based on min delivery days"""
        from datetime import timedelta

        from django.utils import timezone

        today = timezone.now().date()
        min_date = today + timedelta(days=self.min_delivery_days)

        return min_date


def default_exempt_product_types():
    """Gift cards are exempt from tax at purchase by default — see the field help."""
    return ["gift_card"]


class TaxRate(models.Model):
    """
    Tax rates by geographic region
    Supports state/province, city, and postal code level taxation
    """

    name = models.CharField(max_length=200, verbose_name=_("Name"))

    # Geographic scope
    country = models.CharField(
        max_length=2, help_text=_("ISO 3166-1 alpha-2 country code"), verbose_name=_("Country")
    )

    state = models.CharField(
        max_length=100, blank=True, help_text=_("State/Province/Region"), verbose_name=_("State")
    )

    city = models.CharField(
        max_length=100, blank=True, help_text=_("City name (optional)"), verbose_name=_("City")
    )

    postal_codes = models.JSONField(
        default=list,
        blank=True,
        help_text=_("List of specific postal codes (optional)"),
        verbose_name=_("Postal Codes"),
    )

    # Tax rate
    rate = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        help_text=_("Tax rate as decimal (e.g., 0.0825 for 8.25%)"),
        verbose_name=_("Rate"),
    )

    # Tax type
    TAX_TYPES = [
        ("sales_tax", _("Sales Tax")),
        ("vat", "VAT"),
        ("gst", "GST"),
        ("custom", _("Custom Tax")),
    ]
    tax_type = models.CharField(
        max_length=20, choices=TAX_TYPES, default="sales_tax", verbose_name=_("Tax Type")
    )

    # Application rules
    applies_to_shipping = models.BooleanField(
        default=False,
        help_text=_("Apply tax to shipping costs"),
        verbose_name=_("Applies to Shipping"),
    )

    compound = models.BooleanField(
        default=False,
        help_text=_("Calculate on top of other taxes (compound tax)"),
        verbose_name=_("Compound Tax"),
    )

    # Product eligibility
    exempt_product_types = models.JSONField(
        default=default_exempt_product_types,
        blank=True,
        help_text=_(
            "Product types exempt from this tax. Gift cards are exempt by default: "
            "selling stored value is not a taxable supply in most jurisdictions, and "
            "tax falls due when the card is spent. Confirm with your accountant."
        ),
        verbose_name=_("Exempt Product Types"),
    )

    exempt_categories = models.ManyToManyField(
        "catalog.Category",
        blank=True,
        help_text=_("Categories exempt from this tax"),
        verbose_name=_("Exempt Categories"),
    )

    # Priority (for overlapping rules)
    priority = models.IntegerField(
        default=0, help_text=_("Higher priority rules take precedence"), verbose_name=_("Priority")
    )

    is_active = models.BooleanField(default=True, verbose_name=_("Is Active"))

    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Created At"))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_("Updated At"))

    class Meta:
        verbose_name = _("Tax Rate")
        verbose_name_plural = _("Tax Rates")
        ordering = ["-priority", "country", "state", "city"]
        indexes = [
            models.Index(fields=["country", "state", "city"]),
            models.Index(fields=["is_active", "-priority"]),
        ]

    def __str__(self):
        location = self.country
        if self.state:
            location += f", {self.state}"
        if self.city:
            location += f", {self.city}"
        return _("{name} ({location}) - {rate}%").format(
            name=self.name, location=location, rate=self.rate * 100
        )

    def applies_to_product(self, product):
        """Check if tax applies to given product"""
        # Check product type exemptions
        if product.product_type in self.exempt_product_types:
            return False

        # Check category exemptions
        return not self.exempt_categories.filter(id=product.category_id).exists()

    def calculate_tax(self, amount):
        """Calculate tax amount for given subtotal"""
        return amount * self.rate


class TaxPresetGroup(models.Model):
    """
    A collection of preset tax rates for a region/jurisdiction.
    Stored in DB so rates can be updated via API/upgrade server
    without code changes.
    """

    REGION_CHOICES = [
        ("europe", _("Europe")),
        ("north_america", _("North America")),
        ("asia_pacific", _("Asia Pacific")),
        ("middle_east", _("Middle East")),
        ("africa", _("Africa")),
        ("latin_america", _("Latin America")),
        ("oceania", _("Oceania")),
    ]

    key = models.CharField(
        max_length=50,
        unique=True,
        help_text=_("Unique identifier (e.g., eu_vat, us_sales_tax)"),
        verbose_name=_("Key"),
    )
    name = models.CharField(max_length=200, verbose_name=_("Name"))
    description = models.TextField(blank=True, verbose_name=_("Description"))
    icon = models.CharField(
        max_length=50,
        default="fas fa-percentage",
        help_text=_("Font Awesome icon class"),
        verbose_name=_("Icon"),
    )
    tax_type = models.CharField(
        max_length=20, choices=TaxRate.TAX_TYPES, default="vat", verbose_name=_("Default Tax Type")
    )
    region = models.CharField(max_length=30, choices=REGION_CHOICES, verbose_name=_("Region"))
    is_active = models.BooleanField(default=True, verbose_name=_("Is Active"))
    version = models.CharField(
        max_length=20,
        default="2026.02",
        help_text=_("Version for tracking rate updates"),
        verbose_name=_("Version"),
    )
    last_updated = models.DateTimeField(auto_now=True, verbose_name=_("Last Updated"))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Created At"))

    class Meta:
        verbose_name = _("Tax Preset Group")
        verbose_name_plural = _("Tax Preset Groups")
        ordering = ["region", "name"]

    def __str__(self):
        return self.name


class TaxPresetRate(models.Model):
    """
    Individual preset tax rate within a group.
    Used as templates that merchants can load into their active TaxRate table.
    """

    group = models.ForeignKey(
        TaxPresetGroup,
        on_delete=models.CASCADE,
        related_name="rates",
        verbose_name=_("Preset Group"),
    )
    country = models.CharField(
        max_length=2, help_text=_("ISO 3166-1 alpha-2 country code"), verbose_name=_("Country Code")
    )
    country_name = models.CharField(max_length=100, verbose_name=_("Country Name"))
    state = models.CharField(
        max_length=100,
        blank=True,
        help_text=_("State/province code (for US/CA presets)"),
        verbose_name=_("State Code"),
    )
    state_name = models.CharField(max_length=100, blank=True, verbose_name=_("State Name"))
    rate = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        help_text=_("Tax rate as decimal (e.g., 0.20 for 20%)"),
        verbose_name=_("Rate"),
    )
    tax_type = models.CharField(
        max_length=20, choices=TaxRate.TAX_TYPES, default="vat", verbose_name=_("Tax Type")
    )
    notes = models.CharField(
        max_length=200,
        blank=True,
        help_text=_("Optional notes (e.g., 'Raised from 22% in July 2025')"),
        verbose_name=_("Notes"),
    )
    is_active = models.BooleanField(default=True, verbose_name=_("Is Active"))

    class Meta:
        verbose_name = _("Tax Preset Rate")
        verbose_name_plural = _("Tax Preset Rates")
        ordering = ["group", "country", "state"]
        indexes = [
            models.Index(fields=["group", "country"]),
        ]

    def __str__(self):
        location = self.country_name
        if self.state_name:
            location += f", {self.state_name}"
        return f"{location} - {self.rate * 100}%"


class CheckoutSession(models.Model):
    """
    Temporary checkout session data
    Stores checkout state including shipping and tax calculations
    """

    cart = models.OneToOneField(
        Cart, on_delete=models.CASCADE, related_name="checkout_session", verbose_name=_("Cart")
    )

    # Addresses
    shipping_address = models.ForeignKey(
        "orders.Address",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="checkout_sessions_as_shipping",
        verbose_name=_("Shipping Address"),
    )

    billing_address = models.ForeignKey(
        "orders.Address",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="checkout_sessions_as_billing",
        verbose_name=_("Billing Address"),
    )

    billing_same_as_shipping = models.BooleanField(
        default=True, verbose_name=_("Billing Same as Shipping")
    )

    # Temporary address data (for guest users or during checkout)
    # These store address data without creating Address records until order is placed
    shipping_address_data = models.JSONField(
        null=True,
        blank=True,
        verbose_name=_("Shipping Address Data"),
        help_text=_(
            "Temporary shipping address data (not saved to Address model until order placed)"
        ),
    )

    billing_address_data = models.JSONField(
        null=True,
        blank=True,
        verbose_name=_("Billing Address Data"),
        help_text=_(
            "Temporary billing address data (not saved to Address model until order placed)"
        ),
    )

    # Shipping selection
    selected_shipping_method = models.ForeignKey(
        "ShippingMethod",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name=_("Selected Shipping Method"),
    )

    # Calculated shipping
    shipping_cost = MoneyField(
        max_digits=10,
        decimal_places=2,
        default_currency="USD",
        default=0,
        verbose_name=_("Shipping Cost"),
    )

    estimated_delivery_date = models.DateField(
        null=True, blank=True, verbose_name=_("Estimated Delivery Date")
    )

    # Available shipping methods (cached)
    available_shipping_methods = models.JSONField(
        default=list,
        blank=True,
        help_text=_("Cached list of available shipping methods with rates"),
        verbose_name=_("Available Shipping Methods"),
    )

    # Tax calculation
    tax_breakdown = models.JSONField(
        default=dict,
        blank=True,
        help_text=_("Detailed tax breakdown by jurisdiction"),
        verbose_name=_("Tax Breakdown"),
    )

    tax_amount = MoneyField(
        max_digits=10,
        decimal_places=2,
        default_currency="USD",
        default=0,
        verbose_name=_("Tax Amount"),
    )

    # Payment
    payment_provider = models.ForeignKey(
        "payment_providers.PaymentProviderAccount",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="checkout_sessions",
        verbose_name=_("Payment Provider"),
    )

    # Order totals (calculated)
    subtotal = MoneyField(
        max_digits=10,
        decimal_places=2,
        default_currency="USD",
        default=0,
        verbose_name=_("Subtotal"),
    )

    discount_amount = MoneyField(
        max_digits=10,
        decimal_places=2,
        default_currency="USD",
        default=0,
        verbose_name=_("Discount Amount"),
    )

    gift_card_discount = MoneyField(
        max_digits=10,
        decimal_places=2,
        default_currency="USD",
        default=0,
        verbose_name=_("Gift Card Discount"),
        help_text=_("Total discount from applied gift cards"),
    )

    total_amount = MoneyField(
        max_digits=10,
        decimal_places=2,
        default_currency="USD",
        default=0,
        help_text=_("Final total: subtotal + shipping + tax - discounts"),
        verbose_name=_("Total Amount"),
    )

    # Session management
    CHECKOUT_STEPS = [
        ("cart", _("Cart Review")),
        ("shipping_address", _("Shipping Address")),
        ("shipping_method", _("Shipping Method")),
        ("billing", _("Billing Information")),
        ("payment", _("Payment Method")),
        ("review", _("Order Review")),
    ]
    step_completed = models.CharField(
        max_length=20, choices=CHECKOUT_STEPS, default="cart", verbose_name=_("Step Completed")
    )

    expires_at = models.DateTimeField(verbose_name=_("Expires At"))
    metadata = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_("Metadata"),
        help_text=_("Extra metadata (e.g., marketplace purchase info)"),
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Created At"))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_("Updated At"))

    class Meta:
        verbose_name = _("Checkout Session")
        verbose_name_plural = _("Checkout Sessions")
        indexes = [
            models.Index(fields=["cart"]),
            models.Index(fields=["expires_at"]),
        ]

    def __str__(self):
        return _("Checkout for {cart}").format(cart=self.cart)

    def recalculate_totals(self):
        """
        Recalculate all totals (subtotal, shipping, tax, final total)
        Should be called whenever cart items, shipping, or address changes
        """
        from djmoney.money import Money

        # Use the cart's operating currency (respects multi-currency)
        currency = self.cart.effective_currency
        zero = Money(0, currency)

        # Subtotal from cart
        self.subtotal = self.cart.subtotal

        # Discount from cart vouchers
        self.discount_amount = self.cart.voucher_discount_amount

        # Gift card discount stays zero. A gift card is a payment tender, not a
        # discount — it settles against `amount_due` after tax and shipping, so
        # it must never reduce the figure the customer is billed. The column is
        # kept (not dropped) so historical orders keep reading back correctly;
        # restating those would need amount_paid and the _base columns too, and
        # is irreversible.
        self.gift_card_discount = zero

        # Shipping cost (recalculate with promo-aware service)
        # Check both ForeignKey and JSONField for address
        address = self.shipping_address or self.shipping_address_data
        dropped_method = []
        if address and self.selected_shipping_method:
            from shipping.services import ShippingRuleService
            from shipping.services.carrier_rates import CarrierRateUnavailable

            try:
                calculation = ShippingRuleService.calculate_shipping_for_cart(
                    cart=self.cart,
                    shipping_method=self.selected_shipping_method,
                    address=address,
                    user=self.cart.user if self.cart.user_id else None,
                )
                self.shipping_cost = calculation["final_cost"]
            except CarrierRateUnavailable:
                # A carrier method with no rate any more is no longer chosen: the
                # customer picks another, and no order is placed with it meanwhile
                self.selected_shipping_method = None
                self.available_shipping_methods = []
                self.shipping_cost = zero
                dropped_method = ["selected_shipping_method", "available_shipping_methods"]
        else:
            self.shipping_cost = zero

        # Tax calculation
        # Check both ForeignKey and JSONField for address
        if address:
            self.tax_amount, self.tax_breakdown = self._calculate_tax()
        else:
            self.tax_amount = zero
            self.tax_breakdown = {}

        # Ensure all Money values use the same currency before arithmetic
        for attr in ("shipping_cost", "tax_amount", "discount_amount", "gift_card_discount"):
            val = getattr(self, attr)
            if hasattr(val, "currency") and val.currency != currency:
                setattr(self, attr, Money(val.amount, currency))

        # Order total. Voucher discounts reduce it; gift cards do NOT.
        #
        # A voucher is a price reduction — the customer owes less. A gift card
        # is money they already handed over, so it is a payment against the
        # total, not a change to it. Subtracting it here is what capped a card
        # at the pre-tax subtotal and let a $200 card leave $20 to charge on a
        # $120 order. `gift_card_discount` is retained as a frozen legacy column
        # (see amount_due below) and stays at zero for new sessions.
        self.total_amount = (
            self.subtotal + self.shipping_cost + self.tax_amount - self.discount_amount
        )

        # Ensure total doesn't go negative
        if self.total_amount.amount < 0:
            self.total_amount = zero

        self.save(
            update_fields=[
                "subtotal",
                "shipping_cost",
                "tax_amount",
                "tax_breakdown",
                "discount_amount",
                "gift_card_discount",
                "total_amount",
                *dropped_method,
            ]
        )

    @property
    def tendered_amount(self):
        """
        Value already covered by tenders held against this checkout.

        Counts `authorize` rows that are still live. A gift card hold is a
        reservation of the customer's own money, so it offsets what remains to
        charge — but it is not a discount and never changes `total_amount`.
        """
        from djmoney.money import Money

        from payment_providers.models import PaymentTransaction

        currency = self.total_amount.currency
        rows = PaymentTransaction.objects.filter(
            checkout_session=self,
            transaction_type="authorize",
            status="authorized",
        ).values_list("settlement_amount", "settlement_amount_currency")

        total = Money(Decimal("0"), currency)
        for amount, amount_currency in rows:
            if amount is None:
                continue
            if str(amount_currency) != str(currency):
                # settlement_amount is by definition in the order's currency;
                # a mismatch means something wrote the wrong figure, and
                # guessing here would understate what the customer still owes.
                raise ValueError(
                    f"Tender on checkout {self.pk} settles in {amount_currency} "
                    f"but the order is in {currency}"
                )
            total += Money(amount, currency)
        return total

    @property
    def amount_due(self):
        """
        What still needs charging to a payment provider.

        This — not `total_amount` — is the figure a gateway should be asked
        for. It can legitimately be zero when tenders cover the whole order,
        which is why checkout must tolerate a zero-value payment rather than
        rejecting it (see PaymentService.validate_payment_amount).
        """
        from djmoney.money import Money

        due = self.total_amount - self.tendered_amount
        if due.amount < 0:
            # More tendered than owed shouldn't happen — holds are capped at
            # what the card has and what the order needs — but never ask a
            # gateway for a negative charge.
            return Money(Decimal("0"), self.total_amount.currency)
        return due

    def _calculate_tax(self):
        """
        Calculate tax based on shipping address using TaxService.
        Returns: (total_tax: Decimal, breakdown: dict)
        """
        # Check both ForeignKey and JSONField for address
        addr = self.shipping_address or self.shipping_address_data
        if not addr:
            return Decimal("0.00"), {}

        from cart.services.tax_service import TaxService

        # Gather cart items as (product, quantity, line_total) tuples.
        #
        # Bundle components are excluded. A bundle is stored as a parent item
        # carrying the bundle's price plus one child per component carrying
        # that component's own price, and every money aggregation on Cart
        # counts parents only (`total_amount`, `total_items`, `total_savings`,
        # voucher-eligible amount). Including children here taxed goods the
        # customer was never billed for: a $100 bundle whose components price
        # at $120 standalone was taxed on $220. create_order copies
        # `session.tax_amount` straight onto the Order, so that over-tax was
        # collected.
        items = []
        for item in self.cart.items.filter(parent_bundle__isnull=True).select_related(
            "product", "variant"
        ):
            items.append(
                (
                    item.product,
                    item.quantity,
                    item.total_price.amount,  # Extract Decimal amount from Money object
                )
            )

        if not items:
            return Decimal("0.00"), {}

        # Handle both model instance and dict
        if hasattr(addr, "country"):
            country = addr.country
            state = getattr(addr, "state", "") or ""
            city = getattr(addr, "city", "") or ""
            postal_code = getattr(addr, "postal_code", "") or ""
        else:
            country = addr.get("country", "")
            state = addr.get("state", "")
            city = addr.get("city", "")
            postal_code = addr.get("postal_code", "")

        total_tax, breakdown = TaxService.calculate_tax(
            items=items,
            shipping_cost=self.shipping_cost.amount if self.shipping_cost else Decimal("0.00"),
            country=country,
            state=state,
            city=city,
            postal_code=postal_code,
        )

        return total_tax, {"taxes": breakdown}

    def get_available_shipping_methods(self, refresh=False):
        """
        Get available shipping methods for current cart and address

        Integrates Phases 2, 3, and 4:
        - Phase 2: Filters by shipping zones
        - Phase 3: Applies shipping rules to costs
        - Phase 4: Includes pickup locations for local_pickup methods

        Args:
            refresh: Force refresh of cached methods

        Returns:
            list: Available shipping methods with calculated rates, rules applied, and locations
        """
        if not refresh and self.available_shipping_methods:
            return self.available_shipping_methods

        # Get address - use JSONField data if ForeignKey is not set
        # (during checkout, address is stored in shipping_address_data until order is placed)
        address = self.shipping_address or self.shipping_address_data

        if not address:
            return []

        from shipping.services import ShippingRuleService
        from shipping.services.carrier_rates import CarrierRateUnavailable

        methods = []
        for method in ShippingMethod.objects.filter(is_active=True).prefetch_related(
            "pickup_locations", "zones"
        ):
            # Check if method is available for cart
            cart_available, cart_reason = method.is_available_for_cart(self.cart, address=address)
            if not cart_available:
                continue

            # Check if method is available for address (includes Phase 2 zone checking)
            address_available, address_reason = method.is_available_for_address(address)
            if not address_available:
                continue

            # Calculate shipping with rules (Phase 3 integration). A real-time carrier
            # method without a rate for this cart is not offered.
            try:
                calculation = ShippingRuleService.calculate_shipping_for_cart(
                    cart=self.cart,
                    shipping_method=method,
                    address=address,
                    user=self.cart.user if hasattr(self.cart, "user") else None,
                )
            except CarrierRateUnavailable:
                continue

            method_data = {
                "id": method.id,
                "name": method.name,
                "description": method.description,
                "method_type": method.method_type,
                "base_cost": float(calculation["base_cost"].amount),
                "final_cost": float(calculation["final_cost"].amount),
                "currency": calculation["final_cost"].currency.code,
                "min_delivery_days": method.min_delivery_days,
                "max_delivery_days": method.max_delivery_days,
                "estimated_delivery": method.get_estimated_delivery_date().isoformat()
                if method.min_delivery_days
                else None,
                "icon": method.icon,
                "rules_applied": [
                    {
                        "rule_name": rule.get("promotion_name", rule.get("rule_name", "")),
                        "rule_type": rule.get("promotion_type", rule.get("rule_type", "")),
                        "adjustment": float(rule["adjustment"].amount),
                    }
                    for rule in calculation.get("rules_applied", [])
                ],
                "total_discount": float(calculation["total_discount"].amount),
                "total_surcharge": float(calculation["total_surcharge"].amount),
            }

            # Phase 4: Add pickup locations for local_pickup methods
            if method.method_type == "local_pickup":
                locations = method.pickup_locations.filter(is_active=True)
                method_data["pickup_locations"] = [
                    {
                        "id": str(location.id),
                        "name": location.name,
                        "address": location.address,
                        "city": location.city,
                        "state": location.state,
                        "postal_code": location.postal_code,
                        "country": location.country,
                        "phone": location.phone,
                        "instructions": location.instructions,
                        "business_hours": location.business_hours,
                    }
                    for location in locations
                ]

            methods.append(method_data)

        # Cache the results
        self.available_shipping_methods = methods
        self.save(update_fields=["available_shipping_methods"])

        return methods
