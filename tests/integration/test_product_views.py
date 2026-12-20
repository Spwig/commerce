"""Looking at a product through the API: counted, remembered, and nothing else."""

from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.contrib.sessions.models import Session
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient

from catalog.models import Product, ProductTag
from core.tasks import delete_expired_sessions
from core.visitor_session import delete_expired_sessions as delete_in_batches
from search.cache import current_generation
from search.models import SearchEngine
from search.services.search_service import SearchService

pytestmark = pytest.mark.django_db

BROWSERS = [
    {"HTTP_SEC_FETCH_SITE": "same-origin"},
    # Without HTTPS, browsers leave Sec-Fetch-Site out
    {"HTTP_ORIGIN": "http://testserver"},
    {"HTTP_REFERER": "http://testserver/products/"},
]
# No cookie can come back from these
OTHERS = [
    {},
    {"HTTP_SEC_FETCH_SITE": "cross-site", "HTTP_ORIGIN": "https://storefront.example.com"},
    {"HTTP_SEC_FETCH_SITE": "same-site", "HTTP_REFERER": "http://testserver/"},
    {"HTTP_ORIGIN": "http://storefront.example.com"},
    {"HTTP_ORIGIN": "null"},
    {"HTTP_REFERER": "https://[broken/"},
]


def _url(product, suffix=""):
    return f"/api/catalog/products/{product.slug}/{suffix}"


def test_a_view_is_counted(simple_product):
    # Someone else's view arrives between reading the product and counting this one
    Product.objects.filter(pk=simple_product.pk).update(views_count=7)
    assert APIClient().get(_url(simple_product)).status_code == 200
    simple_product.refresh_from_db()
    assert simple_product.views_count == 8

    response = APIClient().post(_url(simple_product, "track_view/"))
    assert response.json() == {"success": True, "views_count": 9}


def test_a_view_is_not_a_change_of_the_product(simple_product):
    generation = current_generation()
    with (
        patch("webhooks.services.trigger_webhook") as webhook,
        patch.object(type(cache), "delete_pattern", create=True) as scan,
    ):
        APIClient().get(_url(simple_product))
        APIClient().post(_url(simple_product, "track_view/"))
    webhook.assert_not_called()
    scan.assert_not_called()
    assert current_generation() == generation


def test_changing_a_product_renews_search_without_reading_the_whole_cache(simple_product):
    def found():
        results = SearchService().autocomplete("Widget", engine_slug=engine.slug)
        return [item["name"] for item in results["products"]]

    engine = SearchEngine.objects.get_or_create(slug="shop", defaults={"name": "Shop"})[0]
    assert found() == ["Test Widget A"]
    Product.objects.filter(pk=simple_product.pk).update(name="Widget with a new name")
    assert found() == ["Test Widget A"], "the second search should come from the cache"

    with patch.object(type(cache), "delete_pattern", create=True) as scan:
        Product.objects.get(pk=simple_product.pk).save()
    scan.assert_not_called()
    assert found() == ["Widget with a new name"]


@pytest.mark.parametrize("headers", OTHERS)
def test_whoever_cannot_keep_a_cookie_leaves_no_session(simple_product, headers):
    response = APIClient().get(_url(simple_product), **headers)
    assert response.status_code == 200
    assert "sessionid" not in response.cookies
    assert Session.objects.count() == 0


@pytest.mark.parametrize("headers", BROWSERS)
def test_a_browser_gets_its_recently_viewed_products(simple_product, headers):
    client = APIClient()
    assert "sessionid" in client.get(_url(simple_product), **headers).cookies
    # From now on the cookie is enough
    client.get(_url(simple_product))
    assert client.session["recently_viewed"] == [simple_product.pk]
    data = client.get("/api/catalog/products/recently_viewed/").json()
    assert [item["id"] for item in data] == [simple_product.pk]


def test_expired_sessions_are_deleted_and_current_ones_stay():
    now = timezone.now()
    for number in range(7):
        Session.objects.create(
            session_key=f"old{number}", session_data="", expire_date=now - timedelta(days=1)
        )
    Session.objects.create(session_key="current", session_data="", expire_date=now + timedelta(1))
    assert delete_in_batches(batch_size=3) == 7
    assert delete_expired_sessions() == 0
    assert list(Session.objects.values_list("session_key", flat=True)) == ["current"]


@pytest.fixture
def three_products(simple_product):
    """One at the normal price, one on sale now, one whose sale is over but tagged."""

    def copy(slug, **fields):
        product = Product.objects.get(pk=simple_product.pk)
        product.pk, product.slug, product.sku, product.name = None, slug, slug.upper(), slug
        for name, value in fields.items():
            setattr(product, name, value)
        product.save()
        return product

    now = timezone.now()
    copy("reduced", sale_type="percentage_off", sale_value=Decimal("50"))
    over = copy(
        "tagged",
        sale_type="percentage_off",
        sale_value=Decimal("50"),
        sale_end_date=now - timedelta(days=1),
    )
    over.tags.add(ProductTag.objects.create(name="Clearance 2026", slug="clearance-2026"))
    # A second matching tag must not list the product twice
    over.tags.add(ProductTag.objects.create(name="Winter sale", slug="winter-sale"))


def test_on_sale_lists_products_whose_sale_is_active(three_products):
    body = APIClient().get("/api/catalog/products/on-sale/").json()
    assert [item["slug"] for item in body["data"]] == ["reduced"]
    assert body["count"] == 1


def test_clearance_lists_reduced_and_tagged_products_cheapest_first(three_products):
    body = APIClient().get("/api/catalog/products/clearance/").json()
    assert [item["slug"] for item in body["data"]] == ["reduced", "tagged"]
