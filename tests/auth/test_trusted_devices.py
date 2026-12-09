"""
Layer E: "Remember this device" for two-factor authentication.

One cookie and one validator (core.services.trusted_devices) serve the
storefront 2FA step, the admin 2FA page and MFAEnforcementMiddleware, so trust
set on one path is honoured on the others and every revocation applies to all.
"""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from core.models import TrustedDevice
from core.services.trusted_devices import TRUSTED_DEVICE_COOKIE
from tests.auth.conftest import (
    MFA_AUTHENTICATE_URL,
    MODEL_BACKEND,
    PASSWORD,
    TEST_TOTP_SECRET,
    _with_email,
    complete_mfa,
    enable_totp,
    forget_used_totp_codes,
    is_logged_in_as,
    password_login,
    prompted_for_2fa,
    totp_code,
)
from tests.factories import UserFactory


def _remember_via_storefront(client, user):
    password_login(client, user.email)
    resp = complete_mfa(client, totp_code(TEST_TOTP_SECRET), remember=True)
    assert is_logged_in_as(client, user)
    return resp


def _remember_via_admin(client, user):
    client.force_login(user, backend=MODEL_BACKEND)
    assert client.get("/en/admin/")["Location"] == reverse("admin:mfa_verify")
    resp = client.post(
        reverse("admin:mfa_verify"), {"code": totp_code(TEST_TOTP_SECRET), "trust_device": "on"}
    )
    assert resp.status_code == 302
    return resp


def _sign_out(client):
    """Log out but keep the browser's cookies (the trust cookie must survive)."""
    client.post("/accounts/logout/")
    forget_used_totp_codes()


def test_storefront_remember_device_sets_hardened_cookie(client, staff_totp, auth_settings):
    resp = _remember_via_storefront(client, staff_totp)
    cookie = resp.cookies[TRUSTED_DEVICE_COOKIE]
    assert cookie["httponly"]
    assert cookie["samesite"] == "Lax"
    assert int(cookie["max-age"]) == 30 * 24 * 60 * 60
    assert TrustedDevice.objects.filter(user=staff_totp, is_revoked=False).count() == 1


def test_storefront_remember_device_skips_2fa_next_sign_in(client, staff_totp, auth_settings):
    _remember_via_storefront(client, staff_totp)
    _sign_out(client)
    assert prompted_for_2fa(client, staff_totp) is False


def test_without_remember_device_2fa_is_asked_again(client, staff_totp, auth_settings):
    password_login(client, staff_totp.email)
    complete_mfa(client, totp_code(TEST_TOTP_SECRET))
    _sign_out(client)
    assert prompted_for_2fa(client, staff_totp) is True


def test_admin_trust_device_sets_cookie_and_skips_next_verification(
    client, staff_totp, auth_settings
):
    resp = _remember_via_admin(client, staff_totp)
    assert TRUSTED_DEVICE_COOKIE in resp.cookies
    assert TrustedDevice.objects.filter(user=staff_totp, is_revoked=False).count() == 1
    _sign_out(client)  # browser logout keeps cookies; Client.logout() would wipe them
    client.force_login(staff_totp, backend=MODEL_BACKEND)
    assert client.get("/en/admin/").status_code == 200


def test_storefront_trust_is_honoured_by_admin(client, staff_totp, auth_settings):
    _remember_via_storefront(client, staff_totp)
    _sign_out(client)  # browser logout keeps cookies; Client.logout() would wipe them
    client.force_login(staff_totp, backend=MODEL_BACKEND)  # e.g. Django admin login
    assert client.get("/en/admin/").status_code == 200


def test_admin_trust_is_honoured_by_storefront_sign_in(client, staff_totp, auth_settings):
    _remember_via_admin(client, staff_totp)
    _sign_out(client)
    assert prompted_for_2fa(client, staff_totp) is False


@pytest.mark.parametrize(
    "revoke",
    [
        pytest.param(lambda u: TrustedDevice.revoke_all_for_user(u, "test"), id="revoke-all"),
        pytest.param(
            lambda u: TrustedDevice.objects.filter(user=u).update(
                expires_at=timezone.now() - timedelta(minutes=1)
            ),
            id="expired",
        ),
    ],
)
def test_revoked_or_expired_device_asks_for_2fa_again(client, staff_totp, auth_settings, revoke):
    _remember_via_storefront(client, staff_totp)
    _sign_out(client)
    revoke(staff_totp)
    assert prompted_for_2fa(client, staff_totp) is True


def test_revoked_device_no_longer_satisfies_admin(client, staff_totp, auth_settings):
    _remember_via_storefront(client, staff_totp)
    _sign_out(client)  # browser logout keeps cookies; Client.logout() would wipe them
    TrustedDevice.revoke_all_for_user(staff_totp, "test")
    client.force_login(staff_totp, backend=MODEL_BACKEND)
    assert client.get("/en/admin/")["Location"] == reverse("admin:mfa_verify")


def test_revoke_all_button_on_staff_profile(client, staff_totp, auth_settings):
    _remember_via_admin(client, staff_totp)
    resp = client.post(reverse("admin:accounts_revoke_all_trusted_devices"))
    assert resp.status_code == 302
    assert not TrustedDevice.objects.filter(user=staff_totp, is_revoked=False).exists()


def test_trust_disabled_hides_option_and_ignores_existing_cookie(client, staff_totp, auth_settings):
    _remember_via_storefront(client, staff_totp)
    _sign_out(client)
    auth_settings.allow_trusted_devices = False
    auth_settings.save()
    assert prompted_for_2fa(client, staff_totp) is True
    page = client.get(MFA_AUTHENTICATE_URL)
    assert b'name="remember_device"' not in page.content


def test_remember_box_ignored_when_trust_disabled(client, staff_totp, auth_settings):
    auth_settings.allow_trusted_devices = False
    auth_settings.save()
    resp = _remember_via_storefront(client, staff_totp)
    assert TRUSTED_DEVICE_COOKIE not in resp.cookies
    assert not TrustedDevice.objects.filter(user=staff_totp).exists()


def test_trust_token_is_bound_to_its_user(client, staff_totp, auth_settings):
    other = _with_email(
        UserFactory(username="other", email="other@shop.test", password=PASSWORD, staff=True)
    )
    enable_totp(other)
    _remember_via_storefront(client, staff_totp)
    _sign_out(client)
    assert prompted_for_2fa(client, other) is True


def test_mobile_device_id_is_not_a_web_trust_cookie(client, staff_totp, auth_settings):
    """
    A mobile app's device id (not a secret: sent in X-Device-ID, stored in logs)
    must not work as a browser trust cookie on either 2FA path.
    """
    TrustedDevice.trust_device(staff_totp, device_id="ios-device-1234")
    client.cookies[TRUSTED_DEVICE_COOKIE] = "ios-device-1234"
    assert prompted_for_2fa(client, staff_totp) is True
    _sign_out(client)
    client.cookies[TRUSTED_DEVICE_COOKIE] = "ios-device-1234"
    client.force_login(staff_totp, backend=MODEL_BACKEND)
    assert client.get("/en/admin/")["Location"] == reverse("admin:mfa_verify")
    # ...while the mobile API's own check still recognises it
    assert TrustedDevice.is_device_trusted(staff_totp, "ios-device-1234") is not None
