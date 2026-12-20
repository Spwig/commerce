"""Publishing or saving a draft of a page with nothing on it never answers 500.

On 1.9.1 the builder's Publish endpoint parsed any body as JSON, so the test
client's default POST (a multipart body) answered 500 for every page, a bare
draft included. A JSON body that was not an object, ``{"notes": null}`` and an
over-long draft description also answered 500. A page with no elements, no
versions or an empty snapshot now publishes cleanly, and a body the endpoint
cannot use is refused with 400 (or 415 when it is not JSON at all).
"""

import json

import pytest
from django.urls import reverse

from page_builder.models import Page, PagePublishHistory, PageVersion

pytestmark = pytest.mark.django_db


def _bare_page():
    """A draft page with no elements, its initial draft version included."""
    return Page.objects.create(title="Empty page", slug="empty-page", status="draft")


def _page_without_versions():
    page = _bare_page()
    page.versions.all().delete()
    return page


def _page_with_an_empty_snapshot():
    page = _page_without_versions()
    PageVersion.objects.create(
        page=page, version_number=1, content_snapshot={}, is_current_draft=True
    )
    return page


SHAPES = {
    "no elements": _bare_page,
    "no versions": _page_without_versions,
    "empty snapshot": _page_with_an_empty_snapshot,
}


def _post(client, token, url, body=None, content_type="application/json"):
    headers = {"X-CSRFToken": token}
    if body is None:
        return client.generic("POST", url, headers=headers)
    return client.generic("POST", url, body, content_type=content_type, headers=headers)


def _publish_url(page):
    return reverse("page_builder_api:publish", args=[page.pk])


def _draft_url(page):
    return reverse("page_builder_api:save_draft", args=[page.pk])


def _assert_not_published(page):
    page.refresh_from_db()
    assert page.status == "draft"
    assert not PagePublishHistory.objects.filter(page=page).exists()


@pytest.mark.parametrize("body", [None, "{}", '{"notes": null}'], ids=["no body", "{}", "null"])
@pytest.mark.parametrize("shape", SHAPES)
def test_a_page_with_nothing_on_it_publishes_cleanly(
    merchant, merchant_browser, builder_csrf_token, shape, body
):
    page = SHAPES[shape]()

    response = _post(merchant_browser, builder_csrf_token, _publish_url(page), body)

    assert response.status_code == 200, response.content
    page.refresh_from_db()
    assert page.status == "published"
    published = page.versions.get(is_published=True)
    assert published.content_snapshot["elements"] == []
    entry = PagePublishHistory.objects.get(page=page)
    assert (entry.published_by, entry.publish_notes) == (merchant, "")


@pytest.mark.parametrize("shape", SHAPES)
def test_a_draft_of_a_page_with_nothing_on_it_saves_cleanly(
    merchant_browser, builder_csrf_token, shape
):
    page = SHAPES[shape]()

    response = _post(merchant_browser, builder_csrf_token, _draft_url(page))

    assert response.status_code == 200, response.content
    draft = page.versions.get(is_current_draft=True)
    assert draft.content_snapshot["elements"] == []


def test_the_test_clients_default_post_gets_415_not_500(merchant_browser, builder_csrf_token):
    page = _bare_page()

    response = merchant_browser.post(
        _publish_url(page), headers={"X-CSRFToken": builder_csrf_token}
    )

    assert response.status_code == 415
    _assert_not_published(page)


@pytest.mark.parametrize("route", ["publish", "save_draft"])
@pytest.mark.parametrize("body", ["null", "[]", '"publish"', "42", "{not json"], ids=str)
def test_a_body_that_is_not_a_json_object_gets_400(
    merchant_browser, builder_csrf_token, route, body
):
    page = _bare_page()
    versions = page.versions.count()
    url = reverse(f"page_builder_api:{route}", args=[page.pk])

    response = _post(merchant_browser, builder_csrf_token, url, body)

    assert response.status_code == 400
    assert response.json()["error"]
    _assert_not_published(page)
    assert page.versions.count() == versions


@pytest.mark.parametrize("notes", [5, {"text": "x"}, ["x"]], ids=str)
def test_publish_notes_that_are_not_text_get_400(merchant_browser, builder_csrf_token, notes):
    page = _bare_page()

    response = _post(
        merchant_browser, builder_csrf_token, _publish_url(page), json.dumps({"notes": notes})
    )

    assert response.status_code == 400
    _assert_not_published(page)


def test_a_draft_description_that_is_not_text_gets_400(merchant_browser, builder_csrf_token):
    page = _bare_page()

    response = _post(
        merchant_browser, builder_csrf_token, _draft_url(page), json.dumps({"description": 7})
    )

    assert response.status_code == 400


def test_a_long_draft_description_is_cut_to_fit(merchant_browser, builder_csrf_token):
    page = _bare_page()

    response = _post(
        merchant_browser,
        builder_csrf_token,
        _draft_url(page),
        json.dumps({"description": "x" * 600}),
    )

    assert response.status_code == 200, response.content
    assert page.versions.get(is_current_draft=True).change_description == "x" * 500
