"""What happens to the stock when an online order is refunded at the till."""

import base64
import re
import time
from datetime import timedelta
from decimal import Decimal
from functools import partial
from unittest.mock import patch

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from attribution.models import AttributionSettings
from catalog.services import fulfillment_service
from orders.models import Order
from orders.services.refund_totals import lock_for_refund
from shipping.models import Shipment
from shipping.services.document_service import DocumentService
from tests.factories import (
    CarrierPresetFactory,
    MobileAuthTokenFactory,
    OrderItemFactory,
    POSShiftFactory,
    POSTerminalFactory,
    WarehouseFactory,
)
from tests.integration.test_order_stock import Staff, _import_job, _numbers, _order, _stock
from tests.integration.test_payment_retry_races import _at_once

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.pos]


@pytest.fixture
def stock(warehouse):
    """10 units, of which 2 are reserved for others."""
    return _stock(warehouse=warehouse)


def _refund(client, order, units=None, line=None, expect=200, **data):
    """Refund an order at a till, or only some units of a line. That is the last, if not given."""
    data = {"refund_type": "full", "refund_method": "cash", "reason": "damaged"} | data
    if units:
        items = [{"order_item_id": (line or order.items.last()).pk, "quantity": units}]
        data |= {"refund_type": "partial", "items": items}
    answer = client.post(f"/api/pos/orders/{order.pk}/refund/", data, format="json")
    assert answer.status_code == expect, answer.content
    order.refresh_from_db()


@pytest.fixture
def refund(pos_manager_client, manager_open_shift):
    return partial(_refund, pos_manager_client)


@pytest.fixture
def staff(admin_user):
    return Staff(admin_user)


@pytest.fixture
def shipped(stock, staff):
    order = _order((stock, 3), total_amount=Decimal("75.00"))
    staff.set_status("button", "shipped", order)
    assert _numbers(stock) == (7, 2)
    return order


@pytest.mark.parametrize("returned, on_hand", [(False, 7), (True, 8)])
def test_only_refunded_units_of_a_shipped_order_can_come_back(
    stock, refund, staff, shipped, returned, on_hand
):
    refund(shipped, units=1, return_to_stock=returned)
    assert shipped.status == "shipped"  # the customer has the rest
    assert _numbers(stock) == (on_hand, 2)
    staff.set_status("button", "delivered", shipped)
    assert _numbers(stock) == (on_hand, 2)


def _refund_the_rest(refund, order):
    """Refund all of a partly refunded order. The cashier is told the amount first."""
    with patch("pos_api.views.orders.time.time", return_value=1000) as clock:
        refund(order, return_to_stock=True, expect=400)
        clock.return_value = 1004
        refund(order, return_to_stock=True)
    assert order.status == "refunded"


def test_full_refund_after_a_partial_one_returns_only_the_rest(stock, refund, shipped):
    refund(shipped, units=1, return_to_stock=True)
    _refund_the_rest(refund, shipped)
    assert _numbers(stock) == (10, 2)


@pytest.mark.parametrize("status, numbers", [("shipped", (7, 2)), ("cancelled", (10, 2))])
def test_status_that_staff_set_during_a_partial_refund_stays(stock, refund, staff, status, numbers):
    """The card provider can take seconds to answer."""
    order = _order((stock, 3), total_amount=Decimal("75.00"))

    def meanwhile(*_args):
        staff.set_status("button", status, Order.objects.get(pk=order.pk))

    with patch("pos_api.views.orders._process_provider_refund_pos", side_effect=meanwhile):
        refund(order, units=1, refund_method="terminal_card")
    assert order.status == status
    assert _numbers(stock) == numbers


@pytest.fixture
def refunded_before(shipped):
    """An older version set shipped orders to "processing" when a part was refunded."""
    Order.objects.filter(pk=shipped.pk).update(status="processing")
    shipped.refresh_from_db()
    return shipped


@pytest.mark.parametrize("way", ["order_list", "button"])
def test_status_that_staff_set_again_does_not_put_goods_back(stock, staff, refunded_before, way):
    staff.set_status(way, "processing", refunded_before)
    assert _numbers(stock) == (7, 2)


@pytest.mark.parametrize("action", ["mark_as_paid", "mark_as_unpaid", "mark_payment_pending"])
def test_payment_buttons_do_not_put_goods_back(stock, staff, refunded_before, action):
    shipped = refunded_before
    staff.payment(action, shipped)
    shipped.refresh_from_db()
    assert shipped.payment_status == action.removeprefix("mark_as_").removeprefix("mark_payment_")
    assert _numbers(stock) == (7, 2)


@pytest.mark.parametrize("returned, on_hand", [(False, 7), (True, 10)])
def test_shipped_order_comes_back_only_if_the_cashier_says_so(
    stock, refund, staff, shipped, returned, on_hand
):
    refund(shipped, return_to_stock=returned)
    assert shipped.status == "refunded"
    assert _numbers(stock) == (on_hand, 2)
    # Staff reopen it. What has not come back yet does so now, and all of it is reserved
    for _time in range(2):
        staff.set_status("button", "processing", shipped)
        assert _numbers(stock) == (10, 5)
        staff.set_status("button", "shipped", shipped)
        assert _numbers(stock) == (7, 2)


def test_unit_that_came_back_at_the_till_is_not_put_back_twice(stock, refund, staff, shipped):
    refund(shipped, units=1, return_to_stock=True)
    staff.set_status("dropdown", "pending", shipped)
    assert _numbers(stock) == (10, 5)


def test_returned_goods_stay_in_stock_if_none_were_counted_when_they_were_sent(
    stock, refund, staff
):
    """The stock said 0, so shipping deducted nothing."""
    type(stock).objects.update(on_hand=0)
    order = _order((stock, 3), total_amount=Decimal("75.00"))
    staff.set_status("button", "shipped", order)
    refund(order, return_to_stock=True)
    assert _numbers(stock) == (3, 2)
    staff.set_status("button", "processing", order)
    assert _numbers(stock) == (3, 5)


def test_two_lines_of_the_same_product_that_came_back_at_the_till(stock, refund, staff):
    order = _order((stock, 3), (stock, 2), total_amount=Decimal("125.00"))
    staff.set_status("button", "shipped", order)
    refund(order, return_to_stock=True)
    assert _numbers(stock) == (10, 2)
    staff.set_status("button", "processing", order)
    assert _numbers(stock) == (10, 7)


@pytest.fixture
def elsewhere(stock):
    """As many units in a warehouse that the till does not belong to."""
    return _stock(product=stock.product, warehouse=WarehouseFactory(code="OTHER"))


@pytest.mark.parametrize("units, at_the_till, left", [(1, 8, 8), (None, 12, 8)])
def test_each_warehouse_gets_back_what_is_still_missing_there(
    stock, elsewhere, refund, staff, units, at_the_till, left
):
    """The customer brings goods to the till that were sent from another warehouse."""
    order = _order((stock, 3), (elsewhere, 2), total_amount=Decimal("125.00"))
    staff.set_status("button", "shipped", order)
    refund(order, units=units, return_to_stock=True)
    assert (_numbers(stock), _numbers(elsewhere)) == ((at_the_till, 2), (left, 2))
    staff.set_status("dropdown", "pending", order)
    assert (_numbers(stock)[1], _numbers(elsewhere)[1]) == (5, 4)
    assert (stock.on_hand, elsewhere.on_hand) == ((11, 9) if units else (12, 8))


@pytest.mark.parametrize(
    "units, status, numbers",
    [
        ([1], "shipped", (8, 2)),
        ([1, 1], "shipped", (9, 2)),
        ([1], "cancelled", (10, 2)),
        ([1, 1], "cancelled", (10, 2)),
        ([1], "refunded", (10, 2)),
    ],
    ids=str,
)
def test_part_of_an_order_is_refunded_before_the_rest_is_shipped(
    stock, elsewhere, refund, staff, units, status, numbers
):
    """The refunded units can be sold again. They never left their own warehouse."""
    order = _order((elsewhere, 3), total_amount=Decimal("75.00"))
    for number in units:
        refund(order, units=number, return_to_stock=True)
        order.refunds.update(processed_at=timezone.now() - timedelta(minutes=1))
    on_hand, reserved = _numbers(elsewhere)
    assert on_hand - reserved == 5 + sum(units)
    staff.set_status("dropdown", status, order)
    assert _numbers(elsewhere) == numbers
    assert _numbers(stock) == (10, 2)


@pytest.mark.parametrize("units", [None, 1], ids=["full", "partial"])
def test_refunding_an_order_that_was_cancelled_before_shipping_adds_nothing(
    stock, refund, staff, units
):
    order = _order((stock, 3), total_amount=Decimal("75.00"))
    staff.set_status("button", "cancelled", order)
    assert _numbers(stock) == (10, 2)
    refund(order, units=units, return_to_stock=True)
    assert _numbers(stock)[0] == 10


@pytest.mark.parametrize("returned", [False, True])
@pytest.mark.parametrize("units", [None, 3], ids=["full", "every unit"])
def test_goods_that_never_left_are_not_added_to_the_stock(stock, refund, returned, units):
    order = _order((stock, 3), total_amount=Decimal("75.00"))
    refund(order, units=units, return_to_stock=returned)
    assert order.status == "refunded"
    assert _numbers(stock) == (10, 2)
    assert not stock.movements.exists()


def test_goods_of_an_imported_order_are_added_to_the_stock(stock, refund, admin_user):
    job = _import_job(admin_user)
    order = _order((stock, 3), reserved=False, status="delivered", migration_job=job)
    order.items.update(warehouse=None)
    refund(order, return_to_stock=True)
    assert _numbers(stock) == (13, 2)


# --- What goes in the parcel ---


@pytest.fixture(autouse=True)
def readable_documents(monkeypatch):
    monkeypatch.setattr("reportlab.rl_config.pageCompression", 0)


@pytest.fixture
def partly_refunded(warehouse, refund):
    """An order for 17 mugs, 19 lamps and 11 vases. 4 mugs and all lamps are refunded first."""
    stocks = [
        _stock(on_hand=50, warehouse=warehouse, product__name=name)
        for name in ("Mug", "Lamp", "Vase")
    ]
    order = _order(*zip(stocks, (17, 19, 11), strict=True), total_amount=Decimal("1750.00"))
    mugs, lamps, _vases = order.items.order_by("pk")
    refund(order, units=4, line=mugs, return_to_stock=True)
    refund(order, units=19, line=lamps, return_to_stock=True)
    return order


def _texts(pdf):
    """Return the texts in a PDF. Each cell of a table is one."""
    return set(re.findall(r"\((.*?)\) Tj", pdf.decode("latin-1")))


def _paper(name, order):
    """Return the texts in a paper that is made for a shipment."""
    shipment = Shipment.objects.create(
        order=order,
        user=order.user,
        carrier_preset=CarrierPresetFactory(),
        origin_country="US",
        dest_country="CA",
        packages=[{"weight": 2400}],
    )
    uri = getattr(DocumentService, f"generate_{name}")(shipment)
    return _texts(base64.b64decode(uri.partition(",")[2]))


@pytest.mark.parametrize("document", ["order_packing_slip_pdf", "order_pick_list_pdf"])
def test_refunded_units_are_not_packed(partly_refunded, staff, document):
    texts = _texts(staff.document(document, partly_refunded))
    assert {"Mug", "13", "Vase", "11"} <= texts
    assert not {"Lamp", "17", "19", "0"} & texts


def test_refunded_goods_without_stock_tracking_are_not_packed_either(
    partly_refunded, refund, staff
):
    posters = OrderItemFactory(order=partly_refunded, product__name="Poster", quantity=23)
    assert not posters.product.track_inventory
    refund(partly_refunded, units=23, line=posters, return_to_stock=True)
    assert partly_refunded.status == "processing"
    texts = _texts(staff.document("order_packing_slip_pdf", partly_refunded))
    assert not {"Poster", "23"} & texts


def test_refund_leaves_reservations_from_before_tracking_was_switched_off(stock, refund):
    """Checkout marks such lines as reserved, although it reserves nothing."""
    order = _order((stock, 3), total_amount=Decimal("75.00"))
    type(stock).objects.filter(pk=stock.pk).update(allocated=2)  # those of others
    stock.product.track_inventory = False
    stock.product.save()
    refund(order, units=1, return_to_stock=True)
    assert _numbers(stock) == (10, 2)
    assert order.items.get().units_to_send == 2


def test_invoice_lists_what_was_ordered(partly_refunded, staff):
    texts = _texts(staff.document("order_invoice_pdf", partly_refunded))
    assert {"Mug", "17", "Lamp", "19", "Vase", "11"} <= texts


@pytest.mark.parametrize(
    "document, details",
    [
        ("packing_slip", set()),
        ("commercial_invoice", {"USD 600.00"}),
        ("customs_form", {"USD 600.00", "1300", "1100", "2400g"}),
    ],
)
def test_papers_of_a_parcel_do_not_list_refunded_units(partly_refunded, document, details):
    """Their weights and values are also those of the 24 units in the parcel, at $25 each."""
    texts = _paper(document, partly_refunded)
    assert {"Mug", "13", "Vase", "11"} | details <= texts
    assert not {"Lamp", "17", "19", "0"} & texts


def _amounts(order):
    """Return subtotal, shipping, tax and total of the commercial invoice."""
    texts = _paper("commercial_invoice", order)
    return {text.removeprefix("USD ") for text in texts if text.startswith("USD ")}


def test_commercial_invoice_adds_up_after_a_partial_refund(stock, refund):
    order = _order(
        (stock, 3),
        subtotal=Decimal("75.00"),
        shipping_cost=Decimal("6.00"),
        tax_amount=Decimal("9.00"),
        total_amount=Decimal("90.00"),
    )
    assert _amounts(order) == {"75.00", "6.00", "9.00", "90.00"}
    refund(order, units=1, return_to_stock=True)
    assert _amounts(order) == {"50.00", "6.00", "9.00", "65.00"}


def test_total_of_the_papers_if_staff_lower_the_quantity_after_a_refund(stock, refund):
    """2 of 3 units were refunded. The line is for one unit by now, and nothing of it is sent."""
    order = _order((stock, 3), total_amount=Decimal("75.00"))
    refund(order, units=2, return_to_stock=True)
    assert order.total_to_send.amount == 25
    order.items.update(quantity=1)
    Order.objects.filter(pk=order.pk).update(total_amount=25)
    order = Order.objects.get(pk=order.pk)
    assert order.total_to_send.amount == 0


def test_warehouse_with_nothing_to_send_is_not_on_the_pick_list(stock, refund, staff):
    harbour = _stock(warehouse=WarehouseFactory(code="HARBOUR", name="Harbour"))
    order = _order((stock, 3), (harbour, 2), total_amount=Decimal("125.00"))
    headings = ["Warehouse: Harbour", f"Warehouse: {stock.warehouse.name}"]
    texts = _texts(staff.document("order_pick_list_pdf", order))
    assert [heading in texts for heading in headings] == [True, True]
    refund(order, units=2, return_to_stock=True)
    texts = _texts(staff.document("order_pick_list_pdf", order))
    assert [heading in texts for heading in headings] == [False, True]


# --- Bundles ---


@pytest.fixture
def gift_sets(warehouse):
    """Two gift sets were ordered, each with 13 mugs and 17 lamps. 50 of both are in stock."""
    mugs, lamps = (_stock(on_hand=50, warehouse=warehouse) for _part in range(2))
    order = _order((mugs, 26), (lamps, 34), total_amount=Decimal("50.00"))
    sets = OrderItemFactory(
        order=order, product__name="Gift set", product__product_type="bundle", quantity=2
    )
    order.items.exclude(pk=sets.pk).update(parent_bundle=sets, unit_price=0, total_price=0)
    assert (_numbers(mugs), _numbers(lamps)) == ((50, 28), (50, 36))
    return order, mugs, lamps


def test_parts_of_a_refunded_bundle_are_not_sent(gift_sets, refund, staff):
    order, mugs, lamps = gift_sets
    refund(order, units=1, return_to_stock=True)
    assert (_numbers(mugs), _numbers(lamps)) == ((50, 15), (50, 19))
    texts = _texts(staff.document("order_packing_slip_pdf", order))
    assert {"Gift set", "1", "13", "17"} <= texts
    assert not {"2", "26", "34"} & texts
    staff.set_status("button", "shipped", order)
    assert (_numbers(mugs), _numbers(lamps)) == ((37, 2), (33, 2))


def test_parts_of_a_refunded_bundle_come_back(gift_sets, refund, staff):
    order, mugs, lamps = gift_sets
    staff.set_status("button", "shipped", order)
    assert (_numbers(mugs), _numbers(lamps)) == ((24, 2), (16, 2))
    refund(order, units=1, return_to_stock=True)
    assert (_numbers(mugs), _numbers(lamps)) == ((37, 2), (33, 2))
    # The packing slip still says what was sent
    assert {"Gift set", "2", "26", "34"} <= _texts(staff.document("order_packing_slip_pdf", order))


@pytest.mark.parametrize("shipped", [False, True], ids=["waiting", "shipped"])
def test_parts_of_the_other_bundle_follow_with_the_rest_of_the_refund(
    gift_sets, refund, staff, shipped
):
    order, mugs, lamps = gift_sets
    if shipped:
        staff.set_status("button", "shipped", order)
    refund(order, units=1, return_to_stock=True)
    _refund_the_rest(refund, order)
    assert (_numbers(mugs), _numbers(lamps)) == ((50, 2), (50, 2))


# --- At the same moment ---


def test_cash_is_not_paid_out_if_staff_refund_the_order_meanwhile(stock, refund, shipped):
    def lock(*args):
        Order.objects.filter(pk=shipped.pk).update(amount_refunded=Decimal("25.00"))
        return lock_for_refund(*args)

    with patch("pos_api.views.orders.lock_for_refund", side_effect=lock):
        refund(shipped, return_to_stock=True, expect=409)
    assert shipped.status == "shipped"
    assert not shipped.refunds.exists()
    assert _numbers(stock) == (7, 2)


@pytest.fixture
def till(pos_manager_user, monkeypatch):
    """Return a till in a warehouse. Moving stock takes long enough for another to get in between."""
    for name in ("release_stock", "return_refunded"):
        move = getattr(fulfillment_service, name)

        def slowly(*args, move=move, **kwargs):
            result = move(*args, **kwargs)
            time.sleep(0.5)
            return result

        monkeypatch.setattr(fulfillment_service, name, slowly)
    # Every store has this. If the first refund had to create it, the second would wait for that
    AttributionSettings.objects.get_or_create(pk=1)

    def till(warehouse):
        terminal = POSTerminalFactory(warehouse=warehouse)
        POSShiftFactory(terminal=terminal, cashier=pos_manager_user)
        token = MobileAuthTokenFactory(user=pos_manager_user)
        client = APIClient()
        client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {token.token}", HTTP_X_TERMINAL_UUID=str(terminal.uuid)
        )
        return client

    return till


@pytest.mark.django_db(transaction=True)
def test_two_tills_that_refund_goods_of_each_others_warehouse(till, stock, elsewhere):
    """Neither order was shipped. An error is only logged, so a deadlock shows in the stock."""
    orders = [_order((place, 3), total_amount=Decimal("75.00")) for place in (stock, elsewhere)]
    tills = [till(elsewhere.warehouse), till(stock.warehouse)]
    _at_once(
        *(partial(_refund, *pair, return_to_stock=True) for pair in zip(tills, orders, strict=True))
    )
    assert [order.status for order in orders] == ["refunded", "refunded"]
    assert (_numbers(stock), _numbers(elsewhere)) == ((10, 2), (10, 2))


@pytest.mark.django_db(transaction=True)
def test_two_tills_that_take_back_the_same_goods(till, stock, staff):
    lamps = _stock(warehouse=stock.warehouse)
    orders = [
        _order(*lines, total_amount=Decimal("150.00"))
        for lines in ([(stock, 3), (lamps, 3)], [(lamps, 3), (stock, 3)])
    ]
    staff.set_status("order_list", "shipped", *orders)
    assert (_numbers(stock), _numbers(lamps)) == ((4, 2), (4, 2))
    _at_once(
        *(partial(_refund, till(stock.warehouse), order, return_to_stock=True) for order in orders)
    )
    assert (_numbers(stock), _numbers(lamps)) == ((10, 2), (10, 2))
