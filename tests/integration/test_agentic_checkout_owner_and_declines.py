"""
AI shopping checkouts: who may finish a checkout, and what a declined card costs.

- A checkout opened without a signature can't be finished by a signed
  assistant, and one an assistant opened can't be finished without a
  signature. Either way the order would be checked against one set of limits
  and counted under another, so it would count against neither.
- A declined card leaves its payment open at some providers (a Stripe payment
  waits for another card). The store closes it there; once the provider
  confirms, the order is cancelled and stops counting against the daily caps.
  If the provider can't confirm, or the payment may still go through (a 3DS
  step, a payment being processed), the order keeps counting.

The payment provider is stubbed; declines go through the store's real
confirmation path (PaymentOrchestrationService.handle_payment_failure) and its
real closing of earlier attempts.
"""

import uuid
from decimal import Decimal
from unittest import mock

import pytest
from django.core.cache import cache
from djmoney.money import Money

from agentic.models import AgenticSettings, AgentIdentity, AgentPolicy
from agentic.services import checkout_service as acs
from agentic.tests.signing import AgentSigner
from orders.models import Order
from payment_providers.models import PaymentIntent
from tests.factories import PaymentProviderAccountFactory, ProductFactory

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

ACCEPTED = {"success": True, "status": "succeeded"}
DECLINED = {
    "success": False,
    "error": {"code": "card_declined", "message": "Your card was declined."},
}
# What a provider reports for a payment after its card was declined: open to
# another card, not paid.
AFTER_DECLINE = {"success": True, "status": "requires_payment_method"}


@pytest.fixture(autouse=True)
def provider():
    """The stubbed payment provider; each payment gets its own provider id."""
    stub = mock.MagicMock()
    stub.create_payment_intent_for_checkout.side_effect = lambda *a, **kw: {
        "success": True,
        "provider_intent_id": f"pi_{uuid.uuid4().hex}",
        "status": "requires_payment_method",
    }
    stub.confirm_payment_intent.return_value = ACCEPTED
    stub.retrieve_payment_intent.return_value = AFTER_DECLINE
    stub.cancel_payment_intent.return_value = {"success": True}
    stub.get_supported_currencies.return_value = ["USD", "GBP", "EUR"]
    with (
        mock.patch(REGISTRY, return_value=mock.MagicMock()),
        mock.patch(GET_PROVIDER, return_value=stub),
    ):
        yield stub


@pytest.fixture(autouse=True)
def _fresh_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def shop(site_settings, warehouse):
    """A store that takes agent orders, signed or not, through one gateway."""
    s = AgenticSettings.get_settings()
    s.is_enabled = True
    s.allow_unverified_checkout = True
    s.default_allow_digital_goods = True
    s.save()
    PaymentProviderAccountFactory()
    return s


def _ebook(price="9.99"):
    return ProductFactory(status="published", digital=True, price=Decimal(price))


def _agent(kid="kid-owner", **policy):
    agent = AgentIdentity.objects.create(
        directory="agent.example.com",
        key_thumbprint=kid,
        algorithm="ed25519",
        public_jwk={"kty": "OKP", "crv": "Ed25519", "x": "x"},
    )
    policy.setdefault("allow_digital_goods", True)
    AgentPolicy.objects.create(agent=agent, **policy)
    return agent


def _ready(agent, product=None):
    """A checkout ready to pay; returns (checkout id, its total)."""
    product = product or _ebook()
    cid = acs.create_checkout_session(agent=agent, line_items=[{"product_id": product.id}])
    acs.update_checkout_session(cid, agent, buyer=BUYER)
    return cid, acs.load_session(cid, agent).total_amount


def _complete(cid, agent):
    return acs.complete_checkout_session(cid, agent, payment=CARD)


def _refusal(cid, agent):
    with pytest.raises(acs.CheckoutError) as exc:
        _complete(cid, agent)
    return exc.value


def _set_policy(agent, **fields):
    # A full save: a MoneyField's currency lives in a companion column.
    policy = AgentPolicy.objects.get(agent=agent)
    for name, value in fields.items():
        setattr(policy, name, value)
    policy.save()


# --------------------------------------------------------------------------- #
# Signed and unsigned checkouts stay apart
# --------------------------------------------------------------------------- #


class TestCheckoutOwner:
    def test_signed_assistant_cannot_finish_a_checkout_opened_without_a_signature(self, shop):
        agent = _agent()
        cid, _ = _ready(None)

        refusal = _refusal(cid, agent)

        assert refusal.code == "not_found"
        assert refusal.http_status == 404
        assert not Order.objects.filter(channel="agent").exists()
        assert acs.load_session(cid, agent) is None
        # It is still the unsigned caller's checkout.
        assert acs.load_session(cid, None) is not None

    def test_checkout_opened_by_an_assistant_cannot_be_finished_without_a_signature(self, shop):
        agent = _agent()
        cid, _ = _ready(agent)

        refusal = _refusal(cid, None)

        assert refusal.code == "not_found"
        assert not Order.objects.filter(channel="agent").exists()
        assert acs.load_session(cid, None) is None

    def test_signed_assistant_cannot_change_or_cancel_an_unsigned_checkout(self, shop):
        agent = _agent()
        cid, _ = _ready(None)

        with pytest.raises(acs.CheckoutError) as update:
            acs.update_checkout_session(cid, agent, buyer=BUYER)
        with pytest.raises(acs.CheckoutError) as cancel:
            acs.cancel_checkout_session(cid, agent)

        assert update.value.code == "not_found"
        assert cancel.value.code == "not_found"

    def test_signed_assistant_cannot_see_an_order_placed_without_a_signature(self, shop):
        agent = _agent()
        cid, _ = _ready(None)
        assert _complete(cid, None)["status"] == acs.STATUS_COMPLETED

        assert acs.get_checkout_view(cid, agent) is None
        assert acs.get_checkout_view(cid, None) is not None

    def test_capped_assistant_cannot_get_past_its_daily_cap_by_opening_unsigned(self, client, shop):
        """The reported attack, over HTTP: open unsigned, then complete signed."""
        signer = AgentSigner()
        ebook = _ebook()
        first = signer.post(
            client, CREATE, {"line_items": [{"product_id": ebook.id}], "buyer": BUYER}
        )
        assert first.status_code == 201, first.content
        agent = AgentIdentity.objects.get(key_thumbprint=signer.kid)
        _set_policy(agent, allow_digital_goods=True, daily_spend_cap=Money("10.00", "USD"))
        done = signer.post(client, f"{CREATE}{first.json()['id']}/complete/", {"payment": CARD})
        assert done.status_code == 200, done.content

        opened = client.post(
            CREATE,
            data={"line_items": [{"product_id": ebook.id}], "buyer": BUYER},
            content_type="application/json",
        )
        assert opened.status_code == 201, opened.content
        taken_over = signer.post(
            client, f"{CREATE}{opened.json()['id']}/complete/", {"payment": CARD}
        )

        assert taken_over.status_code == 404, taken_over.content
        paid = Order.objects.filter(channel="agent", payment_status="paid")
        assert paid.count() == 1


# --------------------------------------------------------------------------- #
# Declined and open payments, against the daily caps
# --------------------------------------------------------------------------- #


def _decline(cid, agent, provider):
    provider.confirm_payment_intent.return_value = DECLINED
    refusal = _refusal(cid, agent)
    provider.confirm_payment_intent.return_value = ACCEPTED
    assert refusal.code == "payment_failed"
    assert refusal.http_status == 402
    return Order.objects.get(channel="agent", metadata__ucp_checkout_id=cid)


class TestDeclinedPayments:
    def test_declined_card_is_closed_at_the_provider_and_its_order_cancelled(self, shop, provider):
        agent = _agent()
        cid, _ = _ready(agent)

        order = _decline(cid, agent, provider)

        provider.cancel_payment_intent.assert_called_once()
        order.refresh_from_db()
        assert order.status == "cancelled"
        assert list(order.payment_intents.values_list("status", flat=True)) == ["canceled"]

    def test_declined_card_does_not_use_up_the_assistants_daily_cap(self, shop, provider):
        agent = _agent()
        declined, total = _ready(agent)
        other, _ = _ready(agent)
        _set_policy(agent, daily_spend_cap=total * Decimal("1.5"))

        _decline(declined, agent, provider)

        assert _complete(other, agent)["status"] == acs.STATUS_COMPLETED

    def test_assistant_can_pay_again_for_a_checkout_whose_card_was_declined(self, shop, provider):
        agent = _agent()
        cid, total = _ready(agent)
        _set_policy(agent, daily_spend_cap=total * Decimal("1.5"))

        _decline(cid, agent, provider)

        assert _complete(cid, agent)["status"] == acs.STATUS_COMPLETED
        paid = Order.objects.filter(channel="agent", payment_status="paid")
        assert paid.count() == 1

    def test_checkout_whose_card_was_declined_can_be_cancelled(self, shop, provider):
        agent = _agent()
        cid, _ = _ready(agent)
        _decline(cid, agent, provider)

        assert acs.cancel_checkout_session(cid, agent)["status"] == acs.STATUS_CANCELED

    def test_declined_card_does_not_use_up_the_daily_cap_for_all_assistants(self, shop, provider):
        one, two = _agent("kid-one"), _agent("kid-two")
        declined, total = _ready(one)
        other, _ = _ready(two)
        shop.store_daily_spend_cap = total * Decimal("1.5")
        shop.save()

        _decline(declined, one, provider)

        assert _complete(other, two)["status"] == acs.STATUS_COMPLETED

    def test_declined_card_does_not_use_up_the_shared_cap_for_unsigned_checkouts(
        self, shop, provider
    ):
        declined, total = _ready(None)
        other, _ = _ready(None)
        shop.default_daily_spend_cap = total * Decimal("1.5")
        shop.save()

        _decline(declined, None, provider)

        assert _complete(other, None)["status"] == acs.STATUS_COMPLETED

    def test_declined_card_the_provider_cannot_close_still_uses_up_the_daily_cap(
        self, shop, provider
    ):
        agent = _agent()
        declined, total = _ready(agent)
        other, _ = _ready(agent)
        _set_policy(agent, daily_spend_cap=total * Decimal("1.5"))
        provider.cancel_payment_intent.return_value = {"success": False, "message": "timeout"}

        order = _decline(declined, agent, provider)

        order.refresh_from_db()
        assert order.status != "cancelled"
        assert _refusal(other, agent).code == "daily_limit_exceeded"

    def test_payment_waiting_for_3ds_still_uses_up_the_daily_cap(self, shop, provider):
        agent = _agent()
        waiting, total = _ready(agent)
        next_one, _ = _ready(agent)
        _set_policy(agent, daily_spend_cap=total * Decimal("1.5"))

        provider.confirm_payment_intent.return_value = {
            "success": False,
            "requires_action": True,
            "status": "requires_action",
        }
        body = _complete(waiting, agent)
        assert body["payment"]["status"] == "requires_action"
        assert PaymentIntent.objects.filter(status="requires_action").count() == 1
        provider.cancel_payment_intent.assert_not_called()

        provider.confirm_payment_intent.return_value = ACCEPTED
        assert _refusal(next_one, agent).code == "daily_limit_exceeded"

    def test_payment_still_processing_uses_up_the_daily_cap(self, shop, provider):
        agent = _agent()
        processing, total = _ready(agent)
        next_one, _ = _ready(agent)
        _set_policy(agent, daily_spend_cap=total * Decimal("1.5"))

        provider.confirm_payment_intent.return_value = {"success": True, "status": "processing"}
        body = _complete(processing, agent)
        assert body["payment"]["status"] == "requires_action"
        assert PaymentIntent.objects.filter(status="processing").count() == 1

        provider.confirm_payment_intent.return_value = ACCEPTED
        assert _refusal(next_one, agent).code == "daily_limit_exceeded"

    def test_cancelled_order_with_a_payment_still_under_way_still_counts(self, shop, provider):
        agent = _agent()
        waiting, total = _ready(agent)
        next_one, _ = _ready(agent)
        _set_policy(agent, daily_spend_cap=total * Decimal("1.5"))
        provider.confirm_payment_intent.return_value = {"success": True, "status": "processing"}
        _complete(waiting, agent)
        # Cancelled by hand while its payment is still being processed.
        Order.objects.filter(channel="agent").update(status="cancelled")

        provider.confirm_payment_intent.return_value = ACCEPTED
        assert _refusal(next_one, agent).code == "daily_limit_exceeded"


class TestEarlierAttemptStillCollectable:
    """
    A payment waiting for 3DS, then a change to the checkout: paying again
    cancels the first order, but a provider that can't cancel its payment
    leaves it collectable. It must keep counting against the cap.
    """

    def _waiting_then_changed(self, provider, agent):
        cid, total = _ready(agent)
        provider.confirm_payment_intent.return_value = {
            "success": False,
            "requires_action": True,
            "status": "requires_action",
        }
        assert _complete(cid, agent)["payment"]["status"] == "requires_action"
        # The provider says it is still waiting, and won't cancel it.
        provider.retrieve_payment_intent.return_value = {
            "success": True,
            "status": "requires_action",
        }
        provider.cancel_payment_intent.return_value = {"success": False, "message": "no"}
        provider.confirm_payment_intent.return_value = ACCEPTED
        acs.update_checkout_session(cid, agent, buyer={**BUYER, "email": "other@example.com"})
        return cid, total

    def test_order_left_collectable_counts_when_the_checkout_is_paid_again(self, shop, provider):
        agent = _agent()
        cid, total = self._waiting_then_changed(provider, agent)
        _set_policy(agent, daily_spend_cap=total * Decimal("1.5"))

        assert _refusal(cid, agent).code == "daily_limit_exceeded"
        # Refused before anything was charged: no second order, the first unpaid.
        assert Order.objects.filter(channel="agent").count() == 1
        assert not Order.objects.filter(channel="agent", payment_status="paid").exists()

    def test_checkout_is_paid_again_when_the_cap_leaves_room_for_both(self, shop, provider):
        agent = _agent()
        cid, total = self._waiting_then_changed(provider, agent)
        _set_policy(agent, daily_spend_cap=total * Decimal("2"))

        assert _complete(cid, agent)["status"] == acs.STATUS_COMPLETED
        first = Order.objects.filter(channel="agent", status="cancelled").get()
        assert first.payment_intents.filter(metadata__still_payable=True).exists()
