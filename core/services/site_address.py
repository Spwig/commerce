"""Only the owner changes the web addresses every credential email links to.

Password reset, invitation and activation emails build their links from the store's
address (``site_url``) and its headless storefront address. Whoever can change either
could send the owner's reset link to a host of their own, so both are owner-only. Every
change is recorded in the audit log and the owners are told by email at once.
"""

import logging

from django.db import transaction
from django.utils.html import format_html
from django.utils.translation import gettext as _

logger = logging.getLogger(__name__)

ADDRESS_FIELDS = ("site_url", "headless_storefront_url")


def changed_addresses(before: dict, after: dict) -> list[str]:
    """The store addresses whose value differs between two snapshots."""
    return [f for f in ADDRESS_FIELDS if (before.get(f) or "") != (after.get(f) or "")]


def snapshot_addresses(site_settings) -> dict:
    """The store addresses of a settings row, as they are now."""
    return {f: getattr(site_settings, f, "") or "" for f in ADDRESS_FIELDS}


def record_address_change(before: dict, after: dict, user=None):
    """Audit a change to the store's addresses and tell the owners by email once saved."""
    changed = changed_addresses(before, after)
    if not changed:
        return changed

    def _write():
        try:
            from admin_api.services.audit_service import AuditService

            AuditService.log(
                user=user,
                action="site_settings.address",
                resource_type="site_settings",
                resource_id=1,
                old_value={f: before.get(f, "") for f in changed},
                new_value={f: after.get(f, "") for f in changed},
            )
        except Exception:  # noqa: BLE001 — recording must never undo the change
            logger.exception("Could not audit the change to the store's addresses")
        try:
            notify_owners_of_address_change(before, after, changed, user)
        except Exception:  # noqa: BLE001
            logger.exception("Could not tell the owners about the change to the store's addresses")

    transaction.on_commit(_write)
    return changed


def notify_owners_of_address_change(before: dict, after: dict, changed: list[str], user=None):
    """Email the store's owners that the address its emails link to has changed."""
    from email_system.services.account_transport import email_owners

    who = (user.get_full_name() or user.get_username()) if user is not None else _("Spwig")
    summary = _("%(who)s changed your store's web address.") % {"who": who}
    note = _(
        "Password resets, invitations and activation emails link to this address. If you did "
        "not expect this change, check your Site Settings and change your password."
    )
    html_body = format_html(
        "<p>{}</p><ul>{}</ul><p>{}</p>",
        summary,
        format_html(
            "{}",
            "".join(
                format_html(
                    "<li>{}: {} &rarr; {}</li>", f, before.get(f) or "-", after.get(f) or "-"
                )
                for f in changed
            ),
        ),
        note,
    )
    text_body = "\n".join(
        [
            summary,
            *(f"- {f}: {before.get(f) or '-'} -> {after.get(f) or '-'}" for f in changed),
            note,
        ]
    )
    email_owners(_("Your store's web address was changed"), html_body, text_body)
