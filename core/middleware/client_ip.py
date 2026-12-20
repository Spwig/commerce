"""
Client IP middleware: make REMOTE_ADDR the visitor's address, the one they cannot choose.

nginx runs in its own container, so without this every visitor has nginx's
address, and per-IP limits (admin sign-in: 5 a minute) are one limit shared by
everyone. How the address is worked out, and why only these headers are
believed, is in core/client_ip.py; everything else reads it with
``core.client_ip.client_ip(request)``.

The address comes from X-Real-IP, not X-Forwarded-For. Every nginx config Spwig
ships *overwrites* X-Real-IP with the address it saw, so a visitor cannot choose
it. X-Forwarded-For is *appended* to, and when Docker relays a visitor from its
own gateway address (IPv6 visitors on an IPv4-only network, Docker Desktop,
rootless Docker) the entry left of the gateway is whatever the visitor sent.
"""

import logging

from django.conf import settings

from core.client_ip import (
    EDGE_ADDR_META_KEY,
    in_networks,
    parse_ip,
    parse_networks,
    resolve_visitor_ip,
)

logger = logging.getLogger(__name__)


class ClientIPMiddleware:
    """
    Set REMOTE_ADDR to the visitor's address, from headers only trusted senders write.

    X-Real-IP is believed from ``settings.TRUSTED_PROXY_NETWORKS``; CF-Connecting-IP only when
    ``settings.BEHIND_CLOUDFLARE`` is on and the address so far is in
    ``settings.CLOUDFLARE_NETWORKS``. Requests without a usable header (health checks, calls
    between containers) keep the address they came from. Must run before anything that reads
    REMOTE_ADDR.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self.trusted = parse_networks(settings.TRUSTED_PROXY_NETWORKS, "TRUSTED_PROXY_NETWORKS")
        cloudflare = parse_networks(settings.CLOUDFLARE_NETWORKS, "CLOUDFLARE_NETWORKS")
        self.cloudflare = cloudflare if settings.BEHIND_CLOUDFLARE else []
        # Kept even when Cloudflare is not believed, to tell the owner when it should be.
        self.cloudflare_ranges = cloudflare
        self.warned = set()

    def __call__(self, request):
        meta = request.META
        visitor, edge = resolve_visitor_ip(meta, self.trusted, self.cloudflare)
        if visitor is not None:
            self._check_setup(meta, visitor)
            meta["REMOTE_ADDR"] = str(visitor)
        meta.pop(EDGE_ADDR_META_KEY, None)
        if edge is not None:
            meta[EDGE_ADDR_META_KEY] = str(edge)
        return self.get_response(request)

    def _check_setup(self, meta, visitor):
        """Log once when the settings look wrong for how requests arrive."""
        if not self.cloudflare and in_networks(visitor, self.cloudflare_ranges):
            self._warn_once(
                "cloudflare",
                "Requests reach this store through Cloudflare (%s), so visitors share its "
                "addresses and their rate limits. Set SPWIG_BEHIND_CLOUDFLARE=true to count each "
                "visitor on their own.",
                visitor,
            )
        peer = parse_ip(meta.get("REMOTE_ADDR"))
        if (
            meta.get("HTTP_X_REAL_IP")
            and peer is not None
            and peer.is_private
            and not peer.is_loopback
            and not in_networks(peer, self.trusted)
        ):
            self._warn_once(
                "proxy",
                "Ignored X-Real-IP from %s, which is not in SPWIG_TRUSTED_PROXY_NETWORKS. If it "
                "is your proxy, add its network there, or every visitor shares its address.",
                peer,
            )

    def _warn_once(self, key, message, *args):
        if key not in self.warned:
            self.warned.add(key)
            logger.warning(message, *args)
