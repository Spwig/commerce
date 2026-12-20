"""
Telling an affiliate when the details their payouts are sent to change.

A changed PayPal address or bank account sends the next payout somewhere else,
so the affiliate hears of it at the address they sign in with, which the
change did not touch.
"""

import logging

from django.db import transaction
from django.utils.html import escape
from django.utils.translation import gettext as _

logger = logging.getLogger(__name__)

PAYMENT_FIELDS = (
    "payment_method",
    "payment_email",
    "bank_account_holder",
    "bank_account_number",
    "bank_routing_code",
    "bank_swift_code",
    "bank_country",
    "bank_currency",
)


def changed_payment_fields(affiliate, update_fields=None):
    """The payment detail fields of a saved affiliate that are about to change."""
    if affiliate.pk is None:
        return []
    fields = [f for f in PAYMENT_FIELDS if update_fields is None or f in update_fields]
    if not fields:
        return []
    stored = type(affiliate).objects.filter(pk=affiliate.pk).values(*fields).first()
    if stored is None:
        return []
    return [f for f in fields if (stored[f] or "") != (getattr(affiliate, f) or "")]


def notify_payment_details_changed(affiliate, fields):
    """Email the affiliate, at their sign-in address, that their payout details changed."""
    from email_system.services.email_sender import EmailSendingService

    to_email = affiliate.user.email
    if not to_email:
        return
    labels = ", ".join(str(affiliate._meta.get_field(f).verbose_name) for f in fields)
    subject = _("Your payout details were changed")
    text = _(
        "The details your affiliate payouts are sent to were changed (%(fields)s). If you did "
        "not make this change, contact the store straight away."
    ) % {"fields": labels}
    try:
        EmailSendingService.queue_email(
            to_email=to_email, subject=subject, html_body=f"<p>{escape(text)}</p>", text_body=text
        )
    except Exception:
        logger.error(
            "Could not tell affiliate %s of changed payout details", affiliate.pk, exc_info=True
        )


def notify_after_save(affiliate, fields):
    """Send the notice once the change is committed."""
    if fields:
        transaction.on_commit(lambda: notify_payment_details_changed(affiliate, fields))
