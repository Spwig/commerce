"""A Spwig-hosted store's subscription status binds its staff on every route.

The status used to apply only under the admin, ``/api/admin/`` and ``/api/pos/``,
so a suspended store could still publish pages and use the menu, media and form
APIs, and a cancelled store's app token could create webhook endpoints. These
tests walk the URL resolver rather than listing prefixes: every route the store
serves is refused to restricted staff, except the ways in and out, which are
named here one by one.
"""

import json
import re
import uuid
from re import _constants as sre
from re import _parser as sre_parse

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import URLResolver, get_resolver
from django.urls.resolvers import LocalePrefixPattern, RegexPattern, RoutePattern

from admin_api.models import MobileAuthToken
from core.hosted_account_status import (
    ACCOUNT_CANCELLED,
    ACCOUNT_SUSPENDED,
    WRITES_ON_READ,
    account_status_restriction,
)
from core.models import APIToken
from page_builder.models import Page
from webhooks.models import WebhookEndpoint

pytestmark = pytest.mark.django_db

_CONVERTER_SAMPLES = {
    "int": "1",
    "slug": "sample",
    "str": "sample",
    "uuid": "00000000-0000-0000-0000-000000000001",
    "path": "sample/file",
}
_ROUTE_PARAM = re.compile(r"<(?:(?P<converter>\w+):)?(?P<name>\w+)>")

# The ways in and out of the store, by URL name (by path where a route has no
# name): signing in and out, token refresh, 2FA, password change and reset,
# single sign-on, unlocking the till, switching language, the licence agreement,
# and a staff member's own account pages (/accounts/: email addresses, social
# connections, 2FA set-up).
# Nothing that changes store data may appear here.
WAYS_IN_AND_OUT = {
    # Admin
    "admin:login",
    "admin:logout",
    "admin:jsi18n",
    "admin:password_change",
    "admin:password_change_done",
    "admin:mfa_verify",
    "sso_redirect",
    # Enterprise single sign-on
    "oidc_authentication_init",
    "oidc_authentication_callback",
    "oidc_logout",
    "oidc_discover",
    # Own account (allauth): sign-in and out, password, email, 2FA, social sign-in
    "account_login",
    "account_logout",
    "account_inactive",
    "account_signup",
    "account_reauthenticate",
    # Signing in, or confirming it is you, with a code sent by email (allauth 65)
    "account_confirm_login_code",
    "account_request_reauthentication_code",
    "account_confirm_reauthentication_code",
    "account_email",
    "account_email_verification_sent",
    "account_change_password",
    "account_set_password",
    "account_reset_password",
    "account_reset_password_done",
    "account_reset_password_from_key",
    "account_reset_password_from_key_done",
    "account_confirm_email",
    "mfa_index",
    "mfa_authenticate",
    "mfa_reauthenticate",
    "mfa_activate_totp",
    "mfa_deactivate_totp",
    "mfa_view_recovery_codes",
    "mfa_generate_recovery_codes",
    "mfa_download_recovery_codes",
    "socialaccount_login_cancelled",
    "socialaccount_login_error",
    "socialaccount_signup",
    "socialaccount_connections",
    "/accounts/social/login/cancelled/",
    "/accounts/social/login/error/",
    "/accounts/social/signup/",
    "/accounts/social/connections/",
    "google_login",
    "google_callback",
    "google_login_by_token",
    "apple_login",
    "apple_callback",
    "apple_finish_callback",
    "microsoft_login",
    "microsoft_callback",
    # Merchant app
    "admin_api:staff_login",
    "admin_api:verify_2fa",
    "admin_api:refresh_token",
    "admin_api:staff_logout",
    "admin_api:staff_password_reset_request",
    "admin_api:staff_password_reset_confirm",
    "admin_api:sso_config",
    "admin_api:sso_mobile_authorize",
    "admin_api:sso_mobile_callback",
    "admin_api:sso_mobile_token",
    # Storefront account API
    "accounts_api:login",
    "accounts_api:login_2fa",
    "accounts_api:logout",
    # Till
    "pos_api:pos_login",
    "pos_api:pos_refresh",
    "pos_api:pos_logout",
    "pos_api:terminal_unlock",
    "pos_api:terminal_unlock_card",
    "pos_api:webauthn_authenticate_begin",
    "pos_api:webauthn_authenticate_complete",
    # Language switching
    "set_language",
    # The licence agreement, which staff must accept after an upgrade
    "license_accept",
    "license_view",
    "third_party_notices",
}


def _sample(pattern):
    """A concrete path piece for ``pattern``, or None when it can't be filled in."""
    if isinstance(pattern, LocalePrefixPattern):
        return "en/"
    if isinstance(pattern, RoutePattern):
        return _ROUTE_PARAM.sub(
            lambda m: _CONVERTER_SAMPLES.get(m.group("converter") or "str", "sample"),
            str(pattern),
        )
    if isinstance(pattern, RegexPattern):
        # re_path routes: a string built from the regex itself, checked against it.
        candidate = _example(sre_parse.parse(str(pattern)))
        if pattern.regex.search(candidate):
            return candidate
    return None


def _example(items):
    """A string a parsed regex matches: first alternatives, fewest repeats."""
    out = []
    for op, arg in items:
        if op is sre.LITERAL:
            out.append(chr(arg))
        elif op is sre.ANY:
            out.append("a")
        elif op is sre.IN:
            out.append(_example_char(arg))
        elif op in (sre.MAX_REPEAT, sre.MIN_REPEAT, sre.POSSESSIVE_REPEAT):
            low, _high, inner = arg
            out.append(_example(inner) * low)
        elif op is sre.SUBPATTERN:
            out.append(_example(arg[-1]))
        elif op is sre.BRANCH:
            out.append(_example(arg[1][0]))
        elif op in (sre.AT, sre.ASSERT, sre.ASSERT_NOT):
            continue
        else:
            out.append("a")
    return "".join(out)


def _example_char(items):
    """One character a regex character class accepts."""
    if items and items[0][0] is sre.NEGATE:
        excluded = {chr(arg) for op, arg in items[1:] if op is sre.LITERAL}
        return next(c for c in "a1-_" if c not in excluded)
    op, arg = items[0]
    if op is sre.LITERAL:
        return chr(arg)
    if op is sre.RANGE:
        return chr(arg[0])
    if op is sre.CATEGORY:
        return "1" if arg is sre.CATEGORY_DIGIT else "a"
    return "a"


def _routes(patterns=None, prefix="/", namespace="", unfilled=None):
    """Every route the store serves, as (concrete path, namespaced URL name).

    A pattern that can't be turned into a path is added to ``unfilled``.
    """
    if patterns is None:
        patterns = get_resolver().url_patterns
    for entry in patterns:
        piece = _sample(entry.pattern)
        if piece is None:
            if unfilled is not None:
                unfilled.append(prefix + str(entry.pattern))
            continue
        if isinstance(entry, URLResolver):
            inner = f"{namespace}{entry.namespace}:" if entry.namespace else namespace
            yield from _routes(entry.url_patterns, prefix + piece, inner, unfilled)
        else:
            name = f"{namespace}{entry.name}" if entry.name else None
            yield prefix + piece, name


def _not_ways_in_or_out(routes):
    return sorted((name, path) for path, name in routes if (name or path) not in WAYS_IN_AND_OUT)


def _restricted_routes(staff, method):
    """Routes split into (refused, allowed) for ``staff`` making a ``method`` request."""
    refused, allowed = [], []
    for path, name in _routes():
        target = refused if account_status_restriction(staff, path, method) else allowed
        target.append((path, name))
    return refused, allowed


@pytest.fixture
def staff_member(db):
    return get_user_model().objects.create_user(
        "route-walk-staff", "route-walk@staff.test.invalid", "route-walk-pass-1", is_staff=True
    )


@pytest.fixture
def customer(db):
    return get_user_model().objects.create_user(
        "route-walk-customer", "route-walk@customer.test.invalid", "route-walk-pass-1"
    )


def test_the_route_walk_covers_the_store(staff_member):
    unfilled = []
    paths = dict(_routes(unfilled=unfilled))

    # Every route is walked, re_path ones included.
    assert unfilled == []
    assert "/pos/display/" in paths  # pos_app's re_path(r"^display/.*$")
    # Sanity: the walk reaches the admin, the storefront and every staff API.
    for prefix in (
        "/en/admin/",
        "/api/admin/",
        "/api/pos/",
        "/api/page-builder/",
        "/api/webhooks/",
        "/api/sync/",
    ):
        assert any(path.startswith(prefix) for path in paths), prefix
    assert len(paths) > 500


@pytest.mark.parametrize("method", ["POST", "PUT", "PROPFIND", "LOCK"])
@pytest.mark.parametrize("status", ["suspended", "read_only"])
def test_a_suspended_or_read_only_store_refuses_staff_writes_on_every_route(
    hosted_account, staff_member, status, method
):
    # Every method but GET, HEAD, OPTIONS and TRACE is a write, including ones a
    # client makes up: a view that doesn't restrict its methods would run them.
    hosted_account(status)

    refused, allowed = _restricted_routes(staff_member, method)

    assert all(
        account_status_restriction(staff_member, path, method) == ACCOUNT_SUSPENDED
        for path, _name in refused
    )
    assert _not_ways_in_or_out(allowed) == []


@pytest.mark.parametrize("status", ["suspended", "read_only"])
def test_a_suspended_or_read_only_store_refuses_the_pages_that_write_on_a_get(
    hosted_account, staff_member, status
):
    hosted_account(status)
    paths = {name: path for path, name in _routes() if name in WRITES_ON_READ}

    assert set(paths) == WRITES_ON_READ
    for name, path in paths.items():
        assert account_status_restriction(staff_member, path, "GET") == ACCOUNT_SUSPENDED, name


def test_a_cancelled_store_refuses_staff_everything_on_every_route(hosted_account, staff_member):
    hosted_account("cancelled")

    refused, allowed = _restricted_routes(staff_member, "GET")

    assert all(
        account_status_restriction(staff_member, path, "GET") == ACCOUNT_CANCELLED
        for path, _name in refused
    )
    assert _not_ways_in_or_out(allowed) == []


# Pages that write on a GET but only to caches, the session or their own sign-in;
# a restricted store still opens them (see WRITES_ON_READ in the gate).
READ_DESPITE_A_WRITE = {
    "core_api:badge-counts",
    "admin:core_licensestatus_changelist",
    "design:theme_token_diff",
    "admin:management_storage_oauth_callback",
    "community_redirect",
    "sso_redirect",
    "page_builder_admin:page_preview",
    "maintenance_preview",
    "translations:translation_jobs",
}


@pytest.mark.parametrize("status", ["suspended", "read_only"])
def test_pages_that_only_touch_caches_sessions_or_their_sign_in_stay_open(
    hosted_account, staff_member, status
):
    hosted_account(status)
    paths = {name: path for path, name in _routes() if name in READ_DESPITE_A_WRITE}

    assert set(paths) == READ_DESPITE_A_WRITE
    assert not READ_DESPITE_A_WRITE & WRITES_ON_READ
    for name, path in paths.items():
        assert account_status_restriction(staff_member, path, "GET") is None, name


@pytest.mark.parametrize("method", ["GET", "HEAD", "OPTIONS", "TRACE"])
def test_a_suspended_store_lets_staff_read_every_route(hosted_account, staff_member, method):
    hosted_account("suspended")

    refused, _allowed = _restricted_routes(staff_member, method)

    # Only the pages that write on a GET (see WRITES_ON_READ) are refused.
    assert {name for _path, name in refused} <= WRITES_ON_READ


@pytest.mark.parametrize("status", ["suspended", "read_only", "cancelled"])
def test_customers_and_visitors_are_never_restricted(hosted_account, customer, status):
    from django.contrib.auth.models import AnonymousUser

    hosted_account(status)

    for path, _name in _routes():
        assert account_status_restriction(customer, path, "POST") is None, path
        assert account_status_restriction(AnonymousUser(), path, "POST") is None, path


def test_the_ways_in_and_out_named_here_all_exist():
    names = {name or path for path, name in _routes()}

    assert WAYS_IN_AND_OUT - names == set()


# --- Through the real stack: the routes the review found open ------------------------


def test_a_suspended_store_refuses_to_publish_a_page(hosted_account, signed_in, owner):
    hosted_account("suspended")
    page = Page.objects.create(title="Draft", slug="route-walk-draft", status="draft")

    response = signed_in(owner).post(f"/api/page-builder/page/{page.pk}/publish/")

    assert response.status_code == 403
    assert response.json()["error"] == ACCOUNT_SUSPENDED
    page.refresh_from_db()
    assert page.status == "draft"


def test_a_cancelled_store_refuses_the_merchant_app_a_webhook_endpoint(hosted_account, owner):
    hosted_account("cancelled")
    access, _refresh = MobileAuthToken.create_token_pair(owner, device_id="route-walk-device")
    app = Client(HTTP_AUTHORIZATION=f"Bearer {access.token}")

    response = app.post(
        "/api/webhooks/endpoints/",
        json.dumps({"name": "Hook", "url": "https://hooks.example.invalid/in"}),
        content_type="application/json",
    )

    assert response.status_code == 403
    assert response.json()["error"] == ACCOUNT_CANCELLED
    assert not WebhookEndpoint.objects.exists()


def _sync_client(owner):
    token = APIToken.objects.create(
        name="route walk sync",
        token=f"sync_{uuid.uuid4().hex}",
        token_type=APIToken.TOKEN_TYPE_SYNC,
        created_by=owner,
        is_active=True,
    )
    return Client(HTTP_AUTHORIZATION=f"SyncToken {token.token}")


def test_a_suspended_store_refuses_a_sync_import(hosted_account, owner):
    hosted_account("suspended")

    response = _sync_client(owner).post(
        "/api/sync/import/products/", "{}", content_type="application/json", secure=True
    )

    assert response.status_code == 403
    assert response.json()["error"] == ACCOUNT_SUSPENDED


def test_a_suspended_store_still_answers_a_sync_read(hosted_account, owner):
    hosted_account("suspended")

    response = _sync_client(owner).get("/api/sync/info/", secure=True)

    assert response.status_code == 200


def test_a_cancelled_store_refuses_even_a_sync_read(hosted_account, owner):
    hosted_account("cancelled")

    response = _sync_client(owner).get("/api/sync/info/", secure=True)

    assert response.status_code == 403
    assert response.json()["error"] == ACCOUNT_CANCELLED


def test_a_cancelled_store_keeps_its_storefront_open_to_visitors(hosted_account):
    hosted_account("cancelled")

    assert Client().get("/en/").status_code != 403


def test_a_suspended_store_refuses_a_page_that_creates_a_form_on_a_get(
    hosted_account, signed_in, owner
):
    from form_builder.models import Form

    hosted_account("suspended")

    response = signed_in(owner).get("/en/admin/form_builder/forms/create/")

    assert response.status_code == 302
    assert not Form.objects.exists()


def test_a_suspended_store_refuses_a_made_up_write_method_on_the_merchant_api(
    hosted_account, signed_in, owner
):
    hosted_account("suspended")

    response = signed_in(owner).generic("PROPFIND", "/api/admin/brands/")

    assert response.status_code == 403
    assert response.json()["error"] == ACCOUNT_SUSPENDED


@pytest.mark.parametrize(
    "status,expected", [("suspended", ACCOUNT_SUSPENDED), ("cancelled", ACCOUNT_CANCELLED)]
)
def test_a_superuser_without_the_staff_flag_is_restricted_too(hosted_account, status, expected):
    # has_category_access lets any superuser through, staff flag or not.
    superuser = get_user_model().objects.create_superuser(
        "route-walk-superuser", "route-walk-su@staff.test.invalid", "route-walk-pass-1"
    )
    superuser.is_staff = False
    superuser.save(update_fields=["is_staff"])
    hosted_account(status)

    assert account_status_restriction(superuser, "/api/admin/brands/create/", "POST") == expected
    assert (
        account_status_restriction(superuser, "/api/page-builder/page/1/publish/", "POST")
        == expected
    )


@pytest.mark.parametrize(
    "path,open_",
    [
        ("/en/admin/auth/user/mfa/verify/", True),
        ("/en/admin/catalog/product/mfa/verify/", False),
        ("/en/admin/auth/user/mfa/verify/extra/", False),
        ("/account/2fa/", False),
    ],
)
def test_only_the_admin_2fa_page_itself_is_exempt(hosted_account, staff_member, path, open_):
    hosted_account("suspended")

    restriction = account_status_restriction(staff_member, path, "POST")

    assert (restriction is None) is open_


def test_a_suspended_store_doesnt_enrol_staff_in_loyalty_on_opening_the_dashboard(
    hosted_account, signed_in, owner
):
    from loyalty.models import LoyaltyMember

    hosted_account("suspended")

    response = signed_in(owner).get("/en/admin/loyalty/account/")

    assert response.status_code == 302
    assert not LoyaltyMember.objects.filter(customer=owner).exists()
