"""
A whole purchase through the real endpoints, with a voucher on the bag.

Amounts are Money objects once a voucher, a gift card or a shipping cost is involved,
and each endpoint turns them into JSON itself. So every endpoint a storefront calls on
the way to a paid order is called here with all of them in place.
"""

from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.core.cache import cache
from django.utils import timezone
from djmoney.money import Money
from rest_framework.test import APIClient

from accounts.services.account_creation_service import AccountCreationService
from cart.services.checkout_service import CheckoutService
from catalog.models import GiftCard
from customizable_product.models import DesignDraft
from orders.models import Order
from tests.factories import (
    CartFactory,
    CartItemFactory,
    ComponentRegistryFactory,
    OrderFactory,
    OrderItemFactory,
    PaymentProviderAccountFactory,
    ProductFactory,
    ShippingMethodFactory,
    ShippingZoneFactory,
    StockItemFactory,
    UserFactory,
    VoucherFactory,
)
from vouchers.models import AppliedVoucher, VoucherUsage

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.checkout]


@pytest.fixture(autouse=True)
def _no_rate_limit_left_over():
    """Other tests' requests come from the same address."""
    cache.clear()


ADDRESS = {
    "name": "Gwen Guest",
    "address1": "9 Guest Rd",
    "city": "Portland",
    "state": "OR",
    "postal_code": "97201",
    "country": "US",
    "phone": "+15035550123",
    "email": "gwen@example.com",
}


ACCEPTED = "4242424242424242"
DECLINED = "4000000000000002"


def _card(number):
    return {
        "card": {"number": number, "exp_month": 12, "exp_year": 2030, "cvc": "123"},
        "cardholder_name": "Gwen Guest",
    }


def _ok(response):
    assert response.status_code in (200, 201), response.content
    return response.json()


def test_cart_summary_includes_the_applied_voucher(auth_client, customer_user, site_settings):
    """It answered 500, so the number on the bag icon disappeared."""
    cart = CartFactory(user=customer_user, currency="USD")
    product = ProductFactory(price=Decimal("40.00"), price_currency="USD")
    CartItemFactory(
        cart=cart,
        product=product,
        quantity=2,
        unit_price=Decimal("40.00"),
        unit_price_currency="USD",
    )
    VoucherFactory(code="SAVE10", currency="USD")
    _ok(auth_client.post("/api/cart/apply-voucher/", {"code": "SAVE10"}, format="json"))

    summary = _ok(auth_client.get("/api/cart/summary/"))

    assert summary["item_count"] == 2
    assert summary["voucher_discount"] == 8.0
    assert [(v["code"], v["discount_amount"]) for v in summary["applied_vouchers"]] == [
        ("SAVE10", 8.0)
    ]


@pytest.fixture
def account_at_checkout(site_settings):
    """The store offers an account during checkout. Guests still give no password."""
    site_settings.account_creation_timing = "during_checkout"
    site_settings.save(update_fields=["account_creation_timing"])


@pytest.fixture
def shop(test_gateway_on_disk, django_site, account_at_checkout, warehouse):
    """One product with its last unit in stock, shipping, a voucher and a gift card."""
    product = ProductFactory(
        price=Decimal("40.00"),
        price_currency="USD",
        track_inventory=True,
        allow_backorders=False,
    )
    StockItemFactory(product=product, warehouse=warehouse, on_hand=1)
    method = ShippingMethodFactory(zones=[ShippingZoneFactory(countries=["US"])])
    component = ComponentRegistryFactory(slug="test_gateway", name="Test Gateway")
    PaymentProviderAccountFactory(component=component)
    VoucherFactory(code="ONCE10", currency="USD", max_uses_per_customer=1)
    gift_card = GiftCard.objects.create(
        product=ProductFactory(product_type="gift_card", status="published"),
        initial_value=Money(Decimal("5.00"), "USD"),
        recipient_email="r@test.spwig.com",
        is_active=True,
    )
    with mock.patch("core.license.is_sandbox_mode", return_value=True):
        yield product, method, gift_card


class Visitor:
    """A browser in the store. Every answer has to be a good one."""

    def __init__(self, user=None):
        self.client = APIClient()
        if user:
            self.client.force_login(user, backend="django.contrib.auth.backends.ModelBackend")

    def get(self, path):
        return _ok(self.client.get(f"/api/{path}"))

    def send(self, path, data):
        return _ok(self.client.post(f"/api/{path}", data, format="json"))

    def look(self):
        """What a storefront loads again on any page."""
        for path in ("cart/", "cart/get/", "cart/summary/", "checkout/", "checkout/tenders/"):
            self.get(path)

    def start_payment(self):
        urls = {"return_url": "https://example.test/r", "cancel_url": "https://example.test/c"}
        return f"payments/intents/{self.send('payments/intents/', urls)['intent_id']}/"

    def pay(self, number):
        """Returns the status of the payment."""
        payment = self.start_payment()
        data = {"payment_method_data": _card(number)}
        self.client.post(f"/api/{payment}confirm/", data, format="json")
        return self.get(payment)["status"]


@pytest.mark.parametrize("who", ["guest", "signed in", "new account"])
@pytest.mark.parametrize("declined_first", [False, True], ids=["card works", "declined first"])
def test_last_unit_with_voucher_and_gift_card_can_be_paid(shop, customer_user, who, declined_first):
    product, method, gift_card = shop
    visitor = Visitor(customer_user if who == "signed in" else None)

    visitor.send("cart/add/", {"product_id": product.pk, "quantity": 1})
    visitor.send("cart/apply-voucher/", {"code": "ONCE10"})
    visitor.look()
    contact = {"email": ADDRESS["email"], "first_name": "Gwen", "last_name": "Guest"}
    if who == "new account":
        contact["password"] = "a-Long-pass-4-gwen"
    visitor.send("checkout/contact/", contact)
    assert visitor.get("cart/summary/")["item_count"] == 1
    visitor.send("checkout/shipping-address/", ADDRESS)
    visitor.send("checkout/billing-address/", {"same_as_shipping": True})
    visitor.look()
    assert visitor.get("checkout/shipping-methods/")["shipping_methods"]
    visitor.send("checkout/shipping-method/", {"shipping_method_id": method.pk})
    visitor.look()
    visitor.send("checkout/tenders/gift-card/", {"code": gift_card.code})
    visitor.look()
    visitor.get("checkout/payment-providers/")
    visitor.send("checkout/payment-method/", {"provider": "test_gateway"})
    visitor.look()
    assert visitor.send("checkout/validate/", {}) == {"is_valid": True, "errors": []}

    if declined_first:
        assert visitor.pay(DECLINED) != "succeeded"
        visitor.look()
        assert visitor.get("cart/summary/")["item_count"] == 1
    assert visitor.pay(ACCEPTED) == "succeeded"

    order = Order.objects.get(payment_status="paid")
    # 40.00 less 10%, plus 5.99 shipping; the gift card pays 5.00 of it
    assert order.total_amount == Money("41.99", "USD")
    assert order.shipping_method_name == method.name
    stock = product.stock_items.get()
    assert (stock.on_hand, stock.allocated) == (1, 1)
    visitor.look()
    assert visitor.get("cart/summary/")["item_count"] == 0
    page = visitor.client.get(f"/en/checkout/confirmation/{order.order_number}/")
    assert page.status_code == 200


@pytest.mark.parametrize("who", ["guest", "signed in"])
@pytest.mark.parametrize("limit", ["max_uses_total", "max_uses_per_customer"])
def test_changing_the_cart_after_starting_to_pay_keeps_the_voucher(shop, customer_user, who, limit):
    """Their own unpaid order had used the code up, so the new one was at full price."""
    product, method, _gift_card = shop
    voucher = VoucherFactory(code="HALF", currency="USD", discount_value=50, **{limit: 1})
    visitor = Visitor(customer_user if who == "signed in" else None)
    visitor.send("cart/add/", {"product_id": product.pk, "quantity": 1})
    visitor.send("cart/apply-voucher/", {"code": "HALF"})
    visitor.send("checkout/contact/", {"email": ADDRESS["email"], "first_name": "Gwen"})
    visitor.send("checkout/shipping-address/", ADDRESS)
    visitor.send("checkout/billing-address/", {"same_as_shipping": True})
    visitor.send("checkout/shipping-method/", {"shipping_method_id": method.pk})
    visitor.send("checkout/payment-method/", {"provider": "test_gateway"})
    visitor.start_payment()

    other = ProductFactory(price=Decimal("20.00"), price_currency="USD", track_inventory=False)
    visitor.send("cart/add/", {"product_id": other.pk, "quantity": 1})
    assert visitor.get("cart/summary/")["voucher_discount"] == 30.0
    _ok(visitor.client.delete("/api/cart/remove-voucher/HALF/"))
    visitor.send("cart/apply-voucher/", {"code": "HALF"})

    visitor.send("checkout/shipping-method/", {"shipping_method_id": method.pk})
    assert visitor.pay(ACCEPTED) == "succeeded"
    order = Order.objects.get(payment_status="paid")
    assert (order.items.count(), order.discount_amount) == (2, Money("30.00", "USD"))
    voucher.refresh_from_db()
    assert voucher.current_uses == 1


def test_a_voucher_that_takes_nothing_off_is_not_used_up(shop, customer_user):
    voucher = VoucherFactory(code="OTHERS", currency="USD", max_uses_total=1)
    cart = CartFactory(user=customer_user, currency="USD")
    AppliedVoucher.objects.create(cart=cart, voucher=voucher, discount_amount=Money(0, "USD"))

    CheckoutService._process_voucher_usage(cart, OrderFactory(user=customer_user))

    voucher.refresh_from_db()
    assert voucher.current_uses == 0
    assert not voucher.uses.exists()


@pytest.mark.parametrize("rule", ["max_uses_per_customer", "first_time_customers_only"])
def test_a_new_account_does_not_reset_what_the_guest_has_used(site_settings, rule):
    """The guest's orders stay with the guest, but it is the same customer."""
    guest = AccountCreationService.create_guest_user("Gwen@example.com", "Gwen", "Guest")
    voucher = VoucherFactory(code="ONCE", currency="USD", **{rule: 1})
    order = OrderFactory(user=guest, status="delivered", payment_status="paid")
    VoucherUsage.objects.create(
        voucher=voucher, user=guest, order=order, discount_amount=4, cart_total=40
    )

    account = UserFactory(email="gwen@example.com")
    # Her uses as a guest count once she has confirmed the address is hers
    from accounts.services.email_ownership import confirm_email

    confirm_email(account)

    # As the order is placed, when the guest's email is looked at too
    placing = {"customer_known": True, "email": account.email}
    assert voucher.can_be_used_by_customer(account, context=placing)[0] is False
    assert voucher.can_be_used_by_customer(UserFactory(), context=placing | {"email": ""})[0]


def test_a_replaced_order_keeps_the_customers_design(
    site_settings, django_capture_on_commit_callbacks
):
    """The first order used the draft up, so the one that was paid had no design."""
    product = ProductFactory()
    draft = DesignDraft.objects.create(
        product=product,
        design_data={"surfaces": {"front": {}}},
        expires_at=timezone.now() + timedelta(days=7),
    )
    customizations = {"token": str(draft.token)}

    with mock.patch("customizable_product.tasks.render_design_snapshot.delay") as render:
        with django_capture_on_commit_callbacks(execute=True):
            for item in (OrderItemFactory(product=product), OrderItemFactory(product=product)):
                CheckoutService._create_design_snapshot(item, customizations)
                assert item.design_snapshot.design_data == draft.design_data
            assert not render.called  # the worker could not find the order yet

    assert render.call_count == 2
