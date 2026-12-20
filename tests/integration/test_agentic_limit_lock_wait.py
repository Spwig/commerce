"""
AI shopping: a completion waits only so long for a spending limit another completion holds.

The completion holding a daily cap's lock may be waiting on its payment
provider. Another completion under the same cap waits at most CAP_LOCK_WAIT,
then is refused with a 409 to retry, rather than hanging.
"""

import threading
import uuid
from decimal import Decimal
from unittest import mock

import pytest
from django.db import connection, transaction
from djmoney.money import Money

from agentic.models import AgenticSettings, AgentIdentity, AgentPolicy
from agentic.services import checkout_service as acs
from tests.factories import PaymentProviderAccountFactory, ProductFactory

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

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
        mock.patch.object(acs, "CAP_LOCK_WAIT", "1s"),
    ):
        yield stub


@pytest.fixture
def shop(site_settings, warehouse):
    s = AgenticSettings.get_settings()
    s.is_enabled = True
    s.save()
    PaymentProviderAccountFactory()
    return s


def _agent(kid, **policy):
    agent = AgentIdentity.objects.create(
        directory="agent.example.com",
        key_thumbprint=kid,
        algorithm="ed25519",
        public_jwk={"kty": "OKP", "crv": "Ed25519", "x": "x"},
    )
    AgentPolicy.objects.create(agent=agent, allow_digital_goods=True, **policy)
    return agent


def _ready(agent):
    product = ProductFactory(status="published", digital=True, price=Decimal("9.99"))
    cid = acs.create_checkout_session(agent=agent, line_items=[{"product_id": product.id}])
    acs.update_checkout_session(cid, agent, buyer=BUYER)
    return cid


def _held_elsewhere(take_lock):
    """Hold a lock in another connection until the returned event is set."""
    taken, done = threading.Event(), threading.Event()

    def hold():
        try:
            with transaction.atomic():
                take_lock()
                taken.set()
                done.wait(timeout=30)
        finally:
            connection.close()

    thread = threading.Thread(target=hold)
    thread.start()
    assert taken.wait(timeout=30)
    return done, thread


def test_completion_waiting_too_long_for_its_assistants_cap_is_told_to_retry(shop):
    agent = _agent("kid-wait", daily_spend_cap=Money("100.00", "USD"))
    cid = _ready(agent)
    policy_pk = AgentPolicy.objects.get(agent=agent).pk
    done, thread = _held_elsewhere(
        lambda: AgentPolicy.objects.select_for_update().get(pk=policy_pk)
    )
    try:
        with pytest.raises(acs.CheckoutError) as exc:
            acs.complete_checkout_session(cid, agent, payment=CARD)
    finally:
        done.set()
        thread.join(timeout=30)

    assert exc.value.code == "limit_busy"
    assert exc.value.http_status == 409
    # Once the lock is free, the same checkout goes through.
    result = acs.complete_checkout_session(cid, agent, payment=CARD)
    assert result["status"] == acs.STATUS_COMPLETED


def test_completion_waiting_too_long_for_the_cap_for_all_assistants_is_told_to_retry(shop):
    shop.store_daily_spend_cap = Money("100.00", "USD")
    shop.save()
    agent = _agent("kid-wait-store")
    cid = _ready(agent)
    done, thread = _held_elsewhere(acs._lock_store_agent_spend)
    try:
        with pytest.raises(acs.CheckoutError) as exc:
            acs.complete_checkout_session(cid, agent, payment=CARD)
    finally:
        done.set()
        thread.join(timeout=30)

    assert exc.value.code == "limit_busy"


def _lock_timeout():
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_setting('lock_timeout')")
        return cursor.fetchone()[0]


def test_lock_wait_limit_is_put_back_after_the_locks_also_on_an_error():
    with transaction.atomic():
        before = _lock_timeout()
        with acs._bounded_lock_wait():
            assert _lock_timeout() == "1s"
        assert _lock_timeout() == before

        with pytest.raises(ValueError), acs._bounded_lock_wait():
            raise ValueError("not a database error")
        assert _lock_timeout() == before
