"""Only the owner changes how the store's verification codes and other texts are sent.

Sign-in and verification codes, and every other text the store sends, go out through the
default SMS account and the default WhatsApp account. Whoever can point such an account at
a provider of their own (its provider, its API credentials, the number or sender it sends
from, all held in the credentials) reads every code, the owner's included, and so does
whoever can make an account of their own the default. Staff with full Communications
access keep the other accounts. Every change to how the store's texts are sent is recorded
in the audit log, and the owner is told by email.
"""

import logging

from django.db import transaction
from django.utils.html import format_html, format_html_join
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from email_system.services.account_transport import credentials_fingerprint, email_owners

logger = logging.getLogger(__name__)

# The settings of an SMS account that decide where its texts go and as whom. The sender
# number and the API keys are in the encrypted credentials.
TRANSPORT_FIELDS = (
    "provider_key",
    "component_id",
    "credentials",
    "is_default_sms",
    "is_default_whatsapp",
)

# How each one is named in the audit log and the owner's email
_FIELD_LABELS = {
    "provider_key": gettext_lazy("provider"),
    "component_id": gettext_lazy("provider"),
    "credentials": gettext_lazy("credentials (API keys, sender number)"),
    "is_default_sms": gettext_lazy("default SMS account"),
    "is_default_whatsapp": gettext_lazy("default WhatsApp account"),
}


def sends_verification_texts(account) -> bool:
    """Whether an account sends the store's codes and texts: it is a default account."""
    return bool(account.is_default_sms or account.is_default_whatsapp)


def _transport(values: dict) -> dict:
    """The transport settings of an account, comparable from one save to the next."""
    transport = {field: values.get(field) for field in TRANSPORT_FIELDS}
    transport["credentials"] = credentials_fingerprint(transport["credentials"])
    return transport


def transport_of(account) -> dict:
    """An account's transport settings as they are about to be saved."""
    return _transport({field: getattr(account, field, None) for field in TRANSPORT_FIELDS})


def stored_transport(account) -> dict | None:
    """An account's transport settings as stored, or None for an account not saved yet."""
    from sms_system.models import SMSProviderAccount

    if account._state.adding:
        return None
    row = SMSProviderAccount.objects.filter(pk=account.pk).values(*TRANSPORT_FIELDS).first()
    return _transport(row) if row is not None else None


def transport_changes(before: dict | None, account) -> list[str]:
    """The transport settings that saving ``account`` changes, all of them for a new one."""
    after = transport_of(account)
    if before is None:
        return [field for field in TRANSPORT_FIELDS if after[field]]
    return [field for field in TRANSPORT_FIELDS if before[field] != after[field]]


def touches_verification_texts(before: dict | None, account) -> bool:
    """Whether an account sent the store's texts before this save, or will after it."""
    was = before is not None and bool(before["is_default_sms"] or before["is_default_whatsapp"])
    return was or sends_verification_texts(account)


def may_change_transport(user, before: dict | None, account) -> bool:
    """Whether ``user`` may save ``account`` with its transport settings as they are now.

    The owner may make any change. Other staff may set up and change accounts that aren't
    a default: they may not change how a default account sends, make an account the
    default, or add one that is.
    """
    if user is not None and user.is_superuser:
        return True
    if not touches_verification_texts(before, account):
        return True
    return before is not None and not transport_changes(before, account)


def _another_default_exists(account) -> bool:
    from django.db.models import Q

    from sms_system.models import SMSProviderAccount

    return (
        SMSProviderAccount.objects.filter(Q(is_default_sms=True) | Q(is_default_whatsapp=True))
        .exclude(pk=account.pk)
        .exists()
    )


def should_record_transport_change(before: dict | None, account) -> list[str]:
    """The transport changes of a save that the owner is told about ([] for none).

    A change to a default account, before or after the save. A new account counts once
    the store already has a default one: the first one the store sets up changes nothing.
    """
    if not touches_verification_texts(before, account):
        return []
    if before is None and not _another_default_exists(account):
        return []
    return transport_changes(before, account)


def record_transport_change(account, changed: list[str], user=None, before: dict | None = None):
    """Record a change to how the store's texts are sent, and tell the owner by email.

    The audit entry names the settings that changed, never a key. Runs once the change is
    saved, and never stops it.
    """
    labels = sorted({str(_FIELD_LABELS[field]) for field in changed})
    old_value = (
        {key: before[key] for key in ("provider_key", "is_default_sms", "is_default_whatsapp")}
        if before
        else {}
    )
    new_value = {
        "changed": labels,
        "provider_key": account.provider_key,
        "is_default_sms": account.is_default_sms,
        "is_default_whatsapp": account.is_default_whatsapp,
        "name": account.display_name,
    }

    def _write():
        try:
            from admin_api.services.audit_service import AuditService

            AuditService.log(
                user=user,
                action="sms_account.create" if before is None else "sms_account.transport",
                resource_type="sms_account",
                resource_id=account.pk,
                old_value=old_value,
                new_value=new_value,
            )
        except Exception:  # noqa: BLE001 — recording must never undo the change
            logger.exception("Could not audit the change to SMS account %s", account.pk)
        try:
            notify_owner_of_transport_change(account, labels, user=user, new=before is None)
        except Exception:  # noqa: BLE001
            logger.exception("Could not tell the owner about SMS account %s", account.pk)

    transaction.on_commit(_write)


def notify_owner_of_transport_change(account, labels: list[str], user=None, new=False):
    """Email the store's owners that the way verification codes are sent has changed."""
    who = (user.get_full_name() or user.get_username()) if user is not None else _("Spwig")
    if new:
        summary = _("%(who)s added an SMS account that sends your store's verification codes.")
    else:
        summary = _("%(who)s changed how your store's verification codes are sent.")
    summary = summary % {"who": who}
    subject = _("An SMS account that sends verification codes was changed")
    note = _(
        "Sign-in and verification codes and the store's other texts go out through this "
        "account. If you did not expect this change, check your SMS accounts in the admin "
        "and change your password."
    )
    html_body = format_html(
        "<p>{}</p><p>{}: {} ({})</p><p>{}</p><ul>{}</ul><p>{}</p>",
        summary,
        _("Account"),
        account.display_name,
        account.provider_key,
        _("What changed:"),
        format_html_join("", "<li>{}</li>", ((label,) for label in labels)),
        note,
    )
    text_body = "\n".join(
        [
            summary,
            f"{_('Account')}: {account.display_name} ({account.provider_key})",
            _("What changed:"),
            *(f"- {label}" for label in labels),
            note,
        ]
    )
    email_owners(subject, html_body, text_body)
