"""
Resolve a calling agent's public key from its Web Bot Auth key directory.

An agent authenticates with an RFC 9421 signature and a ``Signature-Agent``
header naming the HTTPS URL of its key directory. To verify the signature we
must fetch that directory, find the key whose RFC 7638 thumbprint equals the
signature's ``keyid``, and confirm the served key really does hash to that
thumbprint (so a directory cannot serve an arbitrary key under someone else's
id).

Fetching an attacker-named URL is an SSRF sink, so ``_fetch_directory`` is
hardened:

- **HTTPS only.** No ``http://``, no ``file://``, no other scheme.
- **No redirects.** A 302 could bounce onto a private address after the IP
  check; redirects are refused outright.
- **Public IPs only.** The host is resolved and every returned address must be
  global — loopback, private, link-local, carrier-grade NAT, and IPv6 forms
  that wrap an internal IPv4 address are rejected (blocks ``localhost``,
  ``169.254.169.254`` cloud metadata, RFC 1918).
- **Pinned.** The connection goes to the address that was checked, with SNI and
  the certificate check kept on the hostname, so a directory whose DNS answer
  changes between the check and the fetch (DNS rebinding) cannot redirect it.
- **Bounded.** Short timeout and a response-size cap.

All of this is the shared outbound guard in ``core.outbound_http``.
"""

from __future__ import annotations

import logging
from urllib.parse import urlparse

import requests
from django.core.cache import cache

from agentic.identity import keys as key_utils
from core.outbound_http import (
    OutboundHostUnresolvable,
    OutboundResponseTooLarge,
    OutboundURLRefused,
    fetch_public_url,
)

logger = logging.getLogger(__name__)

DIRECTORY_WELL_KNOWN = "/.well-known/http-message-signatures-directory"
FETCH_TIMEOUT = 5  # seconds
MAX_DIRECTORY_BYTES = 256 * 1024
CACHE_TTL = 300  # seconds; a resolved (directory, keyid) -> jwk mapping
NEGATIVE_CACHE_TTL = 60  # seconds; remember "not found" briefly to blunt abuse
DOC_CACHE_TTL = 120  # seconds; the fetched directory DOCUMENT, keyed by URL


class ResolutionError(Exception):
    """The agent's key could not be resolved (bad URL, SSRF block, not found)."""


def _directory_url(signature_agent: str) -> str:
    """
    Normalise a ``Signature-Agent`` value to the directory URL to fetch.

    Accepts either the directory URL directly or a bare origin (to which the
    well-known path is appended). Rejects anything that is not HTTPS.
    """
    value = (signature_agent or "").strip().strip('"')
    if not value:
        raise ResolutionError("empty Signature-Agent")
    parsed = urlparse(value)
    if parsed.scheme != "https":
        raise ResolutionError("Signature-Agent must be an https URL")
    if not parsed.hostname:
        raise ResolutionError("Signature-Agent has no host")
    path = parsed.path or ""
    if path in ("", "/"):
        # A bare origin → append the Web Bot Auth well-known directory path.
        return f"https://{parsed.netloc}{DIRECTORY_WELL_KNOWN}"
    return f"https://{parsed.netloc}{path}"


def _fetch_directory(url: str) -> dict:
    """SSRF-guarded GET of a JWKS directory document. Returns the parsed JSON."""
    # Cache the whole document by URL so that probing many keyids against one
    # host cannot re-trigger the outbound fetch — only the first hit costs a
    # network round-trip (and the SSRF check) within the window.
    doc_cache_key = f"agentic:dir-doc:{url}"
    cached_doc = cache.get(doc_cache_key)
    if cached_doc is not None:
        return cached_doc

    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ResolutionError("directory URL must be https with a host")

    try:
        # Checked, pinned to the checked address, never redirected, size-capped.
        resp = fetch_public_url(
            "GET",
            url,
            timeout=FETCH_TIMEOUT,
            max_bytes=MAX_DIRECTORY_BYTES,
            schemes=("https",),
            headers={"Accept": "application/json"},
        )
    except OutboundHostUnresolvable as exc:
        raise ResolutionError(f"cannot resolve host {parsed.hostname!r}") from exc
    except OutboundResponseTooLarge as exc:
        raise ResolutionError("directory document too large") from exc
    except OutboundURLRefused as exc:
        raise ResolutionError(f"host {parsed.hostname!r} resolves to a non-public address") from exc
    except requests.RequestException as exc:
        raise ResolutionError(f"directory fetch failed: {exc}") from exc

    if resp.status_code != 200:
        raise ResolutionError(f"directory returned HTTP {resp.status_code}")
    body = resp.content
    try:
        import json

        document = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise ResolutionError("directory is not valid JSON") from exc
    cache.set(doc_cache_key, document, DOC_CACHE_TTL)
    return document


def _select_key(document: dict, keyid: str) -> dict:
    """
    Find the key in a JWKS whose RFC 7638 thumbprint equals ``keyid``, and
    confirm the served key material actually hashes to that id.
    """
    jwks = document.get("keys")
    if not isinstance(jwks, list):
        raise ResolutionError("directory has no 'keys' array")
    for jwk in jwks:
        if not isinstance(jwk, dict):
            continue
        try:
            required = key_utils.required_jwk_members(jwk)
            computed = key_utils._thumbprint(required)
        except Exception:
            continue
        if computed == keyid:
            # Trust the recomputed thumbprint, never the served "kid" field.
            return key_utils.public_jwk_view({**jwk, "kid": computed})
    raise ResolutionError(f"no key in directory matches keyid {keyid!r}")


def resolve_agent_key(signature_agent: str, keyid: str, *, use_cache: bool = True) -> dict:
    """
    Resolve and return the public JWK for ``keyid`` from the agent's directory.

    The returned JWK is stripped to public members and its ``kid`` is the
    RFC 7638 thumbprint we recomputed — never the value the directory claimed.
    Raises ResolutionError on any failure (unresolvable, SSRF-blocked, missing).
    """
    if not keyid:
        raise ResolutionError("missing keyid")
    url = _directory_url(signature_agent)
    cache_key = f"agentic:agentkey:{url}:{keyid}"

    if use_cache:
        cached = cache.get(cache_key)
        if cached is not None:
            if cached == "__miss__":
                raise ResolutionError("key not found (cached)")
            return cached

    try:
        document = _fetch_directory(url)
        jwk = _select_key(document, keyid)
    except ResolutionError:
        if use_cache:
            cache.set(cache_key, "__miss__", NEGATIVE_CACHE_TTL)
        raise

    if use_cache:
        cache.set(cache_key, jwk, CACHE_TTL)
    return jwk
