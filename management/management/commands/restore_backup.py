"""Restore a backup file on a server that has no record of it, such as a new one."""

from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from management.services.backup_service import (
    BackupError,
    only_one,
    recover,
    restore_archive,
)


class Command(BaseCommand):
    help = (
        "Replace this store's data with a backup file. Only use a file you trust: it can "
        "change anything in the store. No safety backup is made first."
    )

    def add_arguments(self, parser):
        parser.add_argument("file", type=Path, help="spwig_..._.tar.gz or .tar.gz.gpg")
        parser.add_argument("--skip-database", action="store_true")
        parser.add_argument("--skip-media", action="store_true")
        parser.add_argument("--yes", action="store_true", help="don't ask for confirmation")

    def handle(self, *args, **options):
        if not options["file"].is_file():
            raise CommandError(f"{options['file']} does not exist")
        if not options["yes"]:
            answer = input("This replaces the store's current data. Type RESTORE to continue: ")
            if answer.strip() != "RESTORE":
                raise CommandError("Cancelled")
        try:
            with only_one():
                recover()
                result = restore_archive(
                    options["file"].resolve(),
                    database=not options["skip_database"],
                    media=not options["skip_media"],
                    progress=lambda percent, step: self.stdout.write(f"{percent:3}% {step}"),
                )
        except BackupError as error:
            raise CommandError(str(error)) from error
        parts = [part for part in ("database", "media") if result[part]]
        self.stdout.write(self.style.SUCCESS(f"Restored: {' and '.join(parts)}"))
        if result["database"]:
            self.stdout.write(
                "Restart the store now, so that it uses the restored data fully: "
                "docker compose restart"
            )
            self.stdout.write(
                "Subscription payments, payouts, scheduled emails and other automatic jobs are "
                "paused. Check the store, then resume them in the admin or with: "
                "manage.py resume_automation --yes"
            )
            self.stdout.write(
                "Subscriptions that were deleted after the backup was made are active again. "
                "Cancel them before you resume."
            )
