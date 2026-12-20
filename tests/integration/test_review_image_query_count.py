"""Review image links are checked against the store's media locations, looked up
once per request rather than once per image.

The check needs the store's domain (a database row), so looking it up per image
made a page of 20 reviews with 5 pictures each cost 100 extra queries.
"""

import pytest
from django.contrib.sites.models import Site
from django.core.cache import cache
from django.db import connection
from django.template import Context, Template
from django.test import RequestFactory
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from catalog.models import ProductReview
from tests.factories import ProductFactory, UserFactory

pytestmark = pytest.mark.django_db

REVIEWS = 20
IMAGES_PER_REVIEW = 5


@pytest.fixture(autouse=True)
def _store_domain(db):
    cache.clear()
    Site.objects.update_or_create(pk=1, defaults={"domain": "shop.example.com", "name": "Shop"})
    yield
    cache.clear()


def _reviews(category, with_images):
    product = ProductFactory(category=category)
    reviews = []
    for n in range(REVIEWS):
        images = (
            [
                f"https://shop.example.com/media/reviews/{n}-{i}.jpg"
                for i in range(IMAGES_PER_REVIEW)
            ]
            if with_images
            else []
        )
        reviews.append(
            ProductReview.objects.create(
                product=product,
                user=UserFactory(),
                rating=5,
                title="Good",
                comment="Works well.",
                is_approved=True,
                images=images,
            )
        )
    return product, reviews


def _list_queries(product, warm_up_product):
    """Queries to list a product's reviews, measured from the same state every time.

    The first request after the cache is cleared also pays for request-wide setup
    (store settings, sales regions, the visitor's location, platform secrets), and
    how much of that is already cached depends on the tests that ran before. A
    request for a product without reviews pays it first, so only the listing
    itself is counted.
    """
    cache.clear()
    client = APIClient()
    assert (
        client.get("/api/catalog/reviews/", {"product_id": warm_up_product.pk}).status_code == 200
    )
    with CaptureQueriesContext(connection) as queries:
        answer = client.get("/api/catalog/reviews/", {"product_id": product.pk})
    assert answer.status_code == 200
    return len(queries), answer.json()["results"]


def test_review_list_checks_image_links_without_a_query_per_image(site_settings, category):
    plain_product, _ = _reviews(category, with_images=False)
    pictured_product, _ = _reviews(category, with_images=True)
    warm_up_product = ProductFactory(category=category)

    plain, _ = _list_queries(plain_product, warm_up_product)
    pictured, rows = _list_queries(pictured_product, warm_up_product)

    assert sum(len(row["images"]) for row in rows) == REVIEWS * IMAGES_PER_REVIEW
    # One lookup of the store's domain (and its configured domain) for the whole
    # page, not one per image.
    assert pictured - plain <= 3, f"{pictured - plain} extra queries for {REVIEWS} reviews"


def test_review_cards_check_image_links_once_per_render(site_settings, category):
    _, reviews = _reviews(category, with_images=True)
    template = Template(
        "{% load review_tags %}{% for review in reviews %}"
        "{% shown_review_images review as images %}{{ images|length }},"
        "{% endfor %}"
    )
    request = RequestFactory().get("/")
    cache.clear()

    with CaptureQueriesContext(connection) as queries:
        output = template.render(Context({"reviews": reviews, "request": request}))

    assert output.split(",")[:-1] == [str(IMAGES_PER_REVIEW)] * REVIEWS
    assert len(queries) <= 3, f"{len(queries)} queries to check {REVIEWS} reviews' images"
