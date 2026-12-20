"""Every way of publishing a page records the publish.

The builder's Publish button publishes the current draft: it marks a published
version, sets published_at and writes a publish-history entry naming who did it.
Choosing "Published" in the builder's page settings, saving the admin form with
status Published, and the "Publish selected pages" action used to set the status
alone. They now publish the same way.
"""

import json
from unittest import mock

import pytest
from django.test import Client
from django.urls import reverse

from page_builder.models import Element, Page, PagePublishHistory
from tests.rbac.test_users_role_limits import _filled_in

pytestmark = pytest.mark.django_db

MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"


@pytest.fixture
def merchant_admin(merchant):
    """The merchant in the admin, where forms carry their own CSRF token."""
    client = Client()
    client.force_login(merchant, backend=MODEL_BACKEND)
    return client


def _draft_page(slug):
    """A draft page with one element, its working draft up to date as the builder keeps it."""
    page = Page.objects.create(title=slug.replace("-", " ").title(), slug=slug, status="draft")
    Element.objects.create(page=page, element_type="heading", name="Headline", order=0)
    page.get_draft_version().create_snapshot()
    return page


def _published_page(slug, merchant):
    page = _draft_page(slug)
    page.publish_current_draft(user=merchant, notes="First publish")
    return page


def assert_published_by(page, user, *, publishes=1):
    """The page is live with a published version and ``publishes`` history entries,
    the latest naming ``user`` and that version."""
    page.refresh_from_db()
    assert page.status == "published"
    assert page.published_at is not None
    published = page.versions.get(is_published=True)
    history = PagePublishHistory.objects.filter(page=page)
    assert history.count() == publishes
    latest = history.order_by("-pk").first()
    assert latest.published_by == user
    assert latest.published_version == published
    assert [element["name"] for element in published.content_snapshot["elements"]] == ["Headline"]


def assert_never_published(page):
    page.refresh_from_db()
    assert page.status == "draft"
    assert page.published_at is None
    assert not page.versions.filter(is_published=True).exists()
    assert not PagePublishHistory.objects.filter(page=page).exists()


def _save_settings(client, token, page, body):
    return client.patch(
        reverse("page_builder_api:update_page_settings", args=[page.pk]),
        body if isinstance(body, str) else json.dumps(body),
        content_type="application/json",
        headers={"X-CSRFToken": token},
    )


# ---------------------------------------------------------------------------
# The builder's page settings
# ---------------------------------------------------------------------------


def test_choosing_published_in_page_settings_publishes_the_draft(
    merchant, merchant_browser, builder_csrf_token
):
    page = _draft_page("settings-publish")

    response = _save_settings(merchant_browser, builder_csrf_token, page, {"status": "published"})

    assert response.status_code == 200, response.content
    assert_published_by(page, merchant)


def test_resending_an_unchanged_published_status_does_not_publish_again(
    merchant, merchant_browser, builder_csrf_token
):
    page = _published_page("settings-republish", merchant)
    published_at = page.published_at
    published_version = page.versions.get(is_published=True)

    response = _save_settings(
        merchant_browser,
        builder_csrf_token,
        page,
        {"status": "published", "meta_title": "Only the meta title changed"},
    )

    assert response.status_code == 200, response.content
    page.refresh_from_db()
    assert page.meta_title == "Only the meta title changed"
    assert page.published_at == published_at
    assert page.versions.get(is_published=True) == published_version
    assert PagePublishHistory.objects.filter(page=page).count() == 1


@pytest.mark.parametrize("body", ["[]", '["status"]', '"published"', "null", "42"])
def test_page_settings_refuse_a_json_body_that_is_not_an_object(
    merchant_browser, builder_csrf_token, body
):
    page = _draft_page("settings-not-an-object")

    response = _save_settings(merchant_browser, builder_csrf_token, page, body)

    assert response.status_code == 400
    assert response.json()["success"] is False
    assert_never_published(page)


def test_when_publishing_from_page_settings_fails_the_settings_are_not_saved(
    merchant_browser, builder_csrf_token
):
    page = _draft_page("settings-publish-fails")

    with mock.patch.object(Page, "publish_current_draft", side_effect=RuntimeError("no")):
        response = _save_settings(
            merchant_browser,
            builder_csrf_token,
            page,
            {"status": "published", "meta_title": "Saved with the publish"},
        )

    assert response.status_code == 500
    page.refresh_from_db()
    assert page.meta_title == ""
    assert_never_published(page)


# ---------------------------------------------------------------------------
# The page admin
# ---------------------------------------------------------------------------


def _admin_change(client, page, **changes):
    url = reverse("admin:page_builder_page_change", args=[page.pk])
    response = client.post(url, _filled_in(client.get(url), **changes))
    assert response.status_code == 302, response.context["adminform"].form.errors
    return response


def test_saving_the_admin_form_with_status_published_publishes_the_draft(merchant, merchant_admin):
    page = _draft_page("admin-publish")

    _admin_change(merchant_admin, page, status="published")

    assert_published_by(page, merchant)


def test_an_admin_edit_that_leaves_a_draft_as_draft_does_not_publish(merchant_admin):
    page = _draft_page("admin-draft-edit")

    _admin_change(merchant_admin, page, title="Retitled draft")

    page.refresh_from_db()
    assert page.title == "Retitled draft"
    assert_never_published(page)


def test_an_admin_edit_to_a_published_page_that_keeps_its_status_does_not_publish_again(
    merchant, merchant_admin
):
    page = _published_page("admin-published-edit", merchant)
    published_at = page.published_at
    published_version = page.versions.get(is_published=True)

    _admin_change(merchant_admin, page, title="Retitled live page")

    page.refresh_from_db()
    assert page.title == "Retitled live page"
    assert page.published_at == published_at
    assert page.versions.get(is_published=True) == published_version
    assert PagePublishHistory.objects.filter(page=page).count() == 1


def test_the_publish_selected_pages_action_publishes_each_draft(merchant, merchant_admin):
    pages = [_draft_page("bulk-one"), _draft_page("bulk-two")]
    untouched = _draft_page("bulk-not-selected")

    response = merchant_admin.post(
        reverse("admin:page_builder_page_changelist"),
        {"action": "publish_pages", "_selected_action": [str(page.pk) for page in pages]},
    )

    assert response.status_code == 302
    for page in pages:
        assert_published_by(page, merchant)
    assert_never_published(untouched)
