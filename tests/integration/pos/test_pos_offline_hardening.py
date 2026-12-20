"""
Offline sales are checked against what the till could really have done.

A line below the catalogue's price needs a cashier who may change prices; a sale's time must
be ahead of the server's clock or outside its cashier's shifts only to be flagged, never refused; the
uploader must be allowed on the till; a till's local ids are its own; and a gift card sold
offline is flagged with what was paid for it.
"""

import uuid
from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from tests.helpers import assert_pos_success

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

URL = "/api/pos/sync/offline-transactions/"


def _sale(terminal, cashier, product, unit_price=None, paid=None, **extra):
    unit_price = Decimal(unit_price or product.price.amount)
    return {
        "format": 2,
        "voucher_codes": [],
        "local_id": f"offline-{uuid.uuid4().hex[:12]}",
        "terminal_uuid": str(terminal.uuid),
        "cashier_id": cashier.id,
        "items": [{"product_id": product.id, "quantity": 1, "unit_price": str(unit_price)}],
        "payments": [{"method": "cash", "amount": str(paid or unit_price)}],
        "created_at": timezone.now().isoformat(),
        **extra,
    }


def _upload(client, sale):
    return client.post(URL, {"transactions": [sale]}, format="json")


def _order(sale):
    from orders.models import Order

    return Order.objects.get(external_id=sale["local_id"])


def _shift_paid_into(sale):
    from pos_app.models import POSPayment

    return POSPayment.objects.get(order=_order(sale)).shift


class TestPrices:
    def test_a_price_off_the_catalogues_is_flagged_and_not_repriced(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        listed = product_with_stock.price.amount
        sale = _sale(pos_terminal, pos_staff_user, product_with_stock, unit_price=listed - 5)

        data = assert_pos_success(_upload(pos_client, sale))

        assert [w["code"] for w in data["warnings"]] == ["UNAPPROVED_PRICE"]
        order = _order(sale)
        assert order.payment_status == "paid"
        assert order.total_amount.amount == listed - 5

    def test_a_price_within_the_tolerance_is_not_flagged(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        listed = product_with_stock.price.amount
        sale = _sale(
            pos_terminal, pos_staff_user, product_with_stock, unit_price=listed - Decimal("0.02")
        )

        assert assert_pos_success(_upload(pos_client, sale))["warnings"] == []

    def test_a_price_the_cashier_overrode_with_permission_stands(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        from django.core.cache import cache

        from staff_roles.models import StaffRole

        StaffRole.objects.filter(group__name="POS Cashiers").update(
            pos_permissions={"pos_access": True, "pos_price_override": True}
        )
        cache.clear()
        sale = _sale(
            pos_terminal,
            pos_staff_user,
            product_with_stock,
            unit_price=product_with_stock.price.amount - 5,
        )
        sale["items"][0]["price_overridden"] = True

        data = assert_pos_success(_upload(pos_client, sale))

        assert data["warnings"] == []
        assert _order(sale).payment_status == "paid"


class TestSaleTime:
    def test_a_sale_from_a_till_whose_clock_runs_ahead_is_recorded_and_flagged(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        ahead = timezone.now() + timedelta(hours=1)
        sale = _sale(
            pos_terminal,
            pos_staff_user,
            product_with_stock,
            created_at=ahead.isoformat(),
        )

        data = assert_pos_success(_upload(pos_client, sale))

        assert (data["failed"], data["processed"]) == (0, 1)
        assert [w["code"] for w in data["warnings"]] == ["SALE_TIME_ADJUSTED"]
        order = _order(sale)
        assert order.payment_status == "paid"
        assert order.paid_at < ahead
        assert order.metadata["till_time"] == ahead.isoformat()
        assert _shift_paid_into(sale) == open_shift

    def test_a_sale_before_its_cashiers_shift_is_recorded_and_flagged(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        sale = _sale(
            pos_terminal,
            pos_staff_user,
            product_with_stock,
            created_at=(open_shift.started_at - timedelta(hours=1)).isoformat(),
        )

        data = assert_pos_success(_upload(pos_client, sale))

        assert data["failed"] == 0
        assert [w["code"] for w in data["warnings"]] == ["SALE_SHIFT_UNVERIFIED"]
        # No shift began before the sale, so the cashier's latest shift takes it
        assert _shift_paid_into(sale) == open_shift

    def test_a_sale_outside_any_shift_goes_to_the_latest_shift_that_began_before_it(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        from pos_app.models import POSShift

        now = timezone.now()
        POSShift.objects.filter(pk=open_shift.pk).update(
            started_at=now - timedelta(hours=5), ended_at=now - timedelta(hours=4)
        )
        sale = _sale(
            pos_terminal,
            pos_staff_user,
            product_with_stock,
            created_at=(now - timedelta(hours=2)).isoformat(),
        )

        data = assert_pos_success(_upload(pos_client, sale))

        assert [w["code"] for w in data["warnings"]] == ["SALE_SHIFT_UNVERIFIED"]
        assert _shift_paid_into(sale) == open_shift

    def test_a_sale_by_a_cashier_with_no_shift_on_this_till_is_recorded_with_no_shift(
        self,
        pos_client,
        pos_terminal,
        pos_staff_user,
        pos_manager_user,
        product_with_stock,
        open_shift,
    ):
        sale = _sale(pos_terminal, pos_manager_user, product_with_stock)

        data = assert_pos_success(_upload(pos_client, sale))

        assert data["failed"] == 0
        assert [w["code"] for w in data["warnings"]] == [
            "SALE_SHIFT_UNVERIFIED",
            "OFFLINE_CASHIER_NAMED",
        ]
        assert _shift_paid_into(sale) is None


class TestWhoAndWhere:
    def test_an_uploader_not_assigned_to_the_till_is_refused(
        self,
        pos_client,
        pos_terminal,
        pos_staff_user,
        pos_manager_user,
        product_with_stock,
        open_shift,
    ):
        pos_terminal.assigned_users.add(pos_manager_user)
        sale = _sale(pos_terminal, pos_staff_user, product_with_stock)

        data = assert_pos_success(_upload(pos_client, sale))

        assert data["errors"][0]["code"] == "TERMINAL_NOT_AUTHORIZED"

    def test_another_tills_local_id_answers_409_without_its_warnings(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        from orders.models import Order
        from tests.factories import POSTerminalFactory

        sale = _sale(pos_terminal, pos_staff_user, product_with_stock, paid="1.00")
        assert assert_pos_success(_upload(pos_client, sale))["warnings"]
        order = _order(sale)
        Order.objects.filter(pk=order.pk).update(
            pos_terminal=POSTerminalFactory(warehouse=pos_terminal.warehouse)
        )

        response = _upload(pos_client, sale)

        assert response.status_code == 409
        data = response.json()
        assert data["warnings"] == []
        assert data["errors"][0]["code"] == "LOCAL_ID_CONFLICT"


class TestGiftCardsSoldOffline:
    def test_the_note_says_what_was_paid_and_how(
        self, pos_client, pos_terminal, pos_staff_user, open_shift
    ):
        from tests.factories import ProductFactory

        gift_card = ProductFactory(
            product_type="gift_card", status="published", price=Decimal("50.00")
        )
        sale = _sale(pos_terminal, pos_staff_user, gift_card, paid="30.00")

        data = assert_pos_success(_upload(pos_client, sale))

        warning = next(w for w in data["warnings"] if w["code"] == "GIFT_CARD_NOT_ISSUED")
        assert "50.00" in warning["message"]
        assert "cash" in warning["message"] and "30.00" in warning["message"]
        assert "only partly paid" in warning["message"]
