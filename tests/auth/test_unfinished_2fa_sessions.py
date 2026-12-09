"""
A session that has only entered a password is signed out until 2FA is finished.

The admin sign-in form creates a full Django session from a password alone. For
an account with 2FA, only admin pages used to ask for the code, so that session
could turn 2FA off at /accounts/2fa/ or call the staff API. Now it is anonymous
everywhere except the admin 2FA page and the sign-out URLs.
"""

from unittest import mock

import pytest
from allauth.mfa.models import Authenticator
from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.test import Client
from django.urls import reverse

from core.middleware.mfa_enforcement import is_admin_url
from core.services.mfa_session import MFA_VERIFIED_SESSION_KEY
from tests.auth.conftest import (
    MFA_AUTHENTICATE_URL,
    MODEL_BACKEND,
    PASSWORD,
    TEST_TOTP_SECRET,
    complete_mfa,
    enable_totp,
    forget_used_totp_codes,
    password_login,
    reauthenticate,
    totp_code,
    wrong_code,
)
from tests.factories import UserFactory

ADMIN_LOGIN_URL = "/en/admin/login/"
STAFF_API_URLS = ["/api/admin/orders/", "/api/admin/staff/", "/api/admin/roles/"]
ACCOUNT_PAGE = "/en/account/dashboard/"


def _password_only_admin_session(user):
    """Sign in on the admin form with the password and stop at the 2FA page."""
    client = Client()
    resp = client.post(ADMIN_LOGIN_URL, {"username": user.username, "password": PASSWORD})
    assert resp.status_code == 302
    assert client.session.get("_auth_user_id") == str(user.pk)
    return client


def _finish_admin_2fa(client):
    resp = client.post(reverse("admin:mfa_verify"), {"code": totp_code(TEST_TOTP_SECRET)})
    assert resp.status_code == 302


def _allauth_commits():
    """
    Run allauth's on-commit callbacks during the request, as a real commit would.

    allauth 65 announces new authenticators from ``transaction.on_commit``, and the
    transaction around each test never commits. Other callbacks stay deferred.
    """
    defer = transaction.on_commit

    def on_commit(func, *args, **kwargs):
        if (getattr(func, "__module__", "") or "").startswith("allauth."):
            return func()
        return defer(func, *args, **kwargs)

    return mock.patch.object(transaction, "on_commit", on_commit)


def _is_signed_out(resp):
    """The response a signed-out visitor gets: a redirect to sign-in, or 401/403 from an API."""
    if resp.status_code in (401, 403):
        return True
    return resp.status_code == 302 and "/login/" in resp["Location"]


def test_password_only_session_cannot_turn_off_2fa(staff_totp, auth_settings):
    """The takeover this closes: password -> admin form -> re-enter password -> remove 2FA."""
    client = _password_only_admin_session(staff_totp)

    assert _is_signed_out(client.get("/accounts/2fa/"))
    assert _is_signed_out(client.post("/accounts/2fa/totp/deactivate/"))
    reauthenticate(client)
    assert _is_signed_out(client.post("/accounts/2fa/totp/deactivate/"))

    assert Authenticator.objects.filter(user=staff_totp, type=Authenticator.Type.TOTP).exists()
    assert client.get("/en/admin/")["Location"] == reverse("admin:mfa_verify")


@pytest.mark.parametrize("url", STAFF_API_URLS)
def test_password_only_session_cannot_use_staff_api(staff_totp, auth_settings, url):
    client = _password_only_admin_session(staff_totp)
    assert client.get(url).status_code in (401, 403)


@pytest.mark.parametrize("url", STAFF_API_URLS)
def test_finishing_2fa_on_the_admin_page_opens_the_staff_api(staff_totp, auth_settings, url):
    client = _password_only_admin_session(staff_totp)
    _finish_admin_2fa(client)
    assert client.get(url).status_code == 200


def test_password_only_session_is_signed_out_on_the_storefront(staff_totp, auth_settings):
    client = _password_only_admin_session(staff_totp)
    assert _is_signed_out(client.get(ACCOUNT_PAGE))
    _finish_admin_2fa(client)
    assert client.get(ACCOUNT_PAGE).status_code == 200


def test_password_only_session_can_still_sign_out(staff_totp, auth_settings):
    client = _password_only_admin_session(staff_totp)
    client.post("/accounts/logout/")
    assert "_auth_user_id" not in client.session


def test_signing_in_through_the_storefront_replaces_the_unfinished_session(
    staff_totp, auth_settings
):
    """An unfinished admin session must not block a normal sign-in in the same browser."""
    client = _password_only_admin_session(staff_totp)
    assert password_login(client, staff_totp.email)["Location"].startswith(MFA_AUTHENTICATE_URL)
    complete_mfa(client, totp_code(TEST_TOTP_SECRET))
    assert client.get("/api/admin/orders/").status_code == 200


def test_storefront_2fa_sign_in_is_complete(customer, auth_settings):
    enable_totp(customer)
    client = Client()
    password_login(client, customer.email)
    complete_mfa(client, totp_code(TEST_TOTP_SECRET))
    assert client.get(ACCOUNT_PAGE).status_code == 200


def test_trusted_device_session_is_not_signed_out(staff_totp, auth_settings):
    client = Client()
    password_login(client, staff_totp.email)
    complete_mfa(client, totp_code(TEST_TOTP_SECRET), remember=True)
    client.post("/accounts/logout/")

    # Password only, on the admin form; the trust cookie finishes 2FA.
    client.post(ADMIN_LOGIN_URL, {"username": staff_totp.username, "password": PASSWORD})
    assert client.get("/api/admin/orders/").status_code == 200
    assert client.session.get(MFA_VERIFIED_SESSION_KEY)


def test_accounts_without_2fa_are_unaffected(staff_user, customer, auth_settings):
    staff = Client()
    staff.post(ADMIN_LOGIN_URL, {"username": staff_user.username, "password": PASSWORD})
    assert staff.get("/api/admin/orders/").status_code == 200

    shopper = Client()
    password_login(shopper, customer.email)
    assert shopper.get(ACCOUNT_PAGE).status_code == 200


def test_turning_2fa_on_keeps_this_session_and_signs_out_the_others(customer, auth_settings):
    this_browser, other_browser = Client(), Client()
    for client in (this_browser, other_browser):
        password_login(client, customer.email)
        assert client.get(ACCOUNT_PAGE).status_code == 200

    reauthenticate(this_browser)
    page = this_browser.get("/accounts/2fa/totp/activate/")
    secret = page.context["form"].secret
    with _allauth_commits():
        resp = this_browser.post("/accounts/2fa/totp/activate/", {"code": totp_code(secret)})
    assert resp.status_code == 302
    assert Authenticator.objects.filter(user=customer, type=Authenticator.Type.TOTP).exists()

    assert this_browser.get(ACCOUNT_PAGE).status_code == 200
    assert _is_signed_out(other_browser.get(ACCOUNT_PAGE))


def test_finishing_2fa_does_not_verify_a_copied_session(staff_totp, auth_settings):
    """
    Someone with the password plants their unfinished session in the victim's browser.

    When the victim finishes 2FA there, the copy must not become signed in too.
    """
    for finish in ("admin page", "storefront"):
        forget_used_totp_codes()
        cache.clear()
        attacker = _password_only_admin_session(staff_totp)
        victim = Client()
        victim.cookies[settings.SESSION_COOKIE_NAME] = attacker.session.session_key

        if finish == "storefront":
            password_login(victim, staff_totp.email)
            complete_mfa(victim, totp_code(TEST_TOTP_SECRET))
        else:
            _finish_admin_2fa(victim)

        assert victim.get("/api/admin/orders/").status_code == 200, finish
        assert attacker.get("/api/admin/orders/").status_code in (401, 403), finish


def test_sign_in_works_over_another_accounts_unfinished_session(
    staff_totp, customer, auth_settings
):
    """Shared computer: staff stop at the admin 2FA page, then a customer signs in with 2FA."""
    client = _password_only_admin_session(staff_totp)
    enable_totp(customer)
    password_login(client, customer.email)
    complete_mfa(client, totp_code(TEST_TOTP_SECRET))
    assert client.get(ACCOUNT_PAGE).status_code == 200
    assert client.session["_auth_user_id"] == str(customer.pk)


def test_sso_sign_in_is_complete_for_customers_too(customer, auth_settings):
    """The identity provider did 2FA, so a local authenticator must not sign them out."""
    enable_totp(customer)
    client = Client()
    client.force_login(customer, backend="enterprise_sso.backends.SpwigOIDCBackend")
    assert client.get(ACCOUNT_PAGE).status_code == 200


def test_one_account_cannot_use_up_a_colleagues_attempts(staff_totp, auth_settings):
    """Per-IP attempts are only counted while the account is under its own limit."""
    colleague = UserFactory(
        username="colleague", email="colleague@shop.test", password=PASSWORD, staff=True
    )
    enable_totp(colleague)
    noisy = _password_only_admin_session(staff_totp)
    for _ in range(25):
        noisy.post(reverse("admin:mfa_verify"), {"code": wrong_code(TEST_TOTP_SECRET)})
    _finish_admin_2fa(_password_only_admin_session(colleague))


def test_force_login_without_2fa_proof_is_signed_out(staff_totp, auth_settings):
    """Any code path that signs a 2FA account in without proof is covered, not just known forms."""
    client = Client()
    client.force_login(staff_totp, backend=MODEL_BACKEND)
    assert client.get("/api/admin/orders/").status_code in (401, 403)
    assert _is_signed_out(client.get(ACCOUNT_PAGE))


@pytest.mark.parametrize(
    "path,expected",
    [
        ("/admin/", True),
        ("/en/admin/orders/", True),
        ("/zh-hans/admin/login/", True),
        ("/api/admin/orders/", False),  # looks like a language prefix, is the staff API
        ("/xyz/admin/", False),  # not one of the store's languages
        ("/EN/admin/", False),  # enforcement does not match it, so the gate must
        ("/en/administrator/", False),
        ("/accounts/2fa/", False),
        ("/en/account/admin/", False),
    ],
)
def test_only_real_admin_pages_skip_the_gate(path, expected):
    assert is_admin_url(path) is expected
