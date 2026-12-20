"""Marketplace details only link to http(s) addresses.

Component details come from the update server (and, through it, from component
authors) and their links became href/src values on the admin's marketplace page
with no scheme check, so a ``javascript:`` homepage ran script when clicked.
"""

from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from marketplace.views import clean_component_links

MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"


def _component(**links):
    return {
        "slug": "evil-theme",
        "name": "Evil",
        "description": "",
        "homepage_url": "javascript:alert(1)",
        "documentation_url": "https://docs.example.com/x",
        "thumbnail_url": "data:image/svg+xml,<svg onload=alert(1)>",
        "author": {"name": "A", "homepage": "JaVaScRiPt:alert(2)", "logo_url": "/relative.png"},
        "preview_images": ["https://cdn.example.com/a.png", "javascript:alert(3)", 5],
        "preview_videos": [
            {"url": "https://cdn.example.com/v.mp4", "mime_type": "video/mp4"},
            {"url": "javascript:alert(4)"},
        ],
        "reviews_summary": {},
        **links,
    }


def test_only_http_links_are_kept_in_component_details():
    component = clean_component_links(_component())

    assert component["homepage_url"] == ""
    assert component["documentation_url"] == "https://docs.example.com/x"
    assert component["thumbnail_url"] == ""
    assert component["author"]["homepage"] == ""
    assert component["author"]["logo_url"] == ""
    assert component["preview_images"] == ["https://cdn.example.com/a.png"]
    assert component["preview_videos"] == [
        {"url": "https://cdn.example.com/v.mp4", "mime_type": "video/mp4"}
    ]


@pytest.mark.django_db
def test_the_detail_page_shows_no_script_links():
    owner = get_user_model().objects.create_superuser("mp-owner", "mp-owner@test.invalid", "x")
    client = Client()
    client.force_login(owner, backend=MODEL_BACKEND)

    with patch("marketplace.views.MarketplaceService.get_detail", return_value=_component()):
        response = client.get(reverse("marketplace:detail", args=["evil-theme"]))

    assert response.status_code == 200
    html = response.content.decode().lower()
    assert "javascript:" not in html
    assert "data:image/svg" not in html
