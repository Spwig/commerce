"""The media library takes only the types it is for, and only if the content matches.

Media is served from the store's own domain. Uploads used to be refused only by a
blocklist, so scripts, PDFs, BMPs and files whose name didn't match their content
were stored and served; an SVG was checked for substrings and kept as uploaded.

Now an upload passes only if its extension is one of: jpg/jpeg, png, gif, webp,
avif, ico, svg, mp4, mov, webm, mkv, avi, glb, gltf, hdr, and its content is that
type. An SVG is rebuilt by the SVG sanitiser and only the clean copy is stored.

Every refusal is proven by no new MediaAsset and nothing new in storage.
"""

import pytest
from django.test import Client
from django.urls import reverse
from rest_framework.test import APIClient

from media_library.models import MediaAsset
from tests.upload_safety import (
    HTML_PAGE,
    JAVASCRIPT,
    MODEL_BACKEND,
    PDF_DOCUMENT,
    PLAIN_TEXT,
    XML_DOCUMENT,
    XSL_STYLESHEET,
    active_content,
    avi,
    avif,
    bmp,
    gif,
    glb,
    gltf,
    has_kept_drawing,
    hdr,
    ico,
    jpeg,
    mkv,
    mov,
    mp4,
    png,
    read_stored,
    staff_with_categories,
    stored_files,
    svg,
    upload,
    webm,
    webp,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.media_library]

ASSETS = "/api/media/assets/"


@pytest.fixture(autouse=True)
def no_background_work(monkeypatch):
    """Record Celery dispatches (AVIF generation) instead of sending them to a broker."""
    from unittest.mock import MagicMock

    monkeypatch.setattr(
        "celery.app.task.Task.apply_async", MagicMock(return_value=MagicMock(id="test-task"))
    )


@pytest.fixture
def media_manager():
    client = APIClient()
    client.force_login(
        staff_with_categories("media-manager", {"media": "full"}), backend=MODEL_BACKEND
    )
    return client


@pytest.fixture
def orders_staff_client():
    """Uploads through the media picker, as on a shipping method form."""
    client = APIClient()
    client.force_login(
        staff_with_categories("orders-picker", {"orders": "full"}), backend=MODEL_BACKEND
    )
    return client


def _upload(client, name, data, title="Upload"):
    return client.post(ASSETS, {"title": title, "original_file": upload(name, data)})


def _assert_refused(response, before):
    assert response.status_code == 400, response.content
    assert "original_file" in response.json()
    assert not MediaAsset.all_objects.exists()
    assert stored_files() == before


# ---------------------------------------------------------------------------
# What is accepted
# ---------------------------------------------------------------------------

ACCEPTED = {
    "jpg": (jpeg, "image/jpeg"),
    "jpeg": (jpeg, "image/jpeg"),
    "png": (png, "image/png"),
    "gif": (gif, "image/gif"),
    "webp": (webp, "image/webp"),
    "avif": (avif, "image/avif"),
    "ico": (ico, "image/x-icon"),
    "mp4": (mp4, "video/mp4"),
    "mov": (mov, "video/quicktime"),
    "webm": (webm, "video/webm"),
    "mkv": (mkv, "video/x-matroska"),
    "avi": (avi, "video/x-msvideo"),
    "glb": (glb, "model/gltf-binary"),
    "gltf": (gltf, "model/gltf+json"),
    "hdr": (hdr, "image/hdr"),
}


@pytest.mark.parametrize("extension", ACCEPTED)
def test_each_media_type_is_accepted_when_its_content_matches(media_manager, extension):
    make, mime_type = ACCEPTED[extension]
    data = make()
    if data is None:
        pytest.skip("this Pillow build can't write AVIF")

    response = _upload(media_manager, f"sample.{extension}", data, title=f"A {extension}")

    assert response.status_code == 201, response.content
    asset = MediaAsset.objects.get(title=f"A {extension}")
    assert asset.mime_type == mime_type
    assert asset.original_file.name.endswith(f".{extension}")
    assert read_stored(asset.original_file) == data


def test_an_svg_is_accepted_and_only_its_clean_copy_is_stored(orders_staff_client):
    """The reported SVG tricks, sent through the media picker."""
    document = svg(
        "<script>fetch('/en/admin/')</script>"
        '<set attributeName="onmouseover" to="alert(1)"/>'
        '<rect width="1" height="1" onbegin="alert(2)"/>'
        "<foreignObject><body xmlns='http://www.w3.org/1999/xhtml'>"
        "<script>alert(3)</script></body></foreignObject>"
        '<a href="java&#9;script:alert(4)"><text>Go</text></a>'
        '<use href="https://attacker.example/sprite.svg#x"/>',
        attributes='\nonload="alert(5)" ONFOCUSIN="alert(6)"',
    )

    response = _upload(orders_staff_client, "logo.svg", document, title="Vector logo")

    assert response.status_code == 201, response.content
    asset = MediaAsset.objects.get(title="Vector logo")
    stored = read_stored(asset.original_file)
    assert asset.mime_type == "image/svg+xml"
    assert asset.original_file.name.endswith(".svg")
    assert stored != document
    assert active_content(stored) == []
    assert b"alert" not in stored and b"/en/admin/" not in stored
    assert has_kept_drawing(stored)


def test_an_svgs_doctype_never_reaches_storage(media_manager):
    """A DOCTYPE without entities is dropped (or the file refused): its
    attribute defaults would otherwise give every <svg> an onload."""
    document = svg(
        "", prolog='<?xml version="1.0"?><!DOCTYPE svg [<!ATTLIST svg onload CDATA "alert(1)">]>'
    )

    response = _upload(media_manager, "badge.svg", document, title="Badge")

    assert response.status_code in (201, 400), response.content
    for asset in MediaAsset.objects.filter(title="Badge"):
        stored = read_stored(asset.original_file)
        assert b"DOCTYPE" not in stored.upper()
        assert active_content(stored) == []


# ---------------------------------------------------------------------------
# What is refused
# ---------------------------------------------------------------------------

REFUSED_TYPES = {
    "html": ("page.html", HTML_PAGE),
    "htm": ("page.htm", HTML_PAGE),
    "xhtml": ("page.xhtml", HTML_PAGE),
    "shtml": ("page.shtml", HTML_PAGE),
    "xml": ("feed.xml", XML_DOCUMENT),
    "xsl": ("transform.xsl", XSL_STYLESHEET),
    "js": ("app.js", JAVASCRIPT),
    "txt": ("notes.txt", PLAIN_TEXT),
    "pdf": ("manual.pdf", PDF_DOCUMENT),
    "bmp": ("picture.bmp", bmp()),
    "svgz": ("logo.svgz", svg("")),
    "no extension": ("poster", png()),
}


@pytest.mark.parametrize("kind", REFUSED_TYPES)
def test_types_the_media_library_is_not_for_are_refused(media_manager, kind):
    name, data = REFUSED_TYPES[kind]
    before = stored_files()

    _assert_refused(_upload(media_manager, name, data), before)


CONTENT_MISMATCHES = {
    "web page named .png": ("poster.png", HTML_PAGE),
    "web page named .jpg": ("poster.jpg", HTML_PAGE),
    "web page named .gif": ("poster.gif", HTML_PAGE),
    "web page named .webp": ("poster.webp", HTML_PAGE),
    "web page named .svg": ("poster.svg", HTML_PAGE),
    "web page named .ico": ("favicon.ico", HTML_PAGE),
    "web page named .mp4": ("clip.mp4", HTML_PAGE),
    "web page named .glb": ("chair.glb", HTML_PAGE),
    "web page named .gltf": ("chair.gltf", HTML_PAGE),
    "web page named .hdr": ("sky.hdr", HTML_PAGE),
    "XML named .svg": ("feed.svg", XML_DOCUMENT),
    "PNG named .jpg": ("photo.jpg", png()),
    "JPEG named .gif": ("photo.gif", jpeg()),
    "PNG named .ico": ("favicon.ico", png()),
    "PNG named .svg": ("logo.svg", png()),
    "PNG named .mp4": ("clip.mp4", png()),
    "PNG named .glb": ("chair.glb", png()),
    "PNG named .hdr": ("sky.hdr", png()),
    "MP4 named .png": ("photo.png", mp4()),
    "JSON that isn't glTF": ("chair.gltf", b'{"not": "a model"}'),
}


@pytest.mark.parametrize("kind", CONTENT_MISMATCHES)
def test_files_whose_content_does_not_match_their_extension_are_refused(media_manager, kind):
    name, data = CONTENT_MISMATCHES[kind]
    before = stored_files()

    _assert_refused(_upload(media_manager, name, data), before)


BROKEN_FILES = {
    "SVG that doesn't parse": ("logo.svg", b'<svg xmlns="http://www.w3.org/2000/svg"><rect></svg>'),
    "SVG that declares entities": (
        "logo.svg",
        b'<?xml version="1.0"?><!DOCTYPE svg [<!ENTITY x "boom">]>'
        b'<svg xmlns="http://www.w3.org/2000/svg"><text>&x;</text></svg>',
    ),
    "SVG with an external entity": (
        "logo.svg",
        b'<?xml version="1.0"?><!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/passwd">]>'
        b'<svg xmlns="http://www.w3.org/2000/svg"><text>&x;</text></svg>',
    ),
    "ICO with a broken body": ("favicon.ico", ico()[:6] + b"\xff" * 40),
    "glTF that isn't JSON": ("chair.gltf", b'{"asset": {"version": "2.0"'),
    "empty PNG": ("photo.png", b""),
}


@pytest.mark.parametrize("kind", BROKEN_FILES)
def test_broken_files_are_refused(media_manager, kind):
    name, data = BROKEN_FILES[kind]
    before = stored_files()

    _assert_refused(_upload(media_manager, name, data), before)


@pytest.mark.parametrize(
    "name, data",
    [("photo.png", png()[:40]), ("photo.jpg", jpeg()[:30])],
    ids=["truncated PNG", "truncated JPEG"],
)
def test_truncated_raster_images_are_refused(media_manager, name, data):
    before = stored_files()

    _assert_refused(_upload(media_manager, name, data), before)


# ---------------------------------------------------------------------------
# Every way in goes through the same check
# ---------------------------------------------------------------------------


def _admin_upload(client, name, data):
    """The Django admin's media upload. Returns (response, the error about the file)."""
    response = client.post(
        reverse("admin:media_library_upload"), {"title": "Admin upload", "file": upload(name, data)}
    )
    errors = response.json().get("errors", {}) if response.status_code == 400 else {}
    assert set(errors) <= {"original_file"}, errors  # refused for the file, nothing else
    return response, errors.get("original_file")


def _ckeditor_upload(client, name, data):
    """The rich-text editor's image upload. Returns (response, its error message)."""
    response = client.post("/api/media/ckeditor-upload/", {"upload": upload(name, data)})
    error = response.json().get("error", {}).get("message") if response.status_code == 400 else None
    return response, error


@pytest.fixture
def content_editor():
    """Signed in through the browser, as the admin and the rich-text editor are used."""
    client = Client()
    client.force_login(
        staff_with_categories("content-editor", {"content": "full"}), backend=MODEL_BACKEND
    )
    return client


@pytest.mark.parametrize("route", [_admin_upload, _ckeditor_upload], ids=["admin", "CKEditor"])
@pytest.mark.parametrize(
    "name, data",
    [("poster.png", HTML_PAGE), ("poster.html", HTML_PAGE), ("pixel.php", png())],
    ids=["web page named .png", "web page", "PNG named .php"],
)
def test_other_upload_routes_refuse_what_the_media_library_refuses(
    content_editor, route, name, data
):
    before = stored_files()

    response, file_error = route(content_editor, name, data)

    assert response.status_code == 400, response.content
    assert file_error
    assert not MediaAsset.all_objects.exists()
    assert stored_files() == before


def test_the_rich_text_editor_still_takes_a_real_image(content_editor):
    """The control for the refusals above."""
    response, _ = _ckeditor_upload(content_editor, "banner.png", png())

    assert response.status_code == 200, response.content
    asset = MediaAsset.objects.get()
    assert asset.original_file.name.endswith(".png")


def test_the_admin_upload_takes_a_real_image(content_editor):
    """The admin's upload used to fail with a 500 on every valid file: the request
    it handed the serializer had no signed-in user for the processing job."""
    response, _ = _admin_upload(content_editor, "banner.png", png())

    assert response.status_code == 201, response.content
    body = response.json()
    asset = MediaAsset.objects.get()
    assert body["status"] == "success"
    assert body["id"] == str(asset.id)
    assert body["mime_type"] == "image/png"
    assert asset.original_file.name.endswith(".png")
    assert asset.uploaded_by.username == "content-editor"
