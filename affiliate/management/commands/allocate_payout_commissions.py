"""
Link completed payouts that list no commissions to the commissions they paid for.

Until 1.9.2, a payout requested from the affiliate portal or the API recorded
only an amount. When it completed, the commissions it paid for stayed "approved"
with no link to the payout, so the affiliate could request the same money again.

This command finds completed payouts that list no commissions and, per
affiliate and oldest payout first, matches each against the affiliate's approved
commissions that no payout covers yet: those approved by the time the payout was
requested, oldest first, whole commissions only, up to the payout's amount. It
links them to the payout and marks them paid.

A payout whose amount does not come to whole commissions is reported with the
part left over, for staff to review; nothing is guessed for that part. Until it
is resolved, that part is held back from what the affiliate can request.

The 1.9.2 upgrade does this once, in migration 0008. The command stays to
show what is left for review, and to link payouts completed since without a
commission (it is safe to run again).

Dry run by default; pass --apply to write. Every change is written on the
payout's internal notes and the commissions' notes. Payouts still pending or processing are
left alone: they are linked the same way when they complete. So is a payout
that lists nothing because staff took its commissions out: it is left to staff.

Usage:
    ./manage.py allocate_payout_commissions [--apply] [--affiliate-id N]
"""

from decimal import Decimal
from itertools import groupby

from django.core.management.base import BaseCommand

from affiliate.models import Payout
from affiliate.services.payouts import allocate_payout_commissions, plan_allocation

SOURCE = "allocate_payout_commissions"


class Command(BaseCommand):
    help = (
        "Link completed affiliate payouts that list no commissions to the approved "
        "commissions they paid for, and mark those paid. Dry run unless --apply."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--apply",
            action="store_true",
            help="Write the changes. Without it the command only reports what it would do.",
        )
        parser.add_argument("--affiliate-id", type=int, help="Only this affiliate's payouts")

    def handle(self, *args, **options):
        apply = options["apply"]
        uncovered = Payout.objects.filter(commissions__isnull=True)
        if options.get("affiliate_id"):
            uncovered = uncovered.filter(affiliate_id=options["affiliate_id"])

        # One that lists nothing because staff took its commissions out is left
        # to staff: matching it again would undo what they did.
        left_to_staff = uncovered.filter(status="completed").exclude(unlinked_commission_ids=[])
        payouts = list(
            uncovered.filter(status="completed", unlinked_commission_ids=[])
            .select_related("affiliate__user")
            .order_by("affiliate_id", "created_at", "id")
        )
        in_flight = uncovered.filter(status__in=["pending", "processing"]).count()

        verb = "Linked" if apply else "Would link"
        matched = with_remainder = linked = 0
        linked_total = remainder_total = Decimal("0.00")

        if not payouts:
            self.stdout.write("No completed payouts without commissions.")

        for _affiliate_id, group in groupby(payouts, key=lambda p: p.affiliate_id):
            group = list(group)
            affiliate = group[0].affiliate
            self.stdout.write(
                self.style.MIGRATE_HEADING(
                    f"Affiliate {affiliate.affiliate_code} ({affiliate.user.username})"
                )
            )
            planned = set()
            for payout in group:
                if apply:
                    allocation = allocate_payout_commissions(payout, source=SOURCE)
                    if allocation is None:  # changed since it was listed
                        continue
                else:
                    allocation = plan_allocation(payout, exclude=planned)
                planned.update(c.pk for c in allocation.commissions)

                if allocation.commissions:
                    ids = ", ".join(f"#{c.pk}" for c in allocation.commissions)
                    found = f"{verb.lower()} commissions {ids} ({allocation.covered:.2f})"
                else:
                    found = "no commission found for it"
                line = (
                    f"  Payout #{payout.pk} of {payout.amount:.2f} "
                    f"({payout.created_at:%Y-%m-%d}): {found}"
                )
                linked += len(allocation.commissions)
                linked_total += allocation.covered
                if allocation.remainder > 0:
                    with_remainder += 1
                    remainder_total += allocation.remainder
                    self.stdout.write(
                        self.style.WARNING(
                            f"{line}; {allocation.remainder:.2f} is not matched by whole "
                            "commissions: review this payout"
                        )
                    )
                else:
                    matched += 1
                    self.stdout.write(line)

        self.stdout.write("")
        self.stdout.write(
            f"{len(payouts)} completed payout(s) without commissions: {matched} fully matched, "
            f"{with_remainder} with a part left over ({remainder_total:.2f} in all)."
        )
        self.stdout.write(
            f"{verb} {linked} commission(s), {linked_total:.2f} in all, and "
            f"{'marked' if apply else 'would mark'} them paid."
        )
        if left_to_staff.exists():
            self.stdout.write(
                f"{left_to_staff.count()} completed payout(s) list no commissions because staff "
                "took them out; they are left for staff to settle."
            )
        if in_flight:
            self.stdout.write(
                f"{in_flight} pending or processing payout(s) list no commissions; they are "
                "linked the same way when they complete."
            )
        if not apply and payouts:
            self.stdout.write(
                self.style.NOTICE("Dry run: nothing was changed. Re-run with --apply.")
            )
