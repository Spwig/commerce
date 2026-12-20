"""
Spending limits are set in the store's currency, and a mismatch is flagged.

A cap in another currency than the order's refuses the order (the checkout
won't guess an exchange rate). So an empty limit's money picker starts on the
store's currency, not USD, and the readiness panel on the AI Shopping settings
page warns when a limit that applies is in another currency.
"""

import re

import pytest
from django.contrib.auth import get_user_model
from djmoney.money import Money

from agentic.models import AgenticSettings, AgentIdentity, AgentPolicy
from agentic.services import readiness_service
from core.models import SiteSettings

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

SETTINGS_PAGE = "/en/admin/agentic/agenticsettings/1/change/"
STORE_LIMITS = ("store_daily_spend_cap", "default_max_order_amount", "default_daily_spend_cap")


@pytest.fixture
def store_currency(site_settings):
    """Run as a store whose own currency is EUR (the model fields default to USD)."""
    SiteSettings.objects.filter(pk=1).update(default_currency="EUR")
    return "EUR"


@pytest.fixture
def merchant(client):
    user = get_user_model().objects.create_superuser(
        username="limits_admin", email="limits_admin@test.spwig.com", password="pw-12345!"
    )
    client.force_login(user)
    return client


def _agent(kid, *, trust=AgentIdentity.TRUST_CAPPED, **policy):
    agent = AgentIdentity.objects.create(
        directory="agent.example.com",
        key_thumbprint=kid,
        algorithm="ed25519",
        public_jwk={"kty": "OKP", "crv": "Ed25519", "x": "x"},
        trust_state=trust,
    )
    AgentPolicy.objects.create(agent=agent, **policy)
    return agent


def _set_store(**fields):
    s = AgenticSettings.get_settings()
    for name, value in fields.items():
        setattr(s, name, value)
    s.save()


def _picked_currency(html: str, field: str) -> str:
    """
    The currency selected in the money picker for `field`: the settings form's,
    or the first inline row's (`policy-0-...`), not the inline's empty template.
    """
    selects = re.findall(
        r'<select[^>]*name="(?:[a-z_]+-0-)?' + re.escape(field) + r'_1"[^>]*>(.*?)</select>',
        html,
        re.S,
    )
    assert len(selects) == 1, f"expected one currency picker for {field}"
    picked = re.findall(r'<option value="([A-Z]{3})"[^>]*\bselected\b', selects[0])
    assert len(picked) == 1, f"expected one selected currency for {field}"
    return picked[0]


def _currency_check():
    checks = readiness_service.store_readiness()["checks"]
    found = [c for c in checks if c["key"] == "limit_currency"]
    return found[0] if found else None


# --------------------------------------------------------------------------- #
# Money pickers
# --------------------------------------------------------------------------- #


class TestMoneyPickersStartOnTheStoreCurrency:
    def test_empty_store_limits_start_on_the_store_currency(self, merchant, store_currency):
        AgenticSettings.get_settings()

        html = merchant.get(SETTINGS_PAGE).content.decode()

        for field in STORE_LIMITS:
            assert _picked_currency(html, field) == "EUR", field

    def test_store_limit_already_set_keeps_its_own_currency(self, merchant, store_currency):
        _set_store(default_max_order_amount=Money("10.00", "GBP"))

        html = merchant.get(SETTINGS_PAGE).content.decode()

        assert _picked_currency(html, "default_max_order_amount") == "GBP"
        assert _picked_currency(html, "default_daily_spend_cap") == "EUR"

    def test_empty_assistant_caps_start_on_the_store_currency(self, merchant, store_currency):
        agent = _agent("kid-empty")

        resp = merchant.get(f"/en/admin/agentic/agentidentity/{agent.pk}/change/")

        assert resp.status_code == 200
        html = resp.content.decode()
        assert _picked_currency(html, "max_order_amount") == "EUR"
        assert _picked_currency(html, "daily_spend_cap") == "EUR"

    def test_assistant_cap_already_set_keeps_its_own_currency(self, merchant, store_currency):
        agent = _agent("kid-set", daily_spend_cap=Money("30.00", "USD"))

        html = merchant.get(f"/en/admin/agentic/agentidentity/{agent.pk}/change/").content.decode()

        assert _picked_currency(html, "daily_spend_cap") == "USD"
        assert _picked_currency(html, "max_order_amount") == "EUR"


# --------------------------------------------------------------------------- #
# Readiness panel
# --------------------------------------------------------------------------- #


class TestReadinessFlagsLimitsInAnotherCurrency:
    def test_no_currency_check_while_no_limit_is_set(self, site_settings):
        _agent("kid-uncapped")

        assert _currency_check() is None

    def test_limits_in_the_store_currency_pass(self, store_currency):
        _set_store(store_daily_spend_cap=Money("500.00", "EUR"))
        _agent("kid-eur", max_order_amount=Money("50.00", "EUR"))

        check = _currency_check()

        assert check["ok"] is True
        assert check["hint"] == ""

    @pytest.mark.parametrize("field", STORE_LIMITS)
    def test_store_limit_in_another_currency_is_flagged(self, store_currency, field):
        _set_store(**{field: Money("100.00", "USD")})

        check = _currency_check()

        assert check["ok"] is False
        assert "A spending limit on this page is not in EUR." in check["hint"]
        assert "Orders are refused while a limit is in another currency." in check["hint"]
        assert "assistant" not in check["hint"]

    def test_says_how_many_assistants_have_a_cap_in_another_currency(self, store_currency):
        _agent("kid-1", max_order_amount=Money("10.00", "USD"))
        _agent("kid-2", daily_spend_cap=Money("10.00", "GBP"))
        _agent(
            "kid-3", max_order_amount=Money("10.00", "USD"), daily_spend_cap=Money("9.00", "USD")
        )
        _agent("kid-ok", max_order_amount=Money("10.00", "EUR"))
        _agent("kid-uncapped")

        check = _currency_check()

        assert check["ok"] is False
        assert "3 assistants have a limit in another currency." in check["hint"]
        assert "on this page" not in check["hint"]

    def test_one_assistant_with_a_cap_in_another_currency_is_named_in_the_singular(
        self, store_currency
    ):
        _agent("kid-1", max_order_amount=Money("10.00", "USD"))

        assert "1 assistant has a limit in another currency." in _currency_check()["hint"]

    def test_a_cap_in_the_store_currency_next_to_one_in_another_is_still_flagged(
        self, store_currency
    ):
        _agent(
            "kid-mixed",
            max_order_amount=Money("10.00", "EUR"),
            daily_spend_cap=Money("50.00", "USD"),
        )

        assert "1 assistant has a limit" in _currency_check()["hint"]

    def test_verified_assistants_caps_are_not_flagged(self, store_currency):
        # A verified assistant's caps aren't applied, so their currency can't refuse anything.
        _agent(
            "kid-verified",
            trust=AgentIdentity.TRUST_VERIFIED,
            max_order_amount=Money("10.00", "USD"),
        )
        _set_store(store_daily_spend_cap=Money("500.00", "EUR"))

        check = _currency_check()

        assert check["ok"] is True

    def test_store_and_assistant_mismatches_are_both_reported(self, store_currency):
        _set_store(default_daily_spend_cap=Money("100.00", "USD"))
        _agent("kid-1", max_order_amount=Money("10.00", "USD"))
        _agent("kid-2", max_order_amount=Money("10.00", "USD"))

        hint = _currency_check()["hint"]

        assert "A spending limit on this page is not in EUR." in hint
        assert "2 assistants have a limit in another currency." in hint
        assert hint.endswith("Set limits in EUR.")

    def test_settings_page_shows_the_currency_warning(self, merchant, store_currency):
        _set_store(store_daily_spend_cap=Money("100.00", "USD"))
        _agent("kid-1", max_order_amount=Money("10.00", "USD"))

        html = merchant.get(SETTINGS_PAGE).content.decode()

        assert "Spending limits are in your store&#x27;s currency" in html
        assert "1 assistant has a limit in another currency." in html
        assert "A spending limit on this page is not in EUR." in html
