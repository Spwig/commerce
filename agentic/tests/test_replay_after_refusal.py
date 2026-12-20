"""
A signed checkout request that was refused can't be sent again put right.

Follow-up to test_replay_marked_before_checks.py (which covers opening a
checkout). Here: paying for one, where a second chance matters most, and the
edges of the rule. A request is marked as used once its signature verifies,
so the same signed request with its query left off or changed, or with the
body its digest names, is refused as a replay. A signature that does not
verify marks nothing, so a forged copy can't use up a genuine request; and
reads are never marked.
"""

import time

import pytest
from django.core.cache import cache

from agentic.identity import rfc9421
from agentic.models import AgenticSettings, AgentIdentity
from agentic.services import checkout_service as acs
from agentic.tests.signing import (
    HOST,
    REQUEST_LINE,
    AgentSigner,
    content_digest,
    json_body,
    malleated_ecdsa_signature,
)
from tests.factories import ProductFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

CREATE = "/api/agentic/ucp/checkout-sessions/"
ALREADY_USED = "signature already used"
PAYMENT = json_body({"payment": {"card": {"number": "4242424242424242"}}})


@pytest.fixture(autouse=True)
def _fresh_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def store(site_settings):
    s = AgenticSettings.get_settings()
    s.is_enabled = True
    s.allow_unverified_checkout = False
    s.require_signed_body = False
    s.save()
    return s


@pytest.fixture
def signer():
    return AgentSigner()


def _checkout_of(signer):
    """A checkout opened by the signer's assistant; returns its pay URL."""
    agent = AgentIdentity.objects.create(
        directory="agent.example.com",
        key_thumbprint=signer.kid,
        algorithm=signer.alg,
        public_jwk=signer.jwk,
    )
    product = ProductFactory(status="published", price="25.00")
    cid = acs.create_checkout_session(agent=agent, line_items=[{"product_id": product.id}])
    return f"{CREATE}{cid}/complete/"


def _send(client, signer, path, headers, *, body=b"", query="", method="POST"):
    url = f"{path}?{query}" if query else path
    with signer.resolving():
        if method == "GET":
            return client.get(url, headers=headers)
        return client.post(url, data=body, content_type="application/json", headers=headers)


def _message(resp):
    return resp.json()["message"]


class TestPayRequestRefusedThenResent:
    def test_pay_request_refused_for_its_unsigned_query_cannot_be_resent_without_it(
        self, client, signer, store
    ):
        pay = _checkout_of(signer)
        headers = signer.sign("POST", pay)  # @query not signed

        first = _send(client, signer, pay, headers, body=PAYMENT, query="expand=all")
        again = _send(client, signer, pay, headers, body=PAYMENT)

        assert first.status_code == 401
        assert "query" in _message(first)
        assert again.status_code == 401
        assert ALREADY_USED in _message(again)

    def test_pay_request_refused_for_its_query_cannot_be_resent_with_another_query(
        self, client, signer, store
    ):
        pay = _checkout_of(signer)
        headers = signer.sign("POST", pay)

        _send(client, signer, pay, headers, body=PAYMENT, query="a=1")
        again = _send(client, signer, pay, headers, body=PAYMENT, query="a=2")

        assert again.status_code == 401
        assert ALREADY_USED in _message(again)

    def test_pay_request_with_a_swapped_body_cannot_be_resent_with_the_signed_body(
        self, client, signer, store
    ):
        pay = _checkout_of(signer)
        headers = signer.sign(
            "POST",
            pay,
            covered=(*REQUEST_LINE, "content-digest"),
            headers={"content-digest": content_digest(PAYMENT)},
        )
        swapped = json_body({"payment": {"card": {"number": "4000000000000002"}}})

        first = _send(client, signer, pay, headers, body=swapped)
        again = _send(client, signer, pay, headers, body=PAYMENT)

        assert first.status_code == 401
        assert "content-digest" in _message(first)
        assert again.status_code == 401
        assert ALREADY_USED in _message(again)

    def test_swapped_body_refusal_also_uses_up_a_re_encoded_ecdsa_copy(self, client, store):
        signer = AgentSigner(alg=rfc9421.ALG_ES256)
        pay = _checkout_of(signer)
        headers = signer.sign(
            "POST",
            pay,
            covered=(*REQUEST_LINE, "content-digest"),
            headers={"content-digest": content_digest(PAYMENT)},
        )
        re_encoded = {**headers, "Signature": malleated_ecdsa_signature(headers["Signature"])}

        _send(client, signer, pay, headers, body=b'{"payment": {}}')
        again = _send(client, signer, pay, re_encoded, body=PAYMENT)

        assert again.status_code == 401
        assert ALREADY_USED in _message(again)

    def test_pay_request_refused_for_an_unsigned_body_cannot_be_resent_with_a_digest_header(
        self, client, signer, store
    ):
        store.require_signed_body = True
        store.save()
        pay = _checkout_of(signer)
        headers = signer.sign("POST", pay)  # body not signed

        first = _send(client, signer, pay, headers, body=PAYMENT)
        # An added Content-Digest header that the signature doesn't cover.
        again = _send(
            client,
            signer,
            pay,
            {**headers, "Content-Digest": content_digest(PAYMENT)},
            body=PAYMENT,
        )

        assert first.status_code == 401
        assert "body must be signed" in _message(first)
        assert again.status_code == 401
        assert ALREADY_USED in _message(again)


class TestWhatIsNotMarked:
    def test_forged_signature_does_not_use_up_the_genuine_request(self, client, signer, store):
        product = ProductFactory(status="published", price="25.00")
        body = json_body({"line_items": [{"product_id": product.id}]})
        genuine = signer.sign("POST", CREATE)
        forged = {**genuine, "Signature": "sig1=:" + "A" * 86 + "==:"}

        refused = _send(client, signer, CREATE, forged, body=body)
        accepted = _send(client, signer, CREATE, genuine, body=body)

        assert refused.status_code == 401
        assert "bad signature" in _message(refused)
        assert accepted.status_code == 201, accepted.content

    def test_refused_signed_get_can_be_sent_again_put_right(self, client, signer, store):
        pay = _checkout_of(signer)
        view = pay.removesuffix("complete/")
        headers = signer.sign("GET", view)

        refused = _send(client, signer, view, headers, method="GET", query="expand=all")
        again = _send(client, signer, view, headers, method="GET")

        assert refused.status_code == 401
        assert "query" in _message(refused)
        assert again.status_code == 200, again.content


class TestMarkerLifetime:
    def test_marker_outlives_a_signature_first_used_at_its_earliest_moment(
        self, client, signer, store
    ):
        """
        A signature dated as far ahead as the clock skew allows is accepted at
        once and for the whole age after its date. Its marker, written now, is
        still there at the last moment the signature is accepted.
        """
        product = ProductFactory(status="published", price="25.00")
        created = int(time.time()) + rfc9421.DEFAULT_MAX_SKEW
        headers = signer.sign("POST", CREATE, created=created)
        sent_at = time.time()

        resp = _send(
            client,
            signer,
            CREATE,
            headers,
            body=json_body({"line_items": [{"product_id": product.id}]}),
        )

        assert resp.status_code == 201, resp.content
        request = rfc9421.SignatureRequest(
            method="POST",
            scheme="http",
            authority=HOST,
            path=CREATE,
            query="",
            headers={k.lower(): v for k, v in headers.items()},
        )
        base = rfc9421.verify(request, public_jwk=signer.jwk).base_sha256
        remembered_for = cache.ttl(f"agentic:sig:{signer.kid}:{base}")
        # Accepted until just short of one second past its maximum age.
        last_accepted = created + rfc9421.DEFAULT_MAX_AGE + 1
        assert sent_at + remembered_for >= last_accepted, (remembered_for, last_accepted - sent_at)
