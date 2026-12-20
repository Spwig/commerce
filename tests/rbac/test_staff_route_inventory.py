"""
Structural guard: every staff-facing route of the store proves a capability.

``scripts/permission_coverage.py`` reads source files. This module asks the running
URL configuration instead, so it also sees views registered through helpers, mixins
and wrappers, gates that a decorator order quietly dropped, and admin pages that
have no login check at all.

A route counts as staff-facing when it lives under ``/admin/`` or is wrapped in
``staff_member_required``. It must then carry a gate, which
``staff_roles.decorators`` and ``GatedAdminViewMixin`` record on the view as
``spwig_permission_gate``, or be listed below with the reason it has none. The gates
are not only looked up but tried, with a staff member who should be refused and
with a visitor who is not signed in.

If a test here fails for a route you added, gate the route. Adding it to one of the
lists is a security decision.
"""

import inspect
import re
import uuid

import pytest
from django.contrib import admin
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.models import Permission
from django.test import Client
from django.urls import URLPattern, URLResolver, get_resolver, resolve, reverse
from django.urls.converters import (
    IntConverter,
    PathConverter,
    SlugConverter,
    StringConverter,
    UUIDConverter,
)
from rest_framework.permissions import IsAdminUser
from rest_framework.views import APIView

from admin_api.permissions import IsStaffOrReadOnly, IsStaffUser, IsStaffWithWritePermission
from blog.models import BlogPost
from staff_roles.categories import PERMISSION_CATEGORIES
from staff_roles.permissions import IsStaffMember
from staff_roles.services import has_category_access

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work"),
]

XHR = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}

# ---------------------------------------------------------------------------
# The reviewed exceptions
# ---------------------------------------------------------------------------

# Marked @any_staff: the same for every staff member, or about the caller only.
OPEN_TO_ALL_STAFF = {
    # The landing page of the admin. It shows figures only to roles that may see them:
    # test_dashboard_access.py.
    "admin:management_shop_dashboard",
    # The caller's own profile, devices, PIN and theme.
    "admin:accounts_staff_profile",
    "admin:accounts_revoke_trusted_device",
    "admin:accounts_revoke_all_trusted_devices",
    "admin:accounts_revoke_mobile_session",
    "admin:accounts_update_name",
    "admin:accounts_update_pin",
    "admin_switch_theme",
    # Single sign-on hand-over of the signed-in staff member to the Spwig community
    # forum and other Spwig services (the Community link is in every staff header).
    "community_redirect",
    "sso_redirect",
    # Looking at media: every admin form has a media picker.
    "admin:media_library_gallery",
    "admin:media_library_api_search",
    # Language and currency lists, service health, static reference pages.
    "api_available_languages",
    "api_currencies_active",
    "api_translation_health",
    "api_translation_languages",
    "catalog_api:available-languages",
    "admin_style_guide",
    "maintenance_preview",
    # Old setup wizard URLs: redirects to the dashboard.
    "setup_wizard:start",
    "setup_wizard:step",
    "setup_wizard:complete",
}

# Check the permission themselves, in the body or in a decorator of their own.
CHECKED_IN_THE_VIEW = {
    # The model comes from the URL: test_translation_api_access.py.
    "api_generic_translation_status",
    "api_save_field_value",
    "api_save_generic_translations",
    "api_translate_generic_field",
    "seo_generator_api:batch_generate",
    # @_analytics_required
    "attribution:dashboard",
    "attribution:dashboard_data",
    "attribution:dashboard_export",
    # @user_passes_test(is_superuser)
    "translations:browse_providers",
    "translations:external_providers",
    "translations:install_provider",
    "translations:provider_wizard",
    "translations:update_provider",
    # staff_has_category()
    "admin:management_shop_dashboard_api",
    "admin:management_geography_cities",
    # has_perm() / has_<action>_permission()
    "admin:cart_shippingmethod_bulk_action",
    "admin:catalog_product_bulk_action",
    "admin:catalog_promotion_activate",
    "admin:catalog_promotion_deactivate",
    "admin:email_marketing_subscriber_import",
    "admin:loyalty_loyaltymember_adjust_points",
    "admin:orders_order_add_tracking",
    "admin:payout_providers_payoutprovideraccount_bulk_action",
    "admin:shipping_provideraccount_test_connection",
    "admin:staff_roles_staffrole_add_member",
    "admin:staff_roles_staffrole_clone",
    "admin:staff_roles_staffrole_remove_member",
    "admin:subscriptions_subscriptionplan_wizard",
    "blog_admin:filter_blog_posts",
    "blog_admin:filter_blog_subscribers",
    "catalog_admin:delete_product_variant",
    "catalog_admin:filter_brands",
    "catalog_admin:filter_collections",
}

# Under /admin/, but not staff pages.
NOT_STAFF_PAGES = {
    # Second sign-in step: the caller is not fully signed in yet.
    "admin:mfa_verify",
    # Called by providers and verified by signature; public liveness probe.
    "payment_providers:webhook",
    "shipping:provider_webhook",
    "shipping:webhook_health",
    # Customer loyalty pages that happen to share the prefix: own account only.
    "loyalty:customer_badges",
    "loyalty:customer_dashboard",
    "loyalty:customer_history",
    "loyalty:customer_redeem",
    "loyalty:customer_redemption_detail",
    "loyalty:customer_rewards",
    "loyalty:customer_tiers",
}

# Django's own ModelAdmin views check the model permission themselves.
# ModelAdmin.get_urls() marks them with ``model_admin``, which a custom page lacks.
# "view" is the RedirectView behind the legacy "<pk>/" URL.
DJANGO_ADMIN_VIEWS = {
    "changelist_view",
    "add_view",
    "change_view",
    "delete_view",
    "history_view",
    "view",
}

# ---------------------------------------------------------------------------
# Walking the URL configuration
# ---------------------------------------------------------------------------

ADMIN_ROUTE = re.compile(r"(^|/)admin/")

# Syntactically valid values that match no object.
DUMMY_URL_ARGS = {
    IntConverter: 0,
    UUIDConverter: uuid.UUID(int=0),
    StringConverter: "none",
    SlugConverter: "none",
    PathConverter: "0",
}


def _walk(patterns, route="", namespaces=(), converters=None):
    """Yield (name, route, callback, converters) for every routed view."""
    for entry in patterns:
        here = {**(converters or {}), **entry.pattern.converters}
        if isinstance(entry, URLResolver):
            nested = (*namespaces, entry.namespace) if entry.namespace else namespaces
            yield from _walk(entry.url_patterns, route + str(entry.pattern), nested, here)
        elif isinstance(entry, URLPattern):
            name = ":".join((*namespaces, entry.name or ""))
            yield name, route + str(entry.pattern), entry.callback, here


def _layers(function):
    """``function`` and everything it wraps, outermost first."""
    layers = []
    while function is not None and all(function is not layer for layer in layers):
        layers.append(function)
        function = getattr(function, "__wrapped__", None)
    return layers


def _closure(function):
    """The variables ``function`` closes over, by name. Empty for other callables."""
    if not inspect.isfunction(function):
        return {}
    cells = (cell.cell_contents for cell in function.__closure__ or ())
    return dict(zip(function.__code__.co_freevars, cells, strict=True))


def _requires_staff(callback):
    """Whether ``staff_member_required`` wraps the view, directly or on dispatch()."""
    for layer in _layers(callback):
        test = _closure(layer).get("test_func")
        if getattr(test, "__module__", None) == staff_member_required.__module__:
            return True
    view_class = getattr(callback, "view_class", None)
    if view_class is None:
        return False
    return any(
        staff_member_required is decorator
        for layer in _layers(view_class.dispatch)
        for decorator in _as_list(_closure(layer).get("decorators"))
    )


def _as_list(value):
    return list(value) if isinstance(value, (list, tuple)) else [value]


def _rest_view_class(callback):
    view_class = getattr(callback, "cls", None) or getattr(callback, "view_class", None)
    if isinstance(view_class, type) and issubclass(view_class, APIView):
        return view_class
    return None


def _staff_routes():
    """Every staff-facing route, without REST views and Django's own views."""
    for name, route, callback, converters in _walk(get_resolver().url_patterns):
        if _rest_view_class(callback):
            continue  # permission_classes instead of decorators: see below
        if hasattr(callback, "model_admin") and callback.__name__ in DJANGO_ADMIN_VIEWS:
            continue
        if not (ADMIN_ROUTE.search(route) or _requires_staff(callback)):
            continue
        view = getattr(callback, "view_class", None) or _layers(callback)[-1]
        if view.__module__.startswith("django."):
            # The admin site's own pages, and bare RedirectView / TemplateView
            # routes, which hold no store data.
            continue
        yield name or route, callback, converters


def _gate(callback):
    return getattr(callback, "spwig_permission_gate", None)


def _url_for(name, callback, converters):
    url = reverse(name, kwargs={arg: DUMMY_URL_ARGS[type(c)] for arg, c in converters.items()})
    assert _gate(resolve(url).func) == _gate(callback), f"{url} is shadowed by another route"
    return url


def _passes_gate(user, gate):
    """What ``gate`` should decide for ``user``, at the weakest level it accepts."""
    match gate:
        case ("category", category, level):
            return has_category_access(user, category, level)
        case ("category_access", categories):
            return any(has_category_access(user, category, "view") for category in categories)
        case ("permission", permissions):
            return all(user.has_perm(permission) for permission in permissions)
    raise AssertionError(f"unknown gate: {gate!r}")


# ---------------------------------------------------------------------------
# Every route has a gate, and the gates mean something
# ---------------------------------------------------------------------------


def test_every_staff_route_carries_a_permission_gate():
    ungated = {name for name, callback, _ in _staff_routes() if _gate(callback) is None}

    assert ungated - CHECKED_IN_THE_VIEW - NOT_STAFF_PAGES == set(), (
        "These staff routes have no capability gate. Use staff_roles/decorators.py, or "
        "gated_view() for a page registered in ModelAdmin.get_urls()."
    )


def test_reviewed_exceptions_are_not_stale():
    gated = {name for name, callback, _ in _staff_routes() if _gate(callback) is not None}

    assert gated & (CHECKED_IN_THE_VIEW | NOT_STAFF_PAGES) == set(), (
        "These routes are gated now; remove them from the list of exceptions."
    )


def test_only_reviewed_routes_are_open_to_every_staff_member():
    """``@any_staff`` counts as a gate above, so who uses it is pinned here."""
    open_to_all = {n for n, callback, _ in _staff_routes() if _gate(callback) == ("any_staff",)}

    assert open_to_all - OPEN_TO_ALL_STAFF == set()


def test_every_gate_names_a_real_category_or_permission():
    """A typo would not fail open, but would lock everybody but the owner out."""
    known_permissions = {
        f"{app_label}.{codename}"
        for app_label, codename in Permission.objects.values_list(
            "content_type__app_label", "codename"
        )
    }
    wrong = {}
    for name, callback, _converters in _staff_routes():
        match _gate(callback):
            case None | ("any_staff",):
                continue
            case ("category", category, level):
                ok = category in PERMISSION_CATEGORIES and level in ("view", "full")
            case ("category_access", categories):
                ok = bool(categories) and set(categories) <= set(PERMISSION_CATEGORIES)
            case ("permission", permissions):
                ok = bool(permissions) and set(permissions) <= known_permissions
            case _:
                ok = False
        if not ok:
            wrong[name] = _gate(callback)

    assert wrong == {}


def test_no_role_category_grants_the_owner_only_permissions():
    """The gates on database tools, backups and migrations mean "owner only"
    while no role category hands these permissions out."""
    granted = {
        permission
        for category in PERMISSION_CATEGORIES.values()
        for level in ("view", "full")
        for permission in category["permissions"][level]
    }

    assert {p for p in granted if p.startswith(("management.", "migration."))} == set()


# ---------------------------------------------------------------------------
# The gates are enforced
# ---------------------------------------------------------------------------


def test_staff_without_the_capability_are_refused_on_every_gated_route(signed_in, staff_with_role):
    """The gate runs before the view body, so made-up object ids are fine."""
    candidates = [
        staff_with_role("content-role", {"content": "full"}),
        staff_with_role("fields-role", {"custom_fields": "full"}),
    ]
    clients = {user: signed_in(user) for user in candidates}
    checked, reached = 0, {}

    for name, callback, converters in _staff_routes():
        gate = _gate(callback)
        if gate in (None, ("any_staff",)):
            continue
        outsider = next(user for user in candidates if not _passes_gate(user, gate))
        url = _url_for(name, callback, converters)
        statuses = (
            clients[outsider].get(url).status_code,
            clients[outsider].post(url, **XHR).status_code,
        )
        checked += 1
        # A method the view does not serve may be turned away before the gate.
        if 403 not in statuses or not set(statuses) <= {403, 405}:
            reached[name] = statuses

    assert reached == {}
    assert checked >= 600  # guards against the loop quietly finding nothing


def test_staff_without_the_capability_never_get_through_a_check_in_the_view(
    signed_in, staff_with_role
):
    """Some of these look the object up first, so a 404 is as good as a 403 here."""
    client = signed_in(staff_with_role("fields-role", {"custom_fields": "full"}))
    reached = {}

    for name, callback, converters in _staff_routes():
        if name not in CHECKED_IN_THE_VIEW:
            continue
        url = _url_for(name, callback, converters)
        statuses = (client.get(url, **XHR).status_code, client.post(url, **XHR).status_code)
        if any(200 <= status < 300 for status in statuses):
            reached[name] = statuses

    assert reached == {}


def test_anonymous_visitors_never_get_through_a_staff_route():
    """Not signed in at all: the admin middlewares let such a request pass and
    leave the login check to the view."""
    client = Client()
    checked, reached = 0, {}

    for name, callback, converters in _staff_routes():
        if name in NOT_STAFF_PAGES:
            continue
        url = _url_for(name, callback, converters)
        statuses = (client.get(url, **XHR).status_code, client.post(url, **XHR).status_code)
        checked += 1
        if any(200 <= status < 300 for status in statuses):
            reached[url] = statuses

    assert reached == {}
    assert checked >= 600  # guards against the loop quietly finding nothing


def test_no_list_or_form_of_a_model_admin_opens_for_a_role_without_permissions(
    signed_in, staff_with_role
):
    """Django checks the permission in its own views. An override that answers on its
    own, for example with only the rows for a filter, has to check it itself."""
    client = signed_in(staff_with_role("no-permissions", {}))
    client.raise_request_exception = False  # some lists fail on the unknown "ajax" parameter
    checked, opened = 0, {}

    for name, _route, callback, converters in _walk(get_resolver().url_patterns):
        if not hasattr(callback, "model_admin") or callback.__name__ not in DJANGO_ADMIN_VIEWS:
            continue
        if name.endswith(":"):
            continue  # the unnamed redirect from "<pk>/" to the form
        if converters and not callback.model_admin.model._meta.managed:
            continue  # no table, so there is no object to open
        url = reverse(name, kwargs={a: DUMMY_URL_ARGS[type(c)] for a, c in converters.items()})
        statuses = (
            client.get(url).status_code,
            client.get(url, {"ajax": "1"}, **XHR).status_code,
            client.post(url, **XHR).status_code,
        )
        checked += 1
        if any(200 <= status < 300 for status in statuses):
            opened[name] = statuses

    assert opened == {}
    assert checked >= 600  # guards against the loop quietly finding nothing


def test_adding_a_blog_post_needs_the_permission(signed_in, staff_with_role):
    """Opening the form already creates a draft."""
    url = reverse("admin:blog_blogpost_add")
    assert signed_in(staff_with_role("no-permissions", {})).get(url).status_code == 403
    assert not BlogPost.objects.exists()

    assert signed_in(staff_with_role("content-role", {"content": "full"})).get(url)
    assert BlogPost.objects.count() == 1


def test_no_model_admin_grants_anything_to_a_role_without_permissions(rf, staff_with_role):
    """Django's own admin views are only as good as the has_*_permission()
    overrides they call, and many ModelAdmins override them. Settings with a single
    row, for example, only allow adding it while there is none."""
    request = rf.get("/en/admin/")
    request.user = staff_with_role("no-permissions", {})

    granted = {
        (model._meta.label, action)
        for model, model_admin in admin.site._registry.items()
        for action in ("view", "add", "change", "delete")
        if getattr(model_admin, f"has_{action}_permission")(request)
    }

    assert granted == set()


# ---------------------------------------------------------------------------
# REST views
# ---------------------------------------------------------------------------

# Permission classes that prove "is a staff user" and nothing more. The POS API's own
# IsStaffUser is not one of them: it also asks for a role with POS access.
IS_STAFF_AND_NOTHING_MORE = (
    IsAdminUser,
    IsStaffMember,
    IsStaffUser,
    IsStaffOrReadOnly,
    IsStaffWithWritePermission,
)

# REST views that are meant for every staff member.
REST_OPEN_TO_ALL_STAFF = {
    # The in-app help and the API documentation hold no store data.
    "core.api.help_views.HelpCategoryViewSet",
    "core.api.help_views.HelpFeedbackViewSet",
    "core.api.help_views.HelpTopicViewSet",
    "drf_spectacular.views.SpectacularAPIView",
    "drf_spectacular.views.SpectacularRedocView",
    "drf_spectacular.views.SpectacularSwaggerView",
    # What the Merchant app needs to start: the caller's own name and email, the
    # store's name, currency and time zone, and the languages.
    "admin_api.views.settings.get_settings",
    "admin_api.views.settings.available_languages",
    # The caller's own profile and sessions.
    "admin_api.views.auth.staff_logout",
    "admin_api.views.auth.staff_profile",
    "admin_api.views.settings.active_sessions",
    "admin_api.views.settings.revoke_session",
    # The caller's own devices and which notifications each of them shows.
    "admin_api.views.settings.list_devices",
    "admin_api.views.settings.register_device",
    "admin_api.views.settings.unregister_device",
    "admin_api.views.settings.update_notifications",
    "admin_api.views.settings.update_push_token",
}
REST_CHECKED_IN_THE_VIEW = {
    # Needs change permission on the model that is written.
    "media_library.views.MediaFieldAutoSaveAPIView",
}


def _is_staff_only_rest_views():
    """Dotted names of the REST views that ask for ``is_staff`` and nothing more."""
    found, checked = set(), 0
    for _name, _route, callback, _converters in _walk(get_resolver().url_patterns):
        view_class = _rest_view_class(callback)
        if view_class is None:
            continue
        # A viewset route serves several actions and may choose permissions by
        # action; a plain APIView has none.
        for action in set((getattr(callback, "actions", None) or {"": None}).values()):
            view = view_class(**getattr(callback, "initkwargs", {}))
            view.action = action
            checked += 1
            if any(type(p) in IS_STAFF_AND_NOTHING_MORE for p in view.get_permissions()):
                found.add(f"{view_class.__module__}.{view_class.__name__}")
    assert checked >= 500  # guards against the loop quietly finding nothing
    return found


def test_no_rest_view_relies_on_is_staff_alone():
    """Use ``staff_roles.permissions.category_access_permission`` instead."""
    reviewed = REST_OPEN_TO_ALL_STAFF | REST_CHECKED_IN_THE_VIEW

    assert _is_staff_only_rest_views() - reviewed == set()


def test_reviewed_rest_exceptions_are_not_stale():
    reviewed = REST_OPEN_TO_ALL_STAFF | REST_CHECKED_IN_THE_VIEW
    # The API documentation is not routed when ENABLE_API_DOCS is off.
    reviewed = {name for name in reviewed if not name.startswith("drf_spectacular.")}

    assert reviewed - _is_staff_only_rest_views() == set()
