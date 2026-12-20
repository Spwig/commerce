"""Blog links act on a button press, never on a visit.

A mail scanner opens every link in an email. Verifying a subscription through the API
takes a POST; the unsubscribe page shows a button that POSTs with the page's CSRF token.
"""

import pytest
from django.core.cache import cache
from django.test import Client
from django.urls import reverse

from blog.models import BlogSettings, BlogSubscriber

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture(autouse=True)
def blog(django_site, site_settings):
    cache.clear()  # the settings cache and the signup throttles
    settings = BlogSettings.get_settings()
    settings.enable_subscriptions = True
    settings.require_double_opt_in = True
    settings.save()
    return settings


@pytest.fixture
def client():
    return Client()


def pending(email="reader@example.com"):
    return BlogSubscriber.objects.create(email=email)


def verified(email="reader@example.com"):
    subscriber = BlogSubscriber.objects.create(email=email)
    subscriber.verify()
    return subscriber


# ---------------------------------------------------------------------------
# Verifying through the API takes a POST
# ---------------------------------------------------------------------------


def test_the_verify_api_refuses_a_get_and_verifies_nothing(client):
    subscriber = pending()

    response = client.get(reverse("blog_api:verify", args=[subscriber.verification_token]))

    assert response.status_code == 405
    assert "GET" in response.json()["detail"]
    subscriber.refresh_from_db()
    assert subscriber.verification_status == "pending"


def test_the_verify_api_verifies_on_a_post(client):
    subscriber = pending()

    response = client.post(reverse("blog_api:verify", args=[subscriber.verification_token]))

    assert response.status_code == 200
    subscriber.refresh_from_db()
    assert subscriber.verification_status == "verified"


def test_the_verify_api_refuses_an_unknown_token_on_a_post(client):
    assert client.post(reverse("blog_api:verify", args=["no-such-token"])).status_code == 404


# ---------------------------------------------------------------------------
# The unsubscribe link shows a button; the button unsubscribes
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("query", ["", "?confirm=1", "?confirm=1&reason=scanner"])
def test_opening_the_unsubscribe_link_changes_nothing(client, query):
    subscriber = verified()
    url = reverse("blog:unsubscribe", args=[subscriber.unsubscribe_token]) + query

    response = client.get(url)

    assert response.status_code == 200
    page = response.content.decode()
    assert 'method="post"' in page and "csrfmiddlewaretoken" in page
    subscriber.refresh_from_db()
    assert subscriber.is_active
    assert subscriber.unsubscribe_reason == ""


def test_the_unsubscribe_button_unsubscribes_and_keeps_the_reason():
    strict = Client(enforce_csrf_checks=True)
    subscriber = verified()
    url = reverse("blog:unsubscribe", args=[subscriber.unsubscribe_token])
    strict.get(url)

    response = strict.post(
        url, {"reason": "Too many emails", "csrfmiddlewaretoken": strict.cookies["csrftoken"].value}
    )

    assert response.status_code == 200
    subscriber.refresh_from_db()
    assert not subscriber.is_active
    assert subscriber.unsubscribe_reason == "Too many emails"


def test_the_unsubscribe_button_needs_the_csrf_token_of_the_page():
    strict = Client(enforce_csrf_checks=True)
    subscriber = verified()

    response = strict.post(reverse("blog:unsubscribe", args=[subscriber.unsubscribe_token]))

    assert response.status_code == 403
    subscriber.refresh_from_db()
    assert subscriber.is_active
