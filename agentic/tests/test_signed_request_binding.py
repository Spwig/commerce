"""
A signed checkout request is bound to its body and query and accepted once.

Regression for the report against 1.9.1: an assistant's signature covered only
method, host and path, so one captured checkout-session request could be sent
again for five minutes with any body, opening a new session each time.

Every request here is really signed (see `agentic.tests.signing`) and sent
through the test client, so it goes through the store's own verification. Only
the key lookup is stubbed.
"""

import pytest
from django.core.cache import cache

from agentic.identity import rfc9421
from agentic.models import AgenticSettings, AgentIdentity
from agentic.services import checkout_service as acs
from agentic.tests.signing import (
    REQUEST_LINE,
    AgentSigner,
    content_digest,
    json_body,
    malleated_ecdsa_signature,
)
from cart.models import CheckoutSession
from tests.factories import ProductFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

CREATE = "/api/agentic/ucp/checkout-sessions/"
PRODUCTS = "/api/agentic/ucp/products/"
MCP = "/api/agentic/mcp"
PING = {"jsonrpc": "2.0", "method": "ping", "id": 1}

ALREADY_USED = "signature already used"
DIGEST_MISMATCH = "content-digest does not match body"
QUERY_UNSIGNED = "the query string must be signed"
BODY_UNSIGNED = "the request body must be signed"


@pytest.fixture(autouse=True)
def _fresh_cache():
    # Replay memory, rate-limit counters and DRF throttles all live in the cache.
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
def product(store):
    return ProductFactory(name="Signed Gadget", status="published", price="25.00")


@pytest.fixture
def signer():
    return AgentSigner()


def _identity(signer):
    return AgentIdentity.objects.create(
        directory="agent.example.com",
        key_thumbprint=signer.kid,
        algorithm=signer.alg,
        public_jwk=signer.jwk,
    )


def _agent_sessions():
    return CheckoutSession.objects.filter(metadata__channel="agent").count()


def _line(product, quantity=1):
    return {"line_items": [{"product_id": product.id, "quantity": quantity}]}


def _send(client, signer, method, path, headers, body=b"", query=""):
    url = f"{path}?{query}" if query else path
    with signer.resolving():
        if method == "GET":
            return client.get(url, headers=headers)
        return client.post(url, data=body, content_type="application/json", headers=headers)


def _message(resp):
    return resp.json()["message"]


# --------------------------------------------------------------------------- #
# Replay
# --------------------------------------------------------------------------- #


class TestReplay:
    def test_identical_signed_checkout_post_sent_twice_is_refused_the_second_time(
        self, client, signer, product
    ):
        body = json_body(_line(product))
        headers = signer.sign("POST", CREATE)

        first = _send(client, signer, "POST", CREATE, headers, body)
        second = _send(client, signer, "POST", CREATE, headers, body)

        assert first.status_code == 201, first.content
        assert second.status_code == 401
        assert ALREADY_USED in _message(second)
        assert _agent_sessions() == 1

    def test_captured_signature_replayed_with_another_body_is_refused(
        self, client, signer, product
    ):
        other = ProductFactory(name="Other Gadget", status="published", price="80.00")
        headers = signer.sign("POST", CREATE)

        first = _send(client, signer, "POST", CREATE, headers, json_body(_line(product)))
        replay = _send(client, signer, "POST", CREATE, headers, json_body(_line(other, 5)))

        assert first.status_code == 201, first.content
        assert replay.status_code == 401
        assert ALREADY_USED in _message(replay)
        assert _agent_sessions() == 1

    def test_replay_is_refused_when_the_ecdsa_signature_is_re_encoded(self, client, product):
        signer = AgentSigner(alg=rfc9421.ALG_ES256)
        headers = signer.sign("POST", CREATE)
        re_encoded = {**headers, "Signature": malleated_ecdsa_signature(headers["Signature"])}
        assert re_encoded["Signature"] != headers["Signature"]
        # The re-encoded signature is itself valid for the same request ...
        req = rfc9421.SignatureRequest(
            method="POST",
            scheme="http",
            authority="testserver",
            path=CREATE,
            query="",
            headers={k.lower(): v for k, v in re_encoded.items()},
        )
        assert rfc9421.verify(req, public_jwk=signer.jwk).ok

        first = _send(client, signer, "POST", CREATE, headers, json_body(_line(product)))
        replay = _send(client, signer, "POST", CREATE, re_encoded, json_body(_line(product, 2)))

        # ... so it is the replay check, not the signature check, that refuses it.
        assert first.status_code == 201, first.content
        assert replay.status_code == 401
        assert ALREADY_USED in _message(replay)
        assert _agent_sessions() == 1

    def test_replay_naming_another_directory_that_serves_the_same_key_is_refused(
        self, client, signer, product
    ):
        # A public key is public: anyone can serve it from their own directory.
        headers = signer.sign("POST", CREATE)
        rerouted = {**headers, "Signature-Agent": "https://mirror.example.net"}

        first = _send(client, signer, "POST", CREATE, headers, json_body(_line(product)))
        replay = _send(client, signer, "POST", CREATE, rerouted, json_body(_line(product, 3)))

        assert first.status_code == 201, first.content
        assert replay.status_code == 401
        assert ALREADY_USED in _message(replay)
        assert _agent_sessions() == 1

    def test_two_freshly_signed_posts_to_the_same_url_are_both_accepted(
        self, client, signer, product
    ):
        first = signer.post(client, CREATE, _line(product))
        second = signer.post(client, CREATE, _line(product))

        assert first.status_code == 201, first.content
        assert second.status_code == 201, second.content
        assert _agent_sessions() == 2

    @pytest.mark.parametrize("action", ["update", "cancel"])
    def test_identical_signed_post_to_an_existing_checkout_is_refused_the_second_time(
        self, client, signer, product, action
    ):
        cid = acs.create_checkout_session(
            agent=_identity(signer), line_items=[{"product_id": product.id}]
        )
        path = f"{CREATE}{cid}/{action}/"
        body = b"{}" if action == "update" else b""
        headers = signer.sign("POST", path)

        first = _send(client, signer, "POST", path, headers, body)
        second = _send(client, signer, "POST", path, headers, body)

        assert first.status_code == 200, first.content
        assert second.status_code == 401
        assert ALREADY_USED in _message(second)

    def test_signed_get_of_a_checkout_session_can_be_sent_twice(self, client, signer, product):
        cid = acs.create_checkout_session(
            agent=_identity(signer), line_items=[{"product_id": product.id}]
        )
        path = f"{CREATE}{cid}/"
        headers = signer.sign("GET", path)

        first = _send(client, signer, "GET", path, headers)
        second = _send(client, signer, "GET", path, headers)

        assert first.status_code == 200, first.content
        assert second.status_code == 200, second.content
        assert second.json()["id"] == cid

    def test_signed_catalogue_get_can_be_sent_twice(self, client, signer, product):
        headers = signer.sign("GET", PRODUCTS)

        first = _send(client, signer, "GET", PRODUCTS, headers)
        second = _send(client, signer, "GET", PRODUCTS, headers)

        assert first.status_code == 200, first.content
        assert second.status_code == 200, second.content


# --------------------------------------------------------------------------- #
# Content-Digest
# --------------------------------------------------------------------------- #


class TestContentDigest:
    @pytest.mark.parametrize("alg", ["sha-256", "sha-512"])
    def test_checkout_post_with_a_matching_signed_digest_is_accepted(
        self, client, signer, product, alg
    ):
        resp = signer.post(client, CREATE, _line(product), digest=alg)

        assert resp.status_code == 201, resp.content
        assert _agent_sessions() == 1

    @pytest.mark.parametrize(
        "method,target",
        [
            ("POST", "create"),
            ("POST", "update"),
            ("POST", "complete"),
            ("POST", "cancel"),
            ("POST", "mcp"),
            ("GET", "catalogue"),
        ],
    )
    def test_signed_digest_that_does_not_match_the_body_is_refused(
        self, client, signer, product, method, target
    ):
        cid = acs.create_checkout_session(
            agent=_identity(signer), line_items=[{"product_id": product.id}]
        )
        path = {
            "create": CREATE,
            "update": f"{CREATE}{cid}/update/",
            "complete": f"{CREATE}{cid}/complete/",
            "cancel": f"{CREATE}{cid}/cancel/",
            "mcp": MCP,
            "catalogue": PRODUCTS,
        }[target]
        signed_body = json_body(PING if target == "mcp" else _line(product))
        sent_body = b"" if method == "GET" else json_body({**_line(product, 9), "extra": 1})
        headers = signer.sign(
            method,
            path,
            covered=(*REQUEST_LINE, "content-digest"),
            headers={"content-digest": content_digest(signed_body)},
        )

        resp = _send(client, signer, method, path, headers, sent_body)

        assert resp.status_code == 401, resp.content
        assert DIGEST_MISMATCH in resp.json()["message"]
        assert _agent_sessions() == 1  # only the one made above
        assert CheckoutSession.objects.get().cart.items.get().quantity == 1

    def test_signed_mcp_request_with_a_matching_digest_is_accepted(self, client, signer, store):
        resp = signer.post(client, MCP, PING, digest="sha-256")

        assert resp.status_code == 200, resp.content
        assert resp.json()["result"] == {}

    def test_digest_with_a_matching_and_a_wrong_value_is_refused(self, client, signer, product):
        body = json_body(_line(product))
        wrong = content_digest(b"something else", "sha-512")
        headers = signer.sign(
            "POST",
            CREATE,
            covered=(*REQUEST_LINE, "content-digest"),
            headers={"content-digest": f"{content_digest(body)}, {wrong}"},
        )

        resp = _send(client, signer, "POST", CREATE, headers, body)

        assert resp.status_code == 401
        assert DIGEST_MISMATCH in _message(resp)
        assert _agent_sessions() == 0

    def test_digest_with_only_a_weak_algorithm_is_refused(self, client, signer, product):
        body = json_body(_line(product))
        headers = signer.sign(
            "POST",
            CREATE,
            covered=(*REQUEST_LINE, "content-digest"),
            headers={"content-digest": "md5=:AAAAAAAAAAAAAAAAAAAAAA==:"},
        )

        resp = _send(client, signer, "POST", CREATE, headers, body)

        assert resp.status_code == 401
        assert "no sha-256 or sha-512" in _message(resp)
        assert _agent_sessions() == 0


# --------------------------------------------------------------------------- #
# Query string
# --------------------------------------------------------------------------- #


class TestQueryBinding:
    def test_checkout_post_with_an_unsigned_query_string_is_refused(self, client, signer, product):
        resp = signer.post(client, CREATE, _line(product), query="currency=EUR")

        assert resp.status_code == 401
        assert QUERY_UNSIGNED in _message(resp)
        assert _agent_sessions() == 0

    def test_query_string_added_to_a_captured_checkout_request_is_refused(
        self, client, signer, product
    ):
        headers = signer.sign("POST", CREATE)  # signed with no query

        resp = _send(client, signer, "POST", CREATE, headers, json_body(_line(product)), "x=1")

        assert resp.status_code == 401
        assert QUERY_UNSIGNED in _message(resp)
        assert _agent_sessions() == 0

    @pytest.mark.parametrize("component", ["@query", "@target-uri"])
    def test_checkout_post_that_signs_its_query_string_is_accepted(
        self, client, signer, product, component
    ):
        resp = signer.post(
            client,
            CREATE,
            _line(product),
            query="currency=USD",
            covered=(*REQUEST_LINE, component),
        )

        assert resp.status_code == 201, resp.content
        assert _agent_sessions() == 1

    def test_checkout_get_with_an_unsigned_query_string_is_refused(self, client, signer, product):
        cid = acs.create_checkout_session(
            agent=_identity(signer), line_items=[{"product_id": product.id}]
        )

        resp = signer.get(client, f"{CREATE}{cid}/", query="expand=all")

        assert resp.status_code == 401
        assert QUERY_UNSIGNED in _message(resp)

    def test_signed_catalogue_search_with_an_unsigned_query_string_still_works(
        self, client, signer, product
    ):
        resp = signer.get(client, PRODUCTS, query="q=Signed")

        assert resp.status_code == 200, resp.content
        assert [p["title"] for p in resp.json()["products"]] == ["Signed Gadget"]
        assert AgentIdentity.objects.filter(key_thumbprint=signer.kid).exists()

    def test_signed_catalogue_search_that_signs_its_query_string_works(
        self, client, signer, product
    ):
        resp = signer.get(client, PRODUCTS, query="q=Signed", covered=(*REQUEST_LINE, "@query"))

        assert resp.status_code == 200, resp.content
        assert [p["title"] for p in resp.json()["products"]] == ["Signed Gadget"]


# --------------------------------------------------------------------------- #
# "Require signed request bodies"
# --------------------------------------------------------------------------- #


class TestRequireSignedBody:
    def test_body_without_a_signed_digest_is_accepted_when_the_setting_is_off(
        self, client, signer, product
    ):
        resp = signer.post(client, CREATE, _line(product))

        assert resp.status_code == 201, resp.content

    def test_body_without_a_signed_digest_is_refused_when_the_setting_is_on(
        self, client, signer, product, store
    ):
        store.require_signed_body = True
        store.save()

        resp = signer.post(client, CREATE, _line(product))

        assert resp.status_code == 401
        assert BODY_UNSIGNED in _message(resp)
        assert _agent_sessions() == 0

    def test_body_with_a_signed_digest_is_accepted_when_the_setting_is_on(
        self, client, signer, product, store
    ):
        store.require_signed_body = True
        store.save()

        resp = signer.post(client, CREATE, _line(product), digest="sha-256")

        assert resp.status_code == 201, resp.content

    def test_post_without_a_body_needs_no_digest_when_the_setting_is_on(
        self, client, signer, product, store
    ):
        cid = acs.create_checkout_session(
            agent=_identity(signer), line_items=[{"product_id": product.id}]
        )
        store.require_signed_body = True
        store.save()

        resp = signer.post(client, f"{CREATE}{cid}/cancel/")

        assert resp.status_code == 200, resp.content
        assert resp.json()["status"] == acs.STATUS_CANCELED

    def test_signed_get_needs_no_digest_when_the_setting_is_on(
        self, client, signer, product, store
    ):
        cid = acs.create_checkout_session(
            agent=_identity(signer), line_items=[{"product_id": product.id}]
        )
        store.require_signed_body = True
        store.save()

        resp = signer.get(client, f"{CREATE}{cid}/")

        assert resp.status_code == 200, resp.content


# --------------------------------------------------------------------------- #
# The reported attack, end to end
# --------------------------------------------------------------------------- #


class TestCapturedCheckoutRequestAttack:
    def test_captured_create_request_cannot_open_more_sessions_with_other_bodies(
        self, client, signer, product, store
    ):
        """
        An assistant signs one create request over its request line only, as
        assistants in the wild do. Whoever captures it tries, within its five
        minutes, to open more sessions with other bodies: the same headers as
        they are, with a query string added, and with a Content-Digest header
        of their own body that the signature doesn't cover.
        """
        pricey = ProductFactory(name="Pricey Gadget", status="published", price="900.00")
        captured = signer.sign("POST", CREATE)

        genuine = _send(client, signer, "POST", CREATE, captured, json_body(_line(product)))
        assert genuine.status_code == 201, genuine.content

        attempts = [
            _send(client, signer, "POST", CREATE, captured, json_body(_line(pricey))),
            _send(client, signer, "POST", CREATE, captured, json_body(_line(product, 40))),
            _send(client, signer, "POST", CREATE, captured, json_body(_line(pricey)), "a=1"),
            _send(
                client,
                signer,
                "POST",
                CREATE,
                {**captured, "Content-Digest": content_digest(json_body(_line(pricey)))},
                json_body(_line(pricey)),
            ),
        ]

        assert [r.status_code for r in attempts] == [401, 401, 401, 401]
        assert _agent_sessions() == 1
        session = CheckoutSession.objects.get(metadata__channel="agent")
        assert session.metadata["ucp_checkout_id"] == genuine.json()["id"]
        assert [(i.product_id, i.quantity) for i in session.cart.items.all()] == [(product.id, 1)]

        # With signed bodies required, a request-line-only signature isn't enough.
        store.require_signed_body = True
        store.save()
        fresh = signer.post(client, CREATE, _line(pricey))
        assert fresh.status_code == 401
        assert BODY_UNSIGNED in _message(fresh)
        assert _agent_sessions() == 1
