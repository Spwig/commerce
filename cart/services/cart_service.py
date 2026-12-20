"""
Cart Service - Business logic for cart operations
"""

import json
import logging
from decimal import Decimal
from typing import Any

from django.db import transaction
from django.utils.translation import gettext_lazy as _

from catalog.models import (
    BundleItem,
    CompatibilityRule,
    ConfigurationSlotOption,
    Product,
    ProductVariant,
)
from catalog.services.stock_reservation import StockReservationService
from core.utils import get_default_currency

from ..models import Cart, CartItem

logger = logging.getLogger(__name__)

# Told when placing an order finds a price changed since it was added
PRICES_CHANGED = _("Prices in your cart changed; please review your cart.")


class CartService:
    """Service class for cart operations"""

    @staticmethod
    def _get_user_region(user):
        """Resolve the SalesRegion for a user, if available."""
        if user and hasattr(user, "sales_region"):
            return user.sales_region
        return None

    @staticmethod
    def _lock_checkout(cart) -> None:
        """
        Wait until no order is being placed from this cart. Call it before changing it.

        Placing an order locks the checkout session, prices the cart and then copies its
        lines. A line added in between would be in the order without being in its total.
        It also comes first because placing an order locks stock after it.
        """
        from ..models import CheckoutSession

        list(CheckoutSession.objects.select_for_update(of=("self",)).filter(cart=cart))

    @staticmethod
    def _sync_checkout_session(cart: Cart):
        """Recalculate active checkout session totals after cart mutations,
        and bump cart.updated_at so the deterministic '-updated_at, -id'
        ordering in get_or_create_cart stays meaningful."""
        # Bump the parent cart's updated_at — without this it stays at
        # created_at, making any duplicate-row resolution non-deterministic.
        cart.save(update_fields=["updated_at"])
        try:
            from ..models import CheckoutSession

            # No status predicate: CheckoutSession has no `status` field (its
            # state field is `step_completed`), and `cart` is a OneToOneField
            # so there is at most one row. Filtering on a phantom field raised
            # FieldError when the queryset compiled — before any SQL — and the
            # except below swallowed it, making recalculate_totals unreachable
            # from every call site.
            #
            # Expiry is deliberately not filtered either. validate_checkout
            # already rejects expired sessions, and recalculating one that is
            # later extended is free; skipping it would leave stale totals.
            session = (
                CheckoutSession.objects.filter(cart=cart)
                .select_related("shipping_address", "selected_shipping_method")
                .first()
            )
            if session:
                session.recalculate_totals()
        except Exception:
            # Still swallowed for now so this change carries only the
            # behavioural risk of totals actually refreshing. Logged because
            # verifying that on staging is impossible against a silent except.
            # Tightening this to propagate is a separate, later step.
            logger.exception("Checkout session recalculation failed for cart %s", cart.pk)

    @staticmethod
    def _validate_gift_card_data(product, gift_card_data):
        """
        Validate a gift card line: recipient details and face value.

        Returns (ok, message, cleaned_data).

        Lives in the service rather than only in ``GiftCardDataSerializer``
        because POS adds items through ``CartService.add_item`` directly and
        would otherwise skip validation entirely. The serializer still runs for
        web requests — it gives better field-level errors — so this is a second
        gate over the same rules, not the only one.

        Face value matters most. A merchant configures
        ``gift_card_denomination_type`` with fixed denominations, a custom
        range, or both; without enforcing that here, every customer buys a card
        at ``product.price`` regardless of what the admin promised, and a
        customer supplying their own ``amount`` could mint a card worth more
        than they pay.
        """
        from decimal import Decimal, InvalidOperation

        from cart.serializers import GiftCardDataSerializer

        serializer = GiftCardDataSerializer(data=gift_card_data or {})
        if not serializer.is_valid():
            # Name the field. A bare "This field is required." reaches the
            # customer through the cart API and tells them nothing about what
            # to fix.
            field, first_error = next(iter(serializer.errors.items()))
            detail = first_error[0] if isinstance(first_error, list) else first_error
            label = str(field).replace("_", " ")
            message = (
                str(detail)
                if str(field) in {"gift_card_data", "non_field_errors"}
                else f"{label}: {detail}"
            )
            return False, message, None
        cleaned = dict(serializer.validated_data)

        amount = cleaned.get("amount")
        denom_type = product.gift_card_denomination_type or "fixed"
        allowed = product.gift_card_denominations or []

        def _as_decimals(values):
            out = []
            for v in values:
                try:
                    out.append(Decimal(str(v)))
                except (InvalidOperation, TypeError, ValueError):
                    continue
            return out

        allowed_decimals = _as_decimals(allowed)

        if amount is None:
            # No amount supplied. Fine only when the product has a single
            # implied value; otherwise the customer has not chosen one.
            if denom_type == "custom":
                return False, _("Choose an amount for this gift card."), None
            if denom_type in ("fixed", "both") and len(allowed_decimals) > 1:
                return False, _("Choose an amount for this gift card."), None
            if allowed_decimals:
                cleaned["amount"] = allowed_decimals[0]
            return True, "", cleaned

        if amount <= 0:
            return False, _("Gift card amount must be greater than zero."), None

        if denom_type == "fixed":
            if amount not in allowed_decimals:
                return False, _("That is not an available gift card amount."), None
            return True, "", cleaned

        # "custom" and "both" allow a free amount within the merchant's range.
        # A fixed denomination is also acceptable under "both".
        if denom_type == "both" and amount in allowed_decimals:
            return True, "", cleaned

        minimum = product.gift_card_min_amount
        maximum = product.gift_card_max_amount
        if minimum is not None and amount < minimum:
            return False, _("Minimum gift card amount is %(min)s.") % {"min": minimum}, None
        if maximum is not None and amount > maximum:
            return False, _("Maximum gift card amount is %(max)s.") % {"max": maximum}, None
        if minimum is None and maximum is None and denom_type == "both" and allowed_decimals:
            # "both" with no custom range configured behaves as "fixed".
            return False, _("That is not an available gift card amount."), None

        return True, "", cleaned

    @staticmethod
    def _json_safe_gift_card_data(cleaned):
        """
        Make validated data storable in a plain JSONField.

        DRF hands back a ``Decimal`` for ``amount`` and a ``datetime`` for
        ``scheduled_send_at``; neither is JSON-serialisable, and both fields are
        plain ``models.JSONField`` with no custom encoder. Writing them raw
        raises at add-to-cart — i.e. the customer cannot buy a gift card at all
        the moment they pick an amount or a delivery date.
        """
        out = dict(cleaned)
        if out.get("amount") is not None:
            out["amount"] = str(out["amount"])
        if out.get("scheduled_send_at") is not None:
            out["scheduled_send_at"] = out["scheduled_send_at"].isoformat()
        return out

    @staticmethod
    def _validate_customizations(
        product: Product, customizations: dict | None
    ) -> tuple[bool, str, dict | None]:
        """
        Validate product customizations and calculate prices.

        Args:
            product: Product instance
            customizations: Dict of customization values {option_id: value, ...}

        Returns:
            Tuple of (is_valid: bool, error_message: str, validated_customizations: Dict)
            validated_customizations format: {option_id: {'value': '...', 'calculated_price': '10.00'}}
        """
        # If no customizations provided
        if not customizations:
            # Check if product requires customizations
            if product.allow_customization:
                required_options = product.customization_options.filter(is_required=True)
                if required_options.exists():
                    return False, _("This product requires customization"), None
            return True, "", {}

        # Handle visual design editor customizations
        if "_design" in customizations:
            design_data = customizations["_design"]
            design_token = design_data.get("token")
            if not design_token:
                return False, _("Invalid design token"), None

            # Verify the design draft exists and is valid
            try:
                from django.utils import timezone

                from customizable_product.models import DesignDraft

                draft = DesignDraft.objects.get(
                    token=design_token,
                    product=product,
                    expires_at__gt=timezone.now(),
                )
                # Include the design pricing from the draft
                design_price = "0.00"
                if draft.pricing_breakdown:
                    design_price = str(draft.pricing_breakdown.get("total", "0.00"))

                validated = {
                    "_design": {
                        "token": str(design_token),
                        "surfaces_used": design_data.get("surfaces_used", []),
                        "element_counts": design_data.get("element_counts", {}),
                        "calculated_price": design_price,
                    }
                }
                return True, "", validated
            except Exception:
                return False, _("Design not found or expired"), None

        # Check if product allows customization
        if not product.allow_customization:
            return False, _("This product does not support customization"), None

        validated = {}

        # Get all customization options for the product
        options = {str(opt.id): opt for opt in product.customization_options.all()}

        # Validate each provided customization
        for option_id, value in customizations.items():
            option_id_str = str(option_id)

            # Check if option exists and belongs to this product
            if option_id_str not in options:
                return False, _("Invalid customization option"), None

            option = options[option_id_str]

            # Validate the value
            is_valid, error_msg = option.validate_value(value)
            if not is_valid:
                return (
                    False,
                    _("Customization '{name}': {error}").format(name=option.name, error=error_msg),
                    None,
                )

            # Calculate price for this customization
            base_price = product.price
            customization_price = option.calculate_price(value, base_price)

            # Store validated customization with calculated price
            validated[option_id_str] = {
                "value": value,
                "calculated_price": str(customization_price.amount),
            }

        # Check if all required options are provided
        for option_id_str, option in options.items():
            if option.is_required and option_id_str not in validated:
                return (
                    False,
                    _("Required customization '{name}' is missing").format(name=option.name),
                    None,
                )

        return True, "", validated

    @staticmethod
    def _check_stock_availability(
        product: Product,
        quantity: int,
        variant: ProductVariant | None = None,
        user=None,
        cart_item=None,
    ) -> tuple[bool, str]:
        """
        Check if sufficient stock is available using multi-location inventory.

        Args:
            product: Product instance
            quantity: Quantity requested
            variant: ProductVariant instance (optional)
            user: User instance to determine region (optional)
            cart_item: CartItem instance — if provided, the item's own
                       reservation is added back so it doesn't block itself

        Returns:
            Tuple of (is_available: bool, message: str)
        """
        if not product.track_inventory:
            return True, ""

        # Pre-order and backorder products are sold without on-hand stock, so
        # they bypass the quantity check entirely (no reservation is taken —
        # order placement records them as unallocated / backordered).
        if product.can_sell_without_stock():
            return True, ""

        from catalog.services import fulfillment_service

        # Get region from user if available
        region = None
        if user and hasattr(user, "sales_region"):
            region = user.sales_region

        availability = fulfillment_service.check_stock_availability(
            product=product, quantity=quantity, region=region, variant=variant
        )

        if not availability["available"]:
            # If this cart item already holds a reservation, that allocation
            # is "ours" and should not block an increase.
            if cart_item:
                from catalog.models import StockReservation

                own_reserved = sum(
                    r.quantity for r in StockReservation.objects.filter(cart_item=cart_item)
                ) + fulfillment_service.held_by_own_order(cart_item)
                if own_reserved > 0:
                    effective_qty = quantity - own_reserved
                    if effective_qty <= 0:
                        return True, ""
                    re_check = fulfillment_service.check_stock_availability(
                        product=product,
                        quantity=effective_qty,
                        region=region,
                        variant=variant,
                    )
                    if re_check["available"]:
                        return True, ""
            return False, _("Insufficient stock")

        return True, ""

    @staticmethod
    @transaction.atomic
    def _add_bundle_to_cart(
        cart: Cart,
        product: Product,
        quantity: int,
        customizations: dict | None,
        notes: str,
        unit_price,
        variant_selections: dict[int, int] | None = None,
        excluded_optional_items: list[int] | None = None,
    ) -> tuple[bool, str, CartItem | None]:
        """
        Add bundle product to cart by splitting it into components.
        Creates a parent CartItem for the bundle and child CartItems for each component.

        Args:
            cart: Cart instance
            product: Bundle Product instance
            quantity: Quantity of bundles to add
            customizations: Product customizations dict (optional)
            notes: Item notes (optional)
            unit_price: Price of the bundle
            variant_selections: Dict mapping bundle_item_id to variant_id for customer-selected variants
            excluded_optional_items: List of bundle_item_ids to exclude (for optional items customer doesn't want)

        Returns:
            Tuple of (success: bool, message: str, cart_item: CartItem)
        """

        # Normalize keys to int (JSON dict keys are always strings)
        variant_selections = {int(k): v for k, v in (variant_selections or {}).items()}
        excluded_optional_items = [int(x) for x in (excluded_optional_items or [])]

        # Get bundle components
        bundle_components = product.bundle_items.order_by("sort_order")

        if not bundle_components.exists():
            return False, _("Bundle has no components configured"), None

        # Validate variant selections for items that require customer selection
        for bundle_item in bundle_components:
            # Skip excluded optional items
            if bundle_item.id in excluded_optional_items:
                if not bundle_item.is_optional:
                    return (
                        False,
                        _("Cannot exclude non-optional bundle component: {name}").format(
                            name=bundle_item.component_product.name
                        ),
                        None,
                    )
                continue

            # Refuse bundles containing a gift card.
            #
            # The sales check only ever looked at the TOP-LEVEL product, so a
            # bundle with a gift card component slipped through it — and
            # create_gift_cards_for_order filters parent_bundle__isnull=True,
            # so the component is charged for and no card is ever minted.
            # Refusing is right rather than supporting it: bundled gift cards
            # are not a requested feature, and the current behaviour is
            # simply taking money for nothing.
            if bundle_item.component_product.product_type == "gift_card":
                return (
                    False,
                    _("Bundles cannot contain gift cards."),
                    None,
                )

            # Check if variant selection is required
            if bundle_item.allow_variant_selection:
                if bundle_item.component_product.product_type == "variable":
                    if bundle_item.id not in variant_selections:
                        return (
                            False,
                            _("Variant selection required for: {name}").format(
                                name=bundle_item.component_product.name
                            ),
                            None,
                        )
                    # Validate that the selected variant belongs to the product
                    selected_variant_id = variant_selections[bundle_item.id]
                    if not ProductVariant.objects.filter(
                        id=selected_variant_id,
                        product=bundle_item.component_product,
                        is_active=True,
                    ).exists():
                        return (
                            False,
                            _("Invalid variant selected for: {name}").format(
                                name=bundle_item.component_product.name
                            ),
                            None,
                        )

        # Check stock for all non-excluded components
        for bundle_item in bundle_components:
            # Skip excluded optional items
            if bundle_item.id in excluded_optional_items:
                continue

            component_quantity = bundle_item.quantity * quantity

            # Determine the variant to use (customer-selected or pre-configured)
            if bundle_item.allow_variant_selection and bundle_item.id in variant_selections:
                variant = ProductVariant.objects.get(id=variant_selections[bundle_item.id])
            else:
                variant = bundle_item.component_variant

            is_available, error_msg = CartService._check_stock_availability(
                product=bundle_item.component_product,
                quantity=component_quantity,
                variant=variant,
                user=cart.user,
            )
            if not is_available:
                return (
                    False,
                    _("Insufficient stock for bundle component: {name}").format(
                        name=bundle_item.component_product.name
                    ),
                    None,
                )

        # Calculate effective bundle price
        bundle_price = product.get_effective_bundle_price()

        # Store variant selections and excluded items in customizations for cart retrieval
        bundle_customizations = customizations.copy() if customizations else {}
        if variant_selections:
            bundle_customizations["_bundle_variant_selections"] = variant_selections
        if excluded_optional_items:
            bundle_customizations["_bundle_excluded_items"] = excluded_optional_items

        # JSON keys are strings. Compare what the database will return.
        bundle_customizations = json.loads(json.dumps(bundle_customizations, default=str))

        # The same bundle with other choices is another line
        for item in cart.items.filter(product=product, variant=None, parent_bundle=None):
            if item.customizations == bundle_customizations:
                updated, message = CartService.update_item(item, quantity=item.quantity + quantity)
                if not updated:
                    return False, message, None
                return True, _("Bundle quantity updated in cart"), item

        # Create parent cart item for the bundle
        parent_item = CartItem.objects.create(
            cart=cart,
            product=product,
            variant=None,
            quantity=quantity,
            unit_price=bundle_price,
            customizations=bundle_customizations,
            notes=notes,
            parent_bundle=None,
        )

        # Create new component cart items
        for bundle_item in bundle_components:
            # Skip excluded optional items
            if bundle_item.id in excluded_optional_items:
                continue

            # Determine the variant to use (customer-selected or pre-configured)
            if bundle_item.allow_variant_selection and bundle_item.id in variant_selections:
                variant = ProductVariant.objects.get(id=variant_selections[bundle_item.id])
                # Use variant price for customer-selected variants
                component_price = variant.get_price()
            else:
                variant = bundle_item.component_variant
                component_price = bundle_item.get_component_price()

            CartItem.objects.create(
                cart=cart,
                product=bundle_item.component_product,
                variant=variant,
                quantity=bundle_item.quantity * quantity,
                unit_price=component_price,
                parent_bundle=parent_item,
                customizations={},
                notes="",
            )

        message = _("Bundle added to cart")

        # Recalculate voucher and gift card discounts if any
        cart.recalculate_voucher_discounts()
        CartService._sync_checkout_session(cart)

        return True, message, parent_item

    @staticmethod
    def _validate_configuration(
        product: Product,
        configuration: dict[int, list[int]],
    ) -> tuple[bool, str, list]:
        """
        Validate a configurator configuration dict.

        Args:
            product: Configurable product instance
            configuration: {slot_id: [option_id, ...]}

        Returns:
            Tuple of (is_valid, error_message, resolved_options)
            resolved_options: list of (ConfigurationSlotOption, variant_or_none) tuples
        """
        slots = product.configuration_slots.prefetch_related("options").all()
        slot_map = {slot.pk: slot for slot in slots}

        # Normalize configuration keys to integers (JSON sends string keys)
        configuration = {int(k): v for k, v in configuration.items()}

        resolved_options = []

        # Check required slots are filled
        for slot in slots:
            selected_ids = configuration.get(slot.pk, [])
            if slot.is_required and not selected_ids:
                return (
                    False,
                    _("Required slot '{name}' has no selection.").format(name=slot.name),
                    [],
                )

            if selected_ids:
                # Validate selection count
                if len(selected_ids) < slot.min_selections:
                    return (
                        False,
                        _("Slot '{name}' requires at least {min} selection(s).").format(
                            name=slot.name, min=slot.min_selections
                        ),
                        [],
                    )
                if len(selected_ids) > slot.max_selections:
                    return (
                        False,
                        _("Slot '{name}' allows at most {max} selection(s).").format(
                            name=slot.name, max=slot.max_selections
                        ),
                        [],
                    )

        # Validate each selected option exists and belongs to the right slot
        all_selected_options = []
        for slot_id, option_ids in configuration.items():
            slot_id = int(slot_id)
            if slot_id not in slot_map:
                return False, _("Invalid slot ID: {id}").format(id=slot_id), []

            slot = slot_map[slot_id]
            valid_option_ids = set(slot.options.values_list("id", flat=True))

            for option_id in option_ids:
                option_id = int(option_id)
                if option_id not in valid_option_ids:
                    return (
                        False,
                        _("Option {opt_id} is not valid for slot '{slot}'.").format(
                            opt_id=option_id, slot=slot.name
                        ),
                        [],
                    )

                option = slot.options.get(pk=option_id)
                all_selected_options.append(option)
                resolved_options.append((option, option.option_variant))

        # Validate compatibility rules
        rules = CompatibilityRule.objects.filter(configurable_product=product).prefetch_related(
            "compatible_options"
        )

        selected_option_ids = {opt.pk for opt in all_selected_options}

        for rule in rules:
            if rule.source_option_id not in selected_option_ids:
                continue  # Rule not relevant (source not selected)

            # Get what's selected in the target slot
            target_slot_id = rule.target_slot_id
            selected_in_target = {int(oid) for oid in configuration.get(target_slot_id, [])}

            if not selected_in_target:
                continue  # Nothing selected in target slot

            compatible_ids = set(rule.compatible_options.values_list("id", flat=True))

            if rule.rule_type == "requires":
                # All selected options in target must be in the compatible set
                invalid = selected_in_target - compatible_ids
                if invalid:
                    return (
                        False,
                        _(
                            "Incompatible selection in slot '{slot}'. Some options are not compatible with your other choices."
                        ).format(slot=rule.target_slot.name),
                        [],
                    )
            elif rule.rule_type == "excludes":
                # No selected options in target may be in the excluded set
                excluded = selected_in_target & compatible_ids
                if excluded:
                    return (
                        False,
                        _(
                            "Excluded selection in slot '{slot}'. Some options conflict with your other choices."
                        ).format(slot=rule.target_slot.name),
                        [],
                    )

        return True, "", resolved_options

    @staticmethod
    def _calculate_configurable_price(
        product: Product,
        resolved_options: list,
    ):
        """
        Calculate the total price for a configurable product.

        Args:
            product: Configurable product instance
            resolved_options: list of (ConfigurationSlotOption, variant_or_none) tuples

        Returns:
            Money amount
        """
        from djmoney.money import Money

        strategy = product.configurator_pricing_strategy

        if strategy == "fixed":
            return product.price

        elif strategy == "base_plus_adjustments":
            base = product.configurator_base_price or product.price
            total = base.amount if hasattr(base, "amount") else Decimal(str(base))
            currency = base.currency if hasattr(base, "currency") else get_default_currency()
            for option, _variant in resolved_options:
                adj = option.price_adjustment
                if adj:
                    total += adj.amount if hasattr(adj, "amount") else Decimal(str(adj))
            return Money(total, currency)

        else:  # components_sum
            total = Decimal("0.00")
            currency = get_default_currency()
            for option, variant in resolved_options:
                price = variant.get_price() if variant else option.option_product.price
                if price:
                    total += (
                        price.amount if hasattr(price, "amount") else Decimal(str(price))
                    ) * option.quantity
                    currency = price.currency if hasattr(price, "currency") else currency
            return Money(total, currency)

    @staticmethod
    @transaction.atomic
    def _add_configurable_to_cart(
        cart: Cart,
        product: Product,
        quantity: int,
        configuration: dict[int, list[int]],
        notes: str,
        channel: str = "web",
        warehouse=None,
        preset_id: int | None = None,
    ) -> tuple[bool, str, CartItem | None]:
        """
        Add configurable product to cart with selected component options.
        Creates a parent CartItem for the configurable product and child CartItems
        for each selected component option.

        Args:
            cart: Cart instance
            product: Configurable Product instance
            quantity: Quantity of configured products to add
            configuration: Dict mapping slot_id to list of selected option_ids
            notes: Item notes
            channel: 'web' or 'pos'
            warehouse: Preferred warehouse (optional)
            preset_id: ID of preset used as starting point (optional, for metadata)

        Returns:
            Tuple of (success, message, cart_item)
        """
        # Validate the configuration
        is_valid, error_msg, resolved_options = CartService._validate_configuration(
            product, configuration
        )
        if not is_valid:
            return False, error_msg, None

        # Check stock for all component options
        for option, variant in resolved_options:
            component_qty = option.quantity * quantity
            is_available, stock_error = CartService._check_stock_availability(
                product=option.option_product,
                quantity=component_qty,
                variant=variant,
                user=cart.user,
            )
            if not is_available:
                return (
                    False,
                    _("Insufficient stock for component: {name}").format(
                        name=option.option_product.name
                    ),
                    None,
                )

        # Calculate price
        unit_price = CartService._calculate_configurable_price(product, resolved_options)

        # Store configuration metadata in customizations
        config_metadata = {
            "_configuration": {str(k): v for k, v in configuration.items()},
        }
        if preset_id:
            config_metadata["_preset_id"] = preset_id

        # Create parent cart item
        parent_item = CartItem.objects.create(
            cart=cart,
            product=product,
            variant=None,
            quantity=quantity,
            unit_price=unit_price,
            customizations=config_metadata,
            notes=notes,
            parent_bundle=None,
        )

        # Create child cart items for each selected component
        for option, variant in resolved_options:
            component_qty = option.quantity * quantity

            component_price = variant.get_price() if variant else option.option_product.price

            child_item = CartItem.objects.create(
                cart=cart,
                product=option.option_product,
                variant=variant,
                quantity=component_qty,
                unit_price=component_price,
                parent_bundle=parent_item,
                customizations={},
                notes="",
            )

            # Reserve stock for each component
            try:
                StockReservationService.reserve_stock(
                    cart_item=child_item,
                    quantity=component_qty,
                    channel=channel,
                    warehouse=warehouse,
                    region=CartService._get_user_region(cart.user) if not warehouse else None,
                )
            except Exception:
                pass  # Reservation is best-effort

        # Recalculate voucher and gift card discounts
        cart.recalculate_voucher_discounts()
        CartService._sync_checkout_session(cart)

        return True, _("Configured product added to cart"), parent_item

    @staticmethod
    def get_or_create_cart(user=None, session_key=None) -> Cart:
        """
        Get or create a cart for user or session

        Args:
            user: User instance (optional)
            session_key: Session key for anonymous users (optional)

        Returns:
            Cart instance
        """
        if user and user.is_authenticated:
            # A user may have multiple carts: the regular shopping cart
            # (session_key IS NULL) plus isolated checkout carts created
            # by license_checkout / marketplace_checkout / developer_portal
            # (each holds its own OneToOne CheckoutSession). The "regular"
            # cart is the one with session_key IS NULL; that's what we
            # look up here. Concurrent first-page-loads can still race and
            # create duplicates of the regular cart — guard with
            # select_for_update + atomic, and self-heal if any exist.
            with transaction.atomic():
                carts = CartService._lock_carts(
                    Cart.objects.filter(user=user, session_key__isnull=True)
                )
                if not carts:
                    cart = Cart.objects.create(user=user, session_key=None)
                elif len(carts) == 1:
                    cart = carts[0]
                else:
                    cart = CartService._merge_duplicate_carts(carts)
        elif session_key:
            # Use select_for_update + atomic block to serialize concurrent
            # requests for the same session. Without this, two parallel page
            # loads can both miss the existing cart and both create a new one,
            # leaving duplicates that bounce non-deterministically on later
            # reads (see _merge_duplicate_carts).
            from django.db import IntegrityError

            with transaction.atomic():
                carts = CartService._lock_carts(
                    Cart.objects.filter(session_key=session_key, user=None)
                )
                if not carts:
                    # select_for_update cannot lock a row that does not exist
                    # yet, so two first-touch requests on a brand-new guest
                    # session (the storefront fires several cart/checkout API
                    # calls at once on load) can both reach here and both
                    # INSERT — the loser hit the partial unique constraint and
                    # 500'd. Create inside a savepoint; on the race, adopt the
                    # winner's cart instead of erroring.
                    try:
                        with transaction.atomic():
                            cart = Cart.objects.create(
                                session_key=session_key,
                                user=None,
                            )
                    except IntegrityError:
                        cart = (
                            Cart.objects.filter(session_key=session_key, user=None)
                            .order_by("-updated_at", "-id")
                            .first()
                        )
                        if cart is None:
                            raise
                elif len(carts) == 1:
                    cart = carts[0]
                else:
                    # Self-heal pre-existing duplicates (from before the
                    # partial unique constraint was added). Merge into the
                    # row with the most items so we don't lose any.
                    cart = CartService._merge_duplicate_carts(carts)
        else:
            raise ValueError(_("Either user or session_key must be provided"))

        CartService.sync_cart_currency(cart)
        return cart

    @staticmethod
    def find_cart(request) -> Cart | None:
        """
        Find the cart get_or_create_cart uses for this visitor, without creating one.

        Looked up any other way, a checkout step can get another of the visitor's carts.
        """
        if request.user.is_authenticated:
            carts = Cart.objects.filter(user=request.user, session_key__isnull=True)
        elif request.session.session_key:
            carts = Cart.objects.filter(user=None, session_key=request.session.session_key)
        else:
            return None
        return carts.order_by("-updated_at", "-id").first()

    @staticmethod
    def sync_cart_currency(cart: Cart) -> bool:
        """Reprice items whose stored currency differs from the cart's.

        Items get stranded in a stale currency when the shopper switches
        display currency mid-session, or when an add-to-cart path stores a
        product-currency price into a cart operating in another currency.
        Mixed-currency items make every Money aggregation on the cart raise
        TypeError, which breaks the cart and checkout APIs.

        Plain product/variant items are repriced through the normal pricing
        path (respects fixed per-currency prices and charming rules).
        Derived prices (bundles, configurator, customizations,
        subscriptions) are converted from the line's immutable
        `base_unit_price` anchor in a single hop — never from the previous
        converted value, which would let repeated currency toggles
        accumulate spread/rounding drift in the customer's favour. All
        conversions go through ExchangeRateService.convert so the
        merchant's FX markup applies uniformly. Items that cannot be
        converted are left unchanged and logged, and the failing currency
        pair is negative-cached briefly so a stranded cart doesn't hammer
        rate providers on every request.

        Returns True when any item was repriced.
        """
        from django.core.cache import cache
        from djmoney.money import Money

        from exchange_rates.services.exchange_service import ExchangeRateService

        target = str(cart.effective_currency)
        # Cheap pre-check; the common case is "nothing to do"
        if not cart.items.exclude(unit_price_currency=target).exists():
            return False

        from membership.pricing import resolve_access_context

        access_ctx = resolve_access_context(getattr(cart, "user", None))
        service = ExchangeRateService()
        repriced = False
        with transaction.atomic():
            CartService._lock_checkout(cart)
            # Lock item rows so concurrent currency switches serialise
            # (of="self": FOR UPDATE can't target the nullable variant join)
            items = list(
                cart.items.select_for_update(of=("self",)).select_related("product", "variant")
            )
            for item in items:
                source = str(item.unit_price.currency)
                if source == target:
                    continue
                fail_key = f"cart_fx_sync_fail:{source}:{target}"
                if cache.get(fail_key):
                    continue  # known-unavailable pair; retry after TTL
                try:
                    # MoneyField stores amount + currency in separate columns;
                    # update_fields must name both or the currency won't save
                    update_fields = ["unit_price", "unit_price_currency"]
                    # Seed the anchor for rows created before base_unit_price
                    # existed: the stored price/customizations are the best
                    # available as-priced values at that point.
                    if item.base_unit_price is None:
                        item.base_unit_price = item.unit_price
                        update_fields += ["base_unit_price", "base_unit_price_currency"]
                    base = item.base_unit_price
                    base_currency = str(base.currency)

                    simple = (
                        not item.customizations
                        and item.parent_bundle_id is None
                        and item.subscription_plan_id is None
                        and item.product.product_type not in ("bundle", "configurable")
                    )
                    if simple:
                        # Canonical recompute from the product/variant price —
                        # member-aware, so a currency switch can't silently reset a
                        # member's line to the public price (display != charge).
                        if item.variant_id is None:
                            new_price = item.product.get_member_price_in_currency(
                                target, access_ctx
                            )
                        else:
                            new_price = item.variant.get_member_price(access_ctx)
                        if str(new_price.currency) != target:
                            # Pricing path couldn't produce the target currency
                            # (e.g. multi-currency disabled) — convert.
                            new_price = Money(
                                service.convert(new_price.amount, str(new_price.currency), target),
                                target,
                            )
                    elif base_currency == target:
                        # Round trip back to the anchor currency: exact restore
                        new_price = base
                    else:
                        new_price = Money(
                            Decimal(service.convert(base.amount, base_currency, target)).quantize(
                                Decimal("0.01")
                            ),
                            target,
                        )
                    if not simple and item.customizations:
                        if CartService._sync_customization_prices(
                            item, base_currency, target, service
                        ):
                            update_fields.append("customizations")
                    item.unit_price = new_price
                except Exception:
                    cache.set(fail_key, True, 300)
                    logger.exception(
                        "Could not reprice cart item %s from %s to %s", item.id, source, target
                    )
                    continue
                item.save(update_fields=update_fields)
                repriced = True
        return repriced

    @staticmethod
    def _sync_customization_prices(item, base_currency, target, service) -> bool:
        """Convert each customization's calculated_price from its anchored base.

        Seeds `calculated_price_base` (in the line's base currency) the first
        time through, then always converts base → target in one hop. Only
        rescales numeric values — never reshapes the payload, which is
        validated exclusively by _validate_customizations at add time.
        """
        changed = False
        for data in item.customizations.values():
            if not isinstance(data, dict) or "calculated_price" not in data:
                continue
            if "calculated_price_base" not in data:
                data["calculated_price_base"] = str(data["calculated_price"])
            base_amount = Decimal(str(data["calculated_price_base"]))
            if base_currency == target:
                data["calculated_price"] = str(base_amount)
            else:
                data["calculated_price"] = str(
                    Decimal(service.convert(base_amount, base_currency, target)).quantize(
                        Decimal("0.01")
                    )
                )
            changed = True
        return changed

    @staticmethod
    def _lock_carts(carts) -> list[Cart]:
        """Lock a visitor's carts, newest first. If there are several, they will be merged."""
        ids = list(carts.values_list("pk", flat=True))
        if len(ids) > 1:
            # Merging changes them, so this comes first. See _lock_checkout.
            from ..models import CheckoutSession

            sessions = CheckoutSession.objects.filter(cart__in=ids)
            list(sessions.select_for_update(of=("self",)).order_by("pk"))
        return list(carts.select_for_update().order_by("-updated_at", "-id"))

    @staticmethod
    def _merge_lines(line: CartItem, into: CartItem) -> None:
        """Add a cart line to an equal one, with its components and reserved units."""
        pairs = [(line, into)]
        for part in line.component_items.all():
            same = into.component_items.filter(product=part.product, variant=part.variant).first()
            if same:
                pairs.append((part, same))
        for source, target in pairs:
            StockReservationService.release_reservation(source)
            target.quantity += source.quantity
            target.save(update_fields=["quantity", "updated_at"])
        line.delete()  # CASCADEs to its components
        for _source, target in pairs:
            try:
                StockReservationService.reserve_stock(target, target.quantity)
            except Exception:
                logger.exception("Could not reserve stock for cart item %s", target.pk)

    @staticmethod
    def _move_voucher_notices(source: Cart, target: Cart) -> None:
        """Carry notices about vouchers taken off ``source`` over to ``target``."""
        notices = source.pop_voucher_notices()
        if notices:
            target._keep_voucher_notices(notices)

    @staticmethod
    def _merge_duplicate_carts(carts: list[Cart]) -> Cart:
        """
        Merge a list of duplicate Cart rows into one keeper.

        Keeper = cart with the most items (then highest id). Items from losers
        are reassigned or quantity-merged into the keeper, vouchers are
        preserved when not already present on the keeper, then loser carts
        are deleted. Must be called inside an outer transaction.
        """
        keeper = max(carts, key=lambda c: (c.items.count(), c.id))
        losers = [c for c in carts if c.id != keeper.id]

        for loser in losers:
            # Move/merge each item from loser into keeper
            for item in list(loser.items.all()):
                if item.parent_bundle_id is not None:
                    # Children follow their parent on cart= reassignment
                    continue
                match = None
                # Each gift card has its own recipient, and each booking its own time
                if item.product.product_type != "gift_card" and not item.booking_data:
                    for existing in keeper.items.filter(
                        product=item.product,
                        variant=item.variant,
                        parent_bundle__isnull=True,
                        is_subscription=item.is_subscription,
                        subscription_plan=item.subscription_plan,
                    ):
                        if existing.customizations == item.customizations:
                            match = existing
                            break
                if match:
                    CartService._merge_lines(item, match)
                else:
                    # Move parent and any children to keeper
                    CartItem.objects.filter(parent_bundle=item).update(cart=keeper)
                    item.cart = keeper
                    item.save(update_fields=["cart", "updated_at"])

            # Preserve vouchers not already on keeper. Gift cards are not cart
            # state any more — they are tendered against a CheckoutSession, so
            # there is nothing on the cart to carry over.
            for v in loser.applied_vouchers.all():
                if not keeper.applied_vouchers.filter(voucher=v.voucher).exists():
                    v.cart = keeper
                    v.save(update_fields=["cart"])

            # Notices not yet shown are for the same customer: keep them
            CartService._move_voucher_notices(loser, keeper)
            loser.delete()

        # Vouchers from two carts may not go together, and the keeper's customer
        # may not qualify for one applied to the other: check them all again.
        keeper.recalculate_voucher_discounts(customer=keeper.user)
        keeper.save(update_fields=["updated_at"])
        return keeper

    @staticmethod
    def _unit_price_now(
        cart, product, variant, access_ctx, pricing_tier=None, subscription_plan=None, currency=None
    ):
        """
        What one of this product costs in this cart now, as add_item charges it.

        The member-aware effective (sale) price in the cart's currency (or
        ``currency``), less a subscription tier's "Subscribe & Save" discount.
        Placement prices the cart again with this, so a price changed since adding
        is never charged stale. A subscription plan with a trial costs its trial price
        here (``subscription_plan``): the first full cycle is charged when the trial ends.
        """

        from subscriptions.trials import checkout_unit_price, cycle_unit_price

        # Important: use the *member-aware effective* price. The get_member_price*
        # wrappers return the public effective (sale) price for non-members, so
        # anonymous carts are unchanged; for an active member they apply the tier
        # discount. This is the authoritative charged price — it must equal what
        # the storefront shows, which resolves through the same methods.
        cart_currency = str(currency or cart.effective_currency)
        if cart_currency != str(product.price.currency):
            if variant:
                unit_price = variant.get_member_price_in_currency(cart_currency, access_ctx)
            else:
                unit_price = product.get_member_price_in_currency(cart_currency, access_ctx)
        elif variant:
            unit_price = variant.get_member_price(access_ctx)
        else:
            unit_price = product.get_member_price(access_ctx)

        # Subscription lines carry the plan tier's "Subscribe & Save" discount
        # from the very first cycle, so the checkout order matches every renewal
        # (the fallback billing engine prices renewals via the same tier
        # discount). We apply discount_percentage to the currency-correct
        # effective price rather than PlanPricingTier.calculate_price(), which
        # returns the product's base currency and would break a multi-currency
        # cart total.
        unit_price = cycle_unit_price(unit_price, pricing_tier)
        if subscription_plan is not None:
            unit_price = checkout_unit_price(subscription_plan, unit_price)
        return unit_price

    @staticmethod
    def _in_cart_currency(cart: Cart, price):
        """A price in the cart's currency, converted at the current rate, or None without a rate."""
        from djmoney.money import Money

        from exchange_rates.services.exchange_service import ExchangeRateService

        target = str(cart.effective_currency)
        try:
            amount = ExchangeRateService().convert(price.amount, str(price.currency), target)
            return Money(Decimal(str(amount)), target)
        except Exception:
            logger.exception("No rate to price a cart line from %s to %s", price.currency, target)
            return None

    @staticmethod
    def reprice(cart: Cart) -> list[str]:
        """
        Price the cart's lines again as add_item would now, and update those that changed.

        A line keeps the price it was added at until the cart changes, so a price
        raised since then was charged at the old one. Lines priced from what the
        customer chose are left as they are: bookings, gift card amounts, bundles
        and configured products. When anything changed, the vouchers are worked out
        again and the customer is told (see Cart.pop_voucher_notices).

        Returns:
            The names of the products whose price changed.
        """
        from djmoney.money import Money

        from membership.pricing import resolve_access_context

        access_ctx = resolve_access_context(cart.user)
        cent = Decimal("0.01")
        changed = []
        lines = cart.items.filter(parent_bundle__isnull=True).select_related(
            "product", "variant", "pricing_tier"
        )
        for item in lines:
            product = item.product
            if item.booking_data or product.product_type in ("bundle", "configurable", "gift_card"):
                continue
            try:
                now = CartService._unit_price_now(
                    cart,
                    product,
                    item.variant,
                    access_ctx,
                    item.pricing_tier if item.is_subscription else None,
                    item.subscription_plan if item.is_subscription else None,
                )
            except Exception:
                logger.exception("Could not price cart line %s again", item.pk)
                continue
            if str(now.currency) != str(cart.effective_currency):
                now = CartService._in_cart_currency(cart, now)
                if now is None:
                    # No rate to convert at: sync_cart_currency's job. The line is
                    # reported as changed so checkout stops and the customer looks
                    # again, rather than paying a price that could not be checked.
                    changed.append(product.name)
                    continue
            now = Money(now.amount.quantize(cent), now.currency)
            was = item.unit_price
            if was is not None and str(was.currency) == str(now.currency):
                if was.amount.quantize(cent) == now.amount:
                    continue
            item.unit_price = now
            # The anchor a currency switch converts from keeps its currency: a
            # customised line's customisation anchors are in it too. So it is
            # priced again in that currency, not replaced by the cart's.
            anchor = item.base_unit_price
            if anchor is None or str(anchor.currency) == str(now.currency):
                item.base_unit_price = now
            else:
                try:
                    in_anchor = CartService._unit_price_now(
                        cart,
                        product,
                        item.variant,
                        access_ctx,
                        item.pricing_tier if item.is_subscription else None,
                        item.subscription_plan if item.is_subscription else None,
                        currency=str(anchor.currency),
                    )
                    if str(in_anchor.currency) == str(anchor.currency):
                        item.base_unit_price = Money(
                            in_anchor.amount.quantize(cent), in_anchor.currency
                        )
                except Exception:
                    logger.exception("Could not price cart line %s in its anchor currency", item.pk)
            item.save(
                update_fields=[
                    "unit_price",
                    "unit_price_currency",
                    "base_unit_price",
                    "base_unit_price_currency",
                    "updated_at",
                ]
            )
            changed.append(product.name)

        if changed:
            cart.recalculate_voucher_discounts()
            cart._keep_voucher_notices([str(PRICES_CHANGED)])
            CartService._sync_checkout_session(cart)
        return changed

    @staticmethod
    @transaction.atomic
    def add_item(
        cart: Cart,
        product_id: int,
        quantity: int = 1,
        variant_id: int | None = None,
        customizations: dict | None = None,
        notes: str = "",
        variant_selections: dict[int, int] | None = None,
        excluded_optional_items: list[int] | None = None,
        channel: str = "web",
        warehouse: Any | None = None,
        configuration: dict[int, list[int]] | None = None,
        preset_id: int | None = None,
        booking_data: dict | None = None,
        gift_card_data: dict | None = None,
        is_subscription: bool = False,
        subscription_plan=None,
        pricing_tier=None,
        payment_token=None,
        customer_currency: str | None = None,
    ) -> tuple[bool, str, CartItem | None]:
        """
        Add item to cart

        Args:
            cart: Cart instance
            product_id: Product ID
            quantity: Quantity to add
            variant_id: Product variant ID (optional)
            customizations: Product customizations dict (optional)
            notes: Item notes (optional)
            variant_selections: Dict mapping bundle_item_id to variant_id for customer-selected variants (optional)
            excluded_optional_items: List of bundle_item_ids to exclude (for optional items customer doesn't want)
            configuration: Dict mapping slot_id to list of option_ids (for configurable products)
            preset_id: Configuration preset ID used as starting point (optional)
            is_subscription: Whether this is a subscription purchase
            subscription_plan: SubscriptionPlan instance (required if is_subscription)
            pricing_tier: PlanPricingTier instance (required if is_subscription)
            payment_token: PaymentToken instance (required if is_subscription)

        Returns:
            Tuple of (success: bool, message: str, cart_item: CartItem)
        """
        CartService._lock_checkout(cart)

        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return False, _("Product not found"), None

        # Only what the store sells through this channel: published, not deleted, and
        # not kept for the other channel. Bundle and configurator parts are added below
        # without coming through here, so a hidden or till-only part still sells as one.
        if not product.sellable_on(channel):
            return False, _("This product is no longer available"), None

        # Gift card sales are live as of P2.3 (the issuance receiver in
        # catalog/signals.py mints and delivers the card once payment clears).
        # The blanket refusal that stood here through R1/P2.2 is gone; what
        # replaces it is validation, because a gift card line carries details
        # that reach a third party and set a face value.
        #
        # Validated in the SERVICE, not only in the DRF serializer: POS calls
        # add_item directly (pos_api/views/cart.py) and would otherwise bypass
        # every check below.
        if product.product_type == "gift_card":
            ok, msg, gift_card_data = CartService._validate_gift_card_data(product, gift_card_data)
            if not ok:
                return False, msg, None

        # Check product dependencies
        from catalog.services.dependency_service import check_hard_dependencies

        deps_satisfied, blocking_deps = check_hard_dependencies(
            product=product,
            user=cart.user,
            cart=cart,
        )
        if not deps_satisfied:
            if not cart.user or not cart.user.is_authenticated:
                return False, _("You must be logged in to purchase this product."), None
            dep = blocking_deps[0]
            msg = dep.customer_message or _(
                'This product requires you to own "%(required)s" first.'
            ) % {"required": dep.required_product.name}
            return False, msg, None

        # Membership purchase gate (authoritative). A members-only product — by its
        # own policy or the store-wide default — refuses a non-qualifying shopper
        # here, the one layer the API and POS both pass through. is_purchasable
        # fails CLOSED, so a transient resolution error blocks this add rather than
        # leaking a members-only purchase.
        from membership.pricing import is_purchasable, resolve_access_context

        access_ctx = resolve_access_context(cart.user)
        if not is_purchasable(product, access_ctx):
            if not cart.user or not cart.user.is_authenticated:
                return False, _("Please log in as a member to purchase this item."), None
            return False, _("This item is available to members only."), None

        variant = None
        if variant_id:
            try:
                variant = ProductVariant.objects.get(id=variant_id, product=product, is_active=True)
            except ProductVariant.DoesNotExist:
                return False, _("Product variant not found"), None

        # Handle configurable products early — stock is checked per-component
        if product.product_type == "configurable":
            if not configuration:
                return False, _("Configuration is required for configurable products"), None
            return CartService._add_configurable_to_cart(
                cart=cart,
                product=product,
                quantity=quantity,
                configuration=configuration,
                notes=notes,
                channel=channel,
                warehouse=warehouse,
                preset_id=preset_id,
            )

        # Validate customizations if provided
        is_valid, error_msg, validated_customizations = CartService._validate_customizations(
            product=product, customizations=customizations
        )
        if not is_valid:
            return False, error_msg, None

        # Check stock availability using multi-location inventory
        is_available, error_msg = CartService._check_stock_availability(
            product=product, quantity=quantity, variant=variant, user=cart.user
        )
        if not is_available:
            return False, error_msg, None

        # Get unit price — use customer's currency when multi-currency is enabled
        from core.utils import get_default_currency

        # If cart has no currency yet, set it from the customer's preference
        # or fall back to store default
        if not cart.currency:
            from core.models import SiteSettings

            settings = SiteSettings.get_settings()
            if settings.enable_multi_currency and customer_currency:
                # Display-only mode: cart always operates in base currency
                if getattr(settings, "multi_currency_checkout_mode", "full") == "display_only":
                    cart.currency = settings.default_currency
                else:
                    cart.currency = customer_currency
            else:
                cart.currency = get_default_currency()
            cart.save(update_fields=["currency"])

        # Get price in the cart's operating currency (see _unit_price_now).
        # access_ctx was resolved for the purchase gate above; reuse it.
        unit_price = CartService._unit_price_now(
            cart,
            product,
            variant,
            access_ctx,
            pricing_tier if is_subscription else None,
            subscription_plan if is_subscription else None,
        )

        # Handle bundle products - split into components
        if product.product_type == "bundle":
            return CartService._add_bundle_to_cart(
                cart=cart,
                product=product,
                quantity=quantity,
                customizations=validated_customizations,
                notes=notes,
                unit_price=unit_price,
                variant_selections=variant_selections,
                excluded_optional_items=excluded_optional_items,
            )

        # Booking products are never merged — each booking is a unique time slot
        if booking_data:
            # Calculate the real booking price (per-night, rules, surcharges)
            # instead of using raw product.price
            booking_unit_price = unit_price
            enriched_booking_data = dict(booking_data)
            try:
                from datetime import datetime as _dt

                from catalog.services.booking_service import BookingAvailabilityService

                _start = _dt.fromisoformat(booking_data["start_datetime"].replace("Z", "+00:00"))
                _end = _dt.fromisoformat(booking_data["end_datetime"].replace("Z", "+00:00"))
                _resource_id = booking_data.get("resource_id")
                _persons = booking_data.get("persons")
                calc_total, breakdown = (
                    BookingAvailabilityService.calculate_booking_price_with_breakdown(
                        product, _start, _end, _resource_id, _persons
                    )
                )
                from djmoney.money import Money

                booking_unit_price = Money(calc_total, unit_price.currency)
                # Sanitize breakdown for JSON storage (Decimal → str)
                enriched_booking_data["price_breakdown"] = json.loads(
                    json.dumps(breakdown, default=str)
                )
            except Exception:
                pass  # Fall back to raw product.price if calculation fails

            cart_item = CartItem.objects.create(
                cart=cart,
                product=product,
                variant=variant,
                quantity=quantity,
                unit_price=booking_unit_price,
                customizations=validated_customizations,
                notes=notes,
                booking_data=enriched_booking_data,
            )
            cart.recalculate_voucher_discounts()
            CartService._sync_checkout_session(cart)
            return True, _("Booking added to cart"), cart_item

        # Gift card lines are never merged either, for the same reason bookings
        # are not: each one carries details unique to it.
        #
        # Merging is actively wrong here. Buy a card for alice@ and another for
        # bob@ from the same product and the merge below would collapse them
        # into one line at quantity 2 carrying ONE recipient — so alice gets
        # both cards and bob gets nothing, having been charged.
        if product.product_type == "gift_card":
            # Face value drives the line price, and must be applied HERE rather
            # than beside validation above: the general pricing block in between
            # recomputes unit_price from the product/variant and would discard
            # the customer's chosen denomination, charging product.price while
            # the admin promised a choice of amounts.
            if (gift_card_data or {}).get("amount") is not None:
                from djmoney.money import Money

                unit_price = Money(Decimal(str(gift_card_data["amount"])), cart.effective_currency)

            cart_item = CartItem.objects.create(
                cart=cart,
                product=product,
                variant=variant,
                quantity=quantity,
                unit_price=unit_price,
                customizations=validated_customizations,
                notes=notes,
                gift_card_data=CartService._json_safe_gift_card_data(gift_card_data or {}),
            )
            cart.recalculate_voucher_discounts()
            CartService._sync_checkout_session(cart)
            return True, _("Gift card added to cart"), cart_item

        # Check if identical item (same product, variant, AND customizations) already exists in cart
        existing_filter = CartItem.objects.filter(
            cart=cart,
            product=product,
            variant=variant,
            parent_bundle__isnull=True,  # Only match standalone items, not bundle components
        )

        # Subscription items should not merge with one-time items (or different plans)
        if is_subscription:
            existing_filter = existing_filter.filter(
                is_subscription=True,
                subscription_plan=subscription_plan,
            )
        else:
            existing_filter = existing_filter.filter(is_subscription=False)

        # Find item with matching customizations
        cart_item = None
        for item in existing_filter:
            if item.customizations == validated_customizations:
                cart_item = item
                break

        if cart_item:
            # Update existing item with matching customizations
            cart_item.quantity += quantity

            # Check stock again for updated quantity using multi-location inventory
            is_available, error_msg = CartService._check_stock_availability(
                product=product,
                quantity=cart_item.quantity,
                variant=variant,
                user=cart.user,
                cart_item=cart_item,
            )
            if not is_available:
                return False, _("Insufficient stock for requested quantity"), None

            cart_item.save()
            message = _("Cart item quantity updated")
        else:
            # Create new cart item
            create_kwargs = {
                "cart": cart,
                "product": product,
                "variant": variant,
                "quantity": quantity,
                "unit_price": unit_price,
                "customizations": validated_customizations,
                "notes": notes,
            }
            if booking_data:
                create_kwargs["booking_data"] = booking_data
            if is_subscription:
                create_kwargs.update(
                    is_subscription=True,
                    subscription_plan=subscription_plan,
                    pricing_tier=pricing_tier,
                    payment_token=payment_token,
                )
            cart_item = CartItem.objects.create(**create_kwargs)
            message = _("Item added to cart")

        # Reserve stock for this cart item (non-blocking — checkout still validates)
        try:
            StockReservationService.reserve_stock(
                cart_item=cart_item,
                quantity=cart_item.quantity,
                channel=channel,
                warehouse=warehouse,
                region=CartService._get_user_region(cart.user) if not warehouse else None,
            )
        except Exception:
            pass  # Reservation is best-effort; checkout does final validation

        # Recalculate voucher and gift card discounts if any
        cart.recalculate_voucher_discounts()

        # Sync checkout session totals
        CartService._sync_checkout_session(cart)

        return True, message, cart_item

    @staticmethod
    @transaction.atomic
    def update_item(
        cart_item: CartItem,
        quantity: int | None = None,
        customizations: dict | None = None,
        notes: str | None = None,
        channel: str = "web",
    ) -> tuple[bool, str]:
        """
        Update cart item

        Args:
            cart_item: CartItem instance
            quantity: New quantity (if 0, item will be removed)
            customizations: Updated customizations dict
            notes: Updated notes
            channel: 'web' or 'pos' — used for reservation TTL

        Returns:
            Tuple of (success: bool, message: str)
        """
        CartService._lock_checkout(cart_item.cart_id)

        # Guard: reject direct updates on child/component items
        if quantity is not None and cart_item.parent_bundle is not None:
            return False, _(
                "Component quantities cannot be changed directly. Update the parent product instead."
            )

        components = []  # with their new quantities

        if quantity is not None:
            if quantity == 0:
                return CartService.remove_item(cart_item)

            # Check stock using multi-location inventory
            # Skip parent stock check for configurable/bundle products — their
            # stock is tracked through component products, checked in cascade below
            if cart_item.product.product_type not in ("configurable", "bundle"):
                is_available, error_msg = CartService._check_stock_availability(
                    product=cart_item.product,
                    quantity=quantity,
                    variant=cart_item.variant,
                    user=cart_item.cart.user,
                    cart_item=cart_item,
                )
                if not is_available:
                    return False, error_msg

            # The parts of a bundle or configured product change with it. Check all of them
            # before anything is saved, or the cart has new sets with the old parts.
            for child in cart_item.component_items.select_related("product", "variant"):
                per_set = CartService._component_quantity_per_set(child, cart_item)
                is_available, _error = CartService._check_stock_availability(
                    product=child.product,
                    quantity=per_set * quantity,
                    variant=child.variant,
                    user=cart_item.cart.user,
                    cart_item=child,
                )
                if not is_available:
                    return False, _("Insufficient stock for component: {name}").format(
                        name=child.product.name
                    )
                child.quantity = per_set * quantity
                components.append(child)

            cart_item.quantity = quantity

        if customizations is not None:
            # Validate customizations
            is_valid, error_msg, validated_customizations = CartService._validate_customizations(
                product=cart_item.product, customizations=customizations
            )
            if not is_valid:
                return False, error_msg

            cart_item.customizations = validated_customizations

        if notes is not None:
            cart_item.notes = notes

        cart_item.save()

        # Update reservation if quantity changed
        if quantity is not None:
            try:
                StockReservationService.reserve_stock(
                    cart_item=cart_item,
                    quantity=cart_item.quantity,
                    channel=channel,
                    region=CartService._get_user_region(cart_item.cart.user),
                )
            except Exception:
                pass

        for child in components:
            child.save(update_fields=["quantity"])
            try:
                StockReservationService.reserve_stock(
                    cart_item=child,
                    quantity=child.quantity,
                    channel=channel,
                    region=CartService._get_user_region(cart_item.cart.user),
                )
            except Exception:
                pass

        # Recalculate voucher and gift card discounts
        cart_item.cart.recalculate_voucher_discounts()

        # Sync checkout session totals
        CartService._sync_checkout_session(cart_item.cart)

        return True, _("Cart item updated")

    @staticmethod
    def _component_quantity_per_set(child, parent) -> int:
        """
        Return how many units of a component one bundle or configured product contains.

        Asks the product. If the component has changed there, or can't be told apart from
        another one, the cart answers: it has the parts for the quantity it holds now.
        """
        if parent.product.product_type == "bundle":
            options = [
                (option.component_variant_id, option.quantity)
                for option in BundleItem.objects.filter(
                    bundle=parent.product_id, component_product=child.product_id
                )
            ]
        else:
            chosen = (parent.customizations or {}).get("_configuration", {}).values()
            option_ids = [pk for ids in chosen if isinstance(ids, list) for pk in ids]
            options = [
                (option.option_variant_id, option.quantity)
                for option in ConfigurationSlotOption.objects.filter(
                    pk__in=option_ids, option_product=child.product_id
                )
            ]
        # A variant the customer chose is not on the bundle itself
        same_variant = [option for option in options if option[0] == child.variant_id]
        quantities = {quantity for _variant, quantity in same_variant or options}
        if len(quantities) == 1:
            return quantities.pop()
        return max(1, child.quantity // parent.quantity)

    @staticmethod
    @transaction.atomic
    def remove_item(cart_item: CartItem) -> tuple[bool, str]:
        """
        Remove item from cart

        Args:
            cart_item: CartItem instance

        Returns:
            Tuple of (success: bool, message: str)
        """
        # Guard: reject direct removal of child/component items
        if cart_item.parent_bundle is not None:
            return False, _(
                "Component items cannot be removed directly. Remove the parent product instead."
            )

        cart = cart_item.cart
        CartService._lock_checkout(cart)

        # Release reservations for child components first
        for child in cart_item.component_items.all():
            try:
                StockReservationService.release_reservation(child)
            except Exception:
                pass

        try:
            StockReservationService.release_reservation(cart_item)
        except Exception:
            pass
        cart_item.delete()  # CASCADE deletes children

        # Cascade-remove items whose dependencies are no longer met
        cascade_removed = CartService._cascade_dependency_removals(cart)

        # Recalculate voucher and gift card discounts
        cart.recalculate_voucher_discounts()

        # Sync checkout session totals
        CartService._sync_checkout_session(cart)

        if cascade_removed:
            names = ", ".join(cascade_removed)
            return True, _(
                "Item removed from cart. Also removed %(names)s (required product no longer in cart)."
            ) % {"names": names}
        return True, _("Item removed from cart")

    @staticmethod
    def _cascade_dependency_removals(cart):
        """
        After an item is removed, check remaining items for unmet dependencies.
        Remove any items whose 'requires' dependencies are no longer satisfied
        (not owned by user AND not in the cart). Returns list of removed product names.
        """
        from catalog.services.dependency_service import check_hard_dependencies

        removed_names = []
        changed = True
        while changed:
            changed = False
            for item in cart.items.filter(parent_bundle__isnull=True):
                satisfied, _ = check_hard_dependencies(
                    product=item.product,
                    user=cart.user,
                    cart=cart,
                )
                if not satisfied:
                    removed_names.append(item.product.name)
                    try:
                        StockReservationService.release_reservation(item)
                    except Exception:
                        pass
                    item.delete()
                    changed = True
                    break  # Restart scan after deletion
        return removed_names

    @staticmethod
    @transaction.atomic
    def clear_cart(cart: Cart) -> tuple[bool, str]:
        """
        Clear all items from cart

        Args:
            cart: Cart instance

        Returns:
            Tuple of (success: bool, message: str)
        """
        CartService._lock_checkout(cart)
        try:
            StockReservationService.release_cart_reservations(cart)
        except Exception:
            pass
        cart.items.all().delete()
        cart.applied_vouchers.all().delete()
        cart.clear_shipping()

        # Sync checkout session totals
        CartService._sync_checkout_session(cart)

        return True, _("Cart cleared")

    @staticmethod
    @transaction.atomic
    def apply_voucher(cart: Cart, voucher_code: str, user=None) -> tuple[bool, str, Decimal]:
        """
        Apply voucher to cart

        Args:
            cart: Cart instance
            voucher_code: Voucher code to apply
            user: User instance for validation

        Returns:
            Tuple of (success: bool, message: str, discount_amount: Decimal)
        """
        CartService._lock_checkout(cart)
        result = cart.apply_voucher(voucher_code, user)
        if result[0]:  # success
            CartService._sync_checkout_session(cart)
        return result

    @staticmethod
    @transaction.atomic
    def remove_voucher(cart: Cart, voucher_code: str) -> tuple[bool, str]:
        """
        Remove voucher from cart

        Args:
            cart: Cart instance
            voucher_code: Voucher code to remove

        Returns:
            Tuple of (success: bool, message: str)
        """
        CartService._lock_checkout(cart)
        removed = cart.remove_voucher(voucher_code)
        if removed:
            CartService._sync_checkout_session(cart)
            return True, _("Voucher removed")
        return False, _("Voucher not found in cart")

    @staticmethod
    @transaction.atomic
    def merge_carts(source_cart: Cart, target_cart: Cart) -> tuple[bool, str]:
        """
        Merge source cart into target cart (used when anonymous user logs in)

        Args:
            source_cart: Cart to merge from (will be deleted)
            target_cart: Cart to merge into

        Returns:
            Tuple of (success: bool, message: str)
        """
        for cart in sorted((source_cart, target_cart), key=lambda cart: cart.pk):
            CartService._lock_checkout(cart)
        items_merged = 0

        for item in source_cart.items.all():
            # Skip bundle component items - they'll be handled when parent is merged
            if item.parent_bundle is not None:
                continue

            # Gift card lines move across whole and never merge. Two cards
            # bought for two different recipients match on
            # (product, variant, customizations) — customizations is empty for
            # both — so merging would fold them into one line carrying one
            # recipient, and the other recipient's card would never exist.
            # This reproduces the add_item collapse independently, on login.
            if item.product.product_type == "gift_card":
                item.cart = target_cart
                item.save()
                items_merged += 1
                continue

            # Check if identical item (same product, variant, AND customizations) exists in target cart.
            # A one-time line never joins a subscription line (or one on another plan): it
            # would be billed as the subscription, at its trial price when it has a trial.
            existing_items = target_cart.items.filter(
                product=item.product,
                variant=item.variant,
                parent_bundle__isnull=True,  # Only match standalone items
                is_subscription=item.is_subscription,
                subscription_plan=item.subscription_plan,
            )

            # Find item with matching customizations
            matching_item = None
            for existing_item in existing_items:
                if existing_item.customizations == item.customizations:
                    matching_item = existing_item
                    break

            if matching_item:
                # Merge quantities for matching item
                matching_item.quantity += item.quantity
                matching_item.save()
                items_merged += 1
            else:
                # Move item to target cart (no matching customizations found)
                item.cart = target_cart
                item.save()
                items_merged += 1

        # Copy vouchers
        for voucher in source_cart.applied_vouchers.all():
            if not target_cart.applied_vouchers.filter(voucher=voucher.voucher).exists():
                voucher.cart = target_cart
                voucher.save()

        # Delete source cart, keeping any notices not yet shown
        CartService._move_voucher_notices(source_cart, target_cart)
        source_cart.delete()

        # Recalculate target cart. The vouchers carried across were applied to
        # another cart, maybe as a guest: check them all again, against the
        # target's customer and the vouchers already there.
        target_cart.recalculate_voucher_discounts(customer=target_cart.user)
        target_cart.save(update_fields=["updated_at"])

        message = _("{count} items merged into cart").format(count=items_merged)
        return True, message

    @staticmethod
    def get_cart_summary(cart: Cart) -> dict[str, Any]:
        """
        Get comprehensive cart summary

        Args:
            cart: Cart instance

        Returns:
            Dict with cart summary data
        """

        # Helper to safely extract amount from Money objects
        def to_float(value):
            if hasattr(value, "amount"):
                return float(value.amount)
            return float(value) if value else 0

        # Count only parent/top-level items (exclude bundle/configurable children)
        parent_item_count = sum(
            item.quantity for item in cart.items.filter(parent_bundle__isnull=True)
        )

        return {
            "total_items": parent_item_count,
            "item_count": parent_item_count,  # Alias for mini-cart compatibility
            "subtotal": to_float(cart.subtotal),
            "total_savings": to_float(cart.total_savings),
            "voucher_discount": to_float(cart.voucher_discount_amount),
            "shipping_cost": to_float(cart.shipping_cost),
            "tax_amount": to_float(cart.tax_amount),
            "grand_total": to_float(cart.grand_total),
            "requires_shipping": cart.requires_shipping,
            "total_weight": float(cart.total_weight),
            "applied_vouchers": [
                {**voucher, "discount_amount": to_float(voucher["discount_amount"])}
                for voucher in cart.get_voucher_summary()
            ],
        }
