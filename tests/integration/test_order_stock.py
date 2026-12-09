"""
What happens to the stock when the status of an order changes.

Checkout reserves the goods of an order. They leave the stock when staff ship it, and can be
sold again when it is cancelled or refunded first.

Unless a test says otherwise, 10 units are in stock, 2 of them are reserved for others, and
the order is for 3.
"""

import importlib
import threading
import time
from contextlib import contextmanager
from datetime import timedelta
from unittest import mock

import pytest
from django.apps import apps
from django.db import connection
from django.db.models import F
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from catalog.models import StockItem, StockMovement, StockReservation
from catalog.services import fulfillment_service
from migration.models import MigrationJob
from orders.models import Order, OrderItem
from orders.services.order_shipping import choose_status
from shipping.signals import label_purchased
from tests.factories import (
    CartItemFactory,
    OrderFactory,
    OrderItemFactory,
    ProductFactory,
    ProductVariantFactory,
    StockItemFactory,
    WarehouseFactory,
)
from tests.integration.test_payment_retry import (  # noqa: F401  (fixtures)
    ADDRESS,
    Shopper,
    _pay,
    method,
    product,
    providers,
    request_limits,
)
from tests.integration.test_payment_retry_races import _at_once

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.fulfillment]


class Staff:
    """Someone who works in the admin and in the app. Each method is a way to set a status."""

    def __init__(self, user):
        self.admin, self.app = Client(), APIClient()
        self.admin.force_login(user, backend="django.contrib.auth.backends.ModelBackend")
        self.app.force_authenticate(user)

    def set_status(self, way, status, *orders):
        answer = getattr(self, way)(status, *orders)
        assert answer is None or answer.status_code in (200, 302), answer.content
        for order in orders:
            order.refresh_from_db()
            assert order.status == status, answer and answer.content

    def order_list(self, status, *orders):
        data = {"action": f"mark_as_{status}", "_confirmed": "1"}
        data["_selected_action"] = [order.pk for order in orders]
        return self.admin.post(reverse("admin:orders_order_changelist"), data)

    def _order_page(self, order, **data):
        return self.admin.post(reverse("admin:orders_order_change", args=[order.pk]), data)

    def button(self, status, order):
        return self._order_page(order, action=f"mark_as_{status}")

    def dropdown(self, status, order):
        return self._order_page(order, action="change_status", new_status=status)

    def payment(self, action, order):
        assert self._order_page(order, action=action).status_code == 302

    def page_script(self, status, order):
        """The request order-edit.js makes."""
        url = reverse("orders:admin-order-status-update", args=[order.pk])
        return self.admin.post(
            url, {"status": status}, headers={"X-Requested-With": "XMLHttpRequest"}
        )

    def _app(self, name, *args, **data):
        return self.app.post(reverse(f"admin_api:{name}", args=args), data, format="json")

    def app_status(self, status, order):
        return self._app("update_order_status", order.order_number, status=status)

    def app_bulk(self, status, *orders):
        numbers = [order.order_number for order in orders]
        return self._app("bulk_order_status", order_numbers=numbers, status=status)

    def app_fulfill(self, status, *orders):
        return self._app(
            "bulk_order_fulfill", orders=[{"order_number": order.order_number} for order in orders]
        )

    def app_cancel(self, status, order):
        return self._app("cancel_order", order.order_number)

    def document(self, name, order):
        answer = self.app.get(reverse(f"admin_api:{name}", args=[order.order_number]))
        assert answer.status_code == 200, answer.content
        return answer.content

    def label(self, status, order):
        label_purchased.send(sender=None, shipment=mock.Mock(order=order))


@pytest.fixture
def staff(admin_user):
    return Staff(admin_user)


def _stock(on_hand=10, **fields):
    return StockItemFactory(on_hand=on_hand, allocated=2, **fields)


def _order(*lines, reserved=True, **fields):
    """Create an order as checkout leaves it. Without ``reserved``, too little was in stock."""
    order = OrderFactory(**{"status": "processing", "payment_status": "paid", **fields})
    for stock, quantity in lines:
        OrderItemFactory(
            order=order,
            product=stock.product,
            variant=stock.variant,
            warehouse=stock.warehouse,
            quantity=quantity,
            stock_allocated=reserved,
        )
        if reserved:
            StockItem.objects.filter(pk=stock.pk).update(allocated=F("allocated") + quantity)
    return order


def _import_job(user):
    return MigrationJob.objects.create(created_by=user, platform="woocommerce", method="api")


def _numbers(stock):
    """Return what is on hand, and what of that is reserved."""
    stock.refresh_from_db()
    return stock.on_hand, stock.allocated


def _flags(order):
    return set(order.items.values_list("stock_allocated", "stock_fulfilled"))


def _moved(stock):
    return list(
        stock.movements.order_by("pk").values_list(
            "movement_type", "quantity", "previous_quantity", "new_quantity", "order"
        )
    )


# --- Shipping ---


@pytest.mark.parametrize(
    "way",
    [
        "order_list",
        "button",
        "dropdown",
        "page_script",
        "app_status",
        "app_bulk",
        "app_fulfill",
        "label",
    ],
)
def test_goods_leave_the_stock_when_the_order_is_shipped(staff, way):
    stock = _stock()
    order = _order((stock, 3))
    assert _numbers(stock) == (10, 5)
    staff.set_status(way, "shipped", order)
    assert _numbers(stock) == (7, 2)
    assert _flags(order) == {(True, True)}
    assert order.items.get().stock_taken == 3
    assert _moved(stock) == [("fulfillment", -3, 10, 7, order.pk)]


@pytest.mark.parametrize("way", ["order_list", "button", "dropdown", "page_script"])
def test_order_says_who_shipped_it(staff, admin_user, way):
    order = _order((_stock(), 3))
    staff.set_status(way, "shipped", order)
    note = order.order_notes.get()
    assert note.author == admin_user
    assert not note.is_customer_note
    assert "shipped" in note.note.lower()


def test_order_list_writes_no_note_if_the_status_stays(staff):
    order = _order((_stock(), 3))
    staff.set_status("order_list", "processing", order)
    assert not order.order_notes.exists()


@pytest.mark.parametrize(
    "way, module",
    [
        ("button", "orders.admin"),
        ("dropdown", "orders.admin"),
        ("page_script", "orders.views"),
        ("app_status", "admin_api.views.orders"),
    ],
)
def test_new_status_does_not_undo_a_refund_made_meanwhile(staff, way, module):
    """Otherwise the order could be refunded again."""
    order = _order((_stock(), 3), status="shipped")

    def choose(*args):
        refunded = {"status": "refunded", "payment_status": "refunded", "amount_refunded": 75}
        Order.objects.filter(pk=order.pk).update(**refunded)
        choose_status(*args)

    with mock.patch(f"{module}.choose_status", side_effect=choose):
        staff.set_status(way, "delivered", order)
    assert (order.payment_status, order.amount_refunded.amount) == ("refunded", 75)


def test_goods_bought_in_the_shop_leave_the_stock_when_they_are_shipped(
    staff, providers, product, method, django_capture_on_commit_callbacks
):
    shopper = Shopper(django_capture_on_commit_callbacks)
    shopper.add(product, quantity=2)
    shopper.deliver_to(ADDRESS, method)
    _pay(shopper, providers[0][0])
    stock, order = product.stock_items.get(), Order.objects.get()
    assert _numbers(stock) == (5, 2)
    staff.set_status("order_list", "shipped", order)
    assert _numbers(stock) == (3, 0)


def test_each_line_of_each_order_is_deducted(staff):
    mugs, lamps = _stock(), _stock()
    first, second = _order((mugs, 3), (lamps, 1), (mugs, 2)), _order((lamps, 4))
    staff.set_status("order_list", "shipped", first, second)
    assert (_numbers(mugs), _numbers(lamps)) == ((5, 2), (5, 2))
    assert _moved(mugs) == [
        ("fulfillment", -3, 10, 7, first.pk),
        ("fulfillment", -2, 7, 5, first.pk),
    ]
    assert _moved(lamps) == [
        ("fulfillment", -1, 10, 9, first.pk),
        ("fulfillment", -4, 9, 5, second.pk),
    ]


@pytest.mark.parametrize("way", ["order_list", "button", "dropdown", "app_status", "app_bulk"])
def test_delivering_a_shipped_order_changes_nothing_more(staff, way):
    stock = _stock()
    order = _order((stock, 3))
    staff.set_status("order_list", "shipped", order)
    staff.set_status("order_list", "shipped", order)
    order.save()
    staff.set_status(way, "delivered", order)
    order.save()
    assert _numbers(stock) == (7, 2)
    assert len(_moved(stock)) == 1


@pytest.mark.parametrize("way", ["order_list", "button", "dropdown"])
def test_order_that_goes_straight_to_delivered_is_deducted_once(staff, way):
    stock = _stock()
    order = _order((stock, 3))
    staff.set_status(way, "delivered", order)
    order.save()
    assert _numbers(stock) == (7, 2)
    assert _moved(stock) == [("fulfillment", -3, 10, 7, order.pk)]


@pytest.mark.parametrize("way", ["order_list", "button", "app_status"])
def test_backordered_goods_leave_the_stock_when_they_are_shipped(staff, way):
    """Nothing was reserved for them, and they have arrived in the meantime."""
    stock = _stock()
    order = _order((stock, 3), reserved=False)
    staff.set_status(way, "shipped", order)
    assert _numbers(stock) == (7, 2)
    assert _moved(stock) == [("fulfillment", -3, 10, 7, order.pk)]
    staff.set_status(way, "delivered", order)
    order.save()
    assert _numbers(stock) == (7, 2)


def test_backordered_goods_that_are_put_back_wait_for_the_order(staff):
    stock = _stock()
    order = _order((stock, 3), reserved=False)
    staff.set_status("button", "shipped", order)
    staff.set_status("button", "processing", order)
    assert _numbers(stock) == (10, 5)


@pytest.mark.parametrize("reserved", [True, False])
@pytest.mark.parametrize("on_hand, left", [(2, 0), (0, 0), (-1, -1)])
def test_shipping_never_makes_the_stock_negative(staff, on_hand, left, reserved):
    stock = _stock(on_hand=on_hand)
    order = _order((stock, 3), reserved=reserved)
    staff.set_status("button", "shipped", order)
    assert _numbers(stock) == (left, 2)
    # Only what left can come back
    staff.set_status("button", "processing", order)
    assert _numbers(stock)[0] == on_hand


# --- Stock that does not move ---


def test_only_the_variant_that_was_ordered_moves(staff):
    shirt = ProductFactory(product_type="variable", track_inventory=True)
    red, blue = ProductVariantFactory.create_batch(2, product=shirt)
    stock = _stock(product=shirt, variant=red)
    others = [
        _stock(product=shirt, variant=blue),
        _stock(product=shirt),
        _stock(product=shirt, variant=red, warehouse=WarehouseFactory(code="OTHER")),
    ]
    order = _order((stock, 3))
    for status, numbers in [
        ("shipped", (7, 2)),
        ("processing", (10, 5)),
        ("cancelled", (10, 2)),
        ("processing", (10, 5)),
    ]:
        staff.set_status("dropdown", status, order)
        assert _numbers(stock) == numbers, status
        assert [_numbers(other) for other in others] == [(10, 2)] * 3


@pytest.mark.parametrize("way", ["dropdown", "order_list"])
@pytest.mark.parametrize("case", ["untracked", "no warehouse", "imported", "till"])
def test_other_orders_leave_all_stock_alone(staff, admin_user, case, way):
    stock = _stock(product__track_inventory=case != "untracked")
    order = _order(
        (stock, 3),
        reserved=False,
        channel="pos" if case == "till" else "web",
        migration_job=_import_job(admin_user) if case == "imported" else None,
    )
    if case == "no warehouse":
        order.items.update(warehouse=None)
    if case == "untracked":
        order.items.update(stock_allocated=True)  # checkout says so
    for status in ("shipped", "delivered", "processing", "cancelled", "processing", "shipped"):
        staff.set_status(way, status, order)
        assert _numbers(stock) == (10, 2), status
    assert _moved(stock) == []


# --- Taking it back ---


@pytest.mark.parametrize("way", ["order_list", "button", "dropdown", "page_script", "app_status"])
def test_goods_are_put_back_if_staff_say_that_they_were_not_shipped_after_all(staff, way):
    stock = _stock()
    order = _order((stock, 3))
    for _time in range(2):
        staff.set_status("button", "shipped", order)
        assert _numbers(stock) == (7, 2)
        staff.set_status(way, "processing", order)
        order.save()
        assert _numbers(stock) == (10, 5)
    assert sum(quantity for _type, quantity, *_rest in _moved(stock)) == 0


@pytest.mark.parametrize(
    "way, status", [("app_bulk", "pending"), ("dropdown", "pending"), ("order_list", "processing")]
)
def test_goods_are_put_back_if_staff_reopen_an_order_that_was_cancelled_after_shipping(
    staff, way, status
):
    stock = _stock()
    order = _order((stock, 3))
    for step in ("shipped", "cancelled"):
        staff.set_status(way, step, order)
        assert _numbers(stock) == (7, 2)
    staff.set_status(way, status, order)
    assert _numbers(stock) == (10, 5)


def test_two_lines_of_the_same_product_are_put_back_once(staff):
    stock = _stock()
    order = _order((stock, 3), (stock, 2))
    for _time in range(2):
        staff.set_status("button", "shipped", order)
        assert _numbers(stock) == (5, 2)
        staff.set_status("button", "processing", order)
        assert _numbers(stock) == (10, 7)


@pytest.mark.parametrize("status", ["processing", "pending"])
def test_goods_are_still_gone_if_other_code_sets_the_status_back(staff, status):
    stock = _stock()
    order = _order((stock, 3))
    staff.set_status("button", "shipped", order)
    order = Order.objects.get(pk=order.pk)
    order.status = status
    order.save()
    assert _numbers(stock) == (7, 2)
    staff.set_status("button", "shipped", order)
    assert _numbers(stock) == (7, 2)


# --- Cancelling and refunding ---

WAYS_TO_CANCEL = ["order_list", "button", "dropdown", "page_script", "app_bulk"]


@pytest.mark.parametrize("payment_status", ["paid", "unpaid"])
@pytest.mark.parametrize("way", [*WAYS_TO_CANCEL, "app_status", "app_cancel"])
def test_goods_of_a_cancelled_order_can_be_sold_again(staff, way, payment_status):
    stock = _stock()
    order = _order((stock, 3), payment_status=payment_status)
    staff.set_status(way, "cancelled", order)
    assert _numbers(stock) == (10, 2)
    order.save()
    assert _numbers(stock) == (10, 2)


@pytest.mark.parametrize("way", WAYS_TO_CANCEL)
def test_cancelling_after_shipping_does_not_put_goods_back(staff, way):
    stock = _stock()
    order = _order((stock, 3))
    staff.set_status("button", "shipped", order)
    staff.set_status(way, "cancelled", order)
    assert _numbers(stock) == (7, 2)


@pytest.mark.parametrize("way", ["dropdown", "page_script"])
@pytest.mark.parametrize("shipped, numbers", [(False, (10, 2)), (True, (7, 2))])
def test_refunding_frees_only_what_was_not_shipped(staff, way, shipped, numbers):
    stock = _stock()
    order = _order((stock, 3))
    if shipped:
        staff.set_status("button", "shipped", order)
    staff.set_status(way, "refunded", order)
    assert _numbers(stock) == numbers


# --- Reinstating ---

reinstate = pytest.mark.parametrize(
    "way, status",
    [
        ("order_list", "processing"),
        ("button", "processing"),
        ("dropdown", "processing"),
        ("dropdown", "pending"),
        ("page_script", "pending"),
        ("app_status", "pending"),
        ("app_bulk", "pending"),
    ],
)


@reinstate
@pytest.mark.parametrize("payment_status", ["paid", "unpaid"])
def test_goods_of_a_reinstated_order_are_reserved_again(staff, way, status, payment_status):
    stock = _stock()
    order = _order((stock, 3), payment_status=payment_status)
    staff.set_status("button", "cancelled", order)
    staff.set_status(way, status, order)
    assert _numbers(stock) == (10, 5)
    order.save()
    assert _numbers(stock) == (10, 5)
    staff.set_status("button", "shipped", order)
    assert _numbers(stock) == (7, 2)


@reinstate
def test_staff_are_told_which_goods_of_a_reinstated_order_are_gone(staff, way, status):
    mugs, lamps, vases = (_stock(product__name=name) for name in ("Mug", "Lamp", "Vase"))
    order = _order((mugs, 3), (lamps, 3), (vases, 3))
    staff.set_status("button", "cancelled", order)
    StockItem.objects.filter(pk__in=[lamps.pk, vases.pk]).update(on_hand=4)
    staff.set_status(way, status, order)
    order.save()
    assert [_numbers(stock) for stock in (mugs, lamps, vases)] == [(10, 5), (4, 2), (4, 2)]
    note = order.order_notes.get(note__contains="Lamp")
    assert "Vase" in note.note
    assert "Mug" not in note.note
    assert not note.is_customer_note
    # All of them leave the stock if staff ship the order anyway
    staff.set_status("button", "shipped", order)
    assert [_numbers(stock) for stock in (mugs, lamps, vases)] == [(7, 2), (1, 2), (1, 2)]


# --- When something goes wrong ---


@contextmanager
def _stock_cannot_be_changed():
    def refuse(execute, sql, params, many, context):
        if sql.startswith('UPDATE "catalog_stockitem"'):
            # A real error, because that also breaks the transaction around it
            return execute("SELECT 1 / 0", None, many, context)
        return execute(sql, params, many, context)

    with connection.execute_wrapper(refuse):
        yield


@pytest.mark.parametrize("way", ["order_list", "dropdown"])
@pytest.mark.parametrize(
    "earlier, failing, following, numbers",
    [
        ([], "shipped", "delivered", (7, 2)),
        (["shipped"], "processing", "pending", (10, 5)),
        (["cancelled"], "processing", "pending", (10, 5)),
        (["cancelled"], "processing", "shipped", (7, 2)),
    ],
    ids=["shipping", "not shipped after all", "reinstating", "reinstating, then shipping"],
)
def test_error_does_not_undo_the_status_and_the_next_one_tries_again(
    staff, way, earlier, failing, following, numbers
):
    stock = _stock()
    order = _order((stock, 3))
    for status in earlier:
        staff.set_status("dropdown", status, order)
    before = _numbers(stock)
    with _stock_cannot_be_changed():
        staff.set_status(way, failing, order)
    assert _numbers(stock) == before
    staff.set_status("dropdown", following, order)
    assert _numbers(stock) == numbers


# --- At the same moment ---


@pytest.fixture
def slow(monkeypatch):
    """Moving a line takes long enough for someone else to get in between."""
    for name in ("allocate_stock", "fulfill_stock"):
        move = getattr(fulfillment_service, name)

        def slowly(*args, move=move, **kwargs):
            time.sleep(0.3)
            result = move(*args, **kwargs)
            time.sleep(0.3)
            return result

        monkeypatch.setattr(fulfillment_service, name, slowly)


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize(
    "ways", [("button", "button"), ("order_list", "order_list"), ("button", "order_list")], ids=str
)
def test_two_people_who_ship_the_same_order_deduct_it_once(admin_user, slow, ways):
    stock = _stock()
    order = _order((stock, 3))
    people = [Staff(admin_user) for _way in ways]
    _at_once(
        *(
            lambda person=person, way=way: person.set_status(
                way, "shipped", Order.objects.get(pk=order.pk)
            )
            for person, way in zip(people, ways, strict=True)
        )
    )
    assert _numbers(stock) == (7, 2)
    assert len(_moved(stock)) == 1


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("together", [True, False], ids=["one order each", "two orders each"])
def test_two_people_who_ship_the_same_goods_do_not_wait_for_each_other(admin_user, slow, together):
    """An error is only logged, so a deadlock shows in the stock."""
    mugs, lamps = _stock(), _stock()
    selections = [
        [_order(*lines)] if together else [_order(line) for line in lines]
        for lines in ([(mugs, 3), (lamps, 3)], [(lamps, 3), (mugs, 3)])
    ]
    people = [Staff(admin_user) for _selection in selections]
    _at_once(
        *(
            lambda person=person, orders=orders: person.set_status("order_list", "shipped", *orders)
            for person, orders in zip(people, selections, strict=True)
        )
    )
    assert (_numbers(mugs), _numbers(lamps)) == ((4, 2), (4, 2))


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize(
    "status, numbers, taken", [("shipped", (4, 2), 3), ("processing", (10, 8), 0)]
)
def test_two_people_who_reopen_orders_together_with_others_do_not_wait_for_each_other(
    admin_user, slow, status, numbers, taken
):
    """The goods of cancelled orders are reserved first. Then those of the others are moved."""
    mugs, lamps = _stock(), _stock()
    people = [Staff(admin_user), Staff(admin_user)]
    selections = [[_order((mugs, 3)), _order((lamps, 3))], [_order((lamps, 3)), _order((mugs, 3))]]
    for cancelled, other in selections:
        people[0].set_status("button", "cancelled", cancelled)
        if status == "processing":
            people[0].set_status("button", "shipped", other)
    _at_once(
        *(
            lambda person=person, orders=orders: person.set_status("order_list", status, *orders)
            for person, orders in zip(people, selections, strict=True)
        )
    )
    assert (_numbers(mugs), _numbers(lamps)) == (numbers, numbers)
    assert set(OrderItem.objects.values_list("stock_taken", flat=True)) == {taken}


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("way", ["button", "dropdown", "order_list"])
def test_order_that_is_refunded_and_reopened_at_once_has_its_goods_if_it_is_open(
    admin_user, monkeypatch, way
):
    stock = _stock()
    order = _order((stock, 3), status="pending")
    release, released = fulfillment_service.release_stock, threading.Event()

    def slowly(*args, **kwargs):
        result = release(*args, **kwargs)
        released.set()
        time.sleep(0.6)
        return result

    monkeypatch.setattr(fulfillment_service, "release_stock", slowly)
    one, two = Staff(admin_user), Staff(admin_user)
    _at_once(
        lambda: one.dropdown("refunded", order),
        lambda: released.wait(10) and getattr(two, way)("processing", order),
    )
    assert released.is_set()
    order.refresh_from_db()
    assert _numbers(stock) == ((10, 5) if order.status == "processing" else (10, 2))


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("way", ["button", "dropdown", "page_script", "app_status"])
def test_goods_match_the_status_if_one_ships_while_another_sets_it_back(
    admin_user, monkeypatch, way
):
    """The second request read the order as "processing", and chooses that again."""
    stock = _stock()
    order = _order((stock, 3))
    fulfill, shipping = fulfillment_service.fulfill_stock, threading.Event()

    def slowly(*args, **kwargs):
        shipping.set()
        time.sleep(0.6)
        return fulfill(*args, **kwargs)

    monkeypatch.setattr(fulfillment_service, "fulfill_stock", slowly)
    one, two = Staff(admin_user), Staff(admin_user)
    _at_once(
        lambda: one.order_list("shipped", order),
        lambda: shipping.wait(10) and getattr(two, way)("processing", order),
    )
    assert shipping.is_set()
    order.refresh_from_db()
    assert _numbers(stock) == ((10, 5) if order.status == "processing" else (7, 2))


# --- Orders from before this version ---

NOW = timezone.now()


def _days_ago(days):
    return NOW - timedelta(days=days)


def _upgrade():
    migration = importlib.import_module("orders.migrations.0010_free_stock_of_finished_orders")
    migration.free_stock_of_finished_orders(apps, None)


def _old_order(stock, status, quantity=3, **fields):
    """Create an order that got its status when that did not change the stock."""
    order = _order((stock, quantity))
    Order.objects.filter(pk=order.pk).update(status=status, **fields)
    return Order.objects.get(pk=order.pk)


def _put_in_a_cart(stock, quantity):
    StockReservation.objects.create(
        stock_item=stock,
        cart_item=CartItemFactory(product=stock.product, quantity=quantity),
        quantity=quantity,
        warehouse=stock.warehouse,
        expires_at=timezone.now() + timedelta(minutes=15),
    )
    StockItem.objects.filter(pk=stock.pk).update(allocated=F("allocated") + quantity)


def _recount(stock, days_ago):
    """Record that somebody counted the stock, and found what it says."""
    movement = StockMovement.objects.create(
        stock_item=stock,
        movement_type="recount",
        quantity=0,
        previous_quantity=stock.on_hand,
        new_quantity=stock.on_hand,
    )
    StockMovement.objects.filter(pk=movement.pk).update(created_at=_days_ago(days_ago))


@pytest.mark.parametrize(
    "status, sent",
    [
        ("shipped", {}),
        ("delivered", {}),
        ("cancelled", {"tracking_number": "1Z999"}),
        ("cancelled", {"delivered_at": NOW}),
        ("refunded", {"tracking_number": "1Z999"}),
        ("refunded", {"delivered_at": NOW}),
    ],
)
def test_upgrade_takes_shipped_goods_out_of_stock(staff, status, sent):
    shirt = ProductFactory(product_type="variable", track_inventory=True)
    red, blue = ProductVariantFactory.create_batch(2, product=shirt)
    stock, other = (_stock(product=shirt, variant=variant) for variant in (red, blue))
    order = _old_order(stock, status, **sent)
    _upgrade()
    assert _numbers(stock) == (7, 2)
    assert _numbers(other) == (10, 2)
    # They are not deducted again
    staff.set_status("order_list", "delivered", order)
    assert _numbers(stock) == (7, 2)


@pytest.mark.parametrize("quantities", [[3], [2, 1]], ids=["one line", "two lines"])
def test_order_that_was_shipped_before_the_upgrade_can_be_set_back(staff, quantities):
    stock = _stock()
    order = _order(*((stock, quantity) for quantity in quantities))
    Order.objects.filter(pk=order.pk).update(status="shipped")
    _upgrade()
    assert _numbers(stock) == (7, 2)
    for _time in range(2):
        staff.set_status("button", "processing", order)
        assert _numbers(stock) == (10, 5)
        staff.set_status("button", "shipped", order)
        assert _numbers(stock) == (7, 2)


def _returned_at_a_till(order, stock, units):
    """Put refunded goods in stock. Earlier that was not noted on the line of the order."""
    on_hand = _numbers(stock)[0]
    StockItem.objects.filter(pk=stock.pk).update(on_hand=on_hand + units)
    StockMovement.objects.create(
        stock_item=stock,
        movement_type="return",
        quantity=units,
        previous_quantity=on_hand,
        new_quantity=on_hand + units,
        order=order,
    )


@pytest.mark.parametrize("had_label", [False, True], ids=["", "left with a label"])
@pytest.mark.parametrize("quantities, returned", [([3], 1), ([3], 3), ([2, 1], 1), ([1, 2], 2)])
def test_goods_that_came_back_before_the_upgrade_do_not_come_back_again(
    staff, quantities, returned, had_label
):
    stock = _stock()
    other = _old_order(stock, "shipped", quantity=1)
    order = _order(*((stock, quantity) for quantity in quantities))
    Order.objects.filter(pk=order.pk).update(status="shipped")
    if had_label:  # the only goods that were deducted when they were sent
        order.items.update(stock_fulfilled=True)
        StockItem.objects.update(on_hand=F("on_hand") - 3, allocated=F("allocated") - 3)
    _returned_at_a_till(order, stock, returned)
    _upgrade()
    assert _numbers(stock) == (6 + returned, 2)
    taken = list(order.items.order_by("pk").values_list("stock_taken", flat=True))
    assert sum(taken) == 3 - returned
    assert all(units <= ordered for units, ordered in zip(taken, quantities, strict=True))
    for each in (order, other):
        staff.set_status("button", "processing", each)
    assert _numbers(stock) == (10, 6)


def test_goods_that_came_back_to_another_warehouse_before_the_upgrade_stay_there(staff):
    stock = _stock()
    elsewhere = _stock(product=stock.product, warehouse=WarehouseFactory(code="OTHER"))
    order = _old_order(stock, "refunded", tracking_number="1Z999")
    _returned_at_a_till(order, elsewhere, 2)
    _upgrade()
    assert (_numbers(stock), _numbers(elsewhere)) == ((7, 2), (12, 2))
    staff.set_status("button", "processing", order)
    assert (_numbers(stock), _numbers(elsewhere)) == ((8, 5), (12, 2))


def _taken(*orders):
    items = OrderItem.objects.filter(order__in=orders).order_by("pk")
    return list(items.values_list("stock_taken", flat=True))


@pytest.mark.parametrize("on_hand", [0, 1, 2])
@pytest.mark.parametrize("quantities", [[[3]], [[2, 1]], [[1, 2]], [[2], [1]]], ids=str)
def test_only_what_the_upgrade_deducted_can_come_back(staff, quantities, on_hand):
    """One or two orders for 3 units were shipped, but the stock has less."""
    stock = _stock(on_hand=on_hand)
    orders = [_order(*((stock, quantity) for quantity in lines)) for lines in quantities]
    Order.objects.update(status="shipped")
    _upgrade()
    assert _numbers(stock) == (0, 2)
    assert sum(_taken(*orders)) == on_hand
    for order in orders:
        staff.set_status("button", "processing", order)
    assert _numbers(stock) == (on_hand, 5)


def test_goods_that_were_delivered_before_a_recount_can_come_back_completely(staff):
    stock = _stock(on_hand=1)
    order = _old_order(stock, "delivered", delivered_at=_days_ago(5))
    _recount(stock, days_ago=3)
    _upgrade()
    assert (_numbers(stock), _taken(order)) == ((1, 2), [3])
    staff.set_status("button", "processing", order)
    assert _numbers(stock) == (4, 5)


@pytest.mark.parametrize("older", ["delivered", "shipped"])
def test_recount_between_two_orders(older):
    """One was delivered before it. When the other was shipped later, only 1 unit was left."""
    stock = _stock(on_hand=1)
    orders = {}
    for status in sorted(["delivered", "shipped"], key=lambda status: status != older):
        sent = {"delivered_at": _days_ago(5)} if status == "delivered" else {}
        orders[status] = _old_order(stock, status, **sent)
    _recount(stock, days_ago=3)
    _upgrade()
    assert _numbers(stock) == (0, 2)
    assert (_taken(orders["delivered"]), _taken(orders["shipped"])) == ([3], [1])


def test_recount_after_staff_corrected_the_reserved_number(staff):
    """Nothing is left to free, but the goods were gone when the stock was counted."""
    stock = _stock()
    order = _old_order(stock, "delivered", delivered_at=_days_ago(5))
    StockItem.objects.filter(pk=stock.pk).update(allocated=0)
    _recount(stock, days_ago=3)
    _upgrade()
    assert (_numbers(stock), _taken(order)) == ((10, 0), [3])
    staff.set_status("dropdown", "processing", order)
    assert _numbers(stock) == (13, 3)


@pytest.mark.parametrize("on_hand", [10, 5, 4, 2, 1, 0, -2])
def test_upgrade_does_not_change_what_can_be_sold_of_shipped_goods(on_hand):
    """Also if more is reserved than there is."""
    stock = _stock(on_hand=on_hand)
    _old_order(stock, "shipped")
    _upgrade()
    left, reserved = _numbers(stock)
    assert reserved == 2
    assert min(0, on_hand) <= left <= on_hand
    assert max(0, left - reserved) == max(0, on_hand - 5)


@pytest.mark.parametrize("status", ["cancelled", "refunded"])
def test_upgrade_leaves_closed_orders_alone_that_may_not_have_been_shipped(staff, status):
    """Staff may have raised the stock by hand to sell the goods anyway."""
    stock = _stock()
    order = _old_order(stock, status)
    order.order_notes.create(note='Order status changed from "Processing" to "Cancelled"')
    _upgrade()
    assert _numbers(stock) == (10, 5)
    assert _flags(order) == {(True, False)}
    assert _moved(stock) == []
    # Reopening it does not reserve the goods twice, and cancelling it again frees them
    staff.set_status("order_list", "processing", order)
    assert _numbers(stock) == (10, 5)
    staff.set_status("order_list", "cancelled", order)
    assert _numbers(stock) == (10, 2)


@pytest.mark.parametrize("reserved", [8, 7, 6, 4], ids="{} reserved".format)
def test_upgrade_leaves_goods_of_open_orders_and_carts_reserved(reserved):
    """Staff may have lowered the reserved number. Others still get what they ordered."""
    stock = StockItemFactory(on_hand=20, allocated=0)
    _old_order(stock, "pending", quantity=1)
    _old_order(stock, "processing", quantity=2)
    _old_order(stock, "cancelled", quantity=1)  # perhaps shipped
    _put_in_a_cart(stock, 2)
    _old_order(stock, "shipped", quantity=2)
    assert _numbers(stock) == (20, 8)
    StockItem.objects.update(allocated=reserved)
    _upgrade()
    assert _numbers(stock)[1] == min(reserved, 6)


def test_upgrade_never_makes_the_reserved_number_negative():
    """Staff lowered it to 1 by hand."""
    stock = _stock()
    _old_order(stock, "shipped")
    StockItem.objects.update(allocated=1)
    _upgrade()
    assert _numbers(stock) == (9, 0)


@pytest.mark.parametrize(
    "status, dates, counted, numbers",
    [
        ("delivered", {"delivered_at": _days_ago(5)}, [3], (10, 2)),
        ("delivered", {"delivered_at": _days_ago(5)}, [7, 3], (10, 2)),
        ("delivered", {"delivered_at": _days_ago(5)}, [7], (7, 2)),
        ("cancelled", {"delivered_at": _days_ago(5)}, [3], (10, 2)),
        ("shipped", {"updated_at": _days_ago(5)}, [3], (7, 2)),
    ],
    ids=["before", "between two", "after", "cancelled later", "not delivered"],
)
def test_upgrade_does_not_deduct_goods_that_were_delivered_before_a_recount(
    status, dates, counted, numbers
):
    stock = _stock()
    _old_order(stock, status, **dates)
    for days_ago in counted:
        _recount(stock, days_ago)
    _upgrade()
    assert _numbers(stock) == numbers


def test_upgrade_deducts_only_what_was_delivered_after_the_recount():
    stock = _stock()
    _old_order(stock, "delivered", quantity=3, delivered_at=_days_ago(5))
    _recount(stock, days_ago=3)
    _old_order(stock, "delivered", quantity=1, delivered_at=_days_ago(1))
    assert _numbers(stock) == (10, 6)
    _upgrade()
    assert _numbers(stock) == (9, 2)


@pytest.mark.parametrize("status", ["shipped", "delivered", "cancelled"])
@pytest.mark.parametrize("case", ["untracked", "never reserved", "imported"])
def test_upgrade_leaves_other_stock_alone(staff, admin_user, case, status):
    stock = _stock(product__track_inventory=case != "untracked")
    order = _old_order(stock, status)
    StockItem.objects.update(allocated=2)
    order.items.update(stock_allocated=case == "untracked")
    if case == "imported":
        order.items.update(warehouse=None)
        Order.objects.update(migration_job=_import_job(admin_user))
    _upgrade()
    assert _numbers(stock) == (10, 2)
    if status != "cancelled":
        # Nor do goods leave it now that did so before the upgrade
        staff.set_status("order_list", "delivered", order)
        assert _numbers(stock) == (10, 2)
    assert _moved(stock) == []


def test_upgrade_moves_stock_only_once():
    """It only runs once, when stock_taken is added, so that is not compared."""
    stocks = [_stock(on_hand=20) for _number in range(3)]
    for stock in stocks:
        for status in ("pending", "processing", "shipped", "cancelled", "refunded"):
            _old_order(stock, status, quantity=1)
        _old_order(stock, "delivered", quantity=1, delivered_at=_days_ago(5))
        _returned_at_a_till(_old_order(stock, "shipped", quantity=2), stock, 1)
        _old_order(stock, "cancelled", quantity=1, tracking_number="1Z999")
    _put_in_a_cart(stocks[0], 2)
    _recount(stocks[1], days_ago=3)
    StockItem.objects.filter(pk=stocks[2].pk).update(allocated=5)

    def everything():
        return [(_numbers(stock), _moved(stock)) for stock in stocks], list(
            OrderItem.objects.order_by("pk").values_list(
                "stock_allocated", "stock_fulfilled", "stock_released"
            )
        )

    before = everything()
    _upgrade()
    after = everything()
    assert after != before
    _upgrade()
    assert everything() == after
