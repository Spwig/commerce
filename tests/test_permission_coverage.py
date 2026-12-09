"""Unit tests for the permission-coverage guard (scripts/permission_coverage.py).

Pure-logic tests over source strings — no Django needed. They pin the contract:
a staff view with no capability gate is flagged; any recognised gate clears it.
"""

import importlib.util
from pathlib import Path

import pytest

_PC_PATH = Path(__file__).resolve().parent.parent / "scripts" / "permission_coverage.py"
if not _PC_PATH.exists():
    pytest.skip("this copy of the repository has no scripts/ folder", allow_module_level=True)
_spec = importlib.util.spec_from_file_location("permission_coverage", _PC_PATH)
pc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pc)


def _flagged(src):
    return pc.find_ungated_in_source(src, "app/views.py")


def test_bare_staff_member_required_is_flagged():
    src = (
        "@staff_member_required\n"
        "def filter_things(request):\n"
        "    return render(request, 't.html')\n"
    )
    assert _flagged(src) == ["app/views.py::filter_things"]


def test_requires_category_clears_it():
    src = (
        "@staff_member_required\n"
        "@requires_category('catalog', 'view', ajax=True)\n"
        "def filter_things(request):\n"
        "    return render(request, 't.html')\n"
    )
    assert _flagged(src) == []


def test_requires_permission_clears_it():
    src = (
        "@staff_member_required\n"
        "@requires_permission('catalog.view_brand')\n"
        "def filter_things(request):\n"
        "    return x\n"
    )
    assert _flagged(src) == []


def test_any_staff_marker_clears_it():
    src = "@staff_member_required\n@any_staff\ndef staff_home(request):\n    return x\n"
    assert _flagged(src) == []


def test_inline_has_perm_clears_it():
    src = (
        "@staff_member_required\n"
        "def filter_things(request):\n"
        "    if not request.user.has_perm('catalog.view_brand'):\n"
        "        return JsonResponse({'error': 'forbidden'}, status=403)\n"
        "    return x\n"
    )
    assert _flagged(src) == []


def test_inline_has_category_access_clears_it():
    src = (
        "@staff_member_required\n"
        "def dashboard(request):\n"
        "    if not has_category_access(request.user, 'analytics'):\n"
        "        raise PermissionDenied\n"
        "    return x\n"
    )
    assert _flagged(src) == []


def test_view_without_staff_decorator_is_ignored():
    src = "@login_required\ndef public_thing(request):\n    return x\n"
    assert _flagged(src) == []


def test_permission_required_decorator_clears_it():
    src = (
        "@staff_member_required\n"
        "@permission_required('vouchers.add_vouchercode')\n"
        "def import_codes(request):\n"
        "    return x\n"
    )
    assert _flagged(src) == []


def test_only_ungated_functions_are_reported_in_a_mixed_module():
    src = (
        "@staff_member_required\n"
        "def ungated(request):\n"
        "    return x\n"
        "\n"
        "@staff_member_required\n"
        "@requires_category('orders', 'full')\n"
        "def gated(request):\n"
        "    return x\n"
    )
    assert _flagged(src) == ["app/views.py::ungated"]


# --- class-based staff views -------------------------------------------------


def _class_view(*decorators):
    lines = "".join(f"@method_decorator({d}, name='dispatch')\n" for d in decorators)
    return lines + "class ThingWizardView(View):\n    def post(self, request):\n        return x\n"


def test_class_view_with_only_staff_member_required_is_flagged():
    assert _flagged(_class_view("staff_member_required")) == ["app/views.py::ThingWizardView"]


def test_class_view_with_staff_member_required_in_a_decorator_list_is_flagged():
    src = _class_view("[staff_member_required, allow_iframe_sameorigin]")
    assert _flagged(src) == ["app/views.py::ThingWizardView"]


def test_gate_decorator_clears_a_class_view():
    for gate in (
        "requires_category('orders', 'full')",
        "requires_category_access('orders')",
        "requires_permission('orders.change_order')",
        "any_staff",
    ):
        assert _flagged(_class_view("staff_member_required", gate)) == [], gate


def test_class_view_without_staff_decorator_is_ignored():
    assert _flagged(_class_view("login_required")) == []


# --- custom pages registered in ModelAdmin.get_urls() ------------------------


def _model_admin(registration, page="        return x\n", page_decorator=""):
    return (
        "class ThingAdmin(GatedAdminViewMixin, admin.ModelAdmin):\n"
        "    def get_urls(self):\n"
        f"        return [path('run/', {registration}, name='run')] + super().get_urls()\n"
        "\n"
        f"{page_decorator}"
        "    def run_page(self, request):\n"
        f"{page}"
    )


def test_admin_page_registered_with_bare_admin_view_is_flagged():
    src = _model_admin("self.admin_site.admin_view(self.run_page)")
    assert _flagged(src) == ["app/views.py::ThingAdmin.run_page"]


def test_admin_page_registered_with_gated_view_is_cleared():
    assert _flagged(_model_admin("self.gated_view(self.run_page, 'change')")) == []


def test_admin_page_with_a_gate_wrapped_inline_is_cleared():
    src = _model_admin("self.admin_site.admin_view(requires_category('system')(self.run_page))")
    assert _flagged(src) == []


def test_admin_page_with_a_gate_decorator_is_cleared():
    src = _model_admin(
        "self.admin_site.admin_view(self.run_page)", page_decorator="    @any_staff\n"
    )
    assert _flagged(src) == []


def test_admin_page_that_checks_the_permission_itself_is_cleared():
    src = _model_admin(
        "self.admin_site.admin_view(self.run_page)",
        page=(
            "        if not self.has_change_permission(request):\n"
            "            raise PermissionDenied\n"
            "        return x\n"
        ),
    )
    assert _flagged(src) == []


def test_requires_category_access_clears_a_function_view():
    src = (
        "@staff_member_required\n"
        "@requires_category_access('catalog')\n"
        "def wizard_step(request):\n"
        "    return x\n"
    )
    assert _flagged(src) == []


def test_ratchet_baseline_stays_empty():
    """The backlog is cleared: a new ungated view gets a gate, not a baseline line."""
    assert pc.load_baseline() == set()
