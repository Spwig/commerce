"""A blog signup sends nothing to an address that bounced or is blocked.

Anyone can submit any address, so the form must not become a way to mail addresses the
store may not write to. The visitor sees the answer any other address would get.
"""

from unittest import mock

import pytest
from django.contrib.sites.models import Site
from django.core.cache import cache
from django.test import Client
from django.urls import reverse

from blog.models import BlogSettings, BlogSubscriber
from email_marketing.models import SuppressionEntry
from email_marketing.services import suppression

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture(autouse=True)
def blog(django_site, site_settings):
    cache.clear()  # the settings cache and the signup throttles
    settings = BlogSettings.get_settings()
    settings.enable_subscriptions = True
    settings.require_double_opt_in = True
    settings.save()
    return settings


@pytest.fixture(autouse=True)
def sent(monkeypatch):
    """Records verification emails instead of sending them."""
    queued = []
    monkeypatch.setattr(
        "blog.tasks.send_blog_verification_email.delay", lambda pk: queued.append(pk)
    )
    return queued


@pytest.fixture
def client():
    return Client()


def pending(email):
    return BlogSubscriber.objects.create(email=email)


def verified(email):
    subscriber = BlogSubscriber.objects.create(email=email)
    subscriber.verify()
    return subscriber


def block(email, reason=SuppressionEntry.REASON_HARD_BOUNCE):
    suppression.suppress(Site.objects.get(pk=1), email, reason)


def _subscribe(client, email):
    response = client.post(reverse("blog:subscribe"), {"email": email})
    return response.status_code, response.json()


def _subscribe_api(client, email):
    response = client.post(
        reverse("blog_api:subscribe"), {"email": email}, content_type="application/json"
    )
    return response.status_code, response.json()


@pytest.mark.parametrize("submit", [_subscribe, _subscribe_api])
@pytest.mark.parametrize("double_opt_in", [True, False])
def test_a_blocked_new_address_gets_no_email_and_the_usual_answer(
    client, blog, sent, submit, double_opt_in
):
    blog.require_double_opt_in = double_opt_in
    blog.save()
    block("blocked@example.com")

    answer = submit(client, "blocked@example.com")
    usual = submit(client, "fresh@example.com")

    assert answer == usual
    fresh = BlogSubscriber.objects.get(email="fresh@example.com")
    assert sent == ([fresh.pk] if double_opt_in else [])
    blocked = BlogSubscriber.objects.get(email="blocked@example.com")
    assert blocked.verification_status == "pending", "never verified without its email"


@pytest.mark.parametrize("submit", [_subscribe, _subscribe_api])
def test_a_subscriber_who_bounced_gets_no_email_and_the_usual_answer(client, sent, submit):
    bounced = verified("bounced@example.com")
    BlogSubscriber.objects.filter(pk=bounced.pk).update(verification_status="bounced")
    left = verified("left@example.com")
    left.unsubscribe()
    sent.clear()

    answer = submit(client, "bounced@example.com")
    usual = submit(client, "left@example.com")

    assert answer == usual
    assert sent == [left.pk]
    bounced.refresh_from_db()
    assert bounced.verification_token == ""


@pytest.mark.parametrize("submit", [_subscribe, _subscribe_api])
def test_a_pending_address_blocked_since_is_not_sent_its_link_again(client, sent, submit):
    subscriber = pending("waiting@example.com")
    block(subscriber.email, SuppressionEntry.REASON_COMPLAINT)

    submit(client, subscriber.email)

    assert sent == []


def test_the_verification_email_is_not_sent_to_an_address_blocked_after_it_was_queued():
    subscriber = pending("queued@example.com")
    block(subscriber.email)

    from blog.tasks import send_blog_verification_email

    with mock.patch(
        "email_system.services.email_sender.EmailSendingService.send_template_email"
    ) as send:
        send_blog_verification_email(subscriber.pk)

    send.assert_not_called()


def test_the_verification_email_still_goes_to_an_address_that_is_not_blocked():
    subscriber = pending("ok@example.com")

    from blog.tasks import send_blog_verification_email

    with mock.patch(
        "email_system.services.email_sender.EmailSendingService.send_template_email"
    ) as send:
        send_blog_verification_email(subscriber.pk)

    send.assert_called_once()
