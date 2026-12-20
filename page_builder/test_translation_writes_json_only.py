"""The page builder's translation writes take only a JSON body.

Translate, save, clear and schedule read their body as JSON whatever it was sent
as. A browser posts ``text/plain``, form and multipart bodies to another page
without asking first, so these endpoints now answer 415 to them, like the rest
of the builder's writes. Every request here carries the merchant's CSRF token.
"""

import json
from urllib.parse import urlencode

import pytest
from django.test.client import BOUNDARY, MULTIPART_CONTENT, encode_multipart
from django.urls import reverse

from page_builder.models import Element, Page

pytestmark = pytest.mark.django_db

FRENCH = {"fr": {"text": "Bonjour"}}


@pytest.fixture
def element():
    page = Page.objects.create(title="Welcome", slug="welcome", status="published")
    return Element.objects.create(
        page=page,
        element_type="text",
        name="Intro",
        order=0,
        content={"text": "Hello"},
        translations=FRENCH,
    )


def _not_json(payload, encoding):
    flat = {key: json.dumps(value) for key, value in payload.items()}
    if encoding == "text/plain":
        return json.dumps(payload), "text/plain"
    if encoding == "form":
        return urlencode(flat), "application/x-www-form-urlencoded"
    return encode_multipart(BOUNDARY, flat), MULTIPART_CONTENT


def _post(client, token, url, body="", content_type=None):
    extra = {"CONTENT_TYPE": content_type} if content_type else {}
    return client.generic(
        "POST",
        url,
        body,
        content_type=content_type or "application/octet-stream",
        headers={"X-CSRFToken": token},
        **extra,
    )


def _writes(element):
    page_id = element.page_id
    return {
        "translate": (
            reverse("page_builder_api:translate_element"),
            {"element_id": element.pk, "languages": ["de"], "force_immediate": True},
        ),
        "save": (
            reverse("page_builder_api:save_element_translations", args=[element.pk]),
            {"translations": {"de": {"text": "Hallo"}}},
        ),
        "clear": (
            reverse("page_builder_api:clear_translations", args=[element.pk]),
            {"confirm": True},
        ),
        "schedule": (
            reverse("page_builder_api:schedule_page_translation"),
            {"page_id": page_id, "languages": ["de"]},
        ),
    }


@pytest.mark.parametrize("encoding", ["text/plain", "form", "multipart"])
@pytest.mark.parametrize("write", ["translate", "save", "clear", "schedule"])
def test_a_translation_write_not_sent_as_json_gets_415_and_changes_nothing(
    merchant_browser, builder_csrf_token, element, write, encoding
):
    url, payload = _writes(element)[write]
    body, content_type = _not_json(payload, encoding)

    response = _post(merchant_browser, builder_csrf_token, url, body, content_type)

    assert response.status_code == 415
    element.refresh_from_db()
    assert element.translations == FRENCH


def test_saving_translations_sent_as_json_is_applied(merchant_browser, builder_csrf_token, element):
    url, payload = _writes(element)["save"]

    response = _post(
        merchant_browser, builder_csrf_token, url, json.dumps(payload), "application/json"
    )

    assert response.status_code == 200, response.content
    element.refresh_from_db()
    assert element.translations == {**FRENCH, "de": {"text": "Hallo"}}


def test_clearing_translations_with_no_body_is_applied(
    merchant_browser, builder_csrf_token, element
):
    url, _payload = _writes(element)["clear"]

    response = _post(merchant_browser, builder_csrf_token, url)

    assert response.status_code == 200, response.content
    element.refresh_from_db()
    assert element.translations == {}


def test_clearing_translations_with_an_empty_form_post_gets_415(
    merchant_browser, builder_csrf_token, element
):
    url, _payload = _writes(element)["clear"]

    response = _post(
        merchant_browser, builder_csrf_token, url, "", "application/x-www-form-urlencoded"
    )

    assert response.status_code == 415
    element.refresh_from_db()
    assert element.translations == FRENCH


@pytest.mark.parametrize(
    "write, missing", [("translate", "Element ID required"), ("schedule", "Page ID required")]
)
def test_translate_and_schedule_read_a_json_body(
    merchant_browser, builder_csrf_token, element, write, missing
):
    url, _payload = _writes(element)[write]

    response = _post(merchant_browser, builder_csrf_token, url, "{}", "application/json")

    assert response.status_code == 400
    assert response.json()["error"] == missing
