"""
POS Authentication integration tests.

Tests login, token refresh, and logout flows for the POS API,
including credential validation, role-based access, terminal config,
and token lifecycle management.
"""

from datetime import timedelta
from unittest import mock

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from tests.factories import MobileAuthTokenFactory, UserFactory
from tests.helpers import assert_pos_error, assert_pos_success

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.pos]

LOGIN_URL = "/api/pos/auth/login/"
REFRESH_URL = "/api/pos/auth/refresh/"
MANAGER_PIN_URL = "/api/pos/cart/discount/verify-pin/"
UNLOCK_URL = "/api/pos/terminals/unlock/"
REGISTER_CARD_URL = "/api/pos/staff/register-card/"
LOGOUT_URL = "/api/pos/auth/logout/"


# ============================================================
# TestPOSLogin
# ============================================================


class TestPOSLogin:
    """Tests for POST /api/pos/auth/login/."""

    def test_login_with_email_and_password(self, anon_client, pos_staff_user):
        """Valid login with email and password returns success with tokens and user profile."""
        response = anon_client.post(
            LOGIN_URL,
            {
                "email": pos_staff_user.email,
                "password": "testpass123",
            },
        )
        data = assert_pos_success(response, http_status=200)

        assert "access_token" in data
        assert "refresh_token" in data
        assert "user" in data
        assert data["user"]["email"] == pos_staff_user.email

    def test_login_with_username_fallback(self, anon_client, pos_staff_user):
        """Login using the username field instead of email still authenticates."""
        response = anon_client.post(
            LOGIN_URL,
            {
                "email": pos_staff_user.username,
                "password": "testpass123",
            },
        )
        data = assert_pos_success(response, http_status=200)
        assert data["user"]["email"] == pos_staff_user.email

    def test_login_returns_tokens(self, anon_client, pos_staff_user):
        """Successful login returns both access_token and refresh_token strings."""
        response = anon_client.post(
            LOGIN_URL,
            {
                "email": pos_staff_user.email,
                "password": "testpass123",
            },
        )
        data = assert_pos_success(response)

        assert isinstance(data["access_token"], str)
        assert len(data["access_token"]) > 20
        assert isinstance(data["refresh_token"], str)
        assert len(data["refresh_token"]) > 20
        assert data["access_token"] != data["refresh_token"]
        assert "expires_at" in data

    def test_login_returns_user_profile(self, anon_client, pos_staff_user):
        """Response includes user object with id, email, first_name, last_name, full_name."""
        response = anon_client.post(
            LOGIN_URL,
            {
                "email": pos_staff_user.email,
                "password": "testpass123",
            },
        )
        data = assert_pos_success(response)

        user_data = data["user"]
        assert user_data["id"] == pos_staff_user.id
        assert user_data["email"] == pos_staff_user.email
        assert user_data["first_name"] == pos_staff_user.first_name
        assert user_data["last_name"] == pos_staff_user.last_name
        assert "full_name" in user_data

    def test_login_with_terminal_uuid(self, anon_client, pos_staff_user, pos_terminal):
        """When terminal_uuid is provided, response includes terminal config."""
        response = anon_client.post(
            LOGIN_URL,
            {
                "email": pos_staff_user.email,
                "password": "testpass123",
                "terminal_uuid": str(pos_terminal.uuid),
            },
        )
        data = assert_pos_success(response)

        assert data["terminal"] is not None
        assert data["terminal"]["uuid"] == str(pos_terminal.uuid)
        assert data["terminal"]["name"] == pos_terminal.name
        assert "warehouse_id" in data["terminal"]
        assert "warehouse_name" in data["terminal"]
        assert "currency" in data["terminal"]

    def test_login_without_terminal(self, anon_client, pos_staff_user):
        """When no terminal_uuid is sent, terminal config is null."""
        response = anon_client.post(
            LOGIN_URL,
            {
                "email": pos_staff_user.email,
                "password": "testpass123",
            },
        )
        data = assert_pos_success(response)
        assert data["terminal"] is None

    def test_login_returns_pos_permissions(self, anon_client, pos_staff_user):
        """Response includes permissions dict derived from the user's StaffRole."""
        response = anon_client.post(
            LOGIN_URL,
            {
                "email": pos_staff_user.email,
                "password": "testpass123",
            },
        )
        data = assert_pos_success(response)

        assert "permissions" in data
        assert isinstance(data["permissions"], dict)
        # The cashier role has pos_access=True in its pos_permissions
        assert data["permissions"].get("pos_access") is True

    def test_login_invalid_password(self, anon_client, pos_staff_user):
        """Wrong password returns 401 with INVALID_CREDENTIALS error code."""
        response = anon_client.post(
            LOGIN_URL,
            {
                "email": pos_staff_user.email,
                "password": "wrong_password",
            },
        )
        assert_pos_error(response, "INVALID_CREDENTIALS", http_status=401)

    def test_login_nonexistent_user(self, anon_client):
        """Non-existent email returns 401 with INVALID_CREDENTIALS error code."""
        response = anon_client.post(
            LOGIN_URL,
            {
                "email": "nobody@nowhere.test",
                "password": "testpass123",
            },
        )
        assert_pos_error(response, "INVALID_CREDENTIALS", http_status=401)

    def test_login_non_staff_user(self, anon_client, pos_cashier_group):
        """A regular user (is_staff=False) returns 403 NOT_STAFF."""
        regular_user = UserFactory(
            username="regular_shopper",
            email="shopper@test.spwig.com",
            is_staff=False,
        )
        # Even adding the POS group shouldn't help without is_staff
        regular_user.groups.add(pos_cashier_group)

        response = anon_client.post(
            LOGIN_URL,
            {
                "email": regular_user.email,
                "password": "testpass123",
            },
        )
        assert_pos_error(response, "NOT_STAFF", http_status=403)

    def test_login_staff_without_pos_access(self, anon_client, db):
        """Staff user without any POS role returns 403 NO_POS_ACCESS."""
        from django.contrib.auth.models import Group

        from staff_roles.models import StaffRole

        # Create a group with can_access_pos=False
        group, _ = Group.objects.get_or_create(name="Admin Only")
        StaffRole.objects.update_or_create(
            group=group,
            defaults={
                "display_name": "Admin Only",
                "can_access_pos": False,
                "pos_permissions": {},
            },
        )
        staff_no_pos = UserFactory(
            username="admin_only",
            email="adminonly@test.spwig.com",
            is_staff=True,
        )
        staff_no_pos.groups.add(group)

        response = anon_client.post(
            LOGIN_URL,
            {
                "email": staff_no_pos.email,
                "password": "testpass123",
            },
        )
        assert_pos_error(response, "NO_POS_ACCESS", http_status=403)

    def test_login_missing_credentials(self, anon_client):
        """Request with no email/password returns 400 MISSING_CREDENTIALS."""
        response = anon_client.post(LOGIN_URL, {})
        assert_pos_error(response, "MISSING_CREDENTIALS", http_status=400)

    def test_login_superuser_gets_all_permissions(self, anon_client, db):
        """Superuser login returns all POS permission flags as True."""
        from staff_roles.pos_permissions import POS_PERMISSION_FLAGS

        superuser = UserFactory(
            username="superadmin",
            email="super@test.spwig.com",
            is_staff=True,
            is_superuser=True,
        )

        response = anon_client.post(
            LOGIN_URL,
            {
                "email": superuser.email,
                "password": "testpass123",
            },
        )
        data = assert_pos_success(response)

        permissions = data["permissions"]
        for key, flag_def in POS_PERMISSION_FLAGS.items():
            assert key in permissions, f"Missing permission key: {key}"
            if flag_def.get("type") == "integer":
                assert permissions[key] == flag_def.get("max", 100), (
                    f"Integer permission '{key}' should be max value"
                )
            else:
                assert permissions[key] is True, (
                    f"Boolean permission '{key}' should be True for superuser"
                )


# ============================================================
# TestPOSTokenRefresh
# ============================================================


class TestPOSTokenRefresh:
    """Tests for POST /api/pos/auth/refresh/."""

    def test_valid_refresh_returns_new_access(self, anon_client, pos_refresh_token):
        """Posting a valid refresh token returns a new access_token."""
        response = anon_client.post(
            REFRESH_URL,
            {
                "refresh_token": pos_refresh_token.token,
            },
        )
        data = assert_pos_success(response, http_status=200)

        assert "access_token" in data
        assert isinstance(data["access_token"], str)
        assert len(data["access_token"]) > 20
        assert "expires_at" in data
        # The new access token should differ from the refresh token
        assert data["access_token"] != pos_refresh_token.token

    def test_expired_refresh_rejected(self, anon_client, pos_staff_user, pos_terminal):
        """An expired refresh token returns 401 INVALID_TOKEN."""
        expired_refresh = MobileAuthTokenFactory(
            user=pos_staff_user,
            refresh=True,
            device_id=f"terminal-{pos_terminal.uuid}",
            expires_at=timezone.now() - timedelta(hours=1),
        )

        response = anon_client.post(
            REFRESH_URL,
            {
                "refresh_token": expired_refresh.token,
            },
        )
        assert_pos_error(response, "INVALID_TOKEN", http_status=401)

    def test_access_token_as_refresh_rejected(self, anon_client, pos_access_token):
        """Using an access token in the refresh endpoint returns 401."""
        response = anon_client.post(
            REFRESH_URL,
            {
                "refresh_token": pos_access_token.token,
            },
        )
        assert_pos_error(response, "INVALID_TOKEN", http_status=401)

    def test_a_merchant_app_token_cannot_be_renewed_through_the_till(
        self, anon_client, pos_staff_user
    ):
        """The till only renews its own tokens, as the merchant app only renews its own."""
        app_refresh = MobileAuthTokenFactory(
            user=pos_staff_user, refresh=True, device_id="iphone-of-the-owner"
        )

        response = anon_client.post(REFRESH_URL, {"refresh_token": app_refresh.token})

        assert_pos_error(response, "INVALID_TOKEN", http_status=401)


# ============================================================
# TestPOSLogout
# ============================================================


class TestPOSLogout:
    """Tests for POST /api/pos/auth/logout/."""

    def test_logout_deletes_token(self, pos_staff_user, pos_access_token):
        """After logout, the access token is deleted from the database."""
        from admin_api.models import MobileAuthToken

        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {pos_access_token.token}")

        initial_count = MobileAuthToken.objects.filter(user=pos_staff_user).count()

        response = client.post(LOGOUT_URL)
        assert response.status_code == 200

        final_count = MobileAuthToken.objects.filter(user=pos_staff_user).count()
        assert final_count == initial_count - 1

    def test_token_unusable_after_logout(self, pos_access_token):
        """The token used to logout can no longer authenticate requests."""
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {pos_access_token.token}")

        # Logout should succeed
        response = client.post(LOGOUT_URL)
        assert response.status_code == 200

        # Same token should now be rejected
        response = client.post(LOGOUT_URL)
        assert response.status_code == 401

    def test_logout_requires_auth(self, anon_client):
        """Unauthenticated request to logout returns 401."""
        response = anon_client.post(LOGOUT_URL)
        assert response.status_code == 401


# ============================================================
# Two-factor sign-in at the till (reported by a researcher in 1.9.1)
# ============================================================


class TestPOSLoginSecondFactor:
    """A password alone never signs in an account that has two-factor sign-in."""

    @pytest.fixture
    def secret(self, pos_staff_user):
        from tests.auth.conftest import TEST_TOTP_SECRET, enable_totp

        enable_totp(pos_staff_user)
        return TEST_TOTP_SECRET

    def _login(self, client, user, **extra):
        return client.post(LOGIN_URL, {"email": user.email, "password": "testpass123", **extra})

    def test_password_alone_is_refused(self, anon_client, pos_staff_user, secret):
        response = self._login(anon_client, pos_staff_user)
        assert_pos_error(response, http_status=403, error_code="MFA_REQUIRED")
        assert not MobileAuthTokenFactory._meta.model.objects.filter(user=pos_staff_user).exists()

    def test_password_and_code_sign_in(self, anon_client, pos_staff_user, secret):
        from tests.auth.conftest import totp_code

        response = self._login(anon_client, pos_staff_user, code=totp_code(secret))
        assert "access_token" in assert_pos_success(response, http_status=200)

    def test_a_wrong_code_is_refused_and_the_attempts_are_limited(
        self, anon_client, pos_staff_user, secret
    ):
        from tests.auth.conftest import wrong_code

        codes = [
            self._login(anon_client, pos_staff_user, code=wrong_code(secret)).status_code
            for _ in range(6)
        ]
        assert codes == [401] * 5 + [429]

    def test_staff_without_a_second_factor_sign_in_as_before(self, anon_client, pos_staff_user):
        assert_pos_success(self._login(anon_client, pos_staff_user), http_status=200)


class TestPOSCodeLeavesTheBrowserSessionAlone:
    """A code entered at the till must not count for someone else's admin sign-in."""

    def test_admin_still_asks_the_next_person_for_their_code(self, pos_staff_user):
        from django.contrib.auth import get_user_model
        from django.test import Client

        from tests.auth.conftest import TEST_TOTP_SECRET, enable_totp, totp_code

        enable_totp(pos_staff_user)
        owner = get_user_model().objects.create_superuser("owner", "owner@shop.test", "owner-pw-1")
        enable_totp(owner)

        browser = Client()
        till = browser.post(
            "/api/pos/auth/login/",
            {
                "email": pos_staff_user.email,
                "password": "testpass123",
                "code": totp_code(TEST_TOTP_SECRET),
            },
            content_type="application/json",
        )
        assert till.status_code == 200
        browser.force_login(owner, backend="django.contrib.auth.backends.ModelBackend")
        admin = browser.get("/en/admin/")
        # Sent to enter the owner's own code, not into the admin
        assert admin.status_code == 302
        assert admin.url == reverse("admin:mfa_verify")


class TestTillSessionsAndPins:
    """Till sessions without the second factor end, and PINs can't be guessed at speed."""

    def test_a_till_token_cannot_be_renewed_through_the_merchant_app(
        self, anon_client, pos_staff_user
    ):
        tokens = assert_pos_success(
            anon_client.post(LOGIN_URL, {"email": pos_staff_user.email, "password": "testpass123"}),
            http_status=200,
        )
        response = anon_client.post(
            "/api/admin/auth/refresh/", {"refresh_token": tokens["refresh_token"]}, format="json"
        )
        assert response.status_code == 401
        assert (
            anon_client.post(
                REFRESH_URL, {"refresh_token": tokens["refresh_token"]}, format="json"
            ).status_code
            == 200
        )

    def test_upgrading_ends_till_sessions_of_accounts_with_a_second_factor(self, pos_staff_user):
        import importlib

        from allauth.mfa.models import Authenticator
        from django.apps import apps

        from admin_api.models import MobileAuthToken

        # Turning 2FA on ends the sessions by itself now; these come from before 1.9.2
        Authenticator.objects.create(
            user=pos_staff_user, type=Authenticator.Type.TOTP, data={"secret": "x"}
        )
        with_code = MobileAuthTokenFactory(user=pos_staff_user, device_id="pos-till-1")
        other_staff = UserFactory(is_staff=True)
        without = MobileAuthTokenFactory(user=other_staff, device_id="pos-till-2")
        app = MobileAuthTokenFactory(user=pos_staff_user, device_id="iphone")
        migration = importlib.import_module(
            "admin_api.migrations.0006_end_till_sessions_without_second_factor"
        )
        migration.end_till_sessions(apps, None)

        states = dict(
            MobileAuthToken.objects.filter(pk__in=[with_code.pk, without.pk, app.pk]).values_list(
                "pk", "is_revoked"
            )
        )
        assert states == {with_code.pk: True, without.pk: False, app.pk: False}

    def test_unlock_pins_are_limited(self, pos_client, pos_terminal):
        codes = [
            pos_client.post(
                "/api/pos/terminals/unlock/",
                {
                    "terminal_uuid": str(pos_terminal.uuid),
                    "pin": f"{n:04d}",
                    "failed_attempts": "x",
                },
                format="json",
            ).status_code
            for n in range(11)
        ]
        assert 500 not in codes
        assert codes[-1] == 429

    @pytest.fixture
    def no_minute_limit(self):
        from core.api.throttling import POSPINThrottle

        with mock.patch.object(POSPINThrottle, "allow_request", return_value=True):
            yield

    def test_wrong_manager_pins_are_limited_per_hour(
        self, pos_client, manager_discount_config, no_minute_limit
    ):
        def check(pin):
            return pos_client.post(MANAGER_PIN_URL, {"pin": pin}, format="json")

        for _ in range(30):
            assert check("0000").data["valid"] is False

        refused = check("9999")
        assert refused.status_code == 429
        assert refused.data["error"]["code"] == "TOO_MANY_ATTEMPTS"

    def test_right_pins_never_count_against_a_busy_till(
        self, pos_client, manager_discount_config, no_minute_limit
    ):
        for _ in range(40):
            response = pos_client.post(MANAGER_PIN_URL, {"pin": "9999"}, format="json")
            assert response.status_code == 200
            assert response.data["valid"] is True

    def test_a_check_that_fails_with_an_error_still_counts(
        self, pos_client, pos_staff_user, staff_discount_config, no_minute_limit
    ):
        from pos_api.pin_limits import WRONG_PINS_PER_HOUR, count_pin_check

        pos_client.raise_request_exception = False
        with mock.patch("pos_api.views.terminal._log_lock_event", side_effect=RuntimeError):
            response = pos_client.post(
                UNLOCK_URL, {"pin": "0000", "locked_by_user_id": pos_staff_user.pk}, format="json"
            )
        assert response.status_code == 500
        # The failed check and the one below
        assert count_pin_check(pos_staff_user) == 2 <= WRONG_PINS_PER_HOUR

    def test_numbers_the_till_sends_cant_break_the_audit_record(
        self, pos_client, pos_staff_user, staff_discount_config, no_minute_limit
    ):
        from pos_app.models import TerminalLockEvent

        for failed, items, total in ((-5, -1, "x"), (2**40, 2**40, "1e30")):
            response = pos_client.post(
                UNLOCK_URL,
                {
                    "pin": "0000",
                    "locked_by_user_id": pos_staff_user.pk,
                    "failed_attempts": failed,
                    "cart_item_count": items,
                    "cart_total": total,
                },
                format="json",
            )
            assert response.status_code == 400
            assert response.data["error"]["code"] == "INVALID_PIN"
        assert TerminalLockEvent.objects.filter(event_type="unlock_failed").count() == 2

    def test_cards_of_others_cant_be_found_by_registering_them(
        self, pos_client, staff_discount_config, manager_discount_config, no_minute_limit
    ):
        from pos_app.models import POSStaffDiscount

        manager_discount_config.card_identifier = POSStaffDiscount.hash_card_data("badge-7")
        manager_discount_config.save(update_fields=["card_identifier"])

        def register():
            return pos_client.post(REGISTER_CARD_URL, {"card_data": "badge-7"}, format="json")

        for _ in range(30):
            assert register().status_code == 409
        assert register().status_code == 429
