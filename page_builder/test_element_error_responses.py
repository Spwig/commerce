"""Element API errors say what went wrong without exposing internals.

Creating an element that failed used to answer with the Python traceback and the
exception text, and printed the request body. Updating an element that does not
exist answered with the id, name and type of every element in the database.
"""

import json
import re
from unittest import mock

import pytest
from django.urls import reverse

from page_builder.models import Element, Page

pytestmark = pytest.mark.django_db

INTERNAL_DETAIL = "db-password-in-dsn-/srv/spwig/settings.py"


@pytest.fixture
def page_with_elements():
    page = Page.objects.create(title="Error page", slug="error-page", status="published")
    elements = [
        Element.objects.create(page=page, element_type="text", name=f"Block {n}", order=n)
        for n in range(3)
    ]
    return page, elements


def test_a_failed_element_create_answers_without_a_traceback_or_the_error_text(
    merchant_browser, builder_csrf_token, page_with_elements, capsys
):
    page, _ = page_with_elements
    body = {"page_id": page.pk, "element_type": "text", "name": "request-body-marker"}

    with mock.patch(
        "page_builder.element_registry.get_registry", side_effect=RuntimeError(INTERNAL_DETAIL)
    ):
        response = merchant_browser.post(
            reverse("page_builder_api:elements"),
            json.dumps(body),
            content_type="application/json",
            headers={"X-CSRFToken": builder_csrf_token},
        )

    assert response.status_code == 500
    payload = response.json()
    assert set(payload) == {"error"}
    content = response.content.decode()
    for leak in ("Traceback", "RuntimeError", INTERNAL_DETAIL, 'File "', "api_views.py"):
        assert leak not in content
    # The request body is not printed to the server's output either.
    assert "request-body-marker" not in capsys.readouterr().out


@pytest.mark.parametrize("method", ["PATCH", "PUT"])
def test_updating_an_element_that_does_not_exist_lists_no_element_ids(
    merchant_browser, builder_csrf_token, page_with_elements, method
):
    _, elements = page_with_elements
    missing_id = max(element.pk for element in elements) + 1000

    response = merchant_browser.generic(
        method,
        reverse("page_builder_api:element_detail", args=[missing_id]),
        json.dumps({"name": "Renamed"}),
        content_type="application/json",
        headers={"X-CSRFToken": builder_csrf_token},
    )

    assert response.status_code == 404
    payload = response.json()
    assert set(payload) == {"error"}
    content = response.content.decode()
    for element_id in [missing_id, *(element.pk for element in Element.objects.all())]:
        assert not re.search(rf"\b{element_id}\b", content), element_id
