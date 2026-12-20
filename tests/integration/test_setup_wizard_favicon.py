"""The favicon chosen in the setup wizard is saved, and only if it is an icon image.

The wizard's store step offers a favicon upload ("ICO, PNG or SVG"). It used to
fail every time (the media asset was created with a field the model doesn't have,
and the error was only logged), and its image field refused SVG. Now the file is
checked by content when the form is validated, so a bad file is shown under the
favicon field, and a good one goes through the media library's own upload path
(SVG sanitised) and becomes the store's favicon.
"""

import pytest
from django.test import Client
from django.urls import reverse

from core.models import SiteSettings
from media_library.models import MediaAsset
from setup_wizard.models import SetupProgress
from tests.upload_safety import (
    HTML_PAGE,
    MODEL_BACKEND,
    active_content,
    has_kept_drawing,
    ico,
    mp4,
    owner,
    png,
    read_stored,
    stored_files,
    svg,
    upload,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture(autouse=True)
def no_background_work(monkeypatch):
    """Record Celery dispatches (AVIF generation) instead of sending them to a broker."""
    from unittest.mock import MagicMock

    monkeypatch.setattr(
        "celery.app.task.Task.apply_async", MagicMock(return_value=MagicMock(id="test-task"))
    )


@pytest.fixture
def merchant():
    client = Client()
    client.force_login(owner("wizard-owner"), backend=MODEL_BACKEND)
    return client


def _save_store_step(client, favicon):
    return client.post(
        reverse("setup_wizard:api_step_save", args=["store"]),
        {"site_name": "Corner Shop", "site_url": "https://shop.example.com", "favicon": favicon},
    )


def _favicon():
    return SiteSettings.objects.get(pk=1).favicon


@pytest.mark.parametrize(
    "name, make, extension, mime_type",
    [
        ("favicon.ico", ico, ".ico", "image/x-icon"),
        ("favicon.png", png, ".png", "image/png"),
    ],
    ids=["ICO", "PNG"],
)
def test_an_icon_image_becomes_the_store_favicon(merchant, name, make, extension, mime_type):
    data = make()

    response = _save_store_step(merchant, upload(name, data))

    assert response.status_code == 200, response.content
    assert response.json()["success"] is True
    favicon = _favicon()
    assert isinstance(favicon, MediaAsset)
    assert favicon.mime_type == mime_type
    assert favicon.original_file.name.endswith(extension)
    assert read_stored(favicon.original_file) == data


def test_the_wizard_records_that_a_favicon_was_uploaded(merchant):
    response = _save_store_step(merchant, upload("favicon.png", png()))

    assert response.status_code == 200, response.content
    assert _favicon() is not None
    assert SetupProgress.get_progress().favicon_uploaded is True


def test_an_svg_favicon_is_saved_as_its_clean_copy(merchant):
    document = svg("<script>alert(1)</script>", attributes='\nonload="alert(2)"')

    response = _save_store_step(merchant, upload("favicon.svg", document))

    assert response.status_code == 200, response.content
    favicon = _favicon()
    assert favicon.mime_type == "image/svg+xml"
    assert favicon.original_file.name.endswith(".svg")
    stored = read_stored(favicon.original_file)
    assert active_content(stored) == []
    assert b"alert" not in stored
    assert has_kept_drawing(stored)


@pytest.mark.parametrize(
    "name, data",
    [
        ("favicon.html", HTML_PAGE),
        ("favicon.ico", HTML_PAGE),
        ("favicon.png", HTML_PAGE),
        ("favicon.mp4", mp4()),
        ("favicon.ico", png()),
    ],
    ids=["web page", "web page named .ico", "web page named .png", "MP4 video", "PNG named .ico"],
)
def test_a_favicon_that_is_not_an_icon_image_is_refused_under_the_favicon_field(
    merchant, name, data
):
    before = stored_files()

    response = _save_store_step(merchant, upload(name, data))

    assert response.status_code == 400, response.content
    body = response.json()
    assert body["success"] is False
    assert body["errors"].get("favicon"), body
    assert _favicon() is None
    assert not MediaAsset.all_objects.exists()
    assert stored_files() == before
