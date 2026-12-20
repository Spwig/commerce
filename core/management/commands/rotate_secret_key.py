"""
Move what the store encrypted and signed with an old SECRET_KEY to the key it runs with now.

The new key is the store's SECRET_KEY. The old key is never taken on the command line, where
it would land in shell history and the process list:

    --from-published            keys published in Spwig's source code; before 1.9.2,
                                docker-compose.yml used one when SPWIG_SECRET_KEY was empty
    SPWIG_OLD_SECRET_KEY        an old key, from the environment
    SPWIG_OLD_SECRET_KEY_FILE   a file that holds an old key

Re-encrypting is safe to repeat: values already on the new key are left alone. It reports
counts only, never keys or values. Stop the store while you run it by hand: a store still
running on the old key would go on writing values only the old key can read.

--resign also re-signs the installation fingerprint and the agent event chain when they
check out with the old key. Anyone who holds a published key can make records that check
out with it, so use --resign only when the store first moves off the old key (the Docker
entrypoint does that once, with --from-published --resign) or right after restoring a
backup made while the store ran on it.
"""

import os

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from core.secret_key import PUBLISHED_SECRET_KEYS, read_secret_key_file, secret_key_problem
from core.services.secret_key_rotation import rotate_secret_key


class Command(BaseCommand):
    help = (
        "Re-encrypt saved passwords made with an old SECRET_KEY, using the key the store runs "
        "with now (and, with --resign, re-sign records signed with it). Old key: "
        "--from-published, SPWIG_OLD_SECRET_KEY or SPWIG_OLD_SECRET_KEY_FILE."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--from-published",
            action="store_true",
            help="Move off the keys published in Spwig's source code.",
        )
        parser.add_argument(
            "--resign",
            action="store_true",
            help=(
                "Also re-sign the installation fingerprint and agent event chain made with the "
                "old key. Only on the first move off it, or right after restoring a backup "
                "made while the store ran on it."
            ),
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Count what would change, and change nothing.",
        )

    def handle(self, *args, **options):
        old_keys = []
        if options["from_published"]:
            old_keys.extend(PUBLISHED_SECRET_KEYS)
        if os.environ.get("SPWIG_OLD_SECRET_KEY"):
            old_keys.append(os.environ["SPWIG_OLD_SECRET_KEY"])
        if path := os.environ.get("SPWIG_OLD_SECRET_KEY_FILE"):
            try:
                old_key = read_secret_key_file(path)
            except OSError as error:
                raise CommandError(f"Could not read {path}: {error.strerror}.") from error
            if not old_key:
                raise CommandError(f"There is no key in {path}.")
            old_keys.append(old_key)
        if not old_keys:
            raise CommandError(
                "Say which key to move from: --from-published, or SPWIG_OLD_SECRET_KEY or "
                "SPWIG_OLD_SECRET_KEY_FILE in the environment."
            )

        new_key = settings.SECRET_KEY
        if problem := secret_key_problem(new_key):
            raise CommandError(
                f"Can't move to the store's current key: {problem}. Set SPWIG_SECRET_KEY first."
            )
        old_keys = [key for key in old_keys if key != new_key]
        if not old_keys:
            self.stdout.write("The old key is the key the store runs with: nothing to move.")
            return

        report = rotate_secret_key(
            old_keys, new_key, dry_run=options["dry_run"], resign=options["resign"]
        )
        self._print(report)

    def _print(self, report):
        out = self.stdout
        if not report.database_ready:
            out.write("The database has no tables yet: nothing to move.")
            return

        out.write("Saved passwords and keys:")
        for result in report.fields:
            if result.skipped:
                continue
            counts = [
                f"{result.rotated} moved to the new key",
                f"{result.current} already on it",
            ]
            if result.unreadable:
                counts.append(f"{result.unreadable} unreadable, left as they are")
            if result.rotated or result.current or result.unreadable:
                out.write(f"  {result.label}: {', '.join(counts)}")
        if not report.rotated and not report.unreadable:
            out.write("  nothing was encrypted with the old key")

        out.write("Signed records:")
        for signature in report.signatures:
            count = f" ({signature.count})" if signature.count else ""
            out.write(f"  {signature.label}: {signature.status}{count}")

        if report.unreadable:
            out.write(
                self.style.WARNING(
                    f"{report.unreadable} saved values could not be read with the old key or "
                    "the new one, and were left as they are. If the store used another key "
                    "before, run this again with that key in SPWIG_OLD_SECRET_KEY; otherwise "
                    "enter those passwords again in the admin."
                )
            )
        if report.dry_run:
            out.write("Dry run done: nothing was changed.")
            return
        if not report.rotated and not any(s.count for s in report.signatures):
            out.write(self.style.SUCCESS("Done.") + " Nothing needed moving.")
            return
        out.write(
            self.style.SUCCESS("Done.")
            + " Staff and customers sign in again once, and links sent before now (download "
            "links, email confirmations, password resets) stop working."
        )
