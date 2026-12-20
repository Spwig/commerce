"""Images sent from the merchant app are stored by what they are, not by their name.

The store logo, product images and category images from the merchant app are
served from the store's domain. The logo upload used to keep the name it was sent
with, so a PNG called ``logo.html`` was stored as .html and served as a page (a
PNG can carry a script in a text chunk), and product and category images took any
type Pillow opens, under any extension Pillow knows (a PNG named ``photo.pdf`` was
stored as .pdf). An SVG logo was checked with a blocklist that missed
``onbegin``, ``onfocusin``, ``discard`` and a tab inside ``javascript:``.

Now a raster upload must really be a JPEG, PNG, GIF or WebP and is stored under the
detected type's extension; an SVG logo is rebuilt by the SVG sanitiser and only
the clean copy is stored.
"""

import pytest
from rest_framework.test import APIClient

from catalog.models import ProductImage
from core.models import SiteSettings
from media_library.models import MediaAsset
from tests.factories import CategoryFactory, MobileAuthTokenFactory, ProductFactory
from tests.upload_safety import (
    HTML_PAGE,
    active_content,
    bmp,
    gif,
    has_kept_drawing,
    jpeg,
    owner,
    png,
    png_with_script,
    read_stored,
    stored_files,
    svg,
    upload,
    webp,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.media_library]

LOGO = "/api/admin/settings/branding/logo/"


@pytest.fixture(autouse=True)
def no_background_work(monkeypatch):
    """Record Celery dispatches (AVIF generation) instead of sending them to a broker."""
    from unittest.mock import MagicMock

    monkeypatch.setattr(
        "celery.app.task.Task.apply_async", MagicMock(return_value=MagicMock(id="test-task"))
    )


@pytest.fixture
def app():
    """The merchant app, signed in as the store owner with an access token."""
    token = MobileAuthTokenFactory(user=owner("app-owner"))
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.token}")
    return client


def _logo():
    return SiteSettings.objects.get(pk=1).site_logo


# ---------------------------------------------------------------------------
# Store logo
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "name, make, extension, mime_type",
    [
        ("logo.html", png_with_script, ".png", "image/png"),
        ("logo.svg", png, ".png", "image/png"),
        ("logo.png", jpeg, ".jpg", "image/jpeg"),
        ("logo.xml", gif, ".gif", "image/gif"),
        ("logo", webp, ".webp", "image/webp"),
    ],
    ids=["PNG named .html", "PNG named .svg", "JPEG named .png", "GIF named .xml", "WebP unnamed"],
)
def test_a_raster_logo_is_stored_under_its_detected_extension(
    app, name, make, extension, mime_type
):
    data = make()
    before = stored_files()

    response = app.post(LOGO, {"image": upload(name, data)}, format="multipart")

    assert response.status_code == 200, response.content
    logo = _logo()
    assert logo is not None
    assert logo.original_file.name.endswith(extension), logo.original_file.name
    assert logo.mime_type == mime_type
    assert read_stored(logo.original_file) == data
    new_files = stored_files() - before
    assert new_files and not any(f.endswith((".html", ".xml", ".svg")) for f in new_files)


@pytest.mark.parametrize(
    "name, data",
    [
        ("logo.png", HTML_PAGE),
        ("logo.html", HTML_PAGE),
        ("logo.svg", HTML_PAGE),
        ("logo.bmp", bmp()),
        ("logo.png", png()[:40]),
    ],
    ids=["web page named .png", "web page", "web page named .svg", "BMP", "truncated PNG"],
)
def test_a_logo_that_is_not_a_real_image_is_refused(app, name, data):
    before = stored_files()

    response = app.post(LOGO, {"image": upload(name, data)}, format="multipart")

    assert response.status_code == 400, response.content
    assert _logo() is None
    assert not MediaAsset.all_objects.exists()
    assert stored_files() == before


def test_an_svg_logo_is_stored_as_its_clean_copy(app):
    document = svg(
        '<set attributeName="onmouseover" to="alert(1)"/>'
        '<rect width="1" height="1" onbegin="alert(2)"/>'
        '<discard begin="0s"/>'
        '<a href="java&#9;script:alert(3)"><text>Shop</text></a>'
        "<script>alert(4)</script>",
        attributes=' ONFOCUSIN="alert(5)"\nonload="alert(6)"',
    )

    response = app.post(LOGO, {"image": upload("logo.svg", document)}, format="multipart")

    assert response.status_code == 200, response.content
    logo = _logo()
    stored = read_stored(logo.original_file)
    assert logo.mime_type == "image/svg+xml"
    assert logo.original_file.name.endswith(".svg")
    assert active_content(stored) == []
    assert b"alert" not in stored
    assert has_kept_drawing(stored)


def test_an_svg_logo_that_declares_entities_is_refused(app):
    document = (
        b'<?xml version="1.0"?><!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/passwd">]>'
        b'<svg xmlns="http://www.w3.org/2000/svg"><text>&x;</text></svg>'
    )
    before = stored_files()

    response = app.post(LOGO, {"image": upload("logo.svg", document)}, format="multipart")

    assert response.status_code == 400, response.content
    assert _logo() is None
    assert stored_files() == before


# ---------------------------------------------------------------------------
# Product and category images
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "name, make, extension, mime_type",
    [
        ("photo.pdf", png, ".png", "image/png"),
        ("photo.gif", png, ".png", "image/png"),
        ("photo.png", jpeg, ".jpg", "image/jpeg"),
        ("photo.bmp", webp, ".webp", "image/webp"),
    ],
    ids=["PNG named .pdf", "PNG named .gif", "JPEG named .png", "WebP named .bmp"],
)
def test_a_product_image_is_named_by_its_detected_type(app, name, make, extension, mime_type):
    product = ProductFactory()
    data = make()

    response = app.post(
        f"/api/admin/products/{product.pk}/images/",
        {"image": upload(name, data)},
        format="multipart",
    )

    assert response.status_code == 201, response.content
    asset = ProductImage.objects.get(product=product).media_asset
    assert asset.original_file.name.endswith(extension), asset.original_file.name
    assert asset.mime_type == mime_type
    assert read_stored(asset.original_file) == data


@pytest.mark.parametrize(
    "name, data",
    [("photo.png", HTML_PAGE), ("photo.bmp", bmp())],
    ids=["web page named .png", "BMP"],
)
def test_a_product_image_that_is_not_jpeg_png_gif_or_webp_is_refused(app, name, data):
    product = ProductFactory()
    before = stored_files()

    response = app.post(
        f"/api/admin/products/{product.pk}/images/",
        {"image": upload(name, data)},
        format="multipart",
    )

    assert response.status_code == 400, response.content
    assert not ProductImage.objects.filter(product=product).exists()
    assert stored_files() == before


@pytest.mark.parametrize("target", ["image", "banner"])
def test_a_category_image_is_named_by_its_detected_type(app, target):
    """A PNG named .pdf (a name the image field takes) is stored as .png."""
    category = CategoryFactory()
    data = png()

    response = app.post(
        f"/api/admin/categories/{category.pk}/{target}/",
        {"image": upload(f"{target}.pdf", data)},
        format="multipart",
    )

    assert response.status_code == 201, response.content
    category.refresh_from_db()
    asset = category.image_asset if target == "image" else category.banner_asset
    assert asset.original_file.name.endswith(".png"), asset.original_file.name
    assert asset.mime_type == "image/png"
    assert read_stored(asset.original_file) == data


def test_a_category_image_that_is_not_jpeg_png_gif_or_webp_is_refused(app):
    category = CategoryFactory()
    before = stored_files()

    response = app.post(
        f"/api/admin/categories/{category.pk}/image/",
        {"image": upload("banner.bmp", bmp())},
        format="multipart",
    )

    assert response.status_code == 400, response.content
    category.refresh_from_db()
    assert category.image_asset is None
    assert stored_files() == before
