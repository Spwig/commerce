"""The shell backup scripts keep the private files, and the signing keys only when encrypted.

The private uploads and the component signing keys live outside the media folder
(so the web server never serves them). deploy/scripts/backup.sh gets them from the
app (``manage.py private_files export``), asking for the keys only for an encrypted
backup, as the admin's backups do; restore.sh hands them back
(``manage.py private_files import``), which puts them back readable by the app only.

These run the real scripts with bash, with stand-ins for docker and gpg.
"""

import io
import os
import re
import shutil
import subprocess
import tarfile
from pathlib import Path

import pytest
from django.conf import settings

REPO = Path(settings.BASE_DIR)
BACKUP_SH = REPO / "deploy/scripts/backup.sh"
RESTORE_SH = REPO / "deploy/scripts/restore.sh"
PACKAGE = "private_uploads/developer-submissions/2026/12/abc.zip"
KEYS = ("signing/private_key.pem", "signing/public_key.pem")

pytestmark = pytest.mark.skipif(
    not BACKUP_SH.exists() or shutil.which("bash") is None,
    reason="the backup scripts (deploy/) or bash are not part of this checkout",
)

FAKE_DOCKER = """#!/usr/bin/env bash
# Records each call. The app's export answers like manage.py private_files would.
echo "$*" >> "$FAKE/calls"
case "$*" in
    "compose exec -T shop python manage.py private_files export --signing-keys")
        cat "$FAKE/with_keys.tar" ;;
    "compose exec -T shop python manage.py private_files export")
        cat "$FAKE/uploads.tar" ;;
    *"private_files import")
        cat > "$FAKE/imported.tar" ;;
    *) exit 1 ;;
esac
"""

FAKE_GPG = """#!/usr/bin/env bash
# --output OUT ... --encrypt IN: "encrypts" by copying, or fails if asked to.
[ -f "$FAKE/gpg_fails" ] && exit 2
while [ $# -gt 0 ]; do
    case "$1" in
        --output) out="$2"; shift 2 ;;
        --encrypt) cp "$2" "$out"; exit 0 ;;
        *) shift ;;
    esac
done
exit 1
"""


def _tar(names):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as tar:
        for name in names:
            data = f"contents of {name}".encode()
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mode = 0o600
            tar.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


@pytest.fixture
def server(tmp_path):
    """An install folder, and docker and gpg stand-ins first on the PATH."""
    install = tmp_path / "install"
    install.mkdir()
    (install / ".env").write_text("POSTGRES_USER=spwig\n")
    fake = tmp_path / "fake"
    bin_dir = fake / "bin"
    bin_dir.mkdir(parents=True)
    for name, script in (("docker", FAKE_DOCKER), ("gpg", FAKE_GPG)):
        (bin_dir / name).write_text(script)
        (bin_dir / name).chmod(0o755)
    (fake / "uploads.tar").write_bytes(_tar([PACKAGE]))
    (fake / "with_keys.tar").write_bytes(_tar([PACKAGE, *KEYS]))
    env = {
        **os.environ,
        "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}",
        "FAKE": str(fake),
        "SPWIG_INSTALL_DIR": str(install),
    }
    return {"install": install, "fake": fake, "out": tmp_path / "backups", "env": env}


def _backup(server, *args):
    result = subprocess.run(
        ["bash", str(BACKUP_SH), "--quiet", "-o", str(server["out"]), *args],
        env=server["env"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    return result


def _archive_members(path):
    with tarfile.open(path) as tar:
        return {
            member.name.split("/", 1)[1]: member
            for member in tar.getmembers()
            if "/" in member.name and member.isfile()
        }


def test_a_full_backup_keeps_the_private_uploads_but_not_the_keys(server):
    result = _backup(server)

    assert result.returncode == 0, result.stderr
    [archive] = server["out"].glob("spwig_full_*.tar.gz")
    members = _archive_members(archive)
    assert PACKAGE in members
    assert not [name for name in members if name.startswith("signing/")]
    calls = (server["fake"] / "calls").read_text()
    assert "private_files export\n" in calls
    assert "--signing-keys" not in calls


def test_an_encrypted_backup_also_keeps_the_signing_keys_readable_by_the_owner_only(server):
    result = _backup(server, "--encrypt", "--gpg-key", "backups@example.com")

    assert result.returncode == 0, result.stderr
    # Nothing unencrypted is left beside it.
    assert [p.name for p in server["out"].iterdir()] == [
        p.name for p in server["out"].glob("spwig_full_*.tar.gz.gpg")
    ]
    [encrypted] = server["out"].glob("spwig_full_*.tar.gz.gpg")
    members = _archive_members(encrypted)  # the stand-in gpg only copies
    assert PACKAGE in members
    for key in KEYS:
        assert members[key].mode & 0o077 == 0, key


def test_encryption_is_never_skipped_by_leaving_the_backup_uncompressed(server):
    result = _backup(server, "--encrypt", "--gpg-key", "backups@example.com", "--no-compress")

    assert result.returncode == 0, result.stderr
    assert list(server["out"].glob("spwig_full_*.tar.gz.gpg"))
    assert not [p for p in server["out"].iterdir() if p.is_dir()]


def test_a_failed_encryption_leaves_no_backup_with_the_keys(server):
    (server["fake"] / "gpg_fails").touch()

    result = _backup(server, "--encrypt", "--gpg-key", "backups@example.com")

    assert result.returncode != 0
    assert list(server["out"].iterdir()) == []


def test_a_media_backup_keeps_the_private_uploads_only(server):
    result = _backup(server, "--type", "media", "--encrypt", "--gpg-key", "backups@example.com")

    assert result.returncode == 0, result.stderr
    [encrypted] = server["out"].glob("spwig_media_*.tar.gz.gpg")
    members = _archive_members(encrypted)
    assert PACKAGE in members
    assert not [name for name in members if name.startswith("signing/")]


# ---------------------------------------------------------------------------
# restore.sh hands them back to the app
# ---------------------------------------------------------------------------


def _restore_function():
    source = RESTORE_SH.read_text()
    function = re.search(r"^restore_private_files\(\) \{\n.*?^\}\n", source, re.S | re.M)
    assert function, "restore_private_files() not found in restore.sh"
    return function.group(0)


_RUN_RESTORE = """
log_info() { :; }; log_ok() { :; }; log_warn() { echo "WARN $*" >&2; }
set -euo pipefail
INSTALL_DIR="$1"; WORK_DIR="$2"; SKIP_MEDIA="$3"; SKIP_DB="$4"
eval "$5"
restore_private_files
"""


@pytest.mark.parametrize(
    "skip_media, skip_db, expected",
    [
        ("false", "false", [PACKAGE, *KEYS]),
        ("true", "false", list(KEYS)),
        ("false", "true", [PACKAGE]),
    ],
    ids=["everything", "--skip-media", "--skip-db"],
)
def test_restore_hands_the_private_files_back_to_the_app(
    server, tmp_path, skip_media, skip_db, expected
):
    work = tmp_path / "work"
    with tarfile.open(fileobj=io.BytesIO(_tar([PACKAGE, *KEYS]))) as tar:
        tar.extractall(work, filter="data")

    result = subprocess.run(
        ["bash", "-c", _RUN_RESTORE, "run", str(server["install"]), str(work)]
        + [skip_media, skip_db, _restore_function()],
        env=server["env"],
        capture_output=True,
        text=True,
        timeout=60,
    )

    assert result.returncode == 0, result.stderr
    assert "WARN" not in result.stderr
    calls = (server["fake"] / "calls").read_text()
    assert "compose run --rm --no-deps -T --entrypoint python shop" in calls
    with tarfile.open(server["fake"] / "imported.tar") as tar:
        assert sorted(m.name for m in tar.getmembers() if m.isfile()) == sorted(expected)
