"""
A completion that can't get a spending cap's lock in time is told to retry, and nothing else waits.

Follow-up to test_agentic_limit_lock_wait.py. Another database connection
holds the lock (a cap's policy row, or the store-wide advisory lock) while the
completion runs. CAP_LOCK_WAIT is shortened to one second here.

- The refusal is 409 `limit_busy` (also over HTTP), after the wait and not
  long after it, and leaves no order, no payment and no charge behind.
- A checkout without a signature waits on the same store-wide lock.
- Completions that don't share the held cap don't wait at all.
- The short wait applies to the cap's locks only: placing the order then
  waits as it always has.
"""

import json
import threading
import time
import uuid
from decimal import Decimal
from unittest import mock

import pytest
from django.core.cache import cache
from django.db import connection, transaction
from djmoney.money import Money

from agentic.models import AgenticSettings, AgentIdentity, AgentPolicy
from agentic.services import checkout_service as acs
from orders.models import Order
from payment_providers.models import PaymentIntent
from payment_providers.services.payment_orchestration_service import (
    PaymentOrchestrationService,
)
from tests.factories import PaymentProviderAccountFactory, ProductFactory

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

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


@pytest.fixture(autouse=True)
def provider():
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
        mock.patch.object(acs, "CAP_LOCK_WAIT", "1s"),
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
    s.allow_unverified_checkout = True
    s.default_allow_digital_goods = True
    s.save()
    PaymentProviderAccountFactory()
    return s


def _store(**fields):
    s = AgenticSettings.get_settings()
    for name, value in fields.items():
        setattr(s, name, value)
    s.save()


def _agent(kid, *, trust=AgentIdentity.TRUST_CAPPED, **policy):
    agent = AgentIdentity.objects.create(
        directory="agent.example.com",
        key_thumbprint=kid,
        algorithm="ed25519",
        public_jwk={"kty": "OKP", "crv": "Ed25519", "x": "x"},
        trust_state=trust,
    )
    AgentPolicy.objects.create(agent=agent, allow_digital_goods=True, **policy)
    return agent


def _ready(agent):
    product = ProductFactory(status="published", digital=True, price=Decimal("9.99"))
    cid = acs.create_checkout_session(agent=agent, line_items=[{"product_id": product.id}])
    acs.update_checkout_session(cid, agent, buyer=BUYER)
    return cid


def _complete(cid, agent):
    return acs.complete_checkout_session(cid, agent, payment=CARD)


class _HeldElsewhere:
    """Hold a lock in another database connection for the duration of the block."""

    def __init__(self, take_lock):
        self.take_lock = take_lock
        self.taken, self.done = threading.Event(), threading.Event()

    def _hold(self):
        try:
            with transaction.atomic():
                self.take_lock()
                self.taken.set()
                self.done.wait(timeout=30)
        finally:
            connection.close()

    def __enter__(self):
        self.thread = threading.Thread(target=self._hold)
        self.thread.start()
        assert self.taken.wait(timeout=30)
        return self

    def __exit__(self, *exc):
        self.done.set()
        self.thread.join(timeout=30)


def _policy_row_of(agent):
    pk = AgentPolicy.objects.get(agent=agent).pk
    return lambda: AgentPolicy.objects.select_for_update().get(pk=pk)


def test_busy_refusal_comes_after_the_wait_and_leaves_nothing_behind(shop, provider):
    agent = _agent("kid-busy", daily_spend_cap=Money("100.00", "USD"))
    cid = _ready(agent)

    with _HeldElsewhere(_policy_row_of(agent)):
        started = time.monotonic()
        with pytest.raises(acs.CheckoutError) as exc:
            _complete(cid, agent)
        waited = time.monotonic() - started

    assert exc.value.code == "limit_busy"
    assert exc.value.http_status == 409
    assert 0.9 <= waited < 8, waited
    assert not Order.objects.filter(channel="agent").exists()
    assert not PaymentIntent.objects.exists()
    provider.create_payment_intent_for_checkout.assert_not_called()
    provider.confirm_payment_intent.assert_not_called()


def test_unsigned_checkout_waits_on_the_store_wide_lock_and_is_told_to_retry(shop):
    _store(default_daily_spend_cap=Money("100.00", "USD"))
    cid = _ready(None)

    with _HeldElsewhere(acs._lock_store_agent_spend):
        with pytest.raises(acs.CheckoutError) as exc:
            _complete(cid, None)

    assert exc.value.code == "limit_busy"
    assert _complete(cid, None)["status"] == acs.STATUS_COMPLETED


def test_busy_refusal_over_http_is_a_409_to_retry(client, shop):
    _store(default_daily_spend_cap=Money("100.00", "USD"))
    cid = _ready(None)

    with _HeldElsewhere(acs._lock_store_agent_spend):
        resp = client.post(
            f"{CREATE}{cid}/complete/",
            data=json.dumps({"payment": CARD}),
            content_type="application/json",
        )

    assert resp.status_code == 409, resp.content
    assert resp.json()["error"] == "limit_busy"
    again = client.post(
        f"{CREATE}{cid}/complete/",
        data=json.dumps({"payment": CARD}),
        content_type="application/json",
    )
    assert again.status_code == 200, again.content


def test_verified_assistant_does_not_wait_for_a_held_store_wide_lock(shop):
    _store(store_daily_spend_cap=Money("100.00", "USD"))
    verified = _agent("kid-verified", trust=AgentIdentity.TRUST_VERIFIED)
    cid = _ready(verified)

    with _HeldElsewhere(acs._lock_store_agent_spend):
        started = time.monotonic()
        result = _complete(cid, verified)
        waited = time.monotonic() - started

    assert result["status"] == acs.STATUS_COMPLETED
    assert waited < 0.9, waited


def test_one_assistants_held_cap_does_not_hold_up_another(shop):
    busy = _agent("kid-busy", daily_spend_cap=Money("100.00", "USD"))
    other = _agent("kid-other", daily_spend_cap=Money("100.00", "USD"))
    cid = _ready(other)

    with _HeldElsewhere(_policy_row_of(busy)):
        result = _complete(cid, other)

    assert result["status"] == acs.STATUS_COMPLETED


def test_short_wait_is_for_the_cap_locks_only_not_for_placing_the_order(shop):
    agent = _agent("kid-timeout", daily_spend_cap=Money("100.00", "USD"))
    cid = _ready(agent)
    seen = {}

    def setting():
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_setting('lock_timeout')")
            return cursor.fetchone()[0]

    real_limits, real_place = acs._limits_for, PaymentOrchestrationService.create_payment_intent

    def limits_noting_the_wait(*args, **kwargs):
        seen["cap locks"] = setting()
        return real_limits(*args, **kwargs)

    def place_noting_the_wait(*args, **kwargs):
        seen["placement"] = setting()
        return real_place(*args, **kwargs)

    before = setting()
    with (
        mock.patch.object(acs, "_limits_for", limits_noting_the_wait),
        mock.patch.object(
            PaymentOrchestrationService, "create_payment_intent", place_noting_the_wait
        ),
    ):
        assert _complete(cid, agent)["status"] == acs.STATUS_COMPLETED

    assert seen == {"cap locks": "1s", "placement": before}
