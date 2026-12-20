"""
A capped AI shopping assistant can't spend past its limits.

Regression for the report against 1.9.1: an assistant with a $10 order cap, a
$10 daily cap, digital goods off and one request a minute placed a $100
digital-goods order that completed and paid, and a second one the same day
paid too. Its policy was stored but never read.

The store's real checkout and payment orchestration run; only the payment
provider is stubbed (as in test_agentic_checkout_e2e.py), so "completed" means
a paid Order was placed. The end-to-end test at the bottom drives the reported
attack through really signed HTTP requests.
"""

import threading
import uuid
from datetime import timedelta
from decimal import Decimal
from unittest import mock
from zoneinfo import ZoneInfo

import pytest
from django.core.cache import cache
from django.db import connection
from django.utils import timezone
from djmoney.money import Money

from agentic.models import AgenticSettings, AgentIdentity, AgentPolicy
from agentic.services import checkout_service as acs
from agentic.tests.signing import AgentSigner
from core.models import SiteSettings
from orders.models import Order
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


def _paid_provider():
    provider = mock.MagicMock()
    # Each payment its own provider id: these tests pay for several orders.
    provider.create_payment_intent_for_checkout.side_effect = lambda *a, **kw: {
        "success": True,
        "provider_intent_id": f"pi_{uuid.uuid4().hex}",
        "status": "requires_payment_method",
    }
    provider.confirm_payment_intent.return_value = {"success": True, "status": "succeeded"}
    provider.get_supported_currencies.return_value = ["USD", "GBP", "EUR"]
    return provider


@pytest.fixture(autouse=True)
def _stub_payment_provider():
    with (
        mock.patch(REGISTRY, return_value=mock.MagicMock()),
        mock.patch(GET_PROVIDER, return_value=_paid_provider()),
    ):
        yield


@pytest.fixture(autouse=True)
def _fresh_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def shop(site_settings, warehouse):
    """A store taking agent orders through one connected gateway."""
    s = AgenticSettings.get_settings()
    s.is_enabled = True
    s.allow_unverified_checkout = False
    s.save()
    PaymentProviderAccountFactory()
    return s


def _ebook(price):
    return ProductFactory(status="published", digital=True, price=Decimal(price))


def _agent(kid="kid-limits", *, trust=AgentIdentity.TRUST_CAPPED, **policy):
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


def _ready(agent, product, quantity=1):
    """A checkout ready to pay; returns (checkout id, its total)."""
    cid = acs.create_checkout_session(
        agent=agent, line_items=[{"product_id": product.id, "quantity": quantity}]
    )
    acs.update_checkout_session(cid, agent, buyer=BUYER)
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


def _set_policy(agent, **fields):
    # A full save: a MoneyField's currency lives in a companion column.
    policy = AgentPolicy.objects.get(agent=agent)
    for name, value in fields.items():
        setattr(policy, name, value)
    policy.save()


def _paid_agent_orders(agent=None):
    orders = Order.objects.filter(channel="agent", payment_status="paid")
    if agent is not None:
        orders = orders.filter(metadata__agent_identity_id=str(agent.id))
    return orders


def _earlier_agent_order(agent, amount, *, at=None, currency="USD", **fields):
    """An agent order placed earlier (by default, a moment ago)."""
    order = OrderFactory(
        channel="agent",
        metadata={"channel": "agent", "agent_identity_id": str(agent.id)},
        total_amount=Decimal(amount),
        total_amount_currency=currency,
        **fields,
    )
    if at is not None:
        Order.objects.filter(pk=order.pk).update(created_at=at)
    return order


# --------------------------------------------------------------------------- #
# Largest single order
# --------------------------------------------------------------------------- #


class TestMaxOrderValue:
    def test_order_above_the_assistant_max_order_value_is_refused(self, shop):
        agent = _agent(max_order_amount=Money("10.00", "USD"))
        cid, _total = _ready(agent, _ebook("100.00"))

        refusal = _refusal(cid, agent)

        assert refusal.code == "order_limit_exceeded"
        assert refusal.http_status == 403
        assert not Order.objects.filter(channel="agent").exists()

    def test_order_one_cent_over_the_max_order_value_is_refused(self, shop):
        agent = _agent()
        cid, total = _ready(agent, _ebook("9.99"))
        _set_policy(agent, max_order_amount=total - Money("0.01", total.currency))

        assert _refusal(cid, agent).code == "order_limit_exceeded"
        assert not Order.objects.filter(channel="agent").exists()

    def test_order_exactly_at_the_max_order_value_is_placed(self, shop):
        agent = _agent()
        cid, total = _ready(agent, _ebook("9.99"))
        _set_policy(agent, max_order_amount=total)

        result = _complete(cid, agent)

        assert result["status"] == acs.STATUS_COMPLETED
        assert _paid_agent_orders(agent).count() == 1

    def test_max_order_value_counts_the_quantity_ordered(self, shop):
        agent = _agent(max_order_amount=Money("20.00", "USD"))
        cid, total = _ready(agent, _ebook("9.99"), quantity=3)
        assert total.amount > Decimal("20.00")

        assert _refusal(cid, agent).code == "order_limit_exceeded"


# --------------------------------------------------------------------------- #
# Daily spend
# --------------------------------------------------------------------------- #


class TestDailySpendCap:
    def test_order_that_would_take_the_assistant_past_its_daily_cap_is_refused(self, shop):
        agent = _agent()
        ebook = _ebook("9.99")
        first, total = _ready(agent, ebook)
        second, _ = _ready(agent, ebook)
        _set_policy(agent, daily_spend_cap=total * 2 - Money("0.01", total.currency))

        assert _complete(first, agent)["status"] == acs.STATUS_COMPLETED
        refusal = _refusal(second, agent)

        assert refusal.code == "daily_limit_exceeded"
        assert refusal.http_status == 403
        assert _paid_agent_orders(agent).count() == 1

    def test_orders_up_to_exactly_the_daily_cap_are_placed(self, shop):
        agent = _agent()
        ebook = _ebook("9.99")
        first, total = _ready(agent, ebook)
        second, _ = _ready(agent, ebook)
        third, _ = _ready(agent, ebook)
        _set_policy(agent, daily_spend_cap=total * 2)

        assert _complete(first, agent)["status"] == acs.STATUS_COMPLETED
        assert _complete(second, agent)["status"] == acs.STATUS_COMPLETED
        assert _refusal(third, agent).code == "daily_limit_exceeded"
        assert _paid_agent_orders(agent).count() == 2

    def test_unpaid_agent_order_today_counts_toward_the_daily_cap(self, shop):
        agent = _agent(daily_spend_cap=Money("20.00", "USD"))
        _earlier_agent_order(agent, "15.00", status="pending", payment_status="unpaid")
        cid, _ = _ready(agent, _ebook("9.99"))

        assert _refusal(cid, agent).code == "daily_limit_exceeded"

    def test_cancelled_agent_order_today_does_not_count_toward_the_daily_cap(self, shop):
        agent = _agent(daily_spend_cap=Money("20.00", "USD"))
        _earlier_agent_order(agent, "15.00", status="cancelled", payment_status="unpaid")
        cid, _ = _ready(agent, _ebook("9.99"))

        assert _complete(cid, agent)["status"] == acs.STATUS_COMPLETED

    def test_order_marked_payment_failed_still_counts_toward_the_daily_cap(self, shop):
        # "Failed" is set by a provider webhook; the order awaits payment and can
        # still be paid. Only a cancelled order stops counting.
        agent = _agent(daily_spend_cap=Money("20.00", "USD"))
        _earlier_agent_order(agent, "15.00", status="pending", payment_status="failed")
        cid, _ = _ready(agent, _ebook("9.99"))

        assert _refusal(cid, agent).code == "daily_limit_exceeded"

    def test_order_cancelled_after_it_was_placed_frees_its_part_of_the_daily_cap(self, shop):
        agent = _agent()
        ebook = _ebook("9.99")
        first, total = _ready(agent, ebook)
        second, _ = _ready(agent, ebook)
        _set_policy(agent, daily_spend_cap=total * Decimal("1.5"))
        _complete(first, agent)
        assert _refusal(second, agent).code == "daily_limit_exceeded"

        _paid_agent_orders(agent).update(status="cancelled")

        assert _complete(second, agent)["status"] == acs.STATUS_COMPLETED

    def test_other_assistants_and_web_orders_do_not_count_toward_the_daily_cap(self, shop):
        agent = _agent(daily_spend_cap=Money("20.00", "USD"))
        other = _agent(kid="kid-other")
        _earlier_agent_order(other, "500.00", payment_status="paid")
        OrderFactory(channel="web", total_amount=Decimal("500.00"), payment_status="paid")
        cid, _ = _ready(agent, _ebook("9.99"))

        assert _complete(cid, agent)["status"] == acs.STATUS_COMPLETED

    def test_agent_order_from_yesterday_does_not_count_toward_the_daily_cap(self, shop):
        agent = _agent(daily_spend_cap=Money("20.00", "USD"))
        _earlier_agent_order(
            agent, "500.00", payment_status="paid", at=timezone.now() - timedelta(days=1, hours=1)
        )
        cid, _ = _ready(agent, _ebook("9.99"))

        assert _complete(cid, agent)["status"] == acs.STATUS_COMPLETED


class TestDailySpendCapInStoreTimeZone:
    """
    'Today' is the store's day. Pacific/Kiritimati is UTC+14, so its midnight
    is never UTC's: at any time of day one of these two tests places the
    earlier order on the other side of UTC midnight from store midnight, and
    a cap counted by the UTC day would fail it.
    """

    ZONE = "Pacific/Kiritimati"

    def _store_midnight(self):
        SiteSettings.objects.filter(pk=1).update(default_timezone=self.ZONE)
        now = timezone.now().astimezone(ZoneInfo(self.ZONE))
        return now.replace(hour=0, minute=0, second=0, microsecond=0)

    def test_order_placed_just_after_store_midnight_counts_toward_today(self, shop):
        agent = _agent(daily_spend_cap=Money("20.00", "USD"))
        _earlier_agent_order(
            agent, "15.00", payment_status="paid", at=self._store_midnight() + timedelta(minutes=1)
        )
        cid, _ = _ready(agent, _ebook("9.99"))

        assert _refusal(cid, agent).code == "daily_limit_exceeded"

    def test_order_placed_just_before_store_midnight_belongs_to_yesterday(self, shop):
        agent = _agent(daily_spend_cap=Money("20.00", "USD"))
        _earlier_agent_order(
            agent, "15.00", payment_status="paid", at=self._store_midnight() - timedelta(minutes=1)
        )
        cid, _ = _ready(agent, _ebook("9.99"))

        assert _complete(cid, agent)["status"] == acs.STATUS_COMPLETED

    @pytest.mark.parametrize(
        "zone,expected",
        [
            ("Asia/Tokyo", "2026-12-11T00:00:00+09:00"),  # 02:00 UTC is 11:00 in Tokyo
            ("America/Los_Angeles", "2026-12-10T00:00:00-08:00"),  # and 18:00 the day before
            ("UTC", "2026-12-11T00:00:00+00:00"),
            ("Not/A_Zone", "2026-12-11T00:00:00+00:00"),  # unknown zone: UTC
        ],
    )
    def test_store_day_starts_at_midnight_in_the_store_time_zone(
        self, site_settings, zone, expected
    ):
        from datetime import UTC, datetime

        SiteSettings.objects.filter(pk=1).update(default_timezone=zone)
        instant = datetime(2026, 12, 11, 2, 0, tzinfo=UTC)

        with mock.patch("django.utils.timezone.now", return_value=instant):
            start = acs._start_of_store_day()

        assert start.isoformat() == expected


# --------------------------------------------------------------------------- #
# Currency
# --------------------------------------------------------------------------- #


class TestLimitCurrency:
    def test_max_order_value_in_another_currency_refuses_the_order(self, shop):
        agent = _agent(max_order_amount=Money("1000.00", "EUR"))
        cid, total = _ready(agent, _ebook("9.99"))
        assert str(total.currency) == "USD"

        refusal = _refusal(cid, agent)

        assert refusal.code == "limit_currency_mismatch"
        assert refusal.http_status == 403
        assert not Order.objects.filter(channel="agent").exists()

    def test_daily_cap_in_another_currency_refuses_the_order(self, shop):
        agent = _agent(daily_spend_cap=Money("1000.00", "EUR"))
        cid, _ = _ready(agent, _ebook("9.99"))

        assert _refusal(cid, agent).code == "limit_currency_mismatch"
        assert not Order.objects.filter(channel="agent").exists()

    def test_agent_order_today_in_another_currency_refuses_the_order(self, shop):
        # Its spend today can't be added up without a rate, so it isn't guessed.
        agent = _agent(daily_spend_cap=Money("1000.00", "USD"))
        _earlier_agent_order(agent, "1.00", currency="EUR", payment_status="paid")
        cid, _ = _ready(agent, _ebook("9.99"))

        assert _refusal(cid, agent).code == "limit_currency_mismatch"


# --------------------------------------------------------------------------- #
# Digital goods at completion
# --------------------------------------------------------------------------- #


class TestDigitalGoodsAtCompletion:
    def test_digital_product_is_refused_at_completion_once_digital_goods_are_turned_off(self, shop):
        agent = _agent(allow_digital_goods=True)
        cid, _ = _ready(agent, _ebook("9.99"))
        _set_policy(agent, allow_digital_goods=False)

        refusal = _refusal(cid, agent)

        assert refusal.code == "digital_goods_not_allowed"
        assert refusal.http_status == 403
        assert not Order.objects.filter(channel="agent").exists()

    def test_bundle_holding_a_digital_product_is_refused_at_completion(self, shop):
        from catalog.models import BundleItem

        agent = _agent(allow_digital_goods=True)
        bundle = ProductFactory(
            status="published",
            product_type="bundle",
            price=Decimal("30.00"),
            requires_shipping=False,
        )
        BundleItem.objects.create(bundle=bundle, component_product=_ebook("10.00"))
        BundleItem.objects.create(
            bundle=bundle,
            component_product=ProductFactory(
                status="published", price=Decimal("20.00"), requires_shipping=False
            ),
        )
        bundle.save()
        bundle.refresh_from_db()
        assert bundle.is_digital is False
        cid, _ = _ready(agent, bundle)
        _set_policy(agent, allow_digital_goods=False)

        assert _refusal(cid, agent).code == "digital_goods_not_allowed"
        assert not Order.objects.filter(channel="agent").exists()


# --------------------------------------------------------------------------- #
# Verified assistants
# --------------------------------------------------------------------------- #


class TestVerifiedAssistant:
    def test_verified_assistant_is_not_held_to_caps_or_digital_goods(self, shop):
        agent = _agent(
            trust=AgentIdentity.TRUST_VERIFIED,
            max_order_amount=Money("1.00", "USD"),
            daily_spend_cap=Money("1.00", "USD"),
            allow_digital_goods=False,
        )
        ebook = _ebook("100.00")
        first, _ = _ready(agent, ebook)
        second, _ = _ready(agent, ebook)

        assert _complete(first, agent)["status"] == acs.STATUS_COMPLETED
        assert _complete(second, agent)["status"] == acs.STATUS_COMPLETED
        assert _paid_agent_orders(agent).count() == 2

    def test_caps_apply_again_when_an_assistant_is_no_longer_verified(self, shop):
        agent = _agent(trust=AgentIdentity.TRUST_VERIFIED, max_order_amount=Money("10.00", "USD"))
        cid, _ = _ready(agent, _ebook("100.00"))
        AgentIdentity.objects.filter(pk=agent.pk).update(trust_state=AgentIdentity.TRUST_CAPPED)
        agent.refresh_from_db()

        assert _refusal(cid, agent).code == "order_limit_exceeded"


# --------------------------------------------------------------------------- #
# Two completions at once
# --------------------------------------------------------------------------- #


@pytest.mark.django_db(transaction=True)
def test_two_completions_at_once_cannot_both_fit_under_the_daily_cap(shop):
    """
    Two checkouts of one assistant completed at the same moment, each under
    the daily cap alone but not together: one is placed, one is refused.

    Real commits so the threads see each other. Each completion waits (up to
    a few seconds) for the other just before it adds up today's spend. If
    both could reach that point at once (no lock on the assistant's policy),
    both would see nothing spent and both would be placed.
    """
    from referrals.models import ReferralProgram

    # A live store already has the referral program row its first order would
    # otherwise insert; the second order queueing behind that insert would
    # serialise the two completions whether the policy lock works or not.
    ReferralProgram.get_program()
    agent = _agent()
    first, total = _ready(agent, _ebook("9.99"))
    second, _ = _ready(agent, _ebook("9.99"))
    _set_policy(agent, daily_spend_cap=total * Decimal("1.5"))

    start = threading.Barrier(2)
    meet = threading.Barrier(2)
    real_spend = acs._today_agent_spend
    outcomes, errors = {}, []

    def spend_after_meeting(*args, **kwargs):
        try:
            meet.wait(timeout=3)
        except threading.BrokenBarrierError:
            pass  # the other completion is held elsewhere (by the lock)
        return real_spend(*args, **kwargs)

    def complete(cid):
        try:
            start.wait(timeout=30)
            outcomes[cid] = _complete(cid, agent)["status"]
        except acs.CheckoutError as exc:
            outcomes[cid] = exc.code
        except Exception as exc:  # noqa: BLE001 — surfaced by the assertion below
            errors.append(exc)
        finally:
            connection.close()

    with mock.patch.object(acs, "_today_agent_spend", spend_after_meeting):
        threads = [threading.Thread(target=complete, args=(cid,)) for cid in (first, second)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=120)

    assert not any(thread.is_alive() for thread in threads), "completion thread hung"
    assert errors == [], errors
    assert sorted(outcomes.values()) == [acs.STATUS_COMPLETED, "daily_limit_exceeded"]
    assert _paid_agent_orders(agent).count() == 1


# --------------------------------------------------------------------------- #
# The reported attack, end to end over signed HTTP
# --------------------------------------------------------------------------- #


class TestCappedAssistantAttack:
    def _known(self, signer, **policy):
        agent = AgentIdentity.objects.create(
            directory="agent.example.com",
            key_thumbprint=signer.kid,
            algorithm=signer.alg,
            public_jwk=signer.jwk,
        )
        AgentPolicy.objects.create(agent=agent, **policy)
        return agent

    def _buy(self, client, signer, product):
        """Open a checkout and pay for it, as the assistant would."""
        create = signer.post(
            client, CREATE, {"line_items": [{"product_id": product.id}], "buyer": BUYER}
        )
        if create.status_code != 201:
            return create
        cid = create.json()["id"]
        return signer.post(client, f"{CREATE}{cid}/complete/", {"payment": CARD})

    def test_capped_assistant_cannot_buy_past_its_limits(self, client, shop):
        caps = {
            "max_order_amount": Money("10.00", "USD"),
            "daily_spend_cap": Money("10.00", "USD"),
        }
        big_ebook = _ebook("100.00")
        small_ebook = _ebook("6.00")

        # The reported assistant: $10 caps, no digital goods, 1 request a minute.
        reported = AgentSigner()
        self._known(reported, allow_digital_goods=False, rate_limit_per_minute=1, **caps)

        bought = self._buy(client, reported, big_ebook)
        assert bought.status_code == 403, bought.content
        assert bought.json()["error"] == "digital_goods_not_allowed"
        again = self._buy(client, reported, small_ebook)
        assert again.status_code == 429  # its second request this minute

        # The same caps hold on their own, for one allowed digital goods and
        # more requests.
        other = AgentSigner()
        agent = self._known(other, allow_digital_goods=True, rate_limit_per_minute=60, **caps)

        over_cap = self._buy(client, other, big_ebook)
        assert over_cap.status_code == 403, over_cap.content
        assert over_cap.json()["error"] == "order_limit_exceeded"

        first = self._buy(client, other, small_ebook)
        assert first.status_code == 200, first.content
        assert first.json()["status"] == acs.STATUS_COMPLETED

        second = self._buy(client, other, small_ebook)
        assert second.status_code == 403, second.content
        assert second.json()["error"] == "daily_limit_exceeded"

        assert Order.objects.filter(channel="agent").count() == 1
        (order,) = _paid_agent_orders(agent)
        assert order.total_amount <= Money("10.00", "USD")
