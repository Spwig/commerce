"""
A shopper can buy the last unit that their own bag is holding.

Adding to the bag reserves stock. Checkout counted that reservation as someone
else's, in two places: when it checked the session, and again when it picked a
warehouse for the order. So the last units could be added to a bag but never bought.
"""

import pytest

from cart.services.cart_service import CartService
from cart.services.checkout_service import CheckoutService
from catalog.models import StockItem, StockReservation
from catalog.services.stock_reservation import StockReservationService
from tests.factories import (
    AddressFactory,
    CartFactory,
    CheckoutSessionFactory,
    PaymentProviderAccountFactory,
    ProductFactory,
    ShippingMethodFactory,
    ShippingZoneFactory,
    StockItemFactory,
    UserFactory,
    WarehouseFactory,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.checkout]


@pytest.fixture
def product(site_settings, warehouse):
    product = ProductFactory(track_inventory=True, allow_backorders=False)
    StockItemFactory(product=product, warehouse=warehouse, on_hand=2)
    return product


def _bag(product, quantity):
    cart = CartFactory(user=UserFactory())
    ok, message, item = CartService.add_item(cart, product.pk, quantity=quantity)
    assert ok, message
    return cart, item


def _stock_errors(cart, country=None):
    session = CheckoutSessionFactory(cart=cart)
    if country:
        session.shipping_address_data = {"country": country}
    _, errors = CheckoutService.validate_checkout(session)
    return [str(e) for e in errors if "Insufficient stock" in str(e)]


def test_last_units_held_by_this_bag_can_be_bought(product):
    cart, _ = _bag(product, 2)
    assert _stock_errors(cart) == []


def test_last_units_can_be_bought_with_a_regional_warehouse(product, sales_region):
    cart, _ = _bag(product, 2)
    assert _stock_errors(cart, country=sales_region.countries[0]) == []


def test_units_held_by_another_shopper_do_not_count(product):
    cart, item = _bag(product, 1)
    _bag(product, 1)
    item.quantity = 2  # wants more than its own reservation
    item.save(update_fields=["quantity"])
    assert len(_stock_errors(cart)) == 1


def test_bag_whose_reservation_has_gone_is_refused(product):
    cart, item = _bag(product, 2)
    StockReservationService.release_reservation(item)
    _bag(product, 2)
    assert len(_stock_errors(cart)) == 1


# --- placing the order


def _place_order(cart, admin_user):
    address = AddressFactory(user=cart.user)
    session = CheckoutService.get_or_create_session(cart)
    CheckoutService.set_shipping_address(session, address_id=address.id)
    CheckoutService.set_billing_address(session, same_as_shipping=True)
    method = ShippingMethodFactory(zones=[ShippingZoneFactory(countries=["US"])])
    CheckoutService.set_shipping_method(session, shipping_method_id=method.id)
    session.payment_provider = PaymentProviderAccountFactory(user=admin_user)
    session.save()
    return CheckoutService.create_order(session)


def _stock(product):
    return {s.warehouse.code: (s.on_hand, s.allocated) for s in product.stock_items.all()}


@pytest.mark.parametrize("on_hand", [2, 3, 10])
def test_order_for_units_held_by_this_bag(product, admin_user, on_hand):
    StockItem.objects.filter(product=product).update(on_hand=on_hand)
    cart, _ = _bag(product, 2)
    ok, message, order = _place_order(cart, admin_user)
    assert ok, message
    assert order.items.get().stock_allocated is True
    assert list(_stock(product).values()) == [(on_hand, 2)]  # allocated once, not twice
    assert not StockReservation.objects.exists()


def test_order_cannot_take_units_held_by_another_shopper(product, admin_user):
    _bag(product, 1)
    cart, item = _bag(product, 1)
    item.quantity = 2
    item.save(update_fields=["quantity"])
    ok, _, order = _place_order(cart, admin_user)
    assert not ok and order is None
    assert list(_stock(product).values()) == [(2, 2)]


def test_order_for_more_than_was_reserved_allocates_all_of_it(product, admin_user):
    cart, item = _bag(product, 1)
    item.quantity = 2  # not the normal way, but then the reservation is too small
    item.save(update_fields=["quantity"])
    ok, message, _ = _place_order(cart, admin_user)
    assert ok, message
    assert list(_stock(product).values()) == [(2, 2)]


def test_order_split_over_two_warehouses(site_settings, warehouse, sales_region, admin_user):
    """The last units of two products, each in its own warehouse."""
    other = WarehouseFactory(region=sales_region)
    products = []
    for place in (warehouse, other):
        product = ProductFactory(track_inventory=True, allow_backorders=False)
        StockItemFactory(product=product, warehouse=place, on_hand=1)
        products.append(product)
    cart, _ = _bag(products[0], 1)
    ok, message, _ = CartService.add_item(cart, products[1].pk, quantity=1)
    assert ok, message
    ok, message, order = _place_order(cart, admin_user)
    assert ok, message
    assert order.items.filter(stock_allocated=True).count() == 2
    assert [list(_stock(product).values()) for product in products] == [[(1, 1)], [(1, 1)]]
