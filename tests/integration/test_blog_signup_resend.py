"""Submitting an address again doesn't send its verification link again while it works.

The blog signup form takes any address without a CSRF token, so repeated submits must not
turn it into a way to flood an inbox: a link that was sent and still works is not sent
again, and the form is rate limited per address.
"""

import time
from types import SimpleNamespace
from unittest import mock

import pytest
from django.core.cache import cache
from django.test import Client
from django.urls import reverse

from blog.models import BlogSettings, BlogSubscriber

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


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


def submit(client, email, ip="198.51.100.10"):
    return client.post(reverse("blog:subscribe"), {"email": email}, REMOTE_ADDR=ip)


def issued_days_ago(days):
    then = time.time() - days * 86400
    return mock.patch("core.confirmation_tokens.time", SimpleNamespace(time=lambda: then))


def test_submitting_a_pending_address_again_sends_no_second_email(client, sent):
    submit(client, "reader@example.com")
    subscriber = BlogSubscriber.objects.get(email="reader@example.com")

    for n in range(3):
        assert submit(client, "reader@example.com", ip=f"203.0.113.{n}").status_code == 200

    assert sent == [subscriber.pk]


def test_an_expired_link_is_replaced_and_sent_again(client, sent):
    with issued_days_ago(31):
        submit(client, "late@example.com")
    subscriber = BlogSubscriber.objects.get(email="late@example.com")
    old_token = subscriber.verification_token
    cache.clear()  # the store's ten-minute limit on mail to one address has passed

    submit(client, "late@example.com", ip="203.0.113.9")

    subscriber.refresh_from_db()
    assert subscriber.verification_token != old_token
    assert sent == [subscriber.pk, subscriber.pk]


def test_submitting_an_unsubscribed_address_again_sends_its_link_once(client, sent):
    subscriber = BlogSubscriber.objects.create(email="left@example.com")
    subscriber.verify()
    subscriber.unsubscribe()

    for n in range(3):
        submit(client, "left@example.com", ip=f"203.0.113.{n}")

    assert sent == [subscriber.pk]


def test_the_signup_form_is_rate_limited_per_address(client):
    # The per-minute window of an address ends at the same second of every minute, so six
    # submits that straddle it would be counted in two windows. Keep them in one.
    window = int(time.time()) + 60
    with mock.patch("django_ratelimit.core._get_window", return_value=window):
        codes = [submit(client, f"flood-{n}@example.com").status_code for n in range(6)]

    assert codes[:5] == [200] * 5
    assert codes[5] == 429


def test_a_link_that_could_not_be_queued_is_sent_on_the_next_submit(client, sent, monkeypatch):
    subscriber = BlogSubscriber.objects.create(email="outage@example.com")

    def broker_down(pk):
        raise ConnectionError("no broker")

    monkeypatch.setattr("blog.tasks.send_blog_verification_email.delay", broker_down)
    with pytest.raises(ConnectionError):
        subscriber.queue_verification_email()
    subscriber.refresh_from_db()
    assert subscriber.verification_sent_at is None

    monkeypatch.setattr("blog.tasks.send_blog_verification_email.delay", sent.append)
    submit(client, "outage@example.com")

    assert sent == [subscriber.pk]


@pytest.fixture
def owner_client(db):
    """A client signed in as the store owner."""
    from django.contrib.auth import get_user_model

    owner = get_user_model().objects.create_superuser(
        "blog-owner", "blog-owner@staff.test.invalid", "not-a-real-password"
    )
    client = Client()
    client.force_login(owner, backend="django.contrib.auth.backends.ModelBackend")
    return client


def test_the_admin_resend_replaces_an_expired_link(owner_client, sent):
    with issued_days_ago(31):
        subscriber = BlogSubscriber.objects.create(email="old-link@example.com")
    expired = subscriber.verification_token
    assert subscriber.verification_link_expired()

    owner_client.post(
        reverse("admin:blog_blogsubscriber_changelist"),
        {"action": "send_verification_email", "_selected_action": [subscriber.pk]},
    )

    subscriber.refresh_from_db()
    assert subscriber.verification_token != expired
    assert not subscriber.verification_link_expired()
    assert sent == [subscriber.pk]


def test_the_admin_resend_keeps_a_link_that_still_works(owner_client, sent):
    subscriber = BlogSubscriber.objects.create(email="fresh-link@example.com")
    token = subscriber.verification_token

    owner_client.post(
        reverse("admin:blog_blogsubscriber_changelist"),
        {"action": "send_verification_email", "_selected_action": [subscriber.pk]},
    )

    subscriber.refresh_from_db()
    assert subscriber.verification_token == token
    assert sent == [subscriber.pk]
