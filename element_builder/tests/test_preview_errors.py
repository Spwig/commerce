"""A failed element preview shows a fixed message, never the error text or a traceback.

The preview used to put the exception text and a full traceback into its HTML.
That text can carry values other staff typed (and the traceback shows server
paths and code), and the builder shows the HTML as it is.
"""

import pytest
from django.contrib.auth import get_user_model
from django.template import TemplateSyntaxError
from rest_framework.test import APIClient

from element_builder.models import CustomElement
from page_builder.models import Element

PAYLOAD = '<img src=x onerror="alert(1)">'


class _BrokenTemplate:
    def __init__(self, error):
        self.error = error
        self.origin = None

    def render(self, context=None, request=None):
        raise self.error


@pytest.fixture
def owner_api(db):
    client = APIClient()
    client.force_authenticate(
        get_user_model().objects.create_superuser("element-owner", "el-owner@test.invalid", "x")
    )
    return client


@pytest.mark.django_db
@pytest.mark.parametrize("error", [ValueError(PAYLOAD), TemplateSyntaxError(PAYLOAD)])
def test_a_failed_element_preview_does_not_show_the_error_text(owner_api, monkeypatch, error):
    import django.template.loader

    root = Element.objects.create(element_type="container", name="Root", content={})
    custom = CustomElement.objects.create(name="Card", slug="card-preview", root_element=root)
    monkeypatch.setattr(django.template.loader, "get_template", lambda name: _BrokenTemplate(error))

    response = owner_api.get(f"/api/element-builder/custom-elements/{custom.pk}/preview/")

    html = response.json()["html"]
    assert "onerror" not in html
    assert "Traceback" not in html
    assert "could not be shown" in html
