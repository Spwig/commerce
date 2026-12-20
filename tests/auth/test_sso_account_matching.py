"""
Which account a first SSO sign-in may take, end to end.

The first sign-in finds the account by the email the identity provider vouched
for, and the provider's groups then make it staff or superuser. So an address
someone merely put on their own account must never win: a low-privilege staff
member who sets the owner's address on their account through the email page must
not become superuser when the owner first signs in. Accounts the sign-in may not
take (checkout guests, unconfirmed accounts) don't count against the owner either,
an account only single sign-on can open is linked rather than duplicated, and an
address that only looks the same once upper-cased ("ſ" for "s") is a different
address. Recording the provider-verified address never fails the sign-in.

Every test runs on the web callback and the Merchant app callback. The identity
provider is mocked; nothing leaves the test.
"""

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model

from accounts.services.email_ownership import confirm_email, owns_email
from enterprise_sso.models import SSOIdentity
from tests.auth.conftest import is_logged_in_as, password_login
from tests.auth.test_enterprise_sso_sign_in import (  # noqa: F401 (fixtures)
    claims_for,
    pat,
    sign_in,
    sso_config,
)
from tests.factories import UserFactory

User = get_user_model()

OWNER_EMAIL = "owner@shop.test"
OWNER_GROUP = "store-owners"
SUB = "idp|owner-4471"


@pytest.fixture
def owner_groups(sso_config):
    """The provider's "store-owners" group makes an account staff and superuser."""
    sso_config.staff_groups = OWNER_GROUP
    sso_config.superuser_groups = OWNER_GROUP
    sso_config.save()
    return sso_config


def owners_claims(email=OWNER_EMAIL):
    return claims_for(email=email, sub=SUB, email_verified=True, groups=[OWNER_GROUP])


@pytest.fixture
def insider(db):
    """A low-privilege staff member who signs in with a password and confirmed nothing."""
    return UserFactory(username="insider", email="insider@shop.test", password="Insider-pw-91!")


# ---------------------------------------------------------------------------
# The insider-to-superuser chain
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("auto_create", [False, True], ids=["no-auto-create", "auto-create"])
def test_staff_member_cannot_become_superuser_by_taking_the_owners_address(
    client, sign_in, owner_groups, insider, auto_create
):
    insider.is_staff = True
    insider.save(update_fields=["is_staff"])
    owner_groups.auto_create_users = auto_create
    owner_groups.save()

    # The insider puts the owner's address on their own account, as primary
    password_login(client, insider.email, password="Insider-pw-91!")
    assert is_logged_in_as(client, insider)
    client.post("/accounts/email/", {"action_add": "", "email": OWNER_EMAIL})
    client.post("/accounts/email/", {"action_primary": "", "email": OWNER_EMAIL})
    # ...then the owner signs in with single sign-on for the first time
    result = sign_in(owners_claims())

    insider.refresh_from_db()
    assert not insider.is_superuser
    assert result.user != insider
    assert not SSOIdentity.objects.filter(user=insider).exists()
    if auto_create:
        assert result.user is not None and result.user.is_superuser  # the owner's own account
    else:
        assert result.user is None


def _staff_manager():
    """A staff member whose role manages users ("Users & Roles: Full") and nothing else."""
    from django.contrib.auth.models import Group

    from staff_roles.models import StaffRole
    from staff_roles.services import invalidate_user_cache

    manager = UserFactory(username="manager", email="manager@shop.test", is_staff=True)
    group = Group.objects.create(name="sso-test-user-managers")
    StaffRole.objects.create(
        group=group,
        display_name="SSO test: user managers",
        can_access_admin=True,
        permission_categories={"users": "full"},
    )
    manager.groups.add(group)
    invalidate_user_cache(manager)
    return manager


def test_user_manager_cannot_become_superuser_by_setting_the_owners_address_in_the_admin(
    client, sign_in, owner_groups
):
    from django.urls import reverse

    from tests.auth.conftest import MODEL_BACKEND
    from tests.auth.test_enterprise_sso_sign_in import _BrowserForm

    manager = _staff_manager()
    client.force_login(manager, backend=MODEL_BACKEND)
    url = reverse("admin:auth_user_change", args=[manager.pk])
    page = client.get(url)
    assert page.status_code == 200
    form = _BrowserForm.from_page(page.content.decode(), "user_form")
    form.fill("email", OWNER_EMAIL)
    saved = client.post(url, form.submission({"_save": "Save"}))
    assert saved.status_code == 302, saved.content.decode()[:2000]
    manager.refresh_from_db()
    assert manager.email == OWNER_EMAIL and not manager.is_superuser

    sign_in(owners_claims())

    manager.refresh_from_db()
    assert not manager.is_superuser


# ---------------------------------------------------------------------------
# Only accounts the sign-in may take count
# ---------------------------------------------------------------------------


def test_guests_and_unconfirmed_accounts_with_the_address_do_not_block_the_owner(
    sign_in, sso_config
):
    owner = UserFactory(username="owner", email=OWNER_EMAIL, is_staff=True)
    User.objects.create_user(username="guest_7c1d2e", email=OWNER_EMAIL.upper(), password=None)
    UserFactory(username="signed-up-with-it", email=OWNER_EMAIL)  # password, never confirmed

    result = sign_in(owners_claims())

    assert result.user == owner
    assert SSOIdentity.objects.get(subject=SUB).user == owner


# ---------------------------------------------------------------------------
# Guests, and accounts only single sign-on can open
# ---------------------------------------------------------------------------


@pytest.fixture
def anyone_auto_created(sso_config):
    """Any account may sign in, and auto-create would make a new one if none is taken."""
    sso_config.restrict_to_staff = False
    sso_config.auto_create_users = True
    sso_config.save()
    return sso_config


def test_sso_only_account_is_linked_not_refused_or_duplicated(sign_in, anyone_auto_created):
    sso_only = User.objects.create_user(username="sam-sso", email=OWNER_EMAIL, password=None)
    accounts_before = User.objects.count()

    result = sign_in(owners_claims())

    assert result.user == sso_only
    assert User.objects.count() == accounts_before
    assert SSOIdentity.objects.get(subject=SUB).user == sso_only


def test_guest_named_account_that_used_sso_before_is_not_a_checkout_guest(
    sign_in, anyone_auto_created
):
    earlier = User.objects.create_user(username="guest_3f9a0b", email=OWNER_EMAIL, password=None)
    SSOIdentity.objects.create(
        issuer="https://previous-idp.example.test", subject="old|1", user=earlier
    )
    accounts_before = User.objects.count()

    result = sign_in(owners_claims())

    assert result.user == earlier
    assert User.objects.count() == accounts_before


def test_checkout_guest_is_never_taken_and_auto_create_makes_a_new_account(
    sign_in, anyone_auto_created
):
    guest = User.objects.create_user(username="guest_8e2f61", email=OWNER_EMAIL, password=None)

    result = sign_in(owners_claims())

    assert result.user is not None and result.user != guest
    assert not SSOIdentity.objects.filter(user=guest).exists()


# ---------------------------------------------------------------------------
# Addresses that only look alike in upper case
# ---------------------------------------------------------------------------

LOOK_ALIKES = [("ſtaff@shop.test", "staff@shop.test"), ("admın@shop.test", "admin@shop.test")]


@pytest.mark.parametrize("look_alike, real", LOOK_ALIKES, ids=["long-s", "dotless-i"])
def test_sso_never_matches_an_address_that_only_looks_alike_in_upper_case(
    sign_in, owner_groups, look_alike, real
):
    owner_groups.restrict_to_staff = False
    owner_groups.save()
    squatter = UserFactory(username="look-alike", email=look_alike)
    confirm_email(squatter)
    if not User.objects.filter(email__iexact=real, pk=squatter.pk).exists():
        pytest.skip("this database does not pair these characters case-insensitively")

    result = sign_in(owners_claims(email=real))

    squatter.refresh_from_db()
    assert result.user is None
    assert not squatter.is_staff and not squatter.is_superuser
    assert not SSOIdentity.objects.exists()


# ---------------------------------------------------------------------------
# Recording the verified address
# ---------------------------------------------------------------------------


def test_sso_confirms_the_address_without_taking_another_primary(sign_in, pat):
    # The account's address was changed by an admin; its primary record is the old one
    EmailAddress.objects.create(user=pat, email="old.pat@shop.test", primary=True, verified=True)

    result = sign_in(claims_for(sub=SUB, email_verified=True))

    assert result.user == pat
    assert owns_email(pat)
    rows = {a.email: a.primary for a in EmailAddress.objects.filter(user=pat)}
    assert rows == {"old.pat@shop.test": True, pat.email: False}


def test_confirming_an_address_on_an_account_without_one_makes_it_primary(db):
    user = UserFactory(username="fresh", email="fresh@shop.test")

    confirm_email(user)

    address = EmailAddress.objects.get(user=user)
    assert (address.email, address.primary, address.verified) == (user.email, True, True)
