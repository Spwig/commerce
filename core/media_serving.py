"""Response headers for uploaded files (MEDIA_URL).

Uploads are served from the store's own domain, where the admin lives. A file
that a browser opens as a document (HTML, XML, SVG) must not be able to run
script there, and no upload may be sniffed into a different type.

The web-server configs shipped with Spwig (nginx and Caddy) send the same
headers for /media/. This module is the reference for them and is used when
Spwig serves media itself (DEBUG).
"""

import posixpath

from django.http import Http404
from django.views.static import serve

# Lets a sanitised SVG display when opened on its own; nothing in it can run.
MEDIA_DOCUMENT_CSP = "sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:"

_HTML_AND_XML_TYPES = frozenset(
    {
        "text/html",
        "text/xml",
        "application/xml",
        "text/xsl",
        "text/mathml",
        "text/vnd.wap.wml",
    }
)


# What /media/ serves as itself: images, video, 3D models, fonts, PDF and plain data
# (product feeds). Anything else (scripts, stylesheets, WebAssembly, unknown types)
# goes out as application/octet-stream, a sandboxed download: the store's
# Content-Security-Policy allows scripts and styles from 'self', and a .js or .css
# file served with its own type would load as the store's own. The nginx rules
# (core.nginx_media.INLINE_EXTENSIONS) use the same list.
INLINE_EXTENSIONS = frozenset(
    {
        *("jpg", "jpeg", "jpe", "jfif", "png", "gif", "webp", "avif", "ico", "svg", "svgz"),
        *("mp4", "m4v", "mov", "webm", "mkv", "avi", "glb", "gltf", "hdr", "pdf"),
        *("woff", "woff2", "ttf", "otf", "csv", "tsv", "txt", "json", "zip"),
    }
)


def media_document_headers(content_type):
    """Return the extra headers for an uploaded file served as ``content_type``.

    SVG gets the sandbox policy but still displays. HTML and every XML type
    also get ``Content-Disposition: attachment`` so they download instead.
    """
    media_type = (content_type or "").split(";", 1)[0].strip().lower()
    if media_type == "image/svg+xml":
        return {"Content-Security-Policy": MEDIA_DOCUMENT_CSP}
    if media_type in _HTML_AND_XML_TYPES or media_type.endswith("+xml"):
        return {
            "Content-Security-Policy": MEDIA_DOCUMENT_CSP,
            "Content-Disposition": "attachment",
        }
    return {}


# Component signing keys were once kept in this folder of MEDIA_ROOT; never serve it.
_NEVER_SERVED_FOLDERS = frozenset({"component_signing"})


def serve_media(request, path, document_root=None, show_indexes=False):
    """Serve an uploaded file (development only) with the media headers, as nginx does."""
    first = posixpath.normpath(path.replace("\\", "/")).lstrip("/").split("/", 1)[0]
    if first.lower() in _NEVER_SERVED_FOLDERS:
        raise Http404("Not found")
    response = serve(request, path, document_root=document_root, show_indexes=show_indexes)
    response["X-Content-Type-Options"] = "nosniff"
    headers = media_document_headers(response.get("Content-Type"))
    extension = posixpath.splitext(path)[1].lower().lstrip(".")
    if not headers and extension not in INLINE_EXTENSIONS:
        response["Content-Type"] = "application/octet-stream"
        headers = {
            "Content-Security-Policy": MEDIA_DOCUMENT_CSP,
            "Content-Disposition": "attachment",
        }
    for header, value in headers.items():
        response[header] = value
    return response
