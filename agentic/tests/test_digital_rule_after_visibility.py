"""
A product an agent can't see is "not available" (404), never "not allowed" (403).

The digital-goods rule is applied only to products an agent may see, so a
hidden or draft digital product can't be told apart from one that doesn't exist.
"""

from decimal import Decimal

import pytest

from agentic.models import AgentIdentity, AgentPolicy
from agentic.services import checkout_service as acs
from tests.factories import ProductFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _agent_without_digital_goods():
    agent = AgentIdentity.objects.create(
        directory="agent.example.com",
        key_thumbprint="kid-visibility",
        algorithm="ed25519",
        public_jwk={"kty": "OKP", "crv": "Ed25519", "x": "x"},
    )
    AgentPolicy.objects.create(agent=agent, allow_digital_goods=False)
    return agent


def _refusal(agent, product):
    with pytest.raises(acs.CheckoutError) as exc:
        acs.create_checkout_session(agent=agent, line_items=[{"product_id": product.id}])
    return exc.value


@pytest.mark.parametrize(
    "hidden",
    [{"agent_visible": False}, {"status": "draft"}],
    ids=["hidden from assistants", "draft"],
)
def test_digital_product_an_agent_cannot_see_is_not_available(site_settings, hidden):
    fields = {"status": "published", "digital": True, "price": Decimal("9.99"), **hidden}
    refusal = _refusal(_agent_without_digital_goods(), ProductFactory(**fields))

    assert refusal.code == "unknown_product"
    assert refusal.http_status == 404


def test_visible_digital_product_is_still_not_allowed(site_settings):
    product = ProductFactory(status="published", digital=True, price=Decimal("9.99"))

    refusal = _refusal(_agent_without_digital_goods(), product)

    assert refusal.code == "digital_goods_not_allowed"
    assert refusal.http_status == 403
