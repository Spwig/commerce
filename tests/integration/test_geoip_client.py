"""Asking the GeoIP service where a visitor is, without making visitors wait for it."""

from types import SimpleNamespace

import pytest
import requests
from django.core.cache import cache

from geoip.client import GeoIPClient
from geoip.providers.spwig import SpwigProvider

pytestmark = pytest.mark.django_db

SINGAPORE = {"country_code": "SG", "country_name": "Singapore"}


@pytest.fixture
def service(monkeypatch, settings):
    """The GeoIP service: answers with ``status``, and remembers the requests."""
    settings.GEOIP_JWT_SECRET_KEY = settings.GEOCODER_JWT_SECRET_KEY = ""
    cache.clear()
    service = SimpleNamespace(status=200, requests=[], error=None)

    def post(session, url, json=None, timeout=None, **kwargs):
        service.requests.append(
            SimpleNamespace(ip=json["ip"], auth=session.headers.get("Authorization"), wait=timeout)
        )
        if service.error:
            raise service.error
        status = service.status.pop(0) if isinstance(service.status, list) else service.status
        return SimpleNamespace(
            status_code=status, json=lambda: SINGAPORE, headers={"Retry-After": "60"}, text=""
        )

    monkeypatch.setattr(requests.Session, "post", post)
    yield service
    cache.clear()


def test_a_store_without_a_key_asks_without_a_token(service):
    assert GeoIPClient().lookup_ip("203.0.113.1") == SINGAPORE
    assert service.requests[0].auth is None


def test_a_token_of_an_older_version_is_not_used(service):
    client = GeoIPClient()
    cache.set(f"geoip:jwt_token:{client.merchant_id}", "signed-with-the-secret-key")
    client.lookup_ip("fe80::1%<any text>")
    assert GeoIPClient().session.headers.get("Authorization") is None
    assert service.requests[0].ip == "fe80::1"


def test_the_stores_own_secret_key_is_not_used_to_sign(service, settings, monkeypatch):
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: SimpleNamespace(status_code=503))
    provider = SpwigProvider()
    provider.initialize()
    assert not provider.client.jwt_secret
    assert provider.client.timeout <= 3


def test_an_old_token_is_renewed_once(service, settings):
    settings.GEOIP_JWT_SECRET_KEY = "x" * 64
    service.status = [401, 200]
    assert GeoIPClient().lookup_ip("203.0.113.1") == SINGAPORE
    assert len(service.requests) == 2


@pytest.mark.parametrize(
    ("status", "error", "asked"),
    [(401, None, 2), (403, None, 1), (503, None, 1), (200, requests.Timeout("slow"), 1)],
)
def test_the_next_visitors_do_not_wait_for_a_service_that_does_not_help(
    service, status, error, asked
):
    service.status, service.error = status, error
    client = GeoIPClient()
    for number in range(5):
        assert client.lookup_ip(f"203.0.113.{number}") is None
    assert len(service.requests) == asked


def test_an_unknown_address_does_not_stop_the_others(service):
    service.status = [404, 200]
    client = GeoIPClient()
    assert client.lookup_ip("203.0.113.1") is None
    assert client.lookup_ip("203.0.113.2") == SINGAPORE
