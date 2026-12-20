"""
Today's assistant spend, added up in the database, equals the same rules counted in Python.

The daily caps used to load each agent order of the day into Python and add
them up there; they now select and sum them in SQL. Below, the Python loop
they replaced, kept as it was except for the later rule about this checkout's
own orders (see `_counted`), and with "uses allowance" worked out in Python
too. Both run over the same seeded mix of agent orders: several assistants,
unsigned orders (with the owner key blank or missing), trust recorded or not,
this checkout's own orders, cancelled orders with and without a payment still
under way, failed payments, yesterday's orders, web orders and a second
currency; before the order is placed and against a placed order.
"""

import itertools
import random
from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from agentic.models import AgentIdentity
from agentic.services import checkout_service as acs
from orders.models import Order
from payment_providers.models import PaymentIntent
from tests.factories import OrderFactory, PaymentProviderAccountFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

CHECKOUT_IDS = ("c-one", "c-two", "c-elsewhere")
MISSING = object()  # leave the key out of the order's metadata


# --------------------------------------------------------------------------- #
# The same rules, order by order, in Python
# --------------------------------------------------------------------------- #


def _uses_allowance(order):
    """Not cancelled, or cancelled with a payment the provider may still collect."""
    if order.status != "cancelled":
        return True
    return any(
        intent.status in acs._OPEN_INTENT_STATUSES
        or (intent.metadata or {}).get("still_payable") is True
        for intent in order.payment_intents.all()
    )


def _counted(order, *, checkout_id, placed_order_id):
    """
    Whether an order of today that uses allowance counts toward this check.

    Against a placed order, every order but that one. Before placing, this
    checkout's own orders are left out, unless cancelled (a cancelled one only
    gets this far while its payment may still be collected).
    """
    if placed_order_id is not None:
        return order.pk != placed_order_id
    metadata = order.metadata or {}
    return metadata.get("ucp_checkout_id") != checkout_id or order.status == "cancelled"


def _todays_orders_python(*, checkout_id, placed_order_id):
    today = Order.objects.filter(channel="agent", created_at__gte=acs._start_of_store_day())
    return [
        order
        for order in today.prefetch_related("payment_intents")
        if _uses_allowance(order)
        and _counted(order, checkout_id=checkout_id, placed_order_id=placed_order_id)
    ]


def _sum_python(orders, currency):
    spent = Decimal("0")
    for order in orders:
        if str(order.total_amount.currency) != currency:
            return None
        spent += order.total_amount.amount
    return spent


def python_agent_spend(agent, *, currency, checkout_id, placed_order_id=None):
    owner = acs._agent_id(agent)
    return _sum_python(
        [
            order
            for order in _todays_orders_python(
                checkout_id=checkout_id, placed_order_id=placed_order_id
            )
            if (order.metadata or {}).get("agent_identity_id") == owner
        ],
        currency,
    )


def python_store_spend(*, currency, checkout_id, placed_order_id=None):
    return _sum_python(
        [
            order
            for order in _todays_orders_python(
                checkout_id=checkout_id, placed_order_id=placed_order_id
            )
            if (order.metadata or {}).get(acs.AGENT_TRUST_METADATA_KEY)
            != AgentIdentity.TRUST_VERIFIED
        ],
        currency,
    )


# --------------------------------------------------------------------------- #
# The mix of orders
# --------------------------------------------------------------------------- #


def _agent(kid):
    return AgentIdentity.objects.create(
        directory="agent.example.com",
        key_thumbprint=kid,
        algorithm="ed25519",
        public_jwk={"kty": "OKP", "crv": "Ed25519", "x": "x"},
    )


# (status, payment_status, payment intent: None, or (intent status, intent metadata))
STATES = [
    ("processing", "paid", None),
    ("pending", "unpaid", None),
    ("pending", "failed", None),
    ("refunded", "refunded", None),
    ("cancelled", "cancelled", None),
    ("cancelled", "cancelled", ("canceled", {"closed": True})),
    ("cancelled", "cancelled", ("processing", {})),
    ("cancelled", "cancelled", ("requires_action", {})),
    ("cancelled", "cancelled", ("canceled", {"still_payable": True})),
    ("pending", "unpaid", ("requires_payment_method", {})),
]


def _make_orders(rng, agents, gateway, *, count, currencies):
    owners = [str(a.id) for a in agents] + [None, MISSING]
    trusts = [AgentIdentity.TRUST_CAPPED, AgentIdentity.TRUST_VERIFIED, None, MISSING]
    checkouts = [*CHECKOUT_IDS[:2], None, MISSING]
    now = timezone.now()
    for n in range(count):
        status, payment_status, intent = rng.choice(STATES)
        metadata = {"channel": "agent"}
        for key, value in (
            ("agent_identity_id", rng.choice(owners)),
            (acs.AGENT_TRUST_METADATA_KEY, rng.choice(trusts)),
            ("ucp_checkout_id", rng.choice(checkouts)),
        ):
            if value is not MISSING:
                metadata[key] = value
        order = OrderFactory(
            user=None,
            channel=rng.choice(["agent"] * 9 + ["web"]),
            status=status,
            payment_status=payment_status,
            metadata=metadata,
            total_amount=Decimal(rng.randint(100, 99_999)) / 100,
            total_amount_currency=rng.choice(currencies),
        )
        if rng.random() < 0.15:
            Order.objects.filter(pk=order.pk).update(created_at=now - timedelta(days=1, hours=2))
        if intent is not None:
            intent_status, intent_metadata = intent
            PaymentIntent.objects.create(
                order=order,
                provider_account=gateway,
                amount=order.total_amount,
                provider_intent_id=f"pi_{n}",
                status=intent_status,
                metadata=intent_metadata,
                expires_at=now + timedelta(hours=1),
            )


def _compare(agents):
    """Every question the caps ask, answered both ways."""
    agent_orders = list(Order.objects.filter(channel="agent").order_by("pk"))
    placed = [None, *(order.pk for order in agent_orders[:: max(1, len(agent_orders) // 4)])]
    mismatches = []
    for currency, checkout_id, placed_order_id in itertools.product(
        ("USD", "EUR"), CHECKOUT_IDS, placed
    ):
        question = {
            "currency": currency,
            "checkout_id": checkout_id,
            "placed_order_id": placed_order_id,
        }
        for agent in [*agents, None]:
            sql = acs._today_agent_spend(agent, **question)
            python = python_agent_spend(agent, **question)
            if sql != python:
                mismatches.append(("agent", agent and agent.key_thumbprint, question, sql, python))
        sql = acs._today_store_agent_spend(**question)
        python = python_store_spend(**question)
        if sql != python:
            mismatches.append(("store", None, question, sql, python))
    return mismatches


@pytest.fixture
def agents(site_settings):
    return [_agent("kid-a"), _agent("kid-b"), _agent("kid-never-ordered")]


@pytest.fixture
def gateway(site_settings):
    return PaymentProviderAccountFactory()


@pytest.mark.parametrize("seed", range(4))
def test_sql_totals_equal_the_python_totals_in_one_currency(agents, gateway, seed):
    _make_orders(random.Random(seed), agents[:2], gateway, count=60, currencies=["USD"])

    assert _compare(agents) == []
    # The mix is not trivial: something is counted and something left out.
    usd = [acs._today_agent_spend(a, currency="USD", checkout_id="c-one") for a in agents[:2]]
    assert any(total > 0 for total in usd)
    assert acs._today_agent_spend(agents[2], currency="USD", checkout_id="c-one") == 0


@pytest.mark.parametrize("seed", range(4))
def test_sql_totals_equal_the_python_totals_across_currencies(agents, gateway, seed):
    _make_orders(
        random.Random(100 + seed), agents[:2], gateway, count=60, currencies=["USD"] * 8 + ["EUR"]
    )

    assert _compare(agents) == []


def test_an_order_left_out_does_not_make_a_currency_mismatch(agents, gateway):
    """EUR orders that are cancelled, from yesterday or from this checkout don't count at all."""
    agent = agents[0]
    owner = {"channel": "agent", "agent_identity_id": str(agent.id)}
    OrderFactory(user=None, channel="agent", metadata=owner, total_amount=Decimal("10.00"))
    for fields in (
        {"status": "cancelled", "payment_status": "cancelled"},
        {"metadata": {**owner, "ucp_checkout_id": "c-one"}},
    ):
        OrderFactory(
            user=None,
            channel="agent",
            total_amount=Decimal("5.00"),
            total_amount_currency="EUR",
            **{"metadata": owner, **fields},
        )
    yesterday = OrderFactory(
        user=None,
        channel="agent",
        metadata=owner,
        total_amount=Decimal("5.00"),
        total_amount_currency="EUR",
    )
    Order.objects.filter(pk=yesterday.pk).update(created_at=timezone.now() - timedelta(days=2))

    assert acs._today_agent_spend(agent, currency="USD", checkout_id="c-one") == Decimal("10.00")
    assert acs._today_store_agent_spend(currency="USD", checkout_id="c-one") == Decimal("10.00")
    assert _compare(agents) == []
