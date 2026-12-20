"""
AI shopping: an assistant's blank caps are the store's default caps, read at checkout.

An assistant first seen before the merchant set the defaults (or before they
existed) is held to them as they are now, and one that was verified and then
blocked and unblocked is held to its limits again.
"""

import uuid
from decimal import Decimal
from unittest import mock

import pytest
from djmoney.money import Money

from agentic.models import AgenticSettings, AgentIdentity, AgentPolicy
from agentic.services import agent_registry_service as ars
from agentic.services import checkout_service as acs
from tests.factories import PaymentProviderAccountFactory, ProductFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

REGISTRY = "payment_providers.services.payment_orchestration_service.ProviderRegistry.get_provider"
GET_PROVIDER = "payment_providers.models.PaymentProviderAccount.get_provider_instance"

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


@pytest.fixture(autouse=True)
def _provider():
    stub = mock.MagicMock()
    stub.create_payment_intent_for_checkout.side_effect = lambda *a, **kw: {
        "success": True,
        "provider_intent_id": f"pi_{uuid.uuid4().hex}",
        "status": "requires_payment_method",
    }
    stub.confirm_payment_intent.return_value = {"success": True, "status": "succeeded"}
    stub.get_supported_currencies.return_value = ["USD"]
    with (
        mock.patch(REGISTRY, return_value=mock.MagicMock()),
        mock.patch(GET_PROVIDER, return_value=stub),
    ):
        yield stub


@pytest.fixture
def shop(site_settings, warehouse):
    s = AgenticSettings.get_settings()
    s.is_enabled = True
    s.save()
    PaymentProviderAccountFactory()
    return s


def _set_store(shop, **fields):
    for name, value in fields.items():
        setattr(shop, name, value)
    shop.save()


def _seen_agent(kid="kid-defaults"):
    """An assistant seen once, with the policy sign-in gives it."""
    agent = AgentIdentity.objects.create(
        directory="agent.example.com",
        key_thumbprint=kid,
        algorithm="ed25519",
        public_jwk={"kty": "OKP", "crv": "Ed25519", "x": "x"},
    )
    policy = AgentPolicy.for_agent(agent)
    policy.allow_digital_goods = True
    policy.save()
    return agent


def _ready(agent, price="25.00"):
    product = ProductFactory(status="published", digital=True, price=Decimal(price))
    cid = acs.create_checkout_session(agent=agent, line_items=[{"product_id": product.id}])
    acs.update_checkout_session(cid, agent, buyer=BUYER)
    return cid


def _refusal(cid, agent):
    with pytest.raises(acs.CheckoutError) as exc:
        acs.complete_checkout_session(cid, agent, payment=CARD)
    return exc.value


def test_assistant_seen_before_the_defaults_were_set_is_held_to_them(shop):
    agent = _seen_agent()
    _set_store(shop, default_max_order_amount=Money("10.00", "USD"))

    assert _refusal(_ready(agent), agent).code == "order_limit_exceeded"


def test_assistants_own_cap_takes_the_place_of_the_store_default(shop):
    agent = _seen_agent()
    _set_store(shop, default_max_order_amount=Money("10.00", "USD"))
    ars.change_agent_policy(agent, changes={"max_order_amount": Money("100.00", "USD")})

    result = acs.complete_checkout_session(_ready(agent), agent, payment=CARD)

    assert result["status"] == acs.STATUS_COMPLETED


def test_store_default_daily_cap_reaches_an_assistant_without_its_own(shop):
    agent = _seen_agent()
    _set_store(shop, default_daily_spend_cap=Money("30.00", "USD"))
    first = acs.complete_checkout_session(_ready(agent), agent, payment=CARD)
    assert first["status"] == acs.STATUS_COMPLETED

    assert _refusal(_ready(agent), agent).code == "daily_limit_exceeded"


def test_limits_apply_again_after_a_verified_assistant_is_blocked_and_unblocked(shop):
    agent = _seen_agent()
    ars.change_agent_policy(agent, changes={"max_order_amount": Money("10.00", "USD")})
    ars.verify_agent_identity(agent)
    assert acs.complete_checkout_session(_ready(agent), agent, payment=CARD)["status"] == (
        acs.STATUS_COMPLETED
    )

    # Block, then unblock (the admin actions): back to capped.
    AgentIdentity.objects.filter(pk=agent.pk).update(trust_state=AgentIdentity.TRUST_BLOCKED)
    AgentIdentity.objects.filter(pk=agent.pk).update(trust_state=AgentIdentity.TRUST_CAPPED)
    agent.refresh_from_db()

    assert _refusal(_ready(agent), agent).code == "order_limit_exceeded"
