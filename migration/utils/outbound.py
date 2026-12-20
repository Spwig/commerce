"""
Outbound HTTP for migrations: the source store's API and the files it links to.

Staff with migration access choose the source URL, and the source store's own
data names the image URLs that get downloaded, saved and shown in the admin. All
of it goes through the shared outbound guard (``core.outbound_http``): public
addresses only, the connection pinned to the address that was checked, every
redirect hop checked again, response bodies capped.

A store that migrates from a shop on its own private network (for example a
WooCommerce site on the office LAN) can set SPWIG_MIGRATION_ALLOW_PRIVATE_HOSTS;
see the setting's comment for exactly what it allows.
"""

from django.conf import settings

from core.outbound_http import PublicURLSession, fetch_public_url

# Redirect hops followed (each one checked again): enough for http -> https
# and a moved domain, not enough to wander.
MIGRATION_MAX_REDIRECTS = 5
# A page of API results.
MIGRATION_MAX_RESPONSE_BYTES = 100 * 1024 * 1024
# One image downloaded from the source store.
MIGRATION_MAX_IMAGE_BYTES = 50 * 1024 * 1024
# Seconds one migration fetch may take in all: a large image on a slow link.
MIGRATION_TOTAL_TIMEOUT = 600


def migration_allows_private_hosts() -> bool:
    """Whether this store lets migrations fetch from private-network addresses."""
    return bool(getattr(settings, "SPWIG_MIGRATION_ALLOW_PRIVATE_HOSTS", False))


def _refusal_hint() -> str:
    """What staff can do when a migration source is refused for its address."""
    if migration_allows_private_hosts():
        return ""
    return (
        "If the shop you are migrating from is on this store's private network, "
        "the store's administrator can allow that with the "
        "SPWIG_MIGRATION_ALLOW_PRIVATE_HOSTS setting."
    )


def migration_http_session(
    *,
    max_bytes: int | None = MIGRATION_MAX_RESPONSE_BYTES,
    credentialed: bool = False,
    extra_redirect_hosts: tuple[str, ...] = (),
):
    """Return a session for a migration source that only connects to checked, allowed addresses.

    A ``credentialed`` session (one that sends the source's API key or token)
    follows a redirect only on the same host, or to one of
    ``extra_redirect_hosts`` (a platform's own canonical domain), so the
    credentials never reach another server.
    """
    return PublicURLSession(
        allow_private=migration_allows_private_hosts(),
        max_redirects=MIGRATION_MAX_REDIRECTS,
        max_bytes=max_bytes,
        refusal_hint=_refusal_hint(),
        same_host_redirects=credentialed,
        extra_redirect_hosts=extra_redirect_hosts,
    )


def fetch_migration_url(
    method: str, url: str, *, timeout, max_bytes=MIGRATION_MAX_IMAGE_BYTES, **kwargs
):
    """Send one request to a migration source URL under the same address rules as a migration session."""
    kwargs.setdefault("allow_redirects", True)
    kwargs.setdefault("total_timeout", MIGRATION_TOTAL_TIMEOUT)
    return fetch_public_url(
        method,
        url,
        timeout=timeout,
        max_bytes=max_bytes,
        max_redirects=MIGRATION_MAX_REDIRECTS,
        allow_private=migration_allows_private_hosts(),
        refusal_hint=_refusal_hint(),
        **kwargs,
    )
