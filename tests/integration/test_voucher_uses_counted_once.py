"""
Every use of a voucher is counted once, wherever it is used, and the count holds under load.

- A first-orders-only code counts as once per customer when the order is placed: an
  earlier order with it that is not paid yet already uses it up.
- Placing an order locks all of its vouchers, in one order, before checking them: two
  checkouts sharing two capped codes, applied in opposite orders, can't both get them.
- Staff adding a voucher to an order count it like checkout: the cap and the
  per-customer limit hold, a use is recorded, removing it gives the use back, and the
  discount is counted once. An order without an account fails a customer-group rule.
- Signing in adopts the guest cart after locking its checkout, like every cart change,
  and notices about vouchers taken off move to the cart that stays.
"""

import threading
import time
import uuid
from contextlib import nullcontext
from decimal import Decimal
from unittest import mock

import pytest
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.db import DatabaseError, connection, transaction
from django.test import Client

from cart.models import Cart, CheckoutSession
from cart.services.checkout_service import CheckoutService
from orders.models import Order
from tests.factories import (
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
from tests.shopper import MODEL_BACKEND, US_ADDRESS, Shopper, fake_gateway
from vouchers.models import VoucherCode, VoucherRestriction, VoucherUsage

pytestmark = [pytest.mark.integration, pytest.mark.checkout, pytest.mark.vouchers]

BILLING = {**US_ADDRESS, "address_type": "billing"}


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


def _to_payment(shopper, store):
    shopper.ship_to(US_ADDRESS, store["method"])
    shopper.bill_same_as_shipping()
    shopper.choose_provider(store["stripe"])


def _paid_order_for(user):
    order = OrderFactory(user=user, email=user.email)
    Order.objects.filter(pk=order.pk).update(payment_status="paid")
    return order


# ============================================================
# First orders only, counted once per customer
# ============================================================


@pytest.mark.django_db
def test_first_order_code_on_an_unpaid_order_is_not_given_again_to_that_email(
    store, gateway, site_settings
):
    """Nothing is paid yet, so "first order" alone would let both through."""
    widget = ProductFactory(price=Decimal("50.00"))
    voucher = VoucherFactory(code="WELCOME", currency="USD", first_time_customers_only=True)
    first, second = Shopper(email="new@example.com"), Shopper(email="new@example.com")
    for shopper in (first, second):
        shopper.add(widget)
        shopper.apply_voucher("WELCOME")
        _to_payment(shopper, store)

    assert first.pay().status_code == 201
    refused = second.pay(expect=(400,))

    assert refused.json()["message"] == "The voucher WELCOME can't be used on this order."
    assert VoucherUsage.objects.filter(voucher=voucher).count() == 1
    assert len(gateway.requested) == 1


@pytest.mark.django_db
def test_first_order_code_is_given_to_two_different_new_customers(store, gateway, site_settings):
    widget = ProductFactory(price=Decimal("50.00"))
    voucher = VoucherFactory(code="WELCOME", currency="USD", first_time_customers_only=True)
    for email in ("one@example.com", "two@example.com"):
        shopper = Shopper(email=email)
        shopper.add(widget)
        shopper.apply_voucher("WELCOME")
        _to_payment(shopper, store)
        assert shopper.pay().status_code == 201

    assert VoucherUsage.objects.filter(voucher=voucher).count() == 2


# ============================================================
# Placing orders at the same moment
# ============================================================


def _ready_cart(user, product, provider, codes):
    """A cart of ``user`` with ``codes`` applied in that order, ready to place."""
    cart = CartFactory(user=user)
    CartItemFactory(cart=cart, product=product)
    for code in codes:
        applied, message, _discount = cart.apply_voucher(code, user)
        assert applied, message
    session = CheckoutService.get_or_create_session(cart)
    CheckoutService.set_billing_address(
        session, same_as_shipping=False, address_data=dict(BILLING), email=user.email
    )
    session.payment_provider = provider
    session.save(update_fields=["payment_provider"])
    session.recalculate_totals()
    return session


def _place_at_once(sessions, slow_checks=False):
    """Place each session's order in its own thread, all released together."""
    barrier = threading.Barrier(len(sessions))
    results, errors = [], []
    original = VoucherCode.check_rules

    def slow(self, *args, **kwargs):
        # Widens the moment between taking one voucher's lock and the next
        time.sleep(0.4)
        return original(self, *args, **kwargs)

    def place(session_pk):
        try:
            session = CheckoutSession.objects.select_related("cart__user").get(pk=session_pk)
            barrier.wait(timeout=30)
            ok, message, order = CheckoutService.create_order(session)
            results.append((ok, str(message), order.pk if order else None))
        except Exception as exc:  # noqa: BLE001 — surfaced by the assertions
            errors.append(exc)
        finally:
            connection.close()

    slowed = mock.patch.object(VoucherCode, "check_rules", autospec=True, side_effect=slow)
    with slowed if slow_checks else nullcontext():
        threads = [threading.Thread(target=place, args=(s.pk,)) for s in sessions]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=120)
    assert not any(thread.is_alive() for thread in threads), "a checkout hung"
    return results, errors


@pytest.mark.django_db(transaction=True)
def test_two_checkouts_sharing_two_capped_codes_in_opposite_orders_get_them_once(
    site_settings, warehouse
):
    """Each code can be used once. Before, the two could deadlock, and one failed with an error."""
    provider = PaymentProviderAccountFactory()
    ebook = ProductFactory(product_type="digital", price=Decimal("40.00"))
    first_code = VoucherFactory(code="LIMITED-A", currency="USD", max_uses_total=1)
    second_code = VoucherFactory(code="LIMITED-B", currency="USD", max_uses_total=1)
    alice, bob = UserFactory(), UserFactory()
    sessions = [
        _ready_cart(alice, ebook, provider, ["LIMITED-A", "LIMITED-B"]),
        _ready_cart(bob, ebook, provider, ["LIMITED-B", "LIMITED-A"]),
    ]

    results, errors = _place_at_once(sessions, slow_checks=True)

    assert errors == [], errors
    assert sorted(ok for ok, _message, _order in results) == [False, True], results
    refused = next(message for ok, message, _order in results if not ok)
    assert "fully used" in refused
    for voucher in (first_code, second_code):
        voucher.refresh_from_db()
        assert voucher.current_uses == 1
        assert VoucherUsage.objects.filter(voucher=voucher).count() == 1
    assert Order.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_one_customer_placing_two_first_order_carts_at_once_gets_the_code_once(
    site_settings, warehouse
):
    provider = PaymentProviderAccountFactory()
    ebook = ProductFactory(product_type="digital", price=Decimal("40.00"))
    voucher = VoucherFactory(code="WELCOME", currency="USD", first_time_customers_only=True)
    customer = UserFactory()
    sessions = [_ready_cart(customer, ebook, provider, ["WELCOME"]) for _cart in range(2)]

    results, errors = _place_at_once(sessions)

    assert errors == [], errors
    assert sorted(ok for ok, _message, _order in results) == [False, True], results
    assert VoucherUsage.objects.filter(voucher=voucher, user=customer).count() == 1


# ============================================================
# Staff adding a voucher to an order
# ============================================================


@pytest.mark.django_db
class TestStaffAddVoucherToOrder:
    @pytest.fixture
    def merchant(self, site_settings):
        client = Client()
        client.force_login(UserFactory(staff=True), backend=MODEL_BACKEND)
        return client

    @pytest.fixture
    def customer(self):
        return UserFactory()

    def _order(self, user):
        order = OrderFactory(user=user, status="processing")
        OrderItemFactory(order=order, product=ProductFactory(price=Decimal("100.00")))
        return order

    def _apply(self, merchant, order, code, expect=200):
        response = merchant.post(
            f"/api/admin/order/{order.pk}/voucher/apply/",
            {"voucher_code": code},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        assert response.status_code == expect, response.content
        body = response.json()
        # A refusal comes as a message, or as the form's errors when the form refuses it
        body["said"] = str(body.get("message") or body.get("errors") or "")
        return body

    def _remove(self, merchant, order, voucher):
        response = merchant.post(
            f"/api/admin/order/{order.pk}/voucher/{voucher.pk}/remove/",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        assert response.status_code == 200, response.content

    def test_added_voucher_is_a_recorded_use_and_discounts_once(self, merchant, customer):
        voucher = VoucherFactory(code="SORRY10", currency="USD")  # 10% off
        order = self._order(customer)

        self._apply(merchant, order, "SORRY10")

        order.refresh_from_db()
        voucher.refresh_from_db()
        assert voucher.current_uses == 1
        usage = VoucherUsage.objects.get(voucher=voucher)
        assert (usage.order_id, usage.user_id) == (order.pk, customer.pk)
        assert order.discount_amount.amount == Decimal("10.00")

    def test_removing_it_gives_the_use_back(self, merchant, customer):
        voucher = VoucherFactory(code="SORRY10", currency="USD")
        order = self._order(customer)
        self._apply(merchant, order, "SORRY10")

        self._remove(merchant, order, voucher)

        order.refresh_from_db()
        voucher.refresh_from_db()
        assert voucher.current_uses == 0
        assert not VoucherUsage.objects.filter(voucher=voucher).exists()
        assert order.discount_amount.amount == Decimal("0.00")

    def test_once_per_customer_code_goes_on_one_of_their_orders(self, merchant, customer):
        VoucherFactory(code="ONCE", currency="USD", max_uses_per_customer=1)
        self._apply(merchant, self._order(customer), "ONCE")

        refused = self._apply(merchant, self._order(customer), "ONCE", expect=400)

        assert "usage limit" in refused["said"]
        assert VoucherUsage.objects.filter(voucher__code="ONCE").count() == 1

    def test_first_order_code_goes_on_one_of_their_orders(self, merchant, customer):
        VoucherFactory(code="WELCOME", currency="USD", first_time_customers_only=True)
        self._apply(merchant, self._order(customer), "WELCOME")

        self._apply(merchant, self._order(customer), "WELCOME", expect=400)

        assert VoucherUsage.objects.filter(voucher__code="WELCOME").count() == 1

    def test_code_used_up_by_another_customer_is_refused(self, merchant, customer):
        VoucherFactory(code="LAST1", currency="USD", max_uses_total=1)
        self._apply(merchant, self._order(customer), "LAST1")

        refused = self._apply(merchant, self._order(UserFactory()), "LAST1", expect=400)

        assert "usage limit" in refused["said"]
        assert VoucherCode.objects.get(code="LAST1").current_uses == 1

    @pytest.mark.parametrize("inclusive,accepted", [(True, False), (False, True)])
    def test_order_without_an_account_and_a_group_rule(self, merchant, inclusive, accepted):
        """Who the customer is can't change on a placed order: no account is in no group."""
        Group.objects.create(name="VIP")
        voucher = VoucherFactory(code="VIPRULE", currency="USD")
        VoucherRestriction.objects.create(
            voucher=voucher,
            restriction_type="user_group",
            restriction_value="VIP",
            is_inclusive=inclusive,
        )
        order = self._order(None)

        self._apply(merchant, order, "VIPRULE", expect=200 if accepted else 400)

        assert VoucherUsage.objects.filter(voucher=voucher).exists() is accepted


# ============================================================
# Signing in
# ============================================================


@pytest.mark.django_db
def test_notice_from_signing_in_reaches_the_cart_that_stays(store, customer_user):
    """
    The guest cart is merged into the customer's fuller cart: the reason its
    first-order voucher was taken off must not be lost with it.
    """
    VoucherFactory(code="WELCOME", currency="USD", first_time_customers_only=True)
    _paid_order_for(customer_user)
    on_phone = Shopper(user=customer_user)
    on_phone.add(ProductFactory(name="Kettle", price=Decimal("40.00")))
    on_phone.add(ProductFactory(name="Mug", price=Decimal("8.00")))
    laptop = Shopper()
    laptop.add(ProductFactory(name="Tea", price=Decimal("6.00")))
    laptop.apply_voucher("WELCOME")

    laptop.sign_in(customer_user)
    cart = laptop.cart()

    assert len(cart["items"]) == 3
    assert cart["applied_vouchers"] == []
    assert any("WELCOME" in notice for notice in cart["voucher_notices"]), cart["voucher_notices"]
    assert Cart.objects.filter(user=customer_user).count() == 1


@pytest.mark.django_db(transaction=True)
def test_signing_in_waits_for_the_checkout_before_locking_the_cart(site_settings, warehouse):
    """
    Every cart change locks the checkout, then the cart. Signing in must too: holding
    the cart while waiting for the checkout deadlocks against a change in progress.
    """
    from cart.signals import merge_guest_cart_on_login

    customer = UserFactory()
    _paid_order_for(customer)
    VoucherFactory(code="WELCOME", currency="USD", first_time_customers_only=True)
    cart = CartFactory(user=None, session_key=f"guest-{uuid.uuid4().hex}")
    CartItemFactory(cart=cart, product=ProductFactory(price=Decimal("20.00")))
    applied, message, _discount = cart.apply_voucher("WELCOME", None)
    assert applied, message
    session = CheckoutService.get_or_create_session(cart)

    class Request:
        def __init__(self):
            self.session = {"guest_cart_id": cart.pk}

    sign_in_errors = []

    def sign_in():
        try:
            merge_guest_cart_on_login(sender=None, request=Request(), user=customer)
        except Exception as exc:  # noqa: BLE001 — surfaced by the assertion
            sign_in_errors.append(exc)
        finally:
            connection.close()

    def cart_lock_free():
        """Whether another change could take the cart row now, without waiting."""
        answer = []

        def try_lock():
            try:
                with transaction.atomic():
                    Cart.objects.select_for_update(nowait=True).get(pk=cart.pk)
                answer.append(True)
            except DatabaseError:
                answer.append(False)
            finally:
                connection.close()

        probe = threading.Thread(target=try_lock)
        probe.start()
        probe.join(timeout=30)
        return answer == [True]

    with transaction.atomic():
        # A cart change in progress holds the checkout
        list(CheckoutSession.objects.select_for_update().filter(pk=session.pk))
        thread = threading.Thread(target=sign_in)
        thread.start()
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline and not _someone_waits_for_a_lock():
            time.sleep(0.05)
        assert _someone_waits_for_a_lock(), "signing in never waited"
        free = cart_lock_free()
    thread.join(timeout=60)

    assert not thread.is_alive()
    assert sign_in_errors == [], sign_in_errors
    assert free, "signing in held the cart while it waited for the checkout"
    assert Cart.objects.get(pk=cart.pk).user_id == customer.pk


def _someone_waits_for_a_lock():
    with connection.cursor() as cursor:
        # Inside a transaction the activity view keeps its first snapshot
        cursor.execute("SELECT pg_stat_clear_snapshot()")
        cursor.execute(
            "SELECT count(*) FROM pg_stat_activity "
            "WHERE datname = current_database() AND wait_event_type = 'Lock'"
        )
        return cursor.fetchone()[0] > 0
