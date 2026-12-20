"""Store-to-store sync can't put a web page, or anything outside its folders, in media.

Synced files land under MEDIA_ROOT, which the web server serves from the store's
own domain. They go through the media library's content check, and the target
path must stay inside the folders kept for synced media.
"""

import base64
from pathlib import Path

import pytest
from django.conf import settings

from core.models import SiteSettings
from migration.sync.media_transfer import import_media_file, safe_import_path
from tests.upload_safety import HTML_PAGE, png, svg

pytestmark = [pytest.mark.django_db]


@pytest.mark.parametrize(
    "target, expected",
    [
        ("synced_media/photo.png", "synced_media/photo.png"),
        ("media_library/2026/12/a.png", "media_library/2026/12/a.png"),
        ("synced_media/./photo.png", "synced_media/photo.png"),
        ("../etc/passwd", None),
        ("synced_media/../../etc/passwd", None),
        ("synced_media/../component_signing/private_key.pem", None),
        ("/etc/passwd", None),
        ("synced_media\\..\\x.png", None),
        ("themes/x.html", None),
        ("photo.png", None),
        ("", None),
    ],
)
def test_sync_paths_stay_in_the_folders_for_synced_media(target, expected):
    assert safe_import_path(target) == expected


def test_a_synced_image_is_saved_under_its_real_type():
    result = import_media_file(png(), "synced_media/photo.html")

    assert result["success"], result
    assert result["saved_path"].startswith("synced_media/photo")
    assert result["saved_path"].endswith(".png")
    assert (Path(settings.MEDIA_ROOT) / result["saved_path"]).read_bytes() == png()


@pytest.mark.parametrize(
    "target, data",
    [
        ("synced_media/page.html", HTML_PAGE),
        ("synced_media/page.png", HTML_PAGE),
        ("synced_media/../page.png", png()),
        ("themes/logo.png", png()),
    ],
    ids=["web page", "web page named .png", "path escaping the folder", "other folder"],
)
def test_a_synced_file_that_isnt_allowed_is_not_saved(target, data):
    before = {p for p in Path(settings.MEDIA_ROOT).rglob("*") if p.is_file()}

    result = import_media_file(data, target)

    assert result["success"] is False
    assert {p for p in Path(settings.MEDIA_ROOT).rglob("*") if p.is_file()} == before


def test_a_synced_svg_is_saved_as_its_clean_copy():
    document = svg("<script>alert(1)</script>", attributes=' onload="alert(2)"')

    result = import_media_file(document, "synced_media/logo.svg")

    assert result["success"], result
    stored = (Path(settings.MEDIA_ROOT) / result["saved_path"]).read_bytes()
    assert b"alert" not in stored


def _sync_logo(name, data):
    from migration.sync.serializers.site_settings import SiteSettingsSerializer

    settings_row = SiteSettings.get_settings()
    SiteSettingsSerializer()._import_files(
        settings_row, {"site_logo": {"data": base64.b64encode(data).decode(), "filename": name}}
    )
    settings_row.refresh_from_db()
    return settings_row.site_logo


def test_a_synced_logo_is_checked_and_stored_clean():
    logo = _sync_logo("logo.svg", svg("<script>alert(1)</script>"))

    assert logo is not None
    assert logo.mime_type == "image/svg+xml"
    assert b"alert" not in logo.original_file.read()


def test_a_synced_logo_that_is_a_web_page_is_not_stored():
    assert _sync_logo("logo.png", HTML_PAGE) is None


# ---------------------------------------------------------------------------
# Every other file field a sync imports is checked against what it takes
# ---------------------------------------------------------------------------


def _import(instance, field_name, name, data):
    from migration.sync.file_handler import import_file_field

    payload = {"data": base64.b64encode(data).decode(), "filename": name}
    return import_file_field(instance, field_name, payload)


def _stored(field_file):
    with field_file.open("rb") as f:
        return f.read()


def _ico():
    import io

    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGBA", (16, 16), (200, 30, 30, 255)).save(buffer, format="ICO")
    return buffer.getvalue()


def _zip():
    import io
    import zipfile

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as package:
        package.writestr("theme.json", "{}")
    return buffer.getvalue()


def test_a_synced_carrier_logo_is_checked_and_stored_clean():
    from shipping.models import CarrierPreset

    preset = CarrierPreset()
    assert _import(preset, "logo", "courier.svg", svg("<script>alert(1)</script>"))
    assert preset.logo.name.endswith(".svg")
    assert b"alert" not in _stored(preset.logo)

    renamed = CarrierPreset()
    assert _import(renamed, "logo", "courier.html", png())
    assert renamed.logo.name.endswith(".png")

    page = CarrierPreset()
    assert not _import(page, "logo", "courier.svg", HTML_PAGE)
    assert not page.logo


@pytest.mark.parametrize(
    "name, data",
    [("banner.png", HTML_PAGE), ("banner.svg", svg("")), ("banner.mp4", b"\x00" * 64)],
    ids=["a page named .png", "an SVG", "not an image"],
)
def test_a_synced_image_field_takes_only_raster_images(name, data):
    from catalog.models import Collection

    collection = Collection()
    assert not _import(collection, "banner_image", name, data)
    assert not collection.banner_image


def test_a_synced_image_field_stores_an_image_under_its_real_type():
    from catalog.models import Collection

    collection = Collection()
    assert _import(collection, "image", "cover.html", png())
    assert collection.image.name.endswith(".png")
    assert _stored(collection.image) == png()


def test_a_synced_favicon_may_be_an_icon():
    from design.models import GlobalDesignSettings

    design = GlobalDesignSettings()
    assert _import(design, "favicon", "favicon.ico", _ico())
    assert design.favicon.name.endswith(".ico")
    assert not _import(GlobalDesignSettings(), "logo", "logo.ico", HTML_PAGE)


def test_a_synced_theme_package_must_be_a_zip():
    from design.theme_models import Theme

    theme = Theme()
    assert not _import(theme, "package_file", "theme.zip", HTML_PAGE)
    assert not theme.package_file
    assert _import(theme, "package_file", "theme.html", _zip())
    assert theme.package_file.name.endswith(".zip")


def test_files_kept_privately_are_taken_as_they_are():
    """Digital products are never served from the store's domain: any type is a product."""
    from catalog.models import DigitalAsset
    from migration.sync.file_handler import checked_file

    assert checked_file(DigitalAsset(), "file", b"%PDF-1.7 ebook", "../ebook.pdf") == (
        "ebook.pdf",
        b"%PDF-1.7 ebook",
        None,
    )
