"""
Countries are ones the store recognises, and restriction values ones checkout can read.

- An address's country reaches the store as a code, a three-letter code or a name.
  Checkout keeps it as an ISO code and refuses one it can't recognise, a saved address
  included. A voucher country rule refuses a country it can't recognise whichever way
  the rule goes, so "USA" can't slip past a rule barring the US.
- A restriction value checkout couldn't read is refused where it is entered: the admin,
  the restrictions API (the import is covered with its own tests). One already stored
  refuses its voucher and never fails the cart.
- Notices about vouchers taken off a cart are each held once, the latest five.
"""

from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.test import Client
from django.utils import timezone
from djmoney.money import Money
from rest_framework.test import APIClient

from cart.models import CheckoutSession
from tests.factories import (
    AddressFactory,
    CartFactory,
    CartItemFactory,
    OrderFactory,
    OrderItemFactory,
    PaymentProviderAccountFactory,
    ProductFactory,
    ShippingMethodFactory,
    ShippingZoneFactory,
    UserFactory,
    VoucherFactory,
)
from tests.shopper import GB_ADDRESS, MODEL_BACKEND, US_ADDRESS, Shopper, fake_gateway
from vouchers.models import VoucherCode, VoucherRestriction, VoucherUsage

pytestmark = [pytest.mark.integration, pytest.mark.checkout, pytest.mark.vouchers]


@pytest.fixture(autouse=True)
def request_limits():
    """All test browsers share one address, and with it the per-minute request limits."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def store(site_settings, warehouse):
    return {
        "method": ShippingMethodFactory(zones=[ShippingZoneFactory(countries=["US", "GB"])]),
        "stripe": PaymentProviderAccountFactory(display_name="Cards"),
    }


@pytest.fixture
def widget(site_settings):
    return ProductFactory(name="Widget", price=Decimal("50.00"))


def _restrict(voucher, kind, value, inclusive=True):
    VoucherRestriction.objects.create(
        voucher=voucher, restriction_type=kind, restriction_value=value, is_inclusive=inclusive
    )
    return voucher


def _session_of(shopper):
    session_id = shopper.client.get("/api/checkout/").json()["session"]["id"]
    return CheckoutSession.objects.get(pk=session_id)


# ============================================================
# Reading a country
# ============================================================


@pytest.mark.parametrize(
    "given,code",
    [
        ("US", "US"),
        ("us", "US"),
        ("USA", "US"),
        ("United States", "US"),
        ("United States of America", "US"),
        ("U.S.A.", "US"),
        ("UK", "GB"),
        ("GBR", "GB"),
        ("United Kingdom", "GB"),
        ("  united   kingdom ", "GB"),
        ("England", "GB"),
        ("Holland", "NL"),
        ("Germany", "DE"),
        ("DEU", "DE"),
        ("", ""),
        (None, ""),
        ("Narnia", ""),
        ("XX", ""),
        ("ZZZ", ""),
    ],
)
def test_country_is_read_as_an_iso_code_or_as_none(given, code):
    from core.utils.countries import country_code

    assert country_code(given) == code


# ============================================================
# Checkout keeps countries it recognises
# ============================================================


@pytest.mark.django_db
class TestCheckoutCountries:
    @pytest.mark.parametrize("given,stored", [("USA", "US"), ("United Kingdom", "GB")])
    def test_shipping_country_given_by_name_is_kept_as_a_code(self, store, widget, given, stored):
        shopper = Shopper()
        shopper.add(widget)

        shopper.post("/api/checkout/shipping-address/", {**US_ADDRESS, "country": given})

        assert _session_of(shopper).shipping_address_data["country"] == stored

    def test_unrecognised_shipping_country_is_refused(self, store, widget):
        shopper = Shopper()
        shopper.add(widget)

        response = shopper.post(
            "/api/checkout/shipping-address/", {**US_ADDRESS, "country": "Narnia"}, expect=(400,)
        )

        assert "country" in response.content.decode().lower()
        assert not _session_of(shopper).shipping_address_data

    def test_unrecognised_billing_country_is_refused(self, store, site_settings):
        ebook = ProductFactory(product_type="digital", price=Decimal("9.00"))
        shopper = Shopper()
        shopper.add(ebook)

        shopper.post(
            "/api/checkout/billing-address/",
            {"same_as_shipping": False, **US_ADDRESS, "country": "Narnia"},
            expect=(400,),
        )

        assert not _session_of(shopper).billing_address_data

    def test_saved_address_with_an_unrecognised_country_is_refused(
        self, store, widget, customer_user
    ):
        saved = AddressFactory(user=customer_user, country="Narnia")
        shopper = Shopper(user=customer_user)
        shopper.add(widget)

        response = shopper.post(
            "/api/checkout/shipping-address/", {"address_id": saved.id}, expect=(400,)
        )

        assert "country" in response.json()["message"]
        assert _session_of(shopper).shipping_address_id is None


@pytest.mark.django_db
class TestCountryRulesFailClosed:
    def test_usa_does_not_slip_past_a_rule_barring_the_us(self, store, widget, gateway):
        voucher = _restrict(
            VoucherFactory(code="NOTUS", currency="USD"), "shipping_country", "US", False
        )
        shopper = Shopper()
        shopper.add(widget)
        shopper.apply_voucher("NOTUS")
        shopper.ship_to({**US_ADDRESS, "country": "USA"}, store["method"])
        shopper.bill_same_as_shipping()
        shopper.choose_provider(store["stripe"])

        response = shopper.pay(expect=(400,))

        assert "NOTUS" in response.json()["message"]
        assert not VoucherUsage.objects.filter(voucher=voucher).exists()
        assert gateway.requested == []

    def test_rule_barring_the_us_lets_the_uk_through(self, store, widget, gateway):
        _restrict(VoucherFactory(code="NOTUS", currency="USD"), "shipping_country", "US", False)
        shopper = Shopper()
        shopper.add(widget)
        shopper.apply_voucher("NOTUS")
        shopper.ship_to(GB_ADDRESS, store["method"])
        shopper.bill_same_as_shipping()
        shopper.choose_provider(store["stripe"])

        assert shopper.pay().status_code == 201

    @pytest.mark.parametrize("inclusive", [True, False], ids=["only-gb", "not-gb"])
    def test_order_with_an_unrecognised_country_fails_either_kind_of_rule(
        self, site_settings, inclusive
    ):
        """Staff adding a voucher to an older order whose country is no country."""
        from orders.utils import apply_voucher_to_order

        _restrict(
            VoucherFactory(code="GBRULE", currency="USD"), "shipping_country", "GB", inclusive
        )
        order = OrderFactory(shipping_country="Narnia")
        OrderItemFactory(order=order)

        with pytest.raises(ValidationError) as refused:
            apply_voucher_to_order(order, "GBRULE")

        assert "country" in str(refused.value)


# ============================================================
# Restriction values checkout can read
# ============================================================

UNREADABLE = [
    pytest.param("time_of_day", "9am-5pm", id="time-not-hh:mm"),
    pytest.param("day_of_week", "Funday", id="not-a-day"),
    pytest.param("shipping_country", "Narnia", id="not-a-country"),
    pytest.param("user_group", '[{"name": "VIP"}]', id="json-objects"),
    pytest.param("user_email_domain", " , ", id="no-values"),
]
READABLE = [
    ("time_of_day", "09:00-17:00"),
    ("day_of_week", "Monday, Friday"),
    ("shipping_country", "US, United Kingdom"),
    ("user_group", '["VIP", "Wholesale"]'),
    ("user_email_domain", "example.com"),
]


@pytest.mark.django_db
class TestUnreadableValuesAreRefusedWhereEntered:
    @pytest.fixture
    def merchant(self, site_settings):
        client = Client()
        client.force_login(UserFactory(staff=True), backend=MODEL_BACKEND)
        return client

    @pytest.mark.parametrize("kind,value", UNREADABLE)
    def test_admin_refuses_it(self, merchant, kind, value):
        voucher = VoucherFactory(code="ADMINRULE")

        response = merchant.post(
            "/en/admin/vouchers/voucherrestriction/add/",
            {
                "voucher": voucher.pk,
                "restriction_type": kind,
                "restriction_value": value,
                "is_inclusive": "on",
            },
        )

        assert response.status_code == 200, "the form is shown again with the error"
        assert response.context["adminform"].form.errors.get("restriction_value")
        assert not VoucherRestriction.objects.exists()

    @pytest.mark.parametrize("kind,value", READABLE)
    def test_admin_saves_a_readable_value(self, merchant, kind, value):
        voucher = VoucherFactory(code="ADMINRULE")

        response = merchant.post(
            "/en/admin/vouchers/voucherrestriction/add/",
            {
                "voucher": voucher.pk,
                "restriction_type": kind,
                "restriction_value": value,
                "is_inclusive": "on",
            },
        )

        assert response.status_code == 302
        assert VoucherRestriction.objects.get().restriction_value == value

    @pytest.mark.parametrize("kind,value", UNREADABLE)
    def test_restrictions_api_refuses_it(self, site_settings, kind, value):
        voucher = VoucherFactory(code="APIRULE")
        client = APIClient()
        client.force_authenticate(user=UserFactory(staff=True))

        response = client.post(
            "/api/vouchers/restrictions/",
            {"voucher": voucher.pk, "restriction_type": kind, "restriction_value": value},
            format="json",
        )

        assert response.status_code == 400, response.content
        assert "restriction_value" in response.json()
        assert not VoucherRestriction.objects.exists()

    def test_restrictions_api_saves_a_readable_value(self, site_settings):
        voucher = VoucherFactory(code="APIRULE")
        client = APIClient()
        client.force_authenticate(user=UserFactory(staff=True))

        response = client.post(
            "/api/vouchers/restrictions/",
            {
                "voucher": voucher.pk,
                "restriction_type": "day_of_week",
                "restriction_value": "Monday",
            },
            format="json",
        )

        assert response.status_code == 201, response.content


@pytest.mark.django_db
class TestStoredUnreadableValueRefusesItsVoucher:
    """Saved before values were checked: it refuses the voucher, never fails the cart."""

    def _voucher_with(self, value):
        voucher = VoucherFactory(code="BROKEN", currency="USD")
        # Written straight to the database, as an older version could have saved it
        VoucherRestriction.objects.bulk_create(
            [
                VoucherRestriction(
                    voucher=voucher, restriction_type="day_of_week", restriction_value=value
                )
            ]
        )
        return voucher

    def test_applying_it_is_refused_not_an_error(self, store, widget):
        self._voucher_with("[1, 2]")
        shopper = Shopper()
        shopper.add(widget)

        response = shopper.apply_voucher("BROKEN", expect=(400,))

        assert response.json()["success"] is False

    def test_cart_change_takes_it_off_with_a_notice_not_an_error(self, store, widget):
        every_day = "Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday"
        voucher = self._voucher_with(every_day)
        shopper = Shopper()
        shopper.add(widget)
        shopper.apply_voucher("BROKEN")

        VoucherRestriction.objects.filter(voucher=voucher).update(restriction_value="[1, 2]")
        response = shopper.set_quantity(widget, 2)

        notices = response.json()["voucher_notices"]
        assert len(notices) == 1 and "BROKEN" in notices[0]
        assert shopper.cart()["applied_vouchers"] == []

    def test_any_error_checking_a_restriction_refuses_the_voucher(self, store, widget):
        """Whatever goes wrong reading a stored rule, the shopper is refused, not shown an error."""
        _restrict(VoucherFactory(code="FAULTY", currency="USD"), "day_of_week", "Monday")
        shopper = Shopper()
        shopper.add(widget)

        with mock.patch.object(VoucherRestriction, "evaluate", side_effect=RuntimeError("bad")):
            response = shopper.apply_voucher("FAULTY", expect=(400,))

        assert response.json()["success"] is False


# ============================================================
# Notices held for a cart
# ============================================================


@pytest.mark.django_db
class TestNoticesHeldForACart:
    def test_six_taken_off_by_one_change_are_told_as_the_latest_five(self, store, site_settings):
        big = ProductFactory(name="Big", price=Decimal("120.00"))
        small = ProductFactory(name="Small", price=Decimal("10.00"))
        codes = [f"TIER{n}" for n in range(1, 7)]
        for code in codes:
            voucher = VoucherFactory(
                code=code, currency="USD", discount_type="fixed", discount_value=Decimal("1.00")
            )
            voucher.min_order_value = Money(Decimal("100.00"), "USD")
            voucher.save()
        shopper = Shopper()
        shopper.add(big)
        shopper.add(small)  # $130
        for code in codes:
            shopper.apply_voucher(code)

        response = shopper.remove(big)  # $10: all six go at once

        notices = response.json()["voucher_notices"]
        assert [next(c for c in codes if c in notice) for notice in notices] == codes[-5:]
        assert shopper.cart()["applied_vouchers"] == []

    def test_same_notice_twice_is_held_once(self, site_settings):
        cart = CartFactory(user=None, session_key="notice-dedupe")
        CartItemFactory(cart=cart, product=ProductFactory(price=Decimal("50.00")))
        voucher = VoucherFactory(code="DATED", currency="USD")

        for _round in range(2):
            VoucherCode.objects.filter(pk=voucher.pk).update(end_date=None)
            applied, message, _discount = cart.apply_voucher("DATED", None)
            assert applied, message
            VoucherCode.objects.filter(pk=voucher.pk).update(
                end_date=timezone.now() - timedelta(minutes=1)
            )
            cart.recalculate_voucher_discounts()

        notices = cart.pop_voucher_notices()

        assert len(notices) == 1 and "DATED" in notices[0]
        assert cart.pop_voucher_notices() == []

    def test_many_removals_before_the_cart_is_seen_keep_the_latest_five(self, site_settings):
        cart = CartFactory(user=None, session_key="notice-cap")
        CartItemFactory(cart=cart, product=ProductFactory(price=Decimal("50.00")))
        codes = [f"GONE{n}" for n in range(1, 8)]
        for code in codes:
            voucher = VoucherFactory(code=code, currency="USD")
            applied, message, _discount = cart.apply_voucher(code, None)
            assert applied, message
            VoucherCode.objects.filter(pk=voucher.pk).update(is_active=False)
            cart.recalculate_voucher_discounts()

        notices = cart.pop_voucher_notices()

        assert [next(c for c in codes if c in n) for n in notices] == codes[-5:]
