"""Let automatic jobs run again after a restore, for a store without access to its admin."""

from django.core.management.base import BaseCommand

from core.celery_utils import automation_is_paused
from management.models import SystemStatus
from management.services.backup_service import resume_automation


class Command(BaseCommand):
    help = (
        "Resume subscription payments, payouts, scheduled emails and other automatic jobs, "
        "which a restore has paused. Check the store first: they may repeat what was "
        "already done after the backup was made."
    )

    def add_arguments(self, parser):
        parser.add_argument("--yes", action="store_true", help="resume; without it, only show")

    def handle(self, *args, **options):
        if not automation_is_paused():
            self.stdout.write("Automatic jobs are not paused.")
            return
        status = SystemStatus.get_instance()
        self.stdout.write(f"Paused since {status.automation_paused_at:%Y-%m-%d %H:%M} UTC.")
        if status.automation_note:
            self.stdout.write(status.automation_note)
        if options["yes"]:
            resume_automation()
            self.stdout.write(self.style.SUCCESS("Automatic jobs are running again."))
        else:
            self.stdout.write("Run this again with --yes to resume them.")
