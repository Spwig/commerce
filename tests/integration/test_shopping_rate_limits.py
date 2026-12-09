"""
Guests behind one address, such as an office or a club, can shop at the same time.

They shared 60 requests a minute. A page that waits for a payment alone makes 30.
"""

from types import SimpleNamespace

import pytest
from django.core.cache import cache
from django.urls import resolve
from rest_framework.test import APIClient

from core.api.throttling import (
    BROWSING_THROTTLES,
    CHECKOUT_ACTION_THROTTLES,
    SHOPPING_THROTTLES,
    BrowsingBurstThrottle,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.checkout]


@pytest.fixture(autouse=True)
def _fresh_limits():
    cache.clear()
    yield
    cache.clear()


def test_several_guests_at_one_address_can_shop(site_settings):
    guests = [APIClient() for _ in range(4)]
    answers = [guest.get("/api/cart/").status_code for guest in guests for _ in range(30)]
    assert set(answers) == {200}


@pytest.mark.parametrize(
    ("path", "data"),
    [
        ("/api/cart/apply-voucher/", {"code": "GUESS"}),
        ("/api/checkout/tenders/gift-card/", {"code": "GUESS"}),
        ("/api/checkout/contact/", {}),
        ("/api/checkout/complete/", {}),
    ],
)
def test_trying_codes_and_creating_things_has_a_lower_limit(site_settings, path, data):
    guest = APIClient()
    answers = [guest.post(path, data, format="json").status_code for _ in range(61)]
    assert 429 not in answers[:60]
    assert answers[60] == 429


@pytest.mark.parametrize(
    "path",
    [
        "/api/cart/get/",
        "/api/cart/update/",
        "/api/cart/remove/",
        "/api/payments/intents/6f9619ff-8b86-d011-b42d-00cf4fc964ff/",
    ],
)
def test_the_other_shopping_requests_have_the_same_limits(path):
    assert resolve(path).func.cls.throttle_classes == SHOPPING_THROTTLES


@pytest.mark.parametrize("action", ["", "confirm/", "cancel/"])
def test_paying_has_the_lower_limit(action):
    """It is what stolen card numbers are tried with."""
    payment = "6f9619ff-8b86-d011-b42d-00cf4fc964ff/" if action else ""
    view = resolve(f"/api/payments/intents/{payment}{action}").func.cls
    assert view.throttle_classes == CHECKOUT_ACTION_THROTTLES


def test_looking_at_pages_does_not_use_up_what_a_customer_needs_to_pay(site_settings):
    """Every page asks for announcements, and that counted towards the same 60 requests."""
    neighbour, customer = APIClient(), APIClient()
    for _ in range(65):
        assert neighbour.get("/api/announcements/active/").status_code == 200
        neighbour.get("/api/messages/contact/subjects/")  # has the general limit
    for path in ("/api/cart/apply-voucher/", "/api/payments/intents/"):
        assert customer.post(path, {"code": "X"}, format="json").status_code != 429


@pytest.mark.parametrize(
    "path",
    [
        "/api/catalog/products/",
        "/api/catalog/categories/",
        "/api/catalog/collections/",
        "/api/search/autocomplete/?q=tea",
        "/api/search/settings/",
        "/api/store/info/",
        "/api/announcements/active/",
        "/api/geoip/v1/countries/",
        "/api/blog/posts/",
    ],
)
def test_several_guests_at_one_address_can_browse(site_settings, path):
    """About 20 product pages of a headless storefront in a minute, and the next was empty."""
    guest = APIClient()
    assert 429 not in {guest.get(path).status_code for _ in range(65)}


def test_every_public_catalog_and_store_read_has_the_browsing_limits():
    for path in ("/api/catalog/filters/", "/api/catalog/products/tea/availability/", "/api/store/"):
        assert resolve(path).func.cls.throttle_classes == BROWSING_THROTTLES, path


@pytest.mark.parametrize(("method", "browsing"), [("GET", True), ("POST", False)])
def test_writing_a_review_keeps_its_own_limit(method, browsing):
    view = resolve("/api/catalog/reviews/").func.cls()
    view.request = SimpleNamespace(method=method)
    assert (BrowsingBurstThrottle in map(type, view.get_throttles())) is browsing
