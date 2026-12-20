"""
A voucher that lapses is explained wherever the cart changes, and enforced at checkout.

Follow-ups to the voucher rules that hold from applying to placing the order:

- every request that changes the cart says why a voucher was taken off, once: adding
  to the cart and the mini-cart's update and remove, like the cart page's own; the
  mini-cart refresh every page makes does not use the reason up;
- a voucher not started yet, past its end date or days valid, or switched off is
  taken off when the cart changes, with the reason;
- an order whose payment provider was switched off or disconnected after it was
  chosen is paid with no provider, as far as payment-method rules go;
- a voucher at its total use cap stays on the cart at $0 and the order is refused.
"""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.cache import cache
from django.utils import timezone
from djmoney.money import Money

from orders.models import Order
from payment_providers.models import PaymentIntent, PaymentProviderAccount
from tests.factories import (
    OrderFactory,
    PaymentProviderAccountFactory,
    ProductFactory,
    ShippingMethodFactory,
    ShippingZoneFactory,
    VoucherFactory,
)
from tests.shopper import US_ADDRESS, Shopper, fake_gateway
from vouchers.models import VoucherCode, VoucherRestriction, VoucherUsage

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.checkout,
    pytest.mark.vouchers,
]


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
        "method": ShippingMethodFactory(zones=[ShippingZoneFactory(countries=["US"])]),
        "stripe": PaymentProviderAccountFactory(display_name="Cards"),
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


@pytest.fixture
def save50(db):
    """$50 off, with a $200 minimum order."""
    voucher = VoucherFactory(
        code="SAVE50", currency="USD", discount_type="fixed", discount_value=Decimal("50.00")
    )
    voucher.min_order_value = Money(Decimal("200.00"), "USD")
    voucher.save()
    return voucher


def _applied(shopper):
    return {applied["code"]: applied for applied in shopper.cart()["applied_vouchers"]}


def _to_payment(shopper, store):
    shopper.ship_to(US_ADDRESS, store["method"])
    shopper.bill_same_as_shipping()
    shopper.choose_provider(store["stripe"])


def _assert_said_once(response, code, words):
    """The change's response holds one notice, naming the voucher and why."""
    notices = response.json()["voucher_notices"]
    assert len(notices) == 1, notices
    assert code in notices[0] and words in notices[0], notices[0]


# ============================================================
# Every request that changes the cart says why, once
# ============================================================


class TestEveryCartChangeSaysWhy:
    @pytest.mark.parametrize("change", ["lowered", "set to zero"])
    def test_mini_cart_update_says_why_the_voucher_was_taken_off(
        self, store, mug, kettle, save50, change
    ):
        shopper = Shopper()
        if change == "lowered":
            shopper.add(mug, quantity=5)  # $255
        else:
            shopper.add(mug)
            shopper.add(kettle)  # $250
        shopper.apply_voucher("SAVE50")

        if change == "lowered":
            response = shopper.mini_set_quantity(mug, 1)  # $51
        else:
            response = shopper.mini_set_quantity(kettle, 0)  # $51

        _assert_said_once(response, "SAVE50", "minimum order")
        cart = shopper.cart()
        assert cart["applied_vouchers"] == []
        assert cart["voucher_notices"] == []

    def test_mini_cart_remove_says_why_the_voucher_was_taken_off(self, store, mug, kettle, save50):
        shopper = Shopper()
        shopper.add(mug)
        shopper.add(kettle)  # $250
        shopper.apply_voucher("SAVE50")

        response = shopper.mini_remove(kettle)  # $51

        _assert_said_once(response, "SAVE50", "minimum order")
        assert shopper.cart()["voucher_notices"] == []

    def test_mini_cart_change_that_keeps_the_voucher_says_nothing(self, store, mug, kettle, save50):
        shopper = Shopper()
        shopper.add(mug)
        shopper.add(kettle)
        shopper.apply_voucher("SAVE50")

        response = shopper.mini_set_quantity(kettle, 2)

        assert response.json()["voucher_notices"] == []
        assert "SAVE50" in _applied(shopper)

    def test_adding_a_sale_item_says_why_the_no_sale_voucher_was_taken_off(self, store, widget):
        VoucherFactory(code="NOSALE", currency="USD", cannot_combine_with_sale_items=True)
        on_sale = ProductFactory(
            name="Clearance Lamp",
            price=Decimal("40.00"),
            sale_type="percentage_off",
            sale_value=Decimal("25"),
        )
        shopper = Shopper()
        shopper.add(widget)
        shopper.apply_voucher("NOSALE")

        response = shopper.add(on_sale)

        _assert_said_once(response, "NOSALE", "sale")
        assert shopper.cart()["voucher_notices"] == []

    def test_adding_an_item_that_changes_nothing_says_nothing(self, store, widget):
        VoucherFactory(code="SAVE10", currency="USD")
        shopper = Shopper()
        shopper.add(widget)
        shopper.apply_voucher("SAVE10")

        response = shopper.add(ProductFactory(name="Spoon", price=Decimal("5.00")))

        assert response.json()["voucher_notices"] == []

    def test_mini_cart_refresh_does_not_use_up_the_reason(self, store, widget, customer_user):
        """
        Signing in takes off a voucher the customer doesn't qualify for. Every page then
        refreshes the mini-cart; the reason still waits for the cart.
        """
        VoucherFactory(code="WELCOME", currency="USD", first_time_customers_only=True)
        earlier = OrderFactory(user=customer_user, email=customer_user.email)
        Order.objects.filter(pk=earlier.pk).update(payment_status="paid")
        shopper = Shopper()
        shopper.add(widget)
        shopper.apply_voucher("WELCOME")
        shopper.sign_in(customer_user)

        for _page in range(2):
            mini = shopper.mini_cart()
            assert mini["item_count"] == 1

        cart = shopper.cart()
        assert len(cart["voucher_notices"]) == 1
        assert "WELCOME" in cart["voucher_notices"][0]
        assert shopper.cart()["voucher_notices"] == []


# ============================================================
# Dates and switching off
# ============================================================


@pytest.mark.parametrize(
    "lapse,words",
    [
        pytest.param({"start_date": "tomorrow"}, "can't be used yet", id="not-started-yet"),
        pytest.param({"end_date": "a minute ago"}, "expired", id="past-its-end-date"),
        pytest.param({"days_valid": 1}, "expired", id="past-its-days-valid"),
        pytest.param({"is_active": False}, "no longer active", id="switched-off"),
    ],
)
def test_voucher_that_lapsed_is_taken_off_when_cart_changes_with_reason(
    store, widget, lapse, words
):
    voucher = VoucherFactory(code="DATED", currency="USD")
    shopper = Shopper()
    shopper.add(widget)
    shopper.apply_voucher("DATED")
    assert Decimal(_applied(shopper)["DATED"]["discount_amount"]) > 0

    now = timezone.now()
    when = {"tomorrow": now + timedelta(days=1), "a minute ago": now - timedelta(minutes=1)}
    change = {key: when.get(value, value) for key, value in lapse.items()}
    if "days_valid" in change:
        change["created_at"] = now - timedelta(days=2)
    VoucherCode.objects.filter(pk=voucher.pk).update(**change)

    response = shopper.set_quantity(widget, 2)

    _assert_said_once(response, "DATED", words)
    cart = shopper.cart()
    assert cart["applied_vouchers"] == []
    assert cart["voucher_notices"] == []


def test_voucher_still_in_date_stays_when_cart_changes(store, widget):
    VoucherFactory(
        code="DATED", currency="USD", end_date=timezone.now() + timedelta(days=1), days_valid=30
    )
    shopper = Shopper()
    shopper.add(widget)
    shopper.apply_voucher("DATED")

    response = shopper.set_quantity(widget, 2)

    assert response.json()["voucher_notices"] == []
    assert Decimal(_applied(shopper)["DATED"]["discount_amount"]) == Decimal("10.00")


# ============================================================
# A provider switched off after it was chosen
# ============================================================


class TestProviderSwitchedOffAfterItWasChosen:
    """
    Nothing can be paid with it, so payment-method rules see no provider: "only
    Stripe" is refused, "all except Stripe" accepted. Placed through
    /api/checkout/complete/, which places the order without asking for a payment.
    """

    @pytest.fixture(autouse=True)
    def _provider_behind_stripe(self, gateway):
        """Choosing Stripe asks its provider which currencies it takes."""

    @pytest.fixture(params=["switched off", "disconnected"])
    def stripe_lost(self, request):
        def lose(account):
            if request.param == "switched off":
                PaymentProviderAccount.objects.filter(pk=account.pk).update(is_active=False)
            else:
                PaymentProviderAccount.objects.filter(pk=account.pk).update(
                    connection_status="error"
                )

        return lose

    def _checkout_with(self, store, widget, code, value, inclusive):
        voucher = VoucherFactory(code=code, currency="USD")
        VoucherRestriction.objects.create(
            voucher=voucher,
            restriction_type="payment_method",
            restriction_value=value,
            is_inclusive=inclusive,
        )
        shopper = Shopper()
        shopper.add(widget)
        shopper.apply_voucher(code)
        _to_payment(shopper, store)
        return voucher, shopper

    def test_only_stripe_voucher_is_refused_once_stripe_cannot_take_payments(
        self, store, widget, stripe_lost
    ):
        voucher, shopper = self._checkout_with(store, widget, "STRIPEONLY", "stripe", True)

        stripe_lost(store["stripe"])
        response = shopper.complete(expect=(400,))

        message = response.json()["message"]
        assert "STRIPEONLY" in message and "payment method" in message
        assert not Order.objects.exists()
        assert not VoucherUsage.objects.filter(voucher=voucher).exists()

    def test_all_except_stripe_voucher_is_accepted_once_stripe_cannot_take_payments(
        self, store, widget, stripe_lost
    ):
        voucher, shopper = self._checkout_with(store, widget, "NOTSTRIPE", "stripe", False)

        stripe_lost(store["stripe"])
        response = shopper.complete()

        assert response.status_code == 201, response.content
        order = Order.objects.get()
        assert VoucherUsage.objects.filter(voucher=voucher, order=order).count() == 1

    def test_only_stripe_voucher_is_accepted_while_stripe_takes_payments(self, store, widget):
        """The control: the same checkout with Stripe still on."""
        voucher, shopper = self._checkout_with(store, widget, "STRIPEONLY", "stripe", True)

        response = shopper.complete()

        assert response.status_code == 201, response.content
        assert VoucherUsage.objects.filter(voucher=voucher).count() == 1


# ============================================================
# The total use cap
# ============================================================


def test_voucher_used_up_by_someone_else_stays_at_zero_and_order_is_refused(store, widget, gateway):
    voucher = VoucherFactory(code="FIRST100", currency="USD", max_uses_total=1)
    late, early = Shopper(email="late@example.com"), Shopper(email="early@example.com")
    for shopper in (late, early):
        shopper.add(widget)
        shopper.apply_voucher("FIRST100")
        _to_payment(shopper, store)
    assert early.pay().status_code == 201  # the one use is taken
    voucher.refresh_from_db()
    assert voucher.current_uses == 1

    changed = late.set_quantity(widget, 2)

    assert changed.json()["voucher_notices"] == []
    assert Decimal(_applied(late)["FIRST100"]["discount_amount"]) == Decimal("0.00")
    refused = late.pay(expect=(400,))
    assert "FIRST100" in refused.json()["message"]
    assert "fully used" in refused.json()["message"]
    assert PaymentIntent.objects.count() == 1
    assert len(gateway.requested) == 1
    assert VoucherUsage.objects.filter(voucher=voucher).count() == 1
    voucher.refresh_from_db()
    assert voucher.current_uses == 1
