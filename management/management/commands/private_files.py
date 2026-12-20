"""Copy the private files a backup needs in and out, for the shell backup scripts.

deploy/scripts/backup.sh and restore.sh run this inside the shop container, where
the settings say where the files are:

- ``private_files export [--signing-keys]`` writes a tar stream to stdout: the
  private uploads (``private_uploads/``, developers' submitted packages on Spwig's
  marketplace) and, only with ``--signing-keys``, the component signing keys
  (``signing/``). backup.sh asks for the keys only for an encrypted backup, as the
  admin's backups do.
- ``private_files import`` reads such a stream from stdin and puts each file back
  readable by the app only (0600, in 0700 folders), owned by the app. A different
  signing key already on the server is kept beside it as ``*.replaced-<time>``.
"""

import sys
import tarfile
from pathlib import PurePosixPath

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from management.services import backup_service
from management.services.backup_service import BackupError

PRIVATE_UPLOADS = "private_uploads"
SIGNING = "signing"


class Command(BaseCommand):
    help = (
        "Write the private uploads (and, with --signing-keys, the signing keys) to stdout "
        "as a tar stream, or put such a stream back from stdin."
    )
    requires_system_checks = []

    def add_arguments(self, parser):
        parser.add_argument("action", choices=["export", "import"])
        parser.add_argument(
            "--signing-keys",
            action="store_true",
            help="export: include the component signing keys. Only for an encrypted backup.",
        )

    def handle(self, *args, **options):
        try:
            if options["action"] == "export":
                self._export(options["signing_keys"])
            else:
                self._import()
        except (BackupError, tarfile.TarError) as error:
            raise CommandError(str(error)) from error

    def _export(self, signing_keys):
        files = keys = 0
        out = sys.stdout.buffer
        with tarfile.open(fileobj=out, mode="w|") as tar:
            for path, relative, _size in backup_service._private_upload_files():
                tar.add(path, f"{PRIVATE_UPLOADS}/{relative.as_posix()}", recursive=False)
                files += 1
            if signing_keys:
                for path in backup_service._signing_key_files():
                    tar.add(path, f"{SIGNING}/{path.name}", recursive=False)
                    keys += 1
        out.flush()
        self.stderr.write(f"private files: {files}, signing keys: {keys}")

    def _import(self):
        files = keys = changed = 0
        stamp = f"{timezone.now():%Y%m%d%H%M%S}"
        with tarfile.open(fileobj=sys.stdin.buffer, mode="r|") as tar:
            for entry in tar:
                path = PurePosixPath(entry.name)
                parts = path.parts
                if entry.isdir():
                    continue
                if not entry.isfile() or path.is_absolute() or ".." in parts or len(parts) < 2:
                    raise CommandError(f"Not a private file of a backup: {entry.name}")
                if parts[0] == PRIVATE_UPLOADS:
                    backup_service.put_back_private_upload(
                        tar.extractfile(entry), entry.mtime, "/".join(parts[1:])
                    )
                    files += 1
                elif parts[0] == SIGNING and len(parts) == 2:
                    data = tar.extractfile(entry).read()
                    changed += backup_service.put_back_signing_key(parts[1], data, stamp)
                    keys += 1
                else:
                    raise CommandError(f"Not a private file of a backup: {entry.name}")
        self.stdout.write(f"private files: {files}, signing keys: {keys}")
        if changed:
            self.stdout.write(
                "The signing keys changed: restart the store so that every process uses them."
            )
