"""
Account Status Enforcement Middleware (Spwig-Hosted Only)

For Spwig-hosted installations, enforces restrictions based on account_status,
for signed-in staff on every path (visitors and customers are never restricted):
- suspended / read_only: refuses write operations (POST, PUT, PATCH, DELETE):
  403 JSON on the APIs, elsewhere a message and a redirect back
- cancelled: refuses everything: 403 JSON on the APIs, elsewhere a "subscription
  cancelled" page (403) that links to the Spwig account page and offers sign-out

Signing in and out (and the rest of core.hosted_account_status's ways in and out)
always stays open. Self-hosted installations pass through unconditionally.

What is refused is decided by ``core.hosted_account_status``, which the DRF
authenticators and the sync API also apply to token-authenticated requests:
their user is not known yet when this middleware runs.
"""

import logging

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _

from core.hosted_account_status import (
    ACCOUNT_CANCELLED,
    account_status_restriction,
    api_denial_body,
    hosted_account_url,
    is_api_path,
)

logger = logging.getLogger(__name__)


class AccountStatusMiddleware:
    """
    Enforce account status restrictions for Spwig-hosted installations.

    Must be placed after AdminReadOnlyMiddleware in the MIDDLEWARE list.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Decide on path_info, the path the URL resolver routes: request.path
        # still carries a market segment (/nz/en/admin/) or a deployment
        # subpath (/shop/en/admin/).
        path = request.path_info
        user = getattr(request, "user", None)
        restriction = account_status_restriction(user, path, request.method)
        if restriction is None:
            return self.get_response(request)

        logger.info(
            "Hosted account status: refused %s %s for user %s (%s)",
            request.method,
            path,
            user.username,
            restriction,
        )

        if is_api_path(path):
            return JsonResponse(api_denial_body(restriction), status=403)

        if restriction == ACCOUNT_CANCELLED:
            # A page, not a redirect to the sign-in page: for someone already
            # signed in, the admin's login view sends them straight back to the
            # admin index, which would redirect to sign-in again, endlessly.
            return render(
                request,
                "core/account_cancelled.html",
                {"reactivate_url": hosted_account_url("hosting_reactivate")},
                status=403,
            )

        # Suspended / read-only: a write outside the APIs (admin or storefront form)
        messages.warning(
            request,
            _(
                "Your account is currently suspended. "
                "This action is not available until your account is restored."
            ),
        )
        # Back to the page the write came from, but only if that page is on
        # this store: a substring check passed https://evil.example/?shop.example.com.
        referer = request.META.get("HTTP_REFERER", "")
        if referer and url_has_allowed_host_and_scheme(
            referer,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return redirect(referer)
        return redirect(request.path)
