from django.apps import AppConfig


class MembershipConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "membership"
    verbose_name = "Membership"

    def ready(self):
        """Import signal handlers when the app is ready."""
        import membership.signals  # noqa
