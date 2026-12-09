"""
Staff edit the lines of an open order, and the stock follows.

10 units are in stock, 2 of them are reserved for others, and the order is for 3.
"""

from unittest import mock

import pytest
from django.db import OperationalError
from django.db.models import F
from django.test import Client
from django.urls import reverse

from catalog.models import StockDisplaySettings, StockItem
from orders.models import Order
from orders.services import order_shipping
from orders.utils import add_order_item
from tests.factories import (
    OrderFactory,
    OrderItemFactory,
    ProductFactory,
    ProductVariantFactory,
    SalesRegionFactory,
    StockItemFactory,
    WarehouseFactory,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.fulfillment]


@pytest.fixture
def warehouse():
    return WarehouseFactory(region=SalesRegionFactory(countries=["US"]))


@pytest.fixture(params=["simple", "variant"])
def stock(request, warehouse):
    product = ProductFactory(track_inventory=True)
    variant = ProductVariantFactory(product=product) if request.param == "variant" else None
    return StockItemFactory(
        product=product, variant=variant, warehouse=warehouse, on_hand=10, allocated=2
    )


@pytest.fixture
def order(stock):
    order = OrderFactory(status="processing", payment_status="paid", shipping_country="US")
    OrderItemFactory(
        order=order,
        product=stock.product,
        variant=stock.variant,
        warehouse=stock.warehouse,
        quantity=3,
        stock_allocated=True,
    )
    StockItem.objects.filter(pk=stock.pk).update(allocated=F("allocated") + 3)
    return order


@pytest.fixture
def staff(admin_user):
    client = Client()
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")

    def post(view, *args, **data):
        answer = client.post(
            reverse(f"orders:admin-order-{view}", args=args),
            data,
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        return answer.status_code

    return post


def _edit(staff, order, what, **data):
    return staff(f"item-{what}", order.pk, order.items.get().pk, **data)


def _numbers(stock):
    """Return what is on hand, and what of that is reserved."""
    stock.refresh_from_db()
    return stock.on_hand, stock.allocated


def _close(order, how):
    from orders.services.order_service import OrderService
    from orders.services.placement import set_accepted_status

    if how == "ship":
        set_accepted_status(Order.objects.filter(pk=order.pk), "shipped")
    else:
        assert OrderService.cancel_by_staff(Order.objects.get(pk=order.pk))


@pytest.mark.parametrize(
    ("quantity", "edited", "shipped"),
    [(5, (10, 7), (5, 2)), (1, (10, 3), (9, 2)), (8, (10, 10), (2, 2))],
)
def test_the_reservation_follows_the_quantity(staff, order, stock, quantity, edited, shipped):
    assert _edit(staff, order, "update", quantity=quantity) == 200
    assert _numbers(stock) == edited
    _close(order, "ship")
    assert _numbers(stock) == shipped


@pytest.mark.parametrize("quantity", [1, 5])
def test_cancelling_an_edited_order_frees_only_its_own_units(staff, order, stock, quantity):
    """It also freed units that others had bought, and they could be sold again."""
    assert _edit(staff, order, "update", quantity=quantity) == 200
    _close(order, "cancel")
    assert _numbers(stock) == (10, 2)


def test_more_than_there_is_can_not_be_promised(staff, order, stock):
    assert _edit(staff, order, "update", quantity=9) == 400
    assert order.items.get().quantity == 3
    assert _numbers(stock) == (10, 5)


def test_a_backorder_may_be_raised_beyond_the_stock(staff, order, stock):
    stock.product.allow_backorders = True
    stock.product.save()
    assert _edit(staff, order, "update", quantity=9) == 200
    assert _numbers(stock) == (10, 11)


@pytest.mark.parametrize("how", ["preorder", "site"])
def test_what_the_shop_sells_without_stock_staff_can_add_too(staff, order, stock, how):
    if how == "preorder":
        type(stock.product).objects.filter(pk=stock.product_id).update(is_preorder=True)
    else:
        settings = StockDisplaySettings.get_settings()
        settings.allow_backorders = True
        settings.save()
    assert _edit(staff, order, "update", quantity=9) == 200
    assert _add(staff, order, stock, 20) == 200


@pytest.mark.parametrize(("quantity", "status"), [(8, 200), (9, 400)])
def test_a_line_without_goods_needs_all_of_its_units(staff, stock, quantity, status):
    """It was 7 and nothing was reserved for it, so one more is not enough."""
    order = OrderFactory(status="processing", shipping_country="US")
    OrderItemFactory(order=order, product=stock.product, variant=stock.variant, quantity=7)
    assert _edit(staff, order, "update", quantity=quantity) == status


def test_a_removed_line_reserves_nothing(staff, order, stock):
    assert _edit(staff, order, "remove") == 200
    assert _numbers(stock) == (10, 2)


def test_the_parts_of_a_removed_bundle_reserve_nothing(staff, order, stock):
    bundle = OrderItemFactory(order=order, product=ProductFactory(track_inventory=False))
    order.items.exclude(pk=bundle.pk).update(parent_bundle=bundle)
    assert staff("item-remove", order.pk, bundle.pk) == 200
    assert not order.items.exists()
    assert _numbers(stock) == (10, 2)


def _add(staff, order, stock, quantity):
    variant = {"variant": stock.variant_id} if stock.variant_id else {}
    return staff("item-add", order.pk, product=stock.product_id, quantity=quantity, **variant)


@pytest.mark.parametrize(("how", "expected"), [("ship", (6, 2)), ("cancel", (10, 2))])
def test_an_added_line_is_reserved_like_any_other(staff, stock, how, expected):
    order = OrderFactory(status="processing", payment_status="paid", shipping_country="US")
    assert _add(staff, order, stock, 4) == 200
    assert _numbers(stock) == (10, 6)
    _close(order, how)
    assert _numbers(stock) == expected


def test_a_line_that_is_not_in_stock_can_not_be_added(staff, stock):
    order = OrderFactory(status="processing", shipping_country="US")
    assert _add(staff, order, stock, 9) == 400
    assert not order.items.exists()


def test_a_line_that_is_added_to_a_till_sale_reserves_nothing(staff, stock):
    """Its stock doesn't follow the status, so the units would stay reserved for good."""
    order = OrderFactory(status="processing", shipping_country="US", channel="pos")
    assert _add(staff, order, stock, 4) == 200
    assert _numbers(stock) == (10, 2)


def test_an_order_that_was_shipped_during_the_edit_stays_as_it_is(staff, order, stock):
    from orders import views

    def ship_first(_order):
        _close(order, "ship")
        return True, None

    with mock.patch.object(views, "validate_order_editable", side_effect=ship_first):
        assert _edit(staff, order, "update", quantity=5) == 400
    assert order.items.get().quantity == 3
    assert _numbers(stock) == (7, 2)


@pytest.mark.parametrize(("failures", "expected"), [(1, (7, 2)), (2, (7, 2)), (3, (10, 5))])
def test_shipping_tries_again_if_the_database_stops_it(order, stock, failures, expected):
    """A sale that locks the same stock in another order can make it fail."""
    lock_items, stopped = order_shipping._lock_items, []

    def lock(*args, **kwargs):
        if len(stopped) < failures:
            stopped.append(1)
            raise OperationalError("deadlock detected")
        return lock_items(*args, **kwargs)

    with mock.patch.object(order_shipping, "_lock_items", side_effect=lock):
        _close(order, "ship")
    assert _numbers(stock) == expected


@pytest.mark.parametrize("own_price, expected", [(0, 0), (7, 7), (None, 25)])
def test_price_of_an_added_variant(own_price, expected):
    """One that is free is not sold for the price of the product."""
    product = ProductFactory(price=25)
    variant = ProductVariantFactory(product=product, price=own_price)
    order = OrderFactory(status="processing")
    add_order_item(order, product, variant)
    assert order.items.get().unit_price.amount == expected
