"""List reviews whose stored images the storefront hides, and optionally send them back to pending.

Image links on customer reviews are checked when they are written, and the
storefront shows only links to the store's own media (or, on reviews imported
from another platform, that platform's http(s) links). Items stored before
those checks existed, such as dicts or links to other sites, stay in the
database but are hidden. This command finds them so the merchant can look at
those reviews again.

Read-only by default. With --apply, approved reviews that hold such items go
back to pending approval; their images are left as they are, for the merchant
to remove in the review's admin page.
"""

import json

from django.core.management.base import BaseCommand

from catalog.services.review_moderation import reviews_with_hidden_images


class Command(BaseCommand):
    help = "List reviews with stored images the storefront hides; --apply sends them to pending."

    def add_arguments(self, parser):
        parser.add_argument(
            "--apply",
            action="store_true",
            help="Send approved reviews with hidden image items back to pending approval.",
        )

    def handle(self, *args, **options):
        apply = options["apply"]
        found = 0
        sent_back = 0

        for review, hidden in reviews_with_hidden_images():
            found += 1
            state = "approved" if review.is_approved else "pending"
            items = ", ".join(json.dumps(item, default=str)[:120] for item in hidden)
            self.stdout.write(
                f"Review {review.pk} (product {review.product_id}, {state}): {len(hidden)} "
                f"hidden item(s): {items}"
            )
            if apply and review.is_approved:
                review.is_approved = False
                # Not an edit by anyone: keep updated_at as it was.
                review.save(update_fields=["is_approved"])
                sent_back += 1

        if apply:
            self.stdout.write(
                self.style.SUCCESS(
                    f"{found} review(s) with hidden image items; {sent_back} sent back to pending."
                )
            )
        else:
            self.stdout.write(self.style.SUCCESS(f"{found} review(s) with hidden image items."))
            if found:
                self.stdout.write("Re-run with --apply to send the approved ones back to pending.")
