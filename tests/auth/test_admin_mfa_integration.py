"""
Layer F: how the admin, its 2FA page and MFAEnforcementMiddleware fit with allauth.

Staff can arrive through allauth's login (with its 2FA step) or Django's admin
login (2FA enforced afterwards by the middleware and admin:mfa_verify). Both
must end in the same place, and the enforcement policy must always leave a
completable path to setting up 2FA.
"""

from datetime import timedelta
from unittest import mock

import pytest
from allauth.account.models import EmailAddress
from allauth.mfa.models import Authenticator
from django.urls import get_resolver, reverse
from django.utils import timezone

from core.middleware.mfa_enforcement import ADMIN_PATH_RE
from tests.auth.conftest import (
    MODEL_BACKEND,
    PASSWORD,
    TEST_TOTP_SECRET,
    complete_mfa,
    password_login,
    reauthenticate,
    totp_code,
    wrong_code,
)

ADMIN_LOGIN_URL = "/en/admin/login/"


def _admin_login(client, user, password=PASSWORD):
    return client.post(ADMIN_LOGIN_URL, {"username": user.username, "password": password})


def test_django_admin_login_then_mfa_verify(client, staff_totp, auth_settings):
    resp = _admin_login(client, staff_totp)
    assert resp.status_code == 302
    resp = client.get("/en/admin/")
    assert resp.status_code == 302
    assert resp["Location"] == reverse("admin:mfa_verify")

    bad = client.post(reverse("admin:mfa_verify"), {"code": wrong_code(TEST_TOTP_SECRET)})
    assert bad.status_code == 200
    assert client.get("/en/admin/").status_code == 302

    good = client.post(reverse("admin:mfa_verify"), {"code": totp_code(TEST_TOTP_SECRET)})
    assert good.status_code == 302
    assert good["Location"] == "/en/admin/"
    assert client.get("/en/admin/").status_code == 200


def test_storefront_2fa_satisfies_admin_middleware(client, staff_totp, auth_settings):
    password_login(client, staff_totp.email)
    complete_mfa(client, totp_code(TEST_TOTP_SECRET))
    assert client.get("/en/admin/").status_code == 200


def test_admin_mfa_verify_is_rate_limited(client, staff_totp, auth_settings):
    """Plan N9: the 6-digit code on admin:mfa_verify must not be brute-forceable."""
    client.force_login(staff_totp, backend=MODEL_BACKEND)
    for _ in range(5):
        client.post(reverse("admin:mfa_verify"), {"code": wrong_code(TEST_TOTP_SECRET)})
    resp = client.post(reverse("admin:mfa_verify"), {"code": totp_code(TEST_TOTP_SECRET)})
    assert resp.status_code == 429
    assert client.get("/en/admin/").status_code == 302


def test_admin_mfa_verify_rejects_reused_code(client, staff_totp, auth_settings):
    code = totp_code(TEST_TOTP_SECRET)
    password_login(client, staff_totp.email)
    complete_mfa(client, code)  # code consumed on the storefront path
    client.logout()
    client.force_login(staff_totp, backend=MODEL_BACKEND)
    resp = client.post(reverse("admin:mfa_verify"), {"code": code})
    assert resp.status_code == 200
    assert client.get("/en/admin/").status_code == 302


def test_admin_login_page_rate_limit(client, staff_user):
    # Attempts are counted per minute. Stop the clock, so that a new minute cannot
    # start halfway through and reset the count.
    with mock.patch("django_ratelimit.core.time", mock.Mock(time=lambda: 1_800_000_000)):
        for _ in range(5):
            _admin_login(client, staff_user, password="not-the-password")
        assert _admin_login(client, staff_user, password="not-the-password").status_code == 429


def _enforce(auth_settings, level, enforced_days_ago=0, grace_days=7):
    auth_settings.staff_2fa_enforcement = level
    auth_settings.staff_2fa_grace_period_days = grace_days
    auth_settings.staff_2fa_enforcement_date = timezone.now() - timedelta(days=enforced_days_ago)
    auth_settings.save()


def _joined_long_ago(user):
    user.date_joined = timezone.now() - timedelta(days=365)
    user.save(update_fields=["date_joined"])


@pytest.mark.parametrize(
    "level,days_ago,expect_redirect",
    [
        ("disabled", 0, False),
        ("recommended", 0, False),
        ("required", 0, False),  # inside the grace period
        ("required", 30, True),  # grace period over
    ],
)
def test_staff_2fa_enforcement_levels(
    client, staff_user, auth_settings, level, days_ago, expect_redirect
):
    _joined_long_ago(staff_user)
    _enforce(auth_settings, level, enforced_days_ago=days_ago)
    client.force_login(staff_user, backend=MODEL_BACKEND)
    resp = client.get("/en/admin/")
    if expect_redirect:
        assert resp.status_code == 302
        assert resp["Location"].startswith(reverse("mfa_activate_totp"))
        assert "next=/en/admin/" in resp["Location"]
    else:
        assert resp.status_code == 200


def test_required_enforcement_is_completable_with_unverified_secondary_email(
    client, staff_user, auth_settings
):
    """
    Plan N1 end to end: grace period over, primary verified, an old secondary
    email unverified. The staff member must be able to set up 2FA rather than
    bounce between admin and an activation page that refuses them.
    """
    EmailAddress.objects.create(user=staff_user, email="old@shop.test", verified=False)
    _joined_long_ago(staff_user)
    _enforce(auth_settings, "required", enforced_days_ago=30)

    password_login(client, staff_user.email)
    to_setup = client.get("/en/admin/")
    assert to_setup["Location"].startswith(reverse("mfa_activate_totp"))
    reauthenticate(client)
    page = client.get(to_setup["Location"])
    assert page.status_code == 200
    secret = client.session["mfa.totp.secret"]
    client.post(reverse("mfa_activate_totp"), {"code": totp_code(secret)})
    assert Authenticator.objects.filter(user=staff_user, type=Authenticator.Type.TOTP).exists()
    after = client.get("/en/admin/")
    assert "/2fa/totp/activate/" not in after.get("Location", "")


def test_no_allauth_route_is_an_admin_path():
    """MFAEnforcementMiddleware only acts on admin paths, so no allauth page can loop."""
    from accounts.urls import allauth_urlpatterns

    def walk(patterns, prefix):
        for p in patterns:
            route = prefix + str(p.pattern)
            if hasattr(p, "url_patterns"):
                yield from walk(p.url_patterns, route)
            else:
                yield route

    routes = list(walk(allauth_urlpatterns, "/accounts/"))
    assert routes and all(ADMIN_PATH_RE.match(r) is None for r in routes)
    assert get_resolver()  # urlconf loads


def test_staff_profile_shows_2fa_and_trusted_devices(client, staff_totp, auth_settings):
    password_login(client, staff_totp.email)
    complete_mfa(client, totp_code(TEST_TOTP_SECRET), remember=True)
    resp = client.get(reverse("admin:accounts_staff_profile"))
    assert resp.status_code == 200
    assert resp.context["trusted_device_count"] == 1


def test_user_changelist_renders(client, staff_totp, auth_settings):
    password_login(client, staff_totp.email)
    complete_mfa(client, totp_code(TEST_TOTP_SECRET))
    assert client.get(reverse("admin:auth_user_changelist")).status_code == 200


def test_sso_sign_in_counts_as_2fa_verified(client, staff_totp, auth_settings):
    """
    Policy pin: enterprise SSO sign-ins skip Spwig's admin 2FA (the identity
    provider is trusted to enforce MFA). See enterprise_sso.signals.
    """
    client.force_login(staff_totp, backend="enterprise_sso.backends.SpwigOIDCBackend")
    assert client.get("/en/admin/").status_code == 200


def _admin_languages():
    from django.conf import settings

    return [code for code, _name in settings.LANGUAGES]


@pytest.mark.parametrize("lang", _admin_languages())
def test_admin_2fa_enforced_under_every_language_prefix(client, staff_totp, auth_settings, lang):
    """
    A password-only session must not reach the admin under ANY language prefix.

    Regression: the middleware's path regex only knew two-letter codes, so
    /zh-hans/admin/ and /zh-hant/admin/ skipped 2FA entirely.
    """
    client.force_login(staff_totp, backend=MODEL_BACKEND)
    resp = client.get(f"/{lang}/admin/")
    assert resp.status_code == 302, (lang, resp.status_code)
    assert resp["Location"].endswith("/admin/auth/user/mfa/verify/"), resp["Location"]


def test_crafted_admin_url_containing_mfa_verify_is_not_exempt(client, staff_totp, auth_settings):
    """Only the real admin 2FA page is exempt, not any admin URL that contains its path."""
    client.force_login(staff_totp, backend=MODEL_BACKEND)
    resp = client.get("/en/admin/orders/order/1/mfa/verify/")
    assert resp.status_code == 302
    assert resp["Location"] == reverse("admin:mfa_verify")
    assert client.get(reverse("admin:mfa_verify")).status_code == 200
