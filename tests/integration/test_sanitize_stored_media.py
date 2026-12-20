"""Media stored by earlier releases is made safe: sanitize_stored_media and the signing key.

Earlier releases stored SVGs as uploaded, posters under the name sent, files of
any type, and kept the component signing key in the media folder. The command
reports all of it, --apply fixes it, and --boot (every start) does the parts
that need no review.
"""

import os
from io import StringIO
from pathlib import Path

import pytest
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management import CommandError, call_command

from media_library.models import MediaAsset
from tests.factories import UserFactory
from tests.upload_safety import HTML_PAGE, active_content, png, svg

pytestmark = [pytest.mark.django_db]

DIRTY_SVG = svg("<script>alert(1)</script>", attributes=' onload="alert(2)"')


@pytest.fixture(autouse=True)
def private_folders(settings, tmp_path):
    settings.BACKUP_DIR = tmp_path / "backups"
    settings.COMPONENT_SIGNING_DIR = tmp_path / "signing"
    return tmp_path


@pytest.fixture
def media():
    root = Path(settings.MEDIA_ROOT)
    yield root
    for folder in ("media_library", "branding", "shipping", "themes", "component_signing"):
        target = root / folder
        if target.is_symlink():
            target.unlink()
        elif target.exists():
            import shutil

            shutil.rmtree(target)


def _asset(name, data, mime_type, **fields):
    asset = MediaAsset(
        title=name, file_size=len(data), mime_type=mime_type, uploaded_by=UserFactory(), **fields
    )
    asset.original_file.save(name, ContentFile(data), save=True)
    return asset


def _run(*args):
    out = StringIO()
    call_command("sanitize_stored_media", *args, stdout=out)
    return out.getvalue()


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def test_a_dry_run_reports_and_changes_nothing(media):
    logo = _asset("logo.svg", DIRTY_SVG, "image/svg+xml")
    page = _asset("page.html", HTML_PAGE, "text/html")

    output = _run()

    assert "would re-sanitise" in output and "would quarantine" in output
    assert Path(logo.original_file.path).read_bytes() == DIRTY_SVG
    assert Path(page.original_file.path).read_bytes() == HTML_PAGE


def test_apply_sanitises_svgs_in_the_media_library_and_logo_folders(media, private_folders):
    logo = _asset("logo.svg", DIRTY_SVG, "image/svg+xml")
    carrier = _write(media / "shipping/carrier_logos/dhl.svg", DIRTY_SVG)
    brand = _write(media / "branding/favicon.svg", DIRTY_SVG)

    _run("--apply")

    for path in (Path(logo.original_file.path), carrier, brand):
        assert active_content(path.read_bytes()) == []
    originals = list((private_folders / "backups/media-quarantine/svg-originals").rglob("*.orig"))
    assert len(originals) == 3


def test_apply_quarantines_a_page_and_leaves_a_placeholder_never_an_empty_asset(media):
    page = _asset("page.html", HTML_PAGE, "text/html")
    stored = Path(page.original_file.path)

    _run("--apply")

    page = MediaAsset.all_objects.get(pk=page.pk)
    assert not stored.exists()
    assert page.is_deleted
    assert page.original_file.name.endswith(".png")
    assert page.mime_type == "image/png"
    assert Path(page.original_file.path).is_file()


def test_apply_removes_a_poster_that_is_a_page(media):
    video = _asset("clip.mp4", b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 64, "video/mp4")
    video.poster_image.save("poster.html", ContentFile(HTML_PAGE), save=True)
    poster = Path(video.poster_image.path)

    _run("--apply")

    video.refresh_from_db()
    assert not video.poster_image
    assert not poster.exists()


def test_inert_files_of_other_types_are_reported_not_moved(media):
    pdf = _asset("leaflet.pdf", b"%PDF-1.4\n1 0 obj<<>>endobj\n%%EOF", "application/pdf")

    output = _run("--apply")

    assert "left in place" in output
    assert Path(pdf.original_file.path).is_file()
    assert not MediaAsset.all_objects.get(pk=pdf.pk).is_deleted


def test_an_unreferenced_script_in_the_media_library_is_quarantined(media):
    script = _write(media / "media_library/2025/01/x.js", b"alert(1)")

    _run("--apply")

    assert not script.exists()


def test_a_link_out_of_media_does_not_stop_the_run(media, tmp_path):
    outside = _write(tmp_path / "outside/page.html", HTML_PAGE)
    (media / "media_library").mkdir(parents=True, exist_ok=True)
    os.symlink(outside.parent, media / "media_library/linked")
    _asset("photo.png", png(), "image/png")

    output = _run("--apply")

    assert "Summary" in output
    assert outside.exists()


def test_boot_sanitises_svgs_and_moves_only_what_the_library_never_takes(media):
    logo = _asset("logo.svg", DIRTY_SVG, "image/svg+xml")
    page = _asset("page.html", HTML_PAGE, "text/html")
    leaflet = _asset("leaflet.pdf", b"%PDF-1.4\n%inert\n", "application/pdf")

    _run("--boot")

    assert active_content(Path(logo.original_file.path).read_bytes()) == []
    assert MediaAsset.all_objects.get(pk=page.pk).is_deleted  # a page: quarantined
    assert Path(leaflet.original_file.path).exists()  # inert: left for the report
    assert not MediaAsset.all_objects.get(pk=leaflet.pk).is_deleted


def test_a_quarantine_folder_inside_media_is_refused(media):
    with pytest.raises(CommandError):
        call_command("sanitize_stored_media", "--quarantine-dir", str(media / "q"))


# ---------------------------------------------------------------------------
# The signing key that earlier releases kept in media
# ---------------------------------------------------------------------------


def _legacy_key(media, data=b"-----BEGIN PRIVATE KEY-----\nold\n"):
    return _write(media / "component_signing/private_key.pem", data)


def test_apply_moves_the_signing_key_out_of_media(media, private_folders):
    key = _legacy_key(media)

    _run("--apply")

    # Moved, then retired: it may have been served, and nothing was signed with it.
    [retired] = (private_folders / "signing").glob("private_key.pem.exposed-*")
    assert retired.read_bytes().startswith(b"-----BEGIN PRIVATE KEY-----")
    assert oct(retired.stat().st_mode & 0o777) == "0o600"
    assert not key.exists()


def test_the_key_is_never_deleted_when_both_places_are_one(media, settings):
    from design.component_signer import move_legacy_keys

    key = _legacy_key(media)
    settings.COMPONENT_SIGNING_DIR = key.parent

    assert move_legacy_keys()[0].startswith("refused")
    assert key.read_bytes().startswith(b"-----BEGIN")


def test_the_key_is_never_deleted_through_a_link(media, settings, tmp_path):
    from design.component_signer import move_legacy_keys

    key = _legacy_key(media)
    link = tmp_path / "signing-link"
    link.symlink_to(key.parent)
    settings.COMPONENT_SIGNING_DIR = link

    assert move_legacy_keys()[0].startswith("refused")
    assert key.read_bytes().startswith(b"-----BEGIN")


def test_a_different_key_already_kept_privately_is_not_overwritten(media, private_folders):
    from design.component_signer import move_legacy_keys

    key = _legacy_key(media)
    kept = _write(
        private_folders / "signing/private_key.pem", b"-----BEGIN PRIVATE KEY-----\nnew\n"
    )

    lines = move_legacy_keys()

    assert lines[0].startswith("left")
    assert kept.read_bytes().endswith(b"new\n")
    assert key.exists()


def _signed_component(signer):
    from design.models import ComponentStore

    component = ComponentStore.objects.create(
        component_type="hero_banner",
        display_name="Hero",
        version="1.0.0",
        author="Spwig",
        description="",
        review_status="approved",
        render_mode="server",
    )
    component.package_file.save("hero.zip", ContentFile(b"package"), save=True)
    ok, message = signer.sign_component(component)
    assert ok, message
    component.save()
    return component


def test_a_key_found_in_media_is_replaced_and_components_are_signed_again(
    media, private_folders, settings
):
    import design.component_signer as signing

    # A store that signed components with the key kept in media (1.9.1 and earlier).
    settings.COMPONENT_SIGNING_DIR = media / "component_signing"
    old_signer = signing.ComponentSigner.__new__(signing.ComponentSigner)
    old_signer.keys_dir = media / "component_signing"
    old_signer.private_key_path = old_signer.keys_dir / "private_key.pem"
    old_signer.public_key_path = old_signer.keys_dir / "public_key.pem"
    old_signer.keys_dir.mkdir(parents=True)
    old_signer.generate_keypair()
    component = _signed_component(old_signer)
    old_key = old_signer.private_key_path.read_bytes()
    old_signature = component.signature
    settings.COMPONENT_SIGNING_DIR = private_folders / "signing"
    signing._signer_instance = None

    output = _run("--boot")

    new_key = (private_folders / "signing/private_key.pem").read_bytes()
    assert new_key != old_key
    assert list((private_folders / "signing").glob("private_key.pem.exposed-*"))
    assert not (private_folders / "signing/.moved-from-media").exists()
    component.refresh_from_db()
    assert component.signature != old_signature
    signing._signer_instance = None
    assert component.verify_integrity()[0] is True
    assert "re-signed 1 approved components" in output


def test_a_key_found_in_media_with_nothing_signed_is_only_retired(media, private_folders):
    _legacy_key(media)

    _run("--boot")

    signing_dir = private_folders / "signing"
    assert not (signing_dir / "private_key.pem").exists()
    assert list(signing_dir.glob("private_key.pem.exposed-*"))
