"""Element style values are numbers, and a failed element shows no error text.

``opacity`` and ``z_index`` from an element's content went into a style
attribute as typed (``1;" onmouseover="...``). An element that failed to render
showed the exception text, which can carry values staff typed, as HTML.
"""

import pytest
from django.template import Context
from django.test import RequestFactory

from page_builder.models import Element
from page_builder.templatetags.element_tags import _render_element_content, base_styles


@pytest.mark.django_db
def test_opacity_and_z_index_must_be_numbers():
    element = Element(
        element_type="text",
        name="Styled",
        content={"opacity": '1;" onmouseover="alert(1)', "z_index": "<b>9</b>"},
    )
    assert base_styles(element) == ""

    element.content = {"opacity": "0.5", "z_index": 3}
    assert str(base_styles(element)) == "opacity: 0.5; z-index: 3;"


@pytest.mark.django_db
def test_a_failed_element_shows_a_fixed_message(monkeypatch):
    from page_builder.templatetags import element_tags

    def broken(*args, **kwargs):
        raise ValueError('<img src=x onerror="alert(1)">')

    monkeypatch.setattr(element_tags, "get_template", broken)
    element = Element(element_type="text", name="Broken", content={"text": "x"})
    request = RequestFactory().get("/")

    # Visitors see nothing; staff in the builder see a fixed message
    visitor = _render_element_content(Context({"request": request}), element, request)
    staff = _render_element_content(
        Context({"request": request}), element, request, is_builder=True
    )

    assert visitor == {"hidden": True}
    assert "onerror" not in str(staff["rendered_content"])
    assert "could not be shown" in str(staff["rendered_content"])
