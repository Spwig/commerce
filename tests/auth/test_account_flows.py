"""
Layer B: email/password account flows through django-allauth.

Covers sign-in, sign-up, email confirmation, logout, password reset/change,
redirect safety and the verification emails our own services send. Behaviour
here must be identical before and after the allauth 65 upgrade.
"""

import re

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model

from core.models import TrustedDevice
from tests.auth.conftest import (
    ALLAUTH_65,
    LOGIN_URL,
    MODEL_BACKEND,
    PASSWORD,
    is_logged_in_as,
    password_login,
)
from tests.factories import UserFactory

User = get_user_model()

CONFIRM_LINK_RE = re.compile(r"(https?://[^\s/]+)(/accounts/confirm-email/[^\s/]+/)")
RESET_LINK_RE = re.compile(r"https?://[^\s/]+(/accounts/password/reset/key/[^\s/]+/)")


def _only_link(mailoutbox, pattern):
    assert len(mailoutbox) == 1, [m.subject for m in mailoutbox]
    match = pattern.search(mailoutbox[0].body)
    assert match, mailoutbox[0].body
    return match


# ---------------------------------------------------------------------------
# Sign in
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("lang", ["en", "fr"])
def test_customer_login_redirects_to_account_dashboard(client, customer, lang):
    resp = password_login(client, customer.email, HTTP_ACCEPT_LANGUAGE=lang)
    assert resp.status_code == 302
    assert resp["Location"] == f"/{lang}/account/dashboard/"
    assert is_logged_in_as(client, customer)


def test_staff_login_without_2fa_redirects_to_admin(client, staff_user):
    resp = password_login(client, staff_user.email)
    assert resp.status_code == 302
    assert resp["Location"] == "/en/admin/"
    assert is_logged_in_as(client, staff_user)


def test_login_email_is_case_insensitive(client, customer):
    resp = password_login(client, customer.email.upper())
    assert resp.status_code == 302
    assert is_logged_in_as(client, customer)


def test_wrong_password_does_not_log_in(client, customer):
    resp = password_login(client, customer.email, password="not-the-password")
    assert resp.status_code == 200
    assert resp.context["form"].errors
    assert "_auth_user_id" not in client.session


def test_unknown_email_is_indistinguishable_from_wrong_password(client, customer):
    """No account enumeration through the login form."""
    wrong_pw = password_login(client, customer.email, password="not-the-password")
    unknown = password_login(client, "nobody@shop.test", password="not-the-password")
    assert wrong_pw.status_code == unknown.status_code == 200
    assert wrong_pw.context["form"].non_field_errors() == unknown.context["form"].non_field_errors()


def test_inactive_user_cannot_log_in(client, inactive_user):
    resp = password_login(client, inactive_user.email)
    assert "_auth_user_id" not in client.session
    if resp.status_code == 302:
        assert resp["Location"].startswith("/accounts/inactive/")


def test_repeated_failures_lock_the_account_even_with_correct_password(client, customer):
    for _ in range(5):
        password_login(client, customer.email, password="not-the-password")
    resp = password_login(client, customer.email)
    assert resp.status_code in (200, 429)
    assert "_auth_user_id" not in client.session


def test_session_key_rotates_on_login(client, customer):
    """Session fixation: the pre-login session id must not survive sign-in."""
    client.get(LOGIN_URL)
    client.session.save()
    before = client.session.session_key
    password_login(client, customer.email)
    assert is_logged_in_as(client, customer)
    assert client.session.session_key != before


def test_next_parameter_is_honoured_for_local_paths(client, customer):
    resp = client.post(
        f"{LOGIN_URL}?next=/en/account/profile/",
        {"login": customer.email, "password": PASSWORD, "next": "/en/account/profile/"},
    )
    assert resp.status_code == 302
    assert resp["Location"] == "/en/account/profile/"


def test_next_parameter_rejects_external_redirect(client, customer):
    resp = client.post(
        f"{LOGIN_URL}?next=https://evil.example/",
        {"login": customer.email, "password": PASSWORD, "next": "https://evil.example/"},
    )
    assert resp.status_code == 302
    assert "evil.example" not in resp["Location"]


# ---------------------------------------------------------------------------
# Sign up and email confirmation
# ---------------------------------------------------------------------------


def _signup(client, email="new@shop.test", password1=PASSWORD, password2=PASSWORD):
    return client.post(
        "/accounts/signup/", {"email": email, "password1": password1, "password2": password2}
    )


def test_signup_creates_user_with_unverified_primary_and_sends_confirmation(client, mailoutbox):
    resp = _signup(client)
    assert resp.status_code == 302
    assert resp["Location"] == "/en/account/dashboard/"
    user = User.objects.get(email="new@shop.test")
    assert user.username  # allauth generates one; our User still requires it
    addresses = list(EmailAddress.objects.filter(user=user))
    assert [(a.email, a.primary, a.verified) for a in addresses] == [("new@shop.test", True, False)]
    host, _path = _only_link(mailoutbox, CONFIRM_LINK_RE).groups()
    assert host == "http://testserver"


def test_signup_rejects_existing_email(client, customer):
    resp = _signup(client, email=customer.email)
    assert resp.status_code == 200
    assert resp.context["form"].errors
    assert User.objects.filter(email__iexact=customer.email).count() == 1


def test_signup_rejects_mismatched_passwords(client):
    resp = _signup(client, password2="something-else-entirely-9")
    assert resp.status_code == 200
    assert resp.context["form"].errors
    assert not User.objects.filter(email="new@shop.test").exists()


def test_signup_applies_password_validators(client):
    resp = _signup(client, password1="123", password2="123")
    assert resp.status_code == 200
    assert resp.context["form"].errors
    assert not User.objects.filter(email="new@shop.test").exists()


def test_confirmation_link_verifies_email(client, mailoutbox):
    _signup(client)
    _host, path = _only_link(mailoutbox, CONFIRM_LINK_RE).groups()
    assert client.get(path).status_code == 200
    client.post(path)
    assert EmailAddress.objects.get(email="new@shop.test").verified is True


def test_bogus_confirmation_key_is_rejected(client, customer_unverified):
    client.post("/accounts/confirm-email/not-a-real-key/")
    assert EmailAddress.objects.get(user=customer_unverified).verified is False


# ---------------------------------------------------------------------------
# Logout
# ---------------------------------------------------------------------------


def test_logout_requires_post(client, customer):
    client.force_login(customer, backend=MODEL_BACKEND)
    resp = client.get("/accounts/logout/")
    assert resp.status_code == 200
    assert is_logged_in_as(client, customer)
    resp = client.post("/accounts/logout/")
    assert resp.status_code == 302
    assert resp["Location"] == "/"
    assert "_auth_user_id" not in client.session


# ---------------------------------------------------------------------------
# Password reset and change
# ---------------------------------------------------------------------------


def _follow_reset_link(client, mailoutbox):
    path = _only_link(mailoutbox, RESET_LINK_RE).group(1)
    resp = client.get(path)
    # allauth swaps the key for a session token and redirects to the set-password form
    if resp.status_code == 302:
        path = resp["Location"]
        resp = client.get(path)
    return path, resp


def test_password_reset_full_cycle_does_not_auto_login(client, customer, mailoutbox):
    client.post("/accounts/password/reset/", {"email": customer.email})
    path, resp = _follow_reset_link(client, mailoutbox)
    assert resp.status_code == 200
    new_password = "Brand-New-pw!77"
    resp = client.post(path, {"password1": new_password, "password2": new_password})
    assert resp.status_code == 302
    # LOGIN_ON_PASSWORD_RESET stays off: a reset must not bypass 2FA by logging in directly
    assert "_auth_user_id" not in client.session
    customer.refresh_from_db()
    assert customer.check_password(new_password)


def test_password_reset_unknown_email_gives_same_response(client, customer, mailoutbox):
    known = client.post("/accounts/password/reset/", {"email": customer.email})
    unknown = client.post("/accounts/password/reset/", {"email": "nobody@shop.test"})
    assert known.status_code == unknown.status_code == 302
    assert known["Location"] == unknown["Location"]


def test_reset_link_issued_before_deactivation_never_yields_a_session(client, customer, mailoutbox):
    """
    A deactivated account cannot get signed in through an old reset link.

    Like Django's own PasswordResetConfirmView, allauth (0.63 and 65) still lets
    a link issued before deactivation set a new password. That is accepted: the
    account stays unusable because every backend rejects inactive users.
    """
    client.post("/accounts/password/reset/", {"email": customer.email})
    customer.is_active = False
    customer.save(update_fields=["is_active"])
    path, resp = _follow_reset_link(client, mailoutbox)
    new_password = "Brand-New-pw!77"
    if resp.status_code == 200:
        client.post(path, {"password1": new_password, "password2": new_password})
    assert "_auth_user_id" not in client.session
    password_login(client, customer.email, password=new_password)
    assert "_auth_user_id" not in client.session


def test_password_change_keeps_session_and_revokes_trusted_devices(client, customer, rf):
    TrustedDevice.create_trusted_device(user=customer, request=rf.get("/"), duration_days=30)
    password_login(client, customer.email)
    new_password = "Brand-New-pw!77"
    resp = client.post(
        "/accounts/password/change/",
        {"oldpassword": PASSWORD, "password1": new_password, "password2": new_password},
    )
    assert resp.status_code == 302
    assert is_logged_in_as(client, customer)
    assert not TrustedDevice.objects.filter(user=customer, is_revoked=False).exists()


# ---------------------------------------------------------------------------
# Email management page
# ---------------------------------------------------------------------------


def test_add_secondary_email_sends_confirmation(client, customer, mailoutbox):
    password_login(client, customer.email)
    resp = client.post("/accounts/email/", {"action_add": "", "email": "second@shop.test"})
    assert resp.status_code == 302
    second = EmailAddress.objects.get(email="second@shop.test")
    assert (second.user_id, second.primary, second.verified) == (customer.pk, False, False)
    assert len(mailoutbox) == 1


def test_cannot_make_unverified_email_primary(client, customer):
    EmailAddress.objects.create(user=customer, email="second@shop.test", verified=False)
    password_login(client, customer.email)
    client.post("/accounts/email/", {"action_primary": "", "email": "second@shop.test"})
    assert EmailAddress.objects.get(user=customer, primary=True).email == customer.email


# ---------------------------------------------------------------------------
# Verification emails sent by our own services (the send_email_confirmation rewrite)
# ---------------------------------------------------------------------------

_BARE_REQUEST_BUG = pytest.mark.xfail(
    not ALLAUTH_65,
    strict=True,
    reason="pre-existing (plan N7): called with a bare HttpRequest, the confirmation "
    "URL cannot be built and the error is swallowed, so no email goes out",
)


@_BARE_REQUEST_BUG
def test_checkout_account_creation_sends_one_verification_email(mailoutbox):
    from accounts.services.account_creation_service import AccountCreationService

    ok, _msg, user = AccountCreationService.create_account_during_checkout(
        email="checkout@shop.test", password=PASSWORD
    )
    assert ok
    assert EmailAddress.objects.filter(user=user, primary=True, verified=False).count() == 1
    host, _path = _only_link(mailoutbox, CONFIRM_LINK_RE).groups()
    assert host.endswith("://shop.test")


@_BARE_REQUEST_BUG
def test_guest_conversion_sends_one_verification_email(mailoutbox):
    from accounts.services.account_creation_service import AccountCreationService

    guest = UserFactory(username="guest_abc123", email="guest@shop.test")
    guest.set_unusable_password()  # a real guest has no password
    guest.save(update_fields=["password"])
    ok, _msg = AccountCreationService.convert_guest_to_full_account(
        user=guest, password=PASSWORD, send_confirmation_email=True
    )
    assert ok
    host, _path = _only_link(mailoutbox, CONFIRM_LINK_RE).groups()
    assert host.endswith("://shop.test")


def test_account_creation_without_confirmation_sends_nothing(mailoutbox):
    from accounts.services.account_creation_service import AccountCreationService

    ok, _msg, _user = AccountCreationService.create_account_during_checkout(
        email="quiet@shop.test", password=PASSWORD, send_confirmation=False
    )
    assert ok
    assert mailoutbox == []
