"""
Staff and import paths keep a voucher's limits.

Importing a voucher whose restriction can't be read is refused rather than
imported without it. Staff applying a voucher to an order check its country
rule against the billing country when nothing ships, as checkout does, and a
voucher that takes nothing off is refused rather than used up.
"""

from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from migration.sync.serializers.commerce_rules import CommerceRulesSerializer
from orders.forms import OrderVoucherApplicationForm
from orders.utils import apply_voucher_to_order
from tests.factories import (
    OrderFactory,
    OrderItemFactory,
    ProductFactory,
    UserFactory,
    VoucherFactory,
)
from vouchers.models import VoucherCode, VoucherRestriction, VoucherUsage

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.vouchers]


def _restrict(voucher, kind, value, inclusive=True):
    return VoucherRestriction.objects.create(
        voucher=voucher, restriction_type=kind, restriction_value=value, is_inclusive=inclusive
    )


def _import(*vouchers):
    items = [{"_model": "VoucherCode", **voucher} for voucher in vouchers]
    return CommerceRulesSerializer().import_data({"items": items})


def _voucher_item(code, restrictions):
    return {
        "code": code,
        "name": code,
        "discount_type": "percentage",
        "discount_value": "10.00",
        "is_active": True,
        "_restrictions": restrictions,
    }


class TestImportNeverDropsARestriction:
    def test_existing_voucher_with_an_unreadable_restriction_keeps_its_old_limits(
        self, site_settings
    ):
        voucher = VoucherFactory(code="MONDAYS", currency="USD")
        _restrict(voucher, "day_of_week", "Monday")

        result = _import(
            _voucher_item(
                "MONDAYS",
                [{"restriction_type": "day_of_week", "restriction_value": "Monday, Mon"}],
            )
        )

        assert result["failed"] == 1 and result["synced"] == 0
        assert "MONDAYS" in result["errors"][0] and "day_of_week" in result["errors"][0]
        assert list(voucher.restrictions.values_list("restriction_value", flat=True)) == ["Monday"]

    def test_new_voucher_with_an_unreadable_restriction_is_not_created(self, site_settings):
        result = _import(
            _voucher_item(
                "ANYDAY",
                [{"restriction_type": "time_of_day", "restriction_value": "9am to 5pm"}],
            )
        )

        assert result["failed"] == 1
        assert not VoucherCode.objects.filter(code="ANYDAY").exists()

    def test_voucher_with_readable_restrictions_is_imported_with_them(self, site_settings):
        result = _import(
            _voucher_item(
                "WEEKEND",
                [{"restriction_type": "day_of_week", "restriction_value": "Saturday,Sunday"}],
            )
        )

        assert result["synced"] == 1
        assert VoucherCode.objects.get(code="WEEKEND").restrictions.count() == 1


@pytest.fixture
def digital_order(site_settings):
    """An order with nothing to ship: no shipping country, billed to the US."""
    order = OrderFactory(
        user=UserFactory(),
        shipping_country="",
        billing_same_as_shipping=False,
        billing_country="US",
        subtotal=Decimal("40.00"),
        total_amount=Decimal("40.00"),
    )
    OrderItemFactory(
        order=order,
        product=ProductFactory(
            product_type="digital", requires_shipping=False, price=Decimal("40.00")
        ),
    )
    return order


class TestStaffCountryFollowsCheckout:
    @pytest.mark.parametrize("value,inclusive", [("US", True), ("GB", False)])
    def test_billing_country_counts_when_nothing_ships(self, digital_order, value, inclusive):
        voucher = VoucherFactory(code="USONLY", currency="USD")
        _restrict(voucher, "shipping_country", value, inclusive=inclusive)

        form = OrderVoucherApplicationForm({"voucher_code": "USONLY"}, order=digital_order)
        assert form.is_valid(), form.errors

        ok, _message, _voucher = apply_voucher_to_order(digital_order, "USONLY")
        assert ok

    def test_billing_country_outside_the_rule_is_refused(self, digital_order):
        voucher = VoucherFactory(code="GBONLY", currency="USD")
        _restrict(voucher, "shipping_country", "GB")

        with pytest.raises(ValidationError) as refused:
            apply_voucher_to_order(digital_order, "GBONLY")

        assert "country" in str(refused.value)


class TestStaffVoucherThatTakesNothingOff:
    def test_voucher_on_lines_kept_out_of_vouchers_is_refused_and_not_used_up(self, site_settings):
        order = OrderFactory(user=UserFactory(), subtotal=Decimal("40.00"))
        OrderItemFactory(
            order=order,
            product=ProductFactory(price=Decimal("40.00")),
            exclude_from_vouchers=True,
        )
        voucher = VoucherFactory(
            code="ONEOFF", currency="USD", max_uses_total=1, max_uses_per_customer=1
        )

        with pytest.raises(ValidationError) as refused:
            apply_voucher_to_order(order, "ONEOFF")

        assert "nothing" in str(refused.value)
        voucher.refresh_from_db()
        assert voucher.current_uses == 0
        assert not VoucherUsage.objects.filter(voucher=voucher).exists()
        assert not order.applied_vouchers.exists()

    def test_voucher_on_an_order_of_gift_cards_only_is_refused(self, site_settings):
        order = OrderFactory(user=UserFactory(), subtotal=Decimal("50.00"))
        OrderItemFactory(
            order=order, product=ProductFactory(product_type="gift_card", price=Decimal("50.00"))
        )
        VoucherFactory(code="TENOFF", currency="USD")

        with pytest.raises(ValidationError):
            apply_voucher_to_order(order, "TENOFF")

        assert not VoucherUsage.objects.exists()


class TestStaffCountryNeverFallsBack:
    def test_a_shipping_address_left_on_a_digital_order_does_not_decide(self, digital_order):
        digital_order.shipping_country = "GB"
        digital_order.save(update_fields=["shipping_country"])
        voucher = VoucherFactory(code="USONLY", currency="USD")
        _restrict(voucher, "shipping_country", "US")

        ok, _message, _voucher = apply_voucher_to_order(digital_order, "USONLY")

        assert ok

    def test_an_order_that_ships_is_not_judged_by_its_billing_country(self, site_settings):
        order = OrderFactory(
            user=UserFactory(),
            shipping_country="GB",
            billing_same_as_shipping=False,
            billing_country="US",
            subtotal=Decimal("40.00"),
        )
        OrderItemFactory(
            order=order, product=ProductFactory(requires_shipping=True, price=Decimal("40.00"))
        )
        voucher = VoucherFactory(code="USONLY", currency="USD")
        _restrict(voucher, "shipping_country", "US")

        with pytest.raises(ValidationError) as refused:
            apply_voucher_to_order(order, "USONLY")

        assert "country" in str(refused.value)
