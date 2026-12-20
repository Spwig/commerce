"""Custom widget HTML is rendered unescaped on every page, so only the owner may write it.

The translation API must not become a way round the Widgets admin's owner check.
"""

import json

import pytest
from django.urls import reverse

from design.header_footer_models import Widget

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work"),
]

PAYLOAD = "<img src=x onerror=alert(1)>"


@pytest.fixture
def widget(monkeypatch):
    # Even if a widget's content were declared translatable, a custom widget stays owner-only.
    monkeypatch.setattr(Widget, "translatable_fields", ["content"], raising=False)
    return Widget.objects.create(name="Promo", widget_type="custom", content="<p>ok</p>")


def _post(client, name, widget, body):
    return client.post(
        reverse(
            name,
            kwargs={
                "model_type": "design.widget",
                "object_id": widget.pk,
                "field_key": "content",
            },
        ),
        data=json.dumps(body),
        content_type="application/json",
    )


def test_design_staff_cannot_write_custom_widget_content_or_its_translations(
    signed_in, staff_with_role, widget
):
    client = signed_in(staff_with_role("designer", {"design": "full"}))

    field = _post(client, "api_save_field_value", widget, {"value": PAYLOAD})
    saved = _post(
        client, "api_save_generic_translations", widget, {"translations": {"es": PAYLOAD}}
    )

    widget.refresh_from_db()
    assert widget.content == "<p>ok</p>"
    assert PAYLOAD not in json.dumps(widget.translations)
    assert [field.status_code, saved.status_code] == [403, 403]


def test_the_owner_may_write_custom_widget_translations(signed_in, owner, widget):
    response = _post(
        signed_in(owner),
        "api_save_generic_translations",
        widget,
        {"translations": {"es": "<p>hola</p>"}},
    )

    widget.refresh_from_db()
    assert response.status_code == 200
    assert "hola" in json.dumps(widget.translations)
