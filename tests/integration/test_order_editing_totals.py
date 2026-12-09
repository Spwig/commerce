"""
Staff edit the lines of an open order, and tax and discounts follow the rules of checkout.

The order is for one product of 20.00 and costs 5.00 to deliver.
"""

from decimal import Decimal
from unittest import mock

import pytest
from django.test import Client
from django.urls import reverse
from djmoney.money import Money

from cart.models import TaxRate
from core.models import SiteSettings
from orders.models import Order
from tests.factories import (
    OrderFactory,
    OrderItemFactory,
    ProductFactory,
    ProductVariantFactory,
    VoucherFactory,
)
from vouchers.models import VoucherUsage

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def product():
    return ProductFactory(price=Decimal(20), track_inventory=False)


@pytest.fixture
def make_order(product):
    def make(tax=0, discount=0, **fields):
        order = OrderFactory(
            status="processing",
            shipping_country="DE",
            subtotal=Decimal(20),
            shipping_cost=Decimal(5),
            tax_amount=Decimal(tax),
            discount_amount=Decimal(discount),
            gift_card_discount=Decimal(0),
            total_amount=Decimal(25 + tax - discount),
            **fields,
        )
        OrderItemFactory(
            order=order,
            product=product,
            quantity=1,
            unit_price=Decimal(20),
            total_price=Decimal(20),
        )
        return order

    return make


@pytest.fixture
def edit(admin_user):
    client = Client()
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")

    def post(view, *args, status=200, **data):
        answer = client.post(
            reverse(f"orders:admin-order-{view}", args=args),
            data,
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        assert answer.status_code == status, answer.content
        return answer

    return post


def _set_quantity(edit, order, quantity):
    edit("item-update", order.pk, order.items.first().pk, quantity=quantity)


def _totals(order):
    order = Order.objects.get(pk=order.pk)
    amounts = order.subtotal, order.discount_amount, order.tax_amount, order.total_amount
    return tuple(float(amount.amount) for amount in amounts)


def _use(order, discount, **voucher):
    """Let the order have been placed with a voucher."""
    voucher = VoucherFactory(currency="USD", **voucher)
    VoucherUsage.objects.create(
        voucher=voucher, user=order.user, order=order, discount_amount=discount, cart_total=20
    )
    return voucher


def test_a_store_without_tax_stays_without_tax(edit, make_order):
    """10% were added to every order that had none."""
    order = make_order()
    _set_quantity(edit, order, 3)
    assert _totals(order) == (60, 0, 0, 65)


@pytest.mark.parametrize(("on_shipping", "tax", "expected"), [(True, 5, 9), (False, 4, 8)])
def test_tax_is_calculated_like_at_checkout(edit, make_order, on_shipping, tax, expected):
    TaxRate.objects.create(
        name="VAT", country="DE", rate=Decimal("0.2"), applies_to_shipping=on_shipping
    )
    order = make_order(tax=tax)
    _set_quantity(edit, order, 2)
    assert _totals(order) == (40, 0, expected, 45 + expected)
    _set_quantity(edit, order, 1)
    assert _totals(order) == (20, 0, tax, 25 + tax)


def test_tax_that_the_rates_do_not_explain_keeps_its_share(edit, make_order):
    """For example of an imported order, or if the rate was changed since."""
    TaxRate.objects.create(name="VAT", country="DE", rate=Decimal("0.2"))
    order = make_order(tax=2)
    _set_quantity(edit, order, 3)
    assert _totals(order) == (60, 0, 6, 71)


def test_an_order_from_before_the_first_tax_rate_gets_no_tax(edit, make_order):
    TaxRate.objects.create(name="VAT", country="DE", rate=Decimal("0.2"))
    order = make_order()
    _set_quantity(edit, order, 2)
    assert _totals(order) == (40, 0, 0, 45)


def test_the_voucher_of_the_checkout_still_counts(edit, make_order):
    """The customer lost the discount."""
    order = make_order(discount=10)
    _use(order, 10, discount_type="percentage", discount_value=50)
    _set_quantity(edit, order, 2)
    assert _totals(order) == (40, 20, 0, 25)
    _set_quantity(edit, order, 1)
    assert _totals(order) == (20, 10, 0, 15)


def test_the_highest_discount_of_a_voucher_holds(edit, make_order):
    order = make_order(discount=10)
    _use(order, 10, discount_type="percentage", discount_value=50, max_discount_amount=Decimal(15))
    _set_quantity(edit, order, 4)
    assert _totals(order) == (80, 15, 0, 70)
    _set_quantity(edit, order, 1)
    assert _totals(order) == (20, 10, 0, 15)


def test_a_voucher_for_a_fixed_amount_stays_the_same(edit, make_order):
    order = make_order(discount=7)
    _use(order, 7, discount_type="fixed", discount_value=7)
    _set_quantity(edit, order, 3)
    assert _totals(order) == (60, 7, 0, 58)


def test_a_voucher_for_one_product_does_not_grow_with_others(edit, make_order, product):
    order = make_order(discount=10)
    voucher = _use(
        order, 10, discount_type="percentage", discount_value=50, application_scope="products"
    )
    voucher.eligible_products.add(product)
    other = ProductFactory(price=Decimal(30), track_inventory=False)
    edit("item-add", order.pk, product=other.pk, quantity=1)
    assert _totals(order) == (50, 10, 0, 45)


def test_a_voucher_that_was_changed_since_keeps_its_share(edit, make_order):
    order = make_order(discount=10)
    _use(order, 10, discount_type="percentage", discount_value=90)
    _set_quantity(edit, order, 2)
    assert _totals(order) == (40, 20, 0, 25)


def test_the_parts_of_a_bundle_cost_nothing_extra(edit, make_order):
    order = make_order()
    OrderItemFactory(
        order=order,
        parent_bundle=order.items.get(),
        quantity=1,
        unit_price=Decimal(15),
        total_price=Decimal(15),
    )
    edit("item-add", order.pk, product=ProductFactory(price=Decimal(1), track_inventory=False).pk)
    assert _totals(order) == (21, 0, 0, 26)


def test_what_the_customers_choices_cost_is_kept(edit, make_order):
    """An engraving for 4.00, for example. It is in the total of the line, but not in the price."""
    order = make_order()
    order.items.update(total_price=Decimal(24))
    Order.objects.filter(pk=order.pk).update(subtotal=24, total_amount=29)
    _set_quantity(edit, order, 2)
    assert _totals(order) == (48, 0, 0, 53)


def test_discounts_by_hand_stay_and_can_be_replaced(edit, make_order):
    order = make_order(discount=10)
    _use(order, 10, discount_type="percentage", discount_value=50)
    edit("manual-discount-apply", order.pk, discount_type="fixed", discount_value=3)
    assert _totals(order) == (20, 13, 0, 12)
    _set_quantity(edit, order, 2)
    assert _totals(order) == (40, 23, 0, 22)
    edit("manual-discount-apply", order.pk, discount_type="fixed", discount_value=1)
    assert _totals(order) == (40, 21, 0, 24)


def test_staff_can_add_and_remove_a_voucher(edit, make_order):
    order = make_order()
    voucher = VoucherFactory(
        code="HALF", currency="USD", discount_type="percentage", discount_value=50
    )
    edit("voucher-apply", order.pk, voucher_code="HALF")
    assert _totals(order) == (20, 10, 0, 15)
    _set_quantity(edit, order, 2)
    assert _totals(order) == (40, 20, 0, 25)
    edit("voucher-remove", order.pk, voucher.pk)
    assert _totals(order) == (40, 0, 0, 45)


def test_the_voucher_of_the_checkout_can_not_be_added_again(edit, make_order):
    order = make_order(discount=10)
    _use(order, 10, code="HALF", discount_type="percentage", discount_value=50)
    edit("voucher-apply", order.pk, voucher_code="HALF", status=400)
    assert _totals(order) == (20, 10, 0, 15)


def test_a_voucher_that_is_not_for_sale_goods_does_not_count_them(edit, make_order, product):
    order = make_order(discount=10)
    _use(order, 10, discount_type="percentage", discount_value=50, exclude_sale_items=True)
    on_sale = ProductFactory(price=Decimal(100), track_inventory=False)
    price = {"unit_price": Decimal(80), "total_price": Decimal(80), "base_price": None}
    OrderItemFactory(order=order, product=on_sale, quantity=1, **price)
    Order.objects.filter(pk=order.pk).update(subtotal=100, total_amount=95)
    edit("item-update", order.pk, order.items.get(product=product).pk, quantity=2)
    assert _totals(order) == (120, 20, 0, 105)


@pytest.mark.parametrize("base_price", [Decimal(20), None])
def test_a_discount_on_an_item_wins_over_the_price_that_the_form_sends(
    edit, make_order, base_price
):
    order = make_order()
    order.items.update(base_price=base_price)
    data = {"discount_type": "fixed", "discount_value": 5, "unit_price": 18}
    edit("item-update", order.pk, order.items.get().pk, **data)
    assert _totals(order) == (15, 0, 0, 20)


def test_the_price_of_a_variant_without_its_own_can_be_changed(edit, make_order, product):
    order = make_order()
    order.items.update(variant=ProductVariantFactory(product=product), base_price=None)
    edit("item-update", order.pk, order.items.get().pk, unit_price=12)
    assert _totals(order) == (12, 0, 0, 17)


@pytest.fixture
def in_euro(make_order):
    """An order in euros, while the products have their price in dollars."""
    SiteSettings.get_settings()
    SiteSettings.objects.update(enable_multi_currency=True)

    def make(**fields):
        order = make_order(**fields)
        money = "subtotal", "tax_amount", "shipping_cost", "discount_amount", "total_amount"
        names = [f"{name}_currency" for name in (*money, "gift_card_discount")]
        Order.objects.filter(pk=order.pk).update(**dict.fromkeys(names, "EUR"))
        order.items.update(unit_price_currency="EUR", total_price_currency="EUR", base_price=None)
        return order

    return make


def _rate(rate):
    convert = "exchange_rates.services.exchange_service.ExchangeRateService.convert"
    return mock.patch(convert, side_effect=lambda amount, *_: amount * rate if rate else 1 / 0)


@pytest.mark.parametrize(("rate", "expected"), [(2, (24, 0, 0, 29)), (None, (20, 0, 0, 25))])
def test_an_added_product_gets_a_price_in_the_currency_of_the_order(edit, in_euro, rate, expected):
    order, other = in_euro(), ProductFactory(price=Decimal(2), track_inventory=False)
    with _rate(rate):
        edit("item-add", order.pk, product=other.pk, status=200 if rate else 400)
    assert _totals(order) == expected


def test_a_price_that_the_merchant_set_for_the_currency_counts(edit, in_euro):
    order = in_euro()
    other = ProductFactory(price=Decimal(2), track_inventory=False, pricing_strategy="fixed")
    other.currency_prices.create(currency="EUR", price=Money(7, "EUR"))
    with _rate(2):
        edit("item-add", order.pk, product=other.pk)
    assert _totals(order) == (27, 0, 0, 32)


def test_sale_goods_are_recognised_in_another_currency(edit, in_euro, product):
    """20.00 in euros is less than the regular price, 40.00, so the voucher isn't for them."""
    order = in_euro(discount=0)
    _use(order, 0, discount_type="percentage", discount_value=50, exclude_sale_items=True)
    with _rate(2):
        _set_quantity(edit, order, 3)
    assert _totals(order) == (60, 0, 0, 65)


@pytest.mark.parametrize("engraving", [0, 4])
def test_saving_a_line_again_does_not_change_its_total(edit, make_order, engraving):
    """10% off 19.99 are fractions of a cent. They were added to the total with every edit."""
    order = make_order()
    line = order.items.get()
    prices = {"unit_price": Decimal("19.99"), "base_price": Decimal("19.99")}
    order.items.update(**prices, total_price=Decimal("19.99") + engraving)
    total = float((Decimal("17.99") + engraving) * 6)
    for _again in range(4):
        data = {"discount_type": "percentage", "discount_value": 10}
        edit("item-update", order.pk, line.pk, quantity=6, **data)
        assert _totals(order) == (total, 0, 0, total + 5)


def test_a_line_without_units_can_be_corrected(edit, make_order):
    order = make_order()
    edit("item-update", order.pk, order.items.get().pk, quantity=0, status=400)
    order.items.update(quantity=0, total_price=0)
    Order.objects.filter(pk=order.pk).update(subtotal=0, total_amount=5)
    _set_quantity(edit, order, 1)
    assert _totals(order) == (20, 0, 0, 25)


def test_a_discount_of_zero_gives_the_price_back(edit, make_order):
    order = make_order()
    line = order.items.get().pk
    edit("item-update", order.pk, line, discount_type="fixed", discount_value=5)
    assert _totals(order) == (15, 0, 0, 20)
    edit("item-update", order.pk, line, discount_value=0)
    assert _totals(order) == (20, 0, 0, 25)


def test_calculating_again_changes_nothing(edit, make_order):
    order = make_order(tax=2, discount=3)
    edit("calculate-totals", order.pk)
    assert _totals(order) == (20, 3, 2, 24)
