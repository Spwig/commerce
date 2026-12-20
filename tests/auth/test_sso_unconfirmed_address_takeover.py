"""
An address put on an account without confirming it never wins that account an SSO link.

allauth (0.63) lets an account with no confirmed address make any address primary,
which rewrites the account's email. A low-privilege staff member could set the
owner's address that way, and the owner's first single sign-on, matched by email,
would link to the insider's account and give it the owner's roles. Two things stop
that: the account email page refuses an unconfirmed address as primary, and SSO
never takes over an account whose address is on record as unconfirmed, staff or not.
"""

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model

from enterprise_sso.models import SSOIdentity
from tests.auth.conftest import MODEL_BACKEND, password_login
from tests.auth.test_enterprise_sso_sign_in import (  # noqa: F401  (fixture)
    app_sign_in,
    claims_for,
    sso_config,
    web_sign_in,
)
from tests.factories import UserFactory

User = get_user_model()

OWNER_EMAIL = "owner@shop.test"
OWNER_GROUP = "store-owners"


@pytest.fixture(params=["web", "app"])
def sign_in(request, sso_config):  # noqa: F811
    sso_config.staff_groups = OWNER_GROUP
    sso_config.superuser_groups = OWNER_GROUP
    sso_config.save()
    return web_sign_in if request.param == "web" else app_sign_in


def owners_claims():
    return claims_for(email=OWNER_EMAIL, email_verified=True, groups=[OWNER_GROUP])


@pytest.fixture
def insider(db):
    """A low-privilege staff member who signs in with a password and confirmed nothing."""
    return UserFactory(username="insider", email="insider@shop.test", is_staff=True)


# ---------------------------------------------------------------------------
# The account email page
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("staff", [False, True], ids=["customer", "staff"])
def test_unconfirmed_address_cannot_become_primary_without_any_confirmed_address(client, staff):
    user = UserFactory(username="someone", email="someone@shop.test", is_staff=staff)
    assert not EmailAddress.objects.filter(user=user, verified=True).exists()
    client.force_login(user, backend=MODEL_BACKEND)

    client.post("/accounts/email/", {"action_add": "", "email": OWNER_EMAIL})
    client.post("/accounts/email/", {"action_primary": "", "email": OWNER_EMAIL})

    user.refresh_from_db()
    assert user.email == "someone@shop.test"
    added = EmailAddress.objects.get(user=user, email=OWNER_EMAIL)
    assert not added.primary and not added.verified


def test_unconfirmed_address_cannot_replace_an_unconfirmed_primary(client, customer_unverified):
    password_login(client, customer_unverified.email)

    client.post("/accounts/email/", {"action_add": "", "email": OWNER_EMAIL})
    client.post("/accounts/email/", {"action_primary": "", "email": OWNER_EMAIL})

    customer_unverified.refresh_from_db()
    assert customer_unverified.email == "unverified@shop.test"


def test_confirmed_address_can_still_become_primary(client, customer):
    EmailAddress.objects.create(user=customer, email="second@shop.test", verified=True)
    password_login(client, customer.email)

    client.post("/accounts/email/", {"action_primary": "", "email": "second@shop.test"})

    customer.refresh_from_db()
    assert customer.email == "second@shop.test"


# ---------------------------------------------------------------------------
# SSO never takes over an account whose address is on record as unconfirmed
# ---------------------------------------------------------------------------


def _insider_holds_the_owners_address(insider):
    """The state allauth allowed: the owner's address made primary, never confirmed."""
    EmailAddress.objects.create(user=insider, email=OWNER_EMAIL, primary=True, verified=False)
    insider.email = OWNER_EMAIL
    insider.save()


def test_owners_first_sso_sign_in_never_lands_on_the_insiders_account(sign_in, insider):
    _insider_holds_the_owners_address(insider)

    result = sign_in(owners_claims())

    insider.refresh_from_db()
    assert result.user is None
    assert not insider.is_superuser
    assert not SSOIdentity.objects.filter(user=insider).exists()
    assert not EmailAddress.objects.filter(user=insider, verified=True).exists()


def test_with_auto_create_the_owner_gets_their_own_account_and_the_insider_nothing(
    sign_in, insider, sso_config
):
    sso_config.auto_create_users = True
    sso_config.save()
    _insider_holds_the_owners_address(insider)

    result = sign_in(owners_claims())

    insider.refresh_from_db()
    assert result.user is not None and result.user != insider
    assert result.user.is_superuser
    assert not insider.is_superuser
    assert SSOIdentity.objects.get().user == result.user


def test_admin_made_staff_with_no_address_records_still_link(sign_in):
    owner = UserFactory(username="owner", email=OWNER_EMAIL, is_staff=True)
    assert not EmailAddress.objects.filter(user=owner).exists()

    result = sign_in(owners_claims())

    assert result.user == owner
    assert SSOIdentity.objects.get().user == owner


def test_customer_with_an_unconfirmed_address_on_record_is_not_taken_over(sign_in, sso_config):
    sso_config.restrict_to_staff = False
    sso_config.save()
    shopper = UserFactory(username="shopper", email=OWNER_EMAIL)
    EmailAddress.objects.create(user=shopper, email=OWNER_EMAIL, primary=True, verified=False)

    result = sign_in(owners_claims())

    shopper.refresh_from_db()
    assert result.user is None
    assert not shopper.is_staff
