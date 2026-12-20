"""Which pages may open the store's WebSockets.

A socket is accepted only from a page on one of the store's own hosts: those in
ALLOWED_HOSTS, and the domain the merchant has set up. The domain is looked up as
``DynamicAllowedHostsMiddleware`` looks it up (the shared cache, then the database),
so every server process accepts a newly set-up domain at once. The middleware adds it
to ALLOWED_HOSTS only in a process that has served a page on it, and the server runs
several.
"""

from urllib.parse import urlparse

from channels.db import database_sync_to_async
from channels.security.websocket import OriginValidator, WebsocketDenier
from django.conf import settings

DEBUG_HOSTS = ["localhost", "127.0.0.1", "[::1]"]


def _origin(scope):
    """The Origin header of a socket's handshake, parsed, or None."""
    for name, value in scope.get("headers", []):
        if name == b"origin":
            try:
                return urlparse(value.decode("latin1"))
            except UnicodeDecodeError:
                return None
    return None


def _configured_domain():
    """The domain the merchant has set up, or "" (as the host middleware reads it)."""
    from domain_ssl.services.domain_service import get_current_domain

    try:
        return get_current_domain() or ""
    except Exception:
        return ""


def _matches(parsed_origin, hosts):
    return OriginValidator(None, hosts).valid_origin(parsed_origin)


async def origin_is_the_stores(parsed_origin):
    """Whether a socket's Origin is a page on one of the store's own hosts."""
    hosts = settings.ALLOWED_HOSTS or (DEBUG_HOSTS if settings.DEBUG else [])
    if _matches(parsed_origin, hosts):
        return True
    if parsed_origin is None:
        return False
    domain = await database_sync_to_async(_configured_domain)()
    return bool(domain) and _matches(parsed_origin, [domain])


class StoreOriginValidator:
    """Let a socket through only from a page on one of the store's own hosts.

    Like Channels' ``AllowedHostsOriginValidator``, and also accepting the domain the
    merchant has set up, whichever server process the socket reaches.
    """

    def __init__(self, application):
        self.application = application

    async def __call__(self, scope, receive, send):
        if scope["type"] != "websocket":
            raise ValueError("StoreOriginValidator only checks WebSocket connections")
        if await origin_is_the_stores(_origin(scope)):
            return await self.application(scope, receive, send)
        return await WebsocketDenier()(scope, receive, send)
