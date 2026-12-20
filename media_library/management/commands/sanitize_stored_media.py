"""Make media stored before 1.9.2 meet today's upload rules.

Before 1.9.2 an upload could be stored as a web page (a "poster" named .html),
an SVG was kept exactly as uploaded, and the media library took any type. The
web server serves all of MEDIA_ROOT from the store's own domain, so such files
stay dangerous after the upgrade. This command finds them.

It only reports, unless run with --apply:

- An SVG in the media library, in branding/ or in shipping/carrier_logos/ is
  rebuilt by the SVG sanitiser in place (same name, so links keep working). The
  original is kept in the quarantine folder.
- A media library file a browser could run (a web page, XML, script, or content
  that isn't what its extension says) is moved to the quarantine folder. Its
  asset goes to the recycle bin with a placeholder image instead of the file,
  so restoring it never gives an asset without a file. A poster that could run
  is moved and removed from its video or 3D model.
- Files of other types the media library no longer takes but that run nothing
  (PDF, MP3, Word documents and so on) are left in place and listed.
- A component signing key pair in MEDIA_ROOT/component_signing (where
  versions before 1.9.2 kept it) is moved to the private COMPONENT_SIGNING_DIR,
  then replaced: the web server may have served it. Approved components that
  were signed are signed again with the new key.
  Any other private key found under MEDIA_ROOT is listed.
- Web pages, XML and SVG elsewhere under MEDIA_ROOT are only listed: other
  features own those folders, so check them by hand.

With --boot (every start, see docker-entrypoint.sh) it does only what needs no
review: SVGs are re-sanitised, signing keys moved, and files the media library
never takes are quarantined as above: media library files named as pages, XML
or scripts, and posters that aren't images. While the web server's rules for
/media/ aren't confirmed (core/nginx_media.py), unreferenced files with those
names in the media library's folder are quarantined too, and unreferenced SVGs
there are re-sanitised (or quarantined, if they can't be).

The quarantine folder is outside MEDIA_ROOT (by default in the private backups
folder), so nothing moved there is served.
"""

import io
import os
import secrets
import shutil
from collections import Counter
from pathlib import Path

import magic
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from media_library.models import MediaAsset, MediaThumbnail
from media_library.svg_sanitizer import sanitize_svg
from media_library.upload_validation import RASTER_IMAGE_EXTENSIONS, stored_file_matches

# Folders under MEDIA_ROOT whose files Spwig writes itself (not uploads).
SERVER_WRITTEN_FOLDERS = ("product_feeds", "backups")

# Folders outside the media library whose SVGs are re-sanitised in place too.
SVG_FOLDERS = ("branding", "shipping/carrier_logos")

# Extensions a browser opens as a page, or as an SVG document.
PAGE_EXTENSIONS = frozenset(
    {
        "html",
        "htm",
        "shtml",
        "xhtml",
        "xht",
        "xml",
        "xsl",
        "xslt",
        "rss",
        "atom",
        "kml",
        "xspf",
        "mml",
        "wml",
        "mht",
        "mhtml",
        "svg",
        "svgz",
    }
)

# What a browser runs when the file is opened: these are quarantined.
ACTIVE_EXTENSIONS = PAGE_EXTENSIONS | {"js", "mjs", "php", "phtml", "pht", "phar", "swf"}
_ACTIVE_CONTENT = frozenset(
    {
        "text/html",
        "application/xhtml+xml",
        "text/xml",
        "application/xml",
        "image/svg+xml",
        "application/javascript",
        "text/javascript",
        "application/x-shockwave-flash",
    }
)
_ACTIVE_MARKERS = (b"<script", b"<html", b"<svg", b"<!doctype html", b"<?xml", b"<body")

_POSTER_EXTENSIONS = frozenset(RASTER_IMAGE_EXTENSIONS.values()) | {"jpeg"}

# Never in the media library, so quarantined at every start (SVGs are re-sanitised).
BOOT_QUARANTINE_EXTENSIONS = ACTIVE_EXTENSIONS - {"svg"}


def _is_active(extension, head):
    """Whether a browser could run the file: by extension, sniffed type or markup."""
    if extension in ACTIVE_EXTENSIONS:
        return True
    try:
        detected = magic.from_buffer(head, mime=True) or ""
    except Exception:
        detected = ""
    if detected in _ACTIVE_CONTENT or detected.endswith("+xml"):
        return True
    lowered = head.lower()
    return any(marker in lowered for marker in _ACTIVE_MARKERS)


def _placeholder_png():
    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", (64, 64), (220, 220, 220)).save(buffer, format="PNG")
    return buffer.getvalue()


def _extension(path):
    return path.suffix.lower().lstrip(".")


def _write_new(path, data):
    """Write a new file, readable by its owner only: created exclusively, never through a link."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
    except BaseException:
        Path(path).unlink(missing_ok=True)
        raise


class Command(BaseCommand):
    help = (
        "Find media stored before the 1.9.2 upload checks (web pages, unsanitised SVGs, "
        "files of other types) and, with --apply, sanitise or quarantine them."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--apply",
            action="store_true",
            help="Make the changes. Without it, only report what would be done.",
        )
        parser.add_argument(
            "--boot",
            action="store_true",
            help="Only the changes that need no review, made at every start: re-sanitise "
            "stored SVGs in place, quarantine pages and posters the media library never "
            "takes, and move a signing key out of the media folder.",
        )
        parser.add_argument(
            "--quarantine-dir",
            help="Where moved files and SVG originals go (default: media-quarantine in "
            "BACKUP_DIR). Must be outside MEDIA_ROOT.",
        )

    def handle(self, *args, **options):
        self.boot = options["boot"]
        self.apply = options["apply"] or self.boot
        self.counts = Counter()
        self.media_root = Path(settings.MEDIA_ROOT).resolve()
        self.media_root_as_set = Path(os.path.abspath(settings.MEDIA_ROOT))
        quarantine = options["quarantine_dir"] or Path(settings.BACKUP_DIR, "media-quarantine")
        self.quarantine = Path(quarantine).resolve()
        if self.quarantine == self.media_root or self.media_root in self.quarantine.parents:
            raise CommandError(
                f"The quarantine folder {self.quarantine} is inside MEDIA_ROOT, which the "
                "web server serves. Choose another one with --quarantine-dir."
            )
        try:
            default_storage.path("probe")
        except NotImplementedError as exc:
            raise CommandError("This command works on media stored on this server's disk.") from exc

        if self.boot:
            self._boot()
            return

        if not self.apply:
            self.stdout.write(
                self.style.WARNING("Dry run: nothing is changed. Add --apply to act.")
            )

        referenced = set()
        for asset in MediaAsset.all_objects.order_by("created_at").iterator():
            try:
                self._check_asset(asset, referenced)
            except OSError as exc:
                # One unreadable file must not stop the run.
                self.counts["files that couldn't be checked (see above)"] += 1
                self.stdout.write(self.style.ERROR(f"couldn't check asset {asset.pk}: {exc}"))
        for thumbnail in MediaThumbnail.objects.iterator():
            for field in (thumbnail.file, thumbnail.webp_file, thumbnail.avif_file):
                if field:
                    referenced.add(field.name)
        self._check_unreferenced_library_files(referenced)
        self._resanitise_svg_folders()
        self._check_signing_keys()
        self._list_pages_elsewhere()
        self._summary()

    def _boot(self):
        """What docker-entrypoint.sh runs on every start: nothing that needs review."""
        svgs = MediaAsset.all_objects.filter(original_file__iendswith=".svg")
        for asset in svgs.iterator():
            try:
                path = self._existing_path(asset.original_file.name)
                if path is None:
                    continue
                original = path.read_bytes()
                try:
                    clean = sanitize_svg(original)
                except Exception:
                    self.counts[
                        "SVGs that can't be sanitised (run sanitize_stored_media to see them)"
                    ] += 1
                    continue
                if clean != original:
                    self._resanitise(path, original, clean, asset)
            except (OSError, ValueError) as exc:
                self.counts["files that couldn't be checked"] += 1
                self.stdout.write(self.style.ERROR(f"couldn't check asset {asset.pk}: {exc}"))
        self._boot_remove_posters()  # first: a poster may be named as a page
        self._boot_quarantine_pages()
        self._resanitise_svg_folders()
        self._check_signing_keys()
        self._relocate_private_files()
        self.counts.pop("missing files (left alone)", None)
        if self.counts:
            self._summary()

    def _boot_quarantine_pages(self):
        """Media library files named as a page, XML or script: the library never takes them.

        Where the web server's rules for /media/ aren't confirmed, it may serve them
        as pages from the store's domain, so files in the library's folder that no
        asset points to are checked by name as well, and SVGs there are re-sanitised
        (or quarantined, if they can't be).
        """
        pattern = r"\.(" + "|".join(sorted(BOOT_QUARANTINE_EXTENSIONS)) + r")$"
        referenced = set()
        for asset in MediaAsset.all_objects.filter(original_file__iregex=pattern).iterator():
            try:
                referenced.add(asset.original_file.name)
                path = self._existing_path(asset.original_file.name)
                if path is None:
                    continue
                self._quarantine(path, f"a .{_extension(path)} file the media library never takes")
                self._replace_with_placeholder(asset)
                self.counts["assets moved to the recycle bin, with a placeholder image"] += 1
            except (OSError, ValueError) as exc:
                self.counts["files that couldn't be checked"] += 1
                self.stdout.write(self.style.ERROR(f"couldn't check asset {asset.pk}: {exc}"))

        from core.nginx_media import media_rules_status

        try:
            rules_confirmed = media_rules_status() == "ok"
        except Exception:  # an unreadable config confirms nothing
            rules_confirmed = False
        if rules_confirmed:
            return
        for path in self._files(self.media_root / "media_library"):
            extension = _extension(path)
            if extension != "svg" and extension not in BOOT_QUARANTINE_EXTENSIONS:
                continue
            if path.relative_to(self.media_root).as_posix() in referenced:
                continue
            try:
                if extension == "svg":
                    self._make_svg_safe(path)
                else:
                    self._quarantine(path, f"a .{extension} file the media library never takes")
            except (OSError, ValueError) as exc:
                self.counts["files that couldn't be checked"] += 1
                self.stdout.write(self.style.ERROR(f"couldn't check {self._relative(path)}: {exc}"))

    def _make_svg_safe(self, path):
        """Re-sanitise an SVG in place, or quarantine it if the sanitiser can't read it."""
        original = path.read_bytes()
        try:
            clean = sanitize_svg(original)
        except Exception as exc:  # SVGRejected, or anything else it can't read
            self._quarantine(path, f"SVG that can't be sanitised ({exc})")
            return
        if clean != original:
            self._resanitise(path, original, clean, None)

    def _boot_remove_posters(self):
        """Posters that aren't a JPEG, PNG, GIF or WebP (checked by content) are taken off."""
        posters = MediaAsset.all_objects.exclude(poster_image="").exclude(poster_image=None)
        for asset in posters.iterator():
            try:
                path = self._existing_path(asset.poster_image.name)
                if path is None:
                    continue
                extension = _extension(path)
                if extension in _POSTER_EXTENSIONS and stored_file_matches(
                    extension, self._head(path)
                ):
                    continue
                self._quarantine(
                    path, f"poster .{extension or '(no extension)'} that isn't an image"
                )
                MediaAsset.all_objects.filter(pk=asset.pk).update(poster_image=None)
                self.counts["posters removed"] += 1
            except (OSError, ValueError) as exc:
                self.counts["files that couldn't be checked"] += 1
                self.stdout.write(self.style.ERROR(f"couldn't check asset {asset.pk}: {exc}"))

    # -- media library assets ------------------------------------------------

    def _check_asset(self, asset, referenced):
        # Renditions Spwig made itself; only the originals and posters came from outside.
        for field in (asset.webp_file, asset.avif_file, asset.converted_video):
            if field:
                referenced.add(field.name)

        if asset.original_file:
            referenced.add(asset.original_file.name)
            path = self._existing_path(asset.original_file.name)
            if path is not None:
                verdict = self._check_library_file(path, asset=asset)
                if verdict and verdict[0] == "quarantine":
                    self._quarantine(path, verdict[1])
                    if self.apply:
                        self._replace_with_placeholder(asset)
                    self.counts[
                        "assets moved to the recycle bin, with a placeholder image"
                        if self.apply
                        else "assets to move to the recycle bin"
                    ] += 1
                elif verdict:
                    self._leave(path, verdict[1])

        if asset.poster_image:
            referenced.add(asset.poster_image.name)
            path = self._existing_path(asset.poster_image.name)
            if path is not None:
                verdict = self._check_poster(path)
                if verdict and verdict[0] == "quarantine":
                    self._quarantine(path, verdict[1])
                    if self.apply:
                        MediaAsset.all_objects.filter(pk=asset.pk).update(poster_image=None)
                    self.counts["posters removed" if self.apply else "posters to remove"] += 1
                elif verdict:
                    self._leave(path, verdict[1])

    def _existing_path(self, name):
        path = Path(default_storage.path(name))
        if not path.is_file():
            self.counts["missing files (left alone)"] += 1
            return None
        return path

    def _head(self, path):
        with open(path, "rb") as f:
            return f.read(2048)

    def _check_library_file(self, path, asset=None):
        """Re-sanitise an SVG; judge any other file.

        Returns None if the file may stay, ("quarantine", why) if a browser could
        run it, or ("leave", why) for an inert file of a type no longer taken.
        """
        extension = _extension(path)
        head = self._head(path)
        if extension in ("svg", "svgz") or b"<svg" in head.lower():
            if extension != "svg":
                return "quarantine", f"SVG content in a .{extension or '(no extension)'} file"
            original = path.read_bytes()
            try:
                clean = sanitize_svg(original)
            except Exception as exc:  # SVGRejected, or anything else it can't read
                return "quarantine", f"SVG that can't be sanitised ({exc})"
            if clean != original:
                self._resanitise(path, original, clean, asset)
            else:
                self.counts["SVGs already clean"] += 1
            return None
        if stored_file_matches(extension, head):
            self.counts["files that may stay"] += 1
            return None
        if _is_active(extension, head):
            return "quarantine", (
                f".{extension or '(no extension)'} file a browser could run, or whose "
                "content doesn't match its extension"
            )
        return "leave", f".{extension or '(no extension)'} file of a type no longer taken"

    def _check_poster(self, path):
        extension = _extension(path)
        head = self._head(path)
        if extension in _POSTER_EXTENSIONS and stored_file_matches(extension, head):
            self.counts["posters that may stay"] += 1
            return None
        if _is_active(extension, head):
            return "quarantine", f"poster .{extension or '(no extension)'} a browser could run"
        return "leave", f"poster .{extension or '(no extension)'} that isn't an image"

    def _check_unreferenced_library_files(self, referenced):
        """Files in the media library's folder that no asset points to."""
        folder = self.media_root / "media_library"
        for path in self._files(folder):
            name = path.relative_to(self.media_root).as_posix()
            if name in referenced:
                continue
            self.counts["unreferenced media library files"] += 1
            try:
                verdict = self._check_library_file(path)
                if verdict and verdict[0] == "quarantine":
                    self._quarantine(path, verdict[1])
                elif verdict:
                    self._leave(path, verdict[1])
            except (OSError, ValueError) as exc:
                self.counts["files that couldn't be checked (see above)"] += 1
                self.stdout.write(self.style.ERROR(f"couldn't check {name}: {exc}"))

    def _resanitise_svg_folders(self):
        """SVGs other features keep under MEDIA_ROOT (logos), re-sanitised in place."""
        for folder in SVG_FOLDERS:
            for path in self._files(self.media_root_as_set / folder):
                if _extension(path) != "svg":
                    continue
                try:
                    original = path.read_bytes()
                    try:
                        clean = sanitize_svg(original)
                    except Exception as exc:
                        self.counts["SVGs elsewhere that can't be sanitised (check by hand)"] += 1
                        self.stdout.write(f"check by hand: {self._relative(path)} ({exc})")
                        continue
                    if clean != original:
                        self._resanitise(path, original, clean, None)
                except (OSError, ValueError) as exc:
                    self.counts["files that couldn't be checked (see above)"] += 1
                    self.stdout.write(self.style.ERROR(f"couldn't check {path}: {exc}"))

    def _check_signing_keys(self):
        """Signing keys that versions before 1.9.2 kept in the served media folder."""
        from design.component_signer import LEGACY_KEYS_FOLDER, move_legacy_keys

        legacy = self.media_root / LEGACY_KEYS_FOLDER
        found = list(self._files(legacy))
        if not found:
            if self.apply:
                self._rotate_exposed_key()
            return
        if not self.apply:
            for path in found:
                self.counts["signing key files to move out of media"] += 1
                self.stdout.write(
                    f"would move: {path.relative_to(self.media_root).as_posix()} (component "
                    f"signing key in the served media folder) -> {settings.COMPONENT_SIGNING_DIR}"
                )
            return
        for line in move_legacy_keys():
            self.stdout.write(line)
            if line.startswith("moved "):
                self.counts["signing key files moved out of media"] += 1
            else:
                self.counts["signing key files left in media (see above)"] += 1
        self._rotate_exposed_key()

    def _relocate_private_files(self):
        """Developers' packages a restored older backup put in media (Spwig's marketplace)."""
        from django.apps import apps

        if not apps.is_installed("developer_portal"):
            return
        from developer_portal.storage import relocate_packages_from_media

        moved = relocate_packages_from_media()
        if moved:
            self.counts["submitted packages moved out of media"] += moved

    def _rotate_exposed_key(self):
        """A private key that was in the media folder (moved now or earlier) is replaced."""
        from design.component_signer import rotate_exposed_key

        for line in rotate_exposed_key():
            self.stdout.write(self.style.WARNING(line))
            self.counts["signing key replaced (it was in the media folder)"] = 1

    def _list_pages_elsewhere(self):
        skipped = {
            self.media_root / name
            for name in ("media_library", "component_signing", *SERVER_WRITTEN_FOLDERS)
        } | {self.media_root / folder for folder in SVG_FOLDERS}
        for path in self._files(self.media_root, skip=skipped):
            if _extension(path) in ("pem", "key") and b"PRIVATE KEY" in self._head(path):
                self.counts["private keys elsewhere in media (check by hand)"] += 1
                self.stdout.write(
                    f"check by hand: {path.relative_to(self.media_root).as_posix()} "
                    "(a private key in the served media folder)"
                )
            elif _extension(path) in PAGE_EXTENSIONS:
                self.counts["pages, XML or SVG elsewhere (check by hand)"] += 1
                self.stdout.write(
                    f"check by hand: {path.relative_to(self.media_root).as_posix()} "
                    "(outside the media library; another feature may use it)"
                )

    def _files(self, folder, skip=()):
        if not folder.is_dir():
            return
        for root, dirs, files in os.walk(folder, followlinks=False):
            root_path = Path(root)
            dirs[:] = [d for d in dirs if root_path / d not in skip]
            for name in files:
                path = root_path / name
                if path.is_file() and not path.is_symlink():
                    yield path

    # -- actions -------------------------------------------------------------

    def _relative(self, path):
        """The path as shown and as kept in the quarantine folder, relative to MEDIA_ROOT.

        Worked out from the path as found, not resolved: a link pointing out of
        MEDIA_ROOT must not stop the run.
        """
        for root in (self.media_root_as_set, self.media_root):
            try:
                return Path(os.path.abspath(path)).relative_to(root).as_posix()
            except ValueError:
                continue
        return Path(os.path.abspath(path)).as_posix().lstrip("/")

    def _give_to_app(self, path):
        """At boot this runs as root: what it makes must stay usable by the app."""
        if os.geteuid() == 0:
            owner = self.media_root.stat()
            os.chown(path, owner.st_uid, owner.st_gid, follow_symlinks=False)

    def _quarantine_path(self, *parts):
        destination = self.quarantine.joinpath(*parts)
        missing = [p for p in (destination.parent, *destination.parent.parents) if not p.exists()]
        destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        for folder in missing:
            self._give_to_app(folder)
        candidate, n = destination, 1
        while candidate.exists():
            candidate = destination.with_name(f"{destination.name}.{n}")
            n += 1
        return candidate

    def _quarantine(self, path, reason):
        relative = self._relative(path)
        self.counts["files quarantined" if self.apply else "files to quarantine"] += 1
        if not self.apply:
            self.stdout.write(f"would quarantine: {relative} ({reason})")
            return
        destination = self._quarantine_path("files", relative)
        shutil.move(str(path), str(destination))
        self._give_to_app(destination)
        self.stdout.write(f"quarantined: {relative} -> {destination} ({reason})")

    def _leave(self, path, reason):
        self.counts["files of other types left in place (they run nothing)"] += 1
        self.stdout.write(f"left in place: {self._relative(path)} ({reason})")

    def _replace_with_placeholder(self, asset):
        """Give a quarantined asset a placeholder image and put it in the recycle bin.

        Other records may point at the asset (some protect it from deletion), and
        restoring it from the recycle bin must never give an asset without a file.
        """
        data = _placeholder_png()
        name = default_storage.save(f"media_library/quarantined/{asset.pk}.png", ContentFile(data))
        if os.geteuid() == 0:
            owner = self.media_root.stat()
            path = Path(default_storage.path(name))
            for target in (path, path.parent):
                os.chown(target, owner.st_uid, owner.st_gid)
        MediaAsset.all_objects.filter(pk=asset.pk).update(
            original_file=name,
            mime_type="image/png",
            file_size=len(data),
            width=64,
            height=64,
            webp_file=None,
            avif_file=None,
            is_deleted=True,
            deleted_at=asset.deleted_at or timezone.now(),
        )

    def _resanitise(self, path, original, clean, asset):
        relative = self._relative(path)
        self.counts["SVGs re-sanitised" if self.apply else "SVGs to re-sanitise"] += 1
        if not self.apply:
            self.stdout.write(f"would re-sanitise: {relative}")
            return
        backup = self._quarantine_path("svg-originals", relative + ".orig")
        _write_new(backup, original)
        self._give_to_app(backup)
        info = path.stat()
        temporary = path.with_name(f".{path.name}.{secrets.token_hex(8)}.sanitising")
        _write_new(temporary, clean)
        try:
            # Keep the file's owner and mode: at boot this runs as root, and the app
            # (another user) must still be able to replace or delete the file.
            os.chmod(temporary, info.st_mode & 0o777)
            if os.geteuid() == 0:
                os.chown(temporary, info.st_uid, info.st_gid)
            os.replace(temporary, path)
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
        if asset is not None:
            MediaAsset.all_objects.filter(pk=asset.pk).update(file_size=len(clean))
        self.stdout.write(f"re-sanitised: {relative} (original kept at {backup})")

    def _summary(self):
        self.stdout.write("")
        self.stdout.write(self.style.MIGRATE_HEADING("Summary"))
        for label, count in sorted(self.counts.items()):
            self.stdout.write(f"  {label}: {count}")
        if not self.counts:
            self.stdout.write("  no media files found")
        if (
            not self.apply
            and not self.boot
            and any(self.counts[k] for k in ("files to quarantine", "SVGs to re-sanitise"))
        ):
            self.stdout.write(self.style.WARNING("Run again with --apply to make these changes."))
