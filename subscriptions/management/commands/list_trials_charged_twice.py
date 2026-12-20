"""
List trial subscriptions charged at checkout and again when the trial ended. Changes nothing.

Up to 1.9.1 checkout charged the first cycle of a plan with a trial, ignoring the trial,
and billing charged the first cycle again when the trial ended. This lists every such
subscription with its order, customer, both amounts and dates, so the merchant can refund
one of the two charges. It refunds nothing.

Subscriptions still in their trial whose checkout charged a full cycle are listed too
("trial_running"): billing charges them again when the trial ends.
"""

from django.core.management.base import BaseCommand

from core.spreadsheet_safety import safe_csv_writer
from subscriptions.trials import CHARGED_TWICE, list_trials_charged_at_checkout

COLUMNS = (
    "state",
    "subscription_id",
    "customer_email",
    "plan",
    "product",
    "order_number",
    "order_payment_status",
    "checkout_amount",
    "checkout_paid_at",
    "trial_end",
    "trial_end_amount",
    "trial_end_charged_at",
    "trial_end_order_number",
)


def _text(value) -> str:
    """A cell: dates as ISO 8601, nothing as empty."""
    if value is None:
        return ""
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


class Command(BaseCommand):
    help = (
        "List trial subscriptions charged at checkout and again when the trial ended, "
        "to refund (read-only)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--csv", action="store_true", help="Print CSV with a header row instead."
        )
        parser.add_argument(
            "--charged-twice-only",
            action="store_true",
            help="Leave out subscriptions whose trial hasn't ended yet.",
        )

    def handle(self, *args, **options):
        """Print one row per subscription, and a count."""
        rows = list_trials_charged_at_checkout()
        if options["charged_twice_only"]:
            rows = [row for row in rows if row["state"] == CHARGED_TWICE]

        if options["csv"]:
            writer = safe_csv_writer(self.stdout, lineterminator="\n")
            writer.writerow(COLUMNS)
            for row in rows:
                writer.writerow([_text(row[column]) for column in COLUMNS])
            return

        for row in rows:
            self.stdout.write("\t".join(_text(row[column]) for column in COLUMNS))
        twice = sum(1 for row in rows if row["state"] == CHARGED_TWICE)
        self.stdout.write(
            f"{twice} subscription(s) charged twice, "
            f"{len(rows) - twice} still in a trial paid for at checkout"
        )
