"""
A signed checkout request is marked as used as soon as its signature verifies.

So a request refused for its unsigned query string, its body or a digest that
doesn't match can't be sent again with that put right: the second sending is
the same signed request, refused as a replay.
"""

import pytest
from django.core.cache import cache

from agentic.identity import rfc9421
from agentic.identity.authentication import REPLAY_WINDOW
from agentic.models import AgenticSettings
from agentic.tests.signing import HOST, REQUEST_LINE, AgentSigner, content_digest

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

CREATE = "/api/agentic/ucp/checkout-sessions/"
BODY = b'{"line_items": [{"product_id": 1}]}'


@pytest.fixture(autouse=True)
def _fresh_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def store(db):
    s = AgenticSettings.get_settings()
    s.is_enabled = True
    s.allow_unverified_checkout = False
    s.save()
    return s


def _send(client, signer, headers, *, body=b"", query=""):
    url = f"{CREATE}?{query}" if query else CREATE
    with signer.resolving():
        return client.post(url, data=body, content_type="application/json", headers=headers)


def test_request_refused_for_its_unsigned_query_cannot_be_resent_without_it(client, store):
    signer = AgentSigner()
    headers = signer.sign("POST", CREATE)  # @query not signed

    first = _send(client, signer, headers, body=BODY, query="x=1")
    again = _send(client, signer, headers, body=BODY)

    assert first.status_code == 401
    assert "query" in first.json()["message"]
    assert again.status_code == 401
    assert "already used" in again.json()["message"]


def test_request_refused_for_a_mismatched_digest_cannot_be_resent_with_a_matching_body(
    client, store
):
    signer = AgentSigner()
    headers = signer.sign(
        "POST",
        CREATE,
        covered=(*REQUEST_LINE, "content-digest"),
        headers={"content-digest": content_digest(BODY)},
    )

    first = _send(client, signer, headers, body=b'{"line_items": []}')
    again = _send(client, signer, headers, body=BODY)

    assert first.status_code == 401
    assert "content-digest" in first.json()["message"]
    assert again.status_code == 401
    assert "already used" in again.json()["message"]


def test_request_refused_for_an_unsigned_body_cannot_be_resent_without_one(client, store):
    store.require_signed_body = True
    store.save()
    signer = AgentSigner()
    headers = signer.sign("POST", CREATE)  # no content-digest

    first = _send(client, signer, headers, body=BODY)
    again = _send(client, signer, headers)

    assert first.status_code == 401
    assert "body must be signed" in first.json()["message"]
    assert again.status_code == 401
    assert "already used" in again.json()["message"]


def test_replay_marker_lasts_through_the_last_moment_the_signature_is_accepted():
    # Find, with verify() itself, the first and last whole second a signature
    # is accepted at. It is accepted at any time within the last one, so up to
    # (but not including) one second later.
    signer = AgentSigner()
    created = 1_000_000
    headers = signer.sign("POST", CREATE, created=created)
    req = rfc9421.SignatureRequest(
        method="POST",
        scheme="http",
        authority=HOST,
        path=CREATE,
        query="",
        headers={k.lower(): v for k, v in headers.items()},
    )

    def accepted(now):
        return rfc9421.verify(req, public_jwk=signer.jwk, now=now).ok

    first = created - rfc9421.DEFAULT_MAX_SKEW
    last = created + rfc9421.DEFAULT_MAX_AGE
    assert accepted(first) and not accepted(first - 1)
    assert accepted(last) and not accepted(last + 1)

    # A marker written at the earliest moment still stands at the latest one.
    assert first + REPLAY_WINDOW > last + 1
