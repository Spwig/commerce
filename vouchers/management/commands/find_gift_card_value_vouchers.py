"""
List "Gift Card Value" vouchers, which checkout no longer accepts.

Read-only, for the upgrade steps. Such a voucher was never debited when used,
so checkout refuses it now. A store that issued them can sell the customer a
gift card for the balance instead, and switch the voucher off.
"""

from django.core.management.base import BaseCommand

from vouchers.models import VoucherCode


class Command(BaseCommand):
    help = (
        'List "Gift Card Value" vouchers, which checkout no longer accepts, with their '
        "balance and uses. Changes nothing."
    )

    def handle(self, *args, **options):
        vouchers = VoucherCode.objects.filter(discount_type="gift_card").order_by("code")
        if not vouchers.exists():
            self.stdout.write('No "Gift Card Value" vouchers.')
            return
        for voucher in vouchers:
            state = "active" if voucher.is_active else "inactive"
            balance = voucher.gift_card_balance or voucher.original_gift_card_value or "-"
            self.stdout.write(
                f"{voucher.code}: {state}, balance {balance}, used {voucher.current_uses} times"
            )
        self.stdout.write(
            f"{vouchers.count()} voucher(s). Checkout refuses them now: give their holders "
            "a gift card for the balance instead, and switch the voucher off."
        )
