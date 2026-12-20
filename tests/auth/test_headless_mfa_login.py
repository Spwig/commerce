"""
Headless sign-in (/api/accounts/login/) for accounts with 2FA is two steps.

The password returns a short-lived challenge instead of a session and token;
/api/accounts/login/2fa/ takes the challenge and a code. API tokens issued for
a password alone stop working when an account gets 2FA, and tokens issued by the
POS sign-in (password only) work on the POS API only.
"""

import importlib
from unittest import mock

import pytest
from allauth.mfa.models import Authenticator
from django.apps import apps
from django.core import signing
from django.test import Client
from rest_framework.authtoken.models import Token

from accounts.services import headless_login
from tests.auth.conftest import (
    PASSWORD,
    TEST_TOTP_SECRET,
    activate_recovery_codes,
    enable_totp,
    forget_used_totp_codes,
    totp_code,
    wrong_code,
)

LOGIN = "/api/accounts/login/"
LOGIN_2FA = "/api/accounts/login/2fa/"
PROFILE = "/api/accounts/profile/"
STAFF_API = "/api/admin/orders/"
POS_LOGIN = "/api/pos/auth/login/"


def _post(client, url, data, **extra):
    return client.post(url, data, content_type="application/json", **extra)


def _password_step(client, user, password=PASSWORD):
    return _post(client, LOGIN, {"username": user.username, "password": password})


def _challenge(client, user):
    resp = _password_step(client, user)
    assert resp.status_code == 403, resp.content
    return resp.json()["mfa_token"]


def _code_step(client, mfa_token, code):
    return _post(client, LOGIN_2FA, {"mfa_token": mfa_token, "code": code})


def _with_token(url, token):
    return Client().get(url, HTTP_AUTHORIZATION=f"Token {token}")


@pytest.fixture
def customer_totp(customer):
    enable_totp(customer)
    customer.recovery_codes = activate_recovery_codes(customer)
    return customer


# --- the password step ------------------------------------------------------


def test_password_alone_returns_a_challenge_not_a_sign_in(client, customer_totp):
    resp = _password_step(client, customer_totp)

    assert resp.status_code == 403
    body = resp.json()
    assert body["success"] is False
    assert body["code"] == "mfa_required"
    assert body["mfa_token"]
    assert body["methods"] == ["totp", "recovery_codes"]
    assert body["expires_in"] == headless_login.CHALLENGE_MAX_AGE
    assert "data" not in body
    assert "_auth_user_id" not in client.session
    assert not Token.objects.filter(user=customer_totp).exists()


def test_wrong_password_gives_no_challenge(client, customer_totp):
    resp = _password_step(client, customer_totp, password="not-it")
    assert resp.status_code == 400
    assert "mfa_token" not in resp.json()


def test_accounts_without_2fa_sign_in_with_the_password(client, customer):
    resp = _password_step(client, customer)
    assert resp.status_code == 200
    assert resp.json()["data"]["token"] == Token.objects.get(user=customer).key


# --- the code step ----------------------------------------------------------


def test_code_finishes_the_sign_in(client, customer_totp):
    resp = _code_step(client, _challenge(client, customer_totp), totp_code(TEST_TOTP_SECRET))

    assert resp.status_code == 200, resp.content
    data = resp.json()["data"]
    assert data["user"]["email"] == customer_totp.email
    assert _with_token(PROFILE, data["token"]).status_code == 200
    # The session is complete too, not left waiting for 2FA.
    assert client.get(PROFILE).status_code == 200


def test_recovery_code_finishes_the_sign_in_once(client, customer_totp):
    code = customer_totp.recovery_codes[0]
    assert _code_step(client, _challenge(client, customer_totp), code).status_code == 200

    again = Client()
    assert _code_step(again, _challenge(again, customer_totp), code).status_code == 400


def test_wrong_code_can_be_retried_with_the_same_challenge(client, customer_totp):
    challenge = _challenge(client, customer_totp)
    bad = _code_step(client, challenge, wrong_code(TEST_TOTP_SECRET))
    assert bad.status_code == 400
    assert bad.json()["code"] == "invalid_code"
    assert "_auth_user_id" not in client.session

    assert _code_step(client, challenge, totp_code(TEST_TOTP_SECRET)).status_code == 200


def test_code_attempts_are_limited_per_account(client, customer_totp):
    challenge = _challenge(client, customer_totp)
    statuses = [
        _code_step(client, challenge, wrong_code(TEST_TOTP_SECRET)).status_code for _ in range(6)
    ]
    assert statuses[-1] == 429
    # Even the right code is refused until the limit resets.
    assert _code_step(client, challenge, totp_code(TEST_TOTP_SECRET)).status_code == 429


# --- the challenge ----------------------------------------------------------


def test_challenge_signs_in_at_most_once(client, customer_totp):
    challenge = _challenge(client, customer_totp)
    assert _code_step(client, challenge, totp_code(TEST_TOTP_SECRET)).status_code == 200

    forget_used_totp_codes()
    again = _code_step(Client(), challenge, totp_code(TEST_TOTP_SECRET))
    assert again.status_code == 400
    assert again.json()["code"] == "mfa_token_invalid"


def test_challenge_expires(client, customer_totp):
    challenge = _challenge(client, customer_totp)
    with mock.patch.object(headless_login, "CHALLENGE_MAX_AGE", -1):
        resp = _code_step(client, challenge, totp_code(TEST_TOTP_SECRET))
    assert resp.status_code == 400
    assert resp.json()["code"] == "mfa_token_invalid"


def test_challenge_stops_working_when_the_password_changes(client, customer_totp):
    challenge = _challenge(client, customer_totp)
    customer_totp.set_password("Changed-pw!99")
    customer_totp.save()
    resp = _code_step(client, challenge, totp_code(TEST_TOTP_SECRET))
    assert resp.json()["code"] == "mfa_token_invalid"


def test_challenge_is_refused_for_a_deactivated_account(client, customer_totp):
    challenge = _challenge(client, customer_totp)
    customer_totp.is_active = False
    customer_totp.save()
    assert _code_step(client, challenge, totp_code(TEST_TOTP_SECRET)).status_code == 400


@pytest.mark.parametrize(
    "payload,salt",
    [
        (None, None),
        ({"u": 1, "p": "", "n": "x"}, "some-other-purpose"),
        (["not", "a", "dict"], headless_login.CHALLENGE_SALT),
    ],
    ids=["garbage", "signed-for-something-else", "wrong-shape"],
)
def test_forged_challenges_are_refused(client, customer_totp, payload, salt):
    # Signed here, not in the parameters: signatures carry the time, and test names
    # must be the same in every parallel worker.
    forged = signing.dumps(payload, salt=salt) if payload else "garbage"
    resp = _code_step(client, forged, totp_code(TEST_TOTP_SECRET))
    assert resp.status_code == 400
    assert resp.json()["code"] == "mfa_token_invalid"


def test_missing_fields_are_reported(client, db):
    resp = _post(client, LOGIN_2FA, {})
    assert resp.status_code == 400
    assert set(resp.json()["errors"]) == {"mfa_token", "code"}


# --- staff: the API token and the staff API ---------------------------------


def test_staff_password_alone_does_not_reach_the_staff_api(client, staff_totp, auth_settings):
    _password_step(client, staff_totp)
    assert client.get(STAFF_API).status_code in (401, 403)
    assert not Token.objects.filter(user=staff_totp).exists()


def test_staff_storefront_token_does_not_reach_the_staff_api(client, staff_totp, auth_settings):
    """Even after 2FA, the storefront token is for the storefront API only: the
    Merchant app API takes the app's own sign-in."""
    resp = _code_step(client, _challenge(client, staff_totp), totp_code(TEST_TOTP_SECRET))
    token = resp.json()["data"]["token"]
    assert _with_token(PROFILE, token).status_code == 200
    assert _with_token(STAFF_API, token).status_code in (401, 403)


# --- tokens issued before the account had 2FA -------------------------------


def test_turning_2fa_on_revokes_the_password_only_token(client, customer):
    token = _password_step(client, customer).json()["data"]["token"]
    assert _with_token(PROFILE, token).status_code == 200

    enable_totp(customer)
    assert _with_token(PROFILE, token).status_code in (401, 403)


@pytest.mark.parametrize("stale", ["Token", "Bearer"])
def test_sign_in_works_while_the_client_still_sends_a_revoked_token(client, customer_totp, stale):
    """The SDK sends its stored token on every call, including these two."""
    old = {"HTTP_AUTHORIZATION": f"{stale} {'0' * 40}"}
    credentials = {"username": customer_totp.username, "password": PASSWORD}
    resp = _post(client, LOGIN, credentials, **old)
    assert resp.status_code == 403
    code = {"mfa_token": resp.json()["mfa_token"], "code": totp_code(TEST_TOTP_SECRET)}
    assert _post(client, LOGIN_2FA, code, **old).status_code == 200


def test_new_recovery_codes_keep_the_token(client, customer_totp):
    resp = _code_step(client, _challenge(client, customer_totp), totp_code(TEST_TOTP_SECRET))
    token = resp.json()["data"]["token"]

    Authenticator.objects.filter(
        user=customer_totp, type=Authenticator.Type.RECOVERY_CODES
    ).delete()
    activate_recovery_codes(customer_totp)
    assert _with_token(PROFILE, token).status_code == 200


def test_migration_revokes_existing_tokens_of_2fa_accounts_only(customer_totp, staff_user):
    """Tokens handed out before the fix cannot be told apart from stolen-password ones."""
    Token.objects.create(user=customer_totp)
    Token.objects.create(user=staff_user)
    migration = importlib.import_module(
        "accounts.migrations.0003_revoke_api_tokens_of_2fa_accounts"
    )
    migration.revoke_tokens(apps, None)
    assert list(Token.objects.values_list("user_id", flat=True)) == [staff_user.pk]


# --- POS sign-in tokens -----------------------------------------------------


@pytest.fixture
def pos_tokens(staff_totp, auth_settings):
    # The till asks for the code as well (reported by a researcher in 1.9.1)
    data = {"email": staff_totp.email, "password": PASSWORD}
    assert _post(Client(), POS_LOGIN, data).status_code == 403
    resp = _post(Client(), POS_LOGIN, {**data, "code": totp_code(TEST_TOTP_SECRET)})
    assert resp.status_code == 200, resp.content
    return resp.json()


def _bearer(url, token):
    return Client().get(url, HTTP_AUTHORIZATION=f"Bearer {token}")


@pytest.mark.parametrize("url", [STAFF_API, "/api/admin/staff/", "/api/admin/auth/profile/"])
def test_pos_token_is_refused_by_the_staff_api(pos_tokens, url):
    assert _bearer(url, pos_tokens["access_token"]).status_code in (401, 403)


def test_pos_token_works_on_the_pos_api(pos_tokens):
    assert _bearer("/api/pos/categories/", pos_tokens["access_token"]).status_code == 200


def test_refreshing_a_pos_token_does_not_widen_it(pos_tokens):
    """The till's own route keeps it a till token; the Merchant app's refuses it."""
    resp = _post(Client(), "/api/pos/auth/refresh/", {"refresh_token": pos_tokens["refresh_token"]})
    assert resp.status_code == 200, resp.content
    tokens = resp.json()
    assert _bearer(STAFF_API, tokens["access_token"]).status_code in (401, 403)
    assert _bearer("/api/pos/categories/", tokens["access_token"]).status_code == 200

    refresh = {"refresh_token": pos_tokens["refresh_token"]}
    assert _post(Client(), "/api/admin/auth/refresh/", refresh).status_code == 401


# --- the mobile admin app ---------------------------------------------------

MOBILE_LOGIN = "/api/admin/auth/login/"
MOBILE_2FA = "/api/admin/auth/verify-2fa/"
MOBILE_REFRESH = "/api/admin/auth/refresh/"
DEVICE = "3f0c9f5e-6a53-4c0e-9d0e-2f6b1d0a7c11"


def _mobile_password_step(user, **extra):
    data = {"email": user.email, "password": PASSWORD, "device_id": DEVICE, "device_name": "Phone"}
    return _post(Client(), MOBILE_LOGIN, data, **extra)


def _pending_token(resp):
    body = resp.json()
    return (body.get("data") or body)["pending_token"]


def test_mobile_code_guesses_are_limited_per_account(staff_totp, auth_settings):
    """Each address has its own throttle bucket, so the account needs its own limit."""
    pending = _pending_token(_mobile_password_step(staff_totp))

    def guess(code, i):
        data = {"pending_token": pending, "code": code, "device_id": DEVICE}
        return _post(Client(REMOTE_ADDR=f"198.51.100.{i}"), MOBILE_2FA, data).status_code

    assert [guess(wrong_code(TEST_TOTP_SECRET), i) for i in range(5)] == [400] * 5
    assert guess(wrong_code(TEST_TOTP_SECRET), 50) == 429
    assert guess(totp_code(TEST_TOTP_SECRET), 51) == 429


def test_code_attempts_are_shared_between_sign_in_routes(client, staff_totp, auth_settings):
    challenge = _challenge(client, staff_totp)
    for _ in range(5):
        _code_step(client, challenge, wrong_code(TEST_TOTP_SECRET))

    pending = _pending_token(_mobile_password_step(staff_totp))
    data = {"pending_token": pending, "code": totp_code(TEST_TOTP_SECRET), "device_id": DEVICE}
    assert _post(Client(), MOBILE_2FA, data).status_code == 429


def test_turning_2fa_on_revokes_mobile_app_and_till_tokens(staff_user, auth_settings):
    tokens = _mobile_password_step(staff_user).json()["data"]["tokens"]
    pos = _post(Client(), POS_LOGIN, {"email": staff_user.email, "password": PASSWORD}).json()
    assert _bearer(STAFF_API, tokens["access_token"]).status_code == 200

    enable_totp(staff_user)
    assert _bearer(STAFF_API, tokens["access_token"]).status_code in (401, 403)
    refresh = {"refresh_token": tokens["refresh_token"], "device_id": DEVICE}
    assert _post(Client(), MOBILE_REFRESH, refresh).status_code == 401
    # The till asks for the code too since 1.9.2, so its old session ends as well
    assert _bearer("/api/pos/categories/", pos["access_token"]).status_code in (401, 403)
