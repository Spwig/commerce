"""The account's email page, with one rule added to allauth's."""

from allauth.account.adapter import get_adapter
from allauth.account.views import EmailView
from django.contrib import messages


class SpwigEmailView(EmailView):
    """
    allauth's email page, where only a confirmed address can become primary.

    allauth lets an account with no confirmed address make any address primary,
    which also changes the account's email. Anyone could then hold an address they
    do not own, and features that match accounts by email (single sign-on's first
    link among them) would take it as theirs.
    """

    def _action_primary(self, request, *args, **kwargs):
        email_address = self._get_email_address(request)
        if email_address is not None and not email_address.verified:
            get_adapter().add_message(
                request, messages.ERROR, "account/messages/unverified_primary_email.txt"
            )
            return None
        return super()._action_primary(request, *args, **kwargs)
