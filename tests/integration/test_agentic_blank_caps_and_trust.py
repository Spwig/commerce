"""
An assistant's blank caps follow the store's defaults; its trust can change and change back.

Follow-up to test_agentic_default_limits.py:

- A blank max order value or daily cap on an assistant is the store's default
  as it is at checkout: raised, lowered or cleared later, the assistant
  follows, until the merchant gives it a cap of its own (and again once that
  is cleared).
- Verify, block, unblock, verify again, done through the admin's own actions:
  verifying lifts the limits without erasing them, a blocked assistant can't
  buy or be verified, and an unblocked one is held to its limits again.
"""

import uuid
from decimal import Decimal
from unittest import mock

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from djmoney.money import Money

from agentic.models import AgentEvent, AgenticSettings, AgentIdentity, AgentPolicy
from agentic.services import agent_registry_service as ars
from agentic.services import checkout_service as acs
from agentic.tests.signing import AgentSigner
from orders.models import Order
from tests.factories import PaymentProviderAccountFactory, ProductFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

REGISTRY = "payment_providers.services.payment_orchestration_service.ProviderRegistry.get_provider"
GET_PROVIDER = "payment_providers.models.PaymentProviderAccount.get_provider_instance"
CREATE = "/api/agentic/ucp/checkout-sessions/"
IDENTITIES = "/en/admin/agentic/agentidentity/"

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


@pytest.fixture(autouse=True)
def _fresh_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def shop(site_settings, warehouse):
    s = AgenticSettings.get_settings()
    s.is_enabled = True
    s.allow_unverified_checkout = False
    s.default_allow_digital_goods = True
    s.save()
    PaymentProviderAccountFactory()
    return s


def _store(**fields):
    s = AgenticSettings.get_settings()
    for name, value in fields.items():
        setattr(s, name, value)
    s.save()


def _ebook(price):
    return ProductFactory(status="published", digital=True, price=Decimal(price))


def _seen(kid="kid-blank"):
    """An assistant seen once: its policy as sign-in makes it (caps blank)."""
    agent = AgentIdentity.objects.create(
        directory="agent.example.com",
        key_thumbprint=kid,
        algorithm="ed25519",
        public_jwk={"kty": "OKP", "crv": "Ed25519", "x": "x"},
    )
    policy = AgentPolicy.for_agent(agent)
    assert (policy.max_order_amount, policy.daily_spend_cap) == (None, None)
    return agent


def _ready(agent, price):
    cid = acs.create_checkout_session(agent=agent, line_items=[{"product_id": _ebook(price).id}])
    acs.update_checkout_session(cid, agent, buyer=BUYER)
    return cid


def _outcome(cid, agent):
    """ "completed", or the refusal code."""
    try:
        return acs.complete_checkout_session(cid, agent, payment=CARD)["status"]
    except acs.CheckoutError as exc:
        return exc.code


def _buy(agent, price):
    return _outcome(_ready(agent, price), agent)


# --------------------------------------------------------------------------- #
# Blank caps follow the store default
# --------------------------------------------------------------------------- #


class TestBlankCapsFollowTheStoreDefault:
    def test_blank_max_order_value_follows_a_store_default_raised_later(self, shop):
        agent = _seen()
        _store(default_max_order_amount=Money("10.00", "USD"))
        cid = _ready(agent, "25.00")
        assert _outcome(cid, agent) == "order_limit_exceeded"

        _store(default_max_order_amount=Money("30.00", "USD"))

        assert _outcome(cid, agent) == acs.STATUS_COMPLETED

    def test_blank_max_order_value_follows_a_store_default_lowered_later(self, shop):
        agent = _seen()
        _store(default_max_order_amount=Money("50.00", "USD"))
        assert _buy(agent, "25.00") == acs.STATUS_COMPLETED

        _store(default_max_order_amount=Money("10.00", "USD"))

        assert _buy(agent, "25.00") == "order_limit_exceeded"

    def test_blank_max_order_value_has_no_cap_once_the_store_default_is_cleared(self, shop):
        agent = _seen()
        _store(default_max_order_amount=Money("10.00", "USD"))
        assert _buy(agent, "25.00") == "order_limit_exceeded"

        _store(default_max_order_amount=None)

        assert _buy(agent, "25.00") == acs.STATUS_COMPLETED

    def test_store_default_changed_after_a_checkout_was_opened_applies_when_it_is_paid(self, shop):
        agent = _seen()
        cid = _ready(agent, "25.00")  # no default yet

        _store(default_max_order_amount=Money("10.00", "USD"))

        assert _outcome(cid, agent) == "order_limit_exceeded"

    def test_blank_daily_cap_follows_the_store_default_with_todays_orders_counted(self, shop):
        agent = _seen()
        _store(default_daily_spend_cap=Money("100.00", "USD"))
        assert _buy(agent, "25.00") == acs.STATUS_COMPLETED
        assert _buy(agent, "25.00") == acs.STATUS_COMPLETED

        _store(default_daily_spend_cap=Money("60.00", "USD"))
        assert _buy(agent, "25.00") == "daily_limit_exceeded"

        _store(default_daily_spend_cap=Money("80.00", "USD"))
        assert _buy(agent, "25.00") == acs.STATUS_COMPLETED

    def test_clearing_an_assistants_own_cap_puts_it_back_on_the_store_default(self, shop):
        agent = _seen()
        _store(default_max_order_amount=Money("10.00", "USD"))
        ars.change_agent_policy(agent, changes={"max_order_amount": Money("100.00", "USD")})
        assert _buy(agent, "25.00") == acs.STATUS_COMPLETED

        ars.change_agent_policy(agent, changes={"max_order_amount": None})

        assert _buy(agent, "25.00") == "order_limit_exceeded"

    def test_assistants_own_cap_holds_even_below_the_store_default(self, shop):
        agent = _seen()
        _store(default_max_order_amount=Money("100.00", "USD"))
        ars.change_agent_policy(agent, changes={"max_order_amount": Money("10.00", "USD")})

        assert _buy(agent, "25.00") == "order_limit_exceeded"

    def test_store_default_in_another_currency_refuses_only_assistants_that_follow_it(self, shop):
        following, own = _seen("kid-following"), _seen("kid-own")
        ars.change_agent_policy(own, changes={"max_order_amount": Money("100.00", "USD")})
        _store(default_max_order_amount=Money("100.00", "EUR"))

        assert _buy(following, "25.00") == "limit_currency_mismatch"
        assert _buy(own, "25.00") == acs.STATUS_COMPLETED

    def test_verified_assistant_is_not_held_to_the_store_defaults(self, shop):
        agent = _seen()
        _store(
            default_max_order_amount=Money("1.00", "USD"),
            default_daily_spend_cap=Money("1.00", "USD"),
        )
        ars.verify_agent_identity(agent)

        assert _buy(agent, "25.00") == acs.STATUS_COMPLETED

    def test_assistant_first_seen_before_any_default_is_held_to_one_set_later(self, client, shop):
        signer = AgentSigner()
        assert signer.get(client, "/api/agentic/ucp/products/").status_code == 200
        policy = AgentPolicy.objects.get(agent__key_thumbprint=signer.kid)
        assert (policy.max_order_amount, policy.daily_spend_cap) == (None, None)

        _store(default_max_order_amount=Money("10.00", "USD"))
        opened = signer.post(
            client, CREATE, {"line_items": [{"product_id": _ebook("25.00").id}], "buyer": BUYER}
        )
        assert opened.status_code == 201, opened.content
        paid = signer.post(client, f"{CREATE}{opened.json()['id']}/complete/", {"payment": CARD})

        assert paid.status_code == 403, paid.content
        assert paid.json()["error"] == "order_limit_exceeded"
        policy.refresh_from_db()
        assert policy.max_order_amount is None  # still following, not a copy


# --------------------------------------------------------------------------- #
# Verify, block, unblock
# --------------------------------------------------------------------------- #


@pytest.fixture
def merchant():
    from django.test import Client

    staff = Client()
    staff.force_login(
        get_user_model().objects.create_superuser(
            username="trust_admin", email="trust_admin@test.spwig.com", password="pw-12345!"
        )
    )
    return staff


def _act(merchant, action, agent):
    """Run one of the assistant list's actions on one assistant, as the merchant does."""
    resp = merchant.post(IDENTITIES, {"action": action, "_selected_action": [agent.pk]})
    assert resp.status_code == 302, resp.content
    agent.refresh_from_db()
    return agent.trust_state


def _signed_buy(client, signer, price):
    """Open and pay a checkout over signed HTTP; returns (status code, outcome)."""
    opened = signer.post(
        client, CREATE, {"line_items": [{"product_id": _ebook(price).id}], "buyer": BUYER}
    )
    if opened.status_code != 201:
        body = opened.json()
        return opened.status_code, body.get("message") or body.get("error")
    paid = signer.post(client, f"{CREATE}{opened.json()['id']}/complete/", {"payment": CARD})
    body = paid.json()
    return paid.status_code, body.get("error") or body["status"]


class TestTrustChanges:
    def test_verify_block_unblock_verify(self, client, merchant, shop):
        signer = AgentSigner()
        assert signer.get(client, "/api/agentic/ucp/products/").status_code == 200
        agent = AgentIdentity.objects.get(key_thumbprint=signer.kid)
        ars.change_agent_policy(agent, changes={"max_order_amount": Money("10.00", "USD")})

        assert _signed_buy(client, signer, "25.00") == (403, "order_limit_exceeded")

        assert _act(merchant, "verify_agents", agent) == AgentIdentity.TRUST_VERIFIED
        assert _signed_buy(client, signer, "25.00") == (200, acs.STATUS_COMPLETED)

        assert _act(merchant, "block_agents", agent) == AgentIdentity.TRUST_BLOCKED
        assert _signed_buy(client, signer, "5.00") == (401, "agent is blocked")
        # A blocked assistant isn't verified until it is unblocked.
        assert _act(merchant, "verify_agents", agent) == AgentIdentity.TRUST_BLOCKED

        assert _act(merchant, "unblock_agents", agent) == AgentIdentity.TRUST_CAPPED
        assert _signed_buy(client, signer, "25.00") == (403, "order_limit_exceeded")
        assert _signed_buy(client, signer, "9.00") == (200, acs.STATUS_COMPLETED)

        assert _act(merchant, "verify_agents", agent) == AgentIdentity.TRUST_VERIFIED
        assert _signed_buy(client, signer, "25.00") == (200, acs.STATUS_COMPLETED)

        assert AgentPolicy.objects.get(agent=agent).max_order_amount == Money("10.00", "USD")
        trust_events = list(
            AgentEvent.objects.filter(
                agent=agent,
                event_type__in=[
                    AgentEvent.EVENT_AGENT_VERIFIED,
                    AgentEvent.EVENT_AGENT_BLOCKED,
                    AgentEvent.EVENT_AGENT_UNBLOCKED,
                ],
            )
            .order_by("chain_index")
            .values_list("event_type", flat=True)
        )
        assert trust_events == [
            AgentEvent.EVENT_AGENT_VERIFIED,
            AgentEvent.EVENT_AGENT_BLOCKED,
            AgentEvent.EVENT_AGENT_UNBLOCKED,
            AgentEvent.EVENT_AGENT_VERIFIED,
        ]
        assert AgentEvent.verify_chain() is True

    def test_assistant_blocked_after_opening_a_checkout_cannot_pay_for_it(
        self, client, merchant, shop
    ):
        signer = AgentSigner()
        opened = signer.post(
            client, CREATE, {"line_items": [{"product_id": _ebook("5.00").id}], "buyer": BUYER}
        )
        assert opened.status_code == 201, opened.content
        _act(merchant, "block_agents", AgentIdentity.objects.get(key_thumbprint=signer.kid))

        paid = signer.post(client, f"{CREATE}{opened.json()['id']}/complete/", {"payment": CARD})

        assert paid.status_code == 401
        assert not Order.objects.filter(channel="agent").exists()

    def test_unblocked_assistant_with_blank_caps_is_held_to_the_store_defaults(
        self, client, merchant, shop
    ):
        signer = AgentSigner()
        signer.get(client, "/api/agentic/ucp/products/")
        agent = AgentIdentity.objects.get(key_thumbprint=signer.kid)
        _store(default_max_order_amount=Money("10.00", "USD"))
        _act(merchant, "verify_agents", agent)
        assert _signed_buy(client, signer, "25.00") == (200, acs.STATUS_COMPLETED)

        _act(merchant, "block_agents", agent)
        _act(merchant, "unblock_agents", agent)

        assert _signed_buy(client, signer, "25.00") == (403, "order_limit_exceeded")

    def test_orders_placed_while_verified_stay_out_of_the_cap_for_all_assistants(
        self, client, merchant, shop
    ):
        signer = AgentSigner()
        signer.get(client, "/api/agentic/ucp/products/")
        agent = AgentIdentity.objects.get(key_thumbprint=signer.kid)
        _store(store_daily_spend_cap=Money("30.00", "USD"))
        _act(merchant, "verify_agents", agent)
        assert _signed_buy(client, signer, "25.00") == (200, acs.STATUS_COMPLETED)

        _act(merchant, "block_agents", agent)
        _act(merchant, "unblock_agents", agent)

        # Its earlier order was placed while verified, so the store cap has room.
        assert _signed_buy(client, signer, "25.00") == (200, acs.STATUS_COMPLETED)
        assert _signed_buy(client, AgentSigner(), "25.00") == (403, "store_daily_limit_exceeded")
