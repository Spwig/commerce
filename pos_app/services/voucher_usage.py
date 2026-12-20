"""Vouchers on till sales: their rules and use limits, checked when the sale is made."""

import logging

from django.db.models import F
from django.utils.translation import gettext as _

logger = logging.getLogger(__name__)

# What a payment-method restriction is matched against for each till tender. A card
# taken on the integrated reader is a card too.
TILL_PAYMENT_METHODS = {
    "cash": ["cash"],
    "card": ["card"],
    "terminal_card": ["terminal_card", "card"],
    "gift_card": ["gift_card"],
}


def till_payment_methods(methods) -> list[str]:
    """Every name a payment-method restriction may give for the tenders ``methods``."""
    names = []
    for method in methods:
        for name in TILL_PAYMENT_METHODS.get(method, [method]):
            if name not in names:
                names.append(name)
    return names


def _till_context(customer, payment_methods) -> dict:
    """What voucher restrictions are checked against at the till; see VoucherCode.check_rules."""
    from core.utils import get_default_country

    context = {
        # Goods leave from the store, so the store's country stands for where they go
        "shipping_country": get_default_country(),
        "payment_method": till_payment_methods(payment_methods),
    }
    if customer is not None and customer.email:
        context["email"] = customer.email
    return context


def _refusal(
    voucher, cart, customer, context, others, *, rules=True, check_customer=True, order=None
):
    """
    Why ``voucher`` can't be used on this till sale, or None. Same checks as checkout.

    ``rules`` False checks only whether it may still be used, for a voucher that took
    nothing off. ``check_customer`` False leaves out who the customer is. ``order``: the
    sale's own order once made, which does not count as an earlier one.
    """
    if voucher.max_uses_total is not None and voucher.current_uses >= voucher.max_uses_total:
        return _("The voucher %(code)s has been fully used.") % {"code": voucher.code}
    # Counted for a customer attached to the sale. A walk-in has no identity to count.
    if check_customer and customer is not None and voucher.max_uses_per_customer:
        if voucher.count_uses_by(customer) >= voucher.max_uses_per_customer:
            return _("The customer has reached the usage limit for the voucher %(code)s.") % {
                "code": voucher.code
            }
    if not voucher.is_valid:
        return _("The voucher %(code)s is no longer valid.") % {"code": voucher.code}
    if not rules:
        return None

    reason = voucher.check_rules(
        cart=cart,
        customer=customer,
        context=context,
        others=others,
        check_customer=check_customer,
        placed_order=order,
    )
    if not reason and check_customer and customer is None and voucher.first_time_customers_only:
        # Nothing is skipped: whether a walk-in has ordered before can't be known
        reason = _(
            "This voucher is only for first-time customers. Attach the customer to the sale."
        )
    if not reason and check_customer:
        # Nothing is skipped when the sale is made. check_rules leaves out a restriction
        # whose subject is unknown; at the till that is a walk-in with no customer
        # attached, who can't show they are in the group or have the email domain.
        known = {**context, "user": customer}
        for restriction in voucher.restrictions.all():
            if not restriction.can_evaluate(known) and not restriction.evaluate(known):
                reason = restriction.refusal()
                break
    if reason:
        return _("The voucher %(code)s can't be used on this sale. %(reason)s") % {
            "code": voucher.code,
            "reason": reason,
        }
    return None


def record_till_voucher_use(cart, order, customer, payment_methods, *, refuse=True) -> list[str]:
    """
    Check the vouchers on a till sale against every rule and use limit, and record their use.

    The till applies a voucher without knowing the customer, so who it is for, how it is
    paid and how often it was used are only known now. The vouchers are locked, in
    voucher order, until the sale commits: two tills, or a till and the web shop, can't
    both take a code's last use. Call it after the stock is allocated, as web checkout
    does, so that the two take their locks in the same order.

    Args:
        cart: The till's cart, with the vouchers applied to it
        order: The order the sale makes
        customer: The customer attached to the sale, or None for a walk-in
        payment_methods: The tenders it is paid with: "cash", "card", "terminal_card"
            or "gift_card"
        refuse: False when the money is taken already (a card reader): every use is
            recorded, and what failed is returned for staff instead

    Returns:
        Why vouchers failed, when ``refuse`` is False. Empty otherwise.

    Raises:
        VoucherNoLongerValid: A voucher can't be used, and ``refuse`` is True.
    """
    from cart.services.checkout_service import VoucherNoLongerValid
    from vouchers.models import VoucherCode, VoucherUsage

    applied_vouchers = list(cart.applied_vouchers.select_related("voucher").order_by("voucher_id"))
    if not applied_vouchers:
        return []
    locked = {
        voucher.pk: voucher
        for voucher in VoucherCode.objects.select_for_update()
        .filter(pk__in=[applied.voucher_id for applied in applied_vouchers])
        .order_by("pk")
    }
    context = _till_context(customer, payment_methods)

    problems = []
    for applied in applied_vouchers:
        voucher = locked[applied.voucher_id]
        others = [
            other.voucher
            for other in applied_vouchers
            if other.pk != applied.pk and other.discount_amount.amount
        ]
        # One that took nothing off is only checked for whether it may still be used
        reason = _refusal(
            voucher,
            cart,
            customer,
            context,
            others,
            rules=bool(applied.discount_amount.amount),
            order=order,
        )
        if reason:
            if refuse:
                raise VoucherNoLongerValid(reason)
            problems.append(reason)
        if not applied.discount_amount.amount:
            continue  # The customer pays the full price, so they keep the code

        voucher.current_uses = F("current_uses") + 1
        voucher.save(update_fields=["current_uses"])
        VoucherUsage.objects.create(
            voucher=voucher,
            user=customer,
            order=order,
            discount_amount=applied.discount_amount,
            cart_total=cart.total_amount,
            # A walk-in has no user: this tells their uses apart
            session_key=None if customer is not None else f"pos:{order.order_number}",
        )
        logger.info(
            f"Recorded till use of voucher {voucher.code} for order {order.order_number} "
            f"(discount: {applied.discount_amount})"
        )
    return problems


def till_voucher_refusal(cart, payment_methods) -> str | None:
    """
    Why a voucher on the till's cart can't be paid for with ``payment_methods``, or None.

    Asked before a card reader takes the money, without locks and before the customer
    is known: everything but the rules about who the customer is. The sale checks those
    too when it is made.
    """
    applied_vouchers = list(cart.applied_vouchers.select_related("voucher"))
    context = _till_context(None, payment_methods)
    for applied in applied_vouchers:
        others = [
            other.voucher
            for other in applied_vouchers
            if other.pk != applied.pk and other.discount_amount.amount
        ]
        reason = _refusal(
            applied.voucher,
            cart,
            None,
            context,
            others,
            rules=bool(applied.discount_amount.amount),
            check_customer=False,
        )
        if reason:
            return reason
    return None


# ---------------------------------------------------------------------------
# Offline sales
# ---------------------------------------------------------------------------


class OfflineLine:
    """One line of a sale made while the till was offline, priced as the till priced it."""

    parent_bundle_id = None

    def __init__(self, product, quantity, unit_price, currency):
        from djmoney.money import Money

        self.product = product
        self.quantity = quantity
        self.unit_price = Money(unit_price, currency)
        self.total_price = Money(unit_price * quantity, currency)
        regular = product.price
        if str(regular.currency) == str(currency) and regular.amount > unit_price:
            self.savings = Money((regular.amount - unit_price) * quantity, currency)
        else:
            self.savings = Money(0, currency)


class OfflineSale:
    """
    The parts of a cart that voucher rules and tax read, for a sale that never had one.

    ``items.all()`` gives the lines, as on a cart.
    """

    def __init__(self, lines, currency):
        self.lines = lines
        self.effective_currency = currency
        self.items = self

    def all(self):
        return list(self.lines)

    @property
    def total_amount(self):
        from djmoney.money import Money

        return Money(
            sum((line.total_price.amount for line in self.lines), 0), self.effective_currency
        )

    def voucher_goods_total(self, voucher):
        """What the sale's goods come to for a voucher's minimum order, as Cart does.

        The lines the voucher could discount, before its scope: gift cards are money,
        not goods, and sale items are left out when the voucher excludes them.
        """
        from djmoney.money import Money

        lines = [
            line
            for line in self.lines
            if line.product.product_type != "gift_card"
            and not (voucher.exclude_sale_items and line.savings.amount)
        ]
        return Money(sum((line.total_price.amount for line in lines), 0), self.effective_currency)


def _eligible_amount(voucher, sale):
    """What a voucher may take its discount from: as Cart._calculate_eligible_amount_for_voucher."""
    from djmoney.money import Money

    lines = [
        line
        for line in sale.lines
        if line.product.product_type != "gift_card"
        and not (voucher.exclude_sale_items and line.savings.amount)
    ]
    if voucher.application_scope == "products":
        products = set(voucher.eligible_products.values_list("pk", flat=True))
        lines = [line for line in lines if line.product.pk in products]
    elif voucher.application_scope == "categories":
        categories = set(voucher.eligible_categories.values_list("pk", flat=True))
        lines = [line for line in lines if line.product.category_id in categories]
    elif voucher.application_scope != "cart":
        lines = []
    return Money(sum((line.total_price.amount for line in lines), 0), sale.effective_currency)


def _over_limit(voucher, customer) -> bool:
    """Whether a voucher is used up, in all or by this customer."""
    if voucher.max_uses_total is not None and voucher.current_uses >= voucher.max_uses_total:
        return True
    return bool(
        customer is not None
        and voucher.max_uses_per_customer
        and voucher.count_uses_by(customer) >= voucher.max_uses_per_customer
    )


def _store_time(moment):
    """``moment`` on the store's clock, in the time zone set in Site Settings."""
    from zoneinfo import ZoneInfo

    from django.utils import timezone

    from core.models import SiteSettings

    try:
        zone = ZoneInfo(SiteSettings.get_settings().default_timezone or "UTC")
    except (KeyError, ValueError):
        zone = ZoneInfo("UTC")
    return timezone.localtime(moment, zone)


def price_offline_vouchers(codes, sale, customer, payment_methods, sold_at):
    """
    Check the vouchers an offline sale was rung up with, and price the ones that stand.

    The same rules and limits as a sale made online at the till, with the store's clock
    at the time of the sale. The vouchers are locked, in voucher order, until the upload
    commits. Nothing is refused: the sale has happened. A voucher that is unknown, fails
    a rule or is used up is not honoured, so its discount is owed.

    Args:
        codes: The codes the till sent
        sale: OfflineSale
        customer: The customer attached to the sale, or None for a walk-in
        payment_methods: Its tenders
        sold_at: When it was made

    Returns:
        list of (voucher or None, code, discount Money, warning code, problem). The
        warning code ("VOUCHER_INVALID" or "VOUCHER_LIMIT") and problem are empty for a
        voucher that is honoured.
    """
    from decimal import ROUND_HALF_UP, Decimal
    from functools import reduce
    from operator import or_

    from django.db.models import Q
    from djmoney.money import Money

    from vouchers.models import VoucherCode

    wanted = []
    for code in codes or []:
        code = (code or "").strip().upper()
        if code and code not in wanted:
            wanted.append(code)
    if not wanted:
        return []
    found = {
        voucher.code.upper(): voucher
        for voucher in VoucherCode.objects.select_for_update()
        .filter(reduce(or_, (Q(code__iexact=code) for code in wanted)))
        .order_by("pk")
    }
    context = _till_context(customer, payment_methods)
    at = _store_time(sold_at)
    context.update({"current_day": at.strftime("%A"), "current_time": at.time()})

    nothing = Money(0, sale.effective_currency)
    priced = []
    for code in wanted:
        voucher = found.get(code)
        if voucher is None:
            problem = _("There is no voucher with the code %(code)s.") % {"code": code}
            priced.append((None, code, nothing, "VOUCHER_INVALID", problem))
            continue
        others = [other for other in found.values() if other.pk != voucher.pk]
        reason = _refusal(voucher, sale, customer, context, others)
        if reason:
            kind = "VOUCHER_LIMIT" if _over_limit(voucher, customer) else "VOUCHER_INVALID"
            priced.append((voucher, code, nothing, kind, reason))
            continue
        discount = voucher.calculate_discount(sale.total_amount, _eligible_amount(voucher, sale))
        discount = Money(
            Decimal(discount.amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
            sale.effective_currency,
        )
        if discount.amount <= 0:
            problem = _("The voucher %(code)s gives no discount on this sale.") % {"code": code}
            priced.append((voucher, code, nothing, "VOUCHER_INVALID", problem))
            continue
        priced.append((voucher, code, discount, "", ""))
    return priced


def record_offline_voucher_uses(priced, order, customer, sale):
    """
    Record the use of each voucher price_offline_vouchers honoured on an offline sale.

    Once per sale: the upload's lock on the sale's local_id and its check for an order
    already made from it keep a repeated upload from recording again.
    """
    from vouchers.models import VoucherUsage

    for voucher, _code, discount, kind, _problem in priced:
        if voucher is None or kind or not discount.amount:
            continue
        voucher.current_uses = F("current_uses") + 1
        voucher.save(update_fields=["current_uses"])
        VoucherUsage.objects.create(
            voucher=voucher,
            user=customer,
            order=order,
            discount_amount=discount,
            cart_total=sale.total_amount,
            session_key=None if customer is not None else f"pos:{order.order_number}",
        )
