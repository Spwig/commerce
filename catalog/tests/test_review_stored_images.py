"""Image items stored on reviews before links were checked.

Image links have been checked on write for a while, but items already in the
database (dicts, links to other sites, javascript:) stayed live. Shoppers now
see only what the image rules allow, on the storefront card and in the reviews
API; the merchant still sees every item in the admin, flagged when hidden; and
``check_review_images`` finds the affected reviews.
"""

from io import StringIO

import pytest
from bs4 import BeautifulSoup
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.contrib.sessions.backends.db import SessionStore
from django.contrib.sites.models import Site
from django.core.cache import cache
from django.core.management import call_command
from django.template import engines
from django.test import Client, RequestFactory
from rest_framework.test import APIClient

from catalog.models import ProductReview
from tests.factories import ProductFactory, UserFactory

pytestmark = [pytest.mark.django_db]

MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"
REVIEWS = "/api/catalog/reviews/"

STORE_IMAGE = "http://testserver/media/reviews/kettle.jpg"
STORE_PATH = "/media/reviews/kettle-side.jpg"
ATTACKER_DICT = {"fallback": "https://attacker.example/px.gif"}
ATTACKER_LINK = "https://attacker.example/reviews/x.jpg"
SCRIPT_LINK = "javascript:alert(document.cookie)"

CUSTOMER_IMAGES = [STORE_IMAGE, ATTACKER_DICT, ATTACKER_LINK, SCRIPT_LINK, STORE_PATH]
IMPORTED_LINK = "https://cdn.oldshop.example/reviews/1.jpg"
IMPORTED_DICT_LINK = "https://cdn.oldshop.example/reviews/2.jpg"
IMPORTED_IMAGES = [IMPORTED_LINK, {"url": IMPORTED_DICT_LINK}, SCRIPT_LINK]


@pytest.fixture(autouse=True)
def _store(db):
    cache.clear()
    Site.objects.update_or_create(pk=1, defaults={"domain": "testserver", "name": "Shop"})
    yield
    cache.clear()


def _review(images, product=None, approved=True, **fields):
    """Stored straight through the ORM, as rows written before links were checked."""
    return ProductReview.objects.create(
        product=product or ProductFactory(),
        user=UserFactory(),
        rating=5,
        title="Lovely",
        comment="Would buy again.",
        is_approved=approved,
        images=images,
        **fields,
    )


def _api_images(review):
    answer = APIClient().get(f"{REVIEWS}{review.pk}/")
    assert answer.status_code == 200
    return answer.json()["images"]


def _render_product_reviews(product):
    """The storefront reviews element for one product, as a page renders it."""
    from page_builder.models import Element, Page

    page = Page.objects.create(title="Reviews", slug=f"stored-{product.pk}", status="published")
    element = Element.objects.create(
        page=page,
        name="Reviews",
        element_type="reviews_display",
        content={
            "data_source": "dynamic",
            "source_type": "product",
            "product_id": product.pk,
            "show_images": True,
        },
    )
    request = RequestFactory().get("/en/")
    request.user = AnonymousUser()
    request.session = SessionStore()
    template = engines["django"].from_string("{% load element_tags %}{% render_element element %}")
    return template.render({"element": element}, request)


class TestShoppersSeeOnlyAllowedImages:
    def test_api_shows_only_store_media_on_a_customer_review(self):
        review = _review(list(CUSTOMER_IMAGES))

        assert _api_images(review) == [STORE_IMAGE, STORE_PATH]

    def test_api_list_shows_only_store_media_on_a_customer_review(self):
        review = _review(list(CUSTOMER_IMAGES))

        answer = APIClient().get(REVIEWS, {"product_id": review.product_id})

        assert answer.json()["results"][0]["images"] == [STORE_IMAGE, STORE_PATH]
        assert "attacker.example" not in answer.content.decode()

    def test_api_keeps_an_imported_reviews_own_http_links(self):
        review = _review(list(IMPORTED_IMAGES), external_id="woo-1042")

        assert _api_images(review) == [IMPORTED_LINK, IMPORTED_DICT_LINK]

    def test_storefront_card_hides_old_items_on_a_customer_review(self):
        review = _review(list(CUSTOMER_IMAGES))

        html = _render_product_reviews(review.product)

        assert "reviews-display__card" in html
        assert "/media/reviews/kettle.jpg" in html
        assert "attacker.example" not in html
        assert "javascript:" not in html

    def test_storefront_card_shows_an_imported_reviews_http_links(self):
        review = _review(list(IMPORTED_IMAGES), external_id="woo-1042")

        html = _render_product_reviews(review.product)

        assert IMPORTED_LINK in html
        assert IMPORTED_DICT_LINK in html
        assert "javascript:" not in html

    def test_stored_items_are_left_in_the_database(self):
        review = _review(list(CUSTOMER_IMAGES))

        _api_images(review)

        review.refresh_from_db()
        assert review.images == CUSTOMER_IMAGES


class TestMerchantSeesEveryStoredItem:
    @pytest.fixture
    def owner_client(self):
        owner = get_user_model().objects.create_superuser(
            "stored-images-owner", "stored-images-owner@staff.test.invalid", "not-a-real-password"
        )
        client = Client()
        client.force_login(owner, backend=MODEL_BACKEND)
        return client

    def test_admin_lists_every_item_and_flags_the_hidden_ones(self, owner_client):
        review = _review(list(CUSTOMER_IMAGES))

        answer = owner_client.get(f"/en/admin/catalog/productreview/{review.pk}/change/")

        assert answer.status_code == 200
        soup = BeautifulSoup(answer.content.decode(), "html.parser")
        thumbs = {
            int(div["data-index"]): div
            for div in soup.select(".review-image-grid .review-image-thumb")
        }
        others = {int(li["data-index"]): li for li in soup.select(".review-image-other-list li")}
        assert set(thumbs) | set(others) == set(range(len(CUSTOMER_IMAGES)))

        def flagged(node):
            return "not shown on the storefront" in node.get_text().lower()

        assert not flagged(thumbs[0])  # store media
        assert not flagged(thumbs[4])  # /media/ path
        assert flagged(thumbs[2])  # off-site link
        assert flagged(others[1]) and "attacker.example" in others[1].get_text()  # the dict
        assert flagged(others[3]) and "javascript:" in others[3].get_text()
        # The script link is shown as text, never as a link or a picture.
        assert not soup.select('a[href^="javascript:"], img[src^="javascript:"]')


class TestCheckReviewImagesCommand:
    def _run(self, *args):
        out = StringIO()
        call_command("check_review_images", *args, stdout=out)
        return out.getvalue()

    def test_command_lists_affected_reviews_and_changes_nothing(self):
        affected = _review(list(CUSTOMER_IMAGES))
        clean = _review([STORE_IMAGE])

        output = self._run()

        assert f"Review {affected.pk} " in output
        assert f"Review {clean.pk} " not in output
        assert "attacker.example" in output
        affected.refresh_from_db()
        assert affected.is_approved is True
        assert affected.images == CUSTOMER_IMAGES

    def test_apply_sends_affected_approved_reviews_back_to_pending(self):
        affected = _review(list(CUSTOMER_IMAGES))
        already_pending = _review([ATTACKER_LINK], approved=False)
        clean = _review([STORE_IMAGE])
        imported = _review(list(IMPORTED_IMAGES[:2]), external_id="woo-7")
        updated_at = ProductReview.objects.get(pk=affected.pk).updated_at

        output = self._run("--apply")

        affected.refresh_from_db()
        assert affected.is_approved is False
        assert affected.images == CUSTOMER_IMAGES  # left for the merchant to remove
        assert affected.updated_at == updated_at
        already_pending.refresh_from_db()
        assert already_pending.is_approved is False
        clean.refresh_from_db()
        assert clean.is_approved is True
        imported.refresh_from_db()
        assert imported.is_approved is True
        assert "1 sent back to pending" in output
