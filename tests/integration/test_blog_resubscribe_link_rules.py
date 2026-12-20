"""A blog link to subscribe again: cancelled by unsubscribing, refused once blocked.

A reader who unsubscribed and asks again stays unsubscribed while the new link waits.
Unsubscribing again, on the page or through the API, cancels that link. If the address
bounces or is put on the do-not-mail list in the meantime, the link can't lift that.
"""

import pytest
from django.contrib.sites.models import Site
from django.core.cache import cache
from django.test import Client
from django.urls import reverse

from blog.models import BlogSettings, BlogSubscriber
from email_marketing.models import SuppressionEntry
from email_marketing.services import suppression

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

STATE_FIELDS = ("is_active", "verification_status", "unsubscribed_at", "unsubscribe_reason")


@pytest.fixture(autouse=True)
def blog(django_site, site_settings):
    cache.clear()
    settings = BlogSettings.get_settings()
    settings.enable_subscriptions = True
    settings.require_double_opt_in = True
    settings.save()
    return settings


@pytest.fixture(autouse=True)
def sent(monkeypatch):
    queued = []
    monkeypatch.setattr(
        "blog.tasks.send_blog_verification_email.delay", lambda pk: queued.append(pk)
    )
    return queued


@pytest.fixture
def client():
    return Client()


def state(subscriber):
    return BlogSubscriber.objects.filter(pk=subscriber.pk).values(*STATE_FIELDS).get()


def verify_url(token):
    return reverse("blog:verify", kwargs={"token": token})


def left_and_asked_again(client, email="reader@example.com"):
    """A reader who was subscribed, unsubscribed, and whose address was submitted again."""
    subscriber = BlogSubscriber.objects.create(email=email)
    subscriber.verify()
    subscriber.unsubscribe(reason="bye")
    client.post(reverse("blog:subscribe"), {"email": email})
    subscriber.refresh_from_db()
    assert not subscriber.is_active
    assert subscriber.is_waiting_for_verification()
    return subscriber


def test_unsubscribing_again_on_the_page_cancels_a_link_asked_for_since(client):
    subscriber = left_and_asked_again(client)
    token = subscriber.verification_token

    client.post(reverse("blog:unsubscribe", args=[subscriber.unsubscribe_token]))

    subscriber.refresh_from_db()
    assert subscriber.verification_token == ""
    assert client.post(verify_url(token)).status_code == 404
    assert not BlogSubscriber.objects.get(pk=subscriber.pk).is_active


def test_unsubscribing_again_through_the_api_cancels_a_link_asked_for_since(client):
    subscriber = left_and_asked_again(client)
    token = subscriber.verification_token

    response = client.get(reverse("blog_api:unsubscribe", args=[subscriber.unsubscribe_token]))

    assert response.status_code == 200
    subscriber.refresh_from_db()
    assert subscriber.verification_token == ""
    assert client.post(verify_url(token)).status_code == 404


def test_a_link_asked_for_before_a_bounce_cannot_lift_it(client):
    subscriber = left_and_asked_again(client)
    # Staff mark the address bounced, leaving the waiting link in place
    BlogSubscriber.objects.filter(pk=subscriber.pk).update(verification_status="bounced")
    before = state(subscriber)

    assert client.get(verify_url(subscriber.verification_token)).status_code == 404
    assert client.post(verify_url(subscriber.verification_token)).status_code == 404
    assert (
        client.post(reverse("blog_api:verify", args=[subscriber.verification_token])).status_code
        == 404
    )
    assert state(subscriber) == before


def test_a_link_asked_for_before_the_address_was_blocked_cannot_lift_it(client):
    subscriber = left_and_asked_again(client)
    suppression.suppress(
        Site.objects.get(pk=1), subscriber.email, SuppressionEntry.REASON_MANUAL, reflect=False
    )
    before = state(subscriber)

    assert client.get(verify_url(subscriber.verification_token)).status_code == 404
    assert client.post(verify_url(subscriber.verification_token)).status_code == 404
    assert state(subscriber) == before


def test_a_link_still_works_for_a_reader_who_is_not_blocked(client):
    subscriber = left_and_asked_again(client)

    assert client.post(verify_url(subscriber.verification_token)).status_code == 200
    assert BlogSubscriber.objects.get(pk=subscriber.pk).is_active
