"""
Set each licence key's activation count from its device records.

Before 1.9.2 the public activation API kept LicenseKey.current_activations by
adding and subtracting in Python, so parallel requests could leave it out of
step with the devices actually recorded. Activating or deactivating a key now
recounts it, so this is only needed once, for keys nobody has touched since.

Keys found active on more devices than they allow are reported and left as
they are: no device is deactivated. The licence key list in the admin already
flags keys at or over their limit.
"""

from django.core.management.base import BaseCommand
from django.db.models import Count, F, Q

from catalog.models import LicenseKey


class Command(BaseCommand):
    help = (
        "Set each licence key's activation count to the number of devices it is "
        "active on. Keys over their device limit are reported, not changed."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would change without saving anything",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        if dry_run:
            self.stdout.write(self.style.WARNING("DRY RUN - no changes will be made\n"))

        keys = LicenseKey.objects.annotate(
            active_devices=Count("activations", filter=Q(activations__is_active=True))
        )

        changed = 0
        for key in keys.exclude(current_activations=F("active_devices")).order_by("pk").iterator():
            label = self._label(key)
            if dry_run:
                self.stdout.write(
                    f"  {label}: would set {key.current_activations} -> {key.active_devices}"
                )
            else:
                was = key.current_activations
                now = key.recount_activations()  # locks the key and counts again
                self.stdout.write(f"  {label}: {was} -> {now}")
            changed += 1

        over_limit = list(
            keys.filter(active_devices__gt=F("max_activations"))
            .order_by("pk")
            .values_list("pk", "key", "active_devices", "max_activations")
        )
        for pk, key, active, allowed in over_limit:
            self.stdout.write(
                self.style.WARNING(
                    f"  #{pk} (•••• {key[-4:]}) is active on {active} devices, "
                    f"{allowed} allowed - left as it is"
                )
            )

        verb = "would change" if dry_run else "changed"
        self.stdout.write(
            self.style.SUCCESS(
                f"{changed} licence key(s) {verb}; {len(over_limit)} over their device limit."
            )
        )

    @staticmethod
    def _label(key):
        # Never print a whole key: it is what activates the software
        return f"#{key.pk} (•••• {key.key[-4:]})"
