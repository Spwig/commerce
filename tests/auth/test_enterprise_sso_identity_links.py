"""
Enterprise SSO links each identity-provider person to one account.

The provider names a person by a subject ("sub") that never changes. After a
successful sign-in the subject is linked to the account, and later sign-ins find
the account through the link alone, whatever email the provider then sends. The
first sign-in has only the email to go on, and anyone can register a storefront
account with someone else's address, so it links only to a staff account or one
whose owner confirmed the address; a checkout guest never. Role mapping only runs
on the account the sign-in settles on, so a squatted account is never made staff.

A sign-in also confirms the account's address for the store when the provider
explicitly said, in that sign-in, that it verified that same address.

Every test runs on the web callback and the Merchant app callback unless named
for one of them. The identity provider is mocked; nothing leaves the test.
"""

import pytest
from django.contrib.auth import get_user_model

from accounts.services.email_ownership import confirm_email, owns_email
from enterprise_sso.models import SSOIdentity
from tests.auth.test_enterprise_sso_sign_in import (  # noqa: F401 (fixtures)
    NEW_EMAIL,
    STAFF_EMAIL,
    STAFF_GROUP,
    _app_params,
    app_callback,
    claims_for,
    pat,
    sign_in,
    sso_config,
    web_sign_in,
)
from tests.factories import UserFactory

User = get_user_model()

SUB = "idp|person-0001"
OTHER_SUB = "idp|person-0002"
SUPERUSER_GROUP = "spwig-owners"


def staff_claims(sub=SUB, email=STAFF_EMAIL, **extra):
    """What the provider says about the staff member: verified address, permanent subject."""
    return claims_for(email=email, sub=sub, email_verified=True, **extra)


def linked_subjects(user):
    return sorted(SSOIdentity.objects.filter(user=user).values_list("subject", flat=True))


def customer(email=STAFF_EMAIL, username="registered", confirmed=False):
    """A storefront account with a password, whose owner may or may not have confirmed the address."""
    user = UserFactory(username=username, email=email)
    if confirmed:
        confirm_email(user)
    return user


def checkout_guest(email=STAFF_EMAIL):
    """An account checkout made: guest_ username, no password, no social login."""
    return User.objects.create_user(username="guest_5e1f9a", email=email, password=None)


@pytest.fixture
def anyone_may_sign_in(sso_config):
    """Turn "Restrict to Staff" off, so the account-matching rule alone decides."""
    sso_config.restrict_to_staff = False
    sso_config.save()
    return sso_config


@pytest.fixture
def role_mapping(sso_config):
    """Provider groups that make an account staff or superuser."""
    sso_config.staff_groups = STAFF_GROUP
    sso_config.superuser_groups = SUPERUSER_GROUP
    sso_config.save()
    return [STAFF_GROUP, SUPERUSER_GROUP]


# ---------------------------------------------------------------------------
# The first sign-in: which accounts an email match may link
# ---------------------------------------------------------------------------


def test_first_sso_sign_in_links_a_staff_account(sign_in, pat):
    result = sign_in(staff_claims())

    assert result.user == pat
    assert linked_subjects(pat) == [SUB]


def test_first_sso_sign_in_links_an_account_that_confirmed_the_address(sign_in, anyone_may_sign_in):
    owner_of_address = customer(confirmed=True)

    result = sign_in(staff_claims())

    assert result.user == owner_of_address
    assert linked_subjects(owner_of_address) == [SUB]


def test_first_sso_sign_in_never_takes_over_an_unconfirmed_account(sign_in, anyone_may_sign_in):
    registered = customer(confirmed=False)

    result = sign_in(staff_claims())

    assert result.user is None
    assert not SSOIdentity.objects.exists()
    registered.refresh_from_db()
    assert registered.last_login is None


def test_sso_never_links_a_checkout_guest_even_with_a_confirmed_address(
    sign_in, anyone_may_sign_in
):
    guest = checkout_guest()
    confirm_email(guest)

    result = sign_in(staff_claims())

    assert result.user is None
    assert not SSOIdentity.objects.exists()


def test_sso_refuses_an_account_linked_to_someone_else_at_the_provider(sign_in, pat, sso_config):
    assert sign_in(staff_claims(sub=SUB)).user == pat
    sso_config.auto_create_users = True
    sso_config.save()
    accounts_before = User.objects.count()

    # The provider now gives pat's address to a different person
    result = sign_in(staff_claims(sub=OTHER_SUB))

    assert result.user is None
    assert linked_subjects(pat) == [SUB]
    assert not SSOIdentity.objects.filter(subject=OTHER_SUB).exists()
    assert User.objects.count() == accounts_before


def test_sso_refuses_several_matching_accounts_and_links_none(sign_in, sso_config):
    sso_config.auto_create_users = True
    sso_config.save()
    UserFactory(username="pat-a", email="Pat.Staff@shop.test", is_staff=True)
    UserFactory(username="pat-b", email="pat.staff@shop.test", is_staff=True)
    accounts_before = User.objects.count()

    result = sign_in(staff_claims())

    assert result.user is None
    assert not SSOIdentity.objects.exists()
    assert User.objects.count() == accounts_before


# ---------------------------------------------------------------------------
# A squatted address: never made staff, and the staff member gets their own account
# ---------------------------------------------------------------------------


def test_account_registered_with_a_staff_members_email_is_never_made_staff(
    sign_in, sso_config, role_mapping
):
    squatter = customer(username="squatter", confirmed=False)

    result = sign_in(staff_claims(groups=role_mapping))

    assert result.user is None
    squatter.refresh_from_db()
    assert not squatter.is_staff and not squatter.is_superuser
    assert not SSOIdentity.objects.exists()


def test_with_auto_create_the_staff_member_gets_a_new_account_found_later_by_its_link(
    sign_in, sso_config, role_mapping
):
    sso_config.auto_create_users = True
    sso_config.save()
    squatter = customer(username="squatter", confirmed=False)

    first = sign_in(staff_claims(groups=[STAFF_GROUP]))

    assert first.user is not None and first.user != squatter
    assert first.user.is_staff
    assert first.user.email.lower() == STAFF_EMAIL
    assert linked_subjects(first.user) == [SUB]
    squatter.refresh_from_db()
    assert not squatter.is_staff
    accounts_after_first = User.objects.count()

    # Two accounts now share the address; the link alone decides
    again = sign_in(staff_claims(groups=[STAFF_GROUP]))

    assert again.user == first.user
    assert User.objects.count() == accounts_after_first


def _confirmed_customer_linked_to_someone_else(sign_in):
    linked = customer(username="linked", confirmed=True)
    assert sign_in(staff_claims(sub=OTHER_SUB)).user == linked
    return linked


@pytest.mark.parametrize(
    "refusal", ["unconfirmed account", "checkout guest", "linked to someone else"]
)
def test_role_mapping_never_runs_on_an_account_the_sign_in_refuses(
    sign_in, anyone_may_sign_in, role_mapping, refusal
):
    account = {
        "unconfirmed account": lambda: customer(confirmed=False),
        "checkout guest": checkout_guest,
        "linked to someone else": lambda: _confirmed_customer_linked_to_someone_else(sign_in),
    }[refusal]()

    result = sign_in(staff_claims(sub=SUB, groups=role_mapping))

    assert result.user is None
    account.refresh_from_db()
    assert not account.is_staff and not account.is_superuser


# ---------------------------------------------------------------------------
# Later sign-ins: the link, not the email
# ---------------------------------------------------------------------------


def test_linked_staff_member_is_found_after_the_provider_changes_their_email(sign_in, pat):
    assert sign_in(staff_claims()).user == pat
    # Someone else now has the new address in the store
    customer(email="pat.renamed@shop.test", username="namesake", confirmed=True)

    result = sign_in(staff_claims(email="pat.renamed@shop.test"))

    assert result.user == pat


def test_web_sso_refuses_an_id_token_and_userinfo_naming_different_people(sso_config, pat):
    refused = web_sign_in(staff_claims(), id_token_sub=OTHER_SUB)

    assert refused.user is None
    assert not SSOIdentity.objects.exists()
    assert web_sign_in(staff_claims()).user == pat  # the same claims with matching subjects


# ---------------------------------------------------------------------------
# The Merchant app: one code for every refusal about accounts
# ---------------------------------------------------------------------------


def _set_up_refusal(refusal, sso_config, pat):
    if refusal == "no account":
        return staff_claims(email="nobody@shop.test")
    if refusal == "several accounts":
        UserFactory(username="pat-twin", email="PAT.STAFF@shop.test", is_staff=True)
    elif refusal == "unconfirmed account":
        pat.delete()
        sso_config.restrict_to_staff = False
        sso_config.save()
        customer(confirmed=False)
    elif refusal == "linked to someone else":
        assert _app_params(app_callback(staff_claims(sub=OTHER_SUB))).get("code")
    elif refusal == "disabled account":
        pat.is_active = False
        pat.save(update_fields=["is_active"])
    elif refusal == "not staff":
        pat.delete()
        customer(confirmed=True)
    return staff_claims()


@pytest.mark.parametrize(
    "refusal",
    [
        "no account",
        "several accounts",
        "unconfirmed account",
        "linked to someone else",
        "disabled account",
        "not staff",
    ],
)
def test_app_sso_gives_one_code_for_every_refusal_about_accounts(sso_config, pat, refusal):
    claims = _set_up_refusal(refusal, sso_config, pat)

    resp = app_callback(claims)

    assert resp.status_code == 302
    assert _app_params(resp) == {"error": ["sign_in_refused"]}


# ---------------------------------------------------------------------------
# Confirming the address
# ---------------------------------------------------------------------------


def test_sso_with_a_verified_matching_email_confirms_the_address(sign_in, pat):
    assert not owns_email(pat)

    assert sign_in(staff_claims(email="PAT.STAFF@shop.test")).user == pat

    assert owns_email(pat)


def test_sso_allowed_only_by_the_provider_switch_does_not_confirm_the_address(
    sign_in, pat, sso_config
):
    sso_config.idp_verifies_emails = True
    sso_config.save()

    assert sign_in(claims_for(sub=SUB)).user == pat  # no email_verified claim at all

    assert not owns_email(pat)


def test_sso_through_the_link_with_another_email_does_not_confirm_the_address(
    sign_in, pat, sso_config
):
    sso_config.idp_verifies_emails = True
    sso_config.save()
    assert sign_in(claims_for(sub=SUB)).user == pat  # links, confirms nothing
    assert not owns_email(pat)

    result = sign_in(staff_claims(email="pat.renamed@shop.test"))

    assert result.user == pat
    assert not owns_email(pat)
    from allauth.account.models import EmailAddress

    assert not EmailAddress.objects.filter(email__iexact="pat.renamed@shop.test").exists()


def test_sso_confirms_a_new_accounts_address_only_when_the_provider_said_it_verified_it(
    sign_in, sso_config, role_mapping
):
    """Auto-created accounts too: a verified claim confirms, the switch alone does not."""
    sso_config.auto_create_users = True
    sso_config.idp_verifies_emails = True
    sso_config.save()

    verified = sign_in(staff_claims(email=NEW_EMAIL, groups=[STAFF_GROUP]))
    switch_only = sign_in(
        claims_for(email="other.new@shop.test", sub=OTHER_SUB, groups=[STAFF_GROUP])
    )

    assert owns_email(verified.user)
    assert switch_only.user is not None and not owns_email(switch_only.user)
