"""Request checks shared by the page builder's API views."""

from functools import wraps

from django.http import JsonResponse
from django.utils.translation import gettext_lazy as _

JSON_BODY_METHODS = ("POST", "PUT", "PATCH")


def _sends_nothing(request):
    """True when the request has no body and declares no Content-Type.

    Reads Content-Length rather than ``request.body``: after the CSRF check has
    parsed a multipart POST, the body can no longer be read.
    """
    if request.content_type:
        return False
    try:
        return int(request.META.get("CONTENT_LENGTH") or 0) == 0
    except ValueError:
        return False


def require_json_body(view_func=None, *, optional=False):
    """Refuse a write whose body is not sent as JSON, with 415.

    A browser posts form and ``text/plain`` bodies to another site without asking
    first, but not ``application/json``; insisting on JSON keeps a plain
    cross-site form or beacon away from these endpoints even before the CSRF
    check. ``optional=True`` also lets through a write that sends nothing at all:
    no body and no Content-Type. An empty form post is still refused.
    """

    def decorator(func):
        @wraps(func)
        def wrapped_view(request, *args, **kwargs):
            if (
                request.method in JSON_BODY_METHODS
                and request.content_type != "application/json"
                and not (optional and _sends_nothing(request))
            ):
                return JsonResponse(
                    {"error": _("Send the request body as JSON (Content-Type: application/json).")},
                    status=415,
                )
            return func(request, *args, **kwargs)

        return wrapped_view

    return decorator(view_func) if view_func is not None else decorator
