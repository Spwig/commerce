"""Checks for link URLs that staff, customers, imports or remote services supply.

A link such as ``javascript:...`` runs script in the store's origin when it is
clicked, so every URL that ends up in an ``href`` must use a known scheme.
Browsers drop tabs and line breaks anywhere in a URL and control characters at
its ends (``"java\\tscript:"`` is ``javascript:``), so any URL containing a
control character is refused outright rather than parsed.
"""

import re

LINK_SCHEMES = ("http", "https", "mailto", "tel")
WEB_SCHEMES = ("http", "https")

_SCHEME_RE = re.compile(r"^([A-Za-z][A-Za-z0-9+.\-]*):")


def safe_link_url(url, schemes=LINK_SCHEMES, allow_relative=True) -> str:
    """Return ``url`` (stripped) if it is a link with an allowed scheme or a relative link, else "".

    ``schemes`` are the absolute schemes allowed. A relative link ("/sale/",
    "sale/", "?page=2", "#top") is allowed when ``allow_relative`` is True;
    "//host/path" counts as relative (it keeps the page's http/https scheme).
    """
    if not isinstance(url, str):
        return ""
    value = url.strip()
    if not value:
        return ""
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        return ""
    match = _SCHEME_RE.match(value)
    if match:
        return value if match.group(1).lower() in schemes else ""
    return value if allow_relative else ""


def is_safe_link_url(url, schemes=LINK_SCHEMES, allow_relative=True) -> bool:
    """True if ``url`` is empty or would be kept by safe_link_url."""
    if url is None or (isinstance(url, str) and not url.strip()):
        return True
    return bool(safe_link_url(url, schemes=schemes, allow_relative=allow_relative))
