"""A published review keeps the author name it was written under.

An account's name is never moderated. A customer could get a harmless review
approved, then rename the account, and every review they had written would
show the new name. Erasing a customer still removes their name from reviews.
"""

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient

from accounts.services.anonymise_service import anonymise_customer
from catalog.models import ProductReview
from core.models import SiteSettings
from tests.factories import ProductFactory

pytestmark = [pytest.mark.django_db]

REVIEWS = "/api/catalog/reviews/"


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def author():
    return get_user_model().objects.create_user(
        "kettle_fan", "jane.doe@example.com", "a-Long-passw0rd", first_name="Jane", last_name="Doe"
    )


def _write_review(author):
    """Through the API, as the customer writes it; then the merchant approves it."""
    SiteSettings.objects.filter(pk=1).update(auto_approve_reviews=False)
    client = APIClient()
    client.force_authenticate(user=author)
    answer = client.post(
        REVIEWS,
        {"product": ProductFactory().pk, "rating": 5, "title": "Great", "comment": "Boils fast."},
        format="json",
    )
    assert answer.status_code == 201
    ProductReview.objects.filter(pk=answer.json()["id"]).update(is_approved=True)
    return ProductReview.objects.get(pk=answer.json()["id"])


def _public_user_name(review):
    answer = APIClient().get(f"{REVIEWS}{review.pk}/")
    assert answer.status_code == 200
    return answer.json()["user_name"]


class TestPublishedReviewKeepsItsAuthorName:
    def test_renaming_the_account_does_not_change_a_published_review(self, author):
        review = _write_review(author)

        author.first_name, author.last_name = "Cheap", "Pills Dot Example"
        author.username = "buy_cheap_pills_now"
        author.save()

        review = ProductReview.objects.get(pk=review.pk)
        assert review.author_name == "Jane Doe"
        assert review.author_handle == "kettle_fan"
        assert _public_user_name(review) == "kettle_fan"

    def test_the_name_is_taken_when_the_review_is_written(self, author):
        review = _write_review(author)

        assert (review.author_name_snapshot, review.author_handle_snapshot) == (
            "Jane Doe",
            "kettle_fan",
        )


class TestErasingTheCustomerBlanksTheirReviewNames:
    def test_anonymising_blanks_the_snapshot_and_shows_customer(self, author):
        review = _write_review(author)

        anonymise_customer(author)

        review = ProductReview.objects.get(pk=review.pk)
        assert (review.author_name_snapshot, review.author_handle_snapshot) == ("", "")
        assert review.author_name == "Customer"
        assert _public_user_name(review) == "Customer"
        assert "Jane" not in APIClient().get(f"{REVIEWS}{review.pk}/").content.decode()
