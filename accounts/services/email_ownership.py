"""Whether an account's email address is proven to belong to its user."""

from django.db.models import Q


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
    """
    from allauth.account.models import EmailAddress

    same = EmailAddress.objects.filter(email__iexact=user.email)
    if same.filter(verified=True).exclude(user=user).exists():
        return
    if not same.filter(user=user).update(verified=True):
        EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=True)


def messages_of(user) -> Q:
    """Match a customer's messages to the store, and those sent before they had an account."""
    own = Q(user=user)
    if owns_email(user):
        own |= Q(email__iexact=user.email, user__isnull=True)
    return own
