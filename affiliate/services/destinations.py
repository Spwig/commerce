"""
Where an affiliate tracking link may send a visitor.

A link leads to the store itself, or to one of the partner sites the link's
program lists in ``allowed_destination_hosts``. Anything else would let an
affiliate use the store's own address to send shoppers to a site of their
choosing.
"""

import ipaddress
import logging
import re
from urllib.parse import urlsplit

from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext_lazy as _

logger = logging.getLogger(__name__)

STORE_HOME = "/"

_HOST_LABEL = r"(?!-)[a-z0-9-]{1,63}(?<!-)"
_HOST_RE = re.compile(rf"^{_HOST_LABEL}(\.{_HOST_LABEL})*$")


def _host_and_port(value):
    """The lower-case host of a ``host`` or ``host:port`` value, and its port (None if not given)."""
    try:
        parts = urlsplit(f"//{(value or '').strip().lower()}")
        return parts.hostname or "", parts.port
    except ValueError:
        return "", None


def _is_local(host):
    """Whether a host name is a loopback name or an IP address rather than a domain."""
    if host == "localhost" or host.endswith(".localhost"):
        return True
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return False
    return True


def parse_hosts(text):
    """The host names in a list written one per line (commas and spaces also separate them)."""
    return [h for h in re.split(r"[\s,]+", (text or "").strip().lower()) if h]


def _is_partner_host(host):
    """Whether a host can be a partner site: a domain name, not a wildcard, IP address or loopback name."""
    return len(host) <= 253 and bool(_HOST_RE.match(host)) and not _is_local(host)


def validate_destination_hosts(text):
    """Check a program's partner site list: domain names only, no wildcards, IP addresses or localhost."""
    bad = [h for h in parse_hosts(text) if not _is_partner_host(h)]
    if bad:
        raise ValidationError(
            _(
                "Enter domain names only, one per line, such as partner.example.com. IP "
                "addresses, localhost and wildcards are not allowed: %(hosts)s"
            ),
            params={"hosts": ", ".join(bad)},
            code="invalid_host",
        )


def store_hosts():
    """The hosts the store itself answers on, as (host, port) pairs; port None means the usual ones."""
    hosts = set()
    try:
        from django.contrib.sites.models import Site

        hosts.add(_host_and_port(Site.objects.get_current().domain))
    except Exception:
        logger.debug("affiliate destinations: no current site", exc_info=True)
    try:
        from domain_ssl.services.domain_service import get_current_domain

        hosts.add(_host_and_port(get_current_domain()))
    except Exception:
        logger.debug("affiliate destinations: no configured domain", exc_info=True)
    for entry in getattr(settings, "ALLOWED_HOSTS", []):
        # "*" and ".example.com" match hosts the store does not control
        if not entry or entry == "*" or entry.startswith("."):
            continue
        hosts.add(_host_and_port(entry))
    # Loopback names and IP addresses, wherever they come from (a store first set
    # up as localhost, the server's own checks): a link there would reach a
    # service on the visitor's own machine.
    return {(host, port) for host, port in hosts if host and not _is_local(host)}


def allowed_hosts_for(program=None):
    """The hosts a link of ``program`` may lead to: the store's, and the program's partner sites."""
    hosts = store_hosts()
    if program is not None:
        # Filtered as on save, for lists saved before IP addresses were refused
        hosts.update(
            (host, None)
            for host in parse_hosts(getattr(program, "allowed_destination_hosts", ""))
            if _is_partner_host(host)
        )
    return hosts


def is_allowed_destination(url, program=None):
    """Whether a tracking link of ``program`` may send visitors to ``url``.

    Only http and https addresses on the store's own hosts, or on hosts the
    program allows, qualify, on the usual port for the scheme unless the store's
    own domain names another. Addresses with a user name or password in them
    never do, as browsers read some of those as a different host.
    """
    if not isinstance(url, str) or not url.strip():
        return False
    url = url.strip()
    try:
        parts = urlsplit(url)
        hostname, port = parts.hostname, parts.port
    except ValueError:
        return False
    if parts.scheme not in ("http", "https") or not hostname:
        return False
    if parts.username is not None or parts.password is not None or "@" in parts.netloc:
        return False
    allowed = allowed_hosts_for(program)
    usual_port = {"http": 80, "https": 443}[parts.scheme]
    if not (
        (port is not None and (hostname, port) in allowed)
        or (port in (None, usual_port) and (hostname, None) in allowed)
    ):
        return False
    # Django's own check catches the browser quirks (backslashes, control characters).
    return url_has_allowed_host_and_scheme(url, allowed_hosts={parts.netloc})


def destination_for(link):
    """Where a tracking link sends its visitor: its destination if allowed, else the store's home page."""
    if is_allowed_destination(link.destination_url, link.program):
        return link.destination_url
    logger.warning(
        "Tracking link %s leads to a destination that is not allowed; sending the visitor "
        "to the store's home page instead",
        link.link_code,
    )
    return STORE_HOME


def destination_error():
    """The message for a destination that is not allowed."""
    return _(
        "Tracking links can only lead to this store's own pages, or to a partner site "
        "the program allows."
    )
