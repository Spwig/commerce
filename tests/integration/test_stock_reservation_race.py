"""
Two database connections and one reservation.

The expiry job read a reservation, gave its units back and then deleted it. If a
checkout had bought the units in between, they were free again and could be sold twice.
"""

import threading
import time

import pytest
from django.db import connection, transaction
from django.utils import timezone

from cart.services.cart_service import CartService
from catalog.models import StockReservation
from catalog.services.stock_reservation import StockReservationService
from tests.factories import CartFactory, ProductFactory, StockItemFactory, UserFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]
real_commits = pytest.mark.django_db(transaction=True)  # for the other connection to see


def _product(warehouse, on_hand):
    product = ProductFactory(track_inventory=True, allow_backorders=False)
    StockItemFactory(product=product, warehouse=warehouse, on_hand=on_hand)
    return product


def _bag(*products):
    cart = CartFactory(user=UserFactory())
    items = []
    for product in products:
        ok, message, item = CartService.add_item(cart, product.pk, quantity=1)
        assert ok, message
        items.append(item)
    return items


def _allocated(product):
    return product.stock_items.get().allocated


def _in_threads(*functions):
    """Run the functions at the same time, each with its own connection."""
    errors = []

    def run(function):
        try:
            function()
        except Exception as exc:  # noqa: BLE001 — reported below
            errors.append(exc)
        finally:
            connection.close()

    threads = [threading.Thread(target=run, args=(function,)) for function in functions]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=60)
    assert not any(thread.is_alive() for thread in threads)
    assert errors == []


@real_commits
def test_expiry_leaves_units_alone_that_a_checkout_is_buying(site_settings, warehouse):
    product = _product(warehouse, on_hand=1)
    (item,) = _bag(product)
    StockReservation.objects.update(expires_at=timezone.now())
    bought = threading.Event()

    def checkout():
        with transaction.atomic():
            assert StockReservationService.convert_reservation_to_order_allocation(item, warehouse)
            bought.set()
            time.sleep(1)  # waiting for the payment provider

    def expire():
        assert bought.wait(timeout=30)
        StockReservationService.release_expired_reservations()

    _in_threads(checkout, expire)

    assert _allocated(product) == 1
    assert not StockReservation.objects.exists()


def test_expiry_leaves_a_reservation_alone_that_was_extended(site_settings, warehouse):
    product = _product(warehouse, on_hand=1)
    (item,) = _bag(product)
    StockReservation.objects.update(expires_at=timezone.now())
    StockReservationService.extend_reservation(item)

    assert StockReservationService.release_expired_reservations() == 0
    assert _allocated(product) == 1


@real_commits
def test_two_shoppers_with_the_same_products_do_not_block_each_other(site_settings, warehouse):
    """They added them in opposite order, and both wait for the payment provider."""
    one, two = _product(warehouse, on_hand=5), _product(warehouse, on_hand=5)
    bags = [_bag(one, two), _bag(two, one)]
    start = threading.Barrier(2)

    def checkout(items):
        with transaction.atomic():
            for item in items:
                start.wait(timeout=30)
                assert StockReservationService.convert_reservation_to_order_allocation(
                    item, warehouse
                )

    _in_threads(*(lambda items=items: checkout(items) for items in bags))

    assert (_allocated(one), _allocated(two)) == (2, 2)
