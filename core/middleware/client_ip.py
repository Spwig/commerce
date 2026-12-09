"""
Client IP middleware: make REMOTE_ADDR the visitor's address behind nginx.

nginx runs in its own container, so without this every visitor has nginx's
address, and per-IP limits (admin sign-in: 5 a minute) are one limit shared by
everyone.

The address comes from X-Real-IP, not X-Forwarded-For. Every nginx config Spwig
ships *overwrites* X-Real-IP with the address it saw, so a visitor cannot choose
it. X-Forwarded-For is *appended* to, and when Docker relays a visitor from its
own gateway address (IPv6 visitors on an IPv4-only network, Docker Desktop,
rootless Docker) the entry left of the gateway is whatever the visitor sent.
"""

import ipaddress

from django.conf import settings


def _parse_ip(value):
    """Return ``value`` as an IP address (IPv4-mapped IPv6 as IPv4), or None."""
    try:
        ip = ipaddress.ip_address((value or "").strip())
    except ValueError:
        return None
    return getattr(ip, "ipv4_mapped", None) or ip


class ClientIPMiddleware:
    """
    Use nginx's X-Real-IP as REMOTE_ADDR for requests arriving from a trusted proxy.

    Trusted proxies are ``settings.TRUSTED_PROXY_NETWORKS``. Requests from any
    other address, and requests without a valid X-Real-IP (health checks, calls
    between containers), keep the address they arrived from. Must run before
    anything that reads REMOTE_ADDR.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self.trusted = [ipaddress.ip_network(n) for n in settings.TRUSTED_PROXY_NETWORKS]

    def __call__(self, request):
        client = _parse_ip(request.META.get("HTTP_X_REAL_IP"))
        if client is not None and self._is_trusted(_parse_ip(request.META.get("REMOTE_ADDR"))):
            request.META["REMOTE_ADDR"] = str(client)
        return self.get_response(request)

    def _is_trusted(self, peer):
        return peer is not None and any(peer in network for network in self.trusted)
