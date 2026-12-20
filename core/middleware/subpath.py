"""
Subpath Middleware

Handles URL subpath configurations when Spwig runs under a path prefix
like /shop/ on an existing domain.

This middleware:
1. Sets SCRIPT_NAME on the request from the SUBPATH setting
2. Adds the prefix to redirect Locations that lack it

Configuration:
    Set SUBPATH in environment (e.g., SUBPATH=/shop). The installer writes it
    for subpath installs, and Django's FORCE_SCRIPT_NAME follows it.

The X-Script-Name request header is not read. Any client can send it, the
bundled nginx passes it on, and the prefix it set reached reverse() (through
MarketMiddleware) and every redirect Location — so one request could put
attacker-chosen paths into links and redirects that a cache then served to
everyone. The bundled subpath nginx configs still send it; it is harmless.

Example nginx config:
    location /shop/ {
        proxy_pass http://spwig:8080/;
    }
"""

from django.conf import settings
from django.utils.deprecation import MiddlewareMixin


def _is_under_prefix(path, prefix):
    """Return True if ``path`` lies at or under ``prefix`` on a segment boundary.

    A bare ``startswith`` treats ``/shopping`` as being under ``/shop``; this
    guard only matches when ``path`` equals ``prefix`` or the character that
    follows the prefix is a real boundary: ``/`` (next segment), or ``?``/``#``
    (start of the query string or fragment on a redirect Location).
    """
    return path == prefix or (
        path.startswith(prefix) and path[len(prefix) : len(prefix) + 1] in ("/", "?", "#")
    )


class SubpathMiddleware(MiddlewareMixin):
    """
    Middleware to handle running Django under a URL subpath.

    When Spwig is deployed at example.com/shop/, this middleware ensures:
    - URLs are generated with the /shop prefix
    - Incoming requests are properly routed
    - Static/media URLs include the prefix

    Priority: Should be one of the first middleware in the chain.
    """

    def process_request(self, request):
        """
        Process incoming request to set SCRIPT_NAME from the SUBPATH setting.
        """
        # Only the configured subpath counts; the X-Script-Name header is ignored
        # (see the module docstring).
        script_name = get_subpath()

        if script_name:
            # Set SCRIPT_NAME for Django's URL generation
            request.META["SCRIPT_NAME"] = script_name

            # Adjust PATH_INFO if it starts with the script name
            # This handles cases where the proxy didn't strip the prefix
            path_info = request.META.get("PATH_INFO", "/")
            if path_info.startswith(script_name):
                request.META["PATH_INFO"] = path_info[len(script_name) :] or "/"

            # Store for templates
            request.script_name = script_name
        else:
            request.script_name = ""

        return None

    def process_response(self, request, response):
        """
        Ensure Location headers in redirects include the script name.
        """
        # Django should handle this automatically via SCRIPT_NAME,
        # but we double-check for edge cases
        if response.status_code in (301, 302, 303, 307, 308):
            location = response.get("Location", "")
            script_name = getattr(request, "script_name", "")

            # If location is absolute path without script name, add it
            if (
                script_name
                and location.startswith("/")
                and not _is_under_prefix(location, script_name)
            ):
                # Don't modify if it's a full URL
                if not location.startswith(("http://", "https://")):
                    response["Location"] = script_name + location

        return response


def get_subpath():
    """
    Utility function to get the current subpath setting.

    Returns:
        str: The subpath prefix (e.g., '/shop') or empty string if none
        (also for SUBPATH="/", which would otherwise prefix redirects with "/"
        and turn them into protocol-relative //host URLs).
    """
    subpath = (getattr(settings, "FORCE_SCRIPT_NAME", "") or "").strip("/")
    return "/" + subpath if subpath else ""


def build_absolute_uri(request, path):
    """
    Build an absolute URI that includes the subpath.

    Args:
        request: The Django request object
        path: The path to build URI for (e.g., '/products/')

    Returns:
        str: Full URI with subpath (e.g., 'https://example.com/shop/products/')
    """
    script_name = getattr(request, "script_name", "")

    # Build the full path
    full_path = script_name + path if script_name and not path.startswith(script_name) else path

    # Get scheme and host
    scheme = request.scheme
    host = request.get_host()

    return f"{scheme}://{host}{full_path}"
