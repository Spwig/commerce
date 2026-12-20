"""
Sign in with Apple: only what Apple signed counts.

Apple sends the customer's name in a form field that anyone can change. django-allauth before
65.22 also took an email address from it, and whether that address is confirmed.
"""

import json
import time
from unittest import mock
from urllib.parse import parse_qs

import jwt
import pytest
import requests
from allauth.account.models import EmailAddress
from allauth.socialaccount.models import SocialAccount, SocialApp
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa

from tests.auth.test_social_login import _json_response, _start

APPLE = rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def apple_app(db):
    key = ec.generate_private_key(ec.SECP256R1()).private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    app = SocialApp.objects.create(
        provider="apple",
        name="Apple",
        client_id="shop.test",
        secret="KEY-ID",
        key="TEAM-ID",
        settings={"certificate_key": key.decode()},
    )
    app.sites.add(1)
    return app


def _sign_in(client, signed: dict, form: dict):
    state = parse_qs(_start(client, "apple").query)["state"][0]
    now = int(time.time())
    claims = {"iss": "https://appleid.apple.com", "aud": "shop.test", "iat": now, "exp": now + 600}
    token = jwt.encode(claims | signed, APPLE, algorithm="RS256", headers={"kid": "k1"})
    public = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(APPLE.public_key()))

    def route(self, method, url, *args, **kwargs):
        if url.endswith("/auth/token"):
            return _json_response(url, {"access_token": "a", "expires_in": 60, "id_token": token})
        if url.endswith("/auth/keys"):
            return _json_response(url, {"keys": [public | {"kid": "k1", "alg": "RS256"}]})
        return _json_response(url, {"error": "offline in tests"}, status=503)

    with mock.patch.object(requests.sessions.Session, "request", route):
        answer = client.post(
            "/accounts/apple/login/callback/",
            {"code": "c", "state": state, "user": json.dumps(form)},
        )
        return client.get(answer["Location"])


NAME = {"name": {"firstName": "Ada", "lastName": "Lovelace"}}


def test_new_customer_signs_up_with_apple(client, apple_app):
    signed = {"sub": "a-1", "email": "ada@shop.test", "email_verified": True}
    assert _sign_in(client, signed, NAME)["Location"] == "/en/account/dashboard/"
    user = SocialAccount.objects.get(uid="a-1").user
    assert (user.email, user.first_name) == ("ada@shop.test", "Ada")
    assert EmailAddress.objects.get(user=user).verified is True


def test_an_address_that_apple_did_not_sign_is_not_believed(client, apple_app):
    forged = NAME | {"email": "victim@shop.test", "email_verified": True, "sub": "a-9"}
    _sign_in(client, {"sub": "a-2"}, forged)
    assert not EmailAddress.objects.filter(email="victim@shop.test").exists()
    assert not SocialAccount.objects.filter(uid="a-9").exists()
