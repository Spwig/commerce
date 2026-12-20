"""What every start quarantines in the media folder, and what it must leave alone.

``sanitize_stored_media --boot`` runs at every start without anyone looking, so it
may only move what is certainly unsafe: media library files named as a page, XML
or a script (whatever their case), and posters that aren't images. Until the web
server's rules for /media/ are confirmed (nginx reloaded with them), files with
those names in the library's folder that no asset points to go too.

It must never touch what the media library takes (images, video, PDF), files
other features write under /media/ (product feeds, themes, logos), or the
placeholders an earlier run left.
"""

import shutil
from io import StringIO
from pathlib import Path

import pytest
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management import call_command

from core import nginx_media
from media_library.models import MediaAsset
from tests.factories import UserFactory
from tests.upload_safety import HTML_PAGE, active_content, jpeg, png, svg

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.media_library]

DIRTY_SVG = svg("<script>alert(1)</script>", attributes=' onload="alert(2)"')
FEED = b'<?xml version="1.0"?><rss version="2.0"><channel><title>Feed</title></channel></rss>'


@pytest.fixture
def private(settings, tmp_path):
    settings.BACKUP_DIR = tmp_path / "backups"
    settings.COMPONENT_SIGNING_DIR = tmp_path / "signing"
    return tmp_path


@pytest.fixture
def media():
    root = Path(settings.MEDIA_ROOT)
    yield root
    for folder in ("media_library", "branding", "themes", "product_feeds", "backups"):
        if (root / folder).exists():
            shutil.rmtree(root / folder)


@pytest.fixture
def nginx_folder(monkeypatch, tmp_path):
    """The nginx config folder the boot run consults; its state is set per test."""
    folder = tmp_path / "nginx_conf"
    folder.mkdir()
    real_status = nginx_media.media_rules_status
    monkeypatch.setattr(
        nginx_media, "media_rules_status", lambda conf_dir=None: real_status(folder)
    )
    monkeypatch.setattr(nginx_media, "_nginx_check", lambda: (True, "ok"))
    monkeypatch.setattr(nginx_media, "_nginx_reload", lambda: (True, "ok"))
    (folder / "default.conf").write_text(
        "server {\n    location /media/ {\n        alias /var/www/media/;\n    }\n}\n"
    )
    return folder


def _confirm_rules(folder):
    assert nginx_media.ensure_media_rules(folder)[0] == "ok"
    assert nginx_media.media_rules_status(folder) == "ok"


def _asset(name, data, mime_type):
    asset = MediaAsset(
        title=name, file_size=len(data), mime_type=mime_type, uploaded_by=UserFactory()
    )
    asset.original_file.save(name, ContentFile(data), save=True)
    return asset


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def _boot():
    out = StringIO()
    call_command("sanitize_stored_media", "--boot", stdout=out)
    return out.getvalue()


def _quarantined(private):
    folder = private / "backups/media-quarantine/files"
    return (
        sorted(p.read_bytes() for p in folder.rglob("*") if p.is_file()) if folder.exists() else []
    )


@pytest.mark.parametrize(
    "name, data",
    [
        ("page.HTML", HTML_PAGE),
        ("page.xhtml", HTML_PAGE),
        ("feed.rss", FEED),
        ("logo.svgz", b"\x1f\x8b\x08\x00compressed svg"),
        ("app.js", b"alert(1)"),
        ("shell.php", b"<?php echo 1; ?>"),
    ],
    ids=["upper-case .HTML", ".xhtml", ".rss", ".svgz", ".js", ".php"],
)
def test_boot_quarantines_a_library_file_named_as_something_a_browser_runs(
    media, private, nginx_folder, name, data
):
    _confirm_rules(nginx_folder)  # assets go whatever the web server does
    asset = _asset(name, data, "image/png")
    stored = Path(asset.original_file.path)

    _boot()

    assert not stored.exists()
    assert _quarantined(private) == [data]
    asset.refresh_from_db()
    assert asset.is_deleted
    assert asset.original_file.name.endswith(".png")
    assert Path(asset.original_file.path).is_file()  # a placeholder, never no file


def test_boot_leaves_alone_what_the_library_takes_and_what_others_own(media, private, nginx_folder):
    """With the web server's rules not confirmed: the widest the boot run ever reaches."""
    photo = _asset("photo.png", png(), "image/png")
    leaflet = _asset("leaflet.pdf", b"%PDF-1.4\n%inert\n", "application/pdf")
    logo = _asset("logo.svg", DIRTY_SVG, "image/svg+xml")
    video = _asset("clip.mp4", b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 64, "video/mp4")
    video.poster_image.save("poster.jpeg", ContentFile(jpeg()), save=True)
    others = {
        media / "product_feeds/google.xml": FEED,
        media / "themes/demo/index.html": HTML_PAGE,
        media / "branding/logo.png": png(),
        media / "media_library/2025/01/orphan.png": png(),
        media / "media_library/quarantined/earlier.png": png(),
    }
    for path, data in others.items():
        _write(path, data)

    _boot()

    assert _quarantined(private) == []
    assert not MediaAsset.all_objects.filter(is_deleted=True).exists()
    assert Path(photo.original_file.path).read_bytes() == png()
    assert Path(leaflet.original_file.path).read_bytes() == b"%PDF-1.4\n%inert\n"
    assert active_content(Path(logo.original_file.path).read_bytes()) == []  # sanitised, kept
    video.refresh_from_db()
    assert Path(video.poster_image.path).read_bytes() == jpeg()
    for path, data in others.items():
        assert path.read_bytes() == data, path


@pytest.mark.parametrize(
    "rules, moved",
    [("confirmed", False), ("waiting for nginx to reload", True), ("missing", True)],
)
def test_unreferenced_scripts_go_only_while_the_rules_are_not_confirmed(
    media, private, nginx_folder, rules, moved
):
    if rules != "missing":
        _confirm_rules(nginx_folder)
    if rules == "waiting for nginx to reload":
        (nginx_folder / nginx_media.RELOAD_PENDING).touch()
        assert nginx_media.media_rules_status(nginx_folder) == "reload_pending"
    stray = _write(media / "media_library/2025/01/stray.js", b"alert(1)")

    _boot()

    assert stray.exists() is not moved
    assert _quarantined(private) == ([b"alert(1)"] if moved else [])


def test_an_unreferenced_svg_with_script_is_made_safe_while_the_rules_are_not_confirmed(
    media, private, nginx_folder
):
    orphan = _write(media / "media_library/2025/01/orphan.svg", DIRTY_SVG)

    _boot()

    assert not orphan.exists() or active_content(orphan.read_bytes()) == []


def test_an_unreferenced_svg_that_cant_be_sanitised_is_quarantined(media, private, nginx_folder):
    orphan = _write(media / "media_library/2025/01/broken.svg", b"<svg><unclosed")

    _boot()

    assert not orphan.exists()
    assert _quarantined(private) == [b"<svg><unclosed"]


def test_with_the_rules_confirmed_an_unreferenced_svg_is_left_for_the_report(
    media, private, nginx_folder
):
    _confirm_rules(nginx_folder)
    orphan = _write(media / "media_library/2025/01/orphan.svg", DIRTY_SVG)

    _boot()

    assert orphan.read_bytes() == DIRTY_SVG
