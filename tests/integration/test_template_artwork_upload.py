"""The design template editor's artwork upload: catalog staff only, checked by content.

The editor used to post the merchant's artwork to the customers' upload endpoint,
which refuses it when customer uploads are off. It now has its own endpoint, for
staff with full access to the catalog. The file must really be a JPEG, PNG, GIF or
WebP (decoded in full, and not too large to decode safely), and it is stored under
its detected type with a title Spwig writes, never the name it was sent with.
"""

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import translation

from customizable_product.models import ProductDesignConfig
from media_library.models import MediaAsset
from tests.factories import ProductFactory
from tests.upload_safety import (
    HTML_PAGE,
    MODEL_BACKEND,
    blank_png,
    bmp,
    gif,
    owner,
    png,
    read_stored,
    staff_with_categories,
    stored_files,
    svg,
    upload,
    webp,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _product(product_type="customizable"):
    product = ProductFactory(product_type=product_type, allow_customization=True)
    if product_type == "customizable":
        ProductDesignConfig.objects.create(product=product, allow_image_upload=False)
    return product


def _url(product):
    with translation.override("en"):
        return reverse("customizable_product:upload_template_image", args=[product.pk])


def _client(user):
    client = Client()
    client.force_login(user, backend=MODEL_BACKEND)
    return client


@pytest.fixture
def catalog_manager():
    return staff_with_categories("template-author", {"catalog": "full"})


@pytest.mark.parametrize(
    "name, make, extension, mime_type",
    [
        ("drawing.jpg", gif, ".gif", "image/gif"),
        ("drawing.html", png, ".png", "image/png"),
        ("drawing", webp, ".webp", "image/webp"),
    ],
    ids=["GIF named .jpg", "PNG named .html", "WebP with no extension"],
)
def test_template_artwork_is_stored_as_what_it_is(
    catalog_manager, name, make, extension, mime_type
):
    product = _product()
    data = make()

    response = _client(catalog_manager).post(_url(product), {"image": upload(name, data)})

    assert response.status_code == 200, response.content
    asset = MediaAsset.objects.get(pk=response.json()["asset_id"])
    assert asset.original_file.name.endswith(extension)
    assert asset.mime_type == mime_type
    assert read_stored(asset.original_file) == data
    assert asset.uploaded_by == catalog_manager
    assert asset.title == f"Template artwork - {product.name}"  # never the file's name


def test_the_store_owner_can_add_template_artwork():
    product = _product()

    response = _client(owner("template-owner")).post(
        _url(product), {"image": upload("artwork.png", png())}
    )

    assert response.status_code == 200, response.content


@pytest.mark.parametrize(
    "name, data",
    [
        ("artwork.png", HTML_PAGE),
        ("artwork.png", svg("<script>alert(1)</script>")),
        ("artwork.svg", svg("")),
        ("artwork.png", png()[:40]),
        ("artwork.bmp", bmp()),
        ("artwork.png", blank_png(6401, 6250)),
        ("artwork.png", b""),
    ],
    ids=[
        "a page named .png",
        "SVG named .png",
        "SVG",
        "truncated PNG",
        "BMP",
        "over 40 million pixels",
        "empty",
    ],
)
def test_template_artwork_that_is_not_a_real_raster_image_is_refused(catalog_manager, name, data):
    product = _product()
    before = stored_files()

    response = _client(catalog_manager).post(_url(product), {"image": upload(name, data)})

    assert response.status_code == 400, response.content
    assert "error" in response.json()
    assert not MediaAsset.all_objects.exists()
    assert stored_files() == before


@pytest.mark.parametrize(
    "categories",
    [{"media": "full"}, {"design": "full", "content": "full"}],
    ids=str,
)
def test_template_artwork_needs_full_catalog_access_whatever_else(categories):
    product = _product()
    client = _client(staff_with_categories("other-staff", categories))
    before = stored_files()

    page = client.post(_url(product), {"image": upload("artwork.png", png())})
    xhr = client.post(
        _url(product),
        {"image": upload("artwork.png", png())},
        HTTP_X_REQUESTED_WITH="XMLHttpRequest",
    )

    assert page.status_code == 403
    assert xhr.status_code == 403 and xhr["Content-Type"].startswith("application/json")
    assert not MediaAsset.all_objects.exists()
    assert stored_files() == before


def test_template_artwork_is_only_for_customizable_products(catalog_manager):
    product = _product(product_type="simple")

    response = _client(catalog_manager).post(_url(product), {"image": upload("a.png", png())})

    assert response.status_code == 404
    assert not MediaAsset.all_objects.exists()


def test_template_artwork_is_only_taken_by_post(catalog_manager):
    response = _client(catalog_manager).get(_url(_product()))

    assert response.status_code == 405


def test_a_request_without_a_file_is_refused(catalog_manager):
    response = _client(catalog_manager).post(_url(_product()), {})

    assert response.status_code == 400
    assert not MediaAsset.all_objects.exists()
