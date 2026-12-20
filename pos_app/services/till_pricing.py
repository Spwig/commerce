"""
What a till sale costs: the one calculation every till payment path charges.

Online checkout (every tender), split payments, the card reader paths and the upload of
offline sales all price a sale here, so what the till shows, what it charges and what the
order records can't drift apart.

    lines        unit price x quantity
    - line manual discounts      a percentage of the line, or a fixed amount
    - sale manual discount       a percentage of the lines after their discounts, or fixed
    - vouchers                   as the cart priced them
    + tax                        on the lines after the manual discounts

Manual discounts lower the price before tax, as a lower price would. Vouchers are taxed as
web checkout taxes them: on the lines before the voucher.
"""

import logging
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

logger = logging.getLogger(__name__)

CENT = Decimal("0.01")
ZERO = Decimal("0")


def _cents(amount) -> Decimal:
    return Decimal(amount).quantize(CENT, rounding=ROUND_HALF_UP)


def manual_discount_amount(kind, value, base) -> Decimal:
    """
    What a manual discount takes off ``base``: a percentage of it, or a fixed amount.

    Never less than nothing, nor more than ``base``.
    """
    value = Decimal(str(value or 0))
    if kind == "percentage":
        amount = base * value / 100
    elif kind == "fixed":
        amount = value
    else:
        amount = ZERO
    return _cents(min(max(amount, ZERO), base))


@dataclass
class TillLine:
    """One line of a till sale."""

    product: object
    quantity: int
    unit_price: Decimal
    manual_discount: Decimal = ZERO  # already worked out, see manual_discount_amount

    @property
    def gross(self) -> Decimal:
        return _cents(self.unit_price * self.quantity)

    @property
    def net(self) -> Decimal:
        return self.gross - min(self.manual_discount, self.gross)


@dataclass
class TillPrice:
    """A till sale's price, and how it was reached. All Decimals in the till's currency."""

    subtotal: Decimal
    line_discount: Decimal
    sale_discount: Decimal
    voucher_discount: Decimal
    tax: Decimal
    total: Decimal
    taxable: list = field(default_factory=list)

    @property
    def manual_discount(self) -> Decimal:
        return self.line_discount + self.sale_discount

    @property
    def discount(self) -> Decimal:
        """Everything taken off: manual discounts and vouchers. Order.discount_amount."""
        return self.manual_discount + self.voucher_discount


def till_tax(taxable, terminal) -> Decimal:
    """
    Tax on ``taxable`` (product, quantity, amount) lines, from the till's warehouse.

    Zero when no taxable place applies or the calculation fails, as at the till before.
    """
    try:
        from cart.services.tax_service import TaxService

        warehouse = getattr(terminal, "warehouse", None)
        if not (warehouse and warehouse.country and taxable):
            return ZERO
        tax, _breakdown = TaxService.calculate_tax(
            items=taxable,
            shipping_cost=ZERO,
            country=warehouse.country,
            state=warehouse.state_province or "",
            city=warehouse.city or "",
            postal_code=warehouse.postal_code or "",
        )
        return tax
    except Exception:
        logger.warning("POS tax calculation failed", exc_info=True)
        return ZERO


def price_till_sale(lines, sale_discount_kind, sale_discount_value, voucher_discount, terminal):
    """
    Price a till sale: lines, less manual discounts and vouchers, plus tax.

    Args:
        lines: TillLines, their manual discounts already worked out
        sale_discount_kind: "percentage", "fixed" or "none", for the sale manual discount
        sale_discount_value: Its percentage or amount
        voucher_discount: What the vouchers take off, a Decimal
        terminal: The till, whose warehouse sets the tax

    Returns:
        TillPrice
    """
    subtotal = sum((line.gross for line in lines), ZERO)
    line_discount = sum((line.gross - line.net for line in lines), ZERO)
    lines_net = subtotal - line_discount
    sale_discount = manual_discount_amount(sale_discount_kind, sale_discount_value, lines_net)
    voucher_discount = min(_cents(voucher_discount or ZERO), lines_net - sale_discount)

    # The sale discount comes off each line's tax base in proportion; the last line takes
    # what rounding leaves, so the bases add up to what is charged before tax.
    taxable, left = [], sale_discount
    for index, line in enumerate(lines):
        if index == len(lines) - 1:
            share = left
        else:
            share = _cents(sale_discount * line.net / lines_net) if lines_net else ZERO
            left -= share
        taxable.append((line.product, line.quantity, max(line.net - share, ZERO)))
    tax = _cents(till_tax(taxable, terminal))

    total = max(lines_net - sale_discount - voucher_discount, ZERO) + tax
    return TillPrice(
        subtotal=subtotal,
        line_discount=line_discount,
        sale_discount=sale_discount,
        voucher_discount=voucher_discount,
        tax=tax,
        total=total,
        taxable=taxable,
    )


def price_till_cart(cart, cart_items, terminal) -> TillPrice:
    """Price the till's cart as price_till_sale does, with the discounts staff applied to it."""

    def amount(money):
        return money.amount if hasattr(money, "amount") else Decimal(str(money or 0))

    lines = []
    for item in cart_items:
        line = TillLine(item.product, item.quantity, amount(item.unit_price))
        if getattr(item, "manual_discount_type", "none") not in ("none", "", None):
            line.manual_discount = manual_discount_amount(
                item.manual_discount_type, item.manual_discount_value, line.gross
            )
        lines.append(line)
    return price_till_sale(
        lines,
        getattr(cart, "pos_manual_discount_type", "none"),
        getattr(cart, "pos_manual_discount_value", 0),
        amount(cart.voucher_discount_amount),
        terminal,
    )
