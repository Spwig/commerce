"""A poster image can't be used to put a web page on the store's domain.

The report (against 1.9.1): a staff member with "full" access to Orders and no
media role sent ``poster.html`` to the media library's ``set_poster`` action. It
was stored under /media/ with its .html extension and served as text/html from
the store's own domain, so its script ran with the store owner's session.

Now a poster:
* can be set by the person who uploaded the asset (as the media picker does
  right after an upload), or by someone with full access to the media library;
* is only for a video or a 3D model;
* must really be a JPEG, PNG, GIF or WebP, judged by its content;
* is stored under the extension of the type it really is, whatever the browser
  called it.

A refusal is proven by nothing new in storage and no poster on the asset, and
the same staff member's real image poster is accepted, so the refusal is about
the file, not about who sent it.
"""

import pytest
from rest_framework.test import APIClient

from tests.factories import MediaAssetFactory
from tests.upload_safety import (
    HTML_PAGE,
    MODEL_BACKEND,
    PDF_DOCUMENT,
    bmp,
    gif,
    glb,
    jpeg,
    mp4,
    owner,
    png,
    png_with_script,
    read_stored,
    staff_with_categories,
    stored_files,
    svg,
    upload,
    webp,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.media_library]

ASSETS = "/api/media/assets/"


def _poster_url(asset):
    return f"{ASSETS}{asset.pk}/set_poster/"


@pytest.fixture
def orders_staff():
    """The attacker from the report: full access to Orders, no media role."""
    return staff_with_categories("fulfilment-clerk", {"orders": "full"})


@pytest.fixture
def client_for():
    def _make(user):
        client = APIClient()
        client.force_login(user, backend=MODEL_BACKEND)
        return client

    return _make


def _asset(kind, uploader=None):
    uploader = uploader or owner(f"asset-owner-{kind.replace(' ', '-')}")
    if kind == "video":
        return MediaAssetFactory(
            video=True,
            uploaded_by=uploader,
            original_file__filename="clip.mp4",
            original_file__data=mp4(),
        )
    if kind == "3d model":
        return MediaAssetFactory(
            model_3d=True,
            uploaded_by=uploader,
            original_file__filename="chair.glb",
            original_file__data=glb(),
        )
    if kind == "svg":
        return MediaAssetFactory(
            svg=True,
            uploaded_by=uploader,
            original_file__filename="logo.svg",
            original_file__data=svg(""),
        )
    return MediaAssetFactory(
        png=True,
        uploaded_by=uploader,
        original_file__filename="photo.png",
        original_file__data=png(),
    )


def _has_poster(asset):
    asset.refresh_from_db()
    return bool(asset.poster_image)


# ---------------------------------------------------------------------------
# The reported attack, end to end
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("whose, status", [("own", 400), ("someone else's", 403)])
@pytest.mark.parametrize("kind", ["video", "3d model", "image"])
def test_orders_staff_cannot_store_a_web_page_as_a_poster(
    client_for, orders_staff, kind, whose, status
):
    asset = _asset(kind, uploader=orders_staff if whose == "own" else None)
    client = client_for(orders_staff)
    before = stored_files()

    response = client.post(
        _poster_url(asset),
        {"poster": upload("poster.html", HTML_PAGE, "text/html")},
        format="multipart",
    )

    assert response.status_code == status, response.content
    assert not _has_poster(asset)
    assert stored_files() == before
    assert not any(name.lower().endswith((".html", ".htm")) for name in stored_files())


def test_orders_staff_can_still_set_a_real_poster_on_a_video(client_for, orders_staff):
    """The control for the refusal above: the same person, the same action."""
    asset = _asset("video", uploader=orders_staff)

    response = client_for(orders_staff).post(
        _poster_url(asset), {"poster": upload("poster.png", png(), "image/png")}, format="multipart"
    )

    assert response.status_code == 200, response.content
    assert _has_poster(asset)


def test_orders_staff_cannot_change_the_poster_of_someone_elses_video(client_for, orders_staff):
    asset = _asset("video")
    before = stored_files()

    response = client_for(orders_staff).post(
        _poster_url(asset), {"poster": upload("poster.png", png(), "image/png")}, format="multipart"
    )

    assert response.status_code == 403, response.content
    assert not _has_poster(asset)
    assert stored_files() == before


@pytest.mark.parametrize(
    "categories",
    [
        {"catalog": "full"},
        {"content": "full"},
        {"design": "full"},
        {"marketing": "full"},
        {"settings": "full"},
        {"orders": "full", "catalog": "full"},
        {"media": "view"},
    ],
    ids=str,
)
def test_other_staff_cannot_change_the_poster_of_media_they_did_not_upload(
    client_for, orders_staff, categories
):
    """Any media picker area may set a poster on its own upload, not on someone else's."""
    asset = _asset("video", uploader=orders_staff)
    other = staff_with_categories("another-editor", categories)
    before = stored_files()

    response = client_for(other).post(
        _poster_url(asset), {"poster": upload("poster.png", png(), "image/png")}, format="multipart"
    )

    assert response.status_code == 403, response.content
    assert not _has_poster(asset)
    assert stored_files() == before


def test_a_media_manager_can_set_the_poster_of_any_video(client_for):
    manager = staff_with_categories("media-manager", {"media": "full"})
    asset = _asset("video")

    response = client_for(manager).post(
        _poster_url(asset), {"poster": upload("poster.png", png(), "image/png")}, format="multipart"
    )

    assert response.status_code == 200, response.content
    assert _has_poster(asset)


# ---------------------------------------------------------------------------
# Only videos and 3D models have a poster
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("kind", ["image", "svg"])
def test_a_poster_is_refused_for_an_asset_that_is_not_a_video_or_3d_model(
    client_for, orders_staff, kind
):
    asset = _asset(kind, uploader=orders_staff)
    before = stored_files()

    response = client_for(orders_staff).post(
        _poster_url(asset), {"poster": upload("poster.png", png(), "image/png")}, format="multipart"
    )

    assert response.status_code == 400, response.content
    assert not _has_poster(asset)
    assert stored_files() == before


# ---------------------------------------------------------------------------
# A poster must really be a JPEG, PNG, GIF or WebP
# ---------------------------------------------------------------------------

NOT_A_POSTER = {
    "web page named .png": ("poster.png", HTML_PAGE, "image/png"),
    "web page named .jpg": ("poster.jpg", HTML_PAGE, "image/jpeg"),
    "SVG with script": ("poster.svg", svg("<script>alert(1)</script>"), "image/svg+xml"),
    "SVG named .png": ("poster.png", svg(""), "image/png"),
    "PDF": ("poster.pdf", PDF_DOCUMENT, "application/pdf"),
    "BMP image": ("poster.bmp", bmp(), "image/bmp"),
    "truncated PNG": ("poster.png", png()[:40], "image/png"),
    "empty file": ("poster.png", b"", "image/png"),
}


@pytest.mark.parametrize("name", NOT_A_POSTER)
@pytest.mark.parametrize("kind", ["video", "3d model"])
def test_a_poster_that_is_not_a_real_raster_image_is_refused(client_for, orders_staff, kind, name):
    asset = _asset(kind, uploader=orders_staff)
    filename, data, content_type = NOT_A_POSTER[name]
    before = stored_files()

    response = client_for(orders_staff).post(
        _poster_url(asset), {"poster": upload(filename, data, content_type)}, format="multipart"
    )

    assert response.status_code == 400, response.content
    assert not _has_poster(asset)
    assert stored_files() == before


def test_a_poster_request_without_a_file_is_refused(client_for, orders_staff):
    asset = _asset("video", uploader=orders_staff)

    response = client_for(orders_staff).post(_poster_url(asset), {}, format="multipart")

    assert response.status_code == 400
    assert not _has_poster(asset)


# ---------------------------------------------------------------------------
# A real image is stored under the extension of what it is
# ---------------------------------------------------------------------------

REAL_POSTERS = {
    "PNG with a script in it, named .html": (png_with_script, "poster.html", ".png"),
    "PNG named .svg": (png, "poster.svg", ".png"),
    "JPEG named .png": (jpeg, "poster.png", ".jpg"),
    "GIF named .xml": (gif, "poster.xml", ".gif"),
    "WebP with no extension": (webp, "poster", ".webp"),
    "JPEG named .php.jpg": (jpeg, "poster.php.jpg", ".jpg"),
}


@pytest.mark.parametrize("name", REAL_POSTERS)
@pytest.mark.parametrize("kind", ["video", "3d model"])
def test_a_real_poster_is_stored_under_its_detected_extension(client_for, orders_staff, kind, name):
    asset = _asset(kind, uploader=orders_staff)
    make, filename, extension = REAL_POSTERS[name]
    data = make()

    response = client_for(orders_staff).post(
        _poster_url(asset),
        {"poster": upload(filename, data, "application/octet-stream")},
        format="multipart",
    )

    assert response.status_code == 200, response.content
    asset.refresh_from_db()
    assert asset.poster_image.name.lower().endswith(extension), asset.poster_image.name
    assert response.json()["poster_url"].lower().endswith(extension)
    assert read_stored(asset.poster_image) == data
