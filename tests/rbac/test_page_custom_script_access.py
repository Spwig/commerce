"""A page's custom script: drafts are for content staff, copies keep it only for the owner."""

import pytest
from django.urls import reverse

from page_builder.models import Page

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work"),
]

SCRIPT = "window.owner_script = 1;"


@pytest.fixture
def draft(db):
    return Page.objects.create(
        title="Secret launch",
        page_type="custom",
        status="draft",
        layout_config={"custom_js": SCRIPT},
    )


def _get(client, page):
    return client.get(reverse("page_custom_script", args=[page.pk]))


def test_staff_without_content_access_cannot_read_a_drafts_script(
    signed_in, staff_with_role, draft
):
    response = _get(signed_in(staff_with_role("orders-only", {"orders": "full"})), draft)

    assert response.status_code == 404


def test_content_staff_can_read_a_drafts_script(signed_in, content_staff, draft):
    response = _get(signed_in(content_staff), draft)

    assert response.status_code == 200 and SCRIPT in response.content.decode()


def test_a_former_staff_member_with_a_content_role_cannot_read_a_drafts_script(
    signed_in, content_staff, draft
):
    content_staff.is_staff = False
    content_staff.save(update_fields=["is_staff"])

    response = _get(signed_in(content_staff), draft)

    assert response.status_code == 404


def test_a_copy_of_a_page_made_by_other_staff_has_no_custom_script(content_staff, draft):
    copy = draft.duplicate(user=content_staff)

    assert "custom_js" not in copy.layout_config


def test_a_copy_of_a_page_made_by_the_owner_keeps_the_custom_script(owner, draft):
    copy = draft.duplicate(user=owner)

    assert copy.layout_config["custom_js"] == SCRIPT
