"""The storefront's scripts get the merchant's translations of their texts.

Storefront scripts read their texts with ``window._mt(key, fallback)`` or
``window.UI_STRINGS['js.<name>']``, from the JSON the ``js_ui_translations``
context processor puts in the page. Three things kept them in English:
``_mt`` looked keys up without the ``js.`` prefix the JSON uses, half of its
callers used keys that were never registered, and nothing defined
``window.UI_STRINGS``. ``_mt`` now tries ``js.<key>`` first and the strings are
read once the JSON is on the page.

Every key a script asks for must be registered, and the JSON must not let a
merchant's translation end its script tag.
"""

import json
import os
import re
from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.contrib.sessions.backends.db import SessionStore
from django.core.cache import cache
from django.template.loader import render_to_string
from django.test import RequestFactory

from translations.models import SiteLanguage, UITranslationOverride
from translations.ui_string_registry import UI_STRING_REGISTRY

SKIP_DIRS = {"staticfiles", "node_modules", ".git", "components_data", "media"}
MT_CALL = re.compile(r"""\b_mt\(\s*['"]([^'"]+)['"]""")
UI_STRINGS_READ = re.compile(r"""UI_STRINGS(?:\?\.)?\[\s*['"]([^'"]+)['"]\s*\]""")
SEARCH_STR = re.compile(r"""\b_str\(\s*['"](js\.[^'"]+)['"]""")  # search autocomplete's reader
UI_TRANSLATIONS_TAG = re.compile(
    r'<script id="ui-translations" type="application/json">(.*?)</script>', re.S
)


def _storefront_scripts():
    base = Path(settings.BASE_DIR)
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for filename in filenames:
            if filename.endswith(".js") and not filename.endswith(".min.js"):
                path = Path(dirpath) / filename
                yield path.relative_to(base).as_posix(), path.read_text(errors="ignore")


def test_every_mt_key_a_script_uses_is_registered():
    unknown = {}
    for path, text in _storefront_scripts():
        for key in MT_CALL.findall(text):
            registered = key if key.startswith("js.") else f"js.{key}"
            if registered not in UI_STRING_REGISTRY:
                unknown.setdefault(path, []).append(key)

    assert unknown == {}, "register these as js.<key> in translations/ui_string_registry.py"


def test_every_ui_strings_key_a_script_reads_is_registered():
    unknown = {}
    for path, text in _storefront_scripts():
        for key in UI_STRINGS_READ.findall(text) + SEARCH_STR.findall(text):
            if key not in UI_STRING_REGISTRY:
                unknown.setdefault(path, []).append(key)

    assert unknown == {}


@pytest.mark.django_db
def test_the_storefront_page_carries_the_merchants_js_strings_safely():
    english = SiteLanguage.objects.create(code="en", name="English", is_active=True)
    hostile = 'Added!</script><img src=x onerror="alert(1)">&'
    UITranslationOverride.objects.create(
        language=english,
        overrides={"js.product_added": hostile, "js.wishlist_error": "Wishlist trouble"},
    )
    cache.delete("ui_trans_overrides:en")
    request = RequestFactory().get("/")
    request.user = AnonymousUser()
    request.session = SessionStore()

    try:
        page = render_to_string("page_builder/base.html", {}, request=request)
    finally:
        cache.delete("ui_trans_overrides:en")

    match = UI_TRANSLATIONS_TAG.search(page)
    assert match, "the page carries no ui-translations JSON"
    data = match.group(1)
    assert "</script" not in data and "<img" not in data
    strings = json.loads(data)
    assert strings["js.product_added"] == hostile
    assert strings["js.wishlist_error"] == "Wishlist trouble"
    assert strings["js.redirecting_to_checkout"] == "Redirecting to checkout..."
    # The script that reads them is on the page.
    assert "page_builder/js/frontend-utils.js" in page
