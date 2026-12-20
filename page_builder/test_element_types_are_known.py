"""Only element types the builder knows can be stored.

An element's type was stored exactly as the request sent it. The builder put it
into the canvas and used it to pick the element's template, so a type like
``<svg onload=...>`` ran script for whoever opened the page, and a crafted one
steered the template lookup. Creating an element through the page builder or the
element builder, and importing one through the page sync, now refuses any type
that isn't a registered element or an active custom element. Elements already
stored with such a type are listed by ``report_unknown_element_types`` and left
alone.
"""

import json
from io import StringIO

import pytest
from django.core.management import call_command
from django.urls import reverse

from element_builder.models import CustomElement
from migration.sync.serializers.page_content import PageContentSerializer
from page_builder.element_registry import is_known_element_type
from page_builder.models import Element, Page

pytestmark = pytest.mark.django_db

UNKNOWN_TYPES = [
    "<svg onload=alert(1)>",
    "../../admin/login",
    "not_an_element",
    "custom_html",  # one of the model's choices, but nothing can render it
]


@pytest.fixture
def page():
    return Page.objects.create(title="Spring sale", slug="spring-sale", status="draft")


@pytest.fixture
def custom_element():
    root = Element.objects.create(element_type="container", name="Card root")
    return CustomElement.objects.create(name="Deal card", slug="deal-card", root_element=root)


def _send(client, token, method, url, body):
    return client.generic(
        method,
        url,
        json.dumps(body),
        content_type="application/json",
        headers={"X-CSRFToken": token},
    )


def _create(client, token, page, element_type):
    return _send(
        client,
        token,
        "POST",
        reverse("page_builder_api:elements"),
        {"page_id": page.pk, "element_type": element_type, "name": "Box"},
    )


# ---------------------------------------------------------------------------
# The page builder
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("element_type", ["text", "hero", "container"])
def test_creating_an_element_of_a_known_type_works(
    merchant_browser, builder_csrf_token, page, element_type
):
    response = _create(merchant_browser, builder_csrf_token, page, element_type)

    assert response.status_code == 200, response.content
    assert Element.objects.filter(page=page, element_type=element_type).exists()


def test_creating_an_element_of_an_active_custom_type_works(
    merchant_browser, builder_csrf_token, page, custom_element
):
    response = _create(merchant_browser, builder_csrf_token, page, "custom_deal-card")

    assert response.status_code == 200, response.content


@pytest.mark.parametrize("element_type", UNKNOWN_TYPES)
def test_creating_an_element_of_an_unknown_type_gets_400(
    merchant_browser, builder_csrf_token, page, element_type
):
    response = _create(merchant_browser, builder_csrf_token, page, element_type)

    assert response.status_code == 400
    assert "Unknown element type" in response.json()["error"]
    assert element_type not in response.content.decode()
    assert not Element.objects.filter(page=page).exists()


def test_a_deactivated_custom_type_is_unknown(custom_element):
    assert is_known_element_type("custom_deal-card")

    custom_element.is_active = False
    custom_element.save(update_fields=["is_active"])

    assert not is_known_element_type("custom_deal-card")


def test_an_update_naming_an_unknown_type_gets_400(merchant_browser, builder_csrf_token, page):
    element = Element.objects.create(page=page, element_type="text", name="Intro")

    response = _send(
        merchant_browser,
        builder_csrf_token,
        "PATCH",
        reverse("page_builder_api:element_detail", args=[element.pk]),
        {"element_type": "<svg onload=alert(1)>", "name": "Changed"},
    )

    assert response.status_code == 400
    element.refresh_from_db()
    assert (element.element_type, element.name) == ("text", "Intro")


def test_an_element_already_stored_with_an_unknown_type_can_still_be_edited(
    merchant_browser, builder_csrf_token, page
):
    legacy = Element.objects.create(page=page, element_type="map", name="Old map")

    response = _send(
        merchant_browser,
        builder_csrf_token,
        "PATCH",
        reverse("page_builder_api:element_detail", args=[legacy.pk]),
        {"name": "Renamed map"},
    )

    assert response.status_code == 200, response.content
    legacy.refresh_from_db()
    assert legacy.name == "Renamed map"


# ---------------------------------------------------------------------------
# The element builder
# ---------------------------------------------------------------------------


def test_the_element_builder_adds_a_known_type(
    merchant_browser, builder_csrf_token, custom_element
):
    response = _send(
        merchant_browser,
        builder_csrf_token,
        "POST",
        reverse("element_builder_api:element_add", args=[custom_element.pk]),
        {"element_type": "heading"},
    )

    assert response.status_code == 201, response.content


@pytest.mark.parametrize("element_type", UNKNOWN_TYPES)
def test_the_element_builder_refuses_an_unknown_type(
    merchant_browser, builder_csrf_token, custom_element, element_type
):
    before = Element.objects.count()

    response = _send(
        merchant_browser,
        builder_csrf_token,
        "POST",
        reverse("element_builder_api:element_add", args=[custom_element.pk]),
        {"element_type": element_type},
    )

    assert response.status_code == 400
    assert "element_type" in response.json()
    assert Element.objects.count() == before


# ---------------------------------------------------------------------------
# The page sync
# ---------------------------------------------------------------------------


def _synced_page(elements):
    return {
        "category": "page_content",
        "files": {},
        "items": [
            {
                "_model": "Page",
                "title": "Synced",
                "slug": "synced",
                "status": "published",
                "_elements": elements,
            }
        ],
    }


def _element_data(name, element_type, parent=None):
    return {
        "name": name,
        "element_type": element_type,
        "order": 0,
        "is_active": True,
        "_parent_name": parent,
        "_visibility_rule_groups": [],
    }


def test_the_sync_import_skips_an_unknown_type_and_what_sits_inside_it():
    payload = _synced_page(
        [
            _element_data("Intro", "text"),
            _element_data("Trap", "<svg onload=alert(1)>"),
            _element_data("Inside the trap", "text", parent="Trap"),
            _element_data("Outro", "heading"),
        ]
    )

    result = PageContentSerializer().import_data(payload)

    assert result["failed"] == 0, result["errors"]
    page = Page.objects.get(slug="synced")
    assert sorted(page.elements.values_list("name", flat=True)) == ["Intro", "Outro"]
    assert len(result["warnings"]) == 2
    assert all("skipped" in warning for warning in result["warnings"])


# ---------------------------------------------------------------------------
# Elements already stored with an unknown type
# ---------------------------------------------------------------------------


def test_the_report_lists_stored_elements_of_unknown_types_and_changes_nothing(page):
    Element.objects.create(page=page, element_type="text", name="Fine")
    legacy = Element.objects.create(page=page, element_type="map", name="Old map")
    out = StringIO()

    call_command("report_unknown_element_types", stdout=out)

    report = out.getvalue()
    assert f"element {legacy.pk}: type 'map'" in report
    assert "'spring-sale'" in report
    assert "Fine" not in report
    assert Element.objects.filter(pk=legacy.pk).exists()


def test_the_report_says_when_every_stored_type_is_known(page):
    Element.objects.create(page=page, element_type="text", name="Fine")
    out = StringIO()

    call_command("report_unknown_element_types", stdout=out)

    assert "No stored elements have an unknown element type." in out.getvalue()
