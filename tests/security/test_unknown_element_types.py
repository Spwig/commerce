"""An element type with no renderer (e.g. "custom_html") can't be added to a page."""

import json

import pytest
from django.core.exceptions import ValidationError
from django.test import Client
from django.urls import reverse

from element_builder.serializers import ElementCreateSerializer
from page_builder.models import Element, Page

pytestmark = pytest.mark.django_db


@pytest.fixture
def staff_client(admin_user):
    client = Client()
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")
    return client


@pytest.fixture
def page():
    return Page.objects.create(title="Home", slug="home-wp28")


def _post(client, payload):
    return client.post(
        reverse("page_builder_api:elements"),
        data=json.dumps(payload),
        content_type="application/json",
    )


def test_page_builder_api_refuses_custom_html_element(staff_client, page):
    response = _post(staff_client, {"page_id": page.pk, "element_type": "custom_html"})
    assert response.status_code == 400
    assert not Element.objects.filter(element_type="custom_html").exists()


def test_page_builder_api_still_creates_registered_element(staff_client, page):
    response = _post(staff_client, {"page_id": page.pk, "element_type": "text"})
    assert response.status_code < 300
    assert Element.objects.filter(element_type="text").exists()


def test_element_builder_serializer_refuses_unknown_type():
    serializer = ElementCreateSerializer(data={"element_type": "custom_html"})
    assert not serializer.is_valid()
    assert "element_type" in serializer.errors


def test_element_clean_refuses_unknown_type_on_new_element():
    with pytest.raises(ValidationError):
        Element(element_type="custom_html", name="x", content={}).clean()


def test_element_clean_allows_registered_type():
    Element(element_type="text", name="x", content={}).clean()
