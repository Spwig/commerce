"""An element the builder canvas can't render shows a plain, escaped placeholder.

When rendering an element failed, the canvas placeholder carried the exception
text and the element type unescaped. The element type used to be stored as the
request sent it, so a type like ``<svg onload=...>`` ran script in the builder
of whoever opened the page. New elements of unknown types are now refused, but
some may already be stored; the placeholder escapes the type and keeps the error
in the log.
"""

import json
from unittest import mock

import pytest
from django.urls import reverse

from page_builder.models import Element, Page

pytestmark = pytest.mark.django_db

SECRET = "TemplateSyntaxError at /srv/spwig/templates/secret.html"


@pytest.fixture
def page():
    return Page.objects.create(title="Spring sale", slug="spring-sale", status="draft")


def _create(client, token, page, element_type):
    return client.post(
        reverse("page_builder_api:elements"),
        json.dumps({"page_id": page.pk, "element_type": element_type, "name": "Box"}),
        content_type="application/json",
        headers={"X-CSRFToken": token},
    )


def test_an_element_type_with_markup_is_escaped_in_the_placeholder(
    merchant_browser, builder_csrf_token, page
):
    # Stored before unknown types were refused.
    stored = Element.objects.create(page=page, element_type="<svg onload=alert(1)>", name="Box")

    response = merchant_browser.patch(
        reverse("page_builder_api:element_detail", args=[stored.pk]),
        json.dumps({"name": "Renamed box"}),
        content_type="application/json",
        headers={"X-CSRFToken": builder_csrf_token},
    )

    assert response.status_code == 200, response.content
    html = response.json()["element"]["html"]
    assert "<svg" not in html
    assert "&lt;svg onload=alert(1)&gt;" in html
    assert "page_builder/elements" not in html  # no template path from the error


def test_a_render_failure_shows_a_generic_placeholder_and_logs_the_error(
    merchant_browser, builder_csrf_token, page
):
    with (
        mock.patch("django.template.loader.render_to_string", side_effect=RuntimeError(SECRET)),
        mock.patch("page_builder.api_views.logger") as logger,
    ):
        response = _create(merchant_browser, builder_csrf_token, page, "text")

    assert response.status_code == 200, response.content
    html = response.json()["element"]["html"]
    assert SECRET not in html
    assert 'class="element-placeholder"' in html
    logger.exception.assert_called_once()
