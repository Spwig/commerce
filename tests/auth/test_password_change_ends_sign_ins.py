"""
A real password change ends every sign-in that outlives a browser session.

Whichever way the password changes (the web account page, a web or API password
reset, the admin's password form, the Merchant app's staff reset, or code calling
set_password()), the account's storefront API tokens stop working, its Merchant
app and till sign-ins are revoked and its trusted devices are forgotten. Turning
password sign-in off for an account does the same. Saves that do not change the
password, including the hasher upgrade Spwig makes at sign-in, revoke nothing,
and the browser session that changed the password stays signed in.
"""

import itertools
import re

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import PBKDF2PasswordHasher
from django.contrib.auth.tokens import default_token_generator
from django.test import Client
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework.authtoken.models import Token

from admin_api.models import MobileAuthToken
from core.models import TrustedDevice
from tests.auth.conftest import MODEL_BACKEND, PASSWORD, is_logged_in_as, password_login
from tests.factories import UserFactory

User = get_user_model()

NEW_PASSWORD = "Brand-New-pw!77"
APP_DEVICE = "password-test-phone-1"
STOREFRONT_PROFILE = "/api/accounts/profile/"
APP_PROFILE = "/api/admin/auth/profile/"
TILL_API = "/api/pos/categories/"
RESET_LINK_RE = re.compile(r"https?://[^\s/]+(/accounts/password/reset/key/[^\s/]+/)")

# Sign-in endpoints allow 5 calls a minute per client address.
_client_numbers = itertools.count(1)


def _client(**extra):
    return Client(REMOTE_ADDR=f"203.0.113.{next(_client_numbers) % 250 + 1}", **extra)


def _post_json(url, data, **extra):
    return _client().post(url, data, content_type="application/json", **extra)


class SignIns:
    """One account signed in everywhere a password change must end."""

    def __init__(self, user, rf, with_staff_apps=True):
        self.user = user
        resp = _post_json("/api/accounts/login/", {"username": user.username, "password": PASSWORD})
        assert resp.status_code == 200, resp.content
        self.storefront_token = resp.json()["data"]["token"]
        self.app_token = self.till_token = None
        if with_staff_apps:
            resp = _post_json(
                "/api/admin/auth/login/",
                {
                    "email": user.email,
                    "password": PASSWORD,
                    "device_id": APP_DEVICE,
                    "device_name": "Phone",
                },
            )
            assert resp.status_code == 200, resp.content
            self.app_token = resp.json()["data"]["tokens"]["access_token"]
            resp = _post_json("/api/pos/auth/login/", {"email": user.email, "password": PASSWORD})
            assert resp.status_code == 200, resp.content
            self.till_token = resp.json()["access_token"]
            TrustedDevice.trust_device(user, device_id=APP_DEVICE, device_name="Phone")
        TrustedDevice.create_trusted_device(user=user, request=rf.get("/"), duration_days=30)

    def working(self):
        """Which sign-ins still work, by using each one."""
        works = {
            "storefront token": _client(HTTP_AUTHORIZATION=f"Token {self.storefront_token}")
            .get(STOREFRONT_PROFILE)
            .status_code
            == 200,
            "trusted devices": TrustedDevice.objects.filter(
                user=self.user, is_revoked=False
            ).exists(),
        }
        if self.app_token:
            works["app"] = (
                _client(HTTP_AUTHORIZATION=f"Bearer {self.app_token}").get(APP_PROFILE).status_code
                == 200
            )
            works["till"] = (
                _client(HTTP_AUTHORIZATION=f"Bearer {self.till_token}").get(TILL_API).status_code
                == 200
            )
            works["app or till token rows"] = MobileAuthToken.objects.filter(
                user=self.user, is_revoked=False
            ).exists()
        works["storefront token rows"] = Token.objects.filter(user=self.user).exists()
        return works

    def assert_all_working(self):
        assert all(self.working().values()), self.working()

    def assert_none_working(self):
        assert not any(self.working().values()), self.working()


@pytest.fixture
def sign_in_everywhere(rf, auth_settings):
    def _make(user, with_staff_apps=True):
        sign_ins = SignIns(user, rf, with_staff_apps=with_staff_apps)
        sign_ins.assert_all_working()
        return sign_ins

    return _make


@pytest.fixture
def manager(db):
    """A second staff account the owner looks after."""
    from tests.auth.conftest import _with_email

    return _with_email(
        UserFactory(username="manager", email="manager@shop.test", password=PASSWORD, staff=True)
    )


# ---------------------------------------------------------------------------
# Every way of changing a password
# ---------------------------------------------------------------------------


def test_web_password_change_ends_other_sign_ins_and_keeps_this_session(
    client, staff_user, sign_in_everywhere
):
    sign_ins = sign_in_everywhere(staff_user)
    password_login(client, staff_user.email)
    assert is_logged_in_as(client, staff_user)

    resp = client.post(
        "/accounts/password/change/",
        {"oldpassword": PASSWORD, "password1": NEW_PASSWORD, "password2": NEW_PASSWORD},
    )

    assert resp.status_code == 302
    sign_ins.assert_none_working()
    assert is_logged_in_as(client, staff_user)
    assert client.get(STOREFRONT_PROFILE).status_code == 200


def test_web_password_reset_ends_sign_ins(client, staff_user, sign_in_everywhere, mailoutbox):
    sign_ins = sign_in_everywhere(staff_user)
    client.post("/accounts/password/reset/", {"email": staff_user.email})
    assert len(mailoutbox) == 1, [m.subject for m in mailoutbox]
    path = RESET_LINK_RE.search(mailoutbox[0].body).group(1)
    resp = client.get(path)
    if resp.status_code == 302:  # allauth swaps the key for a session token
        path = resp["Location"]

    resp = client.post(path, {"password1": NEW_PASSWORD, "password2": NEW_PASSWORD})

    assert resp.status_code == 302
    staff_user.refresh_from_db()
    assert staff_user.check_password(NEW_PASSWORD)
    sign_ins.assert_none_working()


def test_storefront_api_password_reset_ends_sign_ins(staff_user, sign_in_everywhere):
    sign_ins = sign_in_everywhere(staff_user)
    staff_user.refresh_from_db()  # the reset link is made from the account as stored
    uid = urlsafe_base64_encode(force_bytes(staff_user.pk))
    token = default_token_generator.make_token(staff_user)

    resp = _post_json(
        f"/api/accounts/password-reset-confirm/{uid}/{token}/",
        {"new_password": NEW_PASSWORD, "new_password_confirm": NEW_PASSWORD},
    )

    assert resp.status_code == 200, resp.content
    sign_ins.assert_none_working()


def test_merchant_app_staff_password_reset_ends_sign_ins(staff_user, sign_in_everywhere):
    sign_ins = sign_in_everywhere(staff_user)
    staff_user.refresh_from_db()  # the reset link is made from the account as stored

    resp = _post_json(
        "/api/admin/auth/password-reset/confirm/",
        {
            "uid": urlsafe_base64_encode(force_bytes(staff_user.pk)),
            "token": default_token_generator.make_token(staff_user),
            "new_password": NEW_PASSWORD,
            "new_password_confirm": NEW_PASSWORD,
        },
    )

    assert resp.status_code == 200, resp.content
    sign_ins.assert_none_working()


def test_admin_password_form_ends_the_accounts_sign_ins(
    client, staff_user, manager, sign_in_everywhere
):
    sign_ins = sign_in_everywhere(manager)
    client.force_login(staff_user, backend=MODEL_BACKEND)

    resp = client.post(
        reverse("admin:auth_user_password_change", args=[manager.pk]),
        {
            "usable_password": "true",
            "password1": NEW_PASSWORD,
            "password2": NEW_PASSWORD,
            "set-password": "Change password",
        },
    )

    assert resp.status_code == 302, resp.content.decode()[:2000]
    assert resp["Location"] == reverse("admin:auth_user_change", args=[manager.pk])
    manager.refresh_from_db()
    assert manager.check_password(NEW_PASSWORD)
    sign_ins.assert_none_working()
    assert is_logged_in_as(client, staff_user)  # the owner's own session is untouched


@pytest.mark.parametrize("update_fields", [None, ["password"]], ids=["save", "save-password"])
def test_setting_a_password_in_code_ends_sign_ins(staff_user, sign_in_everywhere, update_fields):
    sign_ins = sign_in_everywhere(staff_user)
    staff_user.set_password(NEW_PASSWORD)
    staff_user.save(update_fields=update_fields)
    sign_ins.assert_none_working()


# ---------------------------------------------------------------------------
# Turning password sign-in off
# ---------------------------------------------------------------------------


def test_admin_disabling_password_sign_in_ends_the_accounts_sign_ins(
    client, staff_user, manager, sign_in_everywhere
):
    sign_ins = sign_in_everywhere(manager)
    client.force_login(staff_user, backend=MODEL_BACKEND)

    resp = client.post(
        reverse("admin:auth_user_password_change", args=[manager.pk]),
        {
            "usable_password": "false",
            "password1": "",
            "password2": "",
            "unset-password": "Disable password-based authentication",
        },
    )

    assert resp.status_code == 302, resp.content.decode()[:2000]
    assert resp["Location"] == reverse("admin:auth_user_change", args=[manager.pk])
    manager.refresh_from_db()
    assert not manager.has_usable_password()
    sign_ins.assert_none_working()


def test_anonymising_an_account_ends_its_sign_ins(customer, sign_in_everywhere):
    from accounts.services.anonymise_service import anonymise_customer

    sign_ins = sign_in_everywhere(customer, with_staff_apps=False)

    anonymise_customer(customer)

    customer.refresh_from_db()
    assert not customer.has_usable_password()
    sign_ins.assert_none_working()


# ---------------------------------------------------------------------------
# Saves that do not change the password revoke nothing
# ---------------------------------------------------------------------------


def test_hasher_upgrade_at_sign_in_revokes_nothing(client, staff_user, sign_in_everywhere):
    sign_ins = sign_in_everywhere(staff_user)
    # The same password under an older iteration count: the next sign-in rehashes it.
    old_hash = PBKDF2PasswordHasher().encode(PASSWORD, "oldsalt1234567890", iterations=1000)
    User.objects.filter(pk=staff_user.pk).update(password=old_hash)

    password_login(client, staff_user.email)

    assert is_logged_in_as(client, staff_user)
    assert User.objects.get(pk=staff_user.pk).password != old_hash  # it was rehashed
    sign_ins.assert_all_working()


def test_save_that_leaves_out_the_password_revokes_nothing(staff_user, sign_in_everywhere):
    sign_ins = sign_in_everywhere(staff_user)

    staff_user.set_password(NEW_PASSWORD)
    staff_user.first_name = "Renamed"
    staff_user.save(update_fields=["first_name"])

    assert User.objects.get(pk=staff_user.pk).check_password(PASSWORD)  # not written
    sign_ins.assert_all_working()


def test_password_set_earlier_ends_sign_ins_when_a_later_save_writes_it(
    staff_user, sign_in_everywhere
):
    sign_ins = sign_in_everywhere(staff_user)
    staff_user.set_password(NEW_PASSWORD)
    staff_user.first_name = "Renamed"
    staff_user.save(update_fields=["first_name"])
    sign_ins.assert_all_working()  # nothing written yet

    staff_user.save()

    assert User.objects.get(pk=staff_user.pk).check_password(NEW_PASSWORD)
    sign_ins.assert_none_working()


def test_password_set_but_reloaded_before_the_next_save_revokes_nothing(
    staff_user, sign_in_everywhere
):
    sign_ins = sign_in_everywhere(staff_user)
    staff_user.set_password(NEW_PASSWORD)
    staff_user.save(update_fields=["first_name"])

    staff_user.refresh_from_db()
    staff_user.save()

    assert User.objects.get(pk=staff_user.pk).check_password(PASSWORD)
    sign_ins.assert_all_working()


def test_saving_an_account_without_changing_its_password_revokes_nothing(
    staff_user, sign_in_everywhere
):
    sign_ins = sign_in_everywhere(staff_user)

    staff_user.refresh_from_db()
    staff_user.last_name = "Renamed"
    staff_user.save()

    sign_ins.assert_all_working()


def test_saving_an_account_that_already_has_no_password_revokes_nothing(customer, rf):
    """Turning off is a change from usable to unusable, not every save of an unusable one."""
    customer.set_unusable_password()
    customer.save()
    TrustedDevice.create_trusted_device(user=customer, request=rf.get("/"), duration_days=30)
    token = Token.objects.create(user=customer)

    customer.refresh_from_db()
    customer.first_name = "Renamed"
    customer.save()

    assert Token.objects.filter(pk=token.pk).exists()
    assert TrustedDevice.objects.filter(user=customer, is_revoked=False).exists()
