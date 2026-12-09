"""
MFA Enforcement Middleware

Enforces two-factor authentication requirements for staff users
based on SiteSettings configuration.

This middleware handles two separate concerns:
1. Enforcement: Requiring users to SET UP 2FA based on policy
2. Verification: Requiring users who HAVE 2FA to verify on login
"""

import logging
import re

from django.contrib import messages
from django.contrib.auth.models import AnonymousUser
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.utils import timezone
from django.utils.deprecation import MiddlewareMixin
from django.utils.translation import get_supported_language_variant
from django.utils.translation import gettext as _

from core.services.mfa_session import (
    MFA_VERIFIED_SESSION_KEY,  # noqa: F401  (re-export)
    session_awaits_mfa,
    user_has_mfa,
)
from core.services.trusted_devices import TRUSTED_DEVICE_COOKIE  # noqa: F401  (re-export)

logger = logging.getLogger(__name__)


# Optional language prefix, including region/script subtags (/en, /zh-hans,
# /pt-br, codes added by language packs). Matching too broadly only ever adds
# enforcement; matching too narrowly let /zh-hans/admin/ skip 2FA entirely.
LANG_PREFIX = r"(?:/[a-z]{2,3}(?:-[a-z0-9]+)*)?"

# Match admin paths with or without language prefix
# e.g. /admin/, /en/admin/, /zh-hant/admin/login/
ADMIN_PATH_RE = re.compile(rf"^{LANG_PREFIX}/admin/")

# Paths outside the admin that never carry a language prefix and are never
# admin pages, even when the first segment looks like one (/api/admin/...).
NON_ADMIN_ROOTS = ("/static/", "/media/", "/api/", "/i18n/", "/oidc/")

_FIRST_SEGMENT_RE = re.compile(r"^/([\w@-]+)(/.*)$")


def is_admin_url(path):
    """
    Whether ``path`` is an admin page (``/admin/...`` or ``/<language>/admin/...``).

    Strict: the first segment only counts as a language prefix if it is one of
    the store's languages. ``ADMIN_PATH_RE`` is deliberately looser (it accepts
    any two- or three-letter segment, so ``/api/admin/`` matches) because there
    a false match only adds 2FA enforcement; here a false match would exempt
    the path from the 2FA session gate.
    """
    if path.startswith(NON_ADMIN_ROOTS) or not ADMIN_PATH_RE.match(path):
        return False
    if path.startswith("/admin/"):
        return True
    match = _FIRST_SEGMENT_RE.match(path)
    if not match:
        return False
    try:
        get_supported_language_variant(match.group(1), strict=True)
    except LookupError:
        return False
    return match.group(2).startswith("/admin/")


class MFASessionGateMiddleware:
    """
    Treat a session that has not finished 2FA as signed out outside the admin.

    A password alone (the admin sign-in form, the headless API login) creates a
    full Django session. For an account with 2FA only admin pages used to ask for
    the code; every other page and API saw a signed-in user, so a stolen password
    could turn 2FA off at /accounts/2fa/ or call the staff API.

    Now, for an account with 2FA whose session has not finished 2FA (see
    ``core.services.mfa_session``), ``request.user`` is anonymous on every URL
    except admin pages, where ``MFAEnforcementMiddleware`` sends the session to
    the admin 2FA page, and the sign-out URLs. The session itself is kept, so
    finishing 2FA on the admin page completes the same sign-in.

    Must run after AuthenticationMiddleware and before anything that acts on
    ``request.user``.
    """

    SKIP_PREFIXES = ("/static/", "/media/")

    # Signing out only ever reduces access, so let a pending session do it.
    SIGN_OUT_PATTERNS = [
        re.compile(rf"^{LANG_PREFIX}/accounts/logout/$"),
        re.compile(r"^/api/accounts/logout/$"),
        re.compile(r"^/oidc/logout/$"),
    ]

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if self._should_sign_out(request):
            anonymous = AnonymousUser()
            request.user = anonymous

            async def auser():
                return anonymous

            request.auser = auser
        return self.get_response(request)

    def _should_sign_out(self, request):
        path = request.path_info
        if path.startswith(self.SKIP_PREFIXES):
            return False
        if is_admin_url(path):
            return False
        if any(pattern.match(path) for pattern in self.SIGN_OUT_PATTERNS):
            return False
        user = getattr(request, "user", None)
        return session_awaits_mfa(request, user)


class MFAEnforcementMiddleware(MiddlewareMixin):
    """
    Enforce MFA requirements for staff users accessing the admin.

    This middleware:
    1. Checks if 2FA enforcement is enabled in SiteSettings
    2. Determines if the current user requires 2FA
    3. Checks if user has 2FA set up or is within grace period
    4. Checks for trusted device cookie
    5. Redirects to 2FA setup if required

    Enforcement Levels:
    - disabled: 2FA is optional for all staff
    - recommended: Show prompts but allow access
    - required: Must have 2FA to access admin (after grace period)
    """

    # Paths that are always exempt from MFA enforcement (no language prefix)
    EXEMPT_PATHS_NO_PREFIX = [
        "/static/",
        "/media/",
        "/api/",
        "/i18n/",
        "/oidc/",
    ]

    # Paths that may have a language prefix (e.g. /en/accounts/mfa/)
    EXEMPT_PATH_PATTERNS = [
        re.compile(rf"^{LANG_PREFIX}/accounts/mfa/"),
        re.compile(rf"^{LANG_PREFIX}/accounts/2fa/"),
        re.compile(rf"^{LANG_PREFIX}/account/2fa/"),
        re.compile(rf"^{LANG_PREFIX}/accounts/login/"),
        re.compile(rf"^{LANG_PREFIX}/accounts/logout/"),
        re.compile(rf"^{LANG_PREFIX}/admin/login/"),
        re.compile(rf"^{LANG_PREFIX}/admin/logout/"),
        re.compile(rf"^{LANG_PREFIX}/admin/jsi18n/"),
        # The admin 2FA page itself (CustomUserAdmin: /admin/auth/user/mfa/verify/).
        # Anchored: a substring match would exempt any crafted admin URL that
        # merely contains "/mfa/verify/".
        re.compile(rf"^{LANG_PREFIX}/admin/[\w-]+/[\w-]+/mfa/verify/$"),
    ]

    def process_request(self, request):
        """Check MFA requirements before processing admin requests."""

        # path_info is what URL resolution uses; request.path also carries any
        # deployment subpath (SCRIPT_NAME) and would not match the patterns.
        path = request.path_info

        # Skip for paths that never have language prefix
        if any(path.startswith(p) for p in self.EXEMPT_PATHS_NO_PREFIX):
            return None

        # Skip for exempt paths (with optional language prefix)
        if any(pattern.match(path) for pattern in self.EXEMPT_PATH_PATTERNS):
            return None

        # Only check for admin paths (with optional language prefix)
        if not ADMIN_PATH_RE.match(path):
            return None

        # Skip for unauthenticated users
        if not request.user.is_authenticated:
            return None

        # Skip for non-staff users
        if not request.user.is_staff:
            return None

        # Check if user has 2FA enabled
        user_has_2fa = user_has_mfa(request.user)

        # FIRST: If user has 2FA, verify they've completed MFA verification this
        # session. A trusted device (same cookie and validator as the login
        # paths) counts as verified; session_awaits_mfa marks it.
        if user_has_2fa and session_awaits_mfa(request, request.user):
            return self._redirect_to_mfa_verification(request)

        # User already has 2FA (and has verified it this session): the
        # grace-period and setup-enforcement logic below is only for users
        # WITHOUT 2FA, so there is nothing left to enforce.
        if user_has_2fa:
            return None

        # Get site settings for enforcement checks
        from core.models import SiteSettings

        try:
            settings = SiteSettings.get_settings()
        except Exception as e:
            logger.error(f"Failed to get site settings for MFA enforcement: {e}")
            return None

        # Check if enforcement is enabled
        enforcement_level = settings.staff_2fa_enforcement
        if enforcement_level == "disabled":
            return None

        if enforcement_level == "recommended":
            # Just show a recommendation, don't block
            if not user_has_2fa and not self._has_dismissed_recommendation(request):
                self._show_recommendation(request)
            return None

        # enforcement_level == 'required'
        # User doesn't have 2FA set up - check grace period
        if self._is_within_grace_period(request.user, settings):
            # Within grace period - show reminder but allow access
            self._show_setup_reminder(request, settings)
            return None

        # Grace period expired or enforcement is immediate
        # Redirect to MFA setup
        return self._redirect_to_mfa_setup(request)

    def _is_within_grace_period(self, user, settings):
        """
        Check if user is within the 2FA setup grace period.

        Grace period logic:
        - If grace_period_days is 0, no grace period (immediate enforcement)
        - If enforcement_date is not set, user is in grace period (shouldn't happen)
        - For existing users: grace ends at (enforcement_date + grace_period_days)
        - For new users (created after enforcement_date): grace ends at (date_joined + grace_period_days)
        """
        if settings.staff_2fa_grace_period_days == 0:
            return False

        if not settings.staff_2fa_enforcement_date:
            # Enforcement date not set - allow access (this is a config issue)
            logger.warning("2FA enforcement is 'required' but enforcement_date is not set")
            return True

        # Determine grace period end date
        # For users created after enforcement, use their join date
        if user.date_joined > settings.staff_2fa_enforcement_date:
            # New user - grace period from account creation
            grace_end = user.date_joined + timezone.timedelta(
                days=settings.staff_2fa_grace_period_days
            )
        else:
            # Existing user - grace period from enforcement date
            grace_end = settings.staff_2fa_enforcement_date + timezone.timedelta(
                days=settings.staff_2fa_grace_period_days
            )

        return timezone.now() < grace_end

    def _get_grace_days_remaining(self, user, settings):
        """Calculate remaining days in grace period."""
        if not settings.staff_2fa_enforcement_date:
            return settings.staff_2fa_grace_period_days

        # Determine grace period end date
        if user.date_joined > settings.staff_2fa_enforcement_date:
            grace_end = user.date_joined + timezone.timedelta(
                days=settings.staff_2fa_grace_period_days
            )
        else:
            grace_end = settings.staff_2fa_enforcement_date + timezone.timedelta(
                days=settings.staff_2fa_grace_period_days
            )

        delta = grace_end - timezone.now()
        return max(0, delta.days)

    def _has_dismissed_recommendation(self, request):
        """Check if user has dismissed the 2FA recommendation."""
        return request.session.get("2fa_recommendation_dismissed", False)

    def _show_recommendation(self, request):
        """Show a recommendation to set up 2FA."""
        if not hasattr(request, "_mfa_recommendation_shown"):
            messages.info(
                request,
                _(
                    "For better security, we recommend enabling two-factor authentication. "
                    "You can set this up in your account settings."
                ),
            )
            request._mfa_recommendation_shown = True

    def _show_setup_reminder(self, request, settings):
        """Show a reminder to set up 2FA during grace period."""
        if not hasattr(request, "_mfa_reminder_shown"):
            days_remaining = self._get_grace_days_remaining(request.user, settings)
            level = messages.WARNING if days_remaining <= 3 else messages.INFO

            messages.add_message(
                request,
                level,
                _(
                    "Two-factor authentication will be required in %(days)s day(s). "
                    "Please set up 2FA in your account settings to continue accessing the admin."
                )
                % {"days": days_remaining},
            )
            request._mfa_reminder_shown = True

    def _redirect_to_mfa_setup(self, request):
        """Redirect user to MFA setup page."""
        messages.error(
            request,
            _(
                "Two-factor authentication is required for admin access. "
                "Please set up 2FA to continue."
            ),
        )
        # Redirect to allauth MFA setup
        try:
            setup_url = reverse("mfa_activate_totp")
        except Exception:
            # Fallback URL
            setup_url = "/accounts/2fa/totp/activate/"

        # Include next parameter to return after setup
        next_url = request.get_full_path()
        return HttpResponseRedirect(f"{setup_url}?next={next_url}")

    def _redirect_to_mfa_verification(self, request):
        """Redirect user to MFA verification page."""
        # Store the next URL in session for redirect after verification
        request.session["mfa_next_url"] = request.get_full_path()

        try:
            verify_url = reverse("admin:mfa_verify")
        except Exception:
            verify_url = "/admin/mfa/verify/"

        return HttpResponseRedirect(verify_url)
