"""
Encrypt secrets saved in plain text while the store had no EMAIL_ENCRYPTION_KEY.

Before 1.9.2, stores installed from source had no EMAIL_ENCRYPTION_KEY, and the SSO client
secret was stored in plain text. With the key set, this encrypts what is still in plain
text. Safe to run again. It reports counts only, never values. The Docker entrypoint runs
it once, when it makes the store's email encryption key.
"""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from core.services.plaintext_secrets import encrypt_plaintext_secrets


class Command(BaseCommand):
    help = (
        "Encrypt email, SMS and social account passwords and SSO client secrets that were "
        "saved in plain text, with EMAIL_ENCRYPTION_KEY. Safe to run again."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Count what would change, and change nothing.",
        )

    def handle(self, *args, **options):
        if not settings.EMAIL_ENCRYPTION_KEY:
            raise CommandError("EMAIL_ENCRYPTION_KEY is not set: there is nothing to encrypt with.")
        try:
            report = encrypt_plaintext_secrets(
                settings.EMAIL_ENCRYPTION_KEY, dry_run=options["dry_run"]
            )
        except ValueError as error:
            raise CommandError(f"EMAIL_ENCRYPTION_KEY is not a valid key: {error}") from error

        out = self.stdout
        if not report.database_ready:
            out.write("The database has no tables yet: nothing to encrypt.")
            return
        out.write("Secrets encrypted with EMAIL_ENCRYPTION_KEY:")
        for result in report.fields:
            if result.skipped or not (result.rotated or result.current or result.unreadable):
                continue
            counts = [f"{result.rotated} encrypted now", f"{result.current} already encrypted"]
            if result.unreadable:
                counts.append(f"{result.unreadable} unreadable, left as they are")
            out.write(f"  {result.label}: {', '.join(counts)}")
        if not report.encrypted and not report.unreadable:
            out.write("  nothing was in plain text")
        if report.unreadable:
            out.write(
                self.style.WARNING(
                    f"{report.unreadable} saved values are encrypted with another key, or are "
                    "not in a form Spwig knows, and were left as they are. Enter those "
                    "passwords again in the admin."
                )
            )
        if report.dry_run:
            out.write("Dry run done: nothing was changed.")
        else:
            out.write(self.style.SUCCESS("Done."))
