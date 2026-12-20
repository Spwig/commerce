"""
List accounts that may have taken over checkout guests' orders. Changes nothing.

The store gives guest_ usernames only to checkout guests, and nobody can sign in to
those: they have no password and no social login. Before Spwig 1.9.2, the registration
API let anyone choose a guest_ username, and social sign-up could produce one from the
provider's name or email. Such an account could take over the orders of guests with the
same email address, past and future. Each account listed here deserves a look: compare
its email, orders and sign-up date with your guest orders before you act.

A takeover that was completed through the convert-guest API no longer has a guest_
username: it was renamed to its email in lower case. A second list shows accounts that
can sign in and carry the signs such a takeover leaves, and whether each has confirmed
its email. Search your logs for "Pre-conversion merge for" to see which guests were
merged into which account.

Usage:
    python manage.py find_suspect_guest_accounts
"""

from django.core.management.base import BaseCommand

from accounts.services.guest_accounts import (
    POSSIBLE_TAKEOVER_SIGNS,
    find_possible_guest_takeovers,
    find_suspect_guest_accounts,
)


class Command(BaseCommand):
    help = (
        "List accounts that may have taken over guest orders: guest_ accounts that can sign "
        "in, and accounts showing signs of an earlier takeover (changes nothing)"
    )

    def handle(self, *args, **options):
        self._list_guest_named_accounts()
        self._list_possible_takeovers()
        self.stdout.write("\nNothing was changed.")

    def _list_guest_named_accounts(self):
        suspects = list(find_suspect_guest_accounts())

        if not suspects:
            self.stdout.write(
                self.style.SUCCESS("No accounts with a guest_ username that can sign in found.")
            )
            return

        self.stdout.write(
            self.style.WARNING(
                f"Found {len(suspects)} account(s) with a guest_ username that can sign in:\n"
            )
        )
        self.stdout.write(
            f"{'ID':>8}  {'Date joined':<20}  {'Last sign-in':<20}  {'Signs in with':<21}  "
            f"{'Orders':>6}  Username / email"
        )
        for user in suspects:
            joined = user.date_joined.strftime("%Y-%m-%d %H:%M") if user.date_joined else "-"
            last_login = user.last_login.strftime("%Y-%m-%d %H:%M") if user.last_login else "-"
            signs_in_with = "+".join(
                name
                for name, present in (
                    ("password", user.has_usable_password()),
                    ("social login", user.has_social_login),
                )
                if present
            )
            self.stdout.write(
                f"{user.pk:>8}  {joined:<20}  {last_login:<20}  {signs_in_with:<21}  "
                f"{user.order_count:>6}  {user.username} / {user.email or '-'}"
            )

    def _list_possible_takeovers(self):
        accounts = list(find_possible_guest_takeovers())

        self.stdout.write("")
        if not accounts:
            self.stdout.write(
                self.style.SUCCESS(
                    "No other accounts show signs of having taken over guest orders."
                )
            )
            return

        self.stdout.write(
            self.style.WARNING(
                f"Found {len(accounts)} other account(s) that can sign in and show signs of "
                "having taken over guest orders. Look first at those whose email is not "
                "confirmed:\n"
            )
        )
        self.stdout.write(
            f"{'ID':>8}  {'Date joined':<20}  {'Email confirmed':<15}  {'Orders':>6}  "
            "Username / email: signs"
        )
        for user in accounts:
            joined = user.date_joined.strftime("%Y-%m-%d %H:%M") if user.date_joined else "-"
            confirmed = "yes" if user.email_confirmed else "NO"
            signs = "; ".join(
                text for name, text in POSSIBLE_TAKEOVER_SIGNS.items() if getattr(user, name)
            )
            self.stdout.write(
                f"{user.pk:>8}  {joined:<20}  {confirmed:<15}  {user.order_count:>6}  "
                f"{user.username} / {user.email or '-'}: {signs}"
            )
        self.stdout.write(
            "\nTo see which guests were merged into an account, search your logs for "
            '"Pre-conversion merge for" followed by its email.'
        )
