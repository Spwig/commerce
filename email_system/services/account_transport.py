"""Only the owner changes how the store's transactional email is sent.

Password resets, email verifications and invitations go out through the accounts that send
transactional email. Whoever can point such an account at a mail server or a provider of
their own (its host, its user and password, its API key, its provider, its sender) reads
every one of them, the owner's included, and so does whoever can make an account of their
own send transactional email. Staff with full Email access keep the accounts that send
marketing email only. Every change to how transactional email is sent is recorded in the
audit log, and the owner is told by email.
"""

import hashlib
import json
import logging

from django.db import transaction
from django.utils.html import format_html, format_html_join
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

logger = logging.getLogger(__name__)

# The settings of an account that decide where its mail goes and as whom. The host, port,
# user, password and API key are in the encrypted credentials or the provider settings.
TRANSPORT_FIELDS = (
    "component_id",
    "provider_key",
    "credentials",
    "settings",
    "from_email",
    "purpose",
    "is_default",
    "reply_to",
    "from_name",
)

# How each one is named in the audit log and the owner's email
_FIELD_LABELS = {
    "component_id": gettext_lazy("provider"),
    "provider_key": gettext_lazy("provider"),
    "credentials": gettext_lazy("credentials (server, user, password or API key)"),
    "settings": gettext_lazy("provider settings"),
    "from_email": gettext_lazy("from address"),
    "purpose": gettext_lazy("sending purpose"),
    "is_default": gettext_lazy("default account"),
    "reply_to": gettext_lazy("reply-to address"),
    "from_name": gettext_lazy("sender name"),
}


def _transactional_purposes():
    from email_system.models import EmailAccount

    return (EmailAccount.PURPOSE_TRANSACTIONAL, EmailAccount.PURPOSE_BOTH)


def is_transactional_account(account) -> bool:
    """Whether an account sends transactional email (password resets, invitations…)."""
    return account.purpose in _transactional_purposes()


def credentials_fingerprint(encrypted) -> str:
    """A fingerprint of what the credentials say, the same however they were encrypted."""
    if not encrypted:
        return ""
    from email_system.utils.encryption import decrypt_credentials

    try:
        plain = json.dumps(decrypt_credentials(encrypted), sort_keys=True, default=str)
    except Exception:  # noqa: BLE001 — unreadable credentials compare by their bytes
        plain = bytes(encrypted).hex()
    return hashlib.sha256(plain.encode()).hexdigest()


def _transport(values: dict) -> dict:
    """The transport settings of an account, comparable from one save to the next."""
    transport = {field: values.get(field) for field in TRANSPORT_FIELDS}
    # Which built-in account is the default decides whose key signs; for the other
    # providers the default is not a transport setting
    if values.get("provider_key") != "builtin_smtp":
        transport["is_default"] = None
    transport["credentials"] = credentials_fingerprint(transport["credentials"])
    transport["settings"] = json.dumps(transport["settings"] or {}, sort_keys=True, default=str)
    return transport


def transport_of(account) -> dict:
    """An account's transport settings as they are about to be saved."""
    return _transport({field: getattr(account, field, None) for field in TRANSPORT_FIELDS})


def stored_transport(account) -> dict | None:
    """An account's transport settings as stored, or None for an account not saved yet."""
    from email_system.models import EmailAccount

    if account._state.adding:
        return None
    row = EmailAccount.objects.filter(pk=account.pk).values(*TRANSPORT_FIELDS).first()
    return _transport(row) if row is not None else None


def transport_changes(before: dict | None, account) -> list[str]:
    """The transport settings that saving ``account`` changes, all of them for a new one."""
    after = transport_of(account)
    if before is None:
        return [field for field in TRANSPORT_FIELDS if after[field]]
    return [field for field in TRANSPORT_FIELDS if before[field] != after[field]]


def touches_transactional_mail(before: dict | None, account) -> bool:
    """Whether an account sent transactional email before this save, or will after it."""
    was = before is not None and before["purpose"] in _transactional_purposes()
    return was or is_transactional_account(account)


def may_change_transport(user, before: dict | None, account) -> bool:
    """Whether ``user`` may save ``account`` with its transport settings as they are now.

    The owner may make any change. Other staff may set up and change accounts that send
    marketing email only: they may not change how an account that sends transactional
    email sends it, make an account send transactional email, or add one that does.
    """
    if user is not None and user.is_superuser:
        return True
    if not touches_transactional_mail(before, account):
        return True
    return before is not None and not transport_changes(before, account)


def promotion_setter(before: dict | None, account):
    """The non-owner who last set up an account that is about to start sending transactional email.

    None unless this save promotes an account from marketing only, its credentials are not
    re-entered, and the last person to set its transport is staff other than an owner.
    """
    if before is None or account._state.adding:
        return None
    if before["purpose"] in _transactional_purposes() or not is_transactional_account(account):
        return None
    if before["credentials"] != transport_of(account)["credentials"]:
        return None  # the credentials were entered again
    setter = getattr(account, "transport_set_by", None)
    if setter is None or setter.is_superuser:
        return None
    return setter


def require_setter_confirmation(account, before: dict | None):
    """Refuse to promote an account a non-owner set up unless the owner re-enters it or confirms.

    A marketing account staff pointed at a server of their own would otherwise start
    carrying password resets with one click. Enter the credentials again, or confirm the
    person named (``account.confirmed_setter_id``).
    """
    from django.core.exceptions import PermissionDenied

    setter = promotion_setter(before, account)
    if setter is not None and account.confirmed_setter_id != setter.pk:
        raise PermissionDenied(
            _(
                "%(who)s set up how this account sends. Enter its credentials again, or "
                "confirm that you trust %(who)s's setup, before it sends transactional email."
            )
            % {"who": setter.get_full_name() or setter.get_username()}
        )


def _other_transactional_account_exists(account) -> bool:
    from email_system.models import EmailAccount

    return (
        EmailAccount.objects.filter(
            site_id=account.site_id, is_active=True, purpose__in=_transactional_purposes()
        )
        .exclude(pk=account.pk)
        .exists()
    )


def should_record_transport_change(before: dict | None, account) -> list[str]:
    """The transport changes of a save that the owner is told about ([] for none).

    A change to an account that sends transactional email, before or after the save. A new
    account counts once the store already has another one sending transactional email: the
    first one the store sets up changes nothing.
    """
    if not touches_transactional_mail(before, account):
        return []
    if before is None and not _other_transactional_account_exists(account):
        return []
    return transport_changes(before, account)


def record_transport_change(account, changed: list[str], user=None, before: dict | None = None):
    """Record a change to how transactional email is sent, and tell the owner by email.

    The audit entry names the settings that changed, never a password or a key. Runs once
    the change is saved, and never stops it.
    """
    labels = sorted({str(_FIELD_LABELS[field]) for field in changed})
    old_value = {"purpose": before["purpose"], "from_email": before["from_email"]} if before else {}
    new_value = {
        "changed": labels,
        "purpose": account.purpose,
        "from_email": account.from_email,
        "name": account.name,
    }

    def _write():
        try:
            from admin_api.services.audit_service import AuditService

            AuditService.log(
                user=user,
                action="email_account.create" if before is None else "email_account.transport",
                resource_type="email_account",
                resource_id=account.pk,
                old_value=old_value,
                new_value=new_value,
            )
        except Exception:  # noqa: BLE001 — recording must never undo the change
            logger.exception("Could not audit the change to email account %s", account.pk)
        try:
            notify_owner_of_transport_change(account, labels, user=user, new=before is None)
        except Exception:  # noqa: BLE001
            logger.exception("Could not tell the owner about email account %s", account.pk)

    transaction.on_commit(_write)


def notify_owner_of_transport_change(account, labels: list[str], user=None, new=False):
    """Email the store's owners that the way transactional email is sent has changed."""
    who = (user.get_full_name() or user.get_username()) if user is not None else _("Spwig")
    if new:
        summary = _("%(who)s added an email account that sends your store's transactional email.")
    else:
        summary = _("%(who)s changed how your store's transactional email is sent.")
    summary = summary % {"who": who}
    subject = _("An email account that sends password resets was changed")
    note = _(
        "Password resets, email verifications and invitations go out through this account. "
        "If you did not expect this change, check your email accounts in the admin and change "
        "your password."
    )
    html_body = format_html(
        "<p>{}</p><p>{}: {} &lt;{}&gt;</p><p>{}</p><ul>{}</ul><p>{}</p>",
        summary,
        _("Account"),
        account.name,
        account.from_email,
        _("What changed:"),
        format_html_join("", "<li>{}</li>", ((label,) for label in labels)),
        note,
    )
    text_body = "\n".join(
        [
            summary,
            f"{_('Account')}: {account.name} <{account.from_email}>",
            _("What changed:"),
            *(f"- {label}" for label in labels),
            note,
        ]
    )
    email_owners(subject, html_body, text_body)


def email_owners(subject: str, html_body: str, text_body: str) -> None:
    """Send an email to each of the store's owners (active superusers with an address) now.

    The notice goes out whatever the store's delivery mode, so it can't be held or only
    logged, and staff other than the owner can't delete it from the outbox.
    """
    from django.contrib.auth import get_user_model
    from django.db import connection

    from email_system.services.email_sender import EmailSendingService

    owners = (
        get_user_model()
        .objects.filter(is_superuser=True, is_active=True)
        .exclude(email="")
        .values_list("email", flat=True)
    )
    for email in owners:
        outbox = EmailSendingService.queue_email(
            to_email=email,
            subject=subject,
            html_body=html_body,
            text_body=text_body,
            template_type="security_notice",
        )
        if outbox.status != "queued":
            continue
        if connection.in_atomic_block:
            # Delivery claims the row in autocommit; hand it over once this commits
            EmailSendingService._dispatch_send(outbox.id)
        else:
            EmailSendingService.send_email(str(outbox.id))
