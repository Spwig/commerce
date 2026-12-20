"""
A voucher's rules hold from applying it to placing the order.

Reported against 1.9.1: a voucher's conditions were checked only when it was
applied. A $50-off voucher with a $200 minimum, applied to a $250 cart, stayed on
the cart after it was cut to $51, and the order went through for $1 plus shipping.
The restrictions a merchant sets in the admin (country, payment method, customer
group, email domain, day, time) ran on no customer path at all.

What must hold now:

- when the cart changes, a voucher that no longer qualifies is taken off, and the
  cart responses say why, once (``voucher_notices``);
- placing the order checks every rule again and refuses with the reason, charging
  nothing: no payment is asked for and no use of the voucher is recorded;
- first orders only means no earlier PAID order by the account or, for a guest, the
  email;
- the admin restrictions hold at placement; at apply time, one whose input is not
  known yet is skipped rather than failed;
- signing in, which merges the guest cart, drops vouchers the customer does not
  qualify for;
- the per-customer use limit still holds across two carts;
- an order paid in full by gift card has no payment method: "only these methods"
  refuses it, "all except" accepts it.
"""

from datetime import UTC, datetime
from decimal import Decimal
from unittest import mock

import pytest
from django.contrib.auth.models import Group
from django.core.cache import cache
from djmoney.money import Money

from cart.models import Cart, CartItem
from catalog.models import GiftCard
from core.models import SiteSettings
from orders.models import Order
from payment_providers.models import PaymentIntent
from tests.factories import (
    ComponentRegistryFactory,
    OrderFactory,
    PaymentProviderAccountFactory,
    ProductFactory,
    ShippingMethodFactory,
    ShippingZoneFactory,
    UserFactory,
    VoucherFactory,
)
from tests.shopper import GB_ADDRESS, US_ADDRESS, Shopper, fake_gateway
from vouchers.models import VoucherRestriction, VoucherUsage

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.checkout,
    pytest.mark.vouchers,
]

LONG_AGO = datetime(2025, 1, 1, tzinfo=UTC)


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
    """Ships to the US and the UK; takes Stripe and PayPal."""
    return {
        "method": ShippingMethodFactory(
            name="Standard", zones=[ShippingZoneFactory(countries=["US", "GB"])]
        ),
        "stripe": PaymentProviderAccountFactory(display_name="Cards"),
        "paypal": PaymentProviderAccountFactory(
            component=ComponentRegistryFactory(paypal=True),
            display_name="Our PayPal",
            is_default=False,
        ),
    }


@pytest.fixture
def mug(site_settings):
    return ProductFactory(name="Mug", price=Decimal("51.00"))


@pytest.fixture
def kettle(site_settings):
    return ProductFactory(name="Kettle", price=Decimal("199.00"))


@pytest.fixture
def widget(site_settings):
    return ProductFactory(name="Widget", price=Decimal("50.00"))


def _voucher(code, **fields):
    fields.setdefault("start_date", LONG_AGO)
    fields.setdefault("currency", "USD")
    return VoucherFactory(code=code, **fields)


def _restrict(voucher, kind, value, inclusive=True):
    VoucherRestriction.objects.create(
        voucher=voucher, restriction_type=kind, restriction_value=value, is_inclusive=inclusive
    )
    return voucher


def _applied_codes(shopper):
    return [applied["code"] for applied in shopper.cart()["applied_vouchers"]]


def _to_payment(shopper, store, address=US_ADDRESS, provider="stripe"):
    shopper.ship_to(address, store["method"])
    shopper.bill_same_as_shipping()
    shopper.choose_provider(store[provider])


def _paid_order_for(user):
    """An earlier order that was paid for, but not delivered yet."""
    order = OrderFactory(user=user, email=user.email, status="processing")
    # Marked paid without the receivers a paid transition fires (settlement, emails)
    Order.objects.filter(pk=order.pk).update(payment_status="paid")
    return order


def _assert_refused_and_nothing_charged(response, voucher, gateway, *reason, orders_before=0):
    message = response.json()["message"]
    assert response.status_code == 400, response.content
    assert voucher.code in message, message
    for words in reason:
        assert words in message, message
    assert Order.objects.count() == orders_before
    assert not PaymentIntent.objects.exists()
    assert gateway.requested == []
    assert not VoucherUsage.objects.filter(voucher=voucher).exists()
    voucher.refresh_from_db()
    assert voucher.current_uses == 0


def _assert_placed_with(response, voucher, gateway):
    assert response.status_code == 201, response.content
    intent = PaymentIntent.objects.get(pk=response.json()["intent_id"])
    assert VoucherUsage.objects.filter(voucher=voucher, order=intent.order).count() == 1
    assert intent.order.discount_amount.amount > 0
    assert gateway.requested == [intent.order.total_amount.amount]
    return intent.order


# ============================================================
# The cart takes off what no longer qualifies, and says why once
# ============================================================


class TestCartChangeRemovesVoucherThatNoLongerQualifies:
    @pytest.mark.parametrize("change", ["remove a line", "lower a quantity"])
    def test_voucher_below_its_minimum_after_change_is_removed_with_reason(
        self, store, mug, kettle, change
    ):
        save50 = _voucher("SAVE50", discount_type="fixed", discount_value=Decimal("50.00"))
        save50.min_order_value = Money(Decimal("200.00"), "USD")
        save50.save()
        shopper = Shopper()
        shopper.add(mug, quantity=1 if change == "remove a line" else 5)
        if change == "remove a line":
            shopper.add(kettle)  # $250
        shopper.apply_voucher("SAVE50")  # $250 or $255

        if change == "remove a line":
            response = shopper.remove(kettle)  # $51
        else:
            response = shopper.set_quantity(mug, 1)  # $51

        notices = response.json()["voucher_notices"]
        assert len(notices) == 1
        assert "SAVE50" in notices[0] and "minimum order" in notices[0]
        assert "200" in notices[0]
        cart = shopper.cart()
        assert cart["applied_vouchers"] == []
        assert cart["voucher_notices"] == [], "each notice is shown once"

    def test_voucher_that_still_qualifies_stays_and_nothing_is_said(self, store, mug, kettle):
        save50 = _voucher("SAVE50", discount_type="fixed", discount_value=Decimal("50.00"))
        save50.min_order_value = Money(Decimal("200.00"), "USD")
        save50.save()
        shopper = Shopper()
        shopper.add(kettle)
        shopper.add(mug)  # $250
        shopper.apply_voucher("SAVE50")

        response = shopper.set_quantity(kettle, 2)  # $449

        assert response.json()["voucher_notices"] == []
        assert _applied_codes(shopper) == ["SAVE50"]

    def test_sale_item_added_removes_no_sale_voucher_and_cart_says_why_once(self, store, widget):
        _voucher("NOSALE", cannot_combine_with_sale_items=True)
        on_sale = ProductFactory(
            name="Clearance Lamp",
            price=Decimal("40.00"),
            sale_type="percentage_off",
            sale_value=Decimal("25"),
        )
        shopper = Shopper()
        shopper.add(widget)
        shopper.apply_voucher("NOSALE")

        added = shopper.add(on_sale).json()

        # The add response says why, once: the cart shown next doesn't repeat it
        assert len(added["voucher_notices"]) == 1
        assert "NOSALE" in added["voucher_notices"][0]
        assert "sale" in added["voucher_notices"][0]
        after = shopper.cart()
        assert after["applied_vouchers"] == []
        assert after["voucher_notices"] == []

    def test_vouchers_that_may_no_longer_be_combined_are_not_both_kept(self, store, widget):
        first = _voucher("FIRSTCODE")
        second = _voucher("SECONDCODE", discount_type="fixed", discount_value=Decimal("5.00"))
        shopper = Shopper()
        shopper.add(widget)
        shopper.apply_voucher(first.code)
        shopper.apply_voucher(second.code)

        second.cannot_combine_with_other_vouchers = True  # the merchant changes it
        second.save(update_fields=["cannot_combine_with_other_vouchers"])
        response = shopper.set_quantity(widget, 2)

        notices = response.json()["voucher_notices"]
        assert len(notices) == 1 and "combined" in notices[0]
        assert len(_applied_codes(shopper)) == 1

    def test_voucher_moved_to_another_currency_is_removed_when_cart_changes(self, store, widget):
        dollars = _voucher("DOLLARS")
        shopper = Shopper()
        shopper.add(widget)
        shopper.apply_voucher("DOLLARS")

        dollars.currency = "EUR"  # the merchant reissues it in euros; the cart is in dollars
        dollars.save(update_fields=["currency"])
        response = shopper.set_quantity(widget, 2)

        notices = response.json()["voucher_notices"]
        assert len(notices) == 1 and "DOLLARS" in notices[0] and "EUR" in notices[0]
        assert _applied_codes(shopper) == []

    def test_voucher_outside_its_hours_is_removed_when_cart_changes(
        self, store, widget, site_settings
    ):
        _store_time_zone("America/New_York")
        _restrict(_voucher("HAPPYHOUR"), "time_of_day", "09:00-17:00")
        shopper = Shopper()

        with mock.patch("django.utils.timezone.now", return_value=_at("2026-06-08 20:30")):
            shopper.add(widget)  # 16:30 in New York
            shopper.apply_voucher("HAPPYHOUR")
        with mock.patch("django.utils.timezone.now", return_value=_at("2026-06-08 21:30")):
            response = shopper.set_quantity(widget, 2)  # 17:30 in New York

        notices = response.json()["voucher_notices"]
        assert len(notices) == 1 and "HAPPYHOUR" in notices[0]
        assert "day or time" in notices[0]


def _store_time_zone(name):
    """Set the store's time zone in Site Settings."""
    SiteSettings.objects.filter(pk=1).update(default_timezone=name)


def _at(utc):
    return datetime.strptime(utc, "%Y-%m-%d %H:%M").replace(tzinfo=UTC)


# ============================================================
# The original example
# ============================================================


class TestTheReportedVoucher:
    """$50 off with a $200 minimum, applied at $250, cart cut to $51."""

    @pytest.fixture
    def save50(self, db):
        voucher = _voucher("SAVE50", discount_type="fixed", discount_value=Decimal("50.00"))
        voucher.min_order_value = Money(Decimal("200.00"), "USD")
        voucher.save()
        return voucher

    def test_order_for_cart_cut_below_minimum_behind_the_carts_back_is_refused(
        self, store, gateway, save50, mug, kettle
    ):
        """
        A change the cart's own re-check never saw (a second tab racing this one, a
        line taken out by the merchant) leaves the voucher on: placing the order says no.
        """
        shopper = Shopper()
        shopper.add(mug)
        shopper.add(kettle)
        shopper.apply_voucher("SAVE50")
        _to_payment(shopper, store)

        CartItem.objects.filter(product=kettle).delete()  # $51 now, voucher still on
        assert _applied_codes(shopper) == ["SAVE50"]

        response = shopper.pay(expect=(400,))

        _assert_refused_and_nothing_charged(response, save50, gateway, "minimum order")

    def test_cart_cut_below_minimum_through_the_storefront_pays_full_price(
        self, store, gateway, save50, mug, kettle
    ):
        """Through the storefront the voucher comes off when the cart is cut, and says so."""
        shopper = Shopper()
        shopper.add(mug)
        shopper.add(kettle)
        shopper.apply_voucher("SAVE50")
        _to_payment(shopper, store)

        removed = shopper.remove(kettle)
        assert any("SAVE50" in notice for notice in removed.json()["voucher_notices"])
        response = shopper.pay()

        assert response.status_code == 201, response.content
        order = Order.objects.get()
        assert order.discount_amount.amount == Decimal("0.00")
        assert order.subtotal.amount == Decimal("51.00")
        assert gateway.requested == [order.total_amount.amount]
        assert order.total_amount.amount > Decimal("51.00")  # $51 plus shipping, not $1
        assert not VoucherUsage.objects.filter(voucher=save50).exists()

    def test_cart_still_over_minimum_is_placed_with_the_discount(
        self, store, gateway, save50, mug, kettle
    ):
        shopper = Shopper()
        shopper.add(mug)
        shopper.add(kettle)
        shopper.apply_voucher("SAVE50")
        _to_payment(shopper, store)

        order = _assert_placed_with(shopper.pay(), save50, gateway)

        assert order.discount_amount.amount == Decimal("50.00")


def test_voucher_moved_to_another_currency_after_applying_refuses_the_order(store, gateway, widget):
    """No cart change re-checked it, so placing the order does."""
    dollars = _voucher("DOLLARS")
    shopper = Shopper()
    shopper.add(widget)
    shopper.apply_voucher("DOLLARS")
    _to_payment(shopper, store)

    dollars.currency = "EUR"
    dollars.save(update_fields=["currency"])
    response = shopper.pay(expect=(400,))

    _assert_refused_and_nothing_charged(response, dollars, gateway, "EUR")


# ============================================================
# First orders only
# ============================================================


class TestFirstOrdersOnly:
    @pytest.fixture
    def first(self, db):
        return _voucher("WELCOME", first_time_customers_only=True)

    def test_returning_customer_checking_out_as_guest_is_refused_at_placement(
        self, store, gateway, first, widget
    ):
        returning = UserFactory(email="regular@example.com")
        _paid_order_for(returning)
        shopper = Shopper(email="regular@example.com")
        shopper.add(widget)
        shopper.apply_voucher("WELCOME")  # nobody known yet
        _to_payment(shopper, store)

        response = shopper.pay(expect=(400,))

        # Without saying why: that would tell anyone whether an address has paid here
        _assert_refused_and_nothing_charged(
            response, first, gateway, "can't be used on this order", orders_before=1
        )
        assert "first-time" not in response.json()["message"]

    def test_guest_typing_an_email_that_has_paid_is_not_told_so_when_applying(
        self, store, first, widget
    ):
        _paid_order_for(UserFactory(email="regular@example.com"))
        shopper = Shopper(email="regular@example.com")
        shopper.add(widget)
        shopper.contact()

        # Accepted for now: the typed email is only checked when the order is placed
        shopper.apply_voucher("WELCOME")

    def test_new_guest_email_gets_the_first_order_voucher(self, store, gateway, first, widget):
        _paid_order_for(UserFactory(email="regular@example.com"))
        shopper = Shopper(email="newcomer@example.com")
        shopper.add(widget)
        shopper.apply_voucher("WELCOME")
        _to_payment(shopper, store)

        _assert_placed_with(shopper.pay(), first, gateway)

    def test_customer_whose_earlier_order_was_never_paid_gets_it(
        self, store, gateway, first, widget, customer_user
    ):
        OrderFactory(user=customer_user, payment_status="unpaid", status="cancelled")
        shopper = Shopper(user=customer_user)
        shopper.add(widget)
        shopper.apply_voucher("WELCOME")
        _to_payment(shopper, store)

        _assert_placed_with(shopper.pay(), first, gateway)

    def test_customer_with_a_paid_order_not_yet_delivered_is_refused(
        self, store, first, widget, customer_user
    ):
        _paid_order_for(customer_user)
        shopper = Shopper(user=customer_user)
        shopper.add(widget)

        response = shopper.apply_voucher("WELCOME", expect=(400,))

        assert "first-time" in response.json()["message"]


# ============================================================
# The admin's restrictions, at placement
# ============================================================


class TestRestrictionsHoldAtPlacement:
    @pytest.mark.parametrize("country,placed", [("US", True), ("GB", False)])
    def test_shipping_country(self, store, gateway, widget, country, placed):
        voucher = _restrict(_voucher("USONLY"), "shipping_country", "US")
        shopper = Shopper()
        shopper.add(widget)
        shopper.apply_voucher("USONLY")  # no address yet: not refused
        _to_payment(shopper, store, address=US_ADDRESS if country == "US" else GB_ADDRESS)

        response = shopper.pay()

        if placed:
            _assert_placed_with(response, voucher, gateway)
        else:
            _assert_refused_and_nothing_charged(response, voucher, gateway, "country")

    @pytest.mark.parametrize(
        "value,inclusive,paid_with,placed",
        [
            pytest.param("stripe", True, "stripe", True, id="only-stripe-by-key/stripe"),
            pytest.param("Stripe", True, "paypal", False, id="only-stripe-by-name/paypal"),
            pytest.param("PayPal Checkout", True, "paypal", True, id="only-paypal-by-name/paypal"),
            pytest.param("paypal", True, "paypal", True, id="only-paypal-shorthand/paypal"),
            pytest.param("paypal_checkout", True, "stripe", False, id="only-paypal-key/stripe"),
            pytest.param("paypal_checkout", False, "paypal", False, id="not-paypal/paypal"),
            pytest.param("paypal_checkout", False, "stripe", True, id="not-paypal/stripe"),
        ],
    )
    def test_payment_provider(self, store, gateway, widget, value, inclusive, paid_with, placed):
        voucher = _restrict(_voucher("PAYWAY"), "payment_method", value, inclusive)
        shopper = Shopper()
        shopper.add(widget)
        shopper.apply_voucher("PAYWAY")  # how it is paid is not known yet
        _to_payment(shopper, store, provider="stripe")

        # The customer may still pay with another provider than the one first chosen
        response = shopper.pay(store[paid_with])

        if placed:
            _assert_placed_with(response, voucher, gateway)
        else:
            _assert_refused_and_nothing_charged(response, voucher, gateway, "payment method")

    def test_switching_to_another_provider_after_the_order_was_placed_is_refused(
        self, store, gateway, widget
    ):
        """
        The order was placed for Stripe, which the voucher allows. Paying it with
        PayPal instead, on the retry the payment page offers, is refused.
        """
        voucher = _restrict(_voucher("STRIPEONLY"), "payment_method", "stripe")
        shopper = Shopper()
        shopper.add(widget)
        shopper.apply_voucher("STRIPEONLY")
        _to_payment(shopper, store, provider="stripe")
        _assert_placed_with(shopper.pay(store["stripe"]), voucher, gateway)

        retry = shopper.pay(store["paypal"], expect=(400,))

        assert "STRIPEONLY" in retry.json()["message"]
        assert "payment method" in retry.json()["message"]
        assert not PaymentIntent.objects.filter(provider_account=store["paypal"]).exists()
        assert len(gateway.requested) == 1

    def test_customer_group_refuses_a_guest_at_placement(self, store, gateway, widget):
        voucher = _restrict(_voucher("VIPONLY"), "user_group", "VIP")
        shopper = Shopper()
        shopper.add(widget)
        shopper.apply_voucher("VIPONLY")  # who the guest is is not known yet
        _to_payment(shopper, store)

        response = shopper.pay()

        _assert_refused_and_nothing_charged(response, voucher, gateway, "who can use it")

    def test_customer_group_accepts_a_member(self, store, gateway, widget, customer_user):
        voucher = _restrict(_voucher("VIPONLY"), "user_group", "VIP")
        customer_user.groups.add(Group.objects.create(name="VIP"))
        shopper = Shopper(user=customer_user)
        shopper.add(widget)
        shopper.apply_voucher("VIPONLY")
        _to_payment(shopper, store)

        _assert_placed_with(shopper.pay(), voucher, gateway)

    def test_customer_group_refuses_a_signed_in_non_member_when_applying(
        self, store, widget, customer_user
    ):
        _restrict(_voucher("VIPONLY"), "user_group", "VIP")
        Group.objects.create(name="VIP")
        shopper = Shopper(user=customer_user)
        shopper.add(widget)

        response = shopper.apply_voucher("VIPONLY", expect=(400,))

        assert "who can use it" in response.json()["message"]

    def test_email_domain_accepts_a_verified_address_there(self, store, gateway, widget):
        from allauth.account.models import EmailAddress

        voucher = _restrict(_voucher("PARTNER"), "user_email_domain", "example.com")
        member = UserFactory(email="staff@example.com")
        EmailAddress.objects.create(user=member, email=member.email, verified=True)
        shopper = Shopper(user=member)
        shopper.add(widget)
        shopper.apply_voucher("PARTNER")
        _to_payment(shopper, store)

        _assert_placed_with(shopper.pay(), voucher, gateway)

    def test_email_domain_refuses_an_unverified_address_there(self, store, widget):
        _restrict(_voucher("PARTNER"), "user_email_domain", "example.com")
        shopper = Shopper(user=UserFactory(email="staff@example.com"))
        shopper.add(widget)

        response = shopper.apply_voucher("PARTNER", expect=(400,))

        assert "who can use it" in response.json()["message"]

    def test_email_domain_asks_a_guest_to_sign_in(self, store, widget):
        """A typed address proves nothing, so a guest is never at the domain."""
        _restrict(_voucher("PARTNER"), "user_email_domain", "example.com")
        shopper = Shopper(email="staff@example.com")
        shopper.add(widget)

        response = shopper.apply_voucher("PARTNER", expect=(400,))

        assert "Sign in" in response.json()["message"]

    def test_day_follows_the_store_time_zone(self, store, gateway, widget, site_settings):
        """Sunday 20:00 in UTC is already Monday in Tokyo, where the store is."""
        _store_time_zone("Asia/Tokyo")
        mondays = _restrict(_voucher("MONDAYS"), "day_of_week", "Monday")
        _restrict(_voucher("SUNDAYS"), "day_of_week", "Sunday")
        shopper = Shopper()

        with mock.patch("django.utils.timezone.now", return_value=_at("2026-06-07 20:00")):
            shopper.add(widget)
            refused = shopper.apply_voucher("SUNDAYS", expect=(400,))
            shopper.apply_voucher("MONDAYS")
            _to_payment(shopper, store)
            response = shopper.pay()

        assert "day or time" in refused.json()["message"]
        _assert_placed_with(response, mondays, gateway)

    def test_voucher_applied_within_its_hours_is_refused_after_them(
        self, store, gateway, widget, site_settings
    ):
        _store_time_zone("America/New_York")
        voucher = _restrict(_voucher("HAPPYHOUR"), "time_of_day", "09:00-17:00")
        shopper = Shopper()

        with mock.patch("django.utils.timezone.now", return_value=_at("2026-06-08 20:30")):
            shopper.add(widget)  # 16:30 in New York, 20:30 in UTC
            shopper.apply_voucher("HAPPYHOUR")
            _to_payment(shopper, store)
        with mock.patch("django.utils.timezone.now", return_value=_at("2026-06-08 21:30")):
            response = shopper.pay()  # 17:30 in New York

        _assert_refused_and_nothing_charged(response, voucher, gateway, "day or time")


class TestRestrictionsNotKnownYetWhenApplying:
    @pytest.mark.parametrize(
        "kind,value",
        [
            ("shipping_country", "GB"),
            ("payment_method", "paypal_checkout"),
            ("user_group", "VIP"),
        ],
    )
    def test_restriction_whose_input_is_not_known_yet_does_not_refuse_applying(
        self, store, widget, kind, value
    ):
        _restrict(_voucher("LATER"), kind, value)
        shopper = Shopper()
        shopper.add(widget)

        shopper.apply_voucher("LATER")

        assert _applied_codes(shopper) == ["LATER"]

    def test_known_country_that_does_not_match_refuses_applying(self, store, widget):
        _restrict(_voucher("UKONLY"), "shipping_country", "GB")
        shopper = Shopper()
        shopper.add(widget)
        shopper.ship_to(US_ADDRESS)

        response = shopper.apply_voucher("UKONLY", expect=(400,))

        assert "country" in response.json()["message"]


# ============================================================
# Signing in merges the guest's cart
# ============================================================


class TestSignInMerge:
    def test_guest_voucher_customer_does_not_qualify_for_is_dropped_at_sign_in(
        self, store, widget, customer_user
    ):
        _voucher("WELCOME", first_time_customers_only=True)
        _paid_order_for(customer_user)
        shopper = Shopper()
        shopper.add(widget)
        shopper.apply_voucher("WELCOME")  # as a guest

        shopper.sign_in(customer_user)

        cart = shopper.cart()
        assert [item["product"]["id"] for item in cart["items"]] == [widget.id]
        assert cart["applied_vouchers"] == []
        assert len(cart["voucher_notices"]) == 1
        assert "WELCOME" in cart["voucher_notices"][0]
        assert "first-time" in cart["voucher_notices"][0]
        assert shopper.cart()["voucher_notices"] == []

    def test_guest_voucher_customer_qualifies_for_survives_sign_in(
        self, store, widget, customer_user
    ):
        _voucher("WELCOME", first_time_customers_only=True)
        shopper = Shopper()
        shopper.add(widget)
        shopper.apply_voucher("WELCOME")

        shopper.sign_in(customer_user)

        cart = shopper.cart()
        assert _applied_codes(shopper) == ["WELCOME"]
        assert cart["voucher_notices"] == []

    def test_vouchers_from_two_carts_that_cannot_be_combined_are_not_both_kept(
        self, store, widget, customer_user
    ):
        _voucher("SOLO", cannot_combine_with_other_vouchers=True)
        _voucher("EXTRA", discount_type="fixed", discount_value=Decimal("5.00"))
        on_phone = Shopper(user=customer_user)
        on_phone.add(widget)
        on_phone.apply_voucher("SOLO")
        laptop = Shopper()
        laptop.add(widget)
        laptop.apply_voucher("EXTRA")

        laptop.sign_in(customer_user)
        cart = laptop.cart()

        assert len(cart["applied_vouchers"]) == 1
        assert any("combined" in notice for notice in cart["voucher_notices"])
        codes = set(
            Cart.objects.filter(user=customer_user).values_list(
                "applied_vouchers__voucher__code", flat=True
            )
        )
        assert codes in ({"SOLO"}, {"EXTRA"})


# ============================================================
# The per-customer limit (1.9.0) still holds
# ============================================================


def test_once_per_customer_code_redeems_once_across_two_guest_carts(store, gateway, widget):
    voucher = _voucher("ONCE", max_uses_per_customer=1)
    first, second = Shopper(email="twice@example.com"), Shopper(email="twice@example.com")
    for shopper in (first, second):
        shopper.add(widget)
        shopper.apply_voucher("ONCE")  # both carts take it: no use is recorded yet
        _to_payment(shopper, store)

    _assert_placed_with(first.pay(), voucher, gateway)
    refused = second.pay(expect=(400,))

    assert "can't be used on this order" in refused.json()["message"]
    assert VoucherUsage.objects.filter(voucher=voucher).count() == 1
    assert len(gateway.requested) == 1


# ============================================================
# Paid in full by gift card: no payment method
# ============================================================


class TestPaidInFullByGiftCard:
    @pytest.fixture
    def ebook(self, site_settings, warehouse):
        return ProductFactory(name="Cookbook PDF", product_type="digital", price=Decimal("60.00"))

    @pytest.fixture
    def card(self, site_settings):
        return GiftCard.objects.create(
            product=ProductFactory(product_type="gift_card"),
            initial_value=Money(Decimal("100.00"), "USD"),
            current_balance=Money(Decimal("100.00"), "USD"),
            recipient_email="holder@example.com",
            is_active=True,
        )

    def _settle_with_card(self, shopper, ebook, card, code):
        shopper.add(ebook)
        shopper.apply_voucher(code)
        shopper.contact()
        shopper.bill_to(US_ADDRESS)
        shopper.hold_gift_card(card)
        return shopper.complete()

    def test_voucher_only_for_some_payment_methods_is_refused(self, store, ebook, card):
        voucher = _restrict(_voucher("CARDSONLY"), "payment_method", "stripe")
        shopper = Shopper()

        response = self._settle_with_card(shopper, ebook, card, "CARDSONLY")

        assert response.status_code == 400, response.content
        assert "CARDSONLY" in response.json()["message"]
        assert "payment method" in response.json()["message"]
        assert not Order.objects.exists()
        assert not VoucherUsage.objects.filter(voucher=voucher).exists()
        card.refresh_from_db()
        assert card.current_balance == Money(Decimal("100.00"), "USD")

    def test_voucher_barred_from_some_payment_methods_is_accepted(self, store, ebook, card):
        voucher = _restrict(_voucher("NOTPAYPAL"), "payment_method", "paypal", inclusive=False)
        shopper = Shopper()

        response = self._settle_with_card(shopper, ebook, card, "NOTPAYPAL")

        assert response.status_code == 201, response.content
        order = Order.objects.get()
        assert order.discount_amount.amount == Decimal("6.00")
        assert VoucherUsage.objects.filter(voucher=voucher, order=order).count() == 1
