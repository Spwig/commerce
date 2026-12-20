"""
Spending limits that hold across assistants, and against the placed order.

Follow-up to test_agentic_spending_limits.py, for three ways round an
assistant's own caps:

- leaving the signature off (with "Allow unverified checkout" on): such a
  checkout is held to the store's default limits, and all of them share one
  daily cap;
- signing with fresh keys: the daily cap for all assistants
  (store_daily_spend_cap) counts every assistant that isn't verified,
  whatever key it signs with, and unsigned checkouts too;
- a price that changes between the check and the placement: the placed
  order's own total is checked, and a breach rolls back the order and its
  payment intent before anything is charged.

The store's real checkout and payment orchestration run; only the payment
provider is stubbed.
"""

import contextlib
import json
import threading
import uuid
from decimal import Decimal
from unittest import mock

import pytest
from django.core.cache import cache
from django.db import connection
from djmoney.money import Money

from agentic.models import AgenticSettings, AgentIdentity, AgentPolicy
from agentic.services import checkout_service as acs
from agentic.tests.signing import AgentSigner
from cart.models import Cart, CartItem
from catalog.models import Product
from orders.models import Order
from payment_providers.models import PaymentIntent
from tests.factories import OrderFactory, PaymentProviderAccountFactory, ProductFactory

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


@pytest.fixture(autouse=True)
def provider():
    """The stubbed payment provider; each payment gets its own provider id."""
    stub = mock.MagicMock()
    stub.create_payment_intent_for_checkout.side_effect = lambda *a, **kw: {
        "success": True,
        "provider_intent_id": f"pi_{uuid.uuid4().hex}",
        "status": "requires_payment_method",
    }
    stub.confirm_payment_intent.return_value = {"success": True, "status": "succeeded"}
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
    """A store taking agent orders, unsigned ones too, through one gateway."""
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


def _ebook(price="9.99"):
    return ProductFactory(status="published", digital=True, price=Decimal(price))


def _agent(kid, *, trust=AgentIdentity.TRUST_CAPPED, **policy):
    agent = AgentIdentity.objects.create(
        directory="agent.example.com",
        key_thumbprint=kid,
        algorithm="ed25519",
        public_jwk={"kty": "OKP", "crv": "Ed25519", "x": "x"},
        trust_state=trust,
    )
    policy.setdefault("allow_digital_goods", True)
    AgentPolicy.objects.create(agent=agent, **policy)
    return agent


def _ready(agent, product, quantity=1, *, email=None):
    """A checkout ready to pay (agent=None: no signature); returns (id, total)."""
    cid = acs.create_checkout_session(
        agent=agent, line_items=[{"product_id": product.id, "quantity": quantity}]
    )
    buyer = {**BUYER, "email": email} if email else BUYER
    acs.update_checkout_session(cid, agent, buyer=buyer)
    session = acs.load_session(cid, agent)
    body = acs.build_ucp_checkout_session(session, cid)
    assert body["status"] == acs.STATUS_READY, body["messages"]
    return cid, session.total_amount


def _complete(cid, agent):
    return acs.complete_checkout_session(cid, agent, payment=CARD)


def _refusal(cid, agent):
    with pytest.raises(acs.CheckoutError) as exc:
        _complete(cid, agent)
    return exc.value


def _agent_orders():
    return Order.objects.filter(channel="agent")


def _earlier_agent_order(agent, amount, **fields):
    """An agent order placed earlier today (agent=None: placed without a signature)."""
    return OrderFactory(
        channel="agent",
        metadata={"channel": "agent", "agent_identity_id": str(agent.id) if agent else None},
        total_amount=Decimal(amount),
        total_amount_currency="USD",
        **fields,
    )


def _post_unsigned(client, path, payload):
    return client.post(path, data=json.dumps(payload), content_type="application/json")


# --------------------------------------------------------------------------- #
# Checkouts without a signature
# --------------------------------------------------------------------------- #


class TestUnsignedCheckout:
    def test_unsigned_checkout_of_a_digital_product_is_refused_by_the_store_default(
        self, client, shop
    ):
        _store(default_allow_digital_goods=False)

        resp = _post_unsigned(client, CREATE, {"line_items": [{"product_id": _ebook().id}]})

        assert resp.status_code == 403, resp.content
        assert resp.json()["error"] == "digital_goods_not_allowed"
        assert not Cart.objects.filter(session_key__startswith="agentic:").exists()

    def test_unsigned_checkout_of_a_digital_product_is_allowed_when_the_store_default_allows_it(
        self, client, shop
    ):
        resp = _post_unsigned(client, CREATE, {"line_items": [{"product_id": _ebook().id}]})

        assert resp.status_code == 201, resp.content

    def test_unsigned_digital_order_is_refused_at_completion_once_the_default_is_turned_off(
        self, shop
    ):
        cid, _ = _ready(None, _ebook())
        _store(default_allow_digital_goods=False)

        assert _refusal(cid, None).code == "digital_goods_not_allowed"
        assert not _agent_orders().exists()

    def test_unsigned_order_above_the_store_default_max_order_value_is_refused(self, shop):
        _store(default_max_order_amount=Money("10.00", "USD"))
        cid, _ = _ready(None, _ebook("100.00"))

        refusal = _refusal(cid, None)

        assert refusal.code == "order_limit_exceeded"
        assert refusal.http_status == 403
        assert not _agent_orders().exists()

    def test_unsigned_order_at_the_store_default_max_order_value_is_placed(self, shop):
        cid, total = _ready(None, _ebook())
        _store(default_max_order_amount=total)

        assert _complete(cid, None)["status"] == acs.STATUS_COMPLETED

    def test_all_unsigned_orders_share_one_daily_cap(self, shop):
        ebook = _ebook()
        first, total = _ready(None, ebook)
        second, _ = _ready(None, ebook)  # another caller, also unsigned
        _store(default_daily_spend_cap=total * Decimal("1.5"))

        assert _complete(first, None)["status"] == acs.STATUS_COMPLETED
        refusal = _refusal(second, None)

        assert refusal.code == "daily_limit_exceeded"
        assert refusal.http_status == 403
        assert _agent_orders().count() == 1

    def test_signed_assistants_orders_do_not_count_toward_the_unsigned_daily_cap(self, shop):
        _earlier_agent_order(_agent("kid-signed"), "500.00", payment_status="paid")
        _store(default_daily_spend_cap=Money("20.00", "USD"))
        cid, _ = _ready(None, _ebook())

        assert _complete(cid, None)["status"] == acs.STATUS_COMPLETED

    def test_unsigned_orders_do_not_count_toward_an_assistants_own_daily_cap(self, shop):
        _earlier_agent_order(None, "500.00", payment_status="paid")
        agent = _agent("kid-own-cap", daily_spend_cap=Money("20.00", "USD"))
        cid, _ = _ready(agent, _ebook())

        assert _complete(cid, agent)["status"] == acs.STATUS_COMPLETED

    def test_cancelled_unsigned_orders_do_not_count_toward_the_daily_cap(self, shop):
        _earlier_agent_order(None, "500.00", status="cancelled")
        _store(default_daily_spend_cap=Money("20.00", "USD"))
        cid, _ = _ready(None, _ebook())

        assert _complete(cid, None)["status"] == acs.STATUS_COMPLETED

    def test_assistant_leaving_its_signature_off_is_still_held_to_the_store_limits(
        self, client, shop
    ):
        """
        The reported way round: a capped assistant drops its signature. Over
        HTTP, with no signature, it meets the store's default limits instead.
        """
        _store(
            default_allow_digital_goods=False,
            default_max_order_amount=Money("10.00", "USD"),
            default_daily_spend_cap=Money("10.00", "USD"),
        )
        big, small = _ebook("100.00"), _ebook("6.00")

        refused = _post_unsigned(
            client, CREATE, {"line_items": [{"product_id": big.id}], "buyer": BUYER}
        )
        assert refused.status_code == 403
        assert refused.json()["error"] == "digital_goods_not_allowed"

        _store(default_allow_digital_goods=True)
        outcomes = []
        for product in (big, small, small):
            create = _post_unsigned(
                client, CREATE, {"line_items": [{"product_id": product.id}], "buyer": BUYER}
            )
            assert create.status_code == 201, create.content
            done = _post_unsigned(
                client, f"{CREATE}{create.json()['id']}/complete/", {"payment": CARD}
            )
            outcomes.append(done.json().get("error") or done.json()["status"])

        assert outcomes == ["order_limit_exceeded", acs.STATUS_COMPLETED, "daily_limit_exceeded"]
        assert _agent_orders().count() == 1


# --------------------------------------------------------------------------- #
# The daily cap for all assistants
# --------------------------------------------------------------------------- #


class TestStoreDailyCap:
    def test_store_cap_counts_every_unverified_assistant_whatever_key_it_signs_with(self, shop):
        ebook = _ebook()
        keys = [_agent(f"kid-{n}") for n in range(3)]  # no caps of their own
        checkouts = [_ready(agent, ebook) for agent in keys]
        total = checkouts[0][1]
        _store(store_daily_spend_cap=total * Decimal("2.5"))

        assert _complete(checkouts[0][0], keys[0])["status"] == acs.STATUS_COMPLETED
        assert _complete(checkouts[1][0], keys[1])["status"] == acs.STATUS_COMPLETED
        refusal = _refusal(checkouts[2][0], keys[2])

        assert refusal.code == "store_daily_limit_exceeded"
        assert refusal.http_status == 403
        assert _agent_orders().count() == 2

    def test_store_cap_counts_unsigned_orders_too(self, shop):
        ebook = _ebook()
        agent = _agent("kid-after-unsigned")
        unsigned, total = _ready(None, ebook)
        signed, _ = _ready(agent, ebook)
        _store(store_daily_spend_cap=total * Decimal("1.5"))

        assert _complete(unsigned, None)["status"] == acs.STATUS_COMPLETED
        assert _refusal(signed, agent).code == "store_daily_limit_exceeded"

    def test_unsigned_checkout_is_held_to_the_store_cap(self, shop):
        _earlier_agent_order(_agent("kid-spent"), "15.00", payment_status="paid")
        _store(store_daily_spend_cap=Money("20.00", "USD"))
        cid, _ = _ready(None, _ebook())

        assert _refusal(cid, None).code == "store_daily_limit_exceeded"

    def test_store_cap_counts_unpaid_orders_but_not_cancelled_ones(self, shop):
        _store(store_daily_spend_cap=Money("20.00", "USD"))
        _earlier_agent_order(_agent("kid-a"), "500.00", status="cancelled")
        agent = _agent("kid-c")
        cid, _ = _ready(agent, _ebook())
        assert _complete(cid, agent)["status"] == acs.STATUS_COMPLETED

        _earlier_agent_order(_agent("kid-d"), "15.00", status="pending", payment_status="unpaid")
        cid, _ = _ready(agent, _ebook())
        assert _refusal(cid, agent).code == "store_daily_limit_exceeded"

    def test_verified_assistant_is_not_held_to_the_store_cap(self, shop):
        _store(store_daily_spend_cap=Money("1.00", "USD"))
        verified = _agent("kid-verified", trust=AgentIdentity.TRUST_VERIFIED)
        cid, _ = _ready(verified, _ebook("100.00"))

        assert _complete(cid, verified)["status"] == acs.STATUS_COMPLETED

    def test_verified_assistants_orders_do_not_count_toward_the_store_cap(self, shop):
        ebook = _ebook()
        verified = _agent("kid-verified", trust=AgentIdentity.TRUST_VERIFIED)
        capped = _agent("kid-capped")
        by_verified, total = _ready(verified, ebook)
        by_capped, _ = _ready(capped, ebook)
        _store(store_daily_spend_cap=total * Decimal("1.5"))

        assert _complete(by_verified, verified)["status"] == acs.STATUS_COMPLETED
        assert _complete(by_capped, capped)["status"] == acs.STATUS_COMPLETED

    def test_store_cap_in_another_currency_refuses_the_order(self, shop):
        _store(store_daily_spend_cap=Money("1000.00", "EUR"))
        agent = _agent("kid-eur")
        cid, _ = _ready(agent, _ebook())

        assert _refusal(cid, agent).code == "limit_currency_mismatch"
        assert not _agent_orders().exists()

    def test_assistant_signing_with_a_fresh_key_meets_the_store_cap(self, client, shop):
        """
        Keys cost nothing to mint. Over signed HTTP: two keys from one
        directory, each new to the store and so on the (uncapped) defaults,
        and a store cap of $10 for all of them together.
        """
        _store(allow_unverified_checkout=False, store_daily_spend_cap=Money("10.00", "USD"))
        ebook = _ebook("6.00")
        outcomes = []
        for signer in (AgentSigner(), AgentSigner()):
            create = signer.post(
                client, CREATE, {"line_items": [{"product_id": ebook.id}], "buyer": BUYER}
            )
            assert create.status_code == 201, create.content
            done = signer.post(
                client, f"{CREATE}{create.json()['id']}/complete/", {"payment": CARD}
            )
            outcomes.append((done.status_code, done.json().get("error") or done.json()["status"]))

        assert outcomes == [(200, acs.STATUS_COMPLETED), (403, "store_daily_limit_exceeded")]
        assert AgentIdentity.objects.count() == 2
        assert AgentPolicy.objects.filter(daily_spend_cap__isnull=True).count() == 2
        assert _agent_orders().count() == 1


# --------------------------------------------------------------------------- #
# The placed order's own total
# --------------------------------------------------------------------------- #


@contextlib.contextmanager
def _price_changes_after_the_check(unit_price):
    """
    Change the price once the limits have been checked, before the order is placed.

    Placing the order prices the cart again from the catalog and refuses a cart
    whose prices differ, so the catalog price moves with the cart line: the order
    is then placed at the new price and the total of the placed order is what the
    limits check.
    """
    real_check = acs._enforce_agent_policy

    def check_then_change(agent, session, *, checkout_id):
        limits = real_check(agent, session, checkout_id=checkout_id)
        lines = CartItem.objects.filter(cart_id=session.cart_id)
        Product.objects.filter(pk__in=lines.values("product_id")).update(price=Decimal(unit_price))
        lines.update(unit_price=Decimal(unit_price))
        return limits

    with mock.patch.object(acs, "_enforce_agent_policy", check_then_change):
        yield


def _held_to(limit, cap, *, signed):
    """The caller (an assistant, or None for no signature) held to `cap` by one limit."""
    if limit == "store_cap":
        _store(store_daily_spend_cap=cap)
        return _agent("kid-price") if signed else None
    if signed:
        field = {"max_order": "max_order_amount", "daily_cap": "daily_spend_cap"}[limit]
        return _agent("kid-price", **{field: cap})
    field = {"max_order": "default_max_order_amount", "daily_cap": "default_daily_spend_cap"}[limit]
    _store(**{field: cap})
    return None


class TestPlacedOrderIsChecked:
    @pytest.mark.parametrize(
        "limit,code",
        [
            ("max_order", "order_limit_exceeded"),
            ("daily_cap", "daily_limit_exceeded"),
            ("store_cap", "store_daily_limit_exceeded"),
        ],
    )
    @pytest.mark.parametrize("signed", [True, False], ids=["assistant", "unsigned"])
    def test_order_whose_price_rose_past_a_cap_is_rolled_back_and_not_charged(
        self, shop, provider, limit, code, signed
    ):
        cap = Money("20.00", "USD")
        agent = _held_to(limit, cap, signed=signed)
        cid, total = _ready(agent, _ebook("9.99"))
        assert total.amount < cap.amount  # the checkout itself is within the cap

        with _price_changes_after_the_check("50.00"):
            refusal = _refusal(cid, agent)

        assert refusal.code == code
        assert refusal.http_status == 403
        # The order was placed and its payment started, then both rolled back.
        provider.create_payment_intent_for_checkout.assert_called_once()
        provider.confirm_payment_intent.assert_not_called()
        assert not _agent_orders().exists()
        assert not PaymentIntent.objects.exists()
        # The checkout is still there to be read again.
        assert acs.load_session(cid, agent) is not None

    def test_order_whose_price_rose_within_the_caps_is_placed_at_its_new_price(self, shop):
        # Proves the simulated change reaches the placed order.
        agent = _agent("kid-within", max_order_amount=Money("20.00", "USD"))
        cid, _ = _ready(agent, _ebook("9.99"))

        with _price_changes_after_the_check("15.00"):
            result = _complete(cid, agent)

        assert result["status"] == acs.STATUS_COMPLETED
        assert _agent_orders().get().total_amount == Money("15.00", "USD")

    def test_verified_assistants_placed_order_is_not_held_to_caps(self, shop):
        agent = _agent(
            "kid-verified",
            trust=AgentIdentity.TRUST_VERIFIED,
            max_order_amount=Money("20.00", "USD"),
        )
        cid, _ = _ready(agent, _ebook("9.99"))

        with _price_changes_after_the_check("50.00"):
            assert _complete(cid, agent)["status"] == acs.STATUS_COMPLETED


# --------------------------------------------------------------------------- #
# Completions at the same moment
# --------------------------------------------------------------------------- #


def _complete_at_once(pairs, spend_function):
    """
    Complete each (checkout id, agent) in its own thread, all at once.

    Each completion waits (a few seconds at most) for the others just before
    it adds up today's spend. If they could all reach that point together
    (nothing serialising them), none would see the others' orders. Returns
    {checkout id: "completed" or the refusal code}.
    """
    # A live store already has the rows its first order creates. In a freshly
    # flushed test database the first order inserts the referral program
    # singleton, and the second order queues behind that insert, which would
    # serialise the completions whether the cap's own lock works or not.
    from referrals.models import ReferralProgram

    ReferralProgram.get_program()

    start = threading.Barrier(len(pairs))
    meet = threading.Barrier(len(pairs))
    real_spend = getattr(acs, spend_function)
    outcomes, errors = {}, []

    def spend_after_meeting(*args, **kwargs):
        try:
            meet.wait(timeout=3)
        except threading.BrokenBarrierError:
            pass  # the others are held elsewhere (by the lock)
        return real_spend(*args, **kwargs)

    def complete(cid, agent):
        try:
            start.wait(timeout=30)
            outcomes[cid] = _complete(cid, agent)["status"]
        except acs.CheckoutError as exc:
            outcomes[cid] = exc.code
        except Exception as exc:  # noqa: BLE001 — surfaced by the assertion below
            errors.append(exc)
        finally:
            connection.close()

    with mock.patch.object(acs, spend_function, spend_after_meeting):
        threads = [threading.Thread(target=complete, args=pair) for pair in pairs]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=120)

    assert not any(thread.is_alive() for thread in threads), "completion thread hung"
    assert errors == [], errors
    return outcomes


@pytest.mark.django_db(transaction=True)
def test_two_assistants_completing_at_once_place_only_what_fits_under_the_store_cap(shop):
    # Different products and shoppers: two assistants buying for two people.
    one, two = _agent("kid-one"), _agent("kid-two")
    first, total = _ready(one, _ebook(), email="one@example.com")
    second, _ = _ready(two, _ebook(), email="two@example.com")
    _store(store_daily_spend_cap=total * Decimal("1.5"))

    outcomes = _complete_at_once([(first, one), (second, two)], "_today_store_agent_spend")

    assert sorted(outcomes.values()) == [acs.STATUS_COMPLETED, "store_daily_limit_exceeded"]
    assert _agent_orders().filter(payment_status="paid").count() == 1


@pytest.mark.django_db(transaction=True)
def test_two_unsigned_completions_at_once_place_only_what_fits_under_their_shared_cap(shop):
    first, total = _ready(None, _ebook(), email="one@example.com")
    second, _ = _ready(None, _ebook(), email="two@example.com")
    _store(default_daily_spend_cap=total * Decimal("1.5"))

    outcomes = _complete_at_once([(first, None), (second, None)], "_today_agent_spend")

    assert sorted(outcomes.values()) == [acs.STATUS_COMPLETED, "daily_limit_exceeded"]
    assert _agent_orders().filter(payment_status="paid").count() == 1
