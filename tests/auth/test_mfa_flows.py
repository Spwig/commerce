"""
Layer D: two-factor authentication through django-allauth.

TOTP enrolment, sign-in with TOTP and recovery codes, replay protection,
rate limiting, deactivation and the pages merchants and customers see.
This is the highest-risk area of the allauth 65 upgrade.
"""

import pytest
from allauth.account.models import EmailAddress
from allauth.mfa.models import Authenticator
from django.urls import NoReverseMatch, reverse

from core.models import TrustedDevice
from tests.auth.conftest import (
    ALLAUTH_65,
    MFA_AUTHENTICATE_URL,
    MODEL_BACKEND,
    TEST_TOTP_SECRET,
    complete_mfa,
    forget_used_totp_codes,
    is_logged_in_as,
    password_login,
    reauthenticate,
    totp_code,
    unused_recovery_codes,
    wrong_code,
)

ACTIVATE_URL = "/accounts/2fa/totp/activate/"
DEACTIVATE_URL = "/accounts/2fa/totp/deactivate/"


def _sign_in_with_totp(client, user):
    resp = password_login(client, user.email)
    assert resp.status_code == 302 and resp["Location"].endswith(MFA_AUTHENTICATE_URL)
    resp = complete_mfa(client, totp_code(TEST_TOTP_SECRET))
    assert is_logged_in_as(client, user), resp
    return resp


def _activate(client):
    """Reauthenticate, GET the activation page, then POST the code for the secret it issued."""
    reauthenticate(client)
    page = client.get(ACTIVATE_URL)
    secret = client.session.get("mfa.totp.secret")
    code = totp_code(secret) if secret else "000000"
    return page, client.post(ACTIVATE_URL, {"code": code})


# ---------------------------------------------------------------------------
# Enrolment
# ---------------------------------------------------------------------------


def test_totp_activation_requires_recent_authentication(client, staff_user):
    client.force_login(
        staff_user, backend=MODEL_BACKEND
    )  # no fresh authentication record in the session
    resp = client.get(ACTIVATE_URL)
    assert resp.status_code == 302
    assert "/reauthenticate/" in resp["Location"]


def test_totp_activation_enables_2fa_and_issues_recovery_codes(client, staff_user):
    password_login(client, staff_user.email)
    page, resp = _activate(client)
    assert page.status_code == 200
    assert resp.status_code == 302
    assert Authenticator.objects.filter(user=staff_user, type=Authenticator.Type.TOTP).exists()
    assert Authenticator.objects.filter(
        user=staff_user, type=Authenticator.Type.RECOVERY_CODES
    ).exists()


def test_totp_activation_rejects_wrong_code(client, staff_user):
    password_login(client, staff_user.email)
    reauthenticate(client)
    client.get(ACTIVATE_URL)
    resp = client.post(ACTIVATE_URL, {"code": wrong_code(client.session["mfa.totp.secret"])})
    assert resp.status_code == 200
    assert not Authenticator.objects.filter(user=staff_user).exists()


def test_totp_activation_blocked_when_primary_email_unverified(client, customer_unverified):
    password_login(client, customer_unverified.email)
    _page, _resp = _activate(client)
    assert not Authenticator.objects.filter(user=customer_unverified).exists()


def test_totp_activation_allowed_when_only_a_secondary_email_is_unverified(client, customer):
    """
    Plan N1. Our ActivateTOTPForm only requires the PRIMARY email to be verified.

    allauth 65 moved its own "every email verified" check into the activation
    view, which silently overrides our form. With 2FA "required" for staff this
    becomes an admin lockout (see test_required_enforcement_is_completable).
    """
    EmailAddress.objects.create(user=customer, email="old@shop.test", verified=False)
    password_login(client, customer.email)
    page, resp = _activate(client)
    assert page.status_code == 200
    assert resp.status_code == 302
    assert Authenticator.objects.filter(user=customer, type=Authenticator.Type.TOTP).exists()


@pytest.mark.skipif(not ALLAUTH_65, reason="allauth 0.63 also accepted the original sign-in")
def test_2fa_management_needs_an_explicit_reauthentication(client, staff_user):
    """allauth 65: a fresh sign-in is not enough to add or remove 2FA; confirm the password."""
    password_login(client, staff_user.email)
    resp = client.get(ACTIVATE_URL)
    assert resp.status_code == 302
    assert resp["Location"].startswith("/accounts/reauthenticate/")
    reauthenticate(client)
    assert client.get(ACTIVATE_URL).status_code == 200


@pytest.mark.skipif(not ALLAUTH_65, reason="activation rate limit is new in allauth 65")
def test_totp_activation_attempts_are_rate_limited(client, staff_user):
    password_login(client, staff_user.email)
    reauthenticate(client)
    client.get(ACTIVATE_URL)
    secret = client.session["mfa.totp.secret"]
    for _ in range(5):
        client.post(ACTIVATE_URL, {"code": wrong_code(secret)})
    client.post(ACTIVATE_URL, {"code": totp_code(secret)})
    assert not Authenticator.objects.filter(user=staff_user).exists()


# ---------------------------------------------------------------------------
# Sign in
# ---------------------------------------------------------------------------


def test_password_step_routes_2fa_users_to_our_authenticate_view(client, staff_totp):
    resp = password_login(client, staff_totp.email)
    assert resp.status_code == 302
    assert resp["Location"].endswith(MFA_AUTHENTICATE_URL)
    assert "_auth_user_id" not in client.session
    page = client.get(MFA_AUTHENTICATE_URL)
    assert page.status_code == 200
    assert b'name="code"' in page.content
    assert reverse("account_login").encode() in page.content  # Cancel link


def test_valid_totp_completes_sign_in(client, staff_totp, auth_settings):
    resp = _sign_in_with_totp(client, staff_totp)
    assert resp.status_code == 302
    assert resp["Location"] == "/en/admin/"


def test_wrong_totp_keeps_user_signed_out(client, staff_totp):
    password_login(client, staff_totp.email)
    resp = complete_mfa(client, wrong_code(TEST_TOTP_SECRET))
    assert resp.status_code == 200
    assert "_auth_user_id" not in client.session


def test_mfa_sign_in_attempts_are_rate_limited(client, staff_totp):
    password_login(client, staff_totp.email)
    for _ in range(5):
        complete_mfa(client, wrong_code(TEST_TOTP_SECRET))
    complete_mfa(client, totp_code(TEST_TOTP_SECRET))
    assert "_auth_user_id" not in client.session


def test_totp_code_cannot_be_replayed(client, staff_totp, auth_settings):
    code = totp_code(TEST_TOTP_SECRET)
    password_login(client, staff_totp.email)
    complete_mfa(client, code)
    assert is_logged_in_as(client, staff_totp)
    client.post("/accounts/logout/")
    password_login(client, staff_totp.email)
    complete_mfa(client, code)
    assert "_auth_user_id" not in client.session


def test_authenticate_page_without_pending_login_redirects_to_login(client):
    resp = client.get(MFA_AUTHENTICATE_URL)
    assert resp.status_code == 302
    assert resp["Location"] == reverse("account_login")


def test_abandoned_2fa_step_grants_no_access(client, staff_totp):
    password_login(client, staff_totp.email)
    assert client.get("/en/account/dashboard/").status_code == 302
    admin = client.get("/en/admin/")
    assert admin.status_code == 302
    assert "/admin/login/" in admin["Location"]
    assert "_auth_user_id" not in client.session


# ---------------------------------------------------------------------------
# Recovery codes
# ---------------------------------------------------------------------------


def test_recovery_code_signs_in_exactly_once(client, staff_totp, auth_settings):
    code = staff_totp.recovery_codes[0]
    password_login(client, staff_totp.email)
    complete_mfa(client, code)
    assert is_logged_in_as(client, staff_totp)
    assert code not in unused_recovery_codes(staff_totp)

    client.post("/accounts/logout/")
    password_login(client, staff_totp.email)
    complete_mfa(client, code)
    assert "_auth_user_id" not in client.session


def test_regenerating_recovery_codes_invalidates_the_old_set(client, staff_totp, auth_settings):
    old = set(staff_totp.recovery_codes)
    _sign_in_with_totp(client, staff_totp)
    reauthenticate(client)
    resp = client.post("/accounts/2fa/recovery-codes/generate/")
    assert resp.status_code == 302
    assert old.isdisjoint(unused_recovery_codes(staff_totp))


def test_recovery_codes_download(client, staff_totp, auth_settings):
    _sign_in_with_totp(client, staff_totp)
    reauthenticate(client)
    resp = client.get("/accounts/2fa/recovery-codes/download/")
    assert resp.status_code == 200
    body = resp.content.decode()
    assert all(c in body for c in unused_recovery_codes(staff_totp))


# ---------------------------------------------------------------------------
# Deactivation and pages
# ---------------------------------------------------------------------------


def test_deactivating_totp_disables_2fa_and_revokes_trusted_devices(
    client, staff_totp, auth_settings, rf
):
    TrustedDevice.create_trusted_device(user=staff_totp, request=rf.get("/"), duration_days=30)
    _sign_in_with_totp(client, staff_totp)
    reauthenticate(client)
    resp = client.post(DEACTIVATE_URL)
    assert resp.status_code == 302
    assert not Authenticator.objects.filter(user=staff_totp, type=Authenticator.Type.TOTP).exists()
    assert not TrustedDevice.objects.filter(user=staff_totp, is_revoked=False).exists()


@pytest.mark.parametrize(
    "url",
    [
        "/accounts/2fa/",
        "/accounts/2fa/recovery-codes/",
        DEACTIVATE_URL,
        "/accounts/email/",
        "/accounts/password/change/",
    ],
)
def test_account_and_mfa_pages_render(client, staff_totp, auth_settings, url):
    _sign_in_with_totp(client, staff_totp)
    reauthenticate(client)
    resp = client.get(url)
    assert resp.status_code == 200, (url, resp.status_code, resp.get("Location"))


def test_webauthn_is_not_exposed():
    for name in ("mfa_add_webauthn", "mfa_list_webauthn", "mfa_login_webauthn"):
        with pytest.raises(NoReverseMatch):
            reverse(name)


def test_second_sign_in_in_same_window_needs_a_fresh_code(client, staff_totp, auth_settings):
    """Helper sanity: forgetting replay markers lets a test sign in twice in one window."""
    _sign_in_with_totp(client, staff_totp)
    client.post("/accounts/logout/")
    forget_used_totp_codes()
    _sign_in_with_totp(client, staff_totp)
