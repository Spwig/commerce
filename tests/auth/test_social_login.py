"""
Layer C: social sign-in (Google, Microsoft) through django-allauth.

HTTP is mocked at requests.Session.request with a URL router, so each
provider's own token exchange and claim parsing (email_verified, uid, profile
fields) runs for real; that parsing is exactly what allauth 65 rewrote.
Apple needs signed ES256 client secrets and JWKS; it is covered by the live
checklist (plan I1) rather than here.
"""

import json
from contextlib import contextmanager
from unittest import mock
from urllib.parse import parse_qs, urlparse

import pytest
import requests
from allauth.account.models import EmailAddress
from allauth.socialaccount.models import SocialAccount, SocialApp
from django.contrib.auth import get_user_model
from django.urls import resolve

from tests.auth.conftest import (
    MFA_AUTHENTICATE_URL,
    PASSWORD,
    _with_email,
    enable_totp,
    is_logged_in_as,
)
from tests.factories import UserFactory

User = get_user_model()


def _json_response(url, payload, status=200):
    resp = requests.models.Response()
    resp.status_code = status
    resp._content = json.dumps(payload).encode()
    resp.headers["Content-Type"] = "application/json"
    resp.url = url
    return resp


@contextmanager
def provider_http(profile):
    """Answer the provider's token and profile endpoints; refuse everything else."""

    def route(self, method, url, *args, **kwargs):
        if "oauth2.googleapis.com/token" in url or url.endswith("/oauth2/v2.0/token"):
            return _json_response(
                url, {"access_token": "at-123", "token_type": "Bearer", "expires_in": 3600}
            )
        if "googleapis.com/oauth2" in url and "userinfo" in url:
            return _json_response(url, profile)
        if url.startswith("https://graph.microsoft.com/v1.0/me"):
            return _json_response(url, profile)
        return _json_response(url, {"error": "offline in tests"}, status=503)

    with mock.patch.object(requests.sessions.Session, "request", route):
        yield


def _app(provider):
    app = SocialApp.objects.create(
        provider=provider, name=provider.title(), client_id=f"{provider}-client", secret="s3cret"
    )
    app.sites.add(1)
    return app


@pytest.fixture
def google_app(db):
    return _app("google")


@pytest.fixture
def microsoft_app(db):
    return _app("microsoft")


GOOGLE_PROFILE = {
    "id": "g-1001",
    "sub": "g-1001",
    "email": "social@shop.test",
    "email_verified": True,
    "verified_email": True,
    "name": "Social Person",
    "given_name": "Social",
    "family_name": "Person",
}

MICROSOFT_PROFILE = {
    "id": "ms-2002",
    "mail": "msuser@shop.test",
    "userPrincipalName": "msuser@shop.test",
    "displayName": "MS User",
    "givenName": "MS",
    "surname": "User",
}


def _start(client, provider):
    """POST the provider login (LOGIN_ON_GET is off) and return the address it opens."""
    resp = client.post(f"/accounts/{provider}/login/", {"process": "login"})
    assert resp.status_code == 200, resp  # not a redirect, see core.off_site
    return urlparse(resp.context["url"])


def _callback(client, provider, profile, state=None):
    authorize = _start(client, provider)
    state = state if state is not None else parse_qs(authorize.query)["state"][0]
    with provider_http(profile):
        return client.get(
            f"/accounts/{provider}/login/callback/", {"code": "auth-code", "state": state}
        )


# ---------------------------------------------------------------------------
# Start of the flow
# ---------------------------------------------------------------------------


def test_login_page_shows_only_configured_providers(client, google_app):
    page = client.get("/accounts/login/")
    assert page.status_code == 200
    assert b"/accounts/google/login/" in page.content
    assert b"/accounts/microsoft/login/" not in page.content


@pytest.mark.parametrize("provider", ["google", "microsoft", "apple"])
def test_provider_login_urls_resolve(provider):
    """The headless SDK's social-providers API hands out /accounts/<provider>/login/."""
    assert resolve(f"/accounts/{provider}/login/").url_name == f"{provider}_login"


def test_get_on_provider_login_shows_confirmation_not_redirect(client, google_app):
    resp = client.get("/accounts/google/login/")
    assert resp.status_code == 200
    assert b"<form" in resp.content


def test_google_authorize_redirect(client, google_app):
    url = _start(client, "google")
    q = parse_qs(url.query)
    assert url.netloc == "accounts.google.com"
    assert q["client_id"] == ["google-client"]
    assert q["redirect_uri"] == ["http://testserver/accounts/google/login/callback/"]
    assert {"email", "profile"} <= set(q["scope"][0].split())
    assert q["state"][0]


def test_microsoft_authorize_redirect_uses_common_tenant(client, microsoft_app):
    url = _start(client, "microsoft")
    assert url.netloc == "login.microsoftonline.com"
    assert url.path == "/common/oauth2/v2.0/authorize"
    assert parse_qs(url.query)["state"][0]


# ---------------------------------------------------------------------------
# Callback outcomes
# ---------------------------------------------------------------------------


def test_google_new_user_is_signed_up_and_signed_in(client, google_app):
    resp = _callback(client, "google", GOOGLE_PROFILE)
    assert resp.status_code == 302
    assert resp["Location"] == "/en/account/dashboard/"
    user = User.objects.get(email="social@shop.test")
    assert is_logged_in_as(client, user)
    assert SocialAccount.objects.filter(user=user, provider="google", uid="g-1001").exists()
    assert EmailAddress.objects.get(user=user, email="social@shop.test").verified is True


def test_google_unverified_email_stays_unverified(client, google_app):
    profile = {**GOOGLE_PROFILE, "email_verified": False, "verified_email": False}
    _callback(client, "google", profile)
    user = User.objects.get(email="social@shop.test")
    assert EmailAddress.objects.get(user=user, email="social@shop.test").verified is False


def test_microsoft_new_user_is_signed_up_and_signed_in(client, microsoft_app):
    resp = _callback(client, "microsoft", MICROSOFT_PROFILE)
    assert resp.status_code == 302
    user = User.objects.get(email="msuser@shop.test")
    assert is_logged_in_as(client, user)
    assert SocialAccount.objects.filter(user=user, provider="microsoft", uid="ms-2002").exists()


def test_social_email_matching_local_account_does_not_take_it_over(client, google_app):
    """
    SOCIALACCOUNT_EMAIL_AUTHENTICATION is off: a provider asserting the same
    email as an existing local account must not sign into that account.
    """
    local = _with_email(UserFactory(username="local", email="social@shop.test", password=PASSWORD))
    _callback(client, "google", GOOGLE_PROFILE)
    assert not is_logged_in_as(client, local)
    assert not SocialAccount.objects.filter(user=local).exists()
    assert User.objects.filter(email__iexact="social@shop.test").count() == 1


def test_returning_social_user_signs_in_to_linked_account(client, google_app):
    user = _with_email(UserFactory(username="linked", email="social@shop.test", password=PASSWORD))
    SocialAccount.objects.create(user=user, provider="google", uid="g-1001", extra_data={})
    resp = _callback(client, "google", GOOGLE_PROFILE)
    assert resp.status_code == 302
    assert is_logged_in_as(client, user)


def test_callback_with_forged_state_is_rejected(client, google_app):
    _callback(client, "google", GOOGLE_PROFILE, state="forged-state")
    assert "_auth_user_id" not in client.session
    assert not User.objects.filter(email="social@shop.test").exists()


def test_inactive_linked_user_cannot_sign_in(client, google_app):
    user = _with_email(
        UserFactory(username="off", email="social@shop.test", password=PASSWORD, is_active=False)
    )
    SocialAccount.objects.create(user=user, provider="google", uid="g-1001", extra_data={})
    _callback(client, "google", GOOGLE_PROFILE)
    assert "_auth_user_id" not in client.session


def test_social_sign_in_does_not_skip_2fa(client, google_app, auth_settings):
    staff = _with_email(
        UserFactory(username="sstaff", email="social@shop.test", password=PASSWORD, staff=True)
    )
    enable_totp(staff)
    SocialAccount.objects.create(user=staff, provider="google", uid="g-1001", extra_data={})
    resp = _callback(client, "google", GOOGLE_PROFILE)
    assert resp.status_code == 302
    assert resp["Location"].endswith(MFA_AUTHENTICATE_URL)
    assert "_auth_user_id" not in client.session


def test_social_providers_api_contract(client, google_app):
    """GET /api/accounts/social/providers/ (headless SDK getSocialProviders)."""
    from accounts.models import OAuthProviderSettings

    OAuthProviderSettings.objects.create(provider="google", enabled=True, display_name="Google")
    resp = client.get("/api/accounts/social/providers/")
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert body["providers"] == [
        {"provider": "google", "display_name": "Google", "login_url": "/accounts/google/login/"}
    ]
