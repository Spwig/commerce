"""
Usernames the store builds from a customer's email.

Guest activation, checkout account creation, affiliate sign-up and mobile sign-in
build a username from the email. It must never start with a prefix the store keeps
for its own accounts (guest_, pos_walkin_), and it must be free: a rename onto a
taken name hit the unique constraint, so a guest whose name was taken could never
activate, and affiliate sign-up answered 500.
"""

import re
import uuid
from unittest import mock
from urllib.parse import parse_qs, urlsplit

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.services.account_creation_service import AccountCreationService
from accounts.services.email_ownership import owns_email
from accounts.services.guest_accounts import available_username, reserved_username_prefix
from tests.factories import UserFactory

# Renders base.html without an active theme, for the guest pages.
from tests.integration.test_guest_account_conversion import guest_view_settings  # noqa: F401

User = get_user_model()

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.guest_account]

PASSWORD = "Sup3r-Secret-pw!42"
USERNAME_LENGTH = User._meta.get_field("username").max_length


@pytest.fixture(autouse=True)
def _clean_cache():
    """Rate limits, throttles and SSO state live in the cache."""
    cache.clear()
    yield
    cache.clear()


def _take(*usernames):
    """Accounts that already hold these usernames, with unrelated emails."""
    User.objects.bulk_create(
        User(username=name, email=f"{uuid.uuid4().hex[:8]}@elsewhere.example") for name in usernames
    )


def _taken_in_any_case(username, other_than=None):
    others = User.objects.filter(username__iexact=username)
    if other_than is not None:
        others = others.exclude(pk=other_than.pk)
    return others.exists()


# ============================================================
# available_username
# ============================================================


class TestAvailableUsername:
    def test_a_free_name_is_kept(self):
        assert available_username("bob") == "bob"

    @pytest.mark.parametrize(
        "taken, expected",
        [
            (["bob"], "bob1"),
            (["Bob"], "bob1"),
            (["BOB", "Bob1"], "bob2"),
            (["bob", "bob1", "BOB2", "bob3"], "bob4"),
        ],
    )
    def test_a_name_taken_in_any_letter_case_gets_the_next_number(self, taken, expected):
        _take(*taken)

        assert available_username("bob") == expected

    @pytest.mark.parametrize(
        "candidate", ["guest_bob", "Guest_Bob", "GUEST_x", "pos_walkin_1234", "POS_Walkin_x"]
    )
    def test_a_reserved_prefix_never_starts_the_name(self, candidate):
        username = available_username(candidate)

        assert reserved_username_prefix(username) is None
        assert candidate in username

    def test_a_reserved_name_that_is_taken_in_its_kept_form_is_numbered(self):
        _take("user_guest_bob")

        username = available_username("guest_bob")

        assert reserved_username_prefix(username) is None
        assert username == "user_guest_bob1"

    def test_the_name_always_fits_the_username_field(self):
        long_candidate = "a" * (USERNAME_LENGTH + 50)

        first = available_username(long_candidate)
        _take(first)
        second = available_username(long_candidate)

        assert len(first) == USERNAME_LENGTH
        assert len(second) == USERNAME_LENGTH
        assert second != first
        assert second.endswith("1")

    def test_after_a_hundred_numbers_the_name_gets_a_random_suffix(self):
        _take("bob", *(f"bob{n}" for n in range(1, 101)))

        username = available_username("bob")

        assert re.fullmatch(r"bob_[0-9a-f]{8}", username), username
        assert not _taken_in_any_case(username)

    def test_the_account_being_renamed_does_not_count_against_its_own_name(self):
        own = UserFactory(username="alice@example.com", email="alice@example.com")

        assert available_username("alice@example.com", exclude_pk=own.pk) == "alice@example.com"

        UserFactory(username="ALICE@example.com", email="someone@example.com")
        assert available_username("alice@example.com", exclude_pk=own.pk) == "alice@example.com1"


# ============================================================
# Guest activation, when the name it would get is taken
# ============================================================


def _activate_from_the_emailed_link(guest):
    from accounts.services.guest_links import guest_path

    link = guest_path(guest, "activate_guest_account", "en")
    return APIClient().post(link, {"password": PASSWORD, "password_confirm": PASSWORD})


@pytest.mark.usefixtures("django_site", "guest_view_settings")
@pytest.mark.parametrize(
    "guest_email, taken_username",
    [
        ("guest_alice@example.com", "user_guest_alice@example.com"),
        ("alice@example.com", "Alice@Example.com"),
    ],
    ids=["reserved email, kept form taken", "email registered as a username"],
)
def test_a_guest_activates_even_when_the_name_it_would_get_is_taken(guest_email, taken_username):
    guest = AccountCreationService.create_guest_user(guest_email, "Alice", "Guest")
    other = UserFactory(username=taken_username, email="someone.else@example.com")
    other_password = other.password

    response = _activate_from_the_emailed_link(guest)

    assert response.status_code == 302
    assert response["Location"] == reverse("accounts:dashboard")
    guest.refresh_from_db()
    assert guest.check_password(PASSWORD)
    assert owns_email(guest)
    assert reserved_username_prefix(guest.username) is None
    assert not _taken_in_any_case(guest.username, other_than=guest)
    other.refresh_from_db()
    assert (other.username, other.password) == (taken_username, other_password)


def test_checkout_account_creation_numbers_a_name_already_taken_in_any_letter_case():
    _take("Bob")

    created, _message, user = AccountCreationService.create_account_during_checkout(
        email="bob@example.com", password=PASSWORD, send_confirmation=False
    )

    assert created is True
    assert user.username == "bob1"


# ============================================================
# Affiliate sign-up
# ============================================================


AFFILIATE_REGISTER_URL = "/api/affiliate/affiliates/register/"


@pytest.mark.parametrize(
    "email, taken_username",
    [
        ("aff@example.com", "aff@example.com"),
        ("aff@example.com", "AFF@example.com"),
        ("guest_aff@example.com", "user_guest_aff@example.com"),
    ],
    ids=["same name", "name in other case", "reserved email, kept form taken"],
)
def test_affiliate_sign_up_does_not_fail_when_the_name_is_taken(
    site_settings, email, taken_username
):
    _take(taken_username)

    response = APIClient().post(
        AFFILIATE_REGISTER_URL,
        {
            "email": email,
            "password": PASSWORD,
            "first_name": "Affie",
            "last_name": "Liate",
            "payment_email": email,
            "terms_accepted": True,
        },
        format="json",
    )

    assert response.status_code != 500, response.content
    user = User.objects.get(email=email)
    assert user.check_password(PASSWORD)
    assert reserved_username_prefix(user.username) is None
    assert not _taken_in_any_case(user.username, other_than=user)


# ============================================================
# Mobile sign-in (SSO) creating the account
# ============================================================


SSO_AUTHORIZE_URL = "/api/admin/auth/sso/mobile/authorize/"
SSO_CALLBACK_URL = "/api/admin/auth/sso/mobile/callback/"


def _sign_in_through_mobile_sso(email):
    """Run the Merchant app's SSO as the identity provider would, for a user with this email."""
    from admin_api.views import sso
    from core.models import SiteSettings
    from enterprise_sso.models import SSOProviderConfig

    site = SiteSettings.get_settings()
    site.admin_sso_enabled = True
    site.save()
    config = SSOProviderConfig.get_config()
    config.provider_name = "Test IdP"
    config.oidc_client_id = "client"
    config.set_client_secret("not-a-real-secret")
    config.oidc_authorization_endpoint = "https://idp.example/authorize"
    config.oidc_token_endpoint = "https://idp.example/token"
    config.oidc_userinfo_endpoint = "https://idp.example/userinfo"
    config.oidc_jwks_endpoint = "https://idp.example/jwks"
    config.auto_create_users = True
    config.restrict_to_staff = False
    config.idp_verifies_emails = False
    config.save()

    claims = {
        "sub": f"idp|{email}",  # single sign-on links accounts by the provider's subject
        "email": email,
        "email_verified": True,
        "given_name": "Sam",
        "family_name": "Sign-On",
    }
    client = APIClient()
    start = client.get(SSO_AUTHORIZE_URL, {"device_id": "device-0001"})
    assert start.status_code == 302, start.content
    state = parse_qs(urlsplit(start["Location"]).query)["state"][0]
    token_response = mock.Mock(**{"json.return_value": {"access_token": "access"}})
    userinfo_response = mock.Mock(**{"json.return_value": claims})
    with (
        # The app's sign-in reaches the identity provider through the outbound address guard.
        mock.patch.object(
            sso,
            "identity_provider_request",
            side_effect=lambda method, url, **kw: (
                token_response if method == "POST" else userinfo_response
            ),
        ),
        mock.patch("enterprise_sso.backends._apply_role_mapping", return_value=False),
    ):
        return client.get(SSO_CALLBACK_URL, {"code": "idp-code", "state": state})


@pytest.mark.parametrize(
    "email, taken, expected",
    [
        ("alice@corp.example", ["alice", "ALICE1"], "alice2"),
        ("guest_bob@corp.example", ["User_Guest_Bob"], "user_guest_bob1"),
    ],
    ids=["name taken in any case", "reserved email, kept form taken"],
)
def test_mobile_sso_creates_the_account_under_a_free_name(site_settings, email, taken, expected):
    _take(*taken)

    response = _sign_in_through_mobile_sso(email)

    assert response.status_code != 500
    user = User.objects.get(email=email)
    assert user.username == expected
    assert not _taken_in_any_case(user.username, other_than=user)


def test_mobile_sso_hands_the_app_its_one_time_code(site_settings):
    response = _sign_in_through_mobile_sso("carol@corp.example")

    assert response.status_code == 302
    location = urlsplit(response["Location"])
    assert location.scheme == "spwig-sso"
    assert "code" in parse_qs(location.query)
