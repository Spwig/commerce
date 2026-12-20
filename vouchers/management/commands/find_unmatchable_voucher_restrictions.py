"""
List voucher payment-method restrictions that can't match at checkout.

Read-only. For the upgrade steps: a restriction naming a type of payment
("card", "apple_pay") instead of a payment provider matches nothing at
checkout, so an "only these methods" voucher is refused there.
"""

from django.core.management.base import BaseCommand

from vouchers.services.payment_restrictions import (
    describe,
    find_unmatchable_payment_restrictions,
)


class Command(BaseCommand):
    help = (
        "List voucher payment-method restrictions whose values match no payment "
        "provider at checkout. Changes nothing."
    )

    def handle(self, *args, **options):
        found = find_unmatchable_payment_restrictions()
        if not found:
            self.stdout.write("No voucher payment-method restriction needs changing.")
            return
        for item in found:
            state = "" if item.voucher.is_active else " (voucher inactive)"
            self.stdout.write(describe(item) + state)
        self.stdout.write(
            f"{len(found)} restriction(s) to change in Vouchers, under each voucher's restrictions."
        )
