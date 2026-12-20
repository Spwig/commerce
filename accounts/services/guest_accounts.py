"""
Which accounts are checkout guests, and the usernames kept for accounts the store makes.

A checkout guest is an account the store made for a customer who did not sign up: its
username starts with ``guest_`` and nobody can sign in to it (no password, no social
login). Its orders are reached only through links sent to its email address.

A ``guest_`` username alone proves nothing. Customers must never be able to pick one,
and code that treats an account as a guest (reusing it at checkout, turning it into a
full account, merging other guests into it) must also check that nobody can sign in to
it. A social sign-up has no password either, so "no password" alone is not enough.
"""

import secrets

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import UNUSABLE_PASSWORD_PREFIX
from django.core.exceptions import ValidationError
from django.db.models import BooleanField, Count, Exists, ExpressionWrapper, F, OuterRef, Q
from django.db.models.functions import Lower
from django.utils.translation import gettext_lazy as _

GUEST_USERNAME_PREFIX = "guest_"

# Usernames the store gives accounts it makes itself: checkout guests and POS walk-ins.
RESERVED_USERNAME_PREFIXES = (GUEST_USERNAME_PREFIX, "pos_walkin_")

# Put in front of a username built from customer input that would start with a reserved prefix.
_UNRESERVED_USERNAME_PREFIX = "user_"

# Numbered tries before available_username() falls back to a random suffix, so that
# usernames someone registered in advance cannot make the search long.
_MAX_NUMBERED_TRIES = 100


def reserved_username_prefix(username: str | None) -> str | None:
    """Return the reserved prefix a username starts with, ignoring case, or None."""
    lowered = (username or "").lower()
    for prefix in RESERVED_USERNAME_PREFIXES:
        if lowered.startswith(prefix):
            return prefix
    return None


def validate_unreserved_username(username: str | None) -> None:
    """Refuse a username a customer chose that starts with a prefix the store reserves."""
    prefix = reserved_username_prefix(username)
    if prefix:
        raise ValidationError(
            _('Usernames starting with "%(prefix)s" are reserved. Please choose another.'),
            code="reserved_username",
            params={"prefix": prefix},
        )


def unreserved_username(candidate: str) -> str:
    """Keep a username built from customer input, such as an email address, clear of reserved prefixes."""
    if reserved_username_prefix(candidate):
        return f"{_UNRESERVED_USERNAME_PREFIX}{candidate}"
    return candidate


def available_username(candidate: str, exclude_pk=None) -> str:
    """
    Build a username from customer input that is clear of reserved prefixes and not taken.

    A username another account already uses, in any letter case, gets a number after
    it ("bob", "bob1", "bob2", ...), as checkout account creation always did; after
    a hundred tries a random suffix instead. The result always fits the username
    field. ``exclude_pk`` is the account being renamed, whose own username never
    counts as taken.
    """
    User = get_user_model()
    max_length = User._meta.get_field("username").max_length
    others = User.objects.all() if exclude_pk is None else User.objects.exclude(pk=exclude_pk)
    base = unreserved_username(candidate)

    def with_suffix(suffix: str) -> str:
        return f"{base[: max_length - len(suffix)]}{suffix}"

    username = with_suffix("")
    counter = 1
    while others.filter(username__iexact=username).exists():
        if counter > _MAX_NUMBERED_TRIES:
            username = with_suffix(f"_{secrets.token_hex(4)}")
        else:
            username = with_suffix(str(counter))
            counter += 1
    return username


def _social_logins():
    """Social logins linked to the user of the outer query."""
    from allauth.socialaccount.models import SocialAccount

    return SocialAccount.objects.filter(user=OuterRef("pk"))


def can_sign_in(user) -> bool:
    """Tell whether someone can sign in to the account: it has a password or a social login."""
    if user.has_usable_password():
        return True
    from allauth.socialaccount.models import SocialAccount

    return SocialAccount.objects.filter(user=user).exists()


def is_guest_account(user) -> bool:
    """Tell whether an account is a checkout guest: a guest_ username and nobody can sign in to it."""
    return user.username.startswith(GUEST_USERNAME_PREFIX) and not can_sign_in(user)


def guest_accounts(queryset=None):
    """Narrow a user queryset to checkout guests: a guest_ username, no password, no social login."""
    if queryset is None:
        queryset = get_user_model().objects.all()
    return queryset.filter(
        username__startswith=GUEST_USERNAME_PREFIX,
        password__startswith=UNUSABLE_PASSWORD_PREFIX,
    ).filter(~Exists(_social_logins()))


def without_unconfirmed_accounts(queryset):
    """
    Leave out accounts someone can sign in to that never confirmed their email.

    Anyone can register any email, so such an account may belong to a stranger, not to
    the owner of the address. Kept: accounts that confirmed their email, records nobody
    can sign in to (checkout guests, walk-ins), and accounts without an email.
    """
    from allauth.account.models import EmailAddress

    confirmed = EmailAddress.objects.filter(
        user=OuterRef("pk"), email__iexact=OuterRef("email"), verified=True
    )
    can_sign_in_q = Q(Exists(_social_logins())) | ~Q(password__startswith=UNUSABLE_PASSWORD_PREFIX)
    return queryset.exclude(can_sign_in_q & ~Q(email="") & ~Q(Exists(confirmed)))


def find_suspect_guest_accounts():
    """List accounts with a guest_ username that someone can sign in to, with their order counts."""
    return (
        get_user_model()
        .objects.filter(username__startswith=GUEST_USERNAME_PREFIX)
        .annotate(has_social_login=Exists(_social_logins()))
        .filter(Q(has_social_login=True) | ~Q(password__startswith=UNUSABLE_PASSWORD_PREFIX))
        .annotate(order_count=Count("orders"))
        .order_by("date_joined", "pk")
    )


# Why find_possible_guest_takeovers() lists an account, by annotation name.
POSSIBLE_TAKEOVER_SIGNS = {
    "renamed_to_lowered_email": "username is the email in lower case, but the email is not",
    "order_email_in_other_case": "has an order whose email differs only in letter case",
    "order_older_than_account": "has an order placed before the account was created",
}


def find_possible_guest_takeovers():
    """
    List accounts someone can sign in to that show signs of having taken over guest orders.

    Up to Spwig 1.9.1, the convert-guest API renamed an account with a guest_ username to
    its email in lower case, moved every guest with that email into it, and deleted the
    guests. Such an account no longer has a guest_ username, but leaves these signs: its
    username is its email in lower case while the stored email is not; it holds an order
    whose email differs from its own only in letter case; or it holds an order placed
    before it existed (imported orders are left out). Each sign has legitimate causes
    too, so the result is a list to review. Accounts with a guest_ username are left to
    find_suspect_guest_accounts().
    """
    from allauth.account.models import EmailAddress

    from orders.models import Order

    owned_orders = Order.objects.filter(user=OuterRef("pk"))
    return (
        get_user_model()
        .objects.exclude(username__startswith=GUEST_USERNAME_PREFIX)
        .annotate(has_social_login=Exists(_social_logins()))
        .filter(Q(has_social_login=True) | ~Q(password__startswith=UNUSABLE_PASSWORD_PREFIX))
        .annotate(
            lowered_email=Lower("email"),
            renamed_to_lowered_email=ExpressionWrapper(
                Q(username=F("lowered_email")) & ~Q(email=F("lowered_email")),
                output_field=BooleanField(),
            ),
            order_email_in_other_case=Exists(
                owned_orders.filter(email__iexact=OuterRef("email")).exclude(
                    email=OuterRef("email")
                )
            ),
            order_older_than_account=Exists(
                owned_orders.filter(
                    created_at__lt=OuterRef("date_joined"), migration_job__isnull=True
                )
            ),
            email_confirmed=Exists(
                EmailAddress.objects.filter(
                    user=OuterRef("pk"), email__iexact=OuterRef("email"), verified=True
                )
            ),
        )
        .filter(
            Q(renamed_to_lowered_email=True)
            | Q(order_email_in_other_case=True)
            | Q(order_older_than_account=True)
        )
        .annotate(order_count=Count("orders"))
        .order_by("date_joined", "pk")
    )
