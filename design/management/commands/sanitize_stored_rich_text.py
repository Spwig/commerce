# Copyright (c) 2025-2026 Spwig contributors. Licensed under AGPL-3.0.
"""Report, and on request clean, rich text stored before 1.9.2.

From 1.9.2 the descriptions of products, blog post bodies, text blocks that
allow HTML, descriptive text on forms and announcements are cleaned to the
editor's formatting when they are saved, and pages Spwig renders clean them
again as they show them. Text saved by earlier versions is kept as written.
The storefront API returns stored text as it is, so a headless storefront shows
that older text unchanged until it is rewritten with ``--apply``.

Without options (and at start-up with ``--once-per-version``) the command only
reports how many records cleaning would change. It writes nothing.
``--apply`` rewrites them, after saving every record's original values to a
JSON file in the private data folder; ``--restore <file>`` puts them back.
Records are read in batches. It prints counts only, never the text.
"""

import copy
import json
import os
from datetime import UTC, datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from core.version import __version__

MARKER_NAME = "rich-text-cleaned-version"


def _marker_path():
    """The file on the private volume that records the version that last did the clean-up."""
    return Path(settings.COMPONENT_SIGNING_DIR).parent / MARKER_NAME


def already_cleaned_for_this_version():
    """True if the clean-up has already finished once on this Spwig version."""
    try:
        return _marker_path().read_text().strip() == __version__
    except OSError:
        return False


def record_cleaned_for_this_version():
    """Remember that this version has done the clean-up; a failure to write is not an error."""
    try:
        path = _marker_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(__version__)
    except OSError:
        pass


def _backup_dir():
    """The private folder where originals are saved, next to the version marker."""
    return Path(settings.COMPONENT_SIGNING_DIR).parent


def _targets():
    """The models to clean: (label, model, queryset filter, cleaning method, columns it can change)."""
    from announcements.models import Announcement
    from blog.models import BlogPost
    from catalog.models import Product
    from form_builder.models import FormField
    from page_builder.models import Element

    return [
        (
            "products",
            Product,
            {},
            "sanitize_rich_text",
            ("short_description", "full_description", "translations"),
        ),
        ("blog posts", BlogPost, {}, "sanitize_rich_text", ("simple_content", "translations")),
        (
            "page text elements",
            Element,
            {"element_type": "text"},
            "sanitize_rich_text",
            ("content", "translations"),
        ),
        (
            "form paragraphs",
            FormField,
            {"field_type": "paragraph"},
            "sanitize_paragraph_text",
            ("label", "translations"),
        ),
        ("announcements", Announcement, {}, "sanitize_text", ("title", "body", "translations")),
    ]


def clean_stored_rich_text(
    model,
    queryset_filter,
    method,
    columns,
    batch_size=200,
    apply=True,
    originals=None,
    updates=None,
):
    """Count one model's stored rich text that cleaning would change; with apply, rewrite it.

    Returns (records seen, records changed). When rewriting, each record's original
    column values are first added to the ``originals`` list. When ``updates`` is a list,
    the rewrites are collected there instead of being written, so the caller can save the
    originals first.
    """
    manager = model._base_manager
    seen = changed = 0
    last_pk = 0
    while True:
        batch = list(manager.filter(pk__gt=last_pk, **queryset_filter).order_by("pk")[:batch_size])
        if not batch:
            return seen, changed
        for obj in batch:
            seen += 1
            last_pk = obj.pk
            if model.__name__ == "Element" and not (
                isinstance(obj.content, dict) and obj.content.get("allow_html")
            ):
                # Without "allow HTML" the text is shown escaped, so it is already safe.
                continue
            before = {name: copy.deepcopy(getattr(obj, name)) for name in columns}
            getattr(obj, method)()
            after = {name: getattr(obj, name) for name in columns}
            if after != before:
                changed += 1
                if not apply:
                    continue
                if originals is not None:
                    originals.append(
                        {
                            "model": model._meta.label,
                            "pk": obj.pk,
                            "columns": json.loads(json.dumps(before, default=str)),
                        }
                    )
                if updates is not None:
                    updates.append((manager, obj.pk, before, after))
                    continue
                # update() writes only these columns and leaves the updated time alone.
                manager.filter(pk=obj.pk).update(**after)


def _app_owner(folder):
    """The app user's (uid, gid), taken from the signing folder.

    The container start gives that folder to the app's user in every layout. The
    folder above it can be a volume's root, which stays root's, and the app folder
    is root's in some images. Without a signing folder, the backup folder's owner.
    """
    for path in (settings.COMPONENT_SIGNING_DIR, folder):
        try:
            info = os.stat(path)
        except OSError:
            continue
        return info.st_uid, info.st_gid
    raise OSError(f"cannot read the owner of {folder}")


def save_originals(originals):
    """Write the saved original values to a JSON file in the private folder; return its path.

    Only the app can read the file (0600). Run as root, as ``docker compose exec``
    does, it is given to the app's user so the app can still read it.
    """
    folder = _backup_dir()
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    path = folder / f"rich-text-originals-{stamp}.json"
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "w") as handle:
            if os.geteuid() == 0:
                # Through the open file, never the path: a path could be swapped for a link.
                os.fchown(handle.fileno(), *_app_owner(folder))
            handle.write(json.dumps({"version": __version__, "records": originals}))
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return path


def on_its_own_volume(folder):
    """Whether the folder is on a mounted volume, which outlives a replaced container."""
    folder = Path(folder).resolve()
    for path in (folder, *folder.parents):
        if path == Path(path.anchor):
            return False
        if os.path.ismount(path):
            return True
    return False


def restore_originals(path):
    """Put the original column values saved by --apply back; return the number of records restored."""
    from django.apps import apps

    data = json.loads(Path(path).read_text())
    restored = 0
    for record in data["records"]:
        model = apps.get_model(record["model"])
        restored += model._base_manager.filter(pk=record["pk"]).update(**record["columns"])
    return restored


class Command(BaseCommand):
    help = (
        "Report stored rich text that cleaning would change. --apply rewrites it after saving "
        "the originals to a file; --restore <file> puts them back."
    )

    def add_arguments(self, parser):
        parser.add_argument("--batch-size", type=int, default=200)
        parser.add_argument(
            "--apply",
            action="store_true",
            help="Rewrite the records, first saving their original values to a file.",
        )
        parser.add_argument(
            "--restore",
            metavar="FILE",
            help="Put back the original values saved by an earlier --apply.",
        )
        parser.add_argument(
            "--once-per-version",
            action="store_true",
            help="Used at start: report only, and skip if this Spwig version has already reported.",
        )

    def handle(self, *args, **options):
        if options["restore"]:
            count = restore_originals(options["restore"])
            self.stdout.write(f"restored {count} records from {options['restore']}")
            return
        once = options["once_per_version"]
        apply = options["apply"] and not once
        if once and already_cleaned_for_this_version():
            self.stdout.write("rich text: already checked for this version, skipped")
            return
        batch_size = max(1, options["batch_size"])
        originals = [] if apply else None
        updates = [] if apply else None
        verb = "cleaned" if apply else "would change"
        for label, model, queryset_filter, method, columns in _targets():
            seen, changed = clean_stored_rich_text(
                model, queryset_filter, method, columns, batch_size, apply, originals, updates
            )
            self.stdout.write(f"{label}: {changed} {verb} of {seen} checked")
        if apply and originals:
            # The originals must be safely on disk before any record is rewritten.
            try:
                saved = save_originals(originals)
            except OSError as exc:
                raise CommandError(
                    f"could not save the originals, so nothing was changed: {exc}"
                ) from exc
            self.stdout.write(f"originals saved to {saved}")
            if not on_its_own_volume(saved.parent):
                self.stdout.write(
                    f"{saved.parent} is not on its own volume. If Spwig runs in a "
                    "container, copy the file somewhere safe now: it is deleted when "
                    "the container is replaced."
                )
            # A record edited since it was read is left alone: the update applies only
            # while every column still holds the value that was read (and backed up).
            skipped = 0
            with transaction.atomic():
                for manager, pk, before, after in updates:
                    if not manager.filter(pk=pk, **before).update(**after):
                        skipped += 1
            if skipped:
                self.stdout.write(
                    f"{skipped} record(s) changed while this ran and were left as they are"
                )
        elif not apply:
            self.stdout.write(
                "Nothing was changed. Stored text is cleaned whenever it is shown; "
                "run with --apply to rewrite it (originals are saved first)."
            )
        if once:
            record_cleaned_for_this_version()
