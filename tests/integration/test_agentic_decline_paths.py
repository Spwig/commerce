"""
A declined assistant payment, end to end: what the provider is asked, and what it costs.

Follow-up to test_agentic_checkout_owner_and_declines.py. Here the provider is
a small fake that remembers each payment as a real one does (a declined card
leaves the payment open for another card; a cancel closes it; a lookup says
where it is), and every request is a signed HTTP request.

After a definite decline the store asks the provider to close the payment.
Only when the provider has closed it is the order cancelled, and only then
does it stop counting against the daily caps. A payment that may still be
taken (the close refused or failing, a lookup that can't be made, a 3-D
Secure step, a payment being processed) keeps its order counting.
"""

import uuid
from decimal import Decimal
from unittest import mock

import pytest
from django.core.cache import cache
from djmoney.money import Money

from agentic.models import AgenticSettings
from agentic.tests.signing import AgentSigner
from orders.models import Order
from tests.factories import ComponentRegistryFactory, PaymentProviderAccountFactory, ProductFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

REGISTRY = "payment_providers.services.payment_orchestration_service.ProviderRegistry.get_provider"
GET_PROVIDER = "payment_providers.models.PaymentProviderAccount.get_provider_instance"
CREATE = "/api/agentic/ucp/checkout-sessions/"

BUYER = {
    "email": "shopper@example.com",
    "name": "Dana Digital",
    "billing_address": {
        "address_type": "billing",
        "name": "Dana Digital",
        "address1": "500 Market St",
        "city": "Beverly Hills",
        "state": "CA",
        "country": "US",
        "postal_code": "90210",
    },
}
CARD = {"card": {"number": "4242424242424242"}}


class FakeGateway:
    """
    A payment provider that remembers its payments.

    `confirm_with` is what the next confirmation does: "succeed", "decline",
    "3ds" or "process". `cancel_with` is what a cancel does: "cancel",
    "refuse" or "raise". Lookups from the `lookups_fail_from`-th on fail.
    """

    def __init__(self):
        self.payments = {}
        self.confirm_with = "succeed"
        self.cancel_with = "cancel"
        self.cancelled = []
        self.lookups = 0
        self.lookups_fail_from = None

    def create_payment_intent_for_checkout(self, *args, **kwargs):
        payment_id = f"pi_{uuid.uuid4().hex}"
        self.payments[payment_id] = "requires_payment_method"
        return {
            "success": True,
            "provider_intent_id": payment_id,
            "status": "requires_payment_method",
        }

    def confirm_payment_intent(self, intent_id, confirmation_data=None):
        if self.confirm_with == "decline":
            # The payment stays open for another card, as at Stripe.
            self.payments[intent_id] = "requires_payment_method"
            return {
                "success": False,
                "error": {"code": "card_declined", "message": "Your card was declined."},
            }
        if self.confirm_with == "3ds":
            self.payments[intent_id] = "requires_action"
            return {"success": False, "requires_action": True, "status": "requires_action"}
        if self.confirm_with == "process":
            self.payments[intent_id] = "processing"
            return {"success": True, "status": "processing"}
        self.payments[intent_id] = "succeeded"
        return {"success": True, "status": "succeeded"}

    def retrieve_payment_intent(self, intent_id):
        self.lookups += 1
        if self.lookups_fail_from is not None and self.lookups >= self.lookups_fail_from:
            return {"success": False, "error": "The provider did not answer."}
        return {"success": True, "status": self.payments[intent_id]}

    def cancel_payment_intent(self, intent_id):
        self.cancelled.append(intent_id)
        if self.cancel_with == "raise":
            raise ConnectionError("The provider did not answer.")
        if self.cancel_with == "refuse":
            return {"success": False, "message": "This payment can't be canceled."}
        self.payments[intent_id] = "canceled"
        return {"success": True}

    def get_supported_currencies(self):
        return ["USD"]


@pytest.fixture
def gateway():
    fake = FakeGateway()
    with (
        mock.patch(REGISTRY, return_value=mock.MagicMock()),
        mock.patch(GET_PROVIDER, return_value=fake),
    ):
        yield fake


@pytest.fixture(autouse=True)
def _fresh_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def shop(site_settings, warehouse):
    """Signed assistants only; each new one may buy digital goods; a $15 daily cap by default."""
    s = AgenticSettings.get_settings()
    s.is_enabled = True
    s.allow_unverified_checkout = False
    s.default_allow_digital_goods = True
    s.default_daily_spend_cap = Money("15.00", "USD")
    s.save()
    return s


@pytest.fixture
def stripe_like(shop):
    """A gateway that takes the money when the card is entered (cancel needed to close)."""
    return PaymentProviderAccountFactory()


@pytest.fixture
def paypal_like(shop):
    """A gateway that takes the money only when the store confirms the payment."""
    return PaymentProviderAccountFactory(component=ComponentRegistryFactory(paypal=True))


def _ebook(price="9.99"):
    return ProductFactory(status="published", digital=True, price=Decimal(price))


def _open(client, signer, product):
    resp = signer.post(client, CREATE, {"line_items": [{"product_id": product.id}], "buyer": BUYER})
    assert resp.status_code == 201, resp.content
    return resp.json()["id"]


def _pay(client, signer, checkout_id):
    return signer.post(client, f"{CREATE}{checkout_id}/complete/", {"payment": CARD})


def _buy(client, signer, product):
    return _pay(client, signer, _open(client, signer, product))


def _order_of(checkout_id):
    return Order.objects.get(channel="agent", metadata__ucp_checkout_id=checkout_id)


def _error(resp):
    return resp.json().get("error")


def _declined(client, signer, gateway, product):
    """Open a checkout and have its card declined; returns the checkout id."""
    checkout_id = _open(client, signer, product)
    gateway.confirm_with = "decline"
    resp = _pay(client, signer, checkout_id)
    gateway.confirm_with = "succeed"
    assert resp.status_code == 402, resp.content
    assert _error(resp) == "payment_failed"
    return checkout_id


# --------------------------------------------------------------------------- #
# The provider closes the declined payment
# --------------------------------------------------------------------------- #


class TestDeclineClosedAtTheProvider:
    def test_declined_payment_is_closed_and_its_order_cancelled(self, client, gateway, stripe_like):
        signer = AgentSigner()

        checkout_id = _declined(client, signer, gateway, _ebook())

        order = _order_of(checkout_id)
        (intent,) = order.payment_intents.all()
        assert gateway.cancelled == [intent.provider_intent_id]
        assert gateway.payments[intent.provider_intent_id] == "canceled"
        assert intent.status == "canceled"
        assert order.status == "cancelled"

    def test_declined_payment_closed_at_the_provider_frees_the_daily_cap(
        self, client, gateway, stripe_like
    ):
        signer = AgentSigner()
        _declined(client, signer, gateway, _ebook())

        resp = _buy(client, signer, _ebook())

        assert resp.status_code == 200, resp.content
        assert resp.json()["status"] == "completed"

    def test_checkout_whose_card_was_declined_is_paid_with_another_one(
        self, client, gateway, stripe_like
    ):
        signer = AgentSigner()
        checkout_id = _declined(client, signer, gateway, _ebook())

        resp = _pay(client, signer, checkout_id)

        assert resp.status_code == 200, resp.content
        orders = Order.objects.filter(channel="agent", metadata__ucp_checkout_id=checkout_id)
        assert orders.count() == 2
        assert orders.filter(status="cancelled").count() == 1
        assert orders.filter(payment_status="paid").count() == 1
        assert sorted(gateway.payments.values()) == ["canceled", "succeeded"]

    def test_declines_from_many_keys_cannot_fill_the_cap_for_all_assistants(
        self, client, gateway, stripe_like, shop
    ):
        shop.default_daily_spend_cap = None
        shop.store_daily_spend_cap = Money("20.00", "USD")
        shop.save()
        for _ in range(3):  # each a fresh key, each order alone near the cap
            _declined(client, AgentSigner(), gateway, _ebook("15.00"))

        resp = _buy(client, AgentSigner(), _ebook("15.00"))

        assert resp.status_code == 200, resp.content
        assert resp.json()["status"] == "completed"
        assert Order.objects.filter(channel="agent", status="cancelled").count() == 3


# --------------------------------------------------------------------------- #
# The declined payment can't be shown closed
# --------------------------------------------------------------------------- #


class TestDeclineNotClosed:
    @pytest.mark.parametrize("cancel_with", ["refuse", "raise"])
    def test_decline_the_provider_does_not_close_keeps_counting(
        self, client, gateway, stripe_like, cancel_with
    ):
        signer = AgentSigner()
        gateway.cancel_with = cancel_with

        checkout_id = _declined(client, signer, gateway, _ebook())

        order = _order_of(checkout_id)
        (intent,) = order.payment_intents.all()
        assert gateway.cancelled == [intent.provider_intent_id]
        assert gateway.payments[intent.provider_intent_id] == "requires_payment_method"
        assert order.status != "cancelled"
        again = _buy(client, signer, _ebook())
        assert again.status_code == 403, again.content
        assert _error(again) == "daily_limit_exceeded"

    def test_decline_whose_status_lookup_fails_is_not_taken_for_closed(
        self, client, gateway, stripe_like
    ):
        # The decline is recorded; the lookup made while closing gets no answer.
        signer = AgentSigner()
        gateway.lookups_fail_from = 2

        checkout_id = _declined(client, signer, gateway, _ebook())

        assert gateway.cancelled == []
        assert _order_of(checkout_id).status != "cancelled"
        assert _error(_buy(client, signer, _ebook())) == "daily_limit_exceeded"

    def test_refusal_the_provider_cannot_explain_is_not_taken_for_a_decline(
        self, client, gateway, stripe_like
    ):
        # No lookup works: the refusal may be a payment that went through.
        signer = AgentSigner()
        gateway.lookups_fail_from = 1

        checkout_id = _declined(client, signer, gateway, _ebook())

        assert gateway.cancelled == []
        (intent,) = _order_of(checkout_id).payment_intents.all()
        assert intent.status != "failed"
        assert _error(_buy(client, signer, _ebook())) == "daily_limit_exceeded"

    @pytest.mark.parametrize("cancel_with", ["refuse", "raise"])
    def test_decline_at_a_provider_that_charges_only_on_confirmation_is_closed_without_it(
        self, client, gateway, paypal_like, cancel_with
    ):
        # The store never confirms a payment again, so it can't be taken.
        signer = AgentSigner()
        gateway.cancel_with = cancel_with

        checkout_id = _declined(client, signer, gateway, _ebook())

        assert _order_of(checkout_id).status == "cancelled"
        resp = _buy(client, signer, _ebook())
        assert resp.status_code == 200, resp.content


# --------------------------------------------------------------------------- #
# Payments still under way
# --------------------------------------------------------------------------- #


class TestPaymentStillUnderWay:
    @pytest.mark.parametrize(
        "confirm_with,state", [("3ds", "requires_action"), ("process", "processing")]
    )
    def test_payment_under_way_is_not_closed_and_keeps_counting(
        self, client, gateway, stripe_like, confirm_with, state
    ):
        signer = AgentSigner()
        checkout_id = _open(client, signer, _ebook())
        gateway.confirm_with = confirm_with

        resp = _pay(client, signer, checkout_id)

        assert resp.status_code == 200, resp.content
        assert resp.json()["payment"]["status"] == "requires_action"
        (intent,) = _order_of(checkout_id).payment_intents.all()
        assert intent.status == state
        assert gateway.cancelled == []
        gateway.confirm_with = "succeed"
        again = _buy(client, signer, _ebook())
        assert again.status_code == 403, again.content
        assert _error(again) == "daily_limit_exceeded"

    @pytest.mark.parametrize("confirm_with", ["3ds", "process"])
    def test_payment_under_way_fills_the_cap_for_all_assistants(
        self, client, gateway, stripe_like, shop, confirm_with
    ):
        shop.default_daily_spend_cap = None
        shop.store_daily_spend_cap = Money("15.00", "USD")
        shop.save()
        gateway.confirm_with = confirm_with
        signer = AgentSigner()
        first = _open(client, signer, _ebook())
        assert _pay(client, signer, first).status_code == 200
        gateway.confirm_with = "succeed"

        resp = _buy(client, AgentSigner(), _ebook())

        assert resp.status_code == 403, resp.content
        assert _error(resp) == "store_daily_limit_exceeded"
