"""
An assistant's own limits apply from its first signed request.

Regression for the report against 1.9.1: an assistant's policy was stored and
editable but never read. These cover what happens before any money moves:

- a new assistant starts from the store's default limits;
- each assistant is held to its own requests per minute, whatever its IP,
  verified or not;
- a capped assistant can't open a checkout holding digital products unless
  its policy allows them.

Completion-time caps are covered in
tests/integration/test_agentic_spending_limits.py.
"""

from decimal import Decimal

import pytest
from django.core.cache import cache
from djmoney.money import Money

from agentic.models import AgenticSettings, AgentIdentity, AgentPolicy
from agentic.tests.signing import AgentSigner
from cart.models import Cart
from catalog.models import BundleItem
from tests.factories import ProductFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

CREATE = "/api/agentic/ucp/checkout-sessions/"
PRODUCTS = "/api/agentic/ucp/products/"


@pytest.fixture(autouse=True)
def _fresh_cache():
    # Rate-limit counters, replay memory and DRF throttles live in the cache.
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def store(site_settings):
    s = AgenticSettings.get_settings()
    s.is_enabled = True
    s.allow_unverified_checkout = False
    s.save()
    return s


@pytest.fixture
def signer():
    return AgentSigner()


def _known_agent(signer, *, trust=AgentIdentity.TRUST_CAPPED, **policy):
    """An assistant the store has already seen, with its own policy."""
    agent = AgentIdentity.objects.create(
        directory="agent.example.com",
        key_thumbprint=signer.kid,
        algorithm=signer.alg,
        public_jwk=signer.jwk,
        trust_state=trust,
    )
    AgentPolicy.objects.create(agent=agent, **policy)
    return agent


def _policy_of(signer):
    return AgentPolicy.objects.get(agent__key_thumbprint=signer.kid)


def _limits_of(signer):
    """The limits the assistant's checkout is held to now."""
    from agentic.services.checkout_service import _limits_for

    return _limits_for(AgentIdentity.objects.get(key_thumbprint=signer.kid))


def _agent_carts():
    return Cart.objects.filter(session_key__startswith="agentic:").count()


def _published(**kw):
    kw.setdefault("status", "published")
    return ProductFactory(**kw)


# --------------------------------------------------------------------------- #
# Store defaults for new assistants
# --------------------------------------------------------------------------- #


class TestNewAssistantDefaults:
    def test_new_assistant_starts_with_the_store_default_limits(self, client, signer, store):
        store.default_max_order_amount = Money("10.00", "USD")
        store.default_daily_spend_cap = Money("25.00", "USD")
        store.default_allow_digital_goods = True
        store.save()

        resp = signer.get(client, PRODUCTS)

        assert resp.status_code == 200, resp.content
        policy = _policy_of(signer)
        assert policy.agent.trust_state == AgentIdentity.TRUST_CAPPED
        # Its own caps stay blank: the store's defaults apply to it.
        assert policy.max_order_amount is None
        assert policy.daily_spend_cap is None
        assert policy.allow_digital_goods is True
        limits = _limits_of(signer)
        assert limits.max_order == Money("10.00", "USD")
        assert limits.daily_cap == Money("25.00", "USD")

    def test_blank_store_defaults_give_a_new_assistant_no_caps(self, client, signer, store):
        store.default_max_order_amount = None
        store.default_daily_spend_cap = None
        store.default_allow_digital_goods = False
        store.save()

        resp = signer.get(client, PRODUCTS)

        assert resp.status_code == 200, resp.content
        policy = _policy_of(signer)
        assert policy.max_order_amount is None
        assert policy.daily_spend_cap is None
        assert policy.allow_digital_goods is False

    def test_store_default_currency_is_kept_on_the_new_assistant_cap(self, client, signer, store):
        store.default_max_order_amount = Money("40.00", "EUR")
        store.save()

        signer.get(client, PRODUCTS)

        assert _limits_of(signer).max_order == Money("40.00", "EUR")

    def test_changing_store_default_caps_later_reaches_a_known_assistant(
        self, client, signer, store
    ):
        # Caps are read from the store defaults at checkout, so an assistant seen
        # before they were set (or changed) is held to them as they are now. The
        # digital-goods default is copied once, when the assistant is first seen.
        store.default_max_order_amount = Money("10.00", "USD")
        store.save()
        assert signer.get(client, PRODUCTS).status_code == 200

        store.default_max_order_amount = Money("500.00", "USD")
        store.default_allow_digital_goods = True
        store.save()
        assert signer.get(client, PRODUCTS).status_code == 200

        assert _limits_of(signer).max_order == Money("500.00", "USD")
        assert _policy_of(signer).allow_digital_goods is False

    def test_new_assistant_on_store_defaults_is_refused_digital_goods_at_its_first_checkout(
        self, client, signer, store
    ):
        # Its first signed request ever is a checkout: the policy it is
        # created with already applies to it.
        store.default_allow_digital_goods = False
        store.save()
        ebook = _published(digital=True, price=Decimal("100.00"))

        resp = signer.post(client, CREATE, {"line_items": [{"product_id": ebook.id}]})

        assert resp.status_code == 403, resp.content
        assert resp.json()["error"] == "digital_goods_not_allowed"
        assert AgentIdentity.objects.filter(key_thumbprint=signer.kid).exists()
        assert _agent_carts() == 0


# --------------------------------------------------------------------------- #
# Requests per minute, per assistant
# --------------------------------------------------------------------------- #


class TestAssistantRateLimit:
    def test_assistant_over_its_requests_per_minute_is_refused_whatever_its_ip(
        self, client, signer, store
    ):
        _known_agent(signer, rate_limit_per_minute=2)

        codes = [
            signer.get(client, PRODUCTS, REMOTE_ADDR=f"203.0.113.{n}").status_code
            for n in (1, 2, 3)
        ]

        assert codes == [200, 200, 429]

    def test_rate_limited_request_says_why(self, client, signer, store):
        _known_agent(signer, rate_limit_per_minute=1)
        signer.get(client, PRODUCTS)

        resp = signer.get(client, PRODUCTS)

        assert resp.status_code == 429
        assert resp.json() == {"error": "rate_limited", "message": "assistant rate limit exceeded"}

    def test_verified_assistant_is_rate_limited_too(self, client, signer, store):
        _known_agent(signer, trust=AgentIdentity.TRUST_VERIFIED, rate_limit_per_minute=1)

        codes = [signer.get(client, PRODUCTS).status_code for _ in range(2)]

        assert codes == [200, 429]

    def test_assistant_rate_limit_applies_to_checkout(self, client, signer, store):
        _known_agent(signer, rate_limit_per_minute=1)
        mug = _published(price=Decimal("12.00"))
        line = {"line_items": [{"product_id": mug.id}]}

        first = signer.post(client, CREATE, line)
        second = signer.post(client, CREATE, line)

        assert first.status_code == 201, first.content
        assert second.status_code == 429
        assert _agent_carts() == 1

    def test_one_assistant_at_its_limit_does_not_hold_back_another(self, client, signer, store):
        other = AgentSigner()
        _known_agent(signer, rate_limit_per_minute=1)
        assert signer.get(client, PRODUCTS).status_code == 200
        assert signer.get(client, PRODUCTS).status_code == 429

        assert other.get(client, PRODUCTS).status_code == 200

    def test_rate_limit_of_zero_refuses_every_request(self, client, signer, store):
        _known_agent(signer, rate_limit_per_minute=0)

        assert signer.get(client, PRODUCTS).status_code == 429


# --------------------------------------------------------------------------- #
# Digital goods when a checkout is opened
# --------------------------------------------------------------------------- #


def _mixed_bundle():
    """A bundle holding one digital and one non-digital product."""
    bundle = _published(product_type="bundle", price=Decimal("30.00"), requires_shipping=False)
    ebook = _published(digital=True, price=Decimal("10.00"))
    voucher = _published(price=Decimal("20.00"), requires_shipping=False)
    BundleItem.objects.create(bundle=bundle, component_product=ebook, quantity=1)
    BundleItem.objects.create(bundle=bundle, component_product=voucher, quantity=1)
    bundle.save()
    bundle.refresh_from_db()
    return bundle


class TestDigitalGoodsAtCreate:
    def test_capped_assistant_cannot_open_a_checkout_for_a_digital_product(
        self, client, signer, store
    ):
        _known_agent(signer, allow_digital_goods=False)
        ebook = _published(digital=True, price=Decimal("100.00"))

        resp = signer.post(client, CREATE, {"line_items": [{"product_id": ebook.id}]})

        assert resp.status_code == 403, resp.content
        assert resp.json()["error"] == "digital_goods_not_allowed"
        assert _agent_carts() == 0  # refused before anything was put in a cart

    def test_capped_assistant_cannot_open_a_checkout_for_a_gift_card(self, client, signer, store):
        _known_agent(signer, allow_digital_goods=False)
        card = _published(product_type="gift_card", price=Decimal("50.00"))

        resp = signer.post(client, CREATE, {"line_items": [{"product_id": card.id}]})

        assert resp.status_code == 403, resp.content
        assert resp.json()["error"] == "digital_goods_not_allowed"

    def test_capped_assistant_cannot_slip_a_digital_product_in_beside_a_physical_one(
        self, client, signer, store
    ):
        _known_agent(signer, allow_digital_goods=False)
        mug = _published(price=Decimal("12.00"))
        ebook = _published(digital=True, price=Decimal("100.00"))

        resp = signer.post(
            client,
            CREATE,
            {"line_items": [{"product_id": mug.id}, {"product_id": ebook.id, "quantity": 3}]},
        )

        assert resp.status_code == 403, resp.content
        assert resp.json()["error"] == "digital_goods_not_allowed"
        assert _agent_carts() == 0

    def test_capped_assistant_cannot_open_a_checkout_for_a_bundle_holding_a_digital_product(
        self, client, signer, store
    ):
        _known_agent(signer, allow_digital_goods=False)
        bundle = _mixed_bundle()
        assert bundle.is_digital is False  # only its part is digital

        resp = signer.post(client, CREATE, {"line_items": [{"product_id": bundle.id}]})

        assert resp.status_code == 403, resp.content
        assert resp.json()["error"] == "digital_goods_not_allowed"
        assert _agent_carts() == 0

    def test_capped_assistant_allowed_digital_goods_can_open_a_checkout_for_them(
        self, client, signer, store
    ):
        _known_agent(signer, allow_digital_goods=True)
        ebook = _published(digital=True, price=Decimal("100.00"))
        bundle = _mixed_bundle()

        resp = signer.post(
            client,
            CREATE,
            {"line_items": [{"product_id": ebook.id}, {"product_id": bundle.id}]},
        )

        assert resp.status_code == 201, resp.content

    def test_verified_assistant_can_open_a_checkout_for_a_digital_product(
        self, client, signer, store
    ):
        _known_agent(signer, trust=AgentIdentity.TRUST_VERIFIED, allow_digital_goods=False)
        ebook = _published(digital=True, price=Decimal("100.00"))

        resp = signer.post(client, CREATE, {"line_items": [{"product_id": ebook.id}]})

        assert resp.status_code == 201, resp.content

    def test_capped_assistant_without_digital_goods_can_still_buy_physical_products(
        self, client, signer, store
    ):
        _known_agent(signer, allow_digital_goods=False)
        mug = _published(price=Decimal("12.00"))

        resp = signer.post(client, CREATE, {"line_items": [{"product_id": mug.id}]})

        assert resp.status_code == 201, resp.content
        assert _agent_carts() == 1
