"""
Make and restore store backups from inside the app container.

An archive is ``spwig_<type>_<date>.tar.gz`` (plus ``.gpg`` when encrypted) holding one
folder: ``manifest.json``, ``database.dump``, ``media/``, ``private_uploads/`` (files
kept out of the media folder, such as developers' submitted packages), ``digital/``
(files of downloadable products), ``config/``, ``signing/`` (the component signing
keys, only in an encrypted backup) and, last, ``end.json`` with the number of entries.

A restore never touches the live database until it has a complete replacement. The
dump is loaded into a second database and brought up to the running version there.
Only then do the two databases swap names. If anything fails before the swap, the
store is exactly as it was. The replaced database is kept for a week.

The store is closed from before the safety backup until after the swap. Its API and
webhooks answer 503 and background jobs wait, so that orders and payments don't land in
the database being replaced. A request or job that was already running and takes longer
than we wait for it still could. That is the other reason to keep that database.

``config/`` is kept for setting up a new server by hand. A restore does not apply it:
an old ``.env`` would bring back old passwords and an old Spwig version. The signing
keys are put back with the database, because the signatures it holds were made with
them.
"""

import gzip
import hashlib
import io
import json
import logging
import os
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import zlib
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path, PurePosixPath
from types import SimpleNamespace

import psycopg2
from botocore.exceptions import ClientError
from celery import current_app
from django.conf import settings
from django.core import serializers
from django.core.cache import cache
from django.core.files.storage import FileSystemStorage, storages
from django.core.management.color import no_style
from django.db import DatabaseError, connection, connections, transaction
from django.utils import timezone
from packaging.version import InvalidVersion, Version

from core.middleware.maintenance import STORE_PAUSED_KEY
from core.version import __version__

from .system_status import SystemStatusService

logger = logging.getLogger(__name__)

CONTENTS = {
    "full": ("database", "media", "digital", "config"),
    "db": ("database",),
    "media": ("media", "digital"),
    "config": ("config",),
}
HAS_DATABASE = tuple(kind for kind, contents in CONTENTS.items() if "database" in contents)

# Most of the database's size, and no use to a restored store.
SKIP_TABLE_DATA = ("management_logentry", "django_session")

# Server settings the app can see. Which of these exist depends on the install.
CONFIG_SOURCES = {
    ".env": Path("/app/host_env"),
    "nginx": Path("/app/nginx_conf"),
    "certs": Path("/app/certs"),
    "components": Path("/app/components_data"),
}

# A new server needs these to read the saved payment, shipping and email passwords.
# Saved separately because not every install lets the app see its .env file.
KEYS = {
    "SPWIG_SECRET_KEY": "SECRET_KEY",
    "EMAIL_ENCRYPTION_KEY": "EMAIL_ENCRYPTION_KEY",
    "SHIPPING_ENCRYPTION_KEY": "SHIPPING_ENCRYPTION_KEY",
}

# After a change to .env or docker-compose.yml. A plain restart doesn't read them again,
# and nginx keeps the address of a container that was replaced.
APPLY_CHANGES = "docker compose up -d && docker compose restart nginx"

SPARE_SPACE = 1024**3
MAX_NAME = 63 - len("_replaced_20261231235959")
CHUNK = 1024 * 1024
WORK_PREFIX = "work_"
RESTORING = "Restoring a backup"  # the reason given for maintenance mode
PAUSE_SECONDS = 90  # how long the store stays paused if this process dies
SETTLE_SECONDS = 5  # for requests that had already started
JOB_SECONDS = 60  # for background jobs that had already started
KEEP_REPLACED = timedelta(days=7)
START_WITHIN = timedelta(minutes=10)


class BackupError(Exception):
    """A problem to show to the store owner as it is."""


def _no_progress(percent, step):
    pass


# =============================================================================
# One at a time, and recovering from an interruption
# =============================================================================


_lock = None  # the connection that holds the lock, while this process has it


@contextmanager
def only_one():
    """Refuse to start while another backup or restore is running.

    The lock belongs to a database connection, so it ends by itself if this process
    is killed. The cache can't hold it: entries are evicted, and a restore clears it.
    """
    global _lock
    db = connection.settings_dict
    try:
        lock = psycopg2.connect(
            host=settings.DIRECT_DB_HOST,
            port=settings.DIRECT_DB_PORT,
            user=db["USER"],
            password=db["PASSWORD"],
            dbname="postgres",
            connect_timeout=15,
            keepalives_idle=60,
        )
    except psycopg2.OperationalError as error:
        raise BackupError("Could not connect to the database server.") from error
    try:
        lock.autocommit = True
        with lock.cursor() as cursor:
            cursor.execute("SELECT pg_try_advisory_lock(hashtext(%s))", [f"backup {db['NAME']}"])
            if not cursor.fetchone()[0]:
                raise BackupError("Another backup or restore is still running. Try again later.")
        _lock = lock
        yield
    finally:
        _lock = None
        lock.close()


def _check_lock():
    """Stop if the connection that holds the lock was lost: another job may have started."""
    try:
        with _lock.cursor() as cursor:
            cursor.execute("SELECT 1")
    except (AttributeError, psycopg2.Error) as error:
        raise BackupError("Lost the connection to the database server. Try again.") from error


def _unfinished():
    from management.models import DeploymentBackup, SystemRestore

    return (
        DeploymentBackup.objects.exclude(status__in=["pending", "completed", "failed"]),
        SystemRestore.objects.exclude(status__in=["pending", "confirming", "completed", "failed"]),
    )


def _closed_marker():
    """A file that exists while the store is closed because of a restore, and only then.

    Not in the database, because a restore swaps that.
    """
    return Path(settings.BACKUP_DIR, "store-closed-by-restore")


def _waited_too_long():
    """Restores that no worker has started. By now, new orders could be lost in them."""
    from management.models import SystemRestore

    return SystemRestore.objects.filter(
        status="pending", created_at__lt=timezone.now() - START_WITHIN
    )


def was_interrupted():
    """True if something seems to be running. That may still be so: check the lock."""
    records = (*_unfinished(), _waited_too_long())
    return _closed_marker().exists() or any(found.exists() for found in records)


def recover():
    """Put right what a killed backup or restore left behind. Needs the lock.

    The live database is never half restored, so this only tidies up around it.
    """
    _waited_too_long().update(
        status="failed",
        error_message="It could not start in time, so nothing was changed. Try again.",
    )
    interrupted = "Interrupted: the server was restarted."
    for records in _unfinished():
        for record in records:
            logger.error("%s %s was interrupted", record._meta.verbose_name, record.pk)
            message = interrupted
            if record.status == "restoring_media" and not record.skip_database:
                message += " The database was restored, but maybe not all files were."
            type(record).objects.filter(pk=record.pk).update(status="failed", error_message=message)
    if _closed_marker().exists():
        _set_closed(False)
    folder = Path(settings.BACKUP_DIR)
    if folder.is_dir():
        for leftover in folder.glob(f"{WORK_PREFIX}*"):
            shutil.rmtree(leftover, ignore_errors=True)
        for leftover in folder.glob("*.partial"):
            leftover.unlink(missing_ok=True)
    _drop_quietly(f"{_database_name()}_restoring")


def _set_closed(closed):
    reason = RESTORING if closed else ""
    if not SystemStatusService.toggle_maintenance_mode(closed, reason):
        raise BackupError(f"Could not turn maintenance mode {'on' if closed else 'off'}.")
    if not closed:
        _closed_marker().unlink(missing_ok=True)


def _wait_for_jobs():
    """Wait a while for background jobs that had already started. New ones are held back."""
    deadline = time.monotonic() + JOB_SECONDS
    while time.monotonic() < deadline:
        try:
            workers = current_app.control.inspect(timeout=2).active() or {}
        except Exception:
            logger.exception("Could not ask which background jobs are running")
            return
        names = {job["name"] for jobs in workers.values() for job in jobs}
        running = {name for name in names if not name.startswith("management.")}
        if not running:
            return
        time.sleep(2)
    logger.warning("Going on with the restore while these jobs still run: %s", running)


@contextmanager
def _store_closed():
    """Close the store, including its API, webhooks and jobs, and put it back afterwards.

    Yields whether the owner had closed it already, and a check that it is still paused.
    """
    from core.models import SiteSettings

    def is_closed():
        return bool(
            SiteSettings.objects.filter(pk=1).values_list("maintenance_mode", flat=True).first()
        )

    was_closed = is_closed()
    if not was_closed:
        _prepare_folder()
        _closed_marker().touch()
        _set_closed(True)

    finished = threading.Event()

    def stay_paused():
        # Again and again, so that it can't be evicted, and ends if this process dies.
        while not finished.wait(PAUSE_SECONDS / 4):
            try:
                cache.set(STORE_PAUSED_KEY, True, PAUSE_SECONDS)
            except Exception:
                logger.exception("Could not keep the store paused, trying again")

    def check():
        if not keeper.is_alive() or not cache.get(STORE_PAUSED_KEY):
            raise BackupError("The store did not stay closed, so it was not restored. Try again.")

    keeper = threading.Thread(target=stay_paused, daemon=True)
    try:
        cache.set(STORE_PAUSED_KEY, True, PAUSE_SECONDS)
        keeper.start()
        time.sleep(SETTLE_SECONDS)
        _wait_for_jobs()
        yield SimpleNamespace(was_closed=was_closed, check=check)
    finally:
        finished.set()
        if keeper.is_alive():
            keeper.join()
        try:
            if is_closed() != was_closed:
                _set_closed(was_closed)
            _closed_marker().unlink(missing_ok=True)
        except (DatabaseError, BackupError):
            # Not raised, so that it doesn't hide the error that led here.
            logger.exception("Could not reopen the store. The recover_backups job will.")
        cache.delete(STORE_PAUSED_KEY)


# =============================================================================
# PostgreSQL tools
# =============================================================================


def _database_name():
    """The live database's name.

    PostgreSQL silently cuts names to 63 bytes. With a longer one, the name of the second
    database would be cut to that of another one, in the worst case the live one.
    """
    name = connection.settings_dict["NAME"]
    if len(name.encode()) > MAX_NAME:
        raise BackupError(
            f"The database's name is longer than {MAX_NAME} characters, which backups and "
            "restores can't work with."
        )
    return name


def _run(command, *, env=None, **kwargs):
    """Run a command and raise BackupError with its last error lines if it fails."""
    try:
        return subprocess.run(
            [str(part) for part in command],
            env={**os.environ, **(env or {})},
            stderr=subprocess.PIPE,
            check=True,
            **kwargs,
        )
    except FileNotFoundError as error:
        raise BackupError(f"{command[0]} is not installed on this server.") from error
    except subprocess.CalledProcessError as error:
        # One short line: the rest of a database error can quote customers' details.
        lines = error.stderr.decode(errors="replace").strip().splitlines() or ["no details"]
        line = next((line for line in lines if "error" in line.lower()), lines[-1])
        raise BackupError(f"{command[0]} failed: {line[:200]}") from error


def _pg(tool, database, *args, **kwargs):
    """Run a PostgreSQL tool directly against the server.

    The app itself connects through a pooler that shares connections between
    transactions, which these tools don't support.
    """
    db = connection.settings_dict
    env = {
        "PGHOST": settings.DIRECT_DB_HOST,
        "PGPORT": settings.DIRECT_DB_PORT,
        "PGUSER": db["USER"],
        "PGPASSWORD": db["PASSWORD"],
        "PGCONNECT_TIMEOUT": "15",
    }
    target = [] if database is None else ["-d", database]
    return _run([tool, *target, *args], env=env, **kwargs)


def _sql(database, *statements):
    args = ["-X", "-A", "-t", "-q", "-v", "ON_ERROR_STOP=1"]
    for statement in statements:
        args += ["-c", statement]
    return _pg("psql", database, *args, stdout=subprocess.PIPE).stdout.decode().strip()


def _name(value):
    return '"' + value.replace('"', '""') + '"'


def _text(value):
    return "'" + value.replace("'", "''") + "'"


# =============================================================================
# Files
# =============================================================================


def find_backup(recorded_path):
    """The file of a backup, or None.

    It can be in another private folder than the one in use now: adding a volume for
    backups changes BACKUP_DIR. Only the file's name is taken from the record.
    """
    name = Path(recorded_path or "").name
    base = Path(settings.BASE_DIR)
    folders = (
        Path(settings.BACKUP_DIR),
        base / "backups" / "store",
        base / "logs" / "backups",
        base / "backups",
        Path(settings.MEDIA_ROOT, "backups"),  # closed to visitors by docker-entrypoint.sh
    )
    return next((folder / name for folder in folders if name and (folder / name).is_file()), None)


def _in_container():
    return Path("/.dockerenv").exists()


def check_lasting(folder, what):
    """Refuse to use a folder that disappears when the container is replaced.

    That is so on an install whose compose file has no volume for it. Files written
    there are lost at the next upgrade, and the other containers never see them.
    """
    if not _in_container():
        return
    folder = Path(folder).resolve()
    if not any(os.path.ismount(path) for path in [folder, *folder.parents][:-1]):
        raise BackupError(
            f"There is no volume for {what}. Add one at {folder} to the web and background "
            "worker services in the store's docker-compose.yml file. Then run this in the "
            f"same folder: {APPLY_CHANGES}"
        )


def _prepare_folder():
    check_lasting(settings.BACKUP_DIR, "backups")
    folder = Path(settings.BACKUP_DIR)
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    return folder


def _check_media_folder():
    """Refuse if the media files are not in a folder that can be saved and restored."""
    if not isinstance(storages["default"], FileSystemStorage):
        raise BackupError(
            "This store keeps its media files in remote storage such as S3, which backups "
            "don't include. Use Database Only backups, skip media files when you restore, and "
            "turn on versioning for the storage itself."
        )
    check_lasting(settings.MEDIA_ROOT, "media files")


def _check_has_media():
    """An empty media folder in a store that has media is the wrong folder."""
    from media_library.models import MediaAsset

    if MediaAsset.objects.exists() and next(_media_files(), None) is None:
        raise BackupError(
            "The store has media files, but the background worker can't find any in "
            f"{settings.MEDIA_ROOT}. Check that folder's volume in docker-compose.yml."
        )


def _work_folder(parent):
    """A temporary folder on the same disk, removed afterwards even if a step fails."""
    return tempfile.TemporaryDirectory(dir=parent, prefix=WORK_PREFIX, ignore_cleanup_errors=True)


def _add_text(tar, name, text):
    data = text.encode()
    entry = tarfile.TarInfo(name)
    entry.size, entry.mtime, entry.mode = len(data), int(time.time()), 0o600
    tar.addfile(entry, io.BytesIO(data))


def give_to_owner_of(folder, path):
    """Background jobs run as root, and the web app must be able to read the file."""
    path.chmod(0o600)
    if os.geteuid() == 0:
        info = folder.stat()
        os.chown(path, info.st_uid, info.st_gid)


def _media_files():
    """Regular files under MEDIA_ROOT, with their sizes. Symbolic links are left out."""
    root = Path(settings.MEDIA_ROOT)
    for folder, _subfolders, names in os.walk(root):
        for name in sorted(names):
            path = Path(folder, name)
            try:
                info = path.lstat()
            except FileNotFoundError:
                continue  # deleted since the folder was listed
            if stat.S_ISREG(info.st_mode):
                yield path, path.relative_to(root), info.st_size


# The component signing keys (settings.COMPONENT_SIGNING_DIR) that a backup keeps.
SIGNING_KEY_FILES = ("private_key.pem", "public_key.pem")


def _private_upload_files():
    """Regular files under PRIVATE_UPLOADS_DIR, with their sizes. Links are left out."""
    root = Path(settings.PRIVATE_UPLOADS_DIR)
    if not root.is_dir():
        return
    for folder, _subfolders, names in os.walk(root):
        for name in sorted(names):
            path = Path(folder, name)
            try:
                info = path.lstat()
            except FileNotFoundError:
                continue
            if stat.S_ISREG(info.st_mode):
                yield path, path.relative_to(root), info.st_size


def _signing_key_files():
    """The component signing keys there are, as regular files."""
    folder = Path(settings.COMPONENT_SIGNING_DIR)
    for name in SIGNING_KEY_FILES:
        path = folder / name
        if path.is_file() and not path.is_symlink():
            yield path


def _digital_files():
    """The storage for downloadable products, and what is in it.

    Returns None for a store that has none, which then doesn't need the storage.
    """
    from catalog.models import DigitalAsset
    from core.storage import MinIODigitalAssetsStorage

    if not DigitalAsset.objects.exists():
        return None
    return list(MinIODigitalAssetsStorage().bucket.objects.all())


def need_space(folder, needed):
    free = shutil.disk_usage(folder).free
    if free < needed + SPARE_SPACE:
        raise BackupError(
            f"Not enough free disk space: about {(needed + SPARE_SPACE) / 1024**3:.1f} GB is "
            f"needed and {free / 1024**3:.1f} GB is free. Delete old backups or add space."
        )


def _database_size():
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_database_size(current_database())")
        return cursor.fetchone()[0]


def file_checksum(path):
    with open(path, "rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def _gpg(*args):
    """Run gpg with the store's backup passphrase and no saved keys. Returns its status."""
    if not settings.BACKUP_PASSPHRASE:
        raise BackupError(
            "Encrypted backups need a passphrase. Set BACKUP_PASSPHRASE in the store's .env "
            "file, and keep a copy of the passphrase somewhere else. Then run this in the same "
            f"folder: {APPLY_CHANGES}"
        )
    # Not in the work folder: gpg's socket in here only works with a short path.
    with tempfile.TemporaryDirectory(prefix="gpg", ignore_cleanup_errors=True) as home:
        command = ["gpg", "--homedir", home, "--batch", "--yes", "--no-tty", "--status-fd", "1"]
        command += ["--pinentry-mode", "loopback", "--passphrase-fd", "0", *args]
        result = _run(command, input=settings.BACKUP_PASSPHRASE.encode(), stdout=subprocess.PIPE)
    return [line.split()[1] for line in result.stdout.decode().splitlines() if " " in line]


def _decrypt(source, target):
    """Decrypt a backup, and make sure it was encrypted with the passphrase.

    gpg also "decrypts" a file that never was encrypted, without complaint. Anyone with
    access to the remote storage could put one there.
    """
    status = _gpg("-o", target, "--decrypt", source)
    try:
        inside = status[status.index("BEGIN_DECRYPTION") : status.index("END_DECRYPTION")]
    except ValueError:
        inside = []
    if not (
        {"DECRYPTION_OKAY", "GOODMDC"} <= set(inside)
        and status.count("PLAINTEXT") == inside.count("PLAINTEXT") == 1
    ):
        raise BackupError("The backup file was not encrypted with this store's passphrase.")


# =============================================================================
# Backup
# =============================================================================


def create_archive(backup_type="full", encrypt=False, progress=_no_progress):
    """Make an archive in BACKUP_DIR and return its path, size and manifest.

    Only an encrypted one has the server's settings and keys: backups are downloaded and
    copied to other places, and with the keys someone could read the saved passwords.
    The manifest returned also has the file's checksum, which a restore compares.
    """
    if backup_type not in CONTENTS:
        raise BackupError(f"Unknown backup type: {backup_type}")
    contents = [part for part in CONTENTS[backup_type] if encrypt or part != "config"]
    if not contents:
        raise BackupError("A backup of the server's settings and keys must be encrypted.")

    progress(5, "Getting ready...")
    folder = _prepare_folder()
    digital = _digital_files() if "digital" in contents else None
    if digital is None and "digital" in contents:
        contents.remove("digital")
    database_size = _database_size() if "database" in contents else 0
    needed = database_size + sum(entry.size for entry in digital or [])
    if "media" in contents:
        _check_media_folder()
        _check_has_media()
        needed += sum(size for _path, _relative, size in _media_files())
        needed += sum(size for _path, _relative, size in _private_upload_files())
    if "config" in contents and CONFIG_SOURCES["components"].is_dir():
        files = CONFIG_SOURCES["components"].rglob("*")
        needed += sum(path.lstat().st_size for path in files)
    need_space(folder, needed * (2 if encrypt else 1))

    now = timezone.now()
    # To the microsecond, so that two backups in one second can't share a file.
    name = f"spwig_{backup_type}_{now:%Y%m%d_%H%M%S_%f}"
    manifest = {
        "name": name,
        "type": backup_type,
        "timestamp": now.isoformat(),
        "version": __version__,
        "components": contents,
        "database_size": database_size,
    }

    with _work_folder(folder) as work:
        archive = Path(work, f"{name}.tar.gz")
        with tarfile.open(archive, "w:gz", compresslevel=1) as tar:
            _add_text(tar, f"{name}/manifest.json", json.dumps(manifest, indent=2))

            if "database" in contents:
                progress(10, "Saving the database...")
                dump = Path(work, "database.dump")
                skip = [f"--exclude-table-data={table}" for table in SKIP_TABLE_DATA]
                options = ["-Fc", "--no-owner", "--no-acl", *skip, "-f", dump]
                _pg("pg_dump", _database_name(), *options)
                tar.add(dump, f"{name}/database.dump")
                dump.unlink()

            if "media" in contents:
                # Listed after the database is saved, so every file it mentions is there.
                files = list(_media_files())
                # Two names for one file become two files. As a link, the second would
                # depend on the first.
                tar.dereference = True
                for index, (path, relative, _size) in enumerate(files):
                    if index % 500 == 0:
                        progress(40 + 30 * index // len(files), "Saving media files...")
                    try:
                        tar.add(path, f"{name}/media/{relative}", recursive=False)
                    except FileNotFoundError:
                        continue  # deleted since the list was made
                tar.dereference = False
                for path, relative, _size in _private_upload_files():
                    try:
                        tar.add(path, f"{name}/private_uploads/{relative}", recursive=False)
                    except FileNotFoundError:
                        continue

            if "digital" in contents:
                progress(72, "Saving downloadable products...")
                # After the media files: one that is moved here meanwhile is not missed.
                for item in _digital_files() or []:
                    entry = tarfile.TarInfo(f"{name}/digital/{item.key}")
                    try:
                        body = item.get()
                    except ClientError as error:
                        if error.response["Error"]["Code"] in ("NoSuchKey", "404"):
                            continue  # deleted since the list was made
                        raise
                    entry.size = body["ContentLength"]
                    entry.mtime = int(body["LastModified"].timestamp())
                    tar.addfile(entry, body["Body"])

            if "config" in contents:
                progress(78, "Saving server settings...")
                keys = {key: getattr(settings, source, None) for key, source in KEYS.items()}
                lines = [f"{key}={value}\n" for key, value in keys.items() if value]
                _add_text(tar, f"{name}/config/keys.env", "".join(lines))
                for label, source in CONFIG_SOURCES.items():
                    if source.exists():
                        tar.add(source, f"{name}/config/{label}")
                # A secret like the keys above: only ever in an encrypted backup.
                for path in _signing_key_files():
                    tar.add(path, f"{name}/signing/{path.name}", recursive=False)

            count = len(tar.getmembers())
            _add_text(tar, f"{name}/end.json", json.dumps({"entries": count}))

        progress(80, "Checking the backup...")
        _read_archive(archive)

        if encrypt:
            progress(88, "Encrypting the backup...")
            encrypted = Path(work, f"{archive.name}.gpg")
            options = ["--symmetric", "--cipher-algo", "AES256", "--compress-algo", "none"]
            _gpg(*options, "-o", encrypted, archive)
            archive = encrypted

        progress(95, "Finishing...")
        give_to_owner_of(folder, archive)
        manifest["sha256"] = file_checksum(archive)
        final = folder / archive.name
        archive.replace(final)

    return {"path": final, "size": final.stat().st_size, "manifest": manifest}


# =============================================================================
# Restore
# =============================================================================


@contextmanager
def _open_archive(path):
    """Read an archive from start to finish. Only at its end does gzip check its sum."""
    with gzip.open(path, "rb") as stream, tarfile.open(fileobj=stream, mode="r|") as tar:
        yield tar
        while stream.read(CHUNK):
            pass


def _read_archive(path, dump_to=None):
    """Read the whole archive, check every entry, and return its manifest.

    This finds a cut-off or damaged file before anything is changed.
    """
    manifest, end, has_dump, count = None, None, False, 0
    try:
        with _open_archive(path) as tar:
            for entry in tar:
                parts = PurePosixPath(entry.name).parts
                if entry.name.startswith("/") or ".." in parts or len(parts) < 2 or end:
                    raise BackupError("This is not a valid Spwig backup.")
                if parts[1:] == ("end.json",) and entry.isfile():
                    end = json.loads(tar.extractfile(entry).read(CHUNK))
                    continue
                count += 1
                if parts[1:] == ("manifest.json",) and entry.isfile():
                    manifest = json.loads(tar.extractfile(entry).read(CHUNK))
                elif parts[1:] == ("database.dump",) and entry.isfile():
                    has_dump = True
                    if dump_to:
                        need_space(dump_to.parent, entry.size)
                        with open(dump_to, "wb") as file:
                            shutil.copyfileobj(tar.extractfile(entry), file, CHUNK)
    except (tarfile.TarError, gzip.BadGzipFile, zlib.error, EOFError, ValueError) as error:
        raise BackupError("The backup file is damaged and can't be read.") from error
    if not isinstance(manifest, dict) or not manifest.get("version"):
        raise BackupError("This is not a valid Spwig backup.")
    if not isinstance(end, dict) or end.get("entries") != count:
        raise BackupError("The backup file is damaged: some of it is missing.")
    if "database" in manifest.get("components", []) and not has_dump:
        raise BackupError("The backup file is damaged: its database is missing.")
    return manifest


def _made_at(manifest):
    try:
        return datetime.fromisoformat(manifest["timestamp"]).astimezone(UTC)
    except (KeyError, TypeError, ValueError) as error:
        raise BackupError("This is not a valid Spwig backup.") from error


def _check_version(manifest):
    """Return True if the backup is from an older version and needs migrating."""
    try:
        made_with, running = Version(manifest["version"]), Version(__version__)
    except (InvalidVersion, TypeError) as error:
        raise BackupError("This is not a valid Spwig backup.") from error
    if made_with > running:
        raise BackupError(
            f"This backup was made with Spwig {made_with}, and this store runs {running}. "
            "Upgrade the store first."
        )
    return made_with < running


def _load_second_database(dump, name, needs_migrating, progress):
    """Fill a second database from the dump and check that a store can run on it."""
    live = _text(_database_name())
    encoding, collate, ctype = _sql(
        "postgres",
        "SELECT pg_encoding_to_char(encoding), datcollate, datctype "
        f"FROM pg_database WHERE datname = {live}",
    ).split("|")
    _sql("postgres", f"DROP DATABASE IF EXISTS {_name(name)} WITH (FORCE)")
    _sql(
        "postgres",
        f"CREATE DATABASE {_name(name)} TEMPLATE template0 ENCODING {_text(encoding)} "
        f"LC_COLLATE {_text(collate)} LC_CTYPE {_text(ctype)}",
    )
    _pg("pg_restore", name, "--no-owner", "--no-acl", "--exit-on-error", "--jobs=2", dump)

    if needs_migrating:
        progress(60, "Updating the restored data to this version...")
        _run(
            [sys.executable, "manage.py", "migrate", "--noinput"],
            cwd=settings.BASE_DIR,
            env={
                "DB_NAME": name,
                "DB_HOST": settings.DIRECT_DB_HOST,
                "DB_PORT": settings.DIRECT_DB_PORT,
                "PGBOUNCER_HOST": "",
            },
            stdout=subprocess.DEVNULL,
        )

    if _sql(name, "SELECT count(*) FROM auth_user WHERE is_superuser AND is_active") == "0":
        raise BackupError("The backup has no active store owner, so nobody could sign in.")


def _swap_databases(new, old, check):
    """Put the new database in the live one's place. The live one becomes ``old``.

    All in one transaction, so at every moment the store has exactly one of the two.
    A database can't be renamed while anyone is connected to it, so if the pooler gets
    back in between, try again. (Refusing connections meanwhile would be surer, but the
    pooler then stops trying for 15 seconds, and a crash would leave the store locked.)
    """
    live = _database_name()
    connections.close_all()
    for attempt in range(1, 21):
        check()
        try:
            _sql(
                "postgres",
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                f"WHERE datname IN ({_text(live)}, {_text(new)}) AND pid <> pg_backend_pid(); "
                f"ALTER DATABASE {_name(live)} RENAME TO {_name(old)}; "
                f"ALTER DATABASE {_name(new)} RENAME TO {_name(live)}",
            )
            return
        except BackupError as error:
            if "being accessed by other users" not in str(error) or attempt == 20:
                raise
            logger.info("The database is in use, trying the switch again (%s)", attempt)


def _wait_for_database(seconds=60):
    """The pooler can need a few seconds to notice that its connections are gone."""
    deadline = time.monotonic() + seconds
    while True:
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            return
        except DatabaseError:
            connections.close_all()
            if time.monotonic() > deadline:
                raise
            time.sleep(1)


@contextmanager
def _second_connection(name):
    """Let Django use the second database for a moment, as the alias this yields."""
    alias = "restoring"
    connections.settings[alias] = {
        **connections.settings["default"],
        "NAME": name,
        "HOST": settings.DIRECT_DB_HOST,
        "PORT": settings.DIRECT_DB_PORT,
    }
    try:
        yield alias
    finally:
        connections[alias].close()
        del connections[alias]
        del connections.settings[alias]


def _continue_numbering(second):
    """Make new records continue after the highest numbers used so far, not after those
    in the backup.

    Waiting jobs, payment providers and links still use the numbers given out since the
    backup. If they were used again, they would mean another customer's record.
    """
    query = (
        "SELECT schemaname, sequencename, last_value FROM pg_sequences WHERE last_value IS NOT NULL"
    )
    with connection.cursor() as cursor:
        cursor.execute(query)
        used = {(schema, name): value for schema, name, value in cursor.fetchall()}
    with second.cursor() as cursor:
        cursor.execute("SELECT schemaname, sequencename, last_value FROM pg_sequences")
        for schema, name, value in cursor.fetchall():
            highest = used.get((schema, name), 0)
            if highest > (value or 0):
                cursor.execute(
                    "SELECT setval(format('%%I.%%I', %s::text, %s::text)::regclass, %s)",
                    [schema, name, highest],
                )


def _carry_over_subscriptions(using, missing_are_deleted):
    """Keep the newest state of every subscription, with its billing logs.

    With an older state, a customer could be charged twice, charged after cancelling or
    pausing, or cancelled after paying. One that was cancelled by mistake stays cancelled
    too, and the owner can reactivate it. A charge is harder to undo.

    The live one is not always the newest: the store can be running on an older backup,
    when the owner undoes a restore or restores a second one on a new server. So the one
    that was changed last is kept. ``missing_are_deleted`` says that subscriptions which
    are only in the backup were deleted since, and not just unknown to the live database.

    Returns what the owner should look at, as lines of text.
    """
    from subscriptions.models import BillingCycleLog, CustomerSubscription

    def exists(field, value):
        model = field.remote_field.model
        return value is None or model.objects.using(using).filter(pk=value).exists()

    # With their users: the database router would look them up in the live database.
    subscriptions = CustomerSubscription.objects.using(using).select_related("user")
    restored = subscriptions.in_bulk(field_name="subscription_id")
    fields = [
        field
        for field in CustomerSubscription._meta.concrete_fields
        if not field.primary_key and field.name not in ("subscription_id", "user")
    ]
    charged, stopped, paused, old_card, old_plan, unknown = 0, [], [], [], [], 0
    for live in CustomerSubscription.objects.select_related("user").iterator():
        old = restored.pop(live.subscription_id, None)
        if old is None:
            unknown += 1
            continue
        if old.updated_at > live.updated_at:
            continue
        who = f"{live.user.email} ({live.subscription_id})"

        # What was added since the backup, like a new plan, isn't there to point at.
        missing = {
            field.name
            for field in fields
            if field.is_relation and not exists(field, getattr(live, field.attname))
        }
        if missing & {"plan", "pricing_tier"}:
            missing |= {"plan", "pricing_tier"}  # they belong together
            old_plan.append(who)
        if "payment_token" in missing:
            old_card.append(who)
        values = {f.attname: getattr(live, f.attname) for f in fields if f.name not in missing}
        # update() keeps updated_at as it is in the live one.
        subscriptions.filter(pk=old.pk).update(**values)

        # The logs decide what is retried.
        BillingCycleLog.objects.using(using).filter(subscription_id=old.pk).delete()
        logs = serializers.serialize("python", live.billing_logs.all())
        for item in serializers.deserialize("python", logs, using=using):
            item.object.subscription_id = old.pk
            for name in ("order", "transaction"):
                field = BillingCycleLog._meta.get_field(name)
                if not exists(field, getattr(item.object, field.attname)):
                    setattr(item.object, field.attname, None)
            item.save(using=using)

        if live.last_billing_date != old.last_billing_date:
            charged += 1
        if _is_stopped(live) and not _is_stopped(old):
            stopped.append(who)
        elif live.status == "paused" and old.status != "paused":
            paused.append(who)

    if missing_are_deleted:
        for old in restored.values():
            if not _is_stopped(old):
                subscriptions.filter(pk=old.pk).update(
                    status="canceled",
                    cancellation_type="immediate",
                    canceled_at=timezone.now(),
                    updated_at=timezone.now(),
                )
                stopped.append(f"{old.user.email} ({old.subscription_id})")

    note = []
    if charged:
        note.append(
            f"{charged} subscriptions were charged after the backup was made. They keep their "
            "payment details, so they are not charged twice."
        )
    for names, text in (
        (
            stopped,
            "were cancelled or deleted after the backup was made, and stay cancelled. "
            "Reactivate any that were cancelled by mistake",
        ),
        (paused, "were paused after the backup was made, and stay paused"),
        (
            old_card,
            "have a new card since the backup, which the restored store doesn't know. The old "
            "card will be charged, so check them before you resume",
        ),
        (
            old_plan,
            "changed to a plan that is newer than the backup, and are on their old plan and "
            "price again. Check them before you resume",
        ),
    ):
        if names:
            note.append(f"{len(names)} subscriptions {text}: {', '.join(names)}")
    if unknown:
        note.append(
            f"{unknown} subscriptions were started after the backup was made, and are not in "
            "the restored store. Look them up with your payment provider."
        )
    return "\n".join(note)


def _is_stopped(subscription):
    ended = subscription.status in ("canceled", "expired")
    return ended or subscription.cancellation_type != "none"


def _carry_over(using, restore_id, closed, made_at):
    """Put what is newer than the backup in the restored database before it goes live.

    That is the list of backups and restores, the subscriptions, and whether the owner had
    closed the store. ``made_at`` is when the backup was made.
    """
    from django.contrib.auth import get_user_model

    from core.models import SiteSettings
    from management.models import (
        BackupRemoteUpload,
        DeploymentBackup,
        RemoteStorageDestination,
        SystemRestore,
        SystemStatus,
    )

    records = [
        *DeploymentBackup.objects.all(),
        *BackupRemoteUpload.objects.all(),
        *SystemRestore.objects.all(),
    ]
    current = [record.pk for record in records if isinstance(record, DeploymentBackup)]
    users = set(get_user_model().objects.using(using).values_list("pk", flat=True))
    destinations = set(RemoteStorageDestination.objects.using(using).values_list("pk", flat=True))
    uploads = BackupRemoteUpload.objects.using(using)

    with transaction.atomic(using=using):
        # The restored database can list backups that have since been deleted. On a
        # new server, though, its list is the only one there is.
        for backup in DeploymentBackup.objects.using(using).exclude(pk__in=current):
            on_disk = backup.local_path and Path(backup.local_path).is_file()
            if not on_disk and not uploads.filter(backup_id=backup.pk, status="completed").exists():
                backup.delete(using=using)
        uploads.filter(backup__in=current).delete()
        data = serializers.serialize("python", records)
        for item in serializers.deserialize("python", data, using=using):
            record = item.object
            if isinstance(record, BackupRemoteUpload):
                if record.destination_id not in destinations:
                    continue
            elif record.created_by_id not in users:
                record.created_by_id = None
            item.save(using=using)
        # What is true once this database is live.
        SystemRestore.objects.using(using).filter(pk=restore_id).update(
            status="restoring_media", progress_percent=75, current_step="The database is restored"
        )
        SiteSettings.objects.using(using).filter(pk=1).update(maintenance_mode=closed)
        # A subscription that is only in the backup was deleted since, if this is the same
        # store and it has not been running on another, older backup meanwhile.
        restored_at = SystemStatus.get_instance().database_restored_at
        deleted = restore_id is not None and not (restored_at and restored_at > made_at)
        SystemStatus.objects.using(using).update_or_create(
            pk=1,
            defaults={
                "automation_paused_at": timezone.now(),
                "automation_note": _carry_over_subscriptions(using, deleted),
                "database_restored_at": timezone.now(),
            },
        )
        second = connections[using]
        with second.cursor() as cursor:
            for statement in second.ops.sequence_reset_sql(
                no_style(), [DeploymentBackup, BackupRemoteUpload, SystemRestore]
            ):
                cursor.execute(statement)
        _continue_numbering(second)


def _restore_files(archive, problem, progress):
    progress(80, "Restoring files...")
    try:
        _put_files_back(archive, progress)
    except Exception as error:
        raise BackupError(f"{problem}: {error}") from error


def _put_files_back(archive, progress):
    """Put media files, private uploads and downloadable products back.

    Files added since are kept. Private uploads go back to PRIVATE_UPLOADS_DIR, readable
    by the app only.
    """
    from core.storage import MinIODigitalAssetsStorage

    root = Path(settings.MEDIA_ROOT).resolve()
    root.mkdir(parents=True, exist_ok=True)
    owner = root.stat()
    private_root = Path(settings.PRIVATE_UPLOADS_DIR)
    count, bucket = 0, None
    with _open_archive(archive) as tar:
        for entry in tar:
            parts = PurePosixPath(entry.name).parts
            kinds = ("media", "digital", "private_uploads")
            if len(parts) < 3 or parts[1] not in kinds or not entry.isfile():
                continue
            if parts[1] == "private_uploads":
                private_root.mkdir(mode=0o700, parents=True, exist_ok=True)
                _restore_media_file(
                    tar.extractfile(entry),
                    entry.mtime,
                    private_root.resolve(),
                    _app_owner(),
                    parts[2:],
                    mode=0o600,
                    folder_mode=0o700,
                )
            elif parts[1] == "digital":
                bucket = bucket or MinIODigitalAssetsStorage().bucket
                # Through a file, because an upload needs to be able to go back.
                with tempfile.TemporaryFile(dir=archive.parent) as file:
                    shutil.copyfileobj(tar.extractfile(entry), file, CHUNK)
                    file.seek(0)
                    bucket.upload_fileobj(file, "/".join(parts[2:]))
            else:
                _restore_media_file(tar.extractfile(entry), entry.mtime, root, owner, parts[2:])
            count += 1
            if count % 500 == 0:
                progress(85, f"Restoring files ({count})...")
    _relocate_private_files()


def _relocate_private_files():
    """Files a backup from an older version put in the media folder that belong elsewhere.

    The migrations that move them ran before the files came back.
    """
    from django.apps import apps

    if apps.is_installed("developer_portal"):
        from developer_portal.storage import relocate_packages_from_media

        relocate_packages_from_media()


def _app_owner():
    """Who the app's files belong to: the owner of the app's own folder."""
    return Path(settings.BASE_DIR).stat()


def _restore_media_file(source, modified, root, owner, parts, mode=0o644, folder_mode=0o775):
    target = root.joinpath(*parts)
    # A symbolic link already in the media folder must not lead outside it.
    if ".." in parts or not target.parent.resolve().is_relative_to(root):
        raise BackupError("The backup has a file that belongs outside the media folder.")
    for folder in reversed([p for p in target.parents if p.is_relative_to(root)]):
        if not folder.exists():
            folder.mkdir(mode=folder_mode)
            if os.geteuid() == 0:
                os.chown(folder, owner.st_uid, owner.st_gid)
    handle, temporary = tempfile.mkstemp(dir=target.parent, prefix=".restore_")
    try:
        with os.fdopen(handle, "wb") as file:
            shutil.copyfileobj(source, file, CHUNK)
        os.chmod(temporary, mode)
        os.utime(temporary, (modified, modified))
        if os.geteuid() == 0:
            os.chown(temporary, owner.st_uid, owner.st_gid)
        os.replace(temporary, target)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def restore_archive(
    path,
    *,
    database=True,
    media=True,
    checksum=None,
    restore_id=None,
    before_changes=None,
    progress=_no_progress,
):
    """Restore the chosen parts of an archive. Needs the lock.

    ``checksum`` is the one recorded when the backup was made. ``before_changes`` is
    called when the archive has been read and found good and the store is closed, but
    before anything changes.

    Returns what was restored, and whether the store should be restarted: after an
    update of older data, running processes still remember some of the old details,
    and after a different signing key pair is put back they still check signatures
    with the key they loaded.
    """
    path = Path(path)
    keys_changed = False
    if checksum and file_checksum(path) != checksum:
        raise BackupError("The backup file has changed since it was made, so it was not restored.")

    # Always in the backup folder, where recover() finds it if this process is killed.
    with _work_folder(_prepare_folder()) as work:
        archive = path
        if path.suffix == ".gpg":
            progress(5, "Decrypting the backup...")
            need_space(work, path.stat().st_size)
            archive = Path(work, "backup.tar.gz")
            _decrypt(path, archive)

        progress(10, "Checking the backup...")
        dump = Path(work, "database.dump")
        manifest = _read_archive(archive, dump_to=dump if database else None)
        database = database and dump.exists()
        media = media and bool({"media", "digital"} & set(manifest.get("components", [])))
        if not database and not media:
            raise BackupError("There is nothing to restore with these options.")
        needs_migrating = _check_version(manifest)
        made_at = _made_at(manifest)
        if media:
            _check_media_folder()

        if database:
            size = max(manifest.get("database_size") or 0, _database_size())
            need_space(work, size)
            with _store_closed() as store:
                if before_changes:
                    before_changes(database, media)
                need_space(work, size)  # again, because the safety backup took some
                _replace_database(dump, needs_migrating, restore_id, made_at, store, progress)
                # The restored signatures were made with the backup's keys.
                keys_changed = _restore_signing_keys(archive)
                if media:
                    # Before the store opens, so that nobody buys a file that isn't there.
                    problem = "The database was restored, but not all files were"
                    _restore_files(archive, problem, progress)
        else:
            if before_changes:
                before_changes(database, media)
            _restore_files(archive, "Not all files were restored", progress)

    # Running processes keep what they loaded: the old data's details after an update,
    # and the signing key they read (a restored key pair differs from it).
    restart = database and (needs_migrating or keys_changed)
    return {"database": database, "media": media, "restart": restart}


def _restore_signing_keys(archive):
    """Put back the component signing keys an encrypted backup holds, readable by the app only.

    A key there now that differs is kept beside it as ``*.replaced-<time>``. Returns
    whether a key changed: running processes keep the key they loaded, so the store
    must then be restarted.
    """
    stamp = f"{timezone.now():%Y%m%d%H%M%S}"
    changed = False
    with _open_archive(archive) as tar:
        for entry in tar:
            parts = PurePosixPath(entry.name).parts
            if len(parts) != 3 or parts[1] != "signing" or not entry.isfile():
                continue
            if parts[2] not in SIGNING_KEY_FILES:
                continue
            changed |= put_back_signing_key(parts[2], tar.extractfile(entry).read(), stamp)
    return changed


def put_back_signing_key(name, data, stamp):
    """Write one signing key file from a backup (0600, the app's), keeping a different one.

    Returns whether the key on the server changed.
    """
    import design.component_signer as signing

    if name not in SIGNING_KEY_FILES:
        raise BackupError(f"{name} is not a signing key file.")
    folder = Path(settings.COMPONENT_SIGNING_DIR)
    target = folder / name
    if target.is_file() and not target.is_symlink() and target.read_bytes() == data:
        os.chmod(target, 0o600)
        return False
    if target.exists() or target.is_symlink():
        os.replace(target, folder / f"{name}.replaced-{stamp}")
    signing.write_key_file(target, data, 0o600)
    signing._signer_instance = None  # this process loads the restored key on next use
    return True


def put_back_private_upload(source, modified, relative):
    """Write one private upload from a backup under PRIVATE_UPLOADS_DIR (0600, in 0700 folders)."""
    root = Path(settings.PRIVATE_UPLOADS_DIR)
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    parts = PurePosixPath(relative).parts
    if not parts or PurePosixPath(relative).is_absolute():
        raise BackupError("The backup has a private file with no name inside its folder.")
    _restore_media_file(
        source, modified, root.resolve(), _app_owner(), parts, mode=0o600, folder_mode=0o700
    )


def _replace_database(dump, needs_migrating, restore_id, made_at, store, progress):
    from django.contrib.contenttypes.models import ContentType

    def check():
        _check_lock()
        store.check()

    live = _database_name()
    new = f"{live}_restoring"
    for name in _replaced_databases()[:-1]:
        _drop_quietly(name)  # they are as large as the store: keep the newest and this one
    try:
        progress(40, "Loading the backup into a second database...")
        _load_second_database(dump, new, needs_migrating, progress)
        dump.unlink()
        progress(70, "Switching to the restored database...")
        with _second_connection(new) as using:
            _carry_over(using, restore_id, store.was_closed, made_at)
        _swap_databases(new, _name_for_replaced(live), check)
    except BaseException:
        _drop_quietly(new)
        raise

    # The store now runs on the restored data, whatever happens next.
    try:
        _wait_for_database()
        ContentType.objects.clear_cache()
        # Not cache.clear(): that also empties the background job queue.
        cache.delete_pattern("*")
        cache.set(STORE_PAUSED_KEY, True, PAUSE_SECONDS)  # it was one of them
    except Exception as error:
        logger.exception("The database was restored, but a later step failed")
        raise BackupError(f"The database was restored, but a later step failed: {error}") from error


def _name_for_replaced(live):
    """A name for the database a restore replaces, ordered by time and not taken yet.

    Two restores within the same second would otherwise want the same name.
    """
    taken = set(_replaced_databases())
    while True:
        name = f"{live}_replaced_{timezone.now():%Y%m%d%H%M%S}"
        if name not in taken:
            return name
        time.sleep(1)


def _replaced_databases():
    """Databases that restores have replaced, oldest first."""
    prefix = f"{_database_name()}_replaced_"
    names = _sql("postgres", "SELECT datname FROM pg_database ORDER BY datname").splitlines()
    return [name for name in names if name.startswith(prefix)]


def resume_automation():
    """Let the jobs run again that a restore has paused."""
    from management.models import SystemStatus

    SystemStatus.objects.update(automation_paused_at=None, automation_note="")


def drop_replaced_databases(now=None):
    """Remove databases that a restore replaced more than a week ago."""
    now = now or timezone.now()
    for name in _replaced_databases():
        replaced = datetime.strptime(name.rpartition("_")[2], "%Y%m%d%H%M%S")
        if replaced.replace(tzinfo=UTC) + KEEP_REPLACED < now:
            _drop_quietly(name)


def _drop_quietly(name):
    try:
        _sql("postgres", f"DROP DATABASE IF EXISTS {_name(name)} WITH (FORCE)")
    except BackupError as error:
        logger.warning("Could not remove the database %s: %s", name, error)
