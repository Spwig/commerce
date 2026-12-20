"""Every page whose scripts call AdminModal gets an AdminModal to call.

Pages that extend the admin base template get ``admin-modal.js`` from it. The
builders (page, rule-group, header/footer, menu, branding, email, form) are full
HTML pages of their own, and several shipped without it, so every
``AdminModal.confirm``/``prompt``/``alert`` on them threw a ReferenceError and
the button did nothing. Pages outside the admin (the storefront, customer
account pages, the loyalty pages, the portals) had the same problem: they load
no admin styles, so their base templates load ``site-dialogs.js``, which gives
the same API on the browser's own dialogs.

These tests read every template, find the scripts it loads that call
``AdminModal``, and follow its ``{% extends %}`` chain to check that one of the
two scripts is loaded on the way.
"""

import os
import re
from pathlib import Path

from django.conf import settings

ADMIN_MODAL = "core/admin/js/admin-modal.js"
SITE_DIALOGS = "core/js/site-dialogs.js"
SKIP_DIRS = {"staticfiles", "node_modules", ".git", "components_data", "media"}
STATIC_JS = re.compile(r"""\{%\s*static\s+['"]([^'"]+\.js)['"]\s*%\}""")
EXTENDS = re.compile(r"""\{%\s*extends\s+['"]([^'"]+)['"]""")
CALLS_ADMIN_MODAL = re.compile(r"\bAdminModal\.\w+\(")


def _walk(base, suffix):
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for filename in filenames:
            if filename.endswith(suffix):
                yield Path(dirpath) / filename


def _scripts_calling_admin_modal(base):
    calling = set()
    for path in _walk(base, ".js"):
        parts = path.relative_to(base).parts
        if "static" not in parts or path.name in ("admin-modal.js", "site-dialogs.js"):
            continue
        static_path = "/".join(parts[parts.index("static") + 1 :])
        if CALLS_ADMIN_MODAL.search(path.read_text(errors="ignore")):
            calling.add(static_path)
    return calling


def _templates(base):
    """Template name (as ``{% extends %}`` names it) -> (repo path, text)."""
    index = {}
    for path in _walk(base, ".html"):
        parts = path.relative_to(base).parts
        if "templates" in parts:
            name = "/".join(parts[parts.index("templates") + 1 :])
            index.setdefault(
                name, (path.relative_to(base).as_posix(), path.read_text(errors="ignore"))
            )
    return index


def _standalone_pages(base):
    for path, text in _templates(base).values():
        if "{% extends" not in text and "<html" in text.lower():
            yield path, text


def _gets_dialogs(name, index, seen=()):
    """Whether ``name`` or a template it extends loads one of the two dialog scripts."""
    if name not in index:
        # Spwig's admin templates override admin/base.html, which loads AdminModal;
        # Django's own admin templates (not in this repo) all extend it.
        return name.startswith("admin/")
    _path, text = index[name]
    if ADMIN_MODAL in text or SITE_DIALOGS in text:
        return True
    parent = EXTENDS.search(text)
    if not parent or name in seen:
        return False
    return _gets_dialogs(parent.group(1), index, (*seen, name))


def test_every_page_that_calls_admin_modal_gets_it():
    base = Path(settings.BASE_DIR)
    calling = _scripts_calling_admin_modal(base)
    assert "page_builder/js/visual-builder.js" in calling  # the scan finds callers
    index = _templates(base)

    missing = {}
    for name, (path, text) in index.items():
        if "{% extends" not in text and "<html" not in text.lower():
            continue  # a partial: it gets its scripts from the page that includes it
        callers = sorted(set(STATIC_JS.findall(text)) & calling)
        if callers and not _gets_dialogs(name, index):
            missing[path] = callers

    assert missing == {}, "these pages call AdminModal but load neither dialog script"


def test_the_storefront_and_portal_bases_load_the_dialog_fallback():
    base = Path(settings.BASE_DIR)
    index = _templates(base)
    names = ["page_builder/base.html", "themes/base.html"]
    # The developer portal is part of Spwig's own install only, not the public source.
    if (base / "developer_portal").is_dir():
        names.append("developer_portal/base.html")

    for name in names:
        assert SITE_DIALOGS in index[name][1], name


def test_a_standalone_page_loads_admin_modal_only_once():
    """admin-modal.js declares ``const AdminModal``; a second copy is a SyntaxError."""
    base = Path(settings.BASE_DIR)
    twice = [path for path, text in _standalone_pages(base) if text.count(ADMIN_MODAL) > 1]

    assert twice == []
