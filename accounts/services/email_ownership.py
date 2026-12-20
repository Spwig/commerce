"""Whether an account's email address is proven to belong to its user."""

from django.db.models import Q
from django.utils import timezone


def owns_email(user) -> bool:
    """
    Check that the user has confirmed the account's email address.

    Anyone can create an account with any address. Nothing that was only sent to that
    address may be shown to them before they have followed the link in our email.
    """
    from allauth.account.models import EmailAddress

    return bool(user.email) and (
        EmailAddress.objects.filter(user=user, email__iexact=user.email, verified=True).exists()
    )


def confirm_email(user) -> None:
    """
    Record that the user has proved that the account's email address is theirs.

    Does nothing if another account has already confirmed the address. Only one can.
    A new record is the account's primary address only if it has none yet: an
    account whose address was changed keeps its old primary record, and allauth
    allows one primary per account.
    """
    from allauth.account.models import EmailAddress

    same = EmailAddress.objects.filter(email__iexact=user.email)
    if same.filter(verified=True).exclude(user=user).exists():
        return
    if same.filter(user=user).update(verified=True):
        # A queryset update sends no post_save, so note the change here
        note_email_confirmed(user.pk)
    else:
        # Never a second primary address: only one may be primary
        has_primary = EmailAddress.objects.filter(user=user, primary=True).exists()
        EmailAddress.objects.create(
            user=user, email=user.email, primary=not has_primary, verified=True
        )


def note_email_confirmed(user_id) -> None:
    """
    Mark the customer as changed now that they have confirmed an email address.

    Moves their profile's updated_at forward. The till's incremental customer sync sends
    customers whose profile changed since its last sync, so an account it left out while
    unconfirmed reaches it once confirmed.
    """
    from accounts.models import CustomerProfile

    if not CustomerProfile.objects.filter(user_id=user_id).update(updated_at=timezone.now()):
        CustomerProfile.objects.get_or_create(user_id=user_id)  # new, so updated now


def record_email_set_by_staff(user, acting_user=None) -> None:
    """
    Record who vouches for an address that staff, an import or the till put on an account.

    A superuser (the store owner) setting it vouches for it, so it is recorded as
    confirmed. Anyone else, an import or the till records it as unconfirmed: nothing
    that trusts confirmed addresses (single sign-on's first link among them) takes
    it as the account's until its owner confirms it. An address already on record
    for the account keeps its state.
    """
    from allauth.account.models import EmailAddress

    if not user.email:
        return
    if acting_user is not None and getattr(acting_user, "is_superuser", False):
        confirm_email(user)
        return
    if EmailAddress.objects.filter(user=user, email__iexact=user.email).exists():
        return
    has_primary = EmailAddress.objects.filter(user=user, primary=True).exists()
    EmailAddress.objects.create(
        user=user, email=user.email, primary=not has_primary, verified=False
    )


def messages_of(user) -> Q:
    """Match a customer's messages to the store, and those sent before they had an account."""
    own = Q(user=user)
    if owns_email(user):
        own |= Q(email__iexact=user.email, user__isnull=True)
    return own
