"""
The visitor's IP address: the one address a visitor cannot choose.

Read it with ``client_ip(request)``. Rate limits, lockouts, IP allowlists, audit logs, GeoIP
and the AI-shopping limiter all use this one address, so that what one of them counts is what
the others see.

``ClientIPMiddleware`` (core/middleware/client_ip.py) works the address out once, before
anything else reads it, and stores it in REMOTE_ADDR:

1. It starts from the address the request came from.
2. If that is a trusted proxy (``settings.TRUSTED_PROXY_NETWORKS``: the nginx or Caddy Spwig
   ships, on loopback or the Docker network), it takes the address in the proxy's X-Real-IP
   header instead. Every proxy config Spwig ships overwrites X-Real-IP with the address the
   proxy saw.
3. If the store sits behind Cloudflare (``settings.BEHIND_CLOUDFLARE``) and that address is one
   of Cloudflare's (``settings.CLOUDFLARE_NETWORKS``), it takes the CF-Connecting-IP header,
   which Cloudflare overwrites with the address of its own visitor.

Never read X-Forwarded-For, CF-Connecting-IP, True-Client-IP, X-Client-IP, X-Real-IP or
Forwarded anywhere else. Whoever sends a request writes them, so a made-up value would buy a
fresh rate-limit allowance, a way past an IP allowlist, or a false line in an audit log.

Cloudflare is believed only when the store says it is behind Cloudflare. Any Cloudflare
customer can send requests from Cloudflare's addresses, with a CF-Connecting-IP of their
choosing (a Worker's request to a server outside Cloudflare), so a store that is not behind
Cloudflare must not believe the header from those addresses either.
"""

import ipaddress
import logging

logger = logging.getLogger(__name__)

# Cloudflare's published address ranges, from https://www.cloudflare.com/ips-v4 and
# https://www.cloudflare.com/ips-v6 (the same list is at https://api.cloudflare.com/client/v4/ips).
# Last checked 2026-12-11. They change rarely; to refresh, replace this list with those two files.
# A store can override it without a new release with SPWIG_CLOUDFLARE_NETWORKS.
CLOUDFLARE_IP_RANGES = (
    "173.245.48.0/20",
    "103.21.244.0/22",
    "103.22.200.0/22",
    "103.31.4.0/22",
    "141.101.64.0/18",
    "108.162.192.0/18",
    "190.93.240.0/20",
    "188.114.96.0/20",
    "197.234.240.0/22",
    "198.41.128.0/17",
    "162.158.0.0/15",
    "104.16.0.0/13",
    "104.24.0.0/14",
    "172.64.0.0/13",
    "131.0.72.0/22",
    "2400:cb00::/32",
    "2606:4700::/32",
    "2803:f800::/32",
    "2405:b500::/32",
    "2405:8100::/32",
    "2a06:98c0::/29",
    "2c0f:f248::/32",
)

# Where the store's proxy connects from, by default: loopback, and the address pools Docker gives
# its networks unless told otherwise (172.17.0.0/16 to 172.31.0.0/16, then 192.168.0.0/20 and
# up). The bundled nginx reaches the store over such a network, and a proxy on the server itself
# through a published port arrives from that network's gateway. 10.0.0.0/8 and fc00::/7 stay
# trusted too: Docker address pools, swarm and cluster overlays often use them, and leaving them
# out would put every visitor of such a store behind one address and one rate limit. The store's
# own port is bound to loopback, so only a proxy on these private networks can reach it. A store
# whose proxy is elsewhere sets SPWIG_TRUSTED_PROXY_NETWORKS.
DEFAULT_TRUSTED_PROXY_NETWORKS = (
    "127.0.0.0/8",
    "::1/128",
    "10.0.0.0/8",
    "172.16.0.0/12",
    "192.168.0.0/16",
    "fc00::/7",
)

# Where the middleware keeps the Cloudflare address a request came through, for code that checks
# headers only Cloudflare sets (CF-IPCountry). Not an HTTP_ key, so no request can set it.
EDGE_ADDR_META_KEY = "spwig.edge_addr"


def parse_ip(value):
    """Return ``value`` as an IP address (IPv4-mapped IPv6 as IPv4), or None if it is not one."""
    try:
        ip = ipaddress.ip_address((value or "").strip())
    except ValueError:
        return None
    if getattr(ip, "scope_id", None):  # "fe80::1%eth0": not an address anyone else can use
        return None
    return getattr(ip, "ipv4_mapped", None) or ip


def parse_networks(values, setting_name="networks"):
    """Return the networks in ``values`` (addresses or CIDR ranges), skipping ones that aren't."""
    networks = []
    for value in values or ():
        try:
            networks.append(ipaddress.ip_network(str(value).strip(), strict=False))
        except ValueError:
            logger.warning("Ignoring %r in %s: not an address or network", value, setting_name)
    return networks


def in_networks(ip, networks):
    """Whether ``ip`` (an address object) is in one of ``networks``."""
    return ip is not None and any(ip.version == n.version and ip in n for n in networks)


def resolve_visitor_ip(meta, trusted_proxies, cloudflare):
    """
    Work out the visitor's address from a request's META. Returns ``(visitor, edge)``.

    ``trusted_proxies`` are the networks whose X-Real-IP is believed; ``cloudflare`` the networks
    whose CF-Connecting-IP is believed (empty unless the store is behind Cloudflare). ``visitor``
    is None when the request came from no address (a Unix socket); ``edge`` is the Cloudflare
    address the request came through, or None.
    """
    visitor = parse_ip(meta.get("REMOTE_ADDR"))
    if in_networks(visitor, trusted_proxies):
        real_ip = parse_ip(meta.get("HTTP_X_REAL_IP"))
        if real_ip is not None:
            visitor = real_ip
    if in_networks(visitor, cloudflare):
        connecting_ip = parse_ip(meta.get("HTTP_CF_CONNECTING_IP"))
        if connecting_ip is not None:
            return connecting_ip, visitor
    return visitor, None


def client_ip(request):
    """Return the visitor's IP address as a string, or None when the request has none."""
    if request is None:
        return None
    ip = parse_ip((getattr(request, "META", None) or {}).get("REMOTE_ADDR"))
    return str(ip) if ip is not None else None


def cloudflare_edge_ip(request):
    """Return the Cloudflare address a request came through, when the store is behind Cloudflare."""
    if request is None:
        return None
    ip = parse_ip((getattr(request, "META", None) or {}).get(EDGE_ADDR_META_KEY))
    return str(ip) if ip is not None else None
