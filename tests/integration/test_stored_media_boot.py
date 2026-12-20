"""What every start does to media stored by earlier releases, and the exposed signing key.

docker-entrypoint.sh runs ``sanitize_stored_media --boot`` on every start. It only
does what needs no review: it re-sanitises stored SVGs in place (media library,
branding/ and shipping/carrier_logos/), moves a component signing key out of
the media folder, and quarantines what the media library never takes: files
named as pages, XML or scripts, and posters that aren't images. Where the web
server's rules for /media/ aren't confirmed, unreferenced files with such names
in the library's folder go too. Everything else is left for the report and
``--apply``.

A private key that was in the media folder may have been downloaded. When it is
moved out a marker is left beside it; the next run retires it as
``*.exposed-<time>`` (readable by the owner only), makes a new key pair, and signs
the approved components again, so they verify with the new key. A store that
never signed anything just retires the old key.
"""

import re
import shutil
from io import StringIO
from pathlib import Path

import pytest
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management import call_command

from media_library.models import MediaAsset
from tests.factories import UserFactory
from tests.upload_safety import HTML_PAGE, active_content, has_kept_drawing, png, svg

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.media_library]

DIRTY_SVG = svg(
    '<script>alert(1)</script><set attributeName="onclick" to="alert(2)"/>',
    attributes='\nonload="alert(3)"',
)
EXPOSED = re.compile(r"^(private|public)_key\.pem\.exposed-\d{14}$")


@pytest.fixture
def private(settings, tmp_path):
    """The private volume: backups (and the quarantine folder) and the signing keys."""
    settings.BACKUP_DIR = tmp_path / "backups"
    settings.COMPONENT_SIGNING_DIR = tmp_path / "signing"
    import design.component_signer as signing

    signing._signer_instance = None
    yield tmp_path
    signing._signer_instance = None


@pytest.fixture
def media():
    root = Path(settings.MEDIA_ROOT)
    yield root
    for folder in ("media_library", "branding", "shipping", "themes", "component_signing"):
        target = root / folder
        if target.exists():
            shutil.rmtree(target)


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def _asset(name, data, mime_type):
    asset = MediaAsset(
        title=name, file_size=len(data), mime_type=mime_type, uploaded_by=UserFactory()
    )
    asset.original_file.save(name, ContentFile(data), save=True)
    return asset


def _boot():
    out = StringIO()
    call_command("sanitize_stored_media", "--boot", stdout=out)
    return out.getvalue()


# ---------------------------------------------------------------------------
# --boot
# ---------------------------------------------------------------------------


def test_boot_resanitises_svgs_in_all_three_places_in_place(media, private):
    library = Path(_asset("logo.svg", DIRTY_SVG, "image/svg+xml").original_file.path)
    branding = _write(media / "branding/logo.svg", DIRTY_SVG)
    carrier = _write(media / "shipping/carrier_logos/courier.svg", DIRTY_SVG)

    _boot()

    for path in (library, branding, carrier):
        clean = path.read_bytes()  # same name, so links to it keep working
        assert active_content(clean) == [], path
        assert b"alert" not in clean
        assert has_kept_drawing(clean)
    originals = sorted((private / "backups/media-quarantine/svg-originals").rglob("*.orig"))
    assert len(originals) == 3
    assert all(o.read_bytes() == DIRTY_SVG for o in originals)
    assert all(o.stat().st_mode & 0o777 == 0o600 for o in originals)


@pytest.fixture
def rules(monkeypatch):
    """Whether the web server's rules for /media/ are confirmed (not, by default)."""
    from core import nginx_media

    state = {"status": "not_mounted"}
    monkeypatch.setattr(nginx_media, "media_rules_status", lambda *a, **k: state["status"])
    return state


def _video_with_poster(name, data):
    video = _asset("clip.mp4", b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 64, "video/mp4")
    video.poster_image.save(name, ContentFile(data), save=True)
    return video


def test_boot_quarantines_pages_and_posters_the_library_never_takes(media, private, rules):
    page = _asset("page.html", HTML_PAGE, "text/html")
    page_path = Path(page.original_file.path)
    html_poster = _video_with_poster("poster.html", HTML_PAGE)
    html_poster_path = Path(html_poster.poster_image.path)
    disguised = _video_with_poster("poster.png", HTML_PAGE)
    real = _video_with_poster("poster.png", png())
    script = _write(media / "media_library/2025/01/stray.js", b"alert(1)")
    theme_page = _write(media / "themes/demo/index.html", HTML_PAGE)
    photo = _asset("photo.png", png(), "image/png")

    _boot()

    quarantine = private / "backups/media-quarantine/files"
    for gone in (page_path, html_poster_path, script):
        assert not gone.exists()
    assert sorted(p.read_bytes() for p in quarantine.rglob("*") if p.is_file()) == sorted(
        [HTML_PAGE, HTML_PAGE, HTML_PAGE, b"alert(1)"]
    )
    page.refresh_from_db()
    assert page.is_deleted and page.original_file.name.endswith(".png")
    for video in (html_poster, disguised):
        video.refresh_from_db()
        assert not video.poster_image
    real.refresh_from_db()
    assert Path(real.poster_image.path).read_bytes() == png()
    assert theme_page.read_bytes() == HTML_PAGE  # another feature's folder: only listed
    assert Path(photo.original_file.path).read_bytes() == png()


def test_with_the_rules_confirmed_unreferenced_files_are_left_for_the_report(media, private, rules):
    rules["status"] = "ok"
    page = _asset("page.xml", b"<?xml version='1.0'?><x/>", "text/xml")
    script = _write(media / "media_library/2025/01/stray.js", b"alert(1)")

    _boot()

    assert script.read_bytes() == b"alert(1)"
    page.refresh_from_db()
    assert page.is_deleted  # an asset named as a page goes all the same


def test_a_second_boot_finds_nothing_more(media, private, rules):
    _asset("page.html", HTML_PAGE, "text/html")
    _video_with_poster("poster.html", HTML_PAGE)
    _boot()
    quarantined = sorted((private / "backups/media-quarantine").rglob("*"))

    output = _boot()

    assert sorted((private / "backups/media-quarantine").rglob("*")) == quarantined
    assert "quarantined" not in output


def test_boot_moves_a_signing_key_out_of_media(media, private):
    key = b"-----BEGIN PRIVATE KEY-----\nkept in media by 1.9.1\n-----END PRIVATE KEY-----\n"
    _write(media / "component_signing/private_key.pem", key)
    _write(media / "component_signing/public_key.pem", b"-----BEGIN PUBLIC KEY-----\n")

    _boot()

    assert not (media / "component_signing").exists()
    kept = [p for p in (private / "signing").iterdir() if p.read_bytes() == key]
    assert len(kept) == 1
    assert kept[0].stat().st_mode & 0o777 == 0o600


def test_boot_is_quiet_when_there_is_nothing_to_do(media, private):
    _asset("logo.svg", DIRTY_SVG, "image/svg+xml")
    _write(media / "branding/logo.svg", DIRTY_SVG)
    _boot()

    assert _boot() == ""


# ---------------------------------------------------------------------------
# The signing key that was in the media folder
# ---------------------------------------------------------------------------


def _component(name, review_status="approved"):
    from design.models import ComponentStore

    component = ComponentStore.objects.create(
        component_type=name,
        display_name=name.title(),
        version="1.0.0",
        author="Spwig",
        description="",
        review_status=review_status,
        render_mode="server",
    )
    component.package_file.save(f"{name}.zip", ContentFile(f"package {name}".encode()), save=True)
    return component


@pytest.fixture
def store_signed_in_media(media, private, settings):
    """A 1.9.1 store: its key pair in MEDIA_ROOT/component_signing, an approved component
    signed with it. Returns (approved component, old private key bytes)."""
    import design.component_signer as signing

    legacy = media / signing.LEGACY_KEYS_FOLDER
    old = signing.ComponentSigner.__new__(signing.ComponentSigner)
    old.keys_dir = legacy
    old.private_key_path = legacy / signing.PRIVATE_KEY_NAME
    old.public_key_path = legacy / signing.PUBLIC_KEY_NAME
    legacy.mkdir(parents=True)
    old.generate_keypair()
    component = _component("hero_banner")
    assert old.sign_component(component)[0]
    component.save()
    return component, old.private_key_path.read_bytes()


def _signing_dir(private):
    return private / "signing"


def test_a_key_found_in_media_is_moved_and_marked_then_replaced_on_the_next_run(
    store_signed_in_media, private, media
):
    import design.component_signer as signing

    component, old_key = store_signed_in_media
    old_signature = component.signature
    keys = _signing_dir(private)

    # Any use of the signer (here: checking a component) moves the key and marks it.
    assert component.verify_integrity()[0] is True
    assert not (media / signing.LEGACY_KEYS_FOLDER).exists()
    assert (keys / signing.PRIVATE_KEY_NAME).read_bytes() == old_key
    assert (keys / signing.EXPOSED_MARKER).exists()
    assert not [p for p in keys.iterdir() if EXPOSED.match(p.name)]

    # The next run replaces it.
    output = _boot()

    retired = sorted(p for p in keys.iterdir() if EXPOSED.match(p.name))
    assert [p.name.split(".exposed-")[0] for p in retired] == ["private_key.pem", "public_key.pem"]
    assert all(p.stat().st_mode & 0o777 == 0o600 for p in retired)
    assert retired[0].read_bytes() == old_key
    new_key = keys / signing.PRIVATE_KEY_NAME
    assert new_key.read_bytes() != old_key
    assert new_key.stat().st_mode & 0o777 == 0o600
    assert (keys / signing.PUBLIC_KEY_NAME).exists()
    assert not (keys / signing.EXPOSED_MARKER).exists()
    assert "re-signed 1 approved components" in output

    component.refresh_from_db()
    assert component.signature != old_signature
    signing._signer_instance = None  # as a fresh process would
    assert component.verify_integrity()[0] is True
    assert signing.ComponentSigner().verify_component(component)[0] is True


def test_the_replacement_happens_once(store_signed_in_media, private):
    import design.component_signer as signing

    component, _ = store_signed_in_media
    component.verify_integrity()
    _boot()
    keys = _signing_dir(private)
    new_key = (keys / signing.PRIVATE_KEY_NAME).read_bytes()
    component.refresh_from_db()
    signature = component.signature

    assert signing.rotate_exposed_key() == []
    _boot()

    assert (keys / signing.PRIVATE_KEY_NAME).read_bytes() == new_key
    component.refresh_from_db()
    assert component.signature == signature
    assert len([p for p in keys.iterdir() if EXPOSED.match(p.name)]) == 2


def test_a_key_moved_at_boot_is_replaced_in_the_same_run(store_signed_in_media, private):
    """At boot nothing has used the signer yet: the move and the replacement are one run."""
    import design.component_signer as signing

    component, old_key = store_signed_in_media

    _boot()

    keys = _signing_dir(private)
    assert (keys / signing.PRIVATE_KEY_NAME).read_bytes() != old_key
    signing._signer_instance = None
    component.refresh_from_db()
    assert component.verify_integrity()[0] is True


def test_a_store_that_signed_nothing_only_retires_the_key(media, private):
    import design.component_signer as signing

    old_key = b"-----BEGIN PRIVATE KEY-----\nnever used\n-----END PRIVATE KEY-----\n"
    _write(media / "component_signing/private_key.pem", old_key)
    _component("footer", review_status="pending")  # not signed

    output = _boot()

    keys = _signing_dir(private)
    assert not (keys / signing.PRIVATE_KEY_NAME).exists()
    [retired] = [p for p in keys.iterdir() if EXPOSED.match(p.name)]
    assert retired.read_bytes() == old_key
    assert retired.stat().st_mode & 0o777 == 0o600
    assert not (keys / signing.EXPOSED_MARKER).exists()
    assert "no signed components" in output


def test_after_retiring_the_next_signing_makes_a_new_key(media, private):
    import design.component_signer as signing

    old_key = b"-----BEGIN PRIVATE KEY-----\nnever used\n-----END PRIVATE KEY-----\n"
    _write(media / "component_signing/private_key.pem", old_key)
    _boot()
    component = _component("header")

    ok, message = component.sign_package()
    component.save()

    assert ok, message
    new_key = (_signing_dir(private) / signing.PRIVATE_KEY_NAME).read_bytes()
    assert new_key != old_key and new_key.startswith(b"-----BEGIN PRIVATE KEY-----")
    assert component.verify_integrity()[0] is True


def test_a_failed_re_signing_keeps_the_marker_and_the_next_run_finishes_it(
    store_signed_in_media, private, monkeypatch
):
    import design.component_signer as signing

    component, _ = store_signed_in_media
    keys = _signing_dir(private)
    real_sign = signing.ComponentSigner.sign_component
    monkeypatch.setattr(
        signing.ComponentSigner, "sign_component", lambda self, c: (False, "disk full")
    )

    output = _boot()

    assert "could not be re-signed" in output
    assert (keys / signing.EXPOSED_MARKER).exists()
    new_key = (keys / signing.PRIVATE_KEY_NAME).read_bytes()

    monkeypatch.setattr(signing.ComponentSigner, "sign_component", real_sign)
    _boot()

    assert not (keys / signing.EXPOSED_MARKER).exists()
    assert (keys / signing.PRIVATE_KEY_NAME).read_bytes() == new_key  # not replaced again
    assert len([p for p in keys.iterdir() if EXPOSED.match(p.name)]) == 2
    signing._signer_instance = None
    component.refresh_from_db()
    assert component.verify_integrity()[0] is True


def test_a_package_changed_since_it_was_signed_is_not_signed_again(store_signed_in_media, private):
    import design.component_signer as signing

    component, _ = store_signed_in_media
    old_signature = component.signature
    Path(component.package_file.path).write_bytes(b"package changed on disk")

    output = _boot()

    assert "left hero_banner unsigned" in output
    component.refresh_from_db()
    assert component.signature == old_signature
    signing._signer_instance = None
    assert component.verify_integrity()[0] is False
    assert not (_signing_dir(private) / signing.EXPOSED_MARKER).exists()  # nothing to retry


def test_a_second_rotation_waits_for_the_first_and_then_has_nothing_to_do(private):
    import threading

    import design.component_signer as signing

    keys = _signing_dir(private)
    signing.write_key_file(keys / signing.EXPOSED_MARKER, b"", 0o600)
    result = {}

    with signing._rotation_lock(keys):  # the first rotation, in another process
        second = threading.Thread(target=lambda: result.update(done=signing.rotate_exposed_key()))
        second.start()
        second.join(0.5)
        assert second.is_alive()  # waiting for the lock
        (keys / signing.EXPOSED_MARKER).unlink()  # the first one finishes
    second.join(5)

    assert result["done"] == []


def test_a_link_at_the_temporary_name_is_never_written_through(media, private, monkeypatch):
    import media_library.management.commands.sanitize_stored_media as command

    victim = private / "victim"
    victim.write_bytes(b"untouched")
    logo = _write(media / "branding/logo.svg", DIRTY_SVG)
    monkeypatch.setattr(command.secrets, "token_hex", lambda n: "fixed")
    (logo.parent / ".logo.svg.fixed.sanitising").symlink_to(victim)

    output = _boot()

    assert victim.read_bytes() == b"untouched"
    assert logo.read_bytes() == DIRTY_SVG  # left for the next run
    assert "couldn't check" in output
