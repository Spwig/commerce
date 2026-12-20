"""Platform versions that may be sent to the upgrader service.

The upgrader puts the version it is given into a backup file name, into the
store's .env file (SPWIG_VERSION=...) and into the image tag it pulls, and a
hotfix version into a folder path. A value with "/", ".." or a line break could
write outside those places or add lines to the .env file, so only a SemVer
version (or "latest" for an upgrade) is ever sent.
"""

import re

LATEST = "latest"

# 1.9.2, 1.10.0-rc.1, 2.0.0+build.5 (ASCII digits and letters only).
PLATFORM_VERSION_RE = re.compile(
    r"\d+\.\d+\.\d+(?:-[0-9A-Za-z][0-9A-Za-z.-]*)?(?:\+[0-9A-Za-z][0-9A-Za-z.-]*)?",
    re.ASCII,
)


def is_platform_version(value) -> bool:
    """Return True if ``value`` is a SemVer platform version such as 1.9.2."""
    return isinstance(value, str) and PLATFORM_VERSION_RE.fullmatch(value) is not None


def clean_upgrade_target(value) -> str:
    """Return the version to upgrade to: a SemVer version, or "latest" when none is given.

    Raises ValueError for anything else.
    """
    if value is None or value == "":
        return LATEST
    if value == LATEST or is_platform_version(value):
        return value
    raise ValueError(f"Not a platform version: {value!r}")
