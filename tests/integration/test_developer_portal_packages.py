"""Developers' packages on Spwig's marketplace are never served from its domain.

The developer portal (Spwig's own server only, SPWIG_IS_HQ) takes component
packages from outside developers. They were stored under /media/ with the name
the developer sent, so unreviewed files were served from Spwig's domain; and a
web page with a zip appended passed the zip check, which reads from the end.

Now a package must be named .zip and start like a zip; it is kept in
PRIVATE_UPLOADS_DIR (outside MEDIA_ROOT) as ``YYYY/MM/<random>.zip`` with no
public URL; reviewers download it through an admin page that checks their
permission.
"""

import hashlib
import io
import re
import zipfile
from pathlib import Path

import pytest
from django.apps import apps

if not apps.is_installed("developer_portal"):
    pytest.skip(
        "the developer portal runs on Spwig's own server only (SPWIG_IS_HQ)",
        allow_module_level=True,
    )

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from developer_portal.models import ComponentSubmission, DeveloperProfile
from developer_portal.storage import PrivateStorage
from tests.upload_safety import (
    HTML_PAGE,
    MODEL_BACKEND,
    owner,
    staff_with_categories,
    stored_files,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

STORED_NAME = re.compile(r"^\d{4}/\d{2}/[0-9a-f]{32}\.zip$")


def theme_package():
    """A small theme package that passes the portal's validation."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as package:
        package.writestr(
            "manifest.json",
            '{"name": "acme-theme", "version": "1.0.0", "display_name": "Acme Theme", '
            '"author": "Acme", "min_platform_version": "1.9.0"}',
        )
        package.writestr("css/theme.css", "body { color: #111; }")
        package.writestr("tokens.json", '{"colors": {}}')
    return buffer.getvalue()


@pytest.fixture(autouse=True)
def no_outside_calls(monkeypatch):
    """The portal asks the update server for component types, and sends email."""
    from django.core.cache import cache

    from developer_portal.services import component_types

    cache.delete(component_types.CACHE_KEY)
    monkeypatch.setattr(component_types, "_fetch_types_from_server", lambda: None)
    monkeypatch.setattr(
        "developer_portal.services.email_service.DeveloperEmailService.send_submission_received",
        lambda submission: None,
    )
    monkeypatch.setattr("geoip.providers.spwig.SpwigProvider.lookup", lambda *a, **k: None)
    yield
    cache.delete(component_types.CACHE_KEY)


@pytest.fixture
def private_folder(monkeypatch, tmp_path):
    """Keep this test's packages out of the checkout: the storage, pointed at tmp_path."""
    folder = tmp_path / "private-uploads" / "developer-submissions"
    field = ComponentSubmission._meta.get_field("package_file")
    monkeypatch.setattr(field, "storage", PrivateStorage(location=folder))
    return folder


@pytest.fixture
def developer():
    user = get_user_model().objects.create_user(
        "acme-dev", "dev@acme.test.invalid", "not-a-real-password"
    )
    DeveloperProfile.objects.create(
        user=user,
        developer_slug="acme",
        display_name="Acme",
        status=DeveloperProfile.Status.APPROVED,
        terms_accepted_at=timezone.now(),
    )
    client = Client()
    client.force_login(user, backend=MODEL_BACKEND)
    return client


def _submit(client, name, data):
    return client.post(
        reverse("developer_portal:submit"),
        {
            "package_file": SimpleUploadedFile(name, data, content_type="application/zip"),
            "component_type": "theme",
            "pricing_model": "free",
            "description": "A calm theme",
        },
    )


@pytest.fixture
def submitted(developer, private_folder):
    data = theme_package()
    response = _submit(developer, "acme-theme.zip", data)
    assert response.status_code == 302, response.content
    return ComponentSubmission.objects.get(), data


def _download_url(submission):
    return reverse("admin:developer_portal_componentsubmission_package", args=[submission.pk])


# ---------------------------------------------------------------------------
# What is taken
# ---------------------------------------------------------------------------


def test_a_package_is_kept_privately_under_a_random_zip_name(developer, private_folder):
    data = theme_package()
    media_before = stored_files()

    response = _submit(developer, "Acme Theme (final).zip", data)

    assert response.status_code == 302, response.content
    submission = ComponentSubmission.objects.get()
    assert STORED_NAME.match(submission.package_file.name), submission.package_file.name
    stored = private_folder / submission.package_file.name
    assert stored.read_bytes() == data
    assert submission.package_checksum == hashlib.sha256(data).hexdigest()
    assert submission.package_file.url == ""
    assert stored_files() == media_before  # nothing under MEDIA_ROOT


def test_the_package_storage_is_the_private_uploads_folder():
    storage = ComponentSubmission._meta.get_field("package_file").storage
    location = Path(storage.location).resolve()

    assert location == (Path(settings.PRIVATE_UPLOADS_DIR) / "developer-submissions").resolve()
    media_root = Path(settings.MEDIA_ROOT).resolve()
    assert media_root not in location.parents and location != media_root
    assert storage.url("2026/12/0123456789abcdef0123456789abcdef.zip") == ""


@pytest.mark.parametrize(
    "name, data, error",
    [
        ("acme-theme.html", theme_package(), "must be a .zip file"),
        ("acme-theme", theme_package(), "must be a .zip file"),
        ("acme-theme.zip", HTML_PAGE + theme_package(), "not a valid ZIP archive"),
        ("acme-theme.zip", HTML_PAGE, "not a valid ZIP archive"),
    ],
    ids=["named .html", "no extension", "web page with a zip appended", "web page"],
)
def test_a_package_that_is_not_a_zip_is_refused(developer, private_folder, name, data, error):
    media_before = stored_files()

    response = _submit(developer, name, data)

    assert response.status_code == 200  # the form again, with the errors
    assert error in response.content.decode()
    assert not ComponentSubmission.objects.exists()
    assert not private_folder.exists() or not any(private_folder.rglob("*.zip"))
    assert stored_files() == media_before


def test_the_polyglot_would_pass_a_check_that_reads_from_the_end():
    """Why the start of the file is checked: zipfile finds the zip in the page."""
    assert zipfile.is_zipfile(io.BytesIO(HTML_PAGE + theme_package()))


# ---------------------------------------------------------------------------
# Who can download it
# ---------------------------------------------------------------------------


def _reviewer_with_permission():
    user = staff_with_categories("package-reviewer", {"content": "view"})
    user.user_permissions.add(
        Permission.objects.get(
            content_type__app_label="developer_portal", codename="view_componentsubmission"
        )
    )
    return user


@pytest.mark.parametrize("who", ["store owner", "reviewer granted the permission"])
def test_reviewers_download_the_package_through_the_admin(submitted, who):
    submission, data = submitted
    user = owner("hq-owner") if who == "store owner" else _reviewer_with_permission()
    client = Client()
    client.force_login(user, backend=MODEL_BACKEND)

    response = client.get(_download_url(submission))

    assert response.status_code == 200
    assert response["Content-Type"] == "application/zip"
    assert response["Content-Disposition"].startswith("attachment")
    assert 'filename="acme-theme-1.0.0.zip"' in response["Content-Disposition"]
    assert b"".join(response.streaming_content) == data


def test_staff_without_the_permission_get_403(submitted):
    submission, _ = submitted
    client = Client()
    client.force_login(
        staff_with_categories("orders-clerk", {"orders": "full"}), backend=MODEL_BACKEND
    )

    response = client.get(_download_url(submission))

    assert response.status_code == 403
    assert b"PK\x03\x04" not in response.content


@pytest.mark.parametrize("who", ["the developer", "a customer", "nobody signed in"])
def test_people_outside_the_admin_cannot_download(submitted, who):
    submission, _ = submitted
    client = Client()
    if who == "the developer":
        client.force_login(submission.developer.user, backend=MODEL_BACKEND)
    elif who == "a customer":
        client.force_login(
            get_user_model().objects.create_user("shopper", "s@shop.test.invalid", "x"),
            backend=MODEL_BACKEND,
        )

    response = client.get(_download_url(submission))

    assert response.status_code in (302, 403)
    assert b"PK\x03\x04" not in response.content
    if response.status_code == 302:
        assert "login" in response["Location"]


def test_the_admin_page_offers_the_download_not_a_file_url(submitted):
    submission, _ = submitted
    client = Client()
    client.force_login(owner("hq-owner"), backend=MODEL_BACKEND)

    response = client.get(
        reverse("admin:developer_portal_componentsubmission_change", args=[submission.pk])
    )

    assert response.status_code == 200
    page = response.content.decode()
    assert _download_url(submission) in page
    assert Path(submission.package_file.name).name not in page
