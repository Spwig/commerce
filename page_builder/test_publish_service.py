"""Every Publish control publishes the page as it is at that moment.

The admin form and "Publish selected pages" used to publish the working draft as
last snapshotted, so an edit saved together with "Published" went live in the
page while the published version kept the old values. They now go through
``publish_page_changes``, which brings the draft up to date first, as page
settings do. "Publish selected pages" also leaves pages that are already live
alone instead of adding a version and a history entry for each.
"""

import json

import pytest
from django.contrib.messages import get_messages
from django.test import Client
from django.urls import reverse

from page_builder.models import Element, Page, PagePublishHistory
from page_builder.services.publishing import page_has_unpublished_changes, publish_page_changes
from tests.rbac.test_users_role_limits import _filled_in

pytestmark = pytest.mark.django_db

MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"


@pytest.fixture
def merchant_admin(merchant):
    client = Client()
    client.force_login(merchant, backend=MODEL_BACKEND)
    return client


def _draft_page(slug, title="Old title"):
    page = Page.objects.create(title=title, slug=slug, status="draft")
    Element.objects.create(page=page, element_type="heading", name="Headline", order=0)
    page.get_draft_version().create_snapshot()
    return page


def _published_title(page):
    return page.versions.get(is_published=True).content_snapshot["page"]["title"]


def _history(page):
    return PagePublishHistory.objects.filter(page=page).count()


# ---------------------------------------------------------------------------
# The service
# ---------------------------------------------------------------------------


def test_only_a_page_that_is_not_live_has_unpublished_changes(merchant):
    page = _draft_page("service-rule")
    assert page_has_unpublished_changes(page)

    publish_page_changes(page, user=merchant)

    assert not page_has_unpublished_changes(page)


def test_publishing_brings_a_stale_draft_up_to_date_first(merchant):
    page = _draft_page("service-stale")
    Page.objects.filter(pk=page.pk).update(title="New title")  # the draft is not told
    page.refresh_from_db()

    version = publish_page_changes(page, user=merchant, notes="Spring launch")

    page.refresh_from_db()
    assert page.status == "published"
    assert page.published_at is not None
    assert version.is_published
    assert _published_title(page) == "New title"
    entry = PagePublishHistory.objects.get(page=page)
    assert (entry.published_by, entry.publish_notes) == (merchant, "Spring launch")


def test_publishing_a_page_with_no_working_draft_creates_one(merchant):
    page = _draft_page("service-no-draft")
    page.versions.all().delete()

    publish_page_changes(page, user=merchant)

    assert _published_title(page) == "Old title"
    assert _history(page) == 1


# ---------------------------------------------------------------------------
# The page admin form
# ---------------------------------------------------------------------------


def test_an_admin_edit_that_renames_and_publishes_publishes_the_new_title(merchant, merchant_admin):
    page = _draft_page("admin-rename-publish")
    url = reverse("admin:page_builder_page_change", args=[page.pk])

    response = merchant_admin.post(
        url, _filled_in(merchant_admin.get(url), title="New title", status="published")
    )

    assert response.status_code == 302, response.context["adminform"].form.errors
    page.refresh_from_db()
    assert page.title == "New title"
    assert page.status == "published"
    assert _published_title(page) == "New title"
    assert PagePublishHistory.objects.get(page=page).published_by == merchant


# ---------------------------------------------------------------------------
# "Publish selected pages"
# ---------------------------------------------------------------------------


def _publish_selected(client, pages):
    return client.post(
        reverse("admin:page_builder_page_changelist"),
        {"action": "publish_pages", "_selected_action": [str(page.pk) for page in pages]},
    )


def test_publish_selected_pages_publishes_each_page_as_it_is_now(merchant, merchant_admin):
    page = _draft_page("bulk-stale")
    Page.objects.filter(pk=page.pk).update(title="New title")

    response = _publish_selected(merchant_admin, [page])

    assert response.status_code == 302
    page.refresh_from_db()
    assert page.status == "published"
    assert _published_title(page) == "New title"


def test_publish_selected_pages_skips_pages_already_live_and_says_so(merchant, merchant_admin):
    live = _draft_page("bulk-live")
    publish_page_changes(live, user=merchant, notes="First publish")
    live.refresh_from_db()
    live_published_at = live.published_at
    live_version = live.versions.get(is_published=True)
    draft = _draft_page("bulk-draft")

    response = _publish_selected(merchant_admin, [live, draft])

    assert response.status_code == 302
    live.refresh_from_db()
    assert live.published_at == live_published_at
    assert live.versions.get(is_published=True) == live_version
    assert _history(live) == 1
    assert live.versions.count() == 1
    draft.refresh_from_db()
    assert draft.status == "published"
    assert _history(draft) == 1
    messages = [str(message) for message in get_messages(response.wsgi_request)]
    assert messages == ["Published 1 page. Skipped 1 page that was already published."]


def test_publish_selected_pages_with_nothing_to_skip_does_not_mention_skipping(merchant_admin):
    pages = [_draft_page("bulk-a"), _draft_page("bulk-b")]

    response = _publish_selected(merchant_admin, pages)

    messages = [str(message) for message in get_messages(response.wsgi_request)]
    assert messages == ["Published 2 pages."]


# ---------------------------------------------------------------------------
# Page settings and the builder's Publish button use the same path
# ---------------------------------------------------------------------------


def test_page_settings_that_rename_and_publish_publish_the_new_title(
    merchant_browser, builder_csrf_token
):
    page = _draft_page("settings-rename-publish")

    response = merchant_browser.patch(
        reverse("page_builder_api:update_page_settings", args=[page.pk]),
        json.dumps({"title": "New title", "status": "published"}),
        content_type="application/json",
        headers={"X-CSRFToken": builder_csrf_token},
    )

    assert response.status_code == 200, response.content
    assert _published_title(page) == "New title"


def test_the_publish_button_publishes_the_page_as_it_is_now(
    merchant, merchant_browser, builder_csrf_token
):
    page = _draft_page("button-stale")
    Page.objects.filter(pk=page.pk).update(title="New title")

    response = merchant_browser.post(
        reverse("page_builder_api:publish", args=[page.pk]),
        json.dumps({"notes": "From the builder"}),
        content_type="application/json",
        headers={"X-CSRFToken": builder_csrf_token},
    )

    assert response.status_code == 200, response.content
    assert _published_title(page) == "New title"
    assert PagePublishHistory.objects.get(page=page).published_by == merchant


def test_the_bulk_publish_and_unpublish_messages_count_in_the_plural(merchant, merchant_admin):
    live = [_draft_page("plural-live-a"), _draft_page("plural-live-b")]
    for page in live:
        publish_page_changes(page, user=merchant)
    drafts = [_draft_page("plural-draft-a"), _draft_page("plural-draft-b")]

    published = _publish_selected(merchant_admin, live + drafts)
    unpublished = merchant_admin.post(
        reverse("admin:page_builder_page_changelist"),
        {"action": "unpublish_pages", "_selected_action": [str(page.pk) for page in live]},
    )

    assert [str(m) for m in get_messages(published.wsgi_request)] == [
        "Published 2 pages. Skipped 2 pages that were already published."
    ]
    # The publish message is still queued in the session, so read the newest one.
    assert [str(m) for m in get_messages(unpublished.wsgi_request)][-1] == "Unpublished 2 pages."
