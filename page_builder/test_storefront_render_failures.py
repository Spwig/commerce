"""An element the storefront can't render shows nothing, and never its error.

When an element failed to render, the storefront showed a red box with the
element type and the exception text, both unescaped. An element of a type the
builder doesn't know was still used to look up a template. Now:

- an unknown type is never rendered;
- visitors see nothing for an element that can't be rendered;
- staff in the builder or a preview see a plain placeholder with the type
  escaped, and the error goes to the log;
- a custom element's tree skips unknown types instead of echoing them in a
  comment.
"""

from unittest import mock

import pytest
from django.contrib.auth.models import AnonymousUser
from django.contrib.sessions.backends.db import SessionStore
from django.template import Context, Template
from django.test import RequestFactory

from element_builder.models import ElementBinding
from element_builder.templatetags.element_builder_tags import _render_element_tree
from page_builder.models import Element, Page

pytestmark = pytest.mark.django_db

SECRET = "relation catalog_product at /srv/spwig/db.sock"
HOSTILE_TYPE = "<svg onload=alert(1)>"
BUILDER_PATH = "/en/admin/page_builder/builder/1/"


@pytest.fixture
def page():
    return Page.objects.create(title="Spring sale", slug="spring-sale", status="published")


def _render(element, path="/"):
    request = RequestFactory().get(path)
    if path == BUILDER_PATH:
        # Builder mode is only for staff, on the builder's own route
        from django.contrib.auth import get_user_model
        from django.urls import resolve

        request.user = get_user_model().objects.create_superuser(
            "builder-owner", "builder-owner@test.invalid", "x"
        )
        request.resolver_match = resolve(path)
    else:
        request.user = AnonymousUser()
    request.session = SessionStore()
    template = Template("{% load element_tags %}{% render_element element %}")
    return template.render(Context({"element": element, "request": request}))


def test_a_visitor_sees_nothing_for_an_element_of_an_unknown_type(page):
    stored = Element.objects.create(page=page, element_type=HOSTILE_TYPE, name="Box")

    html = _render(stored)

    assert "<svg" not in html
    assert "svg" not in html
    assert f'data-element-id="{stored.pk}"' not in html


def test_the_builder_shows_a_placeholder_with_the_type_escaped(page):
    stored = Element.objects.create(page=page, element_type=HOSTILE_TYPE, name="Box")

    html = _render(stored, BUILDER_PATH)

    assert "<svg" not in html
    assert "&lt;svg onload=alert(1)&gt;" in html
    assert "could not be shown" in html


def test_a_render_error_shows_visitors_nothing_and_goes_to_the_log(page):
    element = Element.objects.create(page=page, element_type="text", name="Intro")

    with (
        mock.patch(
            "page_builder.templatetags.element_tags.get_template",
            side_effect=RuntimeError(SECRET),
        ),
        mock.patch("page_builder.templatetags.element_tags.logger") as logger,
    ):
        html = _render(element)

    assert SECRET not in html
    assert "element-error" not in html
    assert f'data-element-id="{element.pk}"' not in html
    logger.exception.assert_called_once()


def test_a_render_error_shows_staff_a_placeholder_without_the_error(page):
    element = Element.objects.create(page=page, element_type="text", name="Intro")

    with mock.patch(
        "page_builder.templatetags.element_tags.get_template",
        side_effect=RuntimeError(SECRET),
    ):
        html = _render(element, BUILDER_PATH)

    assert SECRET not in html
    assert "could not be shown" in html


def test_a_known_element_still_renders(page):
    element = Element.objects.create(
        page=page, element_type="heading", name="Title", content={"text": "Spring sale"}
    )

    html = _render(element)

    assert f'data-element-id="{element.pk}"' in html


def test_a_custom_element_tree_skips_an_unknown_type_without_echoing_it():
    node = Element.objects.create(element_type="--><img src=x onerror=1>", name="Node")

    html = _render_element_tree(node, None, ElementBinding.objects.none())

    assert html == ""
