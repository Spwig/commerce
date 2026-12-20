"""Developers' packages that a restored older backup put in the media folder move out again.

Spwig's marketplace (the developer portal) keeps submitted packages in private
storage. A backup from before that, restored onto a new server, brings them back
into MEDIA_ROOT after the migration that moves them has already run. The restore,
and every start, move them out again.
"""

from pathlib import Path

import pytest
from django.apps import apps
from django.conf import settings

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.skipif(
        not apps.is_installed("developer_portal"),
        reason="the developer portal is only installed on Spwig's marketplace (SPWIG_IS_HQ)",
    ),
]


def _submission(name):
    from developer_portal.models import ComponentSubmission, DeveloperProfile
    from tests.factories import UserFactory

    profile = DeveloperProfile.objects.create(
        user=UserFactory(), display_name="Dev", developer_slug="dev"
    )
    submission = ComponentSubmission(developer=profile, version="1.0.0")
    submission.package_file.name = name
    submission.save()
    return submission


@pytest.fixture
def private(settings, tmp_path, monkeypatch):
    from developer_portal.models import ComponentSubmission

    settings.MEDIA_ROOT = tmp_path / "media"
    storage = ComponentSubmission._meta.get_field("package_file").storage
    location = tmp_path / "private"
    monkeypatch.setattr(storage, "base_location", str(location))
    monkeypatch.setattr(storage, "location", str(location))
    return location


def test_a_package_restored_into_media_is_moved_to_private_storage(private):
    name = "developer/submissions/2026/11/old.zip"
    _submission(name)
    in_media = Path(settings.MEDIA_ROOT) / name
    in_media.parent.mkdir(parents=True, exist_ok=True)
    in_media.write_bytes(b"PK\x03\x04old")

    from developer_portal.storage import relocate_packages_from_media

    assert relocate_packages_from_media() == 1
    assert not in_media.exists()
    moved = private / name
    assert moved.read_bytes() == b"PK\x03\x04old"
    assert moved.stat().st_mode & 0o777 == 0o600
    assert relocate_packages_from_media() == 0  # nothing left to do


def test_boot_moves_packages_out_of_media(private):
    from io import StringIO

    from django.core.management import call_command

    name = "developer/submissions/2026/10/older.zip"
    _submission(name)
    in_media = Path(settings.MEDIA_ROOT) / name
    in_media.parent.mkdir(parents=True, exist_ok=True)
    in_media.write_bytes(b"PK\x03\x04older")

    call_command("sanitize_stored_media", "--boot", stdout=StringIO())

    assert not in_media.exists()
    assert (private / name).exists()
