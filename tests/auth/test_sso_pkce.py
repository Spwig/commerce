"""
SSO sign-ins use PKCE (S256) with the identity provider.

Each sign-in sends the provider a code challenge and exchanges the code with its
own secret verifier. So an authorization code taken from someone else's sign-in
(leaked from a redirect, a log or a browser history) is useless to whoever starts
their own sign-in and slips the stolen code into it: the provider refuses the
exchange, because the verifier belongs to the attacker's sign-in, not the
victim's.

The Merchant app may also send the store its own code challenge; the store then
hands out sign-in tokens only for the matching verifier.

The identity provider here is a fake that, like a real one, binds each code to
the challenge it was issued with. Nothing leaves the test.
"""

import base64
import hashlib
import itertools
import secrets
from unittest import mock
from urllib.parse import parse_qs, urlparse

import pytest
import requests
from django.test import Client
from mozilla_django_oidc.auth import OIDCAuthenticationBackend

from admin_api.views import sso as app_sso_views
from enterprise_sso.guarded_oidc import GuardedOIDCRequestsMixin
from tests.auth.test_enterprise_sso_sign_in import (  # noqa: F401 (fixtures)
    STAFF_EMAIL,
    claims_for,
    pat,
    sso_config,
)

WEB_START = "/oidc/authenticate/"
WEB_CALLBACK = "/oidc/callback/"
APP_AUTHORIZE = "/api/admin/auth/sso/mobile/authorize/"
APP_CALLBACK = "/api/admin/auth/sso/mobile/callback/"
APP_TOKEN = "/api/admin/auth/sso/mobile/token/"
TOKEN_URL = "https://idp.example.test/token"
USERINFO_URL = "https://idp.example.test/userinfo"
DEVICE = "pkce-test-device-01"

_client_numbers = itertools.count(1)


def s256(verifier):
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def _query(url):
    return {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}


class FakeResponse:
    def __init__(self, status_code, body):
        self.status_code = status_code
        self._body = body
        self.url = TOKEN_URL
        self.text = str(body)

    def json(self):
        return self._body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code}", response=self)


class FakeIdP:
    """Issues codes bound to the PKCE challenge of the sign-in they were issued for."""

    def __init__(self):
        self.codes = {}
        self.access_tokens = {}

    def sign_in(self, authorize_url, claims):
        """The person signs in at the provider: return the code and state it sends back."""
        params = _query(authorize_url)
        code = f"idp-code-{len(self.codes) + 1}"
        self.codes[code] = {
            "challenge": params.get("code_challenge"),
            "method": params.get("code_challenge_method"),
            "claims": dict(claims),
        }
        return code, params["state"]

    def exchange(self, payload):
        """The token endpoint: refuse a code whose challenge the verifier doesn't answer."""
        issued = self.codes.get(payload.get("code"))
        if issued is None:
            raise requests.HTTPError("invalid_grant: unknown code")
        if issued["challenge"] is not None:
            verifier = payload.get("code_verifier") or ""
            if issued["method"] != "S256" or s256(verifier) != issued["challenge"]:
                raise requests.HTTPError("invalid_grant: PKCE verification failed")
        access = f"access-{payload['code']}"
        self.access_tokens[access] = issued["claims"]
        return {"access_token": access, "id_token": access}

    # --- the same provider as the Merchant app callback reaches it over HTTP ---

    def http_post(self, url, data=None, **kwargs):
        if url != TOKEN_URL:
            return FakeResponse(404, {})
        try:
            return FakeResponse(200, self.exchange(data or {}))
        except requests.HTTPError as exc:
            return FakeResponse(400, {"error": str(exc)})

    def http_get(self, url, headers=None, **kwargs):
        token = (headers or {}).get("Authorization", "").removeprefix("Bearer ")
        if url != USERINFO_URL or token not in self.access_tokens:
            return FakeResponse(404, {})
        return FakeResponse(200, self.access_tokens[token])


@pytest.fixture
def idp(sso_config):
    return FakeIdP()


def victims_claims():
    return claims_for(email=STAFF_EMAIL, sub="idp|victim", email_verified=True)


# ---------------------------------------------------------------------------
# The web sign-in
# ---------------------------------------------------------------------------


def web_start(client):
    resp = client.get(WEB_START)
    assert resp.status_code == 302, resp
    return resp["Location"]


def web_return(client, idp, code, state):
    """Come back to the store's callback with ``code`` and ``state``; return who is signed in."""
    with (
        mock.patch.object(GuardedOIDCRequestsMixin, "get_token", side_effect=idp.exchange),
        mock.patch.object(
            OIDCAuthenticationBackend,
            "verify_token",
            side_effect=lambda token, **kw: {
                "sub": idp.access_tokens[token]["sub"],
                "nonce": kw.get("nonce"),
            },
        ),
        mock.patch.object(
            GuardedOIDCRequestsMixin,
            "get_userinfo",
            side_effect=lambda access, id_token, payload: idp.access_tokens[access],
        ),
    ):
        client.get(WEB_CALLBACK, {"code": code, "state": state})
    return client.session.get("_auth_user_id")


def test_web_sign_in_sends_an_s256_code_challenge(idp):
    params = _query(web_start(Client()))
    assert params["code_challenge_method"] == "S256"
    assert len(params["code_challenge"]) == 43


def test_web_sign_in_with_a_stolen_code_and_the_attackers_own_state_is_refused(idp, pat):
    victim, attacker = Client(), Client()
    code, victims_state = idp.sign_in(web_start(victim), victims_claims())
    attackers_state = _query(web_start(attacker))["state"]

    assert web_return(attacker, idp, code, attackers_state) is None
    # The victim's own sign-in, with the same code, still works
    assert web_return(victim, idp, code, victims_state) == str(pat.pk)


# ---------------------------------------------------------------------------
# The Merchant app sign-in
# ---------------------------------------------------------------------------


def _app_client():
    # Each from its own address: the app's sign-in endpoints allow 5 calls a minute per address
    return Client(REMOTE_ADDR=f"198.51.100.{next(_client_numbers) % 250 + 1}")


def app_start(**app_pkce):
    resp = _app_client().get(APP_AUTHORIZE, {"device_id": DEVICE, **app_pkce})
    return resp


def app_return(idp, code, state):
    """Come back to the store's app callback; return the parameters handed to the app."""
    with (
        mock.patch.object(
            app_sso_views,
            "identity_provider_request",
            side_effect=lambda method, url, **kw: (
                idp.http_post(url, **kw) if method == "POST" else idp.http_get(url, **kw)
            ),
        ),
    ):
        resp = _app_client().get(APP_CALLBACK, {"code": code, "state": state})
    assert resp.status_code == 302, resp
    return _query(resp["Location"])


def test_app_sign_in_sends_the_provider_an_s256_code_challenge(idp):
    params = _query(app_start()["Location"])
    assert params["code_challenge_method"] == "S256"
    assert len(params["code_challenge"]) == 43


def test_app_sign_in_with_a_stolen_code_and_the_attackers_own_state_is_refused(idp, pat):
    code, victims_state = idp.sign_in(app_start()["Location"], victims_claims())
    attackers_state = _query(app_start()["Location"])["state"]

    stolen = app_return(idp, code, attackers_state)
    assert "code" not in stolen
    assert stolen["error"] == "token_exchange_failed"
    # The victim's own sign-in, with the same code, still works
    assert "code" in app_return(idp, code, victims_state)


# --- PKCE between the app and the store --------------------------------------

APP_VERIFIER = secrets.token_urlsafe(48)


def _signed_in_code(idp, **app_pkce):
    start = app_start(**app_pkce)
    assert start.status_code == 302, start.content
    code, state = idp.sign_in(start["Location"], victims_claims())
    handed_back = app_return(idp, code, state)
    return handed_back["code"]


def _exchange(one_time_code, **extra):
    return _app_client().post(
        APP_TOKEN,
        {"code": one_time_code, "device_id": DEVICE, "device_name": "Phone", **extra},
        content_type="application/json",
    )


@pytest.mark.parametrize(
    "verifier, status",
    [(APP_VERIFIER, 200), (None, 400), (secrets.token_urlsafe(48), 400)],
    ids=["matching", "missing", "wrong"],
)
def test_app_that_sent_a_code_challenge_gets_tokens_only_with_its_verifier(
    idp, pat, verifier, status
):
    one_time_code = _signed_in_code(
        idp, code_challenge=s256(APP_VERIFIER), code_challenge_method="S256"
    )

    extra = {"code_verifier": verifier} if verifier else {}
    resp = _exchange(one_time_code, **extra)

    assert resp.status_code == status, resp.content
    assert ("tokens" in resp.json().get("data", {})) is (status == 200)


def test_app_without_a_code_challenge_still_gets_tokens(idp, pat):
    resp = _exchange(_signed_in_code(idp))
    assert resp.status_code == 200, resp.content


@pytest.mark.parametrize(
    "app_pkce",
    [
        {"code_challenge": s256(APP_VERIFIER), "code_challenge_method": "plain"},
        {"code_challenge": "too-short", "code_challenge_method": "S256"},
    ],
    ids=["plain-method", "malformed"],
)
def test_app_authorize_refuses_anything_but_an_s256_code_challenge(idp, app_pkce):
    assert app_start(**app_pkce).status_code == 400
