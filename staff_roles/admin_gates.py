"""ModelAdmin mixins that close gaps Django admin leaves to the author.

``GatedAdminViewMixin`` is the permission gate for custom pages registered in
``ModelAdmin.get_urls()``; ``ProtectSuperusersAdminMixin`` is for user admins.

``admin_site.admin_view()`` only proves the caller is a staff user. Django's own
changelist/add/change/delete views check the model permission themselves, but a
custom page does not unless its author remembers to, so any staff role that may
enter the admin could open it.

Register custom pages through :meth:`GatedAdminViewMixin.gated_view` instead::

    class BackupAdmin(GatedAdminViewMixin, admin.ModelAdmin):
        def get_urls(self):
            return [
                path("download/<int:pk>/", self.gated_view(self.download, "change")),
            ] + super().get_urls()
"""

from functools import wraps

from django.contrib.admin import ModelAdmin
from django.contrib.auth import get_permission_codename
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse


class GatedAdminViewMixin:
    """Adds ``gated_view`` to a ModelAdmin."""

    def gated_view(self, view, action="view"):
        """Wrap ``view`` so it needs this model's ``action`` permission.

        ``action`` is "view", "add", "change" or "delete". The user's permission
        is checked directly rather than through ``has_<action>_permission()``:
        several admins override those to return False for everyone (a log that
        can't be edited), which would lock the store owner out too.

        Superusers pass automatically. XHR callers get a JSON 403.
        """
        opts = self.model._meta
        perm = f"{opts.app_label}.{get_permission_codename(action, opts)}"

        @wraps(view)
        def _gated(request, *args, **kwargs):
            if not request.user.has_perm(perm):
                if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                    return JsonResponse({"success": False, "error": "forbidden"}, status=403)
                raise PermissionDenied
            return view(request, *args, **kwargs)

        # Same marker the staff_roles.decorators gates set.
        _gated.spwig_permission_gate = ("permission", (perm,))
        return self.admin_site.admin_view(_gated)


class ProtectSuperusersAdminMixin:
    """Stops non-superusers raising privileges through a user admin.

    "Users & Roles: Full" grants ``auth.change_user`` so a manager can run the
    staff list. Django's stock user admin lets anyone with that permission tick
    ``is_superuser`` or add raw permissions, and edit the owner's email or
    password. Roles are how a non-superuser grants access, so for them the
    privilege fields are read-only and superuser accounts can't be edited or
    deleted. Matches the mobile Admin API (``admin_api.views.staff``).
    """

    privilege_fields = ("is_superuser", "user_permissions")

    @staticmethod
    def _is_protected(request, obj):
        return obj is not None and obj.is_superuser and not request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and not self._is_protected(request, obj)

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and not self._is_protected(request, obj)

    def get_readonly_fields(self, request, obj=None):
        fields = super().get_readonly_fields(request, obj)
        if request.user.is_superuser:
            return fields
        return (*fields, *(f for f in self.privilege_fields if f not in fields))


def require_change_permission_for_actions():
    """Make bulk actions need "change" permission unless they say otherwise.

    Django runs an action without ``permissions=[...]`` for anyone who can open
    the list, so "View" access was enough to mark orders paid or approve payouts.
    An action that only reads declares ``@admin.action(permissions=["view"])``.

    ``can_act_on_model`` covers models no role can hold "change" on. It asks about
    the user rather than ``has_change_permission()``, for the reason given in
    ``GatedAdminViewMixin.gated_view``. Called once from ``StaffRolesConfig.ready``.
    """
    original = ModelAdmin._filter_actions_by_permissions
    if getattr(original, "_spwig_requires_change", False):
        return

    def _filter_actions_by_permissions(self, request, actions):
        from staff_roles.services import can_act_on_model

        may_change = can_act_on_model(request.user, self.opts)
        return [
            action
            for action in original(self, request, actions)
            if may_change or hasattr(action[0], "allowed_permissions")
        ]

    _filter_actions_by_permissions._spwig_requires_change = True
    ModelAdmin._filter_actions_by_permissions = _filter_actions_by_permissions


# Values that are credentials, or that contain them.
SECRET_FIELDS = frozenset(
    {
        "password",
        "token",
        "verification_token",
        "unsubscribe_token",
        "sms_verification_code",
        "jwt_token",
        "access_token",
        "refresh_token",
        "secret",
        "secret_key",
        "api_key",
        "client_secret",
        "license_key",
        "cashier_pin",
        "cashier_pin_hash",
        "manager_pin",
        "manager_pin_hash",
        "html_body",
        "text_body",
        "headers",
        "attachments",
        # A clicked link, which may carry a token
        "event_data",
        # SMS text, with its verification code
        "message",
    }
)


def block_secret_lookups():
    """Refuse admin list filters on secret fields for everyone but superusers.

    Admin lists accept any field of the model as a URL filter, so
    ``?token__startswith=a`` answers whether a hidden value starts with "a", and
    repeating it reveals the whole value. Django blocks this only for ``password``
    in its own user admin. Called once from ``StaffRolesConfig.ready``.
    """
    original = ModelAdmin.lookup_allowed
    if getattr(original, "_spwig_blocks_secrets", False):
        return

    def lookup_allowed(self, lookup, value, request=None):
        is_superuser = request is not None and request.user.is_superuser
        if not is_superuser and SECRET_FIELDS.intersection(lookup.split("__")):
            return False
        return original(self, lookup, value, request)

    lookup_allowed._spwig_blocks_secrets = True
    ModelAdmin.lookup_allowed = lookup_allowed


class SuperuserOnlyAdminMixin:
    """A ModelAdmin only the store owner may open, whatever a role grants."""

    def has_module_permission(self, request):
        return request.user.is_superuser and super().has_module_permission(request)

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser and super().has_view_permission(request, obj)

    def has_add_permission(self, request):
        return request.user.is_superuser and super().has_add_permission(request)

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser and super().has_delete_permission(request, obj)


class OwnerOnlyFieldsAdminMixin:
    """Shows the fields in ``owner_only_fields`` to the store owner only.

    For a value that works like a key, such as the token in a confirmation or an
    unsubscribe link: whoever holds it can act as the person it was sent to. Only the
    owner may search by it either. Pair it with an entry in ``SECRET_FIELDS``, so the
    list cannot be filtered by the value.
    """

    owner_only_fields = ()

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        if request.user.is_superuser or not self.owner_only_fields:
            return fieldsets
        hidden = set(self.owner_only_fields)

        def keep(fields):
            kept = []
            for field in fields:
                if isinstance(field, (list, tuple)):
                    line = [f for f in field if f not in hidden]
                    if line:
                        kept.append(tuple(line))
                elif field not in hidden:
                    kept.append(field)
            return kept

        kept = [
            (name, {**options, "fields": keep(options["fields"])}) for name, options in fieldsets
        ]
        # A section that showed only such a field is left out, not shown empty
        return [(name, options) for name, options in kept if options["fields"]]

    def get_search_fields(self, request):
        # Searching by the value would let staff confirm it one character at a time
        fields = super().get_search_fields(request)
        if request.user.is_superuser:
            return fields
        hidden = set(self.owner_only_fields)
        return [f for f in fields if f.lstrip("^=@") not in hidden]
