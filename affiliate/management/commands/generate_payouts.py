"""
Management command to generate affiliate payouts.

Usage:
    ./manage.py generate_payouts [--min-amount 50.00] [--dry-run]

This command:
1. Finds all affiliates with approved commissions no payout covers yet
2. Calculates total payout amount per affiliate
3. Creates Payout records for affiliates meeting minimum threshold
4. Links the commissions to the payout and marks them 'paid'
   (a payout that fails or is cancelled gives them back)
"""

import logging
from decimal import Decimal

from django.core.management.base import BaseCommand

from affiliate.models import Affiliate, Payout
from affiliate.services.payouts import (
    PayoutRequestError,
    available_for_payout,
    create_payout,
    unclaimed_commissions,
)

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Generate payouts for affiliates with approved commissions"

    def add_arguments(self, parser):
        parser.add_argument(
            "--min-amount", type=float, default=50.00, help="Minimum payout amount (default: 50.00)"
        )
        parser.add_argument(
            "--dry-run", action="store_true", help="Preview payouts without creating them"
        )
        parser.add_argument(
            "--affiliate-id", type=int, help="Generate payout for specific affiliate ID only"
        )

    def handle(self, *args, **options):
        min_amount = Decimal(str(options["min_amount"]))
        dry_run = options["dry_run"]
        affiliate_id = options.get("affiliate_id")

        self.stdout.write(self.style.SUCCESS("=" * 70))
        self.stdout.write(self.style.SUCCESS("Affiliate Payout Generation"))
        self.stdout.write(self.style.SUCCESS("=" * 70))
        self.stdout.write(f"Minimum payout amount: ${min_amount}")
        self.stdout.write(f"Dry run: {dry_run}")
        self.stdout.write("")

        # Affiliates with approved commissions. Only commissions that no pending,
        # processing or completed payout covers yet can go into a new payout, and
        # money that older payouts pay beyond their linked commissions is held back.
        affiliates = (
            Affiliate.objects.filter(commissions__status="approved")
            .distinct()
            .select_related("user")
        )

        if affiliate_id:
            affiliates = affiliates.filter(id=affiliate_id)
            self.stdout.write(f"Filtering for affiliate ID: {affiliate_id}\n")

        eligible = []
        for affiliate in affiliates:
            available = available_for_payout(affiliate)
            if available > 0 and available >= min_amount:
                count = unclaimed_commissions(affiliate).count()
                eligible.append((affiliate, available, count))
        eligible.sort(key=lambda item: item[1], reverse=True)

        if not eligible:
            self.stdout.write(
                self.style.WARNING(
                    f"No affiliates found with approved commissions >= ${min_amount}"
                )
            )
            return

        self.stdout.write(
            self.style.SUCCESS(f"Found {len(eligible)} affiliate(s) eligible for payout:\n")
        )

        # Display summary
        total_payout_amount = Decimal("0.00")
        total_commissions = 0

        for affiliate, available, count in eligible:
            self.stdout.write(
                f"  • {affiliate.user.username} "
                f"({affiliate.affiliate_code}): "
                f"${available:.2f} "
                f"({count} commissions)"
            )
            total_payout_amount += available
            total_commissions += count

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Total payout amount: ${total_payout_amount:.2f}"))
        self.stdout.write(self.style.SUCCESS(f"Total commissions: {total_commissions}"))
        self.stdout.write("")

        if dry_run:
            self.stdout.write(
                self.style.WARNING("DRY RUN - No payouts created. Remove --dry-run to execute.")
            )
            return

        # Create payouts
        created_count = 0
        failed_count = 0

        for affiliate, _available, _count in eligible:
            try:
                # Locks the affiliate, takes their unclaimed approved commissions
                # (whole ones, oldest first), links them to the payout and marks
                # them paid. A failed or cancelled payout gives them back.
                payout = create_payout(
                    affiliate,
                    method="bank_transfer",  # Default method
                    minimum=min_amount,
                    mark_paid=True,
                )
                Payout.objects.filter(pk=payout.pk).update(
                    notes=f"Auto-generated payout for {payout.commission_count} commissions"
                )
                self.stdout.write(
                    self.style.SUCCESS(
                        f"  ✓ Created payout #{payout.id} for {affiliate.user.username}: "
                        f"${payout.amount:.2f} ({payout.commission_count} commissions)"
                    )
                )
                created_count += 1

            except PayoutRequestError as e:
                self.stdout.write(
                    self.style.WARNING(f"  ✗ Skipping {affiliate.user.username}: {e}")
                )
            except Exception as e:
                failed_count += 1
                self.stdout.write(
                    self.style.ERROR(
                        f"  ✗ Failed to create payout for affiliate {affiliate.pk}: {str(e)}"
                    )
                )
                logger.error(
                    f"Error creating payout for affiliate {affiliate.pk}: {str(e)}",
                    exc_info=True,
                )

        # Final summary
        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("=" * 70))
        self.stdout.write(self.style.SUCCESS("Summary"))
        self.stdout.write(self.style.SUCCESS("=" * 70))
        self.stdout.write(f"✓ Payouts created: {created_count}")
        if failed_count > 0:
            self.stdout.write(self.style.ERROR(f"✗ Failed: {failed_count}"))
        self.stdout.write(self.style.SUCCESS(f"Total amount: ${total_payout_amount:.2f}"))
        self.stdout.write("")
