"""
Tests never reach the hosted Spwig services.

The root conftest refuses every request a test makes to the hosted GeoIP, address and update
services, the way the request fails for a store that can't reach them, with a message naming
the host. The first refusal of each endpoint in a run also warns (HostedServiceCallBlocked),
naming the test, so the call can be mocked.

None of these requests leaves this machine: the hosted ones are refused before a connection
is made, and the one that isn't goes to a closed local port.
"""

import asyncio
import uuid
import warnings

import httpx
import pytest
import requests
from django.core.cache import cache

from address_autocomplete.services import AutocompleteClient
from conftest import HOSTED_SERVICE_HOSTS, HostedServiceCallBlocked, _hosted_service_hosts

REFUSAL = "Tests may not reach the hosted service at"


def _somewhere_new(host):
    """A URL on ``host`` no test has asked before: only the first refusal of each warns."""
    return f"https://{host}/guard-check/{uuid.uuid4().hex}"


def _blocked_warnings(caught):
    return [w for w in caught if issubclass(w.category, HostedServiceCallBlocked)]


def test_a_test_reaching_the_geoip_service_gets_hosted_service_call_blocked():
    with pytest.warns(HostedServiceCallBlocked, match=f"{REFUSAL} geoip.spwig.com"):
        with pytest.raises(requests.exceptions.ConnectionError, match=REFUSAL):
            requests.get(_somewhere_new("geoip.spwig.com"), timeout=5)


def test_a_test_reaching_the_update_server_is_refused_like_an_unreachable_store():
    with pytest.warns(HostedServiceCallBlocked, match=f"{REFUSAL} updates.spwig.com"):
        with pytest.raises(requests.exceptions.ConnectionError) as refused:
            requests.Session().post(_somewhere_new("updates.spwig.com"), json={}, timeout=5)

    assert "mock the call" in str(refused.value)


def test_a_test_reaching_the_address_service_with_httpx_is_refused():
    with pytest.warns(HostedServiceCallBlocked, match=f"{REFUSAL} geocoder.spwig.com"):
        with pytest.raises(httpx.ConnectError, match=f"{REFUSAL} geocoder.spwig.com"):
            with httpx.Client(timeout=5) as client:
                client.get(_somewhere_new("geocoder.spwig.com"))


def test_a_test_reaching_a_hosted_service_with_async_httpx_is_refused():
    async def ask():
        async with httpx.AsyncClient(timeout=5) as client:
            await client.get(_somewhere_new("geoip.spwig.com"))

    with pytest.warns(HostedServiceCallBlocked, match=f"{REFUSAL} geoip.spwig.com"):
        with pytest.raises(httpx.ConnectError, match=REFUSAL):
            asyncio.run(ask())


def test_only_the_first_refusal_of_an_endpoint_warns():
    url = _somewhere_new("geoip.spwig.com")

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        for attempt in range(3):
            with pytest.raises(requests.exceptions.ConnectionError, match=REFUSAL):
                requests.get(f"{url}?attempt={attempt}", timeout=5)

    assert len(_blocked_warnings(caught)) == 1


def test_hosts_named_in_settings_are_refused_unless_they_are_this_machine(settings):
    settings.GEOIP_SERVICE_URL = "https://geoip.internal.example/api"
    settings.ADDRESS_AUTOCOMPLETE_URL = "http://localhost:8001"

    hosts = _hosted_service_hosts()

    assert "geoip.internal.example" in hosts
    assert "localhost" not in hosts
    assert hosts >= HOSTED_SERVICE_HOSTS


def test_other_hosts_are_not_refused():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        with pytest.raises(requests.exceptions.ConnectionError) as failed:
            requests.get("http://127.0.0.1:9/", timeout=2)

    assert REFUSAL not in str(failed.value)
    assert _blocked_warnings(caught) == []


@pytest.mark.django_db
def test_the_store_carries_on_when_the_address_service_is_refused(settings):
    settings.ADDRESS_AUTOCOMPLETE_URL = "https://geocoder.spwig.com"
    settings.GEOCODER_JWT_SECRET_KEY = ""
    cache.clear()
    client = AutocompleteClient()
    client._is_service_available = lambda: True

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", HostedServiceCallBlocked)
        result = client.autocomplete(f"{uuid.uuid4().hex[:8]} Orchard Road")

    assert result == {"suggestions": [], "error": "Service error"}
