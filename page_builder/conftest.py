"""Fixtures for the page builder's request tests.

Nothing here is autouse, so the existing tests in this app are unaffected.
"""

import re

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from staff_roles.services import invalidate_user_cache

# More than one backend is configured, so force_login() has to be told which one
# to record. The password backend is the ordinary staff sign-in.
MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"

CSRF_META_TAG = re.compile(r'<meta name="csrf-token" content="([^"]+)">')


def csrf_token_in(response):
    """The token a page hands its scripts in ``<meta name="csrf-token">``."""
    match = CSRF_META_TAG.search(response.content.decode())
    assert match, "the page renders no csrf-token meta tag"
    return match.group(1)


@pytest.fixture
def merchant(db):
    """The store owner."""
    user = get_user_model().objects.create_superuser(
        "pb-merchant", "pb-merchant@example.invalid", "not-a-real-password"
    )
    invalidate_user_cache(user)
    return user


@pytest.fixture
def merchant_browser(merchant):
    """The merchant's browser: signed in, and CSRF is checked as in production."""
    client = Client(enforce_csrf_checks=True)
    client.force_login(merchant, backend=MODEL_BACKEND)
    return client


@pytest.fixture
def builder_csrf_token(merchant_browser):
    """Open the visual builder and take the CSRF token it gives its scripts.

    Opening the page also leaves the CSRF cookie in the browser, as it would be
    for a merchant who has the builder open.
    """
    from page_builder.models import Page

    page = Page.objects.create(title="Token source", slug="token-source", status="draft")
    response = merchant_browser.get(
        reverse("page_builder_admin:visual_builder", kwargs={"page_id": page.pk})
    )
    assert response.status_code == 200
    return csrf_token_in(response)


@pytest.fixture
def csrf_token_from():
    """``csrf_token_from(response)``: the token in a page's csrf-token meta tag."""
    return csrf_token_in


@pytest.fixture
def media_in_tmp(settings, tmp_path):
    """Keep uploaded files (page thumbnails) out of the real media folder."""
    settings.MEDIA_ROOT = tmp_path
    settings.MEDIA_URL = "/media/"
    return tmp_path
