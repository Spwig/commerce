"""
Which request paths are the admin, recognised the way the URL resolver routes them.

The admin lives inside ``i18n_patterns``, so it is reached at ``/<language>/admin/``
for every language the store serves: the built-in ones and any a language pack
adds, whatever the length of its code (``/fil/admin/``). Every gate that decides
"is this the admin?" asks here, so the gates cannot drift apart again; a
hard-coded two-letter prefix once let ``/fil/admin/`` through them unchecked.

Pass ``request.path_info``: the market segment and any deployment subpath are
already gone from it, so it is exactly the path the resolver sees.
"""

from functools import lru_cache

from django.conf import settings

ADMIN_PREFIX = "/admin/"
ADMIN_API_PREFIX = "/api/admin/"

# Pages a signed-in staff member keeps whatever their role or the store's account
# status allows: signing in and out, changing their password, the admin's JS
# translations, the account and 2FA pages, and switching language. They change no
# store data. Matched after the language prefix is stripped.
ALWAYS_OPEN_PREFIXES = (
    "/admin/login/",
    "/admin/logout/",
    "/admin/jsi18n/",
    "/admin/password_change/",
    "/accounts/",
)
ALWAYS_OPEN_PATHS = ("/i18n/setlang/",)


@lru_cache(maxsize=8)
def _codes(languages):
    return frozenset(code.lower() for code in languages)


def _store_language_codes():
    """The lower-cased codes in ``settings.LANGUAGES`` (built-in and language packs)."""
    return _codes(tuple(code for code, _name in settings.LANGUAGES))


def split_language_prefix(path):
    """Split off a leading store-language segment.

    ``/en/admin/x/`` → ``("/en", "/admin/x/")``; a path without one comes back
    as ``("", path)``. Case is ignored, so a gate never treats ``/EN/admin/`` as
    something other than the admin.
    """
    if path.startswith("/"):
        segment, slash, rest = path[1:].partition("/")
        if slash and segment.lower() in _store_language_codes():
            return "/" + segment, "/" + rest
    return "", path


def strip_language_prefix(path):
    """``path`` without a leading store-language segment (``/en/admin/`` → ``/admin/``)."""
    return split_language_prefix(path)[1]


def is_admin_path(path):
    """True for an admin panel path: ``/admin/…`` or ``/<store language>/admin/…``."""
    return strip_language_prefix(path).startswith(ADMIN_PREFIX)


def is_admin_api_path(path):
    """True for the merchant app's admin API (``/api/admin/…``, never language-prefixed)."""
    return path.startswith(ADMIN_API_PREFIX)


def is_always_open_path(path):
    """True for the pages in ``ALWAYS_OPEN_PREFIXES`` / ``ALWAYS_OPEN_PATHS``."""
    stripped = strip_language_prefix(path)
    return stripped.startswith(ALWAYS_OPEN_PREFIXES) or stripped in ALWAYS_OPEN_PATHS
