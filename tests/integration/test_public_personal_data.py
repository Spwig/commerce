"""What the public product pages and APIs must not tell about customers and the merchant."""

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.utils import translation
from rest_framework.test import APIClient

from accounts.services.account_creation_service import AccountCreationService
from catalog.models import ProductReview
from tests.factories import (
    LocationFactory,
    ProductFactory,
    StockItemFactory,
    WarehouseFactory,
)
from translations.models import SiteLanguage, UITranslationOverride

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

EMAIL = "jane.doe@example.com"


def _review(user):
    return ProductReview.objects.create(
        product=ProductFactory(), user=user, rating=5, title="Good", comment="Yes", is_approved=True
    )


def _user(username, first="Jane", last="Doe"):
    return get_user_model().objects.create_user(
        username, EMAIL, "password", first_name=first, last_name=last
    )


def test_review_of_a_guest_who_made_an_account_has_no_email_address(site_settings):
    """Their email address is their user name, and the API showed that to everyone."""
    guest = AccountCreationService.create_guest_user(EMAIL, "Jane", "Doe")
    AccountCreationService.convert_guest_to_full_account(guest, "a-Long-passw0rd", False)
    guest.refresh_from_db()
    assert guest.username == EMAIL
    _review(guest)

    answer = APIClient().get("/api/catalog/reviews/")

    assert answer.json()["results"][0]["user_name"] == "Jane D."
    assert "example.com" not in answer.content.decode()


@pytest.mark.parametrize(
    ("username", "names", "handle", "on_the_page"),
    [
        ("reader42", ("Jane", "Doe"), "reader42", "Jane Doe"),
        ("reader42", ("", ""), "reader42", "reader42"),
        (EMAIL, ("", ""), "Customer", "Customer"),
        (EMAIL, (EMAIL, ""), "Customer", "Customer"),
        (EMAIL, ("Jane", ""), "Jane", "Jane"),
        ("jane.doe7", ("", ""), "Customer", "Customer"),
        ("guest_0123456789ab", ("Jane", "Doe"), "Jane D.", "Jane Doe"),
    ],
)
def test_names_of_reviewers(username, names, handle, on_the_page):
    review = _review(_user(username, *names))
    assert (review.author_handle, review.author_name) == (handle, on_the_page)


def test_merchants_can_translate_the_name_of_a_customer_without_one():
    language = SiteLanguage.objects.create(code="sw", name="Swahili", is_active=True)
    words = {"product.reviewer_without_name": "Mteja"}
    UITranslationOverride.objects.create(language=language, overrides=words)
    cache.delete("ui_trans_overrides:sw")
    with translation.override("sw"):
        assert _review(_user(EMAIL, "", "")).author_name == "Mteja"


@pytest.mark.parametrize(
    ("fields", "public"),
    [
        ({}, False),
        ({"is_retail_location": True}, True),
        ({"pickup": {"accepts_pickup": True}}, True),
        ({"pickup": {"accepts_pickup": False}}, False),
        ({"pickup": {"accepts_pickup": True, "is_active": False}}, False),
    ],
)
def test_only_places_for_customers_have_a_public_address(site_settings, fields, public):
    """Many merchants send from home."""
    fields = dict(fields)
    if pickup := fields.pop("pickup", None):
        fields["shipping_location"] = LocationFactory(**pickup)
    private = {
        "address_line1": "12 Hidden Lane",
        "address_line2": "Back door",
        "postal_code": "PC-777",
        "contact_phone": "+49 555 777",
        "latitude": "52.123456",
        "longitude": "13.654321",
    }
    warehouse = WarehouseFactory(code="HOME", city="Berlin", **private, **fields)
    product = ProductFactory(track_inventory=True, status="published")
    StockItemFactory(product=product, warehouse=warehouse, on_hand=5)

    # Shops are no pickup places unless they say so
    offered = bool(pickup and pickup["accepts_pickup"] and pickup.get("is_active", True))
    places = APIClient().get("/api/catalog/pickup-locations/").json()["locations"]
    assert [place["warehouse"]["code"] for place in places] == ["HOME"] * offered

    for path in ("", "check-stock/"):
        answer = APIClient().get(f"/api/catalog/products/{product.slug}/{path}")
        assert answer.status_code == 200
        page = answer.content.decode()
        assert "Berlin" in page
        assert {value in page for value in private.values()} == {public}
