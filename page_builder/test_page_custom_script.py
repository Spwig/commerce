"""A page's custom script is the store owner's alone, and runs from a script file.

``layout_config["custom_js"]`` was printed into the page as an inline script with
the CSP nonce, and staff with the Content category could set it in the Pages
admin (or through a page template, a restored version or a store sync), so their
script ran for the owner too. Now every one of those paths keeps the stored
script for anyone but a superuser (an owner's existing script keeps working), and
the page loads the script from a same-origin file.
"""

from types import SimpleNamespace

import pytest
from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, RequestFactory

from page_builder.admin import PageAdmin
from page_builder.models import Page, PageTemplate
from staff_roles.models import StaffRole
from staff_roles.services import invalidate_user_cache

OWNER_SCRIPT = "document.title = 'owner';"
STAFF_SCRIPT = "alert('staff')"


@pytest.fixture
def content_staff(db):
    user = get_user_model().objects.create_user(
        "content-only", "content-only@staff.test.invalid", "x", is_staff=True
    )
    group = Group.objects.create(name="content-only")
    StaffRole.objects.create(
        group=group,
        display_name="Content only",
        can_access_admin=True,
        permission_categories={"content": "full"},
    )
    user.groups.add(group)
    invalidate_user_cache(user)
    return user


@pytest.fixture
def owner(db):
    return get_user_model().objects.create_superuser("page-owner", "page-owner@test.invalid", "x")


def _page(**fields):
    defaults = {"title": "About", "slug": "about-script", "status": "published"}
    return Page.objects.create(**{**defaults, **fields})


def _admin_save(user, page, layout_config):
    request = RequestFactory().post("/")
    request.user = user
    request.session = {}
    page.layout_config = layout_config
    PageAdmin(Page, AdminSite()).save_model(
        request, page, form=SimpleNamespace(changed_data=[]), change=True
    )
    page.refresh_from_db()
    return page.layout_config


@pytest.mark.django_db
def test_content_staff_cannot_add_change_or_remove_a_page_script(content_staff, owner):
    page = _page(layout_config={"columns": 2})

    assert _admin_save(content_staff, page, {"columns": 3, "custom_js": STAFF_SCRIPT}) == {
        "columns": 3
    }
    assert _admin_save(owner, page, {"columns": 3, "custom_js": OWNER_SCRIPT})["custom_js"] == (
        OWNER_SCRIPT
    )
    assert _admin_save(content_staff, page, {"custom_js": STAFF_SCRIPT}) == {
        "custom_js": OWNER_SCRIPT
    }
    assert _admin_save(content_staff, page, {}) == {"custom_js": OWNER_SCRIPT}


@pytest.mark.django_db
def test_a_page_template_brings_no_script_unless_the_owner_creates_the_page(content_staff, owner):
    template = PageTemplate.objects.create(
        name="Landing",
        page_type="custom",
        template_data={"layout_config": {"custom_js": STAFF_SCRIPT, "columns": 2}},
    )

    staff_page = template.create_page_from_template("From staff", user=content_staff)
    owner_page = template.create_page_from_template("From owner", user=owner)

    assert staff_page.layout_config == {"columns": 2}
    assert owner_page.layout_config["custom_js"] == STAFF_SCRIPT


@pytest.mark.django_db
def test_restoring_a_version_keeps_the_page_script_for_staff(content_staff):
    page = _page(layout_config={"custom_js": OWNER_SCRIPT})
    version = page.get_draft_version()
    version.create_snapshot()
    version.content_snapshot["page"]["layout_config"] = {"custom_js": STAFF_SCRIPT}
    version.save()

    version.restore_snapshot(user=content_staff)

    page.refresh_from_db()
    assert page.layout_config == {"custom_js": OWNER_SCRIPT}


@pytest.mark.django_db
def test_the_page_loads_its_script_from_a_file():
    page = _page(layout_config={"custom_js": OWNER_SCRIPT})

    url = page.custom_script_url
    response = Client().get(url)

    assert url.startswith(f"/api/page-builder/pages/{page.pk}/script.js?v=")
    assert response.status_code == 200
    assert response["Content-Type"].startswith("text/javascript")
    assert response.content.decode() == OWNER_SCRIPT


@pytest.mark.django_db
def test_page_template_has_no_inline_page_script():
    from pathlib import Path

    from django.conf import settings

    template = Path(settings.BASE_DIR, "page_builder/templates/page_builder/page.html").read_text()

    assert "custom_js|safe" not in template
    assert "{{ page_script_url }}" in template


@pytest.mark.django_db
def test_a_draft_or_members_only_page_script_is_not_served_to_visitors():
    draft = _page(slug="draft-script", status="draft", layout_config={"custom_js": "a()"})
    members = _page(slug="members-script", requires_auth=True, layout_config={"custom_js": "b()"})

    assert Client().get(f"/api/page-builder/pages/{draft.pk}/script.js").status_code == 404
    assert Client().get(f"/api/page-builder/pages/{members.pk}/script.js").status_code == 404
