"""Clear stored theme and branding tokens that aren't plain CSS values."""

from django.core.management.base import BaseCommand

from design.services.token_validation import clear_unsafe_stored_tokens
from design.theme_models import Theme, ThemeBranding


class Command(BaseCommand):
    help = (
        "Clear stored theme and branding tokens that aren't plain CSS values. "
        "It also runs after every migrate."
    )

    def handle(self, *args, **options):
        removed = clear_unsafe_stored_tokens(Theme, ThemeBranding)
        for name in removed:
            self.stdout.write(f"Cleared {name}")
        self.stdout.write(self.style.SUCCESS(f"{len(removed)} token(s) cleared."))
