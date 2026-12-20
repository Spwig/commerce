"""
Link completed payouts from before 1.9.2 to the commissions they paid.

Until 1.9.2 a requested payout recorded only an amount, so a completed one left
the commissions it paid "approved" and linked to nothing, and they could be paid
again. This runs once, at upgrade, what ``allocate_payout_commissions --apply``
does: per affiliate, oldest payout first, it links the commissions no payout
covers that were approved by the time the payout was requested, oldest first,
whole commissions only, up to the payout's amount, and marks them paid.
Commissions already marked paid with no payout (the old "Mark selected
commissions as paid" action) are matched first, and keep their status: only those
marked paid once the payout was requested, since that action stamped the time
it was used, and one marked paid before was paid by something else.

A payout whose amount does not come to whole commissions keeps the part left
over noted for staff; nothing is guessed for it, and that part stays held back
from what the affiliate can request. Payouts that list commissions already are
not touched, so running it again changes nothing. Written against the models as
they are at this migration, so later changes to the payout service do not alter
what it does.
"""

from decimal import Decimal

from django.db import migrations
from django.db.models import Q
from django.utils import timezone

CLAIMING_STATUSES = ("pending", "processing", "completed")
SOURCE = "1.9.2 upgrade"


def _note(existing, line):
    entry = f"[{timezone.now():%Y-%m-%d %H:%M}] {line}"
    return f"{existing}\n{entry}" if existing else entry


def _value(commission):
    return commission.amount_base if commission.amount_base is not None else commission.amount


def link_completed_payouts(apps, schema_editor):
    Payout = apps.get_model("affiliate", "Payout")
    Commission = apps.get_model("affiliate", "Commission")

    unlinked = Payout.objects.filter(status="completed", commissions__isnull=True).order_by(
        "affiliate_id", "created_at", "id"
    )
    now = timezone.now()
    for payout in unlinked:
        approved_by_then = Q(approved_at__lte=payout.created_at) | Q(
            approved_at__isnull=True, created_at__lte=payout.created_at
        )
        mine = Commission.objects.filter(affiliate_id=payout.affiliate_id).exclude(
            payouts__status__in=CLAIMING_STATUSES
        )
        # First the commissions marked paid by hand with no payout (the old "Mark
        # selected commissions as paid" action): most likely what this payout
        # paid, if they were marked paid once it was requested. One marked paid
        # before that was paid by something else. They keep their status. Then
        # the approved ones.
        candidates = [
            *mine.filter(approved_by_then, status="paid", paid_at__gte=payout.created_at).order_by(
                "created_at", "id"
            ),
            *mine.filter(approved_by_then, status="approved").order_by("created_at", "id"),
        ]
        chosen, covered = [], Decimal("0.00")
        for commission in candidates:
            value = _value(commission)
            if covered + value <= payout.amount:
                chosen.append(commission)
                covered += value
        if not chosen:
            continue

        payout.commissions.add(*chosen)
        for commission in chosen:
            if commission.status == "approved":
                commission.status = "paid"
                commission.paid_at = now
            commission.notes = _note(
                commission.notes, f"Linked to payout #{payout.pk} by {SOURCE}."
            )
            commission.save(update_fields=["status", "paid_at", "notes"])

        listed = ", ".join(f"#{c.pk}" for c in chosen)
        line = f"{SOURCE}: linked commissions {listed} ({covered:.2f})."
        if payout.amount > covered:
            line += (
                f" {payout.amount - covered:.2f} of this payout is not matched by whole"
                " commissions: please review."
            )
        payout.internal_notes = _note(payout.internal_notes, line)
        payout.save(update_fields=["internal_notes"])


class Migration(migrations.Migration):
    dependencies = [
        ("affiliate", "0007_payout_provider_request_id"),
    ]

    operations = [
        # Nothing to undo: the links record what was paid.
        migrations.RunPython(link_completed_payouts, migrations.RunPython.noop),
    ]
