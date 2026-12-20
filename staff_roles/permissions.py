"""
DRF permission classes for role-based access control.
"""

from rest_framework import permissions

from staff_roles.services import get_pos_permission, has_category_access
from staff_roles.storefront_tokens import acts_as_staff, is_storefront_token_sign_in


class HasPOSPermission(permissions.BasePermission):
    """
    Check POS-specific permission flags from StaffRole.

    Usage:
        @permission_classes([IsStaffUser, HasPOSPermission('pos_refund')])

    Or as a factory:
        permission_classes = [IsStaffUser, pos_permission('pos_refund')]
    """

    def __init__(self, required_permission=None):
        self.required_permission = required_permission

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if is_storefront_token_sign_in(request.user):
            return False
        if request.user.is_superuser:
            return True
        return bool(get_pos_permission(request.user, self.required_permission))


def pos_permission(permission_key):
    """
    Factory function to create a permission class for a specific POS permission.

    Usage in views:
        @permission_classes([IsStaffUser, pos_permission('pos_refund')])
    """

    class POSPermission(HasPOSPermission):
        def __init__(self):
            super().__init__(required_permission=permission_key)

    POSPermission.__name__ = f"POSPermission_{permission_key}"
    POSPermission.__qualname__ = f"POSPermission_{permission_key}"
    return POSPermission


def staff_has_category(user, *categories, level="view"):
    """True if ``user`` is active staff with ``level`` access to any of ``categories``.

    For code that widens a customer-facing endpoint for staff ("staff see every
    record"). ``is_staff`` alone says nothing about which records. A request signed
    in with a storefront API token is never staff here, so the endpoint serves the
    caller's own records only (``staff_roles.storefront_tokens``).
    """
    if not acts_as_staff(user):
        return False
    # The owner's API tokens have superuser removed, and an owner normally has no
    # role, so there is nothing to check a category against. The token's scope has
    # already been enforced (fail-closed) for this URL and stands in for it, for
    # reading only and never for staff accounts or the platform itself.
    if getattr(user, "_is_scoped_token_of_superuser", False) and level == "view":
        return any(category not in ("users", "system") for category in categories)
    return any(has_category_access(user, category, level) for category in categories)


def category_access_permission(*categories):
    """
    DRF permission class: "view" access to read, "full" access to change anything.

    The REST counterpart of ``staff_roles.decorators.requires_category_access``.
    Use it instead of ``IsAdminUser``, which only proves the caller is staff.

    Usage:
        permission_classes = [category_access_permission("orders")]
    """

    class CategoryAccessPermission(permissions.BasePermission):
        def has_permission(self, request, view):
            level = "view" if request.method in permissions.SAFE_METHODS else "full"
            return staff_has_category(request.user, *categories, level=level)

    CategoryAccessPermission.__name__ = f"CategoryAccess_{'_'.join(categories)}"
    CategoryAccessPermission.__qualname__ = CategoryAccessPermission.__name__
    return CategoryAccessPermission


class IsStaffMember(permissions.BasePermission):
    """
    Active staff, signed in any way but a storefront API token.

    Proves "is a staff user" and nothing more, like DRF's ``IsAdminUser``, which it
    replaces where a view is meant for every staff member. Anything that touches
    store data needs ``category_access_permission`` instead.
    """

    def has_permission(self, request, view):
        return acts_as_staff(request.user)
