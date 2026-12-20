"""manage.py private_files: what the shell backup scripts copy out of and back into the app.

deploy/scripts/backup.sh runs ``private_files export`` in the shop container for the
private uploads and, for an encrypted backup only (``--signing-keys``), the component
signing keys. restore.sh hands them back with ``private_files import``, which puts
each file back readable by the app only, owned by the app.
"""

import io
import shutil
import sys
import tarfile
from pathlib import Path

import pytest
from django.conf import settings
from django.core.management import CommandError, call_command

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

PACKAGE = "developer-submissions/2026/12/abc.zip"


@pytest.fixture
def private(settings, tmp_path):
    import design.component_signer as signing

    settings.PRIVATE_UPLOADS_DIR = tmp_path / "private-uploads"
    settings.COMPONENT_SIGNING_DIR = tmp_path / "component-signing"
    signing._signer_instance = None
    yield tmp_path
    signing._signer_instance = None


def _store_files():
    package = Path(settings.PRIVATE_UPLOADS_DIR) / PACKAGE
    package.parent.mkdir(parents=True)
    package.write_bytes(b"PK\x03\x04package")
    keys = Path(settings.COMPONENT_SIGNING_DIR)
    keys.mkdir(parents=True)
    (keys / "private_key.pem").write_bytes(b"-----BEGIN PRIVATE KEY-----\nkept\n")
    (keys / "public_key.pem").write_bytes(b"-----BEGIN PUBLIC KEY-----\nkept\n")
    (keys / ".moved-from-media").write_bytes(b"")


def _export(monkeypatch, *args):
    out = io.TextIOWrapper(io.BytesIO())
    monkeypatch.setattr(sys, "stdout", out)
    call_command("private_files", "export", *args)
    out.flush()
    return out.buffer.getvalue()


def _import(monkeypatch, stream):
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(stream)))
    out = io.StringIO()
    call_command("private_files", "import", stdout=out)
    return out.getvalue()


def _names(stream):
    with tarfile.open(fileobj=io.BytesIO(stream)) as tar:
        return sorted(tar.getnames())


def _tar(files):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


def test_export_has_the_private_uploads_and_never_the_keys_unless_asked(private, monkeypatch):
    _store_files()

    plain = _names(_export(monkeypatch))
    with_keys = _names(_export(monkeypatch, "--signing-keys"))

    assert plain == [f"private_uploads/{PACKAGE}"]
    assert with_keys == [
        f"private_uploads/{PACKAGE}",
        "signing/private_key.pem",
        "signing/public_key.pem",
    ]


def test_import_puts_the_files_back_readable_by_the_app_only(private, monkeypatch):
    _store_files()
    stream = _export(monkeypatch, "--signing-keys")
    package = Path(settings.PRIVATE_UPLOADS_DIR) / PACKAGE
    keys = Path(settings.COMPONENT_SIGNING_DIR)
    shutil.rmtree(settings.PRIVATE_UPLOADS_DIR)  # a new server
    (keys / "private_key.pem").unlink()
    (keys / "public_key.pem").write_bytes(b"-----BEGIN PUBLIC KEY-----\nnewer\n")

    output = _import(monkeypatch, stream)

    owner = Path(settings.BASE_DIR).stat()
    assert package.read_bytes() == b"PK\x03\x04package"
    assert package.stat().st_mode & 0o777 == 0o600
    assert package.parent.stat().st_mode & 0o777 == 0o700
    for name in ("private_key.pem", "public_key.pem"):
        key = keys / name
        assert key.read_bytes().endswith(b"kept\n")
        assert key.stat().st_mode & 0o777 == 0o600
        assert (key.stat().st_uid, key.stat().st_gid) == (owner.st_uid, owner.st_gid)
    [kept] = keys.glob("public_key.pem.replaced-*")
    assert kept.read_bytes().endswith(b"newer\n")  # never thrown away
    assert "restart the store" in output


@pytest.mark.parametrize(
    "name",
    [
        "private_uploads/../../escaped.zip",
        "/etc/cron.d/spwig",
        "signing/../private_key.pem",
        "signing/authorized_keys",
        "media/page.html",
    ],
)
def test_import_refuses_anything_that_isnt_a_private_file(private, monkeypatch, name):
    with pytest.raises(CommandError):
        _import(monkeypatch, _tar({name: b"x"}))

    assert not (private / "escaped.zip").exists()
    signing = Path(settings.COMPONENT_SIGNING_DIR)
    assert not signing.exists() or not any(signing.iterdir())
