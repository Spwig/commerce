"""
A customer whose payment is declined can try again in the same checkout.

Drives the storefront's own requests (the ones checkout.js makes) against a payment
provider that keeps count of the money it took, so that a double charge shows up as
money and not only as a status.

A decline leaves the payment in one of two states, depending on the provider:

- ``open``: declined in the browser; the provider still waits for another card.
- ``failed``: the provider refused our confirmation, and the payment is over for us.
"""

import itertools
from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.core.cache import cache
from django.utils import timezone
from djmoney.money import Money
from rest_framework.test import APIClient

from orders.models import Order
from orders.services.order_release import give_back_voucher_uses
from orders.services.order_service import OrderService
from payment_providers.models import PaymentIntent
from payment_providers.services.checkout_attempts import Closing, begin_confirmation
from payment_providers.services.payment_orchestration_service import PaymentOrchestrationService
from payment_providers.tasks import cancel_abandoned_orders
from tests.factories import (
    ComponentRegistryFactory,
    OrderFactory,
    PaymentProviderAccountFactory,
    ProductFactory,
    ProductVariantFactory,
    ShippingMethodFactory,
    ShippingZoneFactory,
    StockItemFactory,
    VoucherFactory,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.checkout]

ADDRESS = {
    "name": "Robin Retry",
    "address1": "1 Second Chance Way",
    "city": "Portland",
    "state": "OR",
    "postal_code": "97201",
    "country": "US",
    "phone": "+1 503 555 0100",
}


class FakeProvider:
    """Keeps payments like a real provider: they can be paid until they are canceled."""

    capabilities = {"reliable_payment_status": True}
    _ids = itertools.count(1)

    def __init__(self):
        self.payments = {}
        self.can_cancel = True
        self.during_confirm = None
        self.arrives_after_next_answer = False
        self.method = "us_bank_account"  # of a payment that is "processing"
        self.page = ""  # where it is paid, if the provider has a page of its own
        self.reachable = True

    def create_payment_intent_for_checkout(self, amount, **kwargs):
        key = f"pi_retry_{next(self._ids)}"
        self.payments[key] = {"amount": Decimal(amount), "status": "requires_payment_method"}
        return {
            "success": True,
            "provider_intent_id": key,
            "client_secret": f"{key}_secret",
            "checkout_url": self.page,
            "status": "requires_payment_method",
        }

    def _answer(self, key):
        status = self.payments[key]["status"]
        answer = {"success": True, "status": status, "requires_action": False, "error": None}
        if status == "processing":
            answer["payment_method_type"] = self.method
        return answer

    def retrieve_payment_intent(self, intent_id):
        if not self.reachable:
            raise TimeoutError
        answer = self._answer(intent_id)
        if self.arrives_after_next_answer and answer["status"] == "processing":
            self.payments[intent_id]["status"] = "succeeded"
        return answer

    def confirm_payment_intent(self, intent_id, confirmation_data=None):
        card = (confirmation_data or {}).get("card")
        if self.during_confirm:
            self.during_confirm()
        if self.payments[intent_id]["status"] == "canceled":
            return {"success": False, "status": "failed", "message": "Payment was canceled"}
        if card == "declined":
            error = {"code": "card_declined", "message": "Your card was declined."}
            return {"success": False, "status": "failed", "error": error}
        self.payments[intent_id]["status"] = "succeeded"
        return self._answer(intent_id)

    def cancel_payment_intent(self, intent_id, **kwargs):
        if not (self.can_cancel and self.reachable):
            return {"success": False, "status": "unsupported", "message": "Not supported"}
        if self.payments[intent_id]["status"] == "succeeded":
            return {"success": False, "message": "Already paid"}
        if self.payments[intent_id]["status"] == "processing":
            return {"success": False, "message": "In progress"}
        self.payments[intent_id]["status"] = "canceled"
        return {"success": True, "status": "canceled"}

    def pay_in_browser(self, intent_id):
        """The customer pays on a page that is still open. Canceled payments cannot be paid."""
        if self.payments[intent_id]["status"] == "requires_payment_method":
            self.payments[intent_id]["status"] = "succeeded"

    @property
    def taken(self):
        return sum(p["amount"] for p in self.payments.values() if p["status"] == "succeeded")


class Shopper:
    """A customer's browser, making the requests that checkout.js makes."""

    email = "robin@example.com"

    def __init__(self, run_on_commit, user=None):
        self.client = APIClient()
        if user:
            self.client.force_login(user, backend="django.contrib.auth.backends.ModelBackend")
        self.run_on_commit = run_on_commit

    def post(self, path, data=None, expect=(200, 201)):
        with self.run_on_commit(execute=True):
            response = self.client.post(path, data or {}, format="json")
        assert response.status_code in expect, (path, response.status_code, response.content)
        return response.json()

    def add(self, product, quantity=1, **options):
        self.post("/api/cart/add/", {"product_id": product.id, "quantity": quantity, **options})

    def empty_cart(self):
        cart = self.client.get("/api/cart/").json()
        for item in cart["items"]:
            assert self.client.delete(f"/api/cart/items/{item['id']}/").status_code in (200, 204)

    def deliver_to(self, address, method):
        self.post("/api/checkout/shipping-address/", {**address, "email": self.email})
        self.post("/api/checkout/shipping-method/", {"shipping_method_id": method.id})

    def start_payment(self, account):
        """ "Continue to payment": choose the provider, validate, create the payment."""
        self.post("/api/checkout/payment-method/", {"payment_provider_id": str(account.id)})
        self.post(
            "/api/checkout/billing-address/",
            {"same_as_shipping": True, "email": self.email},
        )
        checked = self.post("/api/checkout/validate/", expect=(200, 400))
        assert checked.get("is_valid"), checked.get("errors")
        created = self.request_payment()
        return PaymentIntent.objects.get(pk=created["intent_id"])

    def request_payment(self, expect=(201,)):
        return self.post(
            "/api/payments/intents/",
            {
                "return_url": "https://shop.test/en/checkout/return/",
                "cancel_url": "https://shop.test/en/checkout/",
                "metadata": {"email": self.email},
            },
            expect,
        )

    def confirm(self, intent, card):
        self.post(
            f"/api/payments/intents/{intent.pk}/confirm/",
            {"payment_method_data": {"card": card}},
            expect=(200, 400),
        )
        intent.refresh_from_db()


@pytest.fixture(autouse=True)
def request_limits():
    """All guests here share an IP address, and with it a limit on requests per minute."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def providers():
    """Two payment accounts (the customer can choose) with one provider behind each."""
    accounts = [PaymentProviderAccountFactory(display_name=name) for name in ("Cards", "Other")]
    fakes = {account.pk: FakeProvider() for account in accounts}
    with (
        mock.patch(
            "payment_providers.models.PaymentProviderAccount.get_provider_instance",
            autospec=True,
            side_effect=lambda account: fakes[account.pk],
        ),
        mock.patch(
            "payment_providers.services.payment_orchestration_service.ProviderRegistry.get_provider"
        ),
    ):
        yield accounts, fakes


@pytest.fixture
def product(site_settings, warehouse):
    product = ProductFactory(
        track_inventory=True, allow_backorders=False, price=Decimal("50.00"), status="published"
    )
    StockItemFactory(product=product, warehouse=warehouse, on_hand=5)
    return product


@pytest.fixture
def method():
    return ShippingMethodFactory(zones=[ShippingZoneFactory(countries=["US"])])


@pytest.fixture(params=["guest", "signed in"])
def browser(request, customer_user, django_capture_on_commit_callbacks):
    user = customer_user if request.param == "signed in" else None
    return Shopper(django_capture_on_commit_callbacks, user)


@pytest.fixture
def shopper(browser, product, method):
    shopper = browser
    shopper.add(product)
    shopper.deliver_to(ADDRESS, method)
    return shopper


@pytest.fixture(params=["open", "failed"])
def decline(request, shopper):
    """Let the customer's card be declined, and return the payment."""

    def decline(account):
        intent = shopper.start_payment(account)
        if request.param == "failed":
            shopper.confirm(intent, "declined")
            assert intent.status == "failed"
        return intent

    return decline


@pytest.fixture
def voucher(shopper):
    """A code that can be used once, applied to the cart."""
    voucher = VoucherFactory(code="ONCE", max_uses_total=1, max_uses_per_customer=1)
    shopper.post("/api/cart/apply-voucher/", {"code": "ONCE"})
    return voucher


def _uses(voucher):
    voucher.refresh_from_db()
    assert voucher.uses.count() == voucher.current_uses
    return voucher.current_uses


def _stock(product):
    return list(product.stock_items.values_list("on_hand", "allocated"))


def _pay(shopper, account):
    intent = shopper.start_payment(account)
    shopper.confirm(intent, "good")
    assert intent.status == "succeeded"
    return intent


def _only_order_is_paid():
    order = Order.objects.get()
    assert order.payment_status == "paid"
    return order


def test_plain_retry_pays_one_order(shopper, decline, providers, product):
    accounts, fakes = providers
    decline(accounts[0])
    _pay(shopper, accounts[0])
    order = _only_order_is_paid()
    assert fakes[accounts[0].pk].taken == order.total_amount.amount
    assert _stock(product) == [(5, 1)]


@pytest.mark.parametrize("limit", ["max_uses_per_customer", "max_uses_total"])
def test_single_use_voucher_survives_the_retry(shopper, decline, providers, limit):
    accounts, _ = providers
    voucher = VoucherFactory(code="ONCE", **{limit: 1})
    shopper.post("/api/cart/apply-voucher/", {"code": "ONCE"})
    decline(accounts[0])
    _pay(shopper, accounts[0])
    order = _only_order_is_paid()
    assert order.discount_amount.amount == Decimal("5.00")
    voucher.refresh_from_db()
    assert voucher.current_uses == 1


def test_last_unit_can_still_be_bought(shopper, decline, providers, product):
    accounts, _ = providers
    product.stock_items.update(on_hand=1)
    decline(accounts[0])
    _pay(shopper, accounts[0])
    _only_order_is_paid()
    assert _stock(product) == [(1, 1)]


def test_gift_card_is_taken_once(shopper, decline, providers):
    from tests.integration.test_checkout_session_tenders import _card

    accounts, fakes = providers
    card = _card(ProductFactory(product_type="gift_card", status="published"), "20.00")
    shopper.post("/api/checkout/tenders/gift-card/", {"code": card.code})
    decline(accounts[0])
    _pay(shopper, accounts[0])
    order = _only_order_is_paid()
    card.refresh_from_db()
    assert card.current_balance == Money(0, "USD")
    assert fakes[accounts[0].pk].taken == order.total_amount.amount - 20
    assert order.amount_paid == order.total_amount


def test_another_provider_after_the_decline(shopper, decline, providers, product):
    accounts, fakes = providers
    product.stock_items.update(on_hand=1)
    decline(accounts[0])
    _pay(shopper, accounts[1])
    order = _only_order_is_paid()
    assert fakes[accounts[0].pk].taken == 0
    assert fakes[accounts[1].pk].taken == order.total_amount.amount
    assert order.payment_provider_id == accounts[1].pk


@pytest.mark.parametrize("second", [0, 1], ids=["same provider", "other provider"])
def test_first_payment_cannot_be_paid_as_well(shopper, decline, providers, second):
    """The first payment page is still open in another tab, and the customer pays there too."""
    accounts, fakes = providers
    first = decline(accounts[0])
    _pay(shopper, accounts[second])
    fakes[accounts[0].pk].pay_in_browser(first.provider_intent_id)
    PaymentOrchestrationService.verify_and_sync_payment_status(
        PaymentIntent.objects.get(pk=first.pk), include_canceled=True
    )
    order = _only_order_is_paid()
    assert sum(fake.taken for fake in fakes.values()) == order.total_amount.amount


# --- the order must be the one the customer sees


def _other_product(warehouse, price):
    product = ProductFactory(
        track_inventory=True, allow_backorders=False, price=price, status="published"
    )
    StockItemFactory(product=product, warehouse=warehouse, on_hand=5)
    return product


def test_other_product_at_the_same_price_is_what_gets_ordered(
    shopper, decline, providers, product, warehouse
):
    accounts, _ = providers
    decline(accounts[0])
    other = _other_product(warehouse, product.price)
    shopper.empty_cart()
    shopper.add(other)
    intent = _pay(shopper, accounts[0])
    assert [i.product for i in intent.order.items.all()] == [other]
    assert _stock(product) == [(5, 0)]


def test_other_variant_at_the_same_price_is_what_gets_ordered(
    browser, product, method, providers, warehouse
):
    accounts, _ = providers
    small, large = (ProductVariantFactory(product=product, name=name) for name in ("S", "L"))
    for variant in (small, large):
        StockItemFactory(product=product, variant=variant, warehouse=warehouse, on_hand=5)
    browser.add(product, variant_id=small.id)
    browser.deliver_to(ADDRESS, method)
    browser.start_payment(accounts[0])
    browser.empty_cart()
    browser.add(product, variant_id=large.id)
    intent = _pay(browser, accounts[0])
    assert [i.variant for i in intent.order.items.all()] == [large]


@pytest.mark.parametrize(
    "field,value",
    [
        ("address1", "2 Corrected Street"),
        ("name", "Robin Corrected"),
        ("phone", "+1 503 555 0199"),
    ],
)
def test_corrected_address_is_where_the_order_goes(
    shopper, decline, providers, voucher, product, method, field, value
):
    """With a code that can be used once and the last unit, which the first order holds."""
    accounts, _ = providers
    product.stock_items.update(on_hand=1)
    first = decline(accounts[0])
    shopper.deliver_to({**ADDRESS, field: value}, method)
    second = _pay(shopper, accounts[0])
    assert getattr(second.order, f"shipping_{field}") == value
    assert (_uses(voucher), _stock(product)) == (1, [(1, 1)])
    first.order.refresh_from_db()
    assert (first.order.status, first.order.payment_status) == ("cancelled", "cancelled")


def test_other_shipping_method_at_the_same_price_is_recorded(shopper, decline, providers, method):
    accounts, _ = providers
    decline(accounts[0])
    other = ShippingMethodFactory(name="Pick-up point", zones=list(method.zones.all()))
    shopper.deliver_to(ADDRESS, other)
    assert _pay(shopper, accounts[0]).order.shipping_method_name == "Pick-up point"


def test_adding_a_product_after_the_decline_keeps_the_last_unit(
    shopper, decline, providers, voucher, product, warehouse
):
    accounts, _ = providers
    product.stock_items.update(on_hand=1)
    decline(accounts[0])
    other = _other_product(warehouse, Decimal("10.00"))
    shopper.add(other)
    intent = _pay(shopper, accounts[0])
    assert {i.product for i in intent.order.items.all()} == {product, other}
    assert (_uses(voucher), _stock(product)) == (1, [(1, 1)])


def test_buying_fewer_of_the_last_units_after_the_decline(shopper, decline, providers, product):
    accounts, _ = providers
    product.stock_items.update(on_hand=2)
    shopper.add(product)  # two now
    decline(accounts[0])
    item = shopper.client.get("/api/cart/").json()["items"][0]
    response = shopper.client.patch(
        f"/api/cart/items/{item['id']}/", {"quantity": 1}, format="json"
    )
    assert response.status_code == 200, response.content
    _pay(shopper, accounts[0])
    assert _stock(product) == [(2, 1)]


# --- what the provider says about the first payment


def test_asking_twice_hands_out_the_same_payment(shopper, providers):
    accounts, fakes = providers
    first = shopper.start_payment(accounts[0])
    assert shopper.start_payment(accounts[0]) == first
    assert len(fakes[accounts[0].pk].payments) == 1


@pytest.mark.parametrize("changed", [False, True])
def test_first_payment_had_gone_through_after_all(shopper, providers, product, warehouse, changed):
    accounts, fakes = providers
    first = shopper.start_payment(accounts[0])
    if changed:
        shopper.add(_other_product(warehouse, Decimal("10.00")))
    fakes[accounts[0].pk].pay_in_browser(first.provider_intent_id)
    answer = shopper.request_payment(expect=(400,))
    order = _only_order_is_paid()
    assert (answer["already_paid"], answer["order_number"]) == (True, order.order_number)
    # What has been bought is no longer in the cart; what was added since is
    assert len(shopper.client.get("/api/cart/").json()["items"]) == (1 if changed else 0)
    page = shopper.client.get(f"/en/checkout/confirmation/{order.order_number}/")
    assert page.status_code == 200


def test_payment_in_progress_is_not_paid_twice(shopper, providers, method):
    accounts, fakes = providers
    first = shopper.start_payment(accounts[0])
    fakes[accounts[0].pk].payments[first.provider_intent_id]["status"] = "processing"
    shopper.deliver_to({**ADDRESS, "address1": "2 Corrected Street"}, method)
    assert "still being processed" in shopper.request_payment(expect=(400,))["message"]
    assert Order.objects.get().status == "pending"


def test_payment_that_arrives_while_another_cart_is_ordered_is_not_lost(
    shopper, providers, product, warehouse
):
    """It was still processing when the store asked, and paid a moment later."""
    accounts, fakes = providers
    provider = fakes[accounts[0].pk]
    first = shopper.start_payment(accounts[0])
    provider.payments[first.provider_intent_id]["status"] = "processing"
    shopper.add(_other_product(warehouse, Decimal("10.00")))
    provider.arrives_after_next_answer = True
    assert "no longer in your cart" in shopper.request_payment(expect=(400,))["message"]
    second = PaymentIntent.objects.get(pk=shopper.request_payment(expect=(201,))["intent_id"])
    assert second.order_id != first.order_id

    PaymentOrchestrationService.verify_and_sync_payment_status(
        PaymentIntent.objects.get(pk=first.pk)
    )
    first.order.refresh_from_db()
    assert first.order.payment_status == "paid"
    assert not first.order.order_notes.exists()  # two purchases, nothing to sort out


def test_nothing_is_placed_while_the_provider_does_not_answer(shopper, providers, voucher, method):
    accounts, fakes = providers
    first = shopper.start_payment(accounts[0])
    shopper.deliver_to({**ADDRESS, "address1": "2 Corrected Street"}, method)
    fakes[accounts[0].pk].reachable = False
    assert "could not check" in shopper.request_payment(expect=(400,))["message"]
    assert Order.objects.get().status == "pending"

    # But not for ever: without the code, which stays used, the customer can go on
    PaymentIntent.objects.filter(pk=first.pk).update(expires_at=timezone.now())
    assert "fully used" in shopper.request_payment(expect=(400,))["message"]
    assert shopper.client.delete("/api/cart/remove-voucher/ONCE/").status_code == 200
    _pay(shopper, accounts[1])
    assert _uses(voucher) == 1


def _account_that_cannot_cancel(fakes, accounts, slug):
    accounts[0].component = ComponentRegistryFactory(slug=slug)
    accounts[0].save(update_fields=["component"])
    fakes[accounts[0].pk].can_cancel = False
    if slug == "square":
        # Its payment links. The form in the store is only charged when we confirm.
        fakes[accounts[0].pk].page = "https://square.test/pay"


def test_paypal_cannot_cancel_but_only_takes_money_when_we_confirm(
    shopper, providers, voucher, method
):
    accounts, fakes = providers
    _account_that_cannot_cancel(fakes, accounts, "paypal_checkout")
    first = shopper.start_payment(accounts[0])
    shopper.deliver_to({**ADDRESS, "address1": "2 Corrected Street"}, method)
    _pay(shopper, accounts[0])
    shopper.confirm(first, "good")
    assert first.status == "canceled"
    assert (_uses(voucher), len(Order.objects.filter(payment_status="paid"))) == (1, 1)


def test_paypal_payment_being_confirmed_is_not_taken_for_closed(
    shopper, providers, voucher, method
):
    """PayPal takes the money during that call. The voucher must not come back meanwhile."""
    accounts, fakes = providers
    provider = fakes[accounts[0].pk]
    _account_that_cannot_cancel(fakes, accounts, "paypal_checkout")
    first = shopper.start_payment(accounts[0])
    shopper.deliver_to({**ADDRESS, "address1": "2 Corrected Street"}, method)
    answers = []
    provider.during_confirm = lambda: answers.append(shopper.request_payment(expect=(400,)))
    shopper.confirm(first, "good")
    assert "being completed right now" in answers[0]["message"]
    assert (first.status, _uses(voucher), Order.objects.count()) == ("succeeded", 1, 1)


def test_one_of_two_paypal_confirmations_ending_does_not_hide_the_other(
    shopper, providers, voucher, method
):
    """A second click is declined while the first is still taking the money."""
    accounts, fakes = providers
    provider = fakes[accounts[0].pk]
    _account_that_cannot_cancel(fakes, accounts, "paypal_checkout")
    first = shopper.start_payment(accounts[0])
    shopper.deliver_to({**ADDRESS, "address1": "2 Corrected Street"}, method)
    answers = []

    def second_click():
        provider.during_confirm = None
        shopper.confirm(PaymentIntent.objects.get(pk=first.pk), "declined")
        answers.append(shopper.request_payment(expect=(201, 400)))

    provider.during_confirm = second_click
    shopper.confirm(first, "good")
    assert "being completed right now" in answers[0].get("message", ""), answers
    assert (_uses(voucher), Order.objects.count()) == (1, 1)


def test_confirmation_that_never_ended_does_not_block_the_customer(
    shopper, providers, voucher, method
):
    accounts, fakes = providers
    _account_that_cannot_cancel(fakes, accounts, "paypal_checkout")
    first = shopper.start_payment(accounts[0])
    assert begin_confirmation(first)  # and the server went down
    shopper.deliver_to({**ADDRESS, "address1": "2 Corrected Street"}, method)
    shopper.request_payment(expect=(400,))
    later = timezone.now() + timedelta(minutes=6)
    with mock.patch("payment_providers.services.checkout_attempts.timezone.now") as now:
        now.return_value = later
        shopper.request_payment(expect=(201,))
    assert _uses(voucher) == 1


def test_declined_paypal_payment_can_be_replaced_at_once(shopper, providers, voucher, method):
    accounts, fakes = providers
    _account_that_cannot_cancel(fakes, accounts, "paypal_checkout")
    shopper.confirm(shopper.start_payment(accounts[0]), "declined")
    shopper.deliver_to({**ADDRESS, "address1": "2 Corrected Street"}, method)
    _pay(shopper, accounts[0])
    assert _uses(voucher) == 1


def test_payment_made_just_before_the_store_cancelled_is_recorded(shopper, providers):
    """The store could not reach the provider when it cancelled the order."""
    accounts, fakes = providers
    provider = fakes[accounts[0].pk]
    intent = shopper.start_payment(accounts[0])
    provider.reachable = False
    assert OrderService.cancel_by_staff(intent.order)
    provider.reachable = True
    provider.pay_in_browser(intent.provider_intent_id)
    shopper.confirm(intent, "good")
    order = _only_order_is_paid()
    assert "arrived after this order was cancelled" in order.order_notes.get().note


@pytest.mark.parametrize("slug,claims_to_cancel", [("square", False), ("razorpay", True)])
def test_payment_nobody_can_close_keeps_the_voucher_and_is_noticed(
    shopper, providers, voucher, product, method, slug, claims_to_cancel
):
    accounts, fakes = providers
    product.stock_items.update(on_hand=1)
    _account_that_cannot_cancel(fakes, accounts, slug)
    fakes[accounts[0].pk].can_cancel = claims_to_cancel
    first = shopper.start_payment(accounts[0])
    shopper.deliver_to({**ADDRESS, "address1": "2 Corrected Street"}, method)
    assert "fully used" in shopper.request_payment(expect=(400,))["message"]
    assert shopper.client.delete("/api/cart/remove-voucher/ONCE/").status_code == 200
    second = _pay(shopper, accounts[1])
    assert (_uses(voucher), _stock(product)) == (1, [(1, 1)])

    fakes[accounts[0].pk].pay_in_browser(first.provider_intent_id)
    shopper.client.get(f"/api/payments/intents/{first.pk}/")
    first.order.refresh_from_db()
    assert (first.order.status, first.order.payment_status) == ("cancelled", "paid")
    note = first.order.order_notes.get().note
    assert "arrived after this order was cancelled" in note and second.order.order_number in note


# --- orders that are cancelled


def _cancel_by_customer(order, admin_client):
    assert OrderService.cancel_order(order, order.user)[0]


def _cancel_in_admin(order, admin_client):
    admin_client.post(
        f"/en/admin/orders/order/{order.pk}/change/",
        {"action": "change_status", "new_status": "cancelled"},
    )


def _cancel_in_list(order, admin_client):
    admin_client.post(
        "/en/admin/orders/order/",
        {"action": "mark_as_cancelled", "_selected_action": [order.pk], "_confirmed": "1"},
    )


CANCEL = [_cancel_by_customer, _cancel_in_admin, _cancel_in_list]


@pytest.mark.parametrize("cancel", CANCEL)
def test_cancelled_order_gives_everything_back_and_cannot_be_paid(
    shopper, providers, voucher, product, admin_user, client, cancel
):
    accounts, fakes = providers
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")
    intent = shopper.start_payment(accounts[0])
    assert (_uses(voucher), _stock(product)) == (1, [(5, 1)])
    cancel(intent.order, client)
    intent.order.refresh_from_db()
    assert intent.order.status == "cancelled"
    assert (_uses(voucher), _stock(product)) == (0, [(5, 0)])
    fakes[accounts[0].pk].pay_in_browser(intent.provider_intent_id)
    shopper.confirm(intent, "good")
    assert fakes[accounts[0].pk].taken == 0

    _pay(shopper, accounts[0])  # the same cart can be ordered again
    assert (_uses(voucher), _stock(product)) == (1, [(5, 1)])


@pytest.mark.parametrize("cancel", CANCEL[1:])
def test_order_that_was_just_paid_is_not_cancelled(shopper, providers, admin_user, client, cancel):
    accounts, fakes = providers
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")
    intent = shopper.start_payment(accounts[0])
    fakes[accounts[0].pk].pay_in_browser(intent.provider_intent_id)
    cancel(intent.order, client)
    assert _only_order_is_paid().status == "pending"


def test_order_paid_while_staff_cancel_it_stays(shopper, providers):
    """The payment arrives after the provider was asked and before the order is locked."""
    accounts, _ = providers
    order = shopper.start_payment(accounts[0]).order

    def paid_meanwhile(order, undo_authorization):
        Order.objects.filter(pk=order.pk).update(payment_status="paid")
        return Closing.CLOSED

    with mock.patch(
        "payment_providers.services.checkout_attempts.close_order_payments",
        side_effect=paid_meanwhile,
    ):
        assert not OrderService.cancel_by_staff(order)
        Order.objects.update(payment_status="unpaid")
        order.refresh_from_db()
        assert not OrderService.cancel_order(order, order.user)[0]
    order.refresh_from_db()
    assert (order.status, order.payment_status) == ("pending", "paid")


def test_voucher_use_is_given_back_once(shopper, providers, voucher):
    accounts, _ = providers
    order = shopper.start_payment(accounts[0]).order
    assert [give_back_voucher_uses(order), give_back_voucher_uses(order)] == [1, 0]
    assert _uses(voucher) == 0


class TestAbandonedOrders:
    @pytest.fixture
    def abandoned(self, shopper, providers, voucher):
        """An order whose only payment expired an hour ago."""
        accounts, fakes = providers
        intent = shopper.start_payment(accounts[0])
        PaymentIntent.objects.update(expires_at=timezone.now() - timedelta(hours=1))
        return intent, fakes[accounts[0].pk]

    def test_expired_order_gives_everything_back(self, abandoned, voucher, product):
        assert cancel_abandoned_orders() == {"cancelled": 1}
        assert Order.objects.get().status == "cancelled"
        assert (_uses(voucher), _stock(product)) == (0, [(5, 0)])

    @pytest.mark.parametrize("status", ["processing", "succeeded"])
    def test_payment_that_was_made_is_respected(self, abandoned, status):
        intent, provider = abandoned
        provider.payments[intent.provider_intent_id]["status"] = status
        assert cancel_abandoned_orders() == {"cancelled": 0}
        order = Order.objects.get()
        assert order.status == "pending"
        assert (order.payment_status == "paid") is (status == "succeeded")

    def test_order_is_left_alone_without_an_answer(self, abandoned):
        abandoned[1].reachable = False
        assert cancel_abandoned_orders() == {"cancelled": 0}
        assert Order.objects.get().status == "pending"

    @pytest.mark.parametrize(
        "payment",
        [
            {"client_secret": "", "checkout_url": ""},  # cash or bank transfer
            {"expires_at": timezone.now() + timedelta(days=1)},
        ],
    )
    def test_order_that_is_still_waiting_is_left_alone(self, abandoned, payment):
        PaymentIntent.objects.update(**payment)
        assert cancel_abandoned_orders() == {"cancelled": 0}

    def test_order_from_before_the_update_is_left_alone(self, abandoned):
        """Payments did not record yet what they were for."""
        intent, _ = abandoned
        del intent.metadata["checkout"]
        PaymentIntent.objects.update(metadata=intent.metadata)
        assert cancel_abandoned_orders() == {"cancelled": 0}

    def test_order_the_provider_cannot_close_is_left_alone(self, abandoned):
        abandoned[1].can_cancel = False
        assert cancel_abandoned_orders() == {"cancelled": 0}
        assert Order.objects.get().status == "pending"


@pytest.mark.parametrize("status", ["delivered", "pending"])
def test_old_unpaid_order_without_a_payment_is_never_abandoned(status):
    """Most imported orders are unpaid: their payment was made somewhere else."""
    order = OrderFactory(status=status, payment_status="unpaid")
    Order.objects.update(created_at=timezone.now() - timedelta(days=700))
    assert cancel_abandoned_orders() == {"cancelled": 0}
    order.refresh_from_db()
    assert (order.status, order.payment_status) == (status, "unpaid")
