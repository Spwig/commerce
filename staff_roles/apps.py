from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class StaffRolesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "staff_roles"
    verbose_name = _("Staff Roles")

    def ready(self):
        from staff_roles import signals  # noqa: F401
        from staff_roles.admin_gates import (
            block_secret_lookups,
            require_change_permission_for_actions,
        )

        require_change_permission_for_actions()
        block_secret_lookups()
