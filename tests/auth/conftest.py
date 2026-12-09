"""
Shared fixtures for the authentication battery (tests/auth/).

This suite pins how sign-in, sign-up, 2FA and trusted devices behave so the
django-allauth 0.63 -> 65 upgrade can be compared result-for-result on both
versions. Keep allauth-internal imports in this file (behind the version shims
below); test modules should talk HTTP and models only.
"""

import base64
import hashlib
import hmac
import struct
import time

import allauth
import pytest
from django.core.cache import cache

from tests.factories import UserFactory

PASSWORD = "Sup3r-Secret-pw!42"
# force_login() defaults to the FIRST backend, which is enterprise SSO, and SSO
# sign-ins are deliberately treated as 2FA-verified (enterprise_sso.signals).
# Tests that mean "a normal password session" must name the model backend.
MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"
LOGIN_URL = "/accounts/login/"
REAUTH_URL = "/accounts/reauthenticate/"
MFA_AUTHENTICATE_URL = "/accounts/2fa/authenticate/"
ALLAUTH_VERSION = tuple(int(p) for p in allauth.__version__.split(".")[:2])
ALLAUTH_65 = ALLAUTH_VERSION >= (65, 0)


# ---------------------------------------------------------------------------
# Version shims (the only allauth internals the suite touches)
# ---------------------------------------------------------------------------


def _recovery_codes_cls():
    try:
        from allauth.mfa.recovery_codes.internal.auth import RecoveryCodes  # 65.x
    except ImportError:
        from allauth.mfa.recovery_codes import RecoveryCodes  # 0.63.x
    return RecoveryCodes


def activate_recovery_codes(user):
    """Create a recovery-code authenticator for ``user`` and return its unused codes."""
    return _recovery_codes_cls().activate(user).get_unused_codes()


def unused_recovery_codes(user):
    from allauth.mfa.models import Authenticator

    auth = Authenticator.objects.get(user=user, type=Authenticator.Type.RECOVERY_CODES)
    return auth.wrap().get_unused_codes()


# ---------------------------------------------------------------------------
# TOTP (RFC 6238) without third-party dependencies
# ---------------------------------------------------------------------------

TEST_TOTP_SECRET = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"


def totp_code(secret: str, at: float | None = None, period: int = 30, digits: int = 6) -> str:
    """
    The TOTP code allauth expects for ``secret`` at time ``at`` (default: now).

    Shortly before a code changes, wait for the next one. Otherwise it is out of date
    before the test has sent it.
    """
    if at is None and (left := period - time.time() % period) < 3:
        time.sleep(left)
    key = base64.b32decode(secret.upper() + "=" * (-len(secret) % 8))
    counter = int((time.time() if at is None else at) // period)
    digest = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    value = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(value % 10**digits).zfill(digits)


def wrong_code(secret: str) -> str:
    """A 6-digit code guaranteed not to be valid right now (or in adjacent windows)."""
    now = time.time()
    valid = {totp_code(secret, now + d * 30) for d in (-1, 0, 1)}
    for candidate in ("000000", "111111", "222222", "333333"):
        if candidate not in valid:
            return candidate
    raise AssertionError("unreachable")


def forget_used_totp_codes():
    """Drop allauth's TOTP replay markers so a later step in one test can reuse a window."""
    try:
        cache.delete_pattern("*allauth.mfa.totp.used*")
    except AttributeError:  # non-redis cache in some environments
        cache.clear()


def enable_totp(user, secret: str = TEST_TOTP_SECRET):
    """Give ``user`` an active TOTP authenticator with a known secret."""
    from allauth.mfa.adapter import get_adapter
    from allauth.mfa.models import Authenticator

    return Authenticator.objects.create(
        user=user,
        type=Authenticator.Type.TOTP,
        data={"secret": get_adapter().encrypt(secret)},
    )


# ---------------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _auth_env(db, settings):
    """Site 1, permissive test hosts, and a clean cache (rate limits + TOTP replay markers)."""
    from django.contrib.sites.models import Site

    settings.ALLOWED_HOSTS = ["testserver", "localhost", "shop.test"]
    Site.objects.update_or_create(pk=1, defaults={"domain": "shop.test", "name": "Test Shop"})
    cache.clear()
    yield
    cache.clear()


def _with_email(user, verified=True, primary=True, email=None):
    from allauth.account.models import EmailAddress

    EmailAddress.objects.create(
        user=user, email=email or user.email, verified=verified, primary=primary
    )
    return user


@pytest.fixture
def customer(db):
    """Customer with a verified primary email."""
    return _with_email(UserFactory(username="cust1", email="customer@shop.test", password=PASSWORD))


@pytest.fixture
def customer_unverified(db):
    """Customer whose only (primary) email is unverified."""
    return _with_email(
        UserFactory(username="cust2", email="unverified@shop.test", password=PASSWORD),
        verified=False,
    )


@pytest.fixture
def staff_user(db):
    """Store owner: staff superuser (exempt from role gates) with a verified primary email."""
    return _with_email(
        UserFactory(username="owner", email="owner@shop.test", password=PASSWORD, staff=True)
    )


@pytest.fixture
def staff_totp(staff_user):
    """Store owner with TOTP enabled (secret: TEST_TOTP_SECRET) and recovery codes."""
    enable_totp(staff_user)
    staff_user.recovery_codes = activate_recovery_codes(staff_user)
    return staff_user


@pytest.fixture
def inactive_user(db):
    return _with_email(
        UserFactory(username="gone", email="inactive@shop.test", password=PASSWORD, is_active=False)
    )


@pytest.fixture
def auth_settings(db):
    """SiteSettings with explicit 2FA/trusted-device values tests can mutate."""
    from core.models import SiteSettings

    s = SiteSettings.get_settings()
    s.staff_2fa_enforcement = "disabled"
    s.allow_trusted_devices = True
    s.trusted_device_duration_days = 30
    s.save()
    return s


# ---------------------------------------------------------------------------
# Flow helpers
# ---------------------------------------------------------------------------


def password_login(client, email, password=PASSWORD, **extra):
    """POST the allauth login form. Returns the response (not followed)."""
    return client.post(LOGIN_URL, {"login": email, "password": password}, **extra)


def reauthenticate(client, password=PASSWORD):
    """
    Confirm the password on allauth's "confirm it's you" page.

    allauth 65 only accepts an explicit reauthentication for 2FA management
    (activate, deactivate, recovery codes); 0.63 also accepted the original
    sign-in. Doing it explicitly works on both.
    """
    resp = client.post(REAUTH_URL, {"password": password})
    assert resp.status_code == 302, resp
    return resp


def complete_mfa(client, code, remember=False):
    data = {"code": code}
    if remember:
        data["remember_device"] = "on"
    return client.post(MFA_AUTHENTICATE_URL, data)


def is_logged_in_as(client, user) -> bool:
    return str(client.session.get("_auth_user_id")) == str(user.pk)


def prompted_for_2fa(client, user) -> bool:
    """
    Sign in with the password and report whether a 2FA code was asked for.

    allauth always routes a 2FA user to the authenticate URL; our view then
    either shows the code form (prompt) or, for a trusted browser, completes
    the sign-in straight away.
    """
    resp = password_login(client, user.email)
    assert resp.status_code == 302, resp
    if not resp["Location"].endswith(MFA_AUTHENTICATE_URL):
        return False
    page = client.get(MFA_AUTHENTICATE_URL)
    if page.status_code == 200:
        assert b'name="code"' in page.content
        assert "_auth_user_id" not in client.session
        return True
    assert page.status_code == 302
    assert is_logged_in_as(client, user)
    return False
