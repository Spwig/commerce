"""
Theme Version Management

Handles installation, activation, and rollback of theme versions using symlinks.
Provides zero-downtime updates by flipping symlinks atomically.
"""

import json
import logging
import os
import re
import shutil
import stat
from contextlib import nullcontext
from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.cache import cache
from django.db import transaction

logger = logging.getLogger(__name__)

# Paths — themes live in the components_data volume
COMPONENTS_DATA = Path(settings.BASE_DIR) / "components_data"
THEMES_STATIC = COMPONENTS_DATA / "static" / "design" / "themes"
REGISTRY_FILE = COMPONENTS_DATA / "registries" / "themes.json"

# A theme version is SemVer (1.2.3, 1.2.3-beta.1), as the Theme model requires.
# Versions name folders, so nothing else (no "/", no "..") is ever accepted.
THEME_VERSION_RE = re.compile(r"\d+\.\d+\.\d+(?:[-+][0-9A-Za-z][0-9A-Za-z.+-]*)?", re.ASCII)
THEME_SLUG_RE = re.compile(r"[-a-zA-Z0-9_]+", re.ASCII)

# What a theme package may put in the static folder, which the web server serves
# from the store's own domain. Anything else in a package (HTML, SVG, XML, Python,
# README files...) is left out.
THEME_FILE_EXTENSIONS = frozenset(
    {
        ".css",
        ".js",
        ".json",
        ".map",
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".webp",
        ".avif",
        ".ico",
        ".woff",
        ".woff2",
        ".ttf",
        ".otf",
        ".eot",
    }
)


class InvalidThemeVersion(ValueError):
    """A theme slug or version that is not a plain name, or leads outside the theme folder."""


def is_valid_theme_version(version) -> bool:
    """Return True if ``version`` is a SemVer theme version (and so a safe folder name)."""
    return isinstance(version, str) and THEME_VERSION_RE.fullmatch(version) is not None


def is_theme_file_allowed(relative_path) -> bool:
    """Return True if a theme package file of this name may be published as a static file."""
    return Path(str(relative_path)).suffix.lower() in THEME_FILE_EXTENSIONS


class InvalidThemePackage(ValueError):
    """A theme package with a member that would land outside the folder it is extracted to."""


def theme_package_members(zip_ref, allowed=None) -> list:
    """Return the members of a theme package ZIP that may be extracted.

    Refuses the whole package (InvalidThemePackage) if any member has an absolute
    path, a drive letter, a ".." part, or is a link. Leaves out members that are not
    one of the theme's file types (THEME_FILE_EXTENSIONS), or, when ``allowed`` is
    given, members for whose name ``allowed(name)`` is false.
    """
    if allowed is None:
        allowed = is_theme_file_allowed
    members = []
    for info in zip_ref.infolist():
        name = info.filename.replace("\\", "/")
        parts = name.split("/")
        if (
            name.startswith("/")
            or re.match(r"^[A-Za-z]:", name)
            or ".." in parts
            or (info.external_attr >> 16) & 0o170000 == 0o120000
        ):
            raise InvalidThemePackage(f"Theme package member {info.filename!r} is not allowed")
        if info.is_dir():
            continue
        if not allowed(name):
            logger.warning(f"Theme package: left out {info.filename}")
            continue
        members.append(info)
    return members


def _is_within(path: Path, root: Path) -> bool:
    """True if ``path`` resolves (links followed) to ``root`` or somewhere inside it."""
    try:
        return path.resolve().is_relative_to(root.resolve())
    except (OSError, RuntimeError):
        return False


def theme_version_dir(theme_slug: str, version: str) -> tuple[Path, Path]:
    """Return (theme folder, version folder), refusing anything that leaves the theme's folder.

    Raises InvalidThemeVersion for a slug or version that is not a plain name, or a
    folder that resolves (through a link) outside THEMES_STATIC / theme folder.
    """
    if not isinstance(theme_slug, str) or THEME_SLUG_RE.fullmatch(theme_slug) is None:
        raise InvalidThemeVersion(f"Invalid theme name: {theme_slug!r}")
    if not is_valid_theme_version(version):
        raise InvalidThemeVersion(f"Invalid theme version: {version!r}")
    theme_dir = THEMES_STATIC / theme_slug
    version_dir = theme_dir / version
    if not _is_within(theme_dir, THEMES_STATIC) or not _is_within(version_dir, theme_dir):
        raise InvalidThemeVersion(f"Theme version {version!r} is outside the theme folder")
    return theme_dir, version_dir


def _point_link(link: Path, target: str | None) -> None:
    """Make ``link`` a relative link to ``target`` (a name in the same folder), or remove it."""
    temp_link = link.with_name(link.name + ".tmp")
    if temp_link.is_symlink() or temp_link.exists():
        temp_link.unlink()
    if target is None:
        if link.is_symlink():
            link.unlink()
        return
    try:
        temp_link.symlink_to(target)
        temp_link.replace(link)
    finally:
        if temp_link.is_symlink():
            temp_link.unlink()


def _restore_link(link: Path, previous_target: str | None, theme_dir: Path) -> None:
    """Put ``link`` back as it was before a failed activation (removed if it led outside)."""
    try:
        _point_link(link, previous_target)
        if link.is_symlink() and not _is_within(link, theme_dir):
            link.unlink()
    except OSError as e:
        logger.error(f"Could not restore {link}: {e}")


# Opening a folder with these flags fails if the name is a link: nothing below
# components_data is ever reached through a link that could have been swapped.
_DIR_NO_LINKS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW

EXPOSED_SECRETS_WARNING = (
    "Static files may have published what it pointed to: treat the store's SECRET_KEY, "
    "the component signing key and any database dumps as exposed, and replace them."
)


def _open_themes_folder() -> int:
    """Open THEMES_STATIC and return its descriptor, refusing a link at any step.

    Every step from components_data down (components_data/static/design/themes) is
    opened relative to the one above it without following links.
    """
    components_data = THEMES_STATIC.parent.parent.parent
    fd = os.open(components_data, _DIR_NO_LINKS)
    try:
        for part in THEMES_STATIC.relative_to(components_data).parts:
            child = os.open(part, _DIR_NO_LINKS, dir_fd=fd)
            os.close(fd)
            fd = child
    except BaseException:
        os.close(fd)
        raise
    return fd


def _theme_folders():
    """Yield (name, descriptor) for each theme folder that is a real folder, not a link."""
    try:
        themes_fd = _open_themes_folder()
    except FileNotFoundError:
        return
    except OSError as e:
        logger.error(f"Theme folders not checked: {THEMES_STATIC} could not be opened ({e})")
        return
    try:
        for name in sorted(os.listdir(themes_fd)):
            try:
                theme_fd = os.open(name, _DIR_NO_LINKS, dir_fd=themes_fd)
            except OSError:
                continue  # a file, or a link (never followed)
            try:
                yield name, theme_fd
            finally:
                os.close(theme_fd)
    finally:
        os.close(themes_fd)


def _link_stays_in_theme(target: str, theme_name: str, theme_fd: int) -> bool:
    """True if a link in a theme folder names a sibling version folder (worked out without
    following any link): "1.2.0", or the absolute path of that folder."""
    norm = os.path.normpath(target)
    if os.path.isabs(norm):
        theme_path = os.path.normpath(str(THEMES_STATIC / theme_name))
        if os.path.dirname(norm) not in {theme_path, os.path.realpath(theme_path)}:
            return False
        norm = os.path.basename(norm)
    if "/" in norm or norm in {"", ".", ".."}:
        return False
    try:
        st = os.stat(norm, dir_fd=theme_fd, follow_symlinks=False)
    except FileNotFoundError:
        return True  # names a version that isn't there: dangling, but inside
    return not stat.S_ISLNK(st.st_mode)


def remove_escaping_theme_links() -> list[str]:
    """Remove links in theme folders that lead outside their theme, and log each one.

    Earlier versions let a theme be "activated" with a version such as
    ``../../../../backups``; the ``current`` link it made stayed behind, and the
    static file collection that runs at every start published what it pointed to.
    No link is ever followed while checking. Returns the paths removed, relative to
    the themes folder.
    """
    removed = []
    for theme_name, theme_fd in _theme_folders():
        for entry in sorted(os.listdir(theme_fd)):
            try:
                if not stat.S_ISLNK(os.stat(entry, dir_fd=theme_fd, follow_symlinks=False).st_mode):
                    continue
                target = os.readlink(entry, dir_fd=theme_fd)
                if _link_stays_in_theme(target, theme_name, theme_fd):
                    continue
                os.unlink(entry, dir_fd=theme_fd)
            except OSError as e:
                logger.error(f"Could not check or remove theme link {theme_name}/{entry}: {e}")
                continue
            relative = f"{theme_name}/{entry}"
            removed.append(relative)
            logger.warning(
                "Removed theme link %s: it pointed outside its theme folder (to %s). %s",
                relative,
                target,
                EXPOSED_SECRETS_WARNING,
            )
    return removed


def remove_unexpected_theme_files() -> list[str]:
    """Remove files in installed theme versions that a theme package may not contain.

    Before the file-type rule, activating a theme copied every file of its package
    into the static folder (HTML included), and static collection publishes them
    again at every start. Removes anything under <theme>/<version>/theme/ that is a
    link or not one of THEME_FILE_EXTENSIONS, without following links, and logs it.
    Returns the paths removed, relative to the themes folder.
    """
    removed = []
    for theme_name, theme_fd in _theme_folders():
        for version in sorted(os.listdir(theme_fd)):
            try:
                version_fd = os.open(version, _DIR_NO_LINKS, dir_fd=theme_fd)
            except OSError:
                continue  # "current" and other links, or files
            try:
                try:
                    files_fd = os.open("theme", _DIR_NO_LINKS, dir_fd=version_fd)
                except OSError:
                    continue
                try:
                    for dirpath, dirnames, filenames, dirfd in os.fwalk(
                        ".", dir_fd=files_fd, follow_symlinks=False
                    ):
                        for name in sorted(dirnames + filenames):
                            st = os.stat(name, dir_fd=dirfd, follow_symlinks=False)
                            if stat.S_ISDIR(st.st_mode):
                                continue
                            if name in dirnames:
                                dirnames.remove(name)  # a link to a folder: never entered
                            if not stat.S_ISLNK(st.st_mode) and is_theme_file_allowed(name):
                                continue
                            relative = os.path.normpath(
                                os.path.join(theme_name, version, "theme", dirpath, name)
                            )
                            try:
                                os.unlink(name, dir_fd=dirfd)
                            except OSError as e:
                                logger.error(f"Could not remove theme file {relative}: {e}")
                                continue
                            removed.append(relative)
                            logger.warning(
                                "Removed %s: a theme may only publish CSS, JS, JSON, "
                                "images and fonts",
                                relative,
                            )
                finally:
                    os.close(files_fd)
            finally:
                os.close(version_fd)
    return removed


class ThemeActivationError(Exception):
    """A step of a theme activation failed; everything it changed is put back."""


def _read_registry_file() -> bytes | None:
    """The theme registry file's exact bytes (None if there is none), to put back on failure."""
    try:
        return REGISTRY_FILE.read_bytes()
    except FileNotFoundError:
        return None


def _write_registry_file(content: bytes | None) -> None:
    """Put the theme registry file back as ``_read_registry_file`` found it."""
    try:
        if content is None:
            REGISTRY_FILE.unlink(missing_ok=True)
        else:
            REGISTRY_FILE.parent.mkdir(parents=True, exist_ok=True)
            REGISTRY_FILE.write_bytes(content)
    except OSError as e:
        logger.error(f"Could not restore the theme registry: {e}")


def _activate_theme_in_database(theme_slug: str, version: str) -> None:
    """Make the theme active at ``version``: Theme.version, compiled CSS, the active theme.

    Runs inside the activation's transaction. Raises if the CSS of a new version
    can't be built, so the store never serves one version's CSS with another's files.
    """
    from .models import GlobalDesignSettings
    from .theme_models import Theme

    theme_obj = Theme.objects.filter(slug=theme_slug).first()
    if not theme_obj:
        logger.warning(f"Theme '{theme_slug}' not found in database, skipping DB update")
        return

    # Sync Theme.version BEFORE extract_theme(): it installs and activates
    # self.version, so a stale version would flip the link back.
    version_changed = theme_obj.version != version
    if version_changed:
        logger.info(f"Syncing Theme {theme_slug} version {theme_obj.version} -> {version}")
        theme_obj.version = version
        theme_obj.save(update_fields=["version"])

    design_settings = GlobalDesignSettings.get_settings()
    design_settings.active_theme = theme_obj
    design_settings.save(update_fields=["active_theme"])
    logger.info(f"Set GlobalDesignSettings.active_theme = {theme_slug}")

    # Regenerate compiled_css so the canvas picks up current platform CSS.
    if theme_obj.package_file:
        if theme_obj.extract_theme() is not False:
            logger.info(f"Regenerated compiled_css for {theme_slug} {version}")
        elif version_changed:
            raise ThemeActivationError(f"Could not build the CSS of {theme_slug} {version}")
        else:
            logger.warning(f"Could not rebuild compiled_css for {theme_slug}; kept the current CSS")


def _verify_current_link(current_link: Path, version: str) -> None:
    """Check ``current`` resolves to ``version``, re-pointing it once; raise if it won't."""
    if current_link.resolve().name == version:
        return
    logger.warning(f"Symlink drift: {current_link} does not point to {version}. Re-flipping.")
    _point_link(current_link, version)
    final_target = current_link.resolve().name
    if final_target != version:
        raise ThemeActivationError(
            f"Could not establish symlink to {version} (resolves to {final_target})"
        )


def _clear_theme_caches() -> None:
    """Drop cached theme data. Best effort: a cache failure is logged, never undone."""
    try:
        cache.delete("active_theme")
        cache.delete_pattern("theme_*")
    except Exception as e:
        logger.warning(f"Theme activated, but the theme caches could not be cleared: {e}")


class ThemeVersionManager:
    """Manages theme versions using symlink-based activation"""

    @staticmethod
    def get_registry() -> dict[str, Any]:
        """Load theme_registry.json"""
        if not REGISTRY_FILE.exists():
            return {"version": "1.0", "themes": {}}

        with open(REGISTRY_FILE) as f:
            return json.load(f)

    @staticmethod
    def save_registry(registry: dict[str, Any]):
        """Save theme_registry.json"""
        REGISTRY_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(REGISTRY_FILE, "w") as f:
            json.dump(registry, f, indent=2)

    @staticmethod
    def install_theme_version(theme_slug: str, version: str, package_path: Path) -> dict[str, Any]:
        """
        Install a new theme version from package.

        Args:
            theme_slug: Theme slug (e.g., 'default', 'modern-dark')
            version: Version string (e.g., '1.0.0', '2.0.0')
            package_path: Path to extracted package directory

        Returns:
            Dict with success status and details
        """
        try:
            # Create version directory
            _theme_dir, version_dest = theme_version_dir(theme_slug, version)

            version_dest.mkdir(parents=True, exist_ok=True)

            # Copy all theme files (theme/ directory contains css/, manifest.json, etc.)
            theme_src = package_path / "theme"
            if not theme_src.exists():
                # Some packages might have files at root
                theme_src = package_path

            # Copy the theme's own file types only: this folder is served as static
            # files from the store's domain. Links are never followed.
            for item in theme_src.rglob("*"):
                if item.is_symlink() or not item.is_file():
                    continue
                rel_path = item.relative_to(theme_src)
                if not is_theme_file_allowed(rel_path):
                    logger.warning(f"Theme {theme_slug} {version}: left out {rel_path}")
                    continue
                dest_file = version_dest / "theme" / rel_path
                dest_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item, dest_file)

            logger.info(f"Copied theme files for {theme_slug} {version}")

            # Update registry
            registry = ThemeVersionManager.get_registry()

            if theme_slug not in registry["themes"]:
                registry["themes"][theme_slug] = {
                    "current_version": version,
                    "available_versions": [version],
                    "description": f"{theme_slug.replace('-', ' ').replace('_', ' ').title()} theme",
                    "author": "Spwig",
                    "category": "theme",
                }
            else:
                if version not in registry["themes"][theme_slug]["available_versions"]:
                    registry["themes"][theme_slug]["available_versions"].append(version)

            ThemeVersionManager.save_registry(registry)

            return {
                "success": True,
                "message": f"Theme {theme_slug} {version} installed successfully",
                "theme": theme_slug,
                "version": version,
            }

        except Exception as e:
            logger.error(f"Failed to install {theme_slug} {version}: {e}")
            return {
                "success": False,
                "error": str(e),
                "theme": theme_slug,
                "version": version,
            }

    @staticmethod
    def activate_theme_version(
        theme_slug: str, version: str, *, update_active_theme: bool = True
    ) -> dict[str, Any]:
        """Activate a theme version: point its 'current' link at it, all or nothing.

        The link, the theme registry and (when ``update_active_theme``) the Theme row's
        version and compiled CSS and the store's active theme change together. If any
        step fails, every one of them is put back as it was. Clearing the theme caches
        afterwards is best effort: a failure there is logged, not undone.

        Args:
            theme_slug: Theme slug
            version: Version to activate (e.g., '1.0.0')
            update_active_theme: If True, also set GlobalDesignSettings.active_theme.
                Set to False during bulk installation or theme extraction to avoid
                the last installed theme overwriting the default theme selection.

        Returns:
            Dict with success status
        """
        try:
            theme_dir, version_dir = theme_version_dir(theme_slug, version)
        except InvalidThemeVersion as e:
            logger.warning(f"Refused to activate theme {theme_slug!r} version {version!r}: {e}")
            return {"success": False, "error": "Invalid theme version", "invalid_version": True}

        if version_dir.is_symlink() or not version_dir.is_dir():
            return {
                "success": False,
                "error": f"Version {version} does not exist for {theme_slug}",
            }

        logger.info(
            f"Activating {theme_slug} {version} (update_active_theme={update_active_theme})"
        )
        current_link = theme_dir / "current"
        previous_target = os.readlink(current_link) if current_link.is_symlink() else None
        previous_registry = _read_registry_file()
        flipped = False
        try:
            # Database changes are rolled back with everything else if a later step fails.
            with transaction.atomic() if update_active_theme else nullcontext():
                _point_link(current_link, version)
                flipped = True
                logger.debug(f"Symlink flipped: {current_link} -> {version}")

                registry = ThemeVersionManager.get_registry()
                if theme_slug in registry["themes"]:
                    registry["themes"][theme_slug]["current_version"] = version
                    ThemeVersionManager.save_registry(registry)

                # Skipped during bulk installation so the default theme isn't overwritten.
                if update_active_theme:
                    _activate_theme_in_database(theme_slug, version)

                # extract_theme() above activates again (same version): check the link
                # still points where it should before anything is committed.
                _verify_current_link(current_link, version)
        except Exception as e:
            logger.error(f"Failed to activate {theme_slug} {version}: {e}")
            if flipped:
                _restore_link(current_link, previous_target, theme_dir)
                _write_registry_file(previous_registry)
                _clear_theme_caches()
            return {
                "success": False,
                "error": str(e),
                "theme": theme_slug,
                "version": version,
            }

        _clear_theme_caches()
        logger.info(f"Activated {theme_slug} {version}")
        return {
            "success": True,
            "message": f"✅ {theme_slug} {version} activated! Changes live immediately.",
            "theme": theme_slug,
            "version": version,
            "requires_restart": False,  # No restart needed!
        }

    @staticmethod
    def get_theme_versions(theme_slug: str) -> list[str]:
        """Get all available versions for a theme"""
        theme_dir = THEMES_STATIC / theme_slug

        if not theme_dir.exists():
            return []

        versions = []
        for item in theme_dir.iterdir():
            if item.is_dir() and item.name not in ["current", "current.tmp"]:
                # Check if it looks like a version (digits and dots)
                if any(c.isdigit() for c in item.name):
                    versions.append(item.name)

        return sorted(versions, reverse=True)  # Newest first

    @staticmethod
    def get_current_version(theme_slug: str) -> str | None:
        """Get currently active version"""
        current_link = THEMES_STATIC / theme_slug / "current"

        if current_link.exists() and current_link.is_symlink():
            return current_link.resolve().name

        return None

    @staticmethod
    def rollback_theme(theme_slug: str, to_version: str | None = None) -> dict[str, Any]:
        """
        Rollback theme to previous version or specified version.

        Args:
            theme_slug: Theme slug
            to_version: Version to rollback to (if None, uses previous version)

        Returns:
            Dict with success status
        """
        if to_version is not None and not is_valid_theme_version(to_version):
            logger.warning(f"Refused to roll theme {theme_slug!r} back to {to_version!r}")
            return {"success": False, "error": "Invalid theme version", "invalid_version": True}

        try:
            current = ThemeVersionManager.get_current_version(theme_slug)
            if not current:
                return {"success": False, "error": f"No current version for {theme_slug}"}

            if to_version is None:
                # Find previous version
                versions = ThemeVersionManager.get_theme_versions(theme_slug)
                if len(versions) < 2:
                    return {"success": False, "error": "No previous version available for rollback"}

                # Get version before current
                try:
                    current_index = versions.index(current)
                    to_version = versions[current_index + 1]
                except (ValueError, IndexError):
                    to_version = versions[1]  # Fallback to second newest

            # Activate the target version
            return ThemeVersionManager.activate_theme_version(theme_slug, to_version)

        except Exception as e:
            logger.error(f"Failed to rollback {theme_slug}: {e}")
            return {
                "success": False,
                "error": str(e),
                "theme": theme_slug,
            }

    @staticmethod
    def uninstall_theme(theme_slug: str, version: str | None = None) -> dict[str, Any]:
        """
        Uninstall a theme version or entire theme.
        Removes filesystem files, registry entries, header/footer presets,
        and database records (Theme model + cascaded DesignTokens, ThemeAssets,
        ThemeInstallations).

        Cannot uninstall the currently active theme.

        Args:
            theme_slug: Theme slug
            version: Specific version to remove (if None, removes entire theme)

        Returns:
            Dict with success status and cleanup counts
        """
        try:
            if version:
                theme_version_dir(theme_slug, version)
            elif THEME_SLUG_RE.fullmatch(str(theme_slug)) is None:
                raise InvalidThemeVersion(f"Invalid theme name: {theme_slug!r}")
        except InvalidThemeVersion as e:
            logger.warning(f"Refused to uninstall theme {theme_slug!r} version {version!r}: {e}")
            return {"success": False, "error": "Invalid theme version", "invalid_version": True}

        try:
            # Guard: cannot uninstall the active theme
            active = ThemeVersionManager.get_active_theme()
            if active and active["slug"] == theme_slug:
                return {
                    "success": False,
                    "error": "Cannot uninstall the active theme. Switch to a different theme first.",
                    "theme": theme_slug,
                }

            # Remove presets installed by this theme
            try:
                from design.services.theme_preset_installer import ThemePresetInstaller

                preset_result = ThemePresetInstaller.uninstall_presets(theme_slug)
                if preset_result["headers_deleted"] or preset_result["footers_deleted"]:
                    logger.info(
                        f"Removed presets for {theme_slug}: "
                        f"{preset_result['headers_deleted']} headers, "
                        f"{preset_result['footers_deleted']} footers"
                    )
            except Exception as e:
                logger.warning(f"Failed to remove presets for {theme_slug}: {e}")

            if version:
                # Remove specific version
                _theme_dir, version_dir = theme_version_dir(theme_slug, version)

                if version_dir.is_symlink():
                    version_dir.unlink()
                elif version_dir.exists():
                    shutil.rmtree(version_dir)

                # Update registry
                registry = ThemeVersionManager.get_registry()
                if theme_slug in registry["themes"]:
                    versions = registry["themes"][theme_slug]["available_versions"]
                    if version in versions:
                        versions.remove(version)
                    ThemeVersionManager.save_registry(registry)

                message = f"Version {version} removed from {theme_slug}"

            else:
                # Remove entire theme
                theme_dir = THEMES_STATIC / theme_slug

                if theme_dir.is_symlink():
                    theme_dir.unlink()
                elif theme_dir.exists():
                    shutil.rmtree(theme_dir)

                # Update registry
                registry = ThemeVersionManager.get_registry()
                if theme_slug in registry["themes"]:
                    del registry["themes"][theme_slug]
                    ThemeVersionManager.save_registry(registry)

                message = f"Theme {theme_slug} completely removed"

            # Clean up database records
            # Deleting Theme triggers CASCADE on: DesignToken, ThemeAsset,
            # ThemeInstallation. ThemeBranding.theme is SET_NULL (preserved).
            db_cleanup = {"tokens_deleted": 0, "themes_deleted": 0}
            try:
                from .models import DesignToken
                from .theme_models import Theme

                themes_qs = Theme.objects.filter(slug=theme_slug)
                if version:
                    themes_qs = themes_qs.filter(version=version)

                # Log counts before deletion
                token_count = DesignToken.objects.filter(
                    source="theme", theme__in=themes_qs
                ).count()
                theme_count = themes_qs.count()

                if theme_count > 0:
                    themes_qs.delete()  # CASCADE handles tokens, assets, installations
                    db_cleanup["tokens_deleted"] = token_count
                    db_cleanup["themes_deleted"] = theme_count
                    logger.info(
                        f"DB cleanup for {theme_slug}: "
                        f"{theme_count} theme(s), {token_count} token(s) deleted"
                    )
            except Exception as e:
                logger.warning(f"DB cleanup for {theme_slug} had issues: {e}")

            # Invalidate cache
            cache.delete("active_theme")
            cache.delete_pattern("theme_*")

            logger.info(message)

            return {
                "success": True,
                "message": f"✅ {message}",
                "theme": theme_slug,
                "db_cleanup": db_cleanup,
            }

        except Exception as e:
            logger.error(f"Failed to uninstall {theme_slug}: {e}")
            return {
                "success": False,
                "error": str(e),
                "theme": theme_slug,
            }

    @staticmethod
    def get_active_theme() -> dict[str, Any] | None:
        """
        Get the currently active theme from GlobalDesignSettings.

        Returns:
            Dict with theme info {'slug': 'theme-slug', 'name': 'Theme Name', 'version': '1.0.0'}
            or None if no theme is active
        """
        try:
            # Import here to avoid circular dependency
            from .models import GlobalDesignSettings

            settings = GlobalDesignSettings.get_settings()
            if settings.active_theme:
                theme = settings.active_theme
                current_version = ThemeVersionManager.get_current_version(theme.slug)

                return {
                    "slug": theme.slug,
                    "name": theme.name,
                    "version": current_version or theme.version,
                    "id": theme.id,
                }

            return None

        except Exception as e:
            logger.error(f"Failed to get active theme: {e}")
            return None

    @staticmethod
    def health_check(theme_slug: str, version: str) -> dict[str, Any]:
        """
        Perform health check on a theme version.

        Args:
            theme_slug: Theme slug
            version: Version to check

        Returns:
            Dict with health status
        """
        try:
            try:
                _theme_dir, version_dir = theme_version_dir(theme_slug, version)
            except InvalidThemeVersion as e:
                return {"status": "unhealthy", "message": str(e)}

            if not version_dir.exists():
                return {
                    "status": "unhealthy",
                    "message": f"Version directory does not exist: {version_dir}",
                }

            # Check if current symlink is valid
            current_link = THEMES_STATIC / theme_slug / "current"
            if current_link.exists() and current_link.is_symlink():
                current_version = current_link.resolve().name
                if current_version != version:
                    return {
                        "status": "degraded",
                        "message": f"Symlink points to {current_version}, expected {version}",
                    }
            else:
                return {"status": "degraded", "message": "Current symlink is missing or invalid"}

            # Check for essential theme files
            manifest_path = version_dir / "theme" / "manifest.json"
            if not manifest_path.exists():
                return {"status": "unhealthy", "message": "Theme manifest.json is missing"}

            # Check for CSS directory
            css_dir = version_dir / "theme" / "css"
            if not css_dir.exists():
                return {"status": "unhealthy", "message": "Theme CSS directory is missing"}

            return {"status": "healthy", "message": f"Theme {theme_slug} {version} is healthy"}

        except Exception as e:
            logger.error(f"Health check failed for {theme_slug} {version}: {e}")
            return {"status": "unhealthy", "message": str(e)}
