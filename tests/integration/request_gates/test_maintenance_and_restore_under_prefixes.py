"""Maintenance mode and the restore pause under a market or subpath.

In maintenance mode the admin (sign-in included), the API and webhooks stay
reachable; under a subpath or market they got the maintenance page instead. While
a backup is restored the API and webhooks are paused; ``/nz/api/...`` and
``/nz/webhooks/...`` went through.
"""

import pytest
from django.core.cache import cache

from core.middleware.maintenance import MAINTENANCE_CACHE_KEY, STORE_PAUSED_KEY

pytestmark = pytest.mark.django_db


@pytest.fixture
def maintenance(settings):
    settings.MAINTENANCE_MODE_OVERRIDE = True
    cache.delete(MAINTENANCE_CACHE_KEY)
    yield
    cache.delete(MAINTENANCE_CACHE_KEY)


@pytest.fixture
def restore_in_progress():
    cache.set(STORE_PAUSED_KEY, True, 60)
    yield
    cache.delete(STORE_PAUSED_KEY)


# --- Maintenance mode ---------------------------------------------------------------


def test_admin_sign_in_stays_reachable_in_maintenance_under_a_subpath(subpath, maintenance, client):
    response = client.get("/en/admin/login/")

    assert response.status_code == 200
    assert 'id="login-form"' in response.content.decode()


def test_admin_sign_in_stays_reachable_in_maintenance_under_a_market(market, maintenance, client):
    response = client.get("/nz/en/admin/login/")

    assert response.status_code == 200
    assert 'id="login-form"' in response.content.decode()


@pytest.mark.parametrize("path", ["/api/catalog/products/", "/webhooks/shipping/health/"])
def test_the_api_and_webhooks_stay_reachable_in_maintenance_under_a_subpath(
    subpath, maintenance, client, path
):
    assert client.get(path).status_code == 200


@pytest.mark.parametrize("path", ["/nz/api/catalog/products/", "/nz/webhooks/shipping/health/"])
def test_the_api_and_webhooks_stay_reachable_in_maintenance_under_a_market(
    market, maintenance, client, path
):
    assert client.get(path).status_code == 200


@pytest.mark.parametrize("fixture, path", [("subpath", "/en/"), ("market", "/nz/en/")])
def test_visitors_get_the_maintenance_page_under_a_subpath_or_market(
    request, maintenance, client, fixture, path
):
    request.getfixturevalue(fixture)

    assert client.get(path).status_code == 503


# --- Restore pause ------------------------------------------------------------------


@pytest.mark.parametrize(
    "path",
    [
        "/nz/api/catalog/products/",
        "/nz/webhooks/shipping/health/",
        "/api/catalog/products/",
        "/webhooks/shipping/health/",
    ],
)
def test_a_restore_pauses_the_api_and_webhooks_under_a_market(
    market, restore_in_progress, client, path
):
    response = client.get(path)

    assert response.status_code == 503
    assert response["Retry-After"] == "60"
    assert "being restored" in response.json()["detail"]


@pytest.mark.parametrize("path", ["/nz/api/catalog/products/", "/nz/webhooks/shipping/health/"])
def test_the_api_and_webhooks_answer_under_a_market_when_no_restore_runs(market, client, path):
    assert client.get(path).status_code == 200


def test_pages_that_only_read_stay_open_during_a_restore_under_a_market(
    market, restore_in_progress, client
):
    assert client.get("/nz/en/admin/login/").status_code == 200
