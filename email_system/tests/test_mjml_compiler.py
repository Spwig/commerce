"""Every MJML compile goes through compile_mjml, which keeps escaped values escaped."""

import os
import re
from pathlib import Path

from django.conf import settings

# The one module that may call the MJML compiler itself
COMPILER_MODULE = Path("email_system/services/mjml_compiler.py")

# Folders that hold no application code
SKIPPED_DIRS = {
    ".git",
    "node_modules",
    "staticfiles",
    "media",
    "venv",
    ".venv",
    "components_data",
    "tests",
    "migrations",
}

_DIRECT_USE = re.compile(r"\bmjml_to_html\b|\bmjml2html\b|^\s*(?:from|import)\s+mjml\b", re.M)


def _application_modules():
    root = Path(settings.BASE_DIR)
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIPPED_DIRS and not d.startswith(".")]
        for name in files:
            if not name.endswith(".py") or name.startswith("test_") or name == "conftest.py":
                continue
            path = Path(folder) / name
            yield path.relative_to(root), path


def test_no_module_compiles_mjml_other_than_through_compile_mjml():
    direct = [
        str(relative)
        for relative, path in _application_modules()
        if relative != COMPILER_MODULE
        and _DIRECT_USE.search(path.read_text(encoding="utf-8", errors="ignore"))
    ]

    assert direct == [], f"use compile_mjml() instead of the MJML compiler in: {direct}"


def test_the_compiler_module_is_where_mjml_is_compiled():
    source = (Path(settings.BASE_DIR) / COMPILER_MODULE).read_text(encoding="utf-8")

    assert _DIRECT_USE.search(source)
