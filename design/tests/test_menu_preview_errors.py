"""A failed menu preview shows a fixed message, never the error text.

The preview used to put the exception text into its HTML. That text can carry
menu item values that other staff typed, and the builder shows the HTML as it is.
"""

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from design import menu_api_views
from design.header_footer_models import Menu

PAYLOAD = '<img src=x onerror="alert(1)">'


@pytest.fixture
def owner_api(db):
    client = APIClient()
    client.force_authenticate(
        get_user_model().objects.create_superuser("menu-owner", "menu-owner@test.invalid", "x")
    )
    return client


@pytest.fixture
def broken_rendering(monkeypatch):
    def broken(*args, **kwargs):
        raise ValueError(PAYLOAD)

    monkeypatch.setattr(menu_api_views, "render_to_string", broken)


@pytest.mark.django_db
def test_a_failed_menu_preview_does_not_show_the_error_text(owner_api, broken_rendering):
    menu = Menu.objects.create(name="Main", slug="main-preview")

    response = owner_api.get(f"/api/menu/{menu.pk}/preview/")

    assert response.status_code == 200
    assert "onerror" not in response.json()["html"]
    assert "could not be shown" in response.json()["html"]


@pytest.mark.django_db
def test_a_failed_popup_menu_preview_does_not_show_the_error_text(owner_api, broken_rendering):
    menu = Menu.objects.create(name="Main", slug="main-popup")

    response = owner_api.get(f"/api/menu/{menu.pk}/preview/?popup=1")

    assert response.status_code == 500
    body = response.content.decode()
    assert "onerror" not in body
    assert "could not be shown" in body
