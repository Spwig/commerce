"""
What a Spwig-hosted store's subscription status refuses, decided in one place.

The status binds the store's staff on every path, whatever credential they use:
a signed-in session (admin or storefront), the merchant app, the till, a merchant
API token, a DRF token or a sync token. Three gates apply it, and all of them ask
``account_status_restriction()`` / ``staff_account_status_restriction()``, so they
cannot drift apart:

- ``core.middleware.account_status.AccountStatusMiddleware``, for requests whose
  user is known when the middleware runs (a session);
- ``core.authentication.enforce_hosted_account_status``, called by the DRF
  authenticators (merchant app and till tokens, merchant API tokens, DRF tokens)
  as soon as they find the request's user. That only happens inside the view,
  after every middleware has run;
- ``migration.sync.api_views.sync_auth_required``, for sync tokens.

Rules, for staff of a Spwig-hosted store, on every path:

- ``suspended`` / ``read_only``: no writes. Every method except GET, HEAD,
  OPTIONS and TRACE counts as one, and so do the few staff pages that create
  something on GET (``WRITES_ON_READ``);
- ``cancelled``: nothing at all;

except the ways in and out: signing in and out, token refresh, 2FA, changing or
resetting a password, single sign-on, unlocking the till, switching language,
and accepting the licence agreement (LicenseAcceptanceMiddleware sends staff
there after an upgrade, and holds the admin until they accept). They change no
store data, and a merchant must still be able to sign in to see why the store is
restricted.

Visitors and customers (anyone who is not staff) are never restricted: the
storefront keeps working for them.
"""

from django.urls import Resolver404, resolve
from django.utils.translation import gettext as _

from core.middleware.admin_paths import is_always_open_path, strip_language_prefix

# Methods that only read. Anything else (POST, PUT, PATCH, DELETE, and any other
# method a client invents) counts as a write.
READ_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "TRACE"})

# Staff pages that write store data on a GET, by URL name: opening them creates a
# row (a new blank form or element, a loyalty membership) or saves one (a scene or
# design set-up, a journey's entry node, a storage connection test). A suspended
# or read-only store treats a GET to them as a write. Moving their create step to
# POST would mean reworking the admin buttons and scripts that open them, so they
# are named here instead.
#
# Pages that write on a GET but touch only caches, the session or their own
# sign-in are left out, so a restricted store can still open them: badge counts,
# the licence status page and the theme token diff (cache, or nothing); the
# storage sign-in callback (session); the community and SSO redirects (register
# the store's own single sign-on with Spwig on first use); the page preview (a
# request flag); the maintenance preview (creates site settings only on a store
# that has none); and translation jobs (records which model the translator
# service has loaded, mirroring that service).
WRITES_ON_READ = frozenset(
    {
        "form_builder:create_form",
        "admin:element_builder_customelement_add",
        "email_marketing_admin:journey_builder",
        "configurator_3d:scene_setup",
        "customizable_product:design_setup",
        "admin:management_storage_retest",
        # Enrols whoever opens it in the loyalty programme (a new LoyaltyMember)
        "loyalty:customer_dashboard",
    }
)

# Statuses that block write operations but allow read access
READ_ONLY_STATUSES = frozenset({"suspended", "read_only"})

# Statuses that block everything
LOCKOUT_STATUSES = frozenset({"cancelled"})

ACCOUNT_SUSPENDED = "account_suspended"
ACCOUNT_CANCELLED = "account_cancelled"

API_PREFIX = "/api/"

# The ways in and out besides the admin's own (core.middleware.admin_paths
# ALWAYS_OPEN_*: admin sign-in/out, password change, jsi18n, /accounts/, language
# switching). Matched after any language prefix is stripped.
WAYS_IN_AND_OUT_PREFIXES = (
    # The licence agreement (reading and accepting it): until it is accepted after
    # an upgrade, LicenseAcceptanceMiddleware sends staff here from the admin
    "/license/",
    # Single sign-on
    "/oidc/",
    "/admin/sso/",
    # The merchant app: sign-in, 2FA, token refresh, sign-out, password reset, SSO
    "/api/admin/auth/login/",
    "/api/admin/auth/verify-2fa/",
    "/api/admin/auth/refresh/",
    "/api/admin/auth/logout/",
    "/api/admin/auth/password-reset/",
    "/api/admin/auth/sso/",
    # The storefront account API: sign-in (and its 2FA step) and sign-out
    "/api/accounts/login/",
    "/api/accounts/logout/",
    # The till: sign-in, refresh, sign-out, and unlocking it (PIN, staff card,
    # passkey), which is signing in at the till
    "/api/pos/auth/",
    "/api/pos/terminals/unlock/",
    "/api/pos/terminals/unlock-card/",
    "/api/pos/webauthn/authenticate/",
)

# The admin's 2FA page (CustomUserAdmin's admin:mfa_verify), and only it.
ADMIN_2FA_PATH = "/admin/auth/user/mfa/verify/"


# A merchant manages their hosted subscription on Spwig HQ (spwig.com), not on
# their own store. These are HQ's routes in accounts.urls ("accounts:<name>"),
# registered only where SPWIG_IS_HQ is set, so this store cannot reverse them
# itself; tests/integration/request_gates checks each path against them.
SPWIG_HQ_URL = "https://spwig.com"
HOSTED_ACCOUNT_PATHS = {
    "hosting_detail": "/en/account/hosting/",
    "hosting_reactivate": "/en/account/hosting/reactivate/",
    "hosting_update_payment": "/en/account/hosting/update-payment/",
}


def hosted_account_url(route):
    """Absolute URL of HQ's ``accounts:<route>`` page for the hosted subscription."""
    return SPWIG_HQ_URL + HOSTED_ACCOUNT_PATHS[route]


def is_api_path(path):
    """True for the store's APIs (``/api/…``), which answer in JSON."""
    return path.startswith(API_PREFIX)


def is_way_in_or_out(path):
    """True for a page or endpoint that signs staff in or out (see the module docstring)."""
    if is_always_open_path(path):
        return True
    stripped = strip_language_prefix(path)
    return stripped.startswith(WAYS_IN_AND_OUT_PREFIXES) or stripped == ADMIN_2FA_PATH


def is_write(path, method):
    """True when a request with ``method`` to ``path`` can change store data."""
    if method not in READ_METHODS:
        return True
    try:
        return resolve(path).view_name in WRITES_ON_READ
    except Resolver404:
        return False


def account_status_restriction(user, path, method):
    """What the store's hosted account status refuses for ``user``'s request, if anything.

    ``path`` is ``request.path_info``. Returns ``ACCOUNT_CANCELLED``,
    ``ACCOUNT_SUSPENDED`` or ``None`` (allowed). Anyone who is not authenticated
    staff is never restricted. A superuser counts as staff even without
    ``is_staff``: the permission checks (has_category_access) let any superuser
    through.
    """
    if user is None or not user.is_authenticated:
        return None
    if not (user.is_staff or user.is_superuser):
        return None
    return staff_account_status_restriction(path, method)


def staff_account_status_restriction(path, method):
    """``account_status_restriction`` for a request already known to carry a staff credential.

    For credentials that stand for a staff member without a user on the request,
    such as a sync token.
    """
    if is_way_in_or_out(path):
        return None

    from core.license import get_license_manager

    license_manager = get_license_manager()
    if not license_manager.is_spwig_hosted():
        return None

    status = license_manager.get_account_status()
    if status in LOCKOUT_STATUSES:
        return ACCOUNT_CANCELLED
    if status in READ_ONLY_STATUSES and is_write(path, method):
        return ACCOUNT_SUSPENDED
    return None


def api_denial_body(restriction):
    """The JSON body an API answers with (403) for ``restriction``."""
    if restriction == ACCOUNT_CANCELLED:
        message = _(
            "Your subscription has been cancelled. "
            "Please visit your account page to restore access."
        )
    else:
        message = _("Your account is currently suspended. Write operations are not permitted.")
    return {"success": False, "error": restriction, "message": str(message)}
