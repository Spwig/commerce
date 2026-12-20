"""
Outbound HTTP to URLs that come from merchants, staff, customers or remote data.

The store makes requests to many addresses it did not choose itself: webhook
targets, migration sources and the image URLs they return, an agent's key
directory, a form's webhook, a licence server. Each of these could be pointed at
the store's own network (loopback, private ranges, carrier-grade NAT, a cloud
metadata address such as 169.254.169.254) to make the store read or poke
internal services on someone's behalf (server-side request forgery).

Everything here guards those requests the same way:

- Only http and https URLs, with a host and a valid port.
- The host is resolved and EVERY address it resolves to must be public; a host
  that resolves to one public and one internal address is refused outright.
- The connection is made to the address that was checked. The URL is rewritten
  to that address while the Host header, TLS SNI and certificate check stay on
  the original hostname, so a DNS answer that changes between the check and the
  connection (DNS rebinding) cannot send the request elsewhere.
- Redirects are not followed unless asked for, and then every hop is checked
  and pinned again, up to a small limit.
- Response bodies are capped whenever they are read through ``requests``.

Fixed addresses the store chooses itself (the update server, payment
providers' API hosts) do not need this module.
"""

from __future__ import annotations

import ipaddress
import socket
import time
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit, urlunsplit

import requests
from requests.adapters import HTTPAdapter
from urllib3.exceptions import ConnectTimeoutError, NewConnectionError

DEFAULT_SCHEMES = ("http", "https")
DEFAULT_MAX_BYTES = 10 * 1024 * 1024
DEFAULT_MAX_REDIRECTS = 5
# Seconds one fetch_public_url() call may take in all, connecting, failing
# over and reading included (each socket operation also has its own timeout).
DEFAULT_TOTAL_TIMEOUT = 120
# Addresses of one host tried before giving up.
_MAX_ADDRESSES_TRIED = 4

# IPv6 ranges that carry an IPv4 address inside them in a form that cannot
# be judged reliably, so an internal IPv4 target could be smuggled past a check
# that only looks at the IPv6 address. They are refused in every mode.
# (IPv4-mapped ::ffff:a.b.c.d and NAT64 64:ff9b::a.b.c.d are judged by the
# IPv4 address inside instead.)
_EMBEDDED_IPV4_NETWORKS = (
    ipaddress.ip_network("::/96"),  # IPv4-compatible (deprecated)
    ipaddress.ip_network("64:ff9b:1::/48"),  # NAT64 local use (RFC 8215)
    ipaddress.ip_network("2002::/16"),  # 6to4 (RFC 3056)
    ipaddress.ip_network("2001::/32"),  # Teredo
)
_NAT64_WELL_KNOWN = ipaddress.ip_network("64:ff9b::/96")  # RFC 6052

# Never a legitimate target, whether or not private targets are allowed:
# link-local, and the cloud providers' metadata and platform endpoints.
_ALWAYS_REFUSED_NETWORKS = (
    ipaddress.ip_network("169.254.0.0/16"),  # link-local, incl. 169.254.169.254 metadata
    ipaddress.ip_network("fe80::/10"),  # IPv6 link-local
    ipaddress.ip_network("fd00:ec2::/32"),  # AWS metadata over IPv6
    ipaddress.ip_network("100.100.100.200/32"),  # Alibaba Cloud metadata
    ipaddress.ip_network("168.63.129.16/32"),  # Azure platform endpoint
    ipaddress.ip_network("192.0.0.192/32"),  # Oracle Cloud metadata
    ipaddress.ip_network("::ffff:0:0:0/96"),  # IPv4-translated (RFC 2765)
)

# Adapters kept per session before the oldest are dropped (one per host/address).
_MAX_PINNED_ADAPTERS = 32


class OutboundURLRefused(requests.exceptions.RequestException, ValueError):
    """An outbound request was refused: bad URL, non-public address or oversized response."""


class OutboundAddressNotAllowed(OutboundURLRefused):
    """The host of an outbound URL resolves to an address that is not allowed."""


class OutboundCrossHostRedirect(OutboundURLRefused):
    """A redirect was not followed: it left the host, scheme or port of a request carrying credentials."""


class OutboundHostUnresolvable(OutboundURLRefused):
    """The host of an outbound URL did not resolve, which may be temporary."""


class OutboundResponseTooSlow(OutboundURLRefused):
    """An outbound request took longer in all than the caller allows."""


class OutboundResponseTooLarge(OutboundURLRefused):
    """An outbound response body was larger than the caller allows."""


@dataclass(frozen=True)
class OutboundTarget:
    """A checked outbound URL: its scheme, hostname, port and the checked addresses to connect to, in order."""

    scheme: str
    hostname: str
    port: int
    address: str
    addresses: tuple[str, ...] = ()


def _as_address(ip):
    """Parse ``ip`` into an address object, or return None if it is not one."""
    if isinstance(ip, ipaddress.IPv4Address | ipaddress.IPv6Address):
        return ip
    try:
        return ipaddress.ip_address(str(ip))
    except ValueError:
        return None


def _inner_ipv4(addr):
    """The IPv4 address inside an IPv4-mapped or NAT64 (64:ff9b::/96) IPv6 address, else None."""
    if addr.version != 6:
        return None
    if addr.ipv4_mapped is not None:
        return addr.ipv4_mapped
    if addr in _NAT64_WELL_KNOWN:
        return ipaddress.IPv4Address(int(addr) & 0xFFFFFFFF)
    return None


def _is_never_allowed(addr) -> bool:
    """True for an address refused in every mode: metadata, link-local, opaque IPv4 embeddings."""
    if any(addr in network for network in _ALWAYS_REFUSED_NETWORKS):
        return True
    return addr.version == 6 and any(addr in network for network in _EMBEDDED_IPV4_NETWORKS)


def is_public_address(ip) -> bool:
    """True only for a globally routable unicast address that does not wrap an internal one."""
    addr = _as_address(ip)
    if addr is None:
        return False
    inner = _inner_ipv4(addr)
    if inner is not None:
        return is_public_address(inner)
    if _is_never_allowed(addr):
        return False
    return addr.is_global and not addr.is_multicast


def _is_allowed_private_address(ip) -> bool:
    """True for an address an opted-in private-network fetch may use (never link-local or metadata)."""
    addr = _as_address(ip)
    if addr is None:
        return False
    addr = _inner_ipv4(addr) or addr
    # Loopback is allowed explicitly, and first: ::1 sits in ::/96 and ::/8,
    # which would otherwise refuse IPv6 loopback, and with it any localhost
    # that resolves to both ::1 and 127.0.0.1.
    if addr.is_loopback:
        return True
    if _is_never_allowed(addr):
        return False
    # Unspecified, multicast and reserved addresses are not hosts.
    return not (addr.is_link_local or addr.is_multicast or addr.is_unspecified or addr.is_reserved)


def _unusable_host_message(host: str) -> str:
    """The one message for a host that does not resolve or resolves to an address that is not allowed."""
    # The same words for both, so the message cannot be used to learn which
    # internal names exist.
    return f"The host {host!r} cannot be used: it does not resolve to an address this store may connect to."


def resolve_public_address(host: str, *, allow_private: bool = False) -> str:
    """Resolve ``host`` and return the address to connect to, refusing it unless every address is public."""
    return resolve_public_addresses(host, allow_private=allow_private)[0]


def resolve_public_addresses(host: str, *, allow_private: bool = False) -> list[str]:
    """Resolve ``host`` and return all its addresses in preferred order, refusing it unless every one is public."""
    host = (host or "").strip().strip("[]")
    if not host:
        raise OutboundURLRefused("The URL has no host.")
    try:
        infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError, ValueError) as exc:
        raise OutboundHostUnresolvable(_unusable_host_message(host)) from exc

    addresses = []
    for info in infos:
        address = info[4][0]
        if address not in addresses:
            addresses.append(address)
    if not addresses:
        raise OutboundHostUnresolvable(_unusable_host_message(host))

    allowed = _is_allowed_private_address if allow_private else is_public_address
    # Refuse the whole host if ANY address is not allowed: a host that resolves
    # to both a public and an internal address is a classic way round the check.
    if not all(allowed(address) for address in addresses):
        raise OutboundAddressNotAllowed(_unusable_host_message(host))
    # In the resolver's own order, the system's preference.
    return addresses


def _check_url_shape(url, schemes):
    """Refuse a URL whose scheme is not allowed or that has no host or a bad port; no DNS lookup."""
    try:
        parts = urlsplit(url or "")
        port = parts.port
    except (ValueError, TypeError) as exc:
        raise OutboundURLRefused("The URL is not valid.") from exc
    if parts.scheme.lower() not in schemes:
        allowed = " or ".join(schemes)
        raise OutboundURLRefused(f"The URL must use {allowed}.")
    if not parts.hostname:
        raise OutboundURLRefused("The URL has no host.")
    if port == 0:
        raise OutboundURLRefused("The URL has an invalid port.")
    return parts, port


def check_outbound_url(
    url: str, *, allow_private: bool = False, schemes=DEFAULT_SCHEMES
) -> OutboundTarget:
    """Check an outbound URL's scheme, host and port and resolve it to the one address to connect to."""
    parts, port = _check_url_shape(url, schemes)
    scheme = parts.scheme.lower()
    addresses = resolve_public_addresses(parts.hostname, allow_private=allow_private)
    return OutboundTarget(
        scheme=scheme,
        hostname=parts.hostname,
        port=port or (443 if scheme == "https" else 80),
        address=addresses[0],
        addresses=tuple(addresses),
    )


def _effective_port(parts):
    """The port a parsed URL connects to (its scheme's default when none is given), or None if invalid."""
    try:
        return parts.port or {"http": 80, "https": 443}.get(parts.scheme.lower())
    except ValueError:
        return None


def _cap_response_body(
    response, max_bytes: int | None, *, streamed: bool = False, deadline: float | None = None
) -> None:
    """Make every read of ``response``'s body through requests stop past ``max_bytes`` or ``deadline``."""
    # A streamed body may only ever be read in part (a webhook keeps the start
    # of its reply), so only an unstreamed one is refused by its declared size.
    declared = response.headers.get("Content-Length", "")
    if max_bytes is not None and not streamed and declared.isdigit() and int(declared) > max_bytes:
        response.close()
        raise OutboundResponseTooLarge(f"The response is larger than {max_bytes} bytes.")

    read_body = response.iter_content

    def capped_iter_content(chunk_size=1, decode_unicode=False):
        total = 0
        for chunk in read_body(chunk_size, decode_unicode):
            total += len(chunk)
            if max_bytes is not None and total > max_bytes:
                response.close()
                raise OutboundResponseTooLarge(f"The response is larger than {max_bytes} bytes.")
            if deadline is not None and time.monotonic() > deadline:
                response.close()
                raise OutboundResponseTooSlow("The response took too long to arrive.")
            yield chunk

    # .content, .text, .json() and .iter_lines() all read through iter_content.
    response.iter_content = capped_iter_content


def _failed_to_connect(exc: requests.exceptions.ConnectionError) -> bool:
    """Whether a requests connection error happened before any of the request was sent."""
    if isinstance(exc, requests.exceptions.ConnectTimeout):
        return True
    reason = getattr(exc.args[0], "reason", None) if exc.args else None
    # NewConnectionError (refused, unreachable) is a ConnectTimeoutError too.
    return isinstance(reason, ConnectTimeoutError | NewConnectionError)


class PinnedAddressAdapter(HTTPAdapter):
    """Send a host's requests to its checked addresses while Host, SNI and certificate checks use the hostname."""

    def __init__(
        self,
        hostname: str,
        address,
        is_https: bool = True,
        *,
        max_bytes: int | None = None,
        **kwargs,
    ):
        self._hostname = hostname
        # One checked address, or several in the order to try them.
        self._addresses = (address,) if isinstance(address, str) else tuple(address)
        # Set by PublicURLSession per request: when the whole request must end.
        self.deadline = None
        self._is_https = is_https
        self._max_bytes = max_bytes
        super().__init__(**kwargs)

    def _tls_on_hostname(self, pool_kwargs: dict) -> None:
        """Keep TLS SNI and certificate verification on the hostname, not the pinned address."""
        # HTTPS-only pool arguments: a plain-HTTP pool raises TypeError on them.
        if self._is_https:
            pool_kwargs["server_hostname"] = self._hostname
            pool_kwargs["assert_hostname"] = self._hostname

    def init_poolmanager(self, connections, maxsize, block=False, **pool_kwargs):
        self._tls_on_hostname(pool_kwargs)
        super().init_poolmanager(connections, maxsize, block=block, **pool_kwargs)

    def proxy_manager_for(self, proxy, **proxy_kwargs):
        # A proxy manager keeps its own pools, which do not inherit the direct
        # pool manager's arguments; without this, TLS through an
        # environment-configured proxy would check the certificate against the IP.
        manager = super().proxy_manager_for(proxy, **proxy_kwargs)
        self._tls_on_hostname(manager.connection_pool_kw)
        return manager

    def send(self, request, **kwargs):
        # A host with several checked addresses (several A/AAAA records) is
        # tried address by address, as a browser would, without looking the
        # name up again. Only a failure to connect moves on: nothing of the
        # request has been sent then, so it cannot be delivered twice.
        # At most _MAX_ADDRESSES_TRIED addresses, and none started after the
        # request's deadline.
        last_error = None
        for address in self._addresses[:_MAX_ADDRESSES_TRIED]:
            if last_error is not None and self.deadline and time.monotonic() > self.deadline:
                break
            try:
                return self._send_to(address, request, **kwargs)
            except requests.exceptions.ConnectionError as exc:
                if not _failed_to_connect(exc):
                    raise
                last_error = exc
        raise last_error

    def _send_to(self, pinned: str, request, **kwargs):
        """Send ``request`` to the one checked address ``pinned``."""
        original_url = request.url
        original_host = request.headers.get("Host")
        parts = urlsplit(original_url)
        address = f"[{pinned}]" if ":" in pinned else pinned
        netloc = f"{address}:{parts.port}" if parts.port else address
        # Rebuilt from the parsed parts only: whatever else was in the netloc
        # (credentials have already become an Authorization header) is dropped,
        # so the connection can only go to the checked address.
        request.url = urlunsplit((parts.scheme, netloc, parts.path, parts.query, ""))
        hostname = f"[{self._hostname}]" if ":" in self._hostname else self._hostname
        request.headers["Host"] = f"{hostname}:{parts.port}" if parts.port else hostname
        try:
            response = super().send(request, **kwargs)
        finally:
            request.url = original_url
            if original_host is None:
                request.headers.pop("Host", None)
            else:
                request.headers["Host"] = original_host
        # Callers, cookie handling and relative redirects all expect the real URL.
        response.url = original_url
        # The address actually connected to, for callers that treat a reply
        # from a non-public address differently (see is_public_address).
        response.pinned_address = pinned
        # A HEAD response has no body; its Content-Length describes the GET.
        if (self._max_bytes is not None or self.deadline) and request.method != "HEAD":
            _cap_response_body(
                response,
                self._max_bytes,
                streamed=bool(kwargs.get("stream")),
                deadline=self.deadline,
            )
        return response


class PublicURLSession(requests.Session):
    """A requests session whose every request, redirect hops included, goes only to a checked address."""

    def __init__(
        self,
        *,
        allow_private: bool = False,
        max_redirects: int = DEFAULT_MAX_REDIRECTS,
        max_bytes: int | None = DEFAULT_MAX_BYTES,
        schemes=DEFAULT_SCHEMES,
        pool_maxsize: int = 10,
        refusal_hint: str = "",
        same_host_redirects: bool = False,
        extra_redirect_hosts: tuple[str, ...] = (),
        total_timeout: float | None = None,
    ):
        super().__init__()
        self.total_timeout = total_timeout
        self._deadline = None
        self.allow_private = allow_private
        # max_redirects=0 means "never follow": request() switches following
        # off, and get_redirect_target() then reports no redirect at all.
        self.follow_redirects = max_redirects > 0
        self.max_redirects = max_redirects
        self._following = self.follow_redirects
        self.max_bytes = max_bytes
        self.schemes = tuple(schemes)
        self.refusal_hint = refusal_hint
        self.same_host_redirects = same_host_redirects
        self.extra_redirect_hosts = tuple(h.lower() for h in extra_redirect_hosts)
        self._pool_maxsize = pool_maxsize
        self._pinned: dict[tuple, PinnedAddressAdapter] = {}

    def request(self, method, url, *args, **kwargs):
        # Refuse a malformed or non-http(s) URL up front with the guard's own
        # error, before requests' URL preparation raises something else.
        _check_url_shape(url, self.schemes)
        if not self.follow_redirects:
            kwargs["allow_redirects"] = False
        self._following = kwargs.get("allow_redirects", True)
        self._deadline = time.monotonic() + self.total_timeout if self.total_timeout else None
        response = super().request(method, url, *args, **kwargs)
        refused = getattr(response, "refused_redirect_to", None)
        if refused and kwargs.get("allow_redirects", True):
            # The caller asked for redirects to be followed and one was not.
            response.close()
            raise OutboundCrossHostRedirect(
                f"The site redirected to {refused}, which is not followed because the "
                "request carries credentials: only the same host, scheme and port are. "
                "If that is the right address, enter it instead.",
                response=response,
            )
        return response

    def _redirect_host_allowed(self, here, there) -> bool:
        """Whether a credentialed redirect from URL parts ``here`` may go to URL parts ``there``."""
        here_host = (here.hostname or "").lower()
        there_host = (there.hostname or "").lower()
        here_channel = (here.scheme.lower(), _effective_port(here))
        there_channel = (there.scheme.lower(), _effective_port(there))
        # The credentials may not drop to plain HTTP or move to another port:
        # the same scheme and port, or the standard upgrade from http:80 to
        # https:443, and nothing else.
        same_channel = here_channel == there_channel or (
            here_channel == ("http", 80) and there_channel == ("https", 443)
        )
        if there_host == here_host:
            return same_channel
        # The same site with or without a leading "www.": a store entered as
        # example.com that lives at www.example.com.
        if there_host == f"www.{here_host}" or here_host == f"www.{there_host}":
            return same_channel
        for pattern in self.extra_redirect_hosts:
            if (pattern.startswith(".") and there_host.endswith(pattern)) or there_host == pattern:
                return there_channel[0] == "https"
        return False

    def get_redirect_target(self, resp):
        # With same_host_redirects, a redirect is followed only on the same
        # host (or its www twin) and the same scheme and port, bar the
        # http:80 -> https:443 upgrade, or over https to one of the
        # extra_redirect_hosts (a platform's canonical domain). requests only
        # strips the Authorization header on a host change, so other
        # credentials (an X-API-Key header, a token in the query string) would
        # otherwise go wherever it points, plain HTTP included. The 3xx is
        # kept as the response, and request() refuses it when the caller asked
        # for redirects to be followed.
        if not self._following:
            # Not following: requests would otherwise still prepare
            # response.next, reading the whole 3xx body to do so (unbounded
            # when there is no size cap) and, with a limit of 0, raising
            # TooManyRedirects and losing the real status code.
            return None
        target = super().get_redirect_target(resp)
        if target and self.same_host_redirects:
            here = urlsplit(resp.url)
            there = urlsplit(urljoin(resp.url, target))
            if not self._redirect_host_allowed(here, there):
                port = _effective_port(there)
                resp.refused_redirect_to = f"{there.scheme}://{there.hostname}:{port}"
                return None
        return target

    def get_adapter(self, url):
        # requests asks for an adapter once per request it sends, redirect hops
        # included, so checking here covers every connection the session makes.
        # Mounted adapters are deliberately ignored.
        try:
            target = check_outbound_url(url, allow_private=self.allow_private, schemes=self.schemes)
        except (OutboundAddressNotAllowed, OutboundHostUnresolvable) as exc:
            if not self.refusal_hint:
                raise
            # Tell staff what they can do about it (e.g. a setting to change).
            raise type(exc)(f"{exc} {self.refusal_hint}") from exc
        key = (target.scheme, target.hostname, target.addresses)
        adapter = self._pinned.get(key)
        if adapter is None:
            if len(self._pinned) >= _MAX_PINNED_ADAPTERS:
                self._close_pinned()
            adapter = PinnedAddressAdapter(
                target.hostname,
                target.addresses,
                is_https=target.scheme == "https",
                max_bytes=self.max_bytes,
                pool_maxsize=self._pool_maxsize,
            )
            self._pinned[key] = adapter
        adapter.deadline = self._deadline
        return adapter

    def _close_pinned(self) -> None:
        """Close and forget every pinned adapter this session has opened."""
        for adapter in self._pinned.values():
            adapter.close()
        self._pinned.clear()

    def close(self):
        self._close_pinned()
        super().close()


def fetch_public_url(
    method: str,
    url: str,
    *,
    timeout,
    max_bytes: int | None = DEFAULT_MAX_BYTES,
    max_redirects: int = 0,
    allow_private: bool = False,
    schemes=DEFAULT_SCHEMES,
    refusal_hint: str = "",
    same_host_redirects: bool = False,
    extra_redirect_hosts: tuple[str, ...] = (),
    total_timeout: float | None = DEFAULT_TOTAL_TIMEOUT,
    **kwargs,
) -> requests.Response:
    """Send one request to a URL that must resolve to public addresses, re-checking any redirect hop and capping the body."""
    # With no redirects allowed, a 3xx comes back as the response rather than
    # an error, as it would with allow_redirects=False on plain requests.
    kwargs.setdefault("allow_redirects", max_redirects > 0)
    with PublicURLSession(
        allow_private=allow_private,
        max_redirects=max_redirects,
        max_bytes=max_bytes,
        schemes=schemes,
        refusal_hint=refusal_hint,
        same_host_redirects=same_host_redirects,
        extra_redirect_hosts=extra_redirect_hosts,
        total_timeout=total_timeout,
    ) as session:
        return session.request(method, url, timeout=timeout, **kwargs)


def read_response_prefix(response, limit: int) -> bytes:
    """Read at most ``limit`` bytes of a streamed response body, then close it."""
    body = b""
    try:
        for chunk in response.iter_content(chunk_size=8192):
            body += chunk
            if len(body) >= limit:
                break
    except OutboundResponseTooLarge:
        pass
    finally:
        response.close()
    return body[:limit]


# A staff-configured identity provider (single sign-on).
IDENTITY_PROVIDER_TIMEOUT = 10
IDENTITY_PROVIDER_MAX_BYTES = 1024 * 1024


def _is_hosted_install() -> bool:
    """Whether Spwig hosts this store; if that cannot be told, it is treated as hosted (the stricter rule)."""
    from django.conf import settings

    if getattr(settings, "IS_HOSTED", False):
        return True
    try:
        from core.license import get_license_manager

        return get_license_manager().is_spwig_hosted()
    except Exception:
        return True


def check_identity_provider_url(url: str) -> None:
    """Refuse an SSO URL that is not https or whose host may not serve this store's identity provider."""
    check_outbound_url(url, allow_private=not _is_hosted_install(), schemes=("https",))


def identity_provider_request(method: str, url: str, *, credentialed: bool = False, **kwargs):
    """Send a request to the store's identity provider under the SSO address rules.

    HTTPS only; the connection is pinned to the checked address; link-local
    and cloud metadata addresses are always refused. A self-hosted store may
    use an identity provider on its own private network; a hosted store may
    not, since that network is the hosting provider's. A ``credentialed``
    request (the token exchange with its client secret, userinfo with its
    access token) follows a redirect only on the same host, scheme and port.
    """
    kwargs.setdefault("timeout", IDENTITY_PROVIDER_TIMEOUT)
    kwargs.setdefault("max_bytes", IDENTITY_PROVIDER_MAX_BYTES)
    return fetch_public_url(
        method,
        url,
        max_redirects=DEFAULT_MAX_REDIRECTS,
        allow_private=not _is_hosted_install(),
        schemes=("https",),
        same_host_redirects=credentialed,
        **kwargs,
    )
