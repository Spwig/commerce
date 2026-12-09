"""
An order contains exactly what its total is for, whatever happens to the cart meanwhile.

The total was calculated before the order's lines were copied from the cart. A gift card,
a bundle or a booking added in between was in the order without being paid for.
"""

import threading
import time
import uuid
from decimal import Decimal

import pytest
from django.core.cache import cache
from django.db import connections
from djmoney.money import Money
from rest_framework.test import APIClient

from cart.models import CartItem, CheckoutSession
from cart.services.cart_service import CartService
from cart.services.checkout_service import CheckoutService
from catalog.models import BundleItem, GiftCard, StockItem, StockReservation
from orders.models import Order
from payment_providers.services.payment_orchestration_service import PaymentOrchestrationService
from tests.factories import (
    CartFactory,
    PaymentProviderAccountFactory,
    ProductFactory,
    ShippingMethodFactory,
    ShippingZoneFactory,
    StockItemFactory,
    UserFactory,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.checkout]
real_commits = pytest.mark.django_db(transaction=True)  # for the other request to see

ADDRESS = {
    "name": "Ada Audit",
    "address1": "1 Way",
    "city": "Portland",
    "state": "OR",
    "postal_code": "97201",
    "country": "US",
    "phone": "+15035550100",
}


@pytest.fixture(autouse=True)
def _no_rate_limit_left_over():
    cache.clear()


def _plain(warehouse, price="500.00"):
    product = ProductFactory(
        track_inventory=True, allow_backorders=False, price=Decimal(price), status="published"
    )
    StockItemFactory(product=product, warehouse=warehouse, on_hand=10)
    return product, {}


def _bundle(warehouse):
    bundle = ProductFactory(
        product_type="bundle", status="published", price=Decimal("500.00"), track_inventory=False
    )
    component, _options = _plain(warehouse, "10.00")
    BundleItem.objects.create(bundle=bundle, component_product=component, quantity=1)
    return bundle, {}


def _gift_card(warehouse):
    product = ProductFactory(
        product_type="gift_card",
        status="published",
        price=Decimal("500.00"),
        gift_card_denomination_type="fixed",
        gift_card_denominations=[500],
        track_inventory=False,
    )
    recipient = {"recipient_email": "f@example.com", "recipient_name": "F", "amount": "500"}
    return product, {"gift_card_data": recipient}


def _assert_paid_for(order):
    lines = order.items.filter(parent_bundle=None)
    assert sum(line.total_price.amount for line in lines) == order.subtotal.amount


EXTRAS = pytest.mark.parametrize("extra", [_plain, _bundle, _gift_card])


@EXTRAS
@pytest.mark.parametrize("signed_in", [False, True], ids=["guest", "signed in"])
def test_gift_card_does_not_pay_for_items_added_after_it(
    site_settings, warehouse, customer_user, extra, signed_in
):
    client = APIClient()
    if signed_in:
        client.force_login(customer_user, backend="django.contrib.auth.backends.ModelBackend")

    def send(path, data, expect=(200, 201)):
        response = client.post(f"/api/{path}", data, format="json")
        assert response.status_code in expect, response.content

    method = ShippingMethodFactory(zones=[ShippingZoneFactory(countries=["US"])])
    card = GiftCard.objects.create(
        product=ProductFactory(product_type="gift_card", status="published"),
        initial_value=Money("100.00", "USD"),
        recipient_email="r@example.com",
        is_active=True,
    )
    send("cart/add/", {"product_id": _plain(warehouse, "50.00")[0].pk, "quantity": 1})
    send("checkout/shipping-address/", {**ADDRESS, "email": "ada@example.com"})
    send("checkout/shipping-method/", {"shipping_method_id": method.pk})
    send("checkout/billing-address/", {"same_as_shipping": True})
    send("checkout/tenders/gift-card/", {"code": card.code})

    product, options = extra(warehouse)
    send("cart/add/", {"product_id": product.pk, "quantity": 1, **options})
    send("checkout/complete/", {}, expect=(201, 400))

    assert not Order.objects.filter(payment_status="paid").exists()
    for order in Order.objects.all():
        _assert_paid_for(order)


# --- two requests at the same moment


class OtherRequest(threading.Thread):
    """A request from another tab, with its own connection."""

    def __init__(self, call):
        super().__init__(daemon=True)
        self.call = call
        self.error = None

    def run(self):
        try:
            self.call()
        except Exception as error:  # noqa: BLE001 — the test looks at it
            self.error = error
        finally:
            connections.close_all()


class SlowProvider:
    """Runs ``meanwhile`` while the store waits for the earlier payment to be canceled."""

    capabilities = {"reliable_payment_status": True}

    def __init__(self):
        self.meanwhile = None
        self.payments = 0

    def create_payment_intent_for_checkout(self, **kwargs):
        self.payments += 1
        return {
            "success": True,
            "provider_intent_id": f"pi_{self.payments}",
            "client_secret": "secret",
            "status": "requires_payment_method",
        }

    def retrieve_payment_intent(self, intent_id):
        return {"success": True, "status": "requires_payment_method"}

    def cancel_payment_intent(self, intent_id, **kwargs):
        if self.meanwhile:
            self.meanwhile()
        return {"success": True, "status": "canceled"}


@pytest.fixture
def provider(monkeypatch):
    provider = SlowProvider()
    monkeypatch.setattr(
        "payment_providers.models.PaymentProviderAccount.get_provider_instance", lambda a: provider
    )
    monkeypatch.setattr(
        "payment_providers.services.payment_orchestration_service.ProviderRegistry.get_provider",
        lambda slug: SlowProvider,
    )
    return provider


@pytest.fixture
def cart(site_settings, warehouse, provider):
    """A cart of two products that the customer has started to pay for and then changed."""
    cart = CartFactory(user=UserFactory())
    for price in ("10.00", "20.00"):
        ok, message, _item = CartService.add_item(cart, _plain(warehouse, price)[0].pk, quantity=1)
        assert ok, message
    session = CheckoutService.get_or_create_session(cart)
    session.shipping_address_data = ADDRESS
    session.selected_shipping_method = ShippingMethodFactory(
        zones=[ShippingZoneFactory(countries=["US"])]
    )
    session.payment_provider = PaymentProviderAccountFactory()
    session.save()
    session.recalculate_totals()
    _pay(cart)
    assert CartService.update_item(cart.items.first(), quantity=2)[0]
    return cart


def _pay(cart):
    session = CheckoutSession.objects.get(cart=cart)
    ok, intent, message = PaymentOrchestrationService.create_payment_intent(
        session, session.payment_provider, "https://example.test/r", "https://example.test/c"
    )
    assert ok, message
    return intent


@real_commits
@EXTRAS
def test_item_added_while_the_order_is_placed_is_not_in_it(cart, warehouse, provider, extra):
    product, options = extra(warehouse)
    other = OtherRequest(lambda: CartService.add_item(cart, product.pk, quantity=1, **options))
    provider.meanwhile = lambda: (other.start(), other.join(2))

    intent = _pay(cart)
    other.join(30)

    assert other.error is None
    order = Order.objects.get(pk=intent.order_id)
    _assert_paid_for(order)
    assert intent.amount == order.total_amount
    assert cart.items.filter(product=product).exists()  # it waits for the next order


@real_commits
def test_quantity_changed_while_the_order_is_placed(cart, provider):
    """The two requests waited for each other, and the database ended one of them."""
    item = cart.items.first()
    other = OtherRequest(
        lambda: CartService.update_item(CartItem.objects.get(pk=item.pk), quantity=3)
    )
    provider.meanwhile = lambda: (other.start(), time.sleep(1.5))

    order = Order.objects.get(pk=_pay(cart).order_id)
    other.join(30)

    assert other.error is None
    _assert_paid_for(order)
    item.refresh_from_db()
    assert item.quantity == 3


def test_bulk_cancelling_in_the_merchant_app_frees_the_stock(cart, admin_user):
    order = Order.objects.get()
    items = [item.product.stock_items.get() for item in order.items.all()]
    assert all(stock.allocated for stock in items)
    StockReservation.objects.all().delete()  # what the cart itself holds is not the question
    for stock in items:
        StockItem.objects.filter(pk=stock.pk).update(
            allocated=order.items.get(product=stock.product).quantity
        )
    app = APIClient()
    app.force_authenticate(admin_user)

    response = app.post(
        "/api/admin/orders/bulk/status/",
        {"order_numbers": [order.order_number], "status": "cancelled"},
        format="json",
    )

    assert response.json()["data"]["succeeded"] == 1, response.content
    order.refresh_from_db()
    assert order.status == "cancelled"
    assert order.payment_intents.get().status == "canceled"
    assert [StockItem.objects.get(pk=stock.pk).allocated for stock in items] == [0, 0]


def test_order_is_refused_if_a_line_was_added_without_the_lock(cart, warehouse, monkeypatch):
    """The last check, for a cart change that forgets to wait."""
    extra, _options = _plain(warehouse)
    recalculate = CheckoutSession.recalculate_totals

    def recalculate_then_add(session):
        recalculate(session)
        CartItem.objects.get_or_create(
            cart=session.cart, product=extra, defaults={"unit_price": Money("500.00", "USD")}
        )

    session = CheckoutSession.objects.get(cart=cart)
    orders = Order.objects.count()
    CartItem.objects.filter(product=extra).delete()
    monkeypatch.setattr(CheckoutSession, "recalculate_totals", recalculate_then_add)

    placed, message, order = CheckoutService.create_order(session)

    assert (placed, order) == (False, None)
    assert "changed" in str(message)
    assert Order.objects.count() == orders


# --- a guest signs in, and has a cart there already


def _merged(owner, *carts):
    for cart in carts:
        cart.user, cart.session_key = owner, None
        cart.save()
    return CartService.get_or_create_cart(user=owner)


def _guest_cart():
    return CartFactory(user=None, session_key=uuid.uuid4().hex)


def test_signing_in_keeps_the_stock_right(site_settings, warehouse):
    """The units of the merged line stayed allocated for good."""
    product, _options = _plain(warehouse)
    carts = [_guest_cart(), _guest_cart()]
    for cart, quantity in zip(carts, (1, 2), strict=True):
        assert CartService.add_item(cart, product.pk, quantity=quantity)[0]

    cart = _merged(UserFactory(), *carts)

    item = cart.items.get()
    assert item.quantity == 3
    assert StockReservation.objects.get().quantity == 3
    assert product.stock_items.get().allocated == 3
    assert CartService.remove_item(item)[0]
    assert product.stock_items.get().allocated == 0


def test_signing_in_keeps_each_gift_card_recipient(site_settings, warehouse):
    product, options = _gift_card(warehouse)
    carts = [_guest_cart(), _guest_cart()]
    for cart, email in zip(carts, ("ann@example.com", "bob@example.com"), strict=True):
        data = {**options["gift_card_data"], "recipient_email": email}
        assert CartService.add_item(cart, product.pk, quantity=1, gift_card_data=data)[0]

    cart = _merged(UserFactory(), *carts)

    recipients = {item.gift_card_data["recipient_email"] for item in cart.items.all()}
    assert recipients == {"ann@example.com", "bob@example.com"}


def test_signing_in_keeps_all_parts_of_a_bundle(site_settings, warehouse):
    bundle = ProductFactory(product_type="bundle", price=Decimal("30.00"), track_inventory=False)
    part, _options = _plain(warehouse, "5.00")
    BundleItem.objects.create(bundle=bundle, component_product=part, quantity=2)
    carts = [_guest_cart(), _guest_cart()]
    for cart in carts:
        assert CartService.add_item(cart, bundle.pk, quantity=1)[0]

    cart = _merged(UserFactory(), *carts)

    sets = cart.items.get(parent_bundle=None)
    assert (sets.quantity, sets.component_items.get().quantity) == (2, 4)
