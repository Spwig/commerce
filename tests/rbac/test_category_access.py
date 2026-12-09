"""
Unit tests for the method-aware category gates.

``requires_category_access`` (Django views) and ``category_access_permission`` (REST
views) share one rule: reading needs "view" on the category, every other HTTP
method needs "full", and access to any one of the listed categories is enough.
``staff_has_category`` answers the same question for code that widens a customer
endpoint for staff.
"""

import json

import pytest
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from rest_framework.permissions import SAFE_METHODS
from rest_framework.views import APIView

from staff_roles.decorators import requires_category_access
from staff_roles.permissions import category_access_permission, staff_has_category
from staff_roles.services import invalidate_user_cache
from tests.factories import UserFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integrity]

READS = ["GET", "HEAD", "OPTIONS"]
WRITES = ["POST", "PUT", "PATCH", "DELETE"]


@requires_category_access("orders")
def orders_view(request):
    return HttpResponse("reached")


@requires_category_access("media", "catalog")
def shared_view(request):
    return HttpResponse("reached")


def _request(rf, method, user, **extra):
    request = rf.generic(method, "/", **extra)
    request.user = user
    return request


def _allowed(rf, view, method, user):
    """Whether ``view`` lets ``user`` through, for a plain browser request."""
    try:
        return view(_request(rf, method, user)).content == b"reached"
    except PermissionDenied:
        return False


def _rest_allowed(rf, permission, method, user):
    return permission().has_permission(_request(rf, method, user), APIView())


# role categories -> (may read, may write) on a view gated on "orders"
ORDERS_MATRIX = [
    ({"orders": "full"}, True, True),
    ({"orders": "view"}, True, False),
    ({"orders": "none"}, False, False),
    ({"content": "full"}, False, False),
    ({}, False, False),
]


@pytest.mark.parametrize(("categories", "may_read", "may_write"), ORDERS_MATRIX, ids=str)
def test_reading_needs_view_and_writing_needs_full(
    rf, staff_with_role, categories, may_read, may_write
):
    user = staff_with_role("matrix", categories)
    rest_gate = category_access_permission("orders")

    for methods, expected in ((READS, may_read), (WRITES, may_write)):
        for method in methods:
            assert _allowed(rf, orders_view, method, user) is expected, method
            assert _rest_allowed(rf, rest_gate, method, user) is expected, method


def test_access_to_any_one_listed_category_is_enough(rf, staff_with_role):
    user = staff_with_role("catalogue", {"catalog": "full"})

    assert _allowed(rf, shared_view, "POST", user)
    assert _rest_allowed(rf, category_access_permission("media", "catalog"), "POST", user)


def test_levels_are_not_combined_across_categories(rf, staff_with_role):
    """View on one listed area and full on an unlisted one is still not a write."""
    user = staff_with_role("mixed", {"media": "view", "catalog": "view", "orders": "full"})

    assert _allowed(rf, shared_view, "GET", user)
    assert not _allowed(rf, shared_view, "POST", user)
    assert not _rest_allowed(rf, category_access_permission("media", "catalog"), "POST", user)


def test_naming_no_category_locks_every_staff_role_out(rf, staff_with_role):
    user = staff_with_role("manager", {"orders": "full"})

    assert not _allowed(rf, requires_category_access()(orders_view), "GET", user)
    assert not _rest_allowed(rf, category_access_permission(), "GET", user)


def test_owner_passes_without_any_role(rf, owner):
    for method in READS + WRITES:
        assert _allowed(rf, orders_view, method, owner)
        assert _rest_allowed(rf, category_access_permission("orders"), method, owner)


@pytest.mark.parametrize(
    "headers",
    [
        {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"},
        {"HTTP_ACCEPT": "application/json"},
        {"data": "{}", "content_type": "application/json"},
    ],
    ids=["xhr", "accepts-json", "sends-json"],
)
def test_script_callers_get_a_json_403_instead_of_a_page(rf, content_staff, headers):
    response = orders_view(_request(rf, "POST", content_staff, **headers))

    assert response.status_code == 403
    assert json.loads(response.content) == {"error": "forbidden"}


def test_browser_callers_get_permission_denied(rf, content_staff):
    with pytest.raises(PermissionDenied):
        orders_view(_request(rf, "POST", content_staff, HTTP_ACCEPT="text/html"))


def test_gate_is_recorded_on_the_view_for_the_coverage_checks():
    assert shared_view.spwig_permission_gate == ("category_access", ("media", "catalog"))
    assert shared_view.__name__ == "shared_view"


def test_rest_permission_agrees_with_drf_on_what_a_read_is():
    assert set(SAFE_METHODS) == set(READS)


# ---------------------------------------------------------------------------
# staff_has_category: is_staff is necessary, but never sufficient
# ---------------------------------------------------------------------------


def test_staff_has_category_follows_level_and_category(staff_with_role):
    user = staff_with_role("viewer", {"marketing": "view"})

    assert staff_has_category(user, "marketing")
    assert staff_has_category(user, "orders", "marketing")
    assert not staff_has_category(user, "marketing", level="full")
    assert not staff_has_category(user, "orders")


def test_role_without_staff_status_or_on_an_inactive_account_grants_nothing(staff_with_role):
    """A customer account that still carries an old staff role stays a customer."""
    former_staff = staff_with_role("former", {"marketing": "full"})
    former_staff.is_staff = False
    assert not staff_has_category(former_staff, "marketing")

    suspended = staff_with_role("suspended", {"marketing": "full"})
    suspended.is_active = False
    assert not staff_has_category(suspended, "marketing")


def test_customers_and_visitors_have_no_category():
    customer = UserFactory()
    invalidate_user_cache(customer)

    assert not staff_has_category(customer, "marketing")
    assert not staff_has_category(AnonymousUser(), "marketing")
    assert not staff_has_category(None, "marketing")
