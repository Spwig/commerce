"""
Unit tests for ``GatedAdminViewMixin.gated_view`` (staff_roles/admin_gates.py).

``admin_site.admin_view()`` proves "is a staff user"; ``gated_view`` adds "and
holds this model's permission". The views under test only record that they ran,
so "refused" means the view body was never entered.
"""

import json

import pytest
from django.contrib import admin
from django.contrib.auth.models import AnonymousUser, Group, Permission
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse

from staff_roles.admin_gates import GatedAdminViewMixin

pytestmark = [pytest.mark.django_db, pytest.mark.integrity]


class LockedGroupAdmin(GatedAdminViewMixin, admin.ModelAdmin):
    """Like the log and history admins: nobody may edit rows through the form."""

    def __init__(self):
        super().__init__(Group, admin.site)
        self.calls = []

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def custom_page(self, request, *args, **kwargs):
        """Custom page docstring."""
        self.calls.append((args, kwargs))
        return HttpResponse("reached")


@pytest.fixture
def model_admin():
    return LockedGroupAdmin()


@pytest.fixture
def staff(django_user_model):
    """Factory: a staff user holding exactly these Django permissions."""

    def _make(*codenames):
        user = django_user_model.objects.create_user(
            "gated-" + ("-".join(codenames) or "nothing"), is_staff=True
        )
        user.user_permissions.set(
            Permission.objects.filter(content_type__app_label="auth", codename__in=codenames)
        )
        assert user.user_permissions.count() == len(codenames)
        return user

    return _make


def _request(rf, user, *, xhr=False):
    request = rf.get("/", **({"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"} if xhr else {}))
    request.user = user
    return request


def test_xhr_caller_without_the_permission_gets_a_json_403(rf, model_admin, staff):
    view = model_admin.gated_view(model_admin.custom_page, "change")

    response = view(_request(rf, staff(), xhr=True))

    assert response.status_code == 403
    assert json.loads(response.content) == {"success": False, "error": "forbidden"}
    assert model_admin.calls == []


def test_page_caller_without_the_permission_gets_permission_denied(rf, model_admin, staff):
    view = model_admin.gated_view(model_admin.custom_page, "change")

    with pytest.raises(PermissionDenied):
        view(_request(rf, staff()))

    assert model_admin.calls == []


@pytest.mark.parametrize("action", ["view", "add", "change", "delete"])
def test_each_action_needs_its_own_model_permission(rf, model_admin, staff, action):
    view = model_admin.gated_view(model_admin.custom_page, action)
    others = [f"{a}_group" for a in ("view", "add", "change", "delete") if a != action]

    with pytest.raises(PermissionDenied):
        view(_request(rf, staff(*others)))
    assert model_admin.calls == []

    response = view(_request(rf, staff(f"{action}_group")))
    assert response.content == b"reached"


def test_gate_defaults_to_the_view_permission(rf, model_admin, staff):
    view = model_admin.gated_view(model_admin.custom_page)

    assert view(_request(rf, staff("view_group"))).content == b"reached"
    with pytest.raises(PermissionDenied):
        view(_request(rf, staff("change_group")))


@pytest.mark.parametrize("action", ["add", "change"])
def test_superuser_passes_even_when_the_model_admin_refuses_everyone(
    rf, model_admin, admin_user, action
):
    """The gate asks the user, not has_<action>_permission(), so an admin that
    forbids editing rows by hand does not lock the owner out of its tools."""
    request = _request(rf, admin_user)
    assert getattr(model_admin, f"has_{action}_permission")(request) is False

    response = model_admin.gated_view(model_admin.custom_page, action)(request)

    assert response.content == b"reached"


def test_anonymous_and_customer_accounts_are_sent_to_the_login_page(
    rf, model_admin, django_user_model
):
    view = model_admin.gated_view(model_admin.custom_page, "view")
    customer = django_user_model.objects.create_user("gated-customer")
    # Holding the permission is not enough: admin_view still requires is_staff.
    customer.user_permissions.add(Permission.objects.get(codename="view_group"))

    for user in (AnonymousUser(), customer):
        response = view(_request(rf, user))
        assert response.status_code == 302
        assert "/login/" in response.url
    assert model_admin.calls == []


def test_gate_passes_url_arguments_through_and_keeps_the_view_identity(rf, model_admin, admin_user):
    view = model_admin.gated_view(model_admin.custom_page, "delete")

    view(_request(rf, admin_user), 7, token_id=9)

    assert model_admin.calls == [((7,), {"token_id": 9})]
    assert view.__name__ == "custom_page"
    assert view.spwig_permission_gate == ("permission", ("auth.delete_group",))
