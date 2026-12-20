"""
List (and, only with --apply, expire) points and store credit that expired
before this store started enforcing expiry.

Before 1.9.2 nothing ever expired: loyalty points kept their expiry dates but
were never taken, and referral store credit stayed in customers' wallets after
its reward was marked expired. From 1.9.2 a nightly task expires both — but
only for expiry dates after the upgrade. Everything older is the backlog this
command reports.

    manage.py expiry_backlog                 # read-only report, per customer
    manage.py expiry_backlog -v 2            # ... with every lot / reward
    manage.py expiry_backlog --only points   # just loyalty points
    manage.py expiry_backlog --apply         # expire the backlog

Applying takes only what is still unspent (oldest points and credit are spent
first), never more and never below zero, and is safe to run twice.
"""

from collections import OrderedDict

from django.core.management.base import BaseCommand

from loyalty.services.expiry_enforcement import (
    LOYALTY_POINTS,
    REFERRAL_CREDIT,
    expiry_enforced_from,
)


def _customer_label(customer):
    if customer is None:
        return "(deleted customer)"
    return customer.email or f"customer #{customer.pk}"


class Command(BaseCommand):
    help = (
        "List loyalty points and referral store credit that expired before automatic "
        "expiry started on this store. Read-only unless --apply is given."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--apply",
            action="store_true",
            help="Expire the listed backlog (only the unspent part of each balance).",
        )
        parser.add_argument(
            "--only",
            choices=["points", "credit"],
            help="Limit to loyalty points or to referral store credit.",
        )

    def handle(self, *args, **options):
        apply = options["apply"]
        only = options["only"]
        detail = options["verbosity"] >= 2

        if only in (None, "points"):
            self._points(apply, detail)
        if only in (None, "credit"):
            self._credit(apply, detail)

        if not apply:
            self.stdout.write(
                "\nNothing was changed. Run again with --apply to expire the backlog."
            )

    # -- loyalty points ---------------------------------------------------

    def _points(self, apply, detail):
        from loyalty.services.points_expiry import (
            expire_loyalty_points_backlog,
            find_loyalty_points_backlog,
        )

        since = expiry_enforced_from(LOYALTY_POINTS)
        backlog = find_loyalty_points_backlog()
        self.stdout.write(
            self.style.MIGRATE_HEADING(
                f"Loyalty points that expired on or before {since:%Y-%m-%d %H:%M %Z} "
                f"and are still unspent"
            )
        )

        per_customer = OrderedDict()
        for entry in backlog:
            key = entry["member"].pk
            row = per_customer.setdefault(
                key,
                {
                    "label": _customer_label(entry["customer"]),
                    "points": 0,
                    "lots": [],
                },
            )
            row["points"] += entry["unspent"]
            row["lots"].append(entry)

        if not per_customer:
            self.stdout.write("  None.")
        total = 0
        for row in per_customer.values():
            total += row["points"]
            first = row["lots"][0]["lot"].expires_at
            last = row["lots"][-1]["lot"].expires_at
            self.stdout.write(
                f"  {row['label']}: {row['points']} points in {len(row['lots'])} lot(s), "
                f"expired {first:%Y-%m-%d} to {last:%Y-%m-%d}"
            )
            if detail:
                for entry in row["lots"]:
                    lot = entry["lot"]
                    self.stdout.write(
                        f"      transaction #{lot.pk}: {entry['unspent']} of {lot.points} "
                        f"points unspent, expired {lot.expires_at:%Y-%m-%d}"
                    )
        if per_customer:
            self.stdout.write(f"  Total: {total} points for {len(per_customer)} customer(s)")

        if apply and per_customer:
            result = expire_loyalty_points_backlog()
            self.stdout.write(
                self.style.SUCCESS(
                    f"  Expired {result['points_expired']} points from "
                    f"{result['expired_lots']} lot(s)."
                )
            )
            if result["failed"]:
                self.stdout.write(
                    self.style.WARNING(
                        f"  {result['failed']} lot(s) failed; see the log and run again."
                    )
                )

    # -- referral store credit -------------------------------------------

    def _credit(self, apply, detail):
        from referrals.services.rewards import (
            expire_referral_credit_backlog,
            find_referral_credit_backlog,
        )

        since = expiry_enforced_from(REFERRAL_CREDIT)
        backlog = find_referral_credit_backlog()
        self.stdout.write(
            self.style.MIGRATE_HEADING(
                f"Referral store credit that expired on or before {since:%Y-%m-%d %H:%M %Z} "
                f"and is still unspent"
            )
        )

        per_customer = OrderedDict()
        for entry in backlog:
            key = entry["customer"].pk
            row = per_customer.setdefault(
                key,
                {"label": _customer_label(entry["customer"]), "unspent": None, "rewards": []},
            )
            row["unspent"] = (
                entry["unspent"] if row["unspent"] is None else row["unspent"] + entry["unspent"]
            )
            row["rewards"].append(entry)

        if not per_customer:
            self.stdout.write("  None.")
        totals = {}
        for row in per_customer.values():
            currency = str(row["unspent"].currency)
            totals[currency] = totals.get(currency, 0) + row["unspent"].amount
            first = row["rewards"][0]["reward"].expires_at
            last = row["rewards"][-1]["reward"].expires_at
            self.stdout.write(
                f"  {row['label']}: {row['unspent']} from {len(row['rewards'])} reward(s), "
                f"expired {first:%Y-%m-%d} to {last:%Y-%m-%d}"
            )
            if detail:
                for entry in row["rewards"]:
                    reward = entry["reward"]
                    self.stdout.write(
                        f"      reward #{reward.pk}: {entry['unspent']} of {reward.amount} "
                        f"unspent, expired {reward.expires_at:%Y-%m-%d}"
                    )
        if per_customer:
            shown = ", ".join(f"{amount} {currency}" for currency, amount in totals.items())
            self.stdout.write(f"  Total: {shown} for {len(per_customer)} customer(s)")

        if apply and per_customer:
            result = expire_referral_credit_backlog()
            taken = (
                ", ".join(
                    f"{amount} {currency}" for currency, amount in result["taken_back"].items()
                )
                or "nothing"
            )
            self.stdout.write(
                self.style.SUCCESS(f"  Took back {taken} from {result['expired']} reward(s).")
            )
            if result["failed"]:
                self.stdout.write(
                    self.style.WARNING(
                        f"  {result['failed']} reward(s) failed (a checkout may be using the "
                        f"credit); see the log and run again."
                    )
                )
