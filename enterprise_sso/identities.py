"""
Which Spwig account a single sign-on belongs to.

Both SSO sign-ins (the web admin's OIDC callback and the Merchant app's mobile
callback) use these, so they find, refuse and link accounts the same way.

An identity-provider account is named by an issuer and a subject ("sub") that never
changes. Once an SSO sign-in has succeeded, that pair is linked to the account
(``SSOIdentity``) and every later sign-in finds the account through the link alone.

The first sign-in has only the email address to go on, and anyone can register a
storefront account with someone else's address. So an account found by email is
taken over only when the store knows it belongs to that person, or nobody but the
identity provider's person can use it:
- an account whose owner confirmed the address;
- a staff account;
- an account with no usable password and no social login, which only single
  sign-on can open (an SSO-only account, such as one auto-create made).
Never one whose address is on record as unconfirmed, staff or not: a person can
put any address on their own account without confirming it.
A checkout guest (a guest_ username, no password, and no social or SSO sign-in
ever) never is. Anything else is refused, or, with auto-create on, the person gets
a new account. Role mapping only ever runs on an account found this way, so it can
never make a squatted account staff.

Stores upgrading from a version without links have none: each person's first SSO
sign-in after the upgrade links them if the account passes this rule (every staff
account does).
"""

import logging
from dataclasses import dataclass

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

logger = logging.getLogger(__name__)

# Why no account was found. Every reason gets the same answer from the sign-in,
# so the person signing in cannot tell which accounts exist.
NO_SUBJECT = "no_subject"
NO_ISSUER = "no_issuer"
NO_ACCOUNT = "no_account"
SEVERAL_ACCOUNTS = "several_accounts"
NOT_CONFIRMED = "not_confirmed"
LINKED_TO_SOMEONE_ELSE = "linked_to_someone_else"


@dataclass(frozen=True)
class SSOAccountMatch:
    """The account an SSO sign-in belongs to, or why there is none."""

    user: object = None
    reason: str = ""
    # Whether auto-create may give the person a new account instead.
    may_create: bool = False


def known_issuer(config):
    """
    Return the identity provider's issuer, as it names itself, or ''.

    That is the configured Issuer, else the ``issuer`` of the provider's discovery
    document, which is then stored so it never depends on fetching it again. With
    manually entered endpoints and no Issuer, it is unknown.
    """
    stored = (config.oidc_issuer or "").strip()
    if stored or not config.oidc_discovery_url:
        return stored
    from .backends import _get_discovery_document
    from .models import SSOProviderConfig

    issuer = _get_discovery_document(config.oidc_discovery_url).get("issuer")
    if not isinstance(issuer, str) or not issuer.strip():
        return ""
    issuer = issuer.strip()
    SSOProviderConfig.objects.filter(pk=config.pk).update(oidc_issuer=issuer)
    config.oidc_issuer = issuer
    return issuer


def derived_issuer(config):
    """The provider's name made from its configured URLs: what links used before the issuer was stored."""
    url = (config.oidc_discovery_url or config.oidc_authorization_endpoint or "").strip()
    suffix = "/.well-known/openid-configuration"
    if url.endswith(suffix):
        url = url[: -len(suffix)]
    return url.rstrip("/")


def sso_issuer(config):
    """
    Name the store's identity provider for links, or '' when it can't be known yet.

    Its own issuer (``known_issuer``), so editing how a URL is written keeps every
    link. With manual endpoints and no Issuer set, the name made from the URLs.
    With a discovery URL whose document can't be read, '' and the sign-in is
    refused, rather than linking under a name that would change.
    """
    issuer = known_issuer(config)
    if issuer:
        return issuer
    if config.oidc_discovery_url:
        return ""
    return derived_issuer(config)


def _issuers_for_links(config, issuer):
    """The issuer, and the URL-made name links were stored under before it."""
    names = [issuer]
    legacy = derived_issuer(config)
    if legacy and legacy != issuer:
        names.append(legacy)
    return names


def sso_subject(claims):
    """Return the identity provider's permanent identifier for the person, or ''."""
    subject = claims.get("sub") if isinstance(claims, dict) else None
    return subject.strip() if isinstance(subject, str) else ""


def has_social_login(user):
    """Tell whether the account signs in through a social login (Google, Apple, ...)."""
    from allauth.socialaccount.models import SocialAccount

    return SocialAccount.objects.filter(user=user).exists()


def has_sso_history(user):
    """Tell whether single sign-on has ever been linked to the account, at any provider."""
    from .models import SSOIdentity

    return SSOIdentity.objects.filter(user=user).exists()


def is_checkout_guest(user):
    """A checkout guest: a guest_ username and no password, never signed in by social login or SSO."""
    from accounts.services.guest_accounts import is_guest_account

    return is_guest_account(user) and not has_social_login(user) and not has_sso_history(user)


def has_unconfirmed_address_on_record(user):
    """Tell whether the account's address is on record as never confirmed by its owner."""
    from allauth.account.models import EmailAddress

    return EmailAddress.objects.filter(user=user, email__iexact=user.email, verified=False).exists()


def may_link_by_email(user):
    """Tell whether a first SSO sign-in may take over this account, found by its email address."""
    from accounts.services.email_ownership import owns_email

    if is_checkout_guest(user):
        return False
    owned = owns_email(user)
    # The account's owner put this address on it without confirming it (for
    # example by making it primary on the account's email page): it is not
    # theirs, staff or not.
    if not owned and has_unconfirmed_address_on_record(user):
        return False
    if owned or user.is_staff:
        return True
    # Nobody can sign in to it but through single sign-on, so a squatter gains
    # nothing: this is an SSO-only account (made by auto-create, or used with an
    # earlier provider).
    return not user.has_usable_password() and not has_social_login(user)


def find_sso_account(config, claims):
    """Find the account an SSO sign-in belongs to: by its link, or once by a trusted email match."""
    from .models import SSOIdentity

    subject = sso_subject(claims)
    if not subject:
        return SSOAccountMatch(reason=NO_SUBJECT)
    issuer = sso_issuer(config)
    if not issuer:
        return SSOAccountMatch(reason=NO_ISSUER)
    issuers = _issuers_for_links(config, issuer)

    links = {
        link.issuer: link
        for link in SSOIdentity.objects.filter(issuer__in=issuers, subject=subject).select_related(
            "user"
        )
    }
    link = links.get(issuer) or next(iter(links.values()), None)
    if link is not None:
        if link.issuer != issuer:
            # Stored before the issuer was known: move it to the issuer.
            SSOIdentity.objects.filter(pk=link.pk).update(issuer=issuer)
        return SSOAccountMatch(user=link.user)

    email = claims.get(config.claim_email)
    if not isinstance(email, str) or not email.strip():
        return SSOAccountMatch(reason=NO_ACCOUNT)
    from accounts.services.email_matching import accounts_with_email

    matches = accounts_with_email(get_user_model().objects.order_by("pk"), email)
    if not matches:
        return SSOAccountMatch(reason=NO_ACCOUNT, may_create=True)
    # Only accounts the sign-in may take count. Otherwise anyone could block an
    # owner's first sign-in by checking out as a guest, or signing up, with
    # their address.
    candidates = [user for user in matches if may_link_by_email(user)]
    if len(candidates) > 1:
        return SSOAccountMatch(reason=SEVERAL_ACCOUNTS)
    if not candidates:
        return SSOAccountMatch(reason=NOT_CONFIRMED, may_create=True)
    user = candidates[0]
    # An account already linked to another person at this provider stays theirs,
    # even if the provider now gives someone else its address.
    if SSOIdentity.objects.filter(user=user, issuer__in=issuers).exists():
        return SSOAccountMatch(reason=LINKED_TO_SOMEONE_ELSE)
    return SSOAccountMatch(user=user)


def link_sso_identity(config, claims, user):
    """Link the identity provider's person to ``user`` after a successful SSO sign-in."""
    from .models import SSOIdentity

    subject = sso_subject(claims)
    issuer = sso_issuer(config)
    if not subject or not issuer:
        return None
    try:
        with transaction.atomic():
            link, _created = SSOIdentity.objects.get_or_create(
                issuer=issuer, subject=subject, defaults={"user": user}
            )
    except IntegrityError:
        link = SSOIdentity.objects.filter(issuer=issuer, subject=subject).first()
    return link


def confirm_email_vouched_for_by_idp(claims, user):
    """
    Record the account's address as confirmed when the provider said, in this sign-in, it verified it.

    Only an explicit ``email_verified`` true counts, never the store's "my provider
    only issues verified addresses" switch, and only for the address that claim is
    about (the ``email`` claim) when it is the account's own address. The rest of
    the store then treats the address as the account owner's (``owns_email``).
    """
    from accounts.services.email_ownership import confirm_email

    from .claims import says_email_verified

    if not says_email_verified(claims):
        return False
    email = claims.get("email")
    if not isinstance(email, str) or not user.email:
        return False
    if email.strip().lower() != user.email.strip().lower():
        return False
    # Recording it must never fail the sign-in it follows.
    try:
        with transaction.atomic():
            confirm_email(user)
    except IntegrityError:
        logger.warning("SSO sign-in: could not record account %s's address as confirmed", user.pk)
        return False
    return True
