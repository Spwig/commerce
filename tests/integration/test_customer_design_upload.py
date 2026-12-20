"""A shopper's design upload must be an image the merchant allows, checked by content.

The design editor of a customizable product lets shoppers (no account needed)
upload their own artwork, and the file is served from the store's domain. The
upload used to check only the file's extension and stored it under the name it
was sent with; it also ignored the product's "allowed upload types" and its
"Allow Image Upload" switch (the editor only hid its button).

Now an upload must really be a JPEG, PNG or WebP, narrowed to the merchant's
allowed types for the product, and is refused when the merchant turned image
uploads off. Per-surface overrides count as the editor shows them: uploads are
on if any enabled surface allows them, or, with no enabled surfaces, if the
product's switch is on. An accepted file is stored under its detected type.
"""

import pytest
from django.test import Client

from customizable_product.models import ProductDesignConfig, ProductSurface
from media_library.models import MediaAsset
from tests.factories import ProductFactory
from tests.upload_safety import (
    HTML_PAGE,
    blank_png,
    bmp,
    gif,
    jpeg,
    png,
    read_stored,
    stored_files,
    svg,
    upload,
    webp,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

UPLOAD = "/api/customizable-product/upload-image/"


@pytest.fixture(autouse=True)
def fresh_upload_limits(monkeypatch):
    """Uploads are rate-limited per address; each test starts with none counted.

    The limiter counts in fixed one-minute windows. Its clock is held still, so a
    run of uploads can't straddle two windows and start counting again.
    """
    import time
    from types import SimpleNamespace

    import django_ratelimit.core
    from django.core.cache import cache

    now = time.time()
    monkeypatch.setattr(django_ratelimit.core, "time", SimpleNamespace(time=lambda: now))
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def shopper():
    return Client()


def _config(**fields):
    product = ProductFactory(product_type="customizable", allow_customization=True)
    return ProductDesignConfig.objects.create(product=product, **fields)


def _surface(config, slug, allow_image_upload=None, is_enabled=True):
    return ProductSurface.objects.create(
        design_config=config,
        name=slug.title(),
        slug=slug,
        allow_image_upload=allow_image_upload,
        is_enabled=is_enabled,
    )


def _send(client, config, name, data):
    return client.post(UPLOAD, {"image": upload(name, data), "product_id": config.product_id})


def _assert_accepted(response, data, extension, mime_type):
    assert response.status_code == 200, response.content
    asset = MediaAsset.objects.get(pk=response.json()["asset_id"])
    assert asset.original_file.name.endswith(extension), asset.original_file.name
    assert asset.mime_type == mime_type
    assert read_stored(asset.original_file) == data
    return asset


def _assert_refused(response, before):
    assert response.status_code == 400, response.content
    assert "error" in response.json()
    assert not MediaAsset.all_objects.exists()
    assert stored_files() == before


# ---------------------------------------------------------------------------
# Only JPEG, PNG and WebP, by content
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "name, make, extension, mime_type",
    [
        ("art.jpg", jpeg, ".jpg", "image/jpeg"),
        ("art.jpeg", jpeg, ".jpg", "image/jpeg"),
        ("art.png", png, ".png", "image/png"),
        ("art.webp", webp, ".webp", "image/webp"),
    ],
    ids=["jpg", "jpeg", "png", "webp"],
)
def test_a_shopper_can_upload_a_jpeg_png_or_webp(shopper, name, make, extension, mime_type):
    data = make()

    response = _send(shopper, _config(), name, data)

    _assert_accepted(response, data, extension, mime_type)


@pytest.mark.parametrize(
    "name, make, extension, mime_type",
    [
        ("art.jpg", png, ".png", "image/png"),
        ("art.png", jpeg, ".jpg", "image/jpeg"),
        ("art.jpeg", webp, ".webp", "image/webp"),
    ],
    ids=["PNG named .jpg", "JPEG named .png", "WebP named .jpeg"],
)
def test_an_upload_is_stored_under_the_type_it_really_is(shopper, name, make, extension, mime_type):
    data = make()

    response = _send(shopper, _config(), name, data)

    _assert_accepted(response, data, extension, mime_type)


@pytest.mark.parametrize(
    "name, data",
    [
        ("art.png", HTML_PAGE),
        ("art.jpg", HTML_PAGE),
        ("art.html", HTML_PAGE),
        ("art.png", svg("<script>alert(1)</script>")),
        ("art.svg", svg("")),
        ("art.png", gif()),
        ("art.jpg", bmp()),
        ("art.png", png()[:40]),
    ],
    ids=[
        "web page named .png",
        "web page named .jpg",
        "web page",
        "SVG named .png",
        "SVG",
        "GIF named .png",
        "BMP named .jpg",
        "truncated PNG",
    ],
)
def test_anything_but_a_real_jpeg_png_or_webp_is_refused(shopper, name, data):
    config = _config()
    before = stored_files()

    _assert_refused(_send(shopper, config, name, data), before)


# ---------------------------------------------------------------------------
# The merchant's allowed upload types
# ---------------------------------------------------------------------------


def test_only_png_is_taken_when_the_merchant_allows_only_png(shopper):
    config = _config(allowed_upload_types=["png"])
    before = stored_files()

    _assert_refused(_send(shopper, config, "art.jpg", jpeg()), before)
    _assert_refused(_send(shopper, config, "art.webp", webp()), before)
    data = png()
    _assert_accepted(_send(shopper, config, "art.png", data), data, ".png", "image/png")


def test_a_png_named_jpg_is_refused_when_the_merchant_allows_only_jpeg(shopper):
    config = _config(allowed_upload_types=["jpg", "jpeg"])
    before = stored_files()

    _assert_refused(_send(shopper, config, "art.jpg", png()), before)
    data = jpeg()
    _assert_accepted(_send(shopper, config, "art.jpg", data), data, ".jpg", "image/jpeg")


def test_nothing_is_taken_when_the_merchant_allows_only_types_customers_cannot_upload(shopper):
    config = _config(allowed_upload_types=["svg", "gif"])
    before = stored_files()

    for name, make in [("art.png", png), ("art.jpg", jpeg), ("art.webp", webp)]:
        _assert_refused(_send(shopper, config, name, make()), before)


# ---------------------------------------------------------------------------
# The "Allow Image Upload" switch, with per-surface overrides
# ---------------------------------------------------------------------------


def test_uploads_are_refused_when_the_merchant_turned_them_off(shopper):
    config = _config(allow_image_upload=False)
    before = stored_files()

    _assert_refused(_send(shopper, config, "art.png", png()), before)


@pytest.mark.parametrize(
    "product_switch, surfaces",
    [
        (False, [None]),
        (False, [None, None]),
        (True, [False]),
        (True, [False, False]),
        (False, [("disabled", True), None]),
    ],
    ids=[
        "off, the surface inherits",
        "off, every surface inherits",
        "on, the only surface turns it off",
        "on, every surface turns it off",
        "off, only a disabled surface allows it",
    ],
)
def test_uploads_are_refused_when_no_enabled_surface_allows_them(shopper, product_switch, surfaces):
    config = _config(allow_image_upload=product_switch)
    for index, setting in enumerate(surfaces):
        if isinstance(setting, tuple):
            _surface(config, f"side-{index}", allow_image_upload=setting[1], is_enabled=False)
        else:
            _surface(config, f"side-{index}", allow_image_upload=setting)
    before = stored_files()

    _assert_refused(_send(shopper, config, "art.png", png()), before)


@pytest.mark.parametrize(
    "product_switch, surfaces",
    [
        (True, []),
        (True, [None]),
        (False, [True]),
        (True, [False, None]),
        (False, [None, True]),
    ],
    ids=[
        "on, no surfaces",
        "on, the surface inherits",
        "off, a surface turns it on",
        "on, one surface off and one inheriting",
        "off, one surface turns it on",
    ],
)
def test_uploads_are_taken_when_an_enabled_surface_allows_them(shopper, product_switch, surfaces):
    config = _config(allow_image_upload=product_switch)
    for index, setting in enumerate(surfaces):
        _surface(config, f"side-{index}", allow_image_upload=setting)
    data = png()

    _assert_accepted(_send(shopper, config, "art.png", data), data, ".png", "image/png")


# ---------------------------------------------------------------------------
# Anyone can upload without signing in: size and rate are limited
# ---------------------------------------------------------------------------


def _blank_png(width, height):
    import io

    from PIL import Image

    buffer = io.BytesIO()
    Image.new("1", (width, height)).save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


def test_a_huge_image_is_refused_before_it_is_decoded(shopper):
    config = _config()
    data = _blank_png(13000, 13000)  # small file, ~650 MB once decoded
    before = stored_files()

    response = _send(shopper, config, "huge.png", data)

    assert response.status_code == 400, response.content
    assert "too large" in response.json()["error"]
    assert stored_files() == before


def test_uploads_are_rate_limited_per_address(shopper):
    config = _config()
    statuses = [_send(shopper, config, "photo.png", png()).status_code for _ in range(21)]

    assert statuses[:20] == [200] * 20
    assert statuses[20] == 429


@pytest.mark.parametrize(
    "width, height, status",
    [(4000, 4000, 200), (4001, 4000, 400)],
    ids=["16 million pixels", "just over 16 million"],
)
def test_a_customer_upload_may_have_at_most_sixteen_million_pixels(shopper, width, height, status):
    """Lower than the 40 million signed-in staff may upload: anyone can call this."""
    config = _config()
    before = stored_files()

    response = _send(shopper, config, "photo.png", blank_png(width, height))

    assert response.status_code == status, response.content
    if status == 400:
        assert "too large" in response.json()["error"]
        assert stored_files() == before
    else:
        assert MediaAsset.objects.get().width == width


def _send_from(config, address, forwarded):
    """An upload from ``address`` that claims, in its headers, to be from ``forwarded``."""
    return Client(REMOTE_ADDR=address).post(
        UPLOAD,
        {"image": upload("photo.png", png()), "product_id": config.product_id},
        HTTP_X_FORWARDED_FOR=forwarded,
        HTTP_X_REAL_IP=forwarded,
    )


def test_forwarded_headers_do_not_reset_the_upload_limit():
    """A visitor (not a proxy Spwig trusts) can't pose as someone new for each upload."""
    config = _config()
    statuses = [
        _send_from(config, "203.0.113.9", f"198.51.100.{n}").status_code for n in range(1, 22)
    ]

    assert statuses == [200] * 20 + [429]
    assert MediaAsset.objects.count() == 20


def test_the_upload_limit_is_per_address():
    config = _config()
    for n in range(1, 21):
        assert _send_from(config, "203.0.113.9", f"198.51.100.{n}").status_code == 200
    assert _send_from(config, "203.0.113.9", "198.51.100.99").status_code == 429

    assert _send_from(config, "203.0.113.10", "198.51.100.99").status_code == 200


# ---------------------------------------------------------------------------
# The merchant's own template artwork has its own, staff-only way in
# ---------------------------------------------------------------------------


def _staff(username, categories):
    from tests.upload_safety import MODEL_BACKEND, staff_with_categories

    client = Client()
    client.force_login(staff_with_categories(username, categories), backend=MODEL_BACKEND)
    return client


def _template_upload(client, config, name, data):
    from django.urls import reverse
    from django.utils import translation

    with translation.override("en"):  # an admin page, under a language prefix
        url = reverse("customizable_product:upload_template_image", args=[config.product_id])
    return client.post(url, {"image": upload(name, data)})


def test_the_merchant_can_add_template_artwork_when_customer_uploads_are_off(shopper):
    config = _config(allow_image_upload=False)
    catalog_manager = _staff("catalog-manager", {"catalog": "full"})

    customer = _send(shopper, config, "photo.png", png())
    merchant = _template_upload(catalog_manager, config, "artwork.html", png())

    assert customer.status_code == 400  # customers still can't
    assert merchant.status_code == 200, merchant.content
    asset = MediaAsset.objects.get(id=merchant.json()["asset_id"])
    assert asset.original_file.name.endswith(".png")
    assert read_stored(asset.original_file) == png()


def test_template_artwork_is_checked_by_content():
    config = _config()
    catalog_manager = _staff("catalog-editor", {"catalog": "full"})
    before = stored_files()

    response = _template_upload(catalog_manager, config, "artwork.png", HTML_PAGE)

    assert response.status_code == 400, response.content
    assert stored_files() == before


def test_template_artwork_needs_full_catalog_access(shopper):
    config = _config()
    # Full access elsewhere, so that the admin's read-only guard doesn't stop them first.
    viewer = _staff("catalog-viewer", {"catalog": "view", "orders": "full"})
    orders = _staff("orders-clerk", {"orders": "full"})
    before = stored_files()

    assert _template_upload(viewer, config, "artwork.png", png()).status_code == 403
    assert _template_upload(orders, config, "artwork.png", png()).status_code == 403
    assert _template_upload(shopper, config, "artwork.png", png()).status_code in (302, 403)
    assert stored_files() == before


def test_the_name_a_customer_sends_never_becomes_the_media_title(shopper):
    """The admin's media library shows titles: a file name can carry markup."""
    config = _config()
    name = '<img src=x onerror="alert(document.domain)">.png'

    response = _send(shopper, config, name, png())

    asset = _assert_accepted(response, png(), ".png", "image/png")
    assert "<" not in asset.title and "onerror" not in asset.title
    assert asset.title.startswith("Customer upload")
    assert str(config.product_id) in asset.title
