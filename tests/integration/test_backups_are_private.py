"""Database dumps must never land in the media folder, which is public."""

from pathlib import Path

import pytest
from asgiref.sync import async_to_sync
from django.conf import settings as django_settings
from django.urls import reverse

from management.models import DatabaseBackup, DeploymentBackup
from management.utils import DatabaseManager

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _body(response):
    async def read():
        return b"".join([piece async for piece in response.streaming_content])

    return async_to_sync(read)()


@pytest.fixture
def backup_dir(settings, tmp_path, monkeypatch):
    """A private folder, and a pg_dump that prints a line instead of dumping."""
    tools = tmp_path / "bin"
    tools.mkdir()
    pg_dump = tools / "pg_dump"
    pg_dump.write_text("#!/bin/sh\necho 'a dump'\n")
    pg_dump.chmod(0o755)
    monkeypatch.setenv("PATH", str(tools), prepend=":")
    settings.BACKUP_DIR = tmp_path / "private"
    monkeypatch.setattr("management.services.backup_service._in_container", lambda: False)
    return settings.BACKUP_DIR


def test_default_folder_is_outside_media():
    assert not Path(django_settings.BACKUP_DIR).is_relative_to(django_settings.BASE_DIR / "media")


@pytest.mark.parametrize("compression", ["gzip", "none"])
def test_dump_is_written_to_the_private_folder(backup_dir, settings, compression):
    result = DatabaseManager.create_backup("nightly", compression=compression)
    assert result["success"], result
    assert Path(result["file_path"]).parent == backup_dir
    assert backup_dir.stat().st_mode & 0o077 == 0
    assert not (Path(settings.MEDIA_ROOT) / "backups").exists()


def test_owner_can_download_a_dump_recorded_at_its_old_public_path(
    backup_dir, admin_user, client, settings
):
    backup_dir.mkdir()
    (backup_dir / "old.sql").write_text("a dump")
    backup = DatabaseBackup.objects.create(
        name="old", file_path=f"{settings.MEDIA_ROOT}/backups/old.sql", status="completed"
    )
    client.force_login(admin_user)
    response = client.get(reverse("admin:management_backup_download", args=[backup.pk]))
    assert _body(response) == b"a dump"


def test_dump_that_could_not_be_moved_is_still_downloadable(
    backup_dir, admin_user, client, settings
):
    old = Path(settings.MEDIA_ROOT) / "backups"
    old.mkdir()
    (old / "old.sql").write_text("a dump")
    try:
        backup = DatabaseBackup.objects.create(
            name="old", file_path=str(old / "old.sql"), status="completed"
        )
        client.force_login(admin_user)
        response = client.get(reverse("admin:management_backup_download", args=[backup.pk]))
        assert _body(response) == b"a dump"
    finally:
        (old / "old.sql").unlink()
        old.rmdir()


def test_backup_from_before_a_volume_was_added_is_still_downloadable(
    backup_dir, admin_user, client, settings, tmp_path
):
    """Adding a volume for backups changes the folder."""
    settings.BASE_DIR = tmp_path
    old = tmp_path / "logs" / "backups"
    old.mkdir(parents=True)
    (old / "old.tar.gz").write_text("a backup")
    backup = DeploymentBackup.objects.create(
        name="old", local_path=str(old / "old.tar.gz"), status="completed"
    )
    client.force_login(admin_user)
    response = client.get(reverse("admin:management_full_backup_download", args=[backup.pk]))
    assert _body(response) == b"a backup"


def test_download_cannot_leave_the_private_folder(backup_dir, admin_user, client):
    backup_dir.mkdir()
    (backup_dir.parent / "secret").write_text("secret")
    backup = DatabaseBackup.objects.create(
        name="x", file_path=str(backup_dir / ".." / "secret"), status="completed"
    )
    client.force_login(admin_user)
    response = client.get(reverse("admin:management_backup_download", args=[backup.pk]))
    assert response.status_code == 302
