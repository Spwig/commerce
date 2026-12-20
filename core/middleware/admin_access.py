"""
Admin Access Control Middleware

Prevents POS-only staff (and any staff without admin-access roles) from
accessing the Django admin panel.

Rules (deny-by-default):
- Superusers always pass
- Staff with at least one role that has can_access_admin=True pass
- Staff with NO roles assigned are denied — they must be given a role
- Staff whose only roles have can_access_admin=False get redirected
- Non-staff users are handled by Django's built-in admin auth
"""

import logging

from django.contrib import messages
from django.contrib.messages.storage import default_storage
from django.shortcuts import redirect
from django.utils.translation import gettext as _

from core.middleware.admin_paths import is_admin_path, strip_language_prefix

logger = logging.getLogger(__name__)

# The admin's own sign-in and sign-out pages, which every staff member may open.
ADMIN_SIGN_IN_OUT_PREFIXES = ("/admin/login/", "/admin/logout/")


class AdminAccessMiddleware:
    """
    Gate admin panel access based on StaffRole.can_access_admin.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Decide on path_info, the path the URL resolver routes: request.path
        # still carries a market segment (/nz/en/admin/) or a deployment
        # subpath (/shop/en/admin/), and would let the admin through unchecked.
        path = request.path_info

        # Only check admin paths (any store language: /en/admin/, /fil/admin/)
        if not is_admin_path(path):
            return self.get_response(request)

        # Only check authenticated staff users
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated or not user.is_staff:
            return self.get_response(request)

        # Superusers always have access
        if user.is_superuser:
            return self.get_response(request)

        # Allow the admin login/logout pages themselves
        if strip_language_prefix(path).startswith(ADMIN_SIGN_IN_OUT_PREFIXES):
            return self.get_response(request)

        # Check role-based admin access
        from staff_roles.services import can_access_admin

        if not can_access_admin(user):
            # This middleware runs before MessageMiddleware, so request._messages
            # isn't set up yet — and returning the redirect here short-circuits
            # MessageMiddleware entirely, so it never gets to persist a message
            # either. Build a fresh storage and write the message onto the
            # redirect ourselves: the denied user still gets the explanation on
            # the storefront, with no MessageFailure 500.
            response = redirect("/")
            storage = default_storage(request)
            storage.add(
                messages.ERROR,
                _(
                    "Your account doesn't have admin access yet. "
                    "Ask your store owner to assign you a staff role."
                ),
            )
            storage.update(response)
            return response

        return self.get_response(request)
