"""
Manual discounts given at the till come off what the customer pays.

They used to be shown on the line but left out of the total charged: the customer paid the
undiscounted price. Every till payment path now charges one price (till_pricing): the
lines, less line and sale manual discounts, less vouchers, plus tax on the lines after the
manual discounts.
"""

import uuid
from decimal import Decimal

import pytest
from django.utils import timezone

from tests.factories import TaxRateFactory
from tests.helpers import assert_pos_success

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

CASH_URL = "/api/pos/checkout/cash/"
SPLIT_URL = "/api/pos/checkout/split/"
OFFLINE_URL = "/api/pos/sync/offline-transactions/"


def _cents(amount):
    return Decimal(amount).quantize(Decimal("0.01"))


def _add_with_ten_percent_off(pos_client, product):
    response = pos_client.post("/api/pos/cart/items/", {"product_id": product.id, "quantity": 2})
    cart = assert_pos_success(response)["cart"]
    item_id = cart["items"][0]["id"]
    response = pos_client.post(
        f"/api/pos/cart/items/{item_id}/discount/",
        {"discount_type": "percentage", "discount_value": 10},
        format="json",
    )
    return assert_pos_success(response)["cart"]


@pytest.fixture
def tax_ten_percent(db):
    return TaxRateFactory(country="US", rate=Decimal("0.1000"))


class TestOnlineTill:
    def test_cash_sale_charges_the_discounted_price_and_tax_on_it(
        self,
        pos_client,
        open_shift,
        product_with_stock,
        staff_discount_config,
        tax_ten_percent,
    ):
        from orders.models import Order

        lines = product_with_stock.price.amount * 2
        net = _cents(lines * Decimal("0.9"))
        expected = net + _cents(net / 10)

        cart = _add_with_ten_percent_off(pos_client, product_with_stock)
        assert Decimal(cart["total"]) == expected
        assert Decimal(cart["tax_amount"]) == _cents(net / 10)

        data = assert_pos_success(pos_client.post(CASH_URL, {"amount_tendered": str(expected)}))

        order = Order.objects.get(order_number=data["order"]["order_number"])
        assert order.total_amount.amount == expected
        assert order.discount_amount.amount == lines - net
        assert order.tax_amount.amount == _cents(net / 10)

    def test_split_charges_the_discounted_price(
        self, pos_client, open_shift, product_with_stock, staff_discount_config
    ):
        from orders.models import Order

        expected = _cents(product_with_stock.price.amount * 2 * Decimal("0.9"))
        _add_with_ten_percent_off(pos_client, product_with_stock)

        response = pos_client.post(
            SPLIT_URL,
            {
                "payments": [
                    {"method": "cash", "amount": "10.00"},
                    {"method": "card", "amount": str(expected - 10)},
                ]
            },
            format="json",
        )

        data = assert_pos_success(response)
        order = Order.objects.get(order_number=data["order"]["order_number"])
        assert (order.payment_status, order.total_amount.amount) == ("paid", expected)


def _offline_sale(terminal, cashier, product, paid, **extra):
    sale = {
        "local_id": f"offline-{uuid.uuid4().hex[:12]}",
        "terminal_uuid": str(terminal.uuid),
        "cashier_id": cashier.id,
        "items": [
            {
                "product_id": product.id,
                "quantity": 2,
                "unit_price": str(product.price.amount),
                **extra.pop("item", {}),
            }
        ],
        "payments": [{"method": "cash", "amount": str(paid)}],
        "format": 2,
        "voucher_codes": [],
        "created_at": timezone.now().isoformat(),
    }
    sale.update(extra)
    return sale


class TestOfflineTill:
    def test_discount_within_the_cashiers_limit_is_given(
        self,
        pos_client,
        pos_terminal,
        pos_staff_user,
        product_with_stock,
        open_shift,
        staff_discount_config,
    ):
        from orders.models import Order

        lines = product_with_stock.price.amount * 2
        paid = _cents(lines * Decimal("0.9"))
        sale = _offline_sale(
            pos_terminal,
            pos_staff_user,
            product_with_stock,
            paid,
            item={"manual_discount": {"amount": str(lines - paid), "percent": "10.00"}},
        )

        data = assert_pos_success(
            pos_client.post(OFFLINE_URL, {"transactions": [sale]}, format="json")
        )

        assert data["warnings"] == []
        order = Order.objects.get(external_id=sale["local_id"])
        assert (order.payment_status, order.total_amount.amount) == ("paid", paid)

    def test_discount_over_the_limit_without_approval_is_owed(
        self,
        pos_client,
        pos_terminal,
        pos_staff_user,
        product_with_stock,
        open_shift,
        staff_discount_config,
    ):
        from orders.models import Order

        lines = product_with_stock.price.amount * 2
        paid = _cents(lines * Decimal("0.7"))
        sale = _offline_sale(
            pos_terminal,
            pos_staff_user,
            product_with_stock,
            paid,
            manual_discount={"amount": str(lines - paid), "percent": "30.00"},
        )

        data = assert_pos_success(
            pos_client.post(OFFLINE_URL, {"transactions": [sale]}, format="json")
        )

        codes = [warning["code"] for warning in data["warnings"]]
        assert codes == ["DISCOUNT_NOT_ALLOWED", "PAYMENT_SHORTFALL"]
        order = Order.objects.get(external_id=sale["local_id"])
        assert order.payment_status == "partially_paid"
        assert order.total_amount.amount == lines

    def test_discount_over_the_limit_approved_by_a_manager_is_given(
        self,
        pos_client,
        pos_terminal,
        pos_staff_user,
        pos_manager_user,
        product_with_stock,
        open_shift,
        staff_discount_config,
        manager_discount_config,
    ):
        from orders.models import Order

        lines = product_with_stock.price.amount * 2
        paid = _cents(lines * Decimal("0.7"))
        sale = _offline_sale(
            pos_terminal,
            pos_staff_user,
            product_with_stock,
            paid,
            manual_discount={
                "amount": str(lines - paid),
                "percent": "30.00",
                "approved_by_id": pos_manager_user.id,
            },
        )

        data = assert_pos_success(
            pos_client.post(OFFLINE_URL, {"transactions": [sale]}, format="json")
        )

        # The approval could not be checked offline: it is given, and flagged
        assert [w["code"] for w in data["warnings"]] == ["OFFLINE_APPROVAL_UNVERIFIED"]
        order = Order.objects.get(external_id=sale["local_id"])
        assert (order.payment_status, order.total_amount.amount) == ("paid", paid)


class TestTheTillsExample:
    """The till app's own example: two lines, a 3.00 line discount, 10% off the sale, a
    2.00 voucher and tax on the lines after the manual discounts come to 21.12."""

    @pytest.fixture
    def sale(self, db, pos_staff_user, site_settings):
        from tests.factories import (
            POSStaffDiscountFactory,
            ProductFactory,
            VoucherFactory,
        )

        POSStaffDiscountFactory(
            user=pos_staff_user, max_discount_percentage=Decimal("20.00"), cashier_pin="1234"
        )
        # 19.80 taxed at 16.77% is 3.32
        TaxRateFactory(country="US", rate=Decimal("0.1677"))
        VoucherFactory(code="SAVE2", discount_type="fixed", discount_value=Decimal("2.00"))
        return (
            ProductFactory(status="published", price=Decimal("10.00")),
            ProductFactory(status="published", price=Decimal("5.00")),
        )

    def test_online_till_charges_21_12(self, pos_client, open_shift, sale):
        ten, five = sale
        cart = assert_pos_success(
            pos_client.post("/api/pos/cart/items/", {"product_id": ten.id, "quantity": 2})
        )["cart"]
        assert_pos_success(
            pos_client.post(
                f"/api/pos/cart/items/{cart['items'][0]['id']}/discount/",
                {"discount_type": "fixed", "discount_value": 3},
                format="json",
            )
        )
        assert_pos_success(pos_client.post("/api/pos/cart/items/", {"product_id": five.id}))
        assert_pos_success(pos_client.post("/api/pos/cart/voucher/", {"code": "SAVE2"}))
        cart = assert_pos_success(
            pos_client.post(
                "/api/pos/cart/manual-discount/",
                {"discount_type": "percentage", "discount_value": 10},
                format="json",
            )
        )["cart"]

        assert cart["manual_discount"]["calculated_amount"] == "2.20"
        assert "approved_by_id" in cart["manual_discount"]
        assert cart["items"][0]["manual_discount"]["calculated_amount"] == "3.00"
        assert "approved_by_id" in cart["items"][0]["manual_discount"]
        assert cart["discount_amount"] == "2.00"
        assert cart["tax_amount"] == "3.32"
        assert cart["total"] == "21.12"

        from orders.models import Order

        data = assert_pos_success(pos_client.post(CASH_URL, {"amount_tendered": "30.00"}))
        order = Order.objects.get(order_number=data["order"]["order_number"])
        assert order.total_amount.amount == Decimal("21.12")
        assert Decimal(data["change_given"]) == Decimal("8.88")

    def test_offline_format_2_sale_of_21_12_is_paid(
        self, pos_client, pos_terminal, pos_staff_user, open_shift, sale
    ):
        from orders.models import Order

        ten, five = sale
        local_id = f"offline-{uuid.uuid4().hex[:12]}"
        upload = {
            "format": 2,
            "local_id": local_id,
            "terminal_uuid": str(pos_terminal.uuid),
            "cashier_id": pos_staff_user.id,
            "customer_id": None,
            "items": [
                {
                    "product_id": ten.id,
                    "variant_id": None,
                    "quantity": 2,
                    "unit_price": "10.00",
                    "manual_discount": {"amount": "3.00"},
                },
                {"product_id": five.id, "variant_id": None, "quantity": 1, "unit_price": "5.00"},
            ],
            "payments": [{"method": "cash", "amount": "21.12", "amount_tendered": "30"}],
            "created_at": timezone.now().isoformat(),
            "voucher_codes": ["SAVE2"],
            "manual_discount": {"amount": "2.20", "percent": "10.00"},
        }

        data = assert_pos_success(
            pos_client.post(OFFLINE_URL, {"transactions": [upload]}, format="json")
        )

        assert (data["processed"], data["failed"], data["warnings"]) == (1, 0, [])
        order = Order.objects.get(external_id=local_id)
        assert (order.payment_status, order.total_amount.amount) == ("paid", Decimal("21.12"))
        assert order.tax_amount.amount == Decimal("3.32")
        assert order.discount_amount.amount == Decimal("7.20")
