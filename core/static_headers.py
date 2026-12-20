"""Response headers for static files (STATIC_URL), served by WhiteNoise.

Static files include component files (themes, utilities, provider assets) that are
installed while the store runs. WhiteNoise answers before the CSP middleware, so
without this a static file that a browser opens as a document (HTML, XML, SVG)
would run with the full rights of the store's domain and no policy at all.

Spwig itself ships no static HTML or XML; SVGs are shown as images, which this
policy does not affect.
"""

import posixpath

# The same policy as uploaded documents get (core.media_serving.MEDIA_DOCUMENT_CSP).
# Kept as a literal: Django settings import this module.
STATIC_DOCUMENT_CSP = "sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:"

# Used when a file has no Content-Type (WhiteNoise sets one for every file it knows).
STATIC_DOCUMENT_EXTENSIONS = frozenset(
    {
        ".html",
        ".htm",
        ".xhtml",
        ".xht",
        ".shtml",
        ".xml",
        ".xsl",
        ".xslt",
        ".svg",
        ".svgz",
        ".rss",
        ".atom",
        ".kml",
        ".xspf",
        ".rdf",
        ".mathml",
    }
)


def is_static_document(content_type, url) -> bool:
    """True if a browser could open this static file as a document that runs script.

    Any HTML or XML type counts (text/html, application/xhtml+xml, image/svg+xml,
    application/rss+xml, application/atom+xml, ...); a browser runs XHTML script in
    several of them. The file extension is the fallback.
    """
    media_type = (content_type or "").split(";", 1)[0].strip().lower()
    if "html" in media_type or "xml" in media_type:
        return True
    return posixpath.splitext(url.lower())[1] in STATIC_DOCUMENT_EXTENSIONS


def add_static_document_headers(headers, path, url):
    """Add nosniff to every static file, and a sandbox CSP to every document type.

    Used as WHITENOISE_ADD_HEADERS_FUNCTION (called once per file at start-up, after
    WhiteNoise has set the Content-Type).
    """
    headers["X-Content-Type-Options"] = "nosniff"
    if is_static_document(headers.get("Content-Type"), url):
        headers["Content-Security-Policy"] = STATIC_DOCUMENT_CSP
