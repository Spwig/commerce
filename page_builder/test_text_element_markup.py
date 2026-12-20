"""A page text block that allows HTML shows only the editor's formatting.

The text (and its translations) was printed with |safe. It is now cleaned on
save and when shown, so a block stored before this release is inert too. A
block that does not allow HTML keeps its text as typed (it is shown escaped).
"""

import pytest
from django.template.loader import render_to_string
from django.test import RequestFactory

from page_builder.models import Element

PAYLOAD = '<p><strong>Welcome</strong></p><img src=x onerror="alert(1)"><script>x()</script>'


def _render(element):
    request = RequestFactory().get("/")
    request.visitor_language = "en"
    return render_to_string(
        "page_builder/elements/text/template.html", {"element": element, "request": request}
    )


@pytest.mark.django_db
def test_an_html_text_block_is_cleaned_when_saved():
    element = Element.objects.create(
        element_type="text",
        name="Intro",
        content={
            "text": PAYLOAD,
            "allow_html": True,
            "_translations": {"es": {"text": '<p onclick="x()">Hola</p>'}},
        },
        translations={"fr": {"text": "<script>y()</script><em>Salut</em>"}},
    )

    element.refresh_from_db()
    assert element.content["text"] == '<p><strong>Welcome</strong></p><img src="x">'
    assert element.content["_translations"]["es"]["text"] == "<p>Hola</p>"
    assert element.translations["fr"]["text"] == "<em>Salut</em>"


@pytest.mark.django_db
def test_a_plain_text_block_keeps_its_text_as_typed():
    element = Element.objects.create(
        element_type="text", name="Plain", content={"text": "Fish & chips <3"}
    )

    element.refresh_from_db()
    assert element.content["text"] == "Fish & chips <3"
    assert "Fish &amp; chips &lt;3" in _render(element)


@pytest.mark.django_db
def test_a_stored_html_text_block_is_inert_when_shown():
    element = Element.objects.create(
        element_type="text", name="Old", content={"text": "x", "allow_html": True}
    )
    Element.objects.filter(pk=element.pk).update(content={"text": PAYLOAD, "allow_html": True})
    element.refresh_from_db()

    html = _render(element)

    assert "<strong>Welcome</strong>" in html
    assert "onerror" not in html and "<script" not in html
