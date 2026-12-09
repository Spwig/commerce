"""
Affiliate Attribution Engine
Handles conversion tracking and commission calculation for affiliate sales
"""

import logging
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from .models import Click, Commission, OrderReferral

logger = logging.getLogger(__name__)


COOKIE_PREFIX = "aff_"  # followed by the ID of the program


def record_referral(order, request):
    """
    Remember which affiliate link brought the customer who is placing an order.

    Call it when the order is placed, with the customer's own request: their browser keeps
    a cookie for each program whose link they clicked. It cannot be found out later. When
    the order is completed, the request is the one of a staff member.

    Args:
        order: The order being placed
        request: The customer's request, or None if there is none

    Returns:
        OrderReferral or None: The referral, if the customer came through a valid link
    """
    click = _last_valid_click(request.COOKIES) if request is not None else None
    if click is None:
        return None
    referral, _created = OrderReferral.objects.get_or_create(
        order=order, defaults={"link": click.link, "click": click}
    )
    return referral


def _last_valid_click(cookies):
    """Return the newest click among a browser's cookies that can still earn a commission."""
    programs = {
        value: name.removeprefix(COOKIE_PREFIX)
        for name, value in cookies.items()
        if name.startswith(COOKIE_PREFIX) and value
    }
    if not programs:
        return None
    clicks = (
        Click.objects.filter(
            cookie_value__in=programs,
            link__is_active=True,
            link__program__status="active",
            link__affiliate__status="active",
        )
        .select_related("link__program")
        .order_by("-clicked_at")
    )
    for click in clicks:
        program = click.link.program
        expires_at = click.clicked_at + timedelta(days=program.cookie_lifetime_days)
        if programs[click.cookie_value] == str(program.pk) and timezone.now() <= expires_at:
            return click
    return None


class AttributionEngine:
    """
    Creates the affiliate commission of a completed order.

    The last link that the customer clicked before they ordered earns it.
    """

    def __init__(self, order):
        """
        Args:
            order: The completed order
        """
        self.order = order

    @transaction.atomic
    def process_order(self):
        """
        Create the commission of the order, if a referral was recorded for it.

        Returns:
            list: The created commission, or an empty list
        """
        # Locked, so that two people who complete the order do not create two commissions
        referral = (
            OrderReferral.objects.select_for_update(of=("self",))
            .select_related("link__affiliate", "link__program", "click")
            .filter(order=self.order)
            .first()
        )
        if referral is None:
            logger.debug(f"Order {self.order.id} did not come through an affiliate link")
            return []
        if referral.link.affiliate.status != "active":
            logger.info(f"Order {self.order.id}: the affiliate is not active any more")
            return []
        if Commission.objects.filter(order=self.order).exists():
            return []
        return [self._create_commission(referral)]

    def _create_commission(self, referral):
        """Create the commission for a referral."""
        program = referral.link.program
        amount = self._calculate_commission_amount(program, self.order)

        # Determine currency and base-currency equivalent
        from core.models import SiteSettings

        settings = SiteSettings.get_settings()
        order_currency = (
            self.order.customer_currency or str(self.order.total_amount.currency)
            if hasattr(self.order.total_amount, "currency")
            else settings.default_currency
        )
        base_currency = settings.default_currency
        commission_exchange_rate = self.order.exchange_rate_used

        if order_currency and order_currency != base_currency and commission_exchange_rate:
            amount_base = (amount / commission_exchange_rate).quantize(Decimal("0.01"))
        else:
            amount_base = amount

        commission = Commission.objects.create(
            affiliate=referral.link.affiliate,
            program=program,
            order=self.order,
            click=referral.click,
            amount=amount,
            currency=order_currency or base_currency,
            amount_base=amount_base,
            base_currency=base_currency,
            exchange_rate_used=commission_exchange_rate,
            status="pending",  # Requires approval
            notes=f"Auto-generated from order {self.order.id}",
        )
        logger.info(
            f"Created commission {commission.id} for {commission.currency} {amount} "
            f"(base: {base_currency} {amount_base}, "
            f"order {self.order.id}, affiliate {commission.affiliate.affiliate_code})"
        )
        return commission

    def _commissionable_subtotal(self, order):
        """
        The part of an order an affiliate can earn a percentage of.

        What the goods were sold for: the subtotal, which has sale and member prices in it,
        less voucher discounts and any gift card lines. Tax and shipping are excluded by
        using subtotal rather than total_amount: the merchant remits the tax
        and pays the carrier, so neither is theirs to share.

        Paying with a gift card or store credit changes nothing. That is money, not a discount.
        """
        subtotal = order.subtotal.amount
        gift_cards = Decimal("0")
        for item in order.items.select_related("product").all():
            if getattr(item.product, "product_type", None) == "gift_card":
                gift_cards += item.total_price.amount
        # Vouchers never apply to gift cards, so all of the discount is on the goods
        return max(subtotal - gift_cards - order.discount_amount.amount, Decimal("0"))

    def _calculate_commission_amount(self, program, order):
        """
        Calculate commission amount based on program settings.

        Args:
            program: Program instance
            order: Order instance

        Returns:
            Decimal: Commission amount
        """
        if program.commission_type == "percentage":
            # Commission is a percentage of the COMMISSIONABLE SUBTOTAL.
            #
            # This read `getattr(order, "total", Decimal("0"))`, and Order has
            # no `total` attribute — it is `total_amount`. So the getattr
            # default fired every time and every percentage commission ever
            # computed was 0.00. Fixed forward only; existing rows are
            # immutable by the affiliate subsystem's own invariant.
            #
            # Subtotal rather than total_amount: an affiliate should not earn a
            # percentage of tax the merchant remits, nor of shipping. Gift card
            # lines are excluded for the same reason loyalty excludes them —
            # selling stored value is not a sale of goods, and paying
            # commission on both the card and what it later buys pays twice for
            # one pound.
            order_total = self._commissionable_subtotal(order)
            percentage = program.commission_value / Decimal("100")
            amount = order_total * percentage

        else:  # fixed
            # Fixed amount per order
            amount = program.commission_value

        # Round to 2 decimal places
        return amount.quantize(Decimal("0.01"))


class CommissionCalculator:
    """
    Helper class for calculating commission amounts and forecasts.
    """

    @staticmethod
    def calculate_for_order(program, order_total):
        """
        Calculate commission for an order given program and order total.

        Args:
            program: Program instance
            order_total: Decimal order total amount

        Returns:
            Decimal: Commission amount
        """
        if program.commission_type == "percentage":
            percentage = program.commission_value / Decimal("100")
            amount = order_total * percentage
        else:
            amount = program.commission_value

        return amount.quantize(Decimal("0.01"))

    @staticmethod
    def forecast_earnings(program, estimated_sales, estimated_order_value):
        """
        Forecast potential earnings for a program.

        Args:
            program: Program instance
            estimated_sales: Number of estimated sales
            estimated_order_value: Average order value

        Returns:
            dict: Forecast data
        """
        commission_per_order = CommissionCalculator.calculate_for_order(
            program, Decimal(str(estimated_order_value))
        )

        total_commissions = commission_per_order * Decimal(str(estimated_sales))

        return {
            "commission_per_order": float(commission_per_order),
            "estimated_sales": estimated_sales,
            "total_commissions": float(total_commissions),
            "commission_type": program.get_commission_type_display(),
            "commission_value": float(program.commission_value),
        }


# Utility function for easy integration
def attribute_order_to_affiliate(order):
    """
    Convenience function to attribute an order to affiliates.

    Usage:
        from affiliate.attribution import attribute_order_to_affiliate

        # In your order completion handler:
        commissions = attribute_order_to_affiliate(order)

    Args:
        order: Order instance

    Returns:
        list: List of Commission objects created
    """
    engine = AttributionEngine(order)
    return engine.process_order()
