"""Requests that reach the store at the same moment while a customer pays again."""

import threading
import time
from decimal import Decimal

import pytest
from django.db import connections

from cart.models import CheckoutSession
from cart.services.cart_service import CartService
from cart.services.checkout_service import CheckoutService
from catalog.services import fulfillment_service
from catalog.services.stock_reservation import StockReservationService
from orders.models import Order
from orders.services.order_service import OrderService
from payment_providers.models import PaymentIntent
from payment_providers.services.payment_orchestration_service import PaymentOrchestrationService
from tests.factories import (
    CartFactory,
    CartItemFactory,
    PaymentProviderAccountFactory,
    ProductFactory,
    ShippingMethodFactory,
    ShippingZoneFactory,
    StockItemFactory,
    UserFactory,
)
from tests.integration.test_payment_retry import ADDRESS, FakeProvider
from vouchers.models import VoucherCode, VoucherUsage

pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.integration,
    pytest.mark.checkout,
]


class SlowProvider(FakeProvider):
    """Every call takes long enough for another request to get in between."""

    def create_payment_intent_for_checkout(self, amount, **kwargs):
        time.sleep(0.2)
        return super().create_payment_intent_for_checkout(amount, **kwargs)

    def cancel_payment_intent(self, intent_id, **kwargs):
        time.sleep(0.2)
        return super().cancel_payment_intent(intent_id, **kwargs)


@pytest.fixture
def checkout(site_settings, warehouse, monkeypatch):
    from tests.tier2.test_gateway_scenario_matrix import _ready_session

    provider = SlowProvider()
    monkeypatch.setattr(
        "payment_providers.models.PaymentProviderAccount.get_provider_instance",
        lambda account: provider,
    )
    monkeypatch.setattr(
        "payment_providers.services.payment_orchestration_service.ProviderRegistry.get_provider",
        lambda slug: FakeProvider,
    )
    account = PaymentProviderAccountFactory()
    session = _ready_session(account, price="100.00")

    def start_payment(return_url="https://e.test/r"):
        return PaymentOrchestrationService.create_payment_intent(
            CheckoutSession.objects.get(pk=session.pk), account, return_url, "https://e.test/c"
        )

    return session, provider, start_payment


def _at_once(*calls):
    """Run ``calls`` in parallel, each with its own database connection."""
    results = [None] * len(calls)
    ready = threading.Barrier(len(calls))

    def run(index, call):
        try:
            ready.wait()
            results[index] = call()
        except Exception as e:
            results[index] = e
        finally:
            connections.close_all()

    threads = [threading.Thread(target=run, args=pair) for pair in enumerate(calls)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)
    assert not any(isinstance(result, Exception) for result in results), results
    return results


def test_double_click_and_double_cancellation(checkout):
    """One payment for two clicks, and one voucher use given back for two cancellations."""
    _, provider, start_payment = checkout
    (ok1, first, _), (ok2, second, _) = _at_once(start_payment, start_payment)
    assert ok1 and ok2 and first == second
    assert len(provider.payments) == 1

    order = Order.objects.get()
    voucher = VoucherCode.objects.create(
        code="ONCE", name="Once", discount_value=10, current_uses=2
    )
    VoucherUsage.objects.create(
        voucher=voucher, order=order, user=order.user, discount_amount=1, cart_total=1
    )

    def cancel():
        return OrderService.cancel_by_staff(Order.objects.get(pk=order.pk))

    _at_once(cancel, cancel)
    voucher.refresh_from_db()
    assert (voucher.current_uses, voucher.uses.count()) == (1, 0)


def test_payment_reported_while_the_changed_cart_is_ordered(checkout):
    """The webhook for the first payment and the next "continue to payment" meet."""
    session, provider, start_payment = checkout
    for delay in (0, 0.1, 0.3):
        first = start_payment()[1]
        product = ProductFactory(digital=True, price=Decimal("1.00"))
        CartItemFactory(cart=session.cart, product=product)
        provider.pay_in_browser(first.provider_intent_id)

        def webhook(pk=first.pk, delay=delay):
            time.sleep(delay)
            return PaymentOrchestrationService.verify_and_sync_payment_status(
                PaymentIntent.objects.get(pk=pk), include_canceled=True
            )

        _at_once(start_payment, webhook)
        first.refresh_from_db()
        assert (first.status, first.order.payment_status) == ("succeeded", "paid")
        assert first.order.payment_transactions.filter(transaction_type="charge").count() == 1
        if not CheckoutSession.objects.filter(pk=session.pk).exists():
            break  # the webhook came first and the purchase is complete


def test_cancelled_order_has_no_payment_left_to_pay(checkout):
    """The customer starts another payment for the order while it is being cancelled."""
    _, provider, start_payment = checkout
    ways = [
        lambda intent: OrderService.cancel_by_staff(intent.order),
        lambda intent: OrderService.cancel_order(intent.order, intent.order.user),
        lambda intent: PaymentOrchestrationService.cancel_payment_intent(intent),
    ]
    for number, cancel in enumerate(ways):
        intent = PaymentIntent.objects.select_related("order").get(pk=start_payment()[1].pk)
        _at_once(
            lambda cancel=cancel, intent=intent: cancel(intent),
            lambda number=number: start_payment(f"https://e.test/r{number}"),
        )
        for payment in PaymentIntent.objects.filter(order__status="cancelled"):
            assert provider.payments[payment.provider_intent_id]["status"] == "canceled", number


class TestStockIsNotLockedForLong:
    """A checkout waits for its payment provider. Other shoppers must not wait with it."""

    def _product(self, warehouse):
        product = ProductFactory(
            track_inventory=True, allow_backorders=False, price=Decimal("10.00"), status="published"
        )
        StockItemFactory(product=product, warehouse=warehouse, on_hand=10)
        return product

    def _checkout(self, account, *products):
        cart = CartFactory(user=UserFactory())
        for product in products:
            ok, message, _item = CartService.add_item(cart, product.pk, quantity=1)
            assert ok, message
        session = CheckoutService.get_or_create_session(cart)
        session.shipping_address_data = ADDRESS
        session.selected_shipping_method = ShippingMethodFactory(
            zones=[ShippingZoneFactory(countries=["US"])]
        )
        session.payment_provider = account
        session.save()
        return session

    def _pay(self, session, address1=None):
        session = CheckoutSession.objects.get(pk=session.pk)
        if address1:
            session.shipping_address_data = {**ADDRESS, "address1": address1}
            session.save(update_fields=["shipping_address_data"])
        ok, _intent, message = PaymentOrchestrationService.create_payment_intent(
            session, session.payment_provider, "https://e.test/r", "https://e.test/c"
        )
        assert ok, message

    def test_replacing_an_order(self, checkout, warehouse, monkeypatch):
        session, provider, _ = checkout
        account = session.payment_provider
        one, two = self._product(warehouse), self._product(warehouse)

        # Somebody else adds the product while the provider takes its time
        first = self._checkout(account, one)
        self._pay(first)
        stranger = CartFactory(user=UserFactory())
        waited = []

        def add():
            time.sleep(0.5)
            start = time.monotonic()
            assert CartService.add_item(stranger, one.pk, quantity=1)[0]
            waited.append(time.monotonic() - start)

        create = provider.create_payment_intent_for_checkout
        monkeypatch.setattr(
            provider,
            "create_payment_intent_for_checkout",
            lambda **kwargs: (time.sleep(3), create(**kwargs))[1],
        )
        _at_once(lambda: self._pay(first, "2 Corrected Street"), add)
        monkeypatch.undo()
        assert waited[0] < 1.5
        assert one.stock_items.get().allocated == 2

    def test_two_checkouts_with_the_same_products(self, checkout, warehouse, monkeypatch):
        """In opposite order, and their reservations have expired."""
        account = checkout[0].payment_provider
        one, two = self._product(warehouse), self._product(warehouse)
        sessions = [self._checkout(account, one, two), self._checkout(account, two, one)]
        for session in sessions:
            StockReservationService.release_cart_reservations(session.cart)
        allocate = fulfillment_service.allocate_stock

        def slowly(*args, **kwargs):
            result = allocate(*args, **kwargs)
            time.sleep(0.4)
            return result

        monkeypatch.setattr(fulfillment_service, "allocate_stock", slowly)
        _at_once(*(lambda session=session: self._pay(session) for session in sessions))
        assert [p.stock_items.get().allocated for p in (one, two)] == [2, 2]

    def test_replacing_an_order_locks_all_its_stock_at_once(self, checkout, warehouse, monkeypatch):
        """It needs the old order's units, and others for the changed cart."""
        account = checkout[0].payment_provider
        low, high = self._product(warehouse), self._product(warehouse)
        first = self._checkout(account, high)
        self._pay(first)
        assert CartService.update_item(first.cart.items.get(), quantity=2)[0]
        assert CartService.add_item(first.cart, low.pk, quantity=1)[0]
        second = self._checkout(account, high, low)
        for session in (first, second):
            StockReservationService.release_cart_reservations(session.cart)
        lock = fulfillment_service.lock_stock

        def slowly(places, also=()):
            lock(places, also)
            time.sleep(0.6)

        monkeypatch.setattr(fulfillment_service, "lock_stock", slowly)
        _at_once(lambda: self._pay(first), lambda: (time.sleep(0.35), self._pay(second)))
        assert [p.stock_items.get().allocated for p in (low, high)] == [2, 3]
