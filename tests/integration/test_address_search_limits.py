"""
Visitors can't use up the store's address search.

Every question the store's address endpoints pass on costs the store's quota at the hosted
address service, which all its customers share. Each visitor address (REMOTE_ADDR) may ask a
limited number of times a minute, per endpoint. New questions passed on are kept below the
store's per-minute limit at the service; visitors who aren't signed in share half its daily
quota; and each visitor address and each signed-in customer has an hourly budget. While the
service says the store is over its limit, the endpoints say how long to wait instead of
answering with an empty list.

The hosted service is faked at the HTTP transport, so the store's client runs as it does in a
store. Time is fixed for the rate limiters, so a minute or an hour can't end mid-test.
"""

import json
from types import SimpleNamespace

import httpx
import pytest
from django.core.cache import cache
from django.test import Client

from address_autocomplete import views as address_views
from address_autocomplete.services import AutocompleteClient
from tests.factories import UserFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

AUTOCOMPLETE = "/api/address/autocomplete/"
NORMALIZE = "/api/address/normalize/"
VALIDATE = "/api/address/validate/"
REVERSE = "/api/address/reverse/"
HEALTH = "/api/address/health/"

# Addresses set aside for documentation, so no real visitor is named
VISITOR = "203.0.113.10"
OTHER_VISITOR = "203.0.113.11"

# Ten minutes into an hour
FROZEN_NOW = 1_900_000_000 // 3600 * 3600 + 600
SECONDS_TO_NEXT_HOUR = 3000
SECONDS_TO_NEXT_DAY = 86400 - FROZEN_NOW % 86400

# Budgets no test here reaches, unless it sets its own
UNREACHED = {
    "tier_limits": {"per_minute": 100_000, "per_day": None},
    "calls_per_visitor_per_hour": 100_000,
    "calls_per_customer_per_hour": 100_000,
}


class FakeAddressService:
    """The hosted address service, as the store's HTTP client sees it."""

    def __init__(self):
        self.calls = []
        self.answer = None  # An httpx.Response to give instead of a normal answer

    def handle(self, request):
        self.calls.append(request)
        if self.answer is not None:
            return self.answer
        path = request.url.path
        if path.endswith("/autocomplete"):
            query = json.loads(request.content)["query"]
            suggestion = {
                "label": f"{query}, Singapore",
                "components": {},
                "centroid": {"lat": 1.3, "lon": 103.8},
            }
            return httpx.Response(200, json={"suggestions": [suggestion]})
        if path.endswith("/normalize"):
            return httpx.Response(200, json={"normalized": "1 ORCHARD ROAD", "components": {}})
        if path.endswith("/validate"):
            return httpx.Response(200, json={"valid": True, "normalized": {}})
        if path.endswith("/reverse"):
            return httpx.Response(200, json={"address": "1 Orchard Road"})
        return httpx.Response(200, json={"status": "healthy"})


@pytest.fixture
def address_service(monkeypatch, settings):
    """The store's address client, talking to a fake address service."""
    cache.clear()
    monkeypatch.setattr("django_ratelimit.core.time", SimpleNamespace(time=lambda: FROZEN_NOW))
    monkeypatch.setattr(
        "address_autocomplete.services.time",
        SimpleNamespace(time=lambda: FROZEN_NOW),
        raising=False,
    )
    settings.GEOCODER_JWT_SECRET_KEY = ""

    base_config = dict(settings.ADDRESS_AUTOCOMPLETE_CONFIG)

    def install(**budgets):
        settings.ADDRESS_AUTOCOMPLETE_CONFIG = {**base_config, **UNREACHED, **budgets}
        fake = FakeAddressService()
        client = AutocompleteClient()
        client.client = httpx.Client(transport=httpx.MockTransport(fake.handle))
        monkeypatch.setattr(client, "_is_service_available", lambda: True)
        monkeypatch.setattr(address_views, "_autocomplete_client", client)
        return fake

    service = install()
    service.install = install
    yield service
    cache.clear()


def _suggest(client, query, visitor=VISITOR, **extra):
    return client.get(AUTOCOMPLETE, {"q": query}, REMOTE_ADDR=visitor, **extra)


def _ask(client, endpoint, n, visitor=VISITOR, **extra):
    """Ask ``endpoint`` the way the storefront does; ``n`` makes each question new."""
    if endpoint == NORMALIZE:
        return client.post(
            NORMALIZE,
            json.dumps({"address": f"{n} Orchard Road"}),
            content_type="application/json",
            REMOTE_ADDR=visitor,
            **extra,
        )
    if endpoint == VALIDATE:
        query = {"address1": f"{n} Orchard Road", "city": "Singapore"}
        query.update({"postal_code": "238801", "country": "SG"})
        return client.get(VALIDATE, query, REMOTE_ADDR=visitor, **extra)
    if endpoint == REVERSE:
        return client.get(REVERSE, {"lat": 1.3 + n / 1000, "lon": 103.8}, REMOTE_ADDR=visitor)
    return _suggest(client, f"{n} Orchard Road", visitor, **extra)


# ---------------------------------------------------------------------------
# Per visitor
# ---------------------------------------------------------------------------


def test_a_visitor_gets_sixty_address_suggestions_a_minute(client, address_service):
    for n in range(60):
        assert _suggest(client, f"{n} Orchard Road").status_code == 200, n

    refused = _suggest(client, "60 Orchard Road")

    assert refused.status_code == 429
    assert refused["Retry-After"] == "60"
    assert refused.json()["error"] == "rate_limited"
    assert len(address_service.calls) == 60  # The refused question cost the store nothing


def test_one_visitor_using_up_their_limit_leaves_other_visitors_served(client, address_service):
    for n in range(61):
        _suggest(client, f"{n} Orchard Road")
    assert _suggest(client, "61 Orchard Road").status_code == 429

    other = _suggest(client, "62 Orchard Road", visitor=OTHER_VISITOR)

    assert other.status_code == 200
    assert other.json()["suggestions"][0]["label"] == "62 Orchard Road, Singapore"


def test_x_forwarded_for_does_not_change_the_visitors_bucket(client, address_service):
    for n in range(60):
        response = _suggest(client, f"{n} Orchard Road", HTTP_X_FORWARDED_FOR=f"198.51.100.{n}")
        assert response.status_code == 200, n

    refused = _suggest(client, "60 Orchard Road", HTTP_X_FORWARDED_FOR="198.51.100.200")

    assert refused.status_code == 429


@pytest.mark.parametrize("endpoint", [NORMALIZE, VALIDATE, REVERSE])
def test_a_visitor_gets_twenty_of_the_other_address_answers_a_minute(
    client, address_service, endpoint
):
    for n in range(20):
        assert _ask(client, endpoint, n).status_code == 200, n
    calls = len(address_service.calls)

    refused = _ask(client, endpoint, 20)

    assert refused.status_code == 429
    assert refused["Retry-After"] == "60"
    assert len(address_service.calls) == calls


def test_each_address_endpoint_counts_its_own_requests(client, address_service):
    for n in range(21):
        _ask(client, NORMALIZE, n)
    assert _ask(client, NORMALIZE, 21).status_code == 429

    assert _ask(client, AUTOCOMPLETE, 1).status_code == 200
    assert _ask(client, VALIDATE, 1).status_code == 200
    assert _ask(client, REVERSE, 1).status_code == 200


def test_normalize_still_takes_requests_without_a_csrf_token(address_service):
    browserless = Client(enforce_csrf_checks=True)

    response = _ask(browserless, NORMALIZE, 1)

    assert response.status_code == 200
    assert response.json()["normalized"] == "1 ORCHARD ROAD"


# ---------------------------------------------------------------------------
# Across the whole store, for visitors who aren't signed in
# ---------------------------------------------------------------------------


def _signed_in_client(days_old=2):
    """A customer signed in to an account opened ``days_old`` days ago."""
    from datetime import timedelta

    from django.utils import timezone

    user = UserFactory()
    type(user).objects.filter(pk=user.pk).update(
        date_joined=timezone.now() - timedelta(days=days_old)
    )
    signed_in = Client()
    signed_in.force_login(user, backend="django.contrib.auth.backends.ModelBackend")
    return signed_in


def test_anonymous_visitors_share_half_the_daily_quota(client, address_service):
    service = address_service.install(tier_limits={"per_minute": 100_000, "per_day": 6})
    for n, visitor in enumerate(("203.0.113.21", "203.0.113.22", "203.0.113.23")):
        assert _suggest(client, f"{n} Orchard Road", visitor=visitor).status_code == 200

    refused = _suggest(client, "3 Orchard Road", visitor="203.0.113.24")

    assert refused.status_code == 429
    assert refused["Retry-After"] == str(SECONDS_TO_NEXT_DAY)
    assert refused.json()["error"] == "busy"
    assert len(service.calls) == 3


def test_answers_already_cached_are_given_once_the_allowance_is_used(client, address_service):
    service = address_service.install(tier_limits={"per_minute": 100_000, "per_day": 4})
    _suggest(client, "0 Orchard Road", visitor="203.0.113.21")
    _suggest(client, "1 Orchard Road", visitor="203.0.113.22")
    assert _suggest(client, "2 Orchard Road", visitor="203.0.113.23").status_code == 429

    cached = _suggest(client, "0 Orchard Road", visitor="203.0.113.24")

    assert cached.status_code == 200
    assert cached.json()["suggestions"][0]["label"] == "0 Orchard Road, Singapore"
    assert len(service.calls) == 2


def test_signed_in_customers_keep_the_rest_of_the_daily_quota(client, address_service):
    # Half of 4 a day for visitors who aren't signed in
    service = address_service.install(tier_limits={"per_minute": 100_000, "per_day": 4})
    for n in range(2):
        assert (
            _suggest(client, f"{n} Orchard Road", visitor=f"203.0.113.{21 + n}").status_code == 200
        )
    assert _suggest(client, "2 Orchard Road", visitor="203.0.113.23").status_code == 429

    signed_in = _suggest(_signed_in_client(), "2 Orchard Road", visitor="203.0.113.23")

    assert signed_in.status_code == 200
    assert signed_in.json()["suggestions"][0]["label"] == "2 Orchard Road, Singapore"
    assert len(service.calls) == 3


def test_checking_an_address_lets_the_customer_go_on_once_the_allowance_is_used(
    client, address_service
):
    service = address_service.install(tier_limits={"per_minute": 100_000, "per_day": 2})
    assert _suggest(client, "0 Orchard Road", visitor="203.0.113.21").status_code == 200

    response = _ask(client, VALIDATE, 1, visitor="203.0.113.22")

    assert response.status_code == 200
    assert response.json()["valid"] is True
    assert len(service.calls) == 1


def test_the_store_keeps_its_calls_under_the_services_per_minute_limit(address_service):
    # 90% of 5 a minute: 4, whoever asks
    service = address_service.install(tier_limits={"per_minute": 5, "per_day": None})
    askers = [Client(), Client(), _signed_in_client(), _signed_in_client(), Client()]
    answers = [
        _suggest(asker, f"{n} Orchard Road", visitor=f"203.0.113.{30 + n}")
        for n, asker in enumerate(askers)
    ]

    assert [answer.status_code for answer in answers] == [200, 200, 200, 200, 429]
    assert answers[-1]["Retry-After"] == str(60 - FROZEN_NOW % 60)
    assert len(service.calls) == 4


def test_a_visitor_address_has_an_hourly_budget_of_new_questions(client, address_service):
    service = address_service.install(calls_per_visitor_per_hour=2)
    assert _suggest(client, "0 Orchard Road").status_code == 200
    assert _suggest(client, "1 Orchard Road").status_code == 200

    refused = _suggest(client, "2 Orchard Road")

    assert refused.status_code == 429
    assert refused["Retry-After"] == str(SECONDS_TO_NEXT_HOUR)
    assert _suggest(client, "0 Orchard Road").status_code == 200  # Cached
    assert _suggest(client, "2 Orchard Road", visitor=OTHER_VISITOR).status_code == 200
    assert len(service.calls) == 3


def test_a_signed_in_customer_has_an_hourly_budget_of_their_own(address_service):
    service = address_service.install(calls_per_customer_per_hour=2)
    customer = _signed_in_client()
    for n in range(2):
        assert (
            _suggest(customer, f"{n} Orchard Road", visitor=f"203.0.113.{40 + n}").status_code
            == 200
        )

    refused = _suggest(customer, "2 Orchard Road", visitor="203.0.113.42")
    other = _suggest(_signed_in_client(), "2 Orchard Road", visitor="203.0.113.43")

    assert refused.status_code == 429
    assert other.status_code == 200
    assert len(service.calls) == 3


def test_budgets_follow_the_stores_tier_at_the_service(settings):
    from address_autocomplete.services import tier_limits
    from core.hosted_services import tiers, usage

    cache.clear()
    settings.ADDRESS_AUTOCOMPLETE_CONFIG = {
        key: value
        for key, value in settings.ADDRESS_AUTOCOMPLETE_CONFIG.items()
        if key != "tier_limits"
    }
    # Not known yet: the Community tier's limits
    assert tier_limits() == {"per_minute": 20, "per_day": 500}

    cache.set(usage.CACHE_KEY, {"geocoder": {"tier": "pro"}})
    assert tier_limits() == {"per_minute": 200, "per_day": 10000}

    # The limits the update server publishes come first
    cache.set(
        tiers.CACHE_KEY,
        {"services": {"geocoder": {"pro": {"per_minute": 300, "per_day": None}}}},
    )
    assert tier_limits() == {"per_minute": 300, "per_day": None}
    cache.clear()


def test_addresses_in_one_ipv6_64_count_as_one_visitor(client, address_service):
    address_service.install(calls_per_visitor_per_hour=2)
    for n, visitor in enumerate(("2001:db8:1:2::1", "2001:db8:1:2::2")):
        assert _suggest(client, f"{n} Orchard Road", visitor=visitor).status_code == 200

    rotated = _suggest(client, "2 Orchard Road", visitor="2001:db8:1:2:ffff:ffff:ffff:3")
    elsewhere = _suggest(client, "2 Orchard Road", visitor="2001:db8:1:3::1")

    assert rotated.status_code == 429
    assert elsewhere.status_code == 200


def test_accounts_less_than_a_day_old_count_as_visitors(client, address_service):
    # Half of 4 a day for visitors who aren't signed in, and new accounts with them
    address_service.install(tier_limits={"per_minute": 100_000, "per_day": 4})
    for n in range(2):
        _suggest(client, f"{n} Orchard Road", visitor=f"203.0.113.{50 + n}")

    new_account = _suggest(_signed_in_client(days_old=0), "2 Orchard Road", "203.0.113.52")
    old_account = _suggest(_signed_in_client(days_old=2), "2 Orchard Road", "203.0.113.53")

    assert new_account.status_code == 429
    assert old_account.status_code == 200


# ---------------------------------------------------------------------------
# The store's own lookups
# ---------------------------------------------------------------------------


def _order(n):
    return SimpleNamespace(
        id=n,
        shipping_address1=f"{n} Orchard Road",
        shipping_city="Singapore",
        shipping_state="",
        shipping_postal_code="238801",
        shipping_country="SG",
    )


@pytest.fixture
def store_lookup(monkeypatch):
    """Geocode an order the way choosing its warehouse does, through the store's client."""
    from catalog.services.fulfillment import FulfillmentService

    monkeypatch.setattr(
        "address_autocomplete.services.AutocompleteClient",
        lambda *args, **kwargs: address_views._autocomplete_client,
    )
    return FulfillmentService()._geocode_order_address


def test_visitors_using_up_their_share_dont_stop_the_stores_own_lookups(
    client, address_service, store_lookup
):
    service = address_service.install(tier_limits={"per_minute": 100_000, "per_day": 2})
    assert _suggest(client, "0 Orchard Road", visitor="203.0.113.21").status_code == 200
    assert _suggest(client, "1 Orchard Road", visitor="203.0.113.22").status_code == 429

    assert store_lookup(_order(5)) == (1.3, 103.8)
    assert len(service.calls) == 2


def test_visitors_stop_at_their_share_of_the_day_while_the_store_still_looks_up(
    client, address_service, store_lookup
):
    # Of 10 a day: 8 for visitors and customers together, 5 of them for visitors who
    # aren't signed in; the rest for the store's own lookups
    service = address_service.install(tier_limits={"per_minute": 100_000, "per_day": 10})
    anonymous = [
        _suggest(client, f"{n} Orchard Road", visitor=f"203.0.113.{60 + n}").status_code
        for n in range(6)
    ]
    signed_in = [
        _suggest(_signed_in_client(), f"{n} Orchard Road", visitor=f"203.0.113.{70 + n}")
        for n in range(6, 10)
    ]

    assert anonymous == [200] * 5 + [429]
    assert [answer.status_code for answer in signed_in] == [200, 200, 200, 429]
    assert store_lookup(_order(99)) == (1.3, 103.8)
    assert len(service.calls) == 9


def test_order_lookups_have_their_own_part_of_the_day_apart_from_visitors(
    client, address_service, store_lookup
):
    # Of 10 a day, 2 are the store's own
    service = address_service.install(tier_limits={"per_minute": 100_000, "per_day": 10})

    found = [store_lookup(_order(n)) for n in range(3)]
    visitor = _suggest(client, "9 Orchard Road", visitor="203.0.113.90")

    assert found == [(1.3, 103.8), (1.3, 103.8), None]
    assert visitor.status_code == 200
    assert len(service.calls) == 3


def test_the_stores_own_lookups_stay_under_its_per_minute_limit(address_service, store_lookup):
    # 90% of 3 a minute: 2
    service = address_service.install(tier_limits={"per_minute": 3, "per_day": None})

    found = [store_lookup(_order(n)) for n in range(3)]

    assert found == [(1.3, 103.8), (1.3, 103.8), None]
    assert len(service.calls) == 2


def test_a_lookup_without_an_answer_is_tried_again_later(address_service, store_lookup):
    service = address_service.install(tier_limits={"per_minute": 2, "per_day": None})
    assert store_lookup(_order(1)) == (1.3, 103.8)
    assert store_lookup(_order(2)) is None  # Over this minute's budget

    cache.delete_pattern("address_autocomplete:calls:*")  # The next minute

    assert store_lookup(_order(2)) == (1.3, 103.8)
    assert len(service.calls) == 2


# ---------------------------------------------------------------------------
# When the service says the store is over its limit
# ---------------------------------------------------------------------------


def test_service_over_limit_tells_visitors_how_long_to_wait(client, address_service):
    address_service.answer = httpx.Response(429, headers={"Retry-After": "120"}, json={})

    first = _suggest(client, "1 Orchard Road")

    assert first.status_code == 429
    assert first["Retry-After"] == "120"
    assert first.json()["suggestions"] == []

    # Nobody asks the service again until it said to; every visitor is told the same wait
    address_service.answer = None
    second = _suggest(client, "2 Orchard Road", visitor=OTHER_VISITOR)

    assert second.status_code == 429
    assert second["Retry-After"] == "120"
    assert len(address_service.calls) == 1


def test_address_health_check_does_not_ask_the_service(client, address_service):
    response = client.get(HEALTH, REMOTE_ADDR=VISITOR)

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert address_service.calls == []


def test_address_service_error_text_is_not_passed_to_visitors(client, address_service):
    address_service.answer = httpx.Response(500, text="database host db-7 unreachable")

    response = _ask(client, NORMALIZE, 1)

    body = response.content.decode()
    assert response.json()["error"] == "Service error"
    assert "db-7" not in body
    assert "/api/v1/normalize" not in body
