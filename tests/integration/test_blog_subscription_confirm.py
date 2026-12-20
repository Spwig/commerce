"""Verifying a blog subscription takes a click, the link expires, and leaving holds.

Opening the emailed link shows a page with a button and changes nothing, so a mail scanner
that fetches it verifies no one; the button (a POST with the page's CSRF token) verifies.
A link works for 30 days, and signing up again renews an expired one. Someone who
unsubscribed or bounced stays that way when somebody submits their address again; only a
new link is sent, and confirming it records that request.
"""

import re
import secrets
import time
from datetime import timedelta
from types import SimpleNamespace
from unittest import mock

import pytest
from django.core.cache import cache
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from blog.models import BlogSettings, BlogSubscriber

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

CONFIRM_BUTTON = "Confirm subscription"
STATE_FIELDS = (
    "is_active",
    "verification_status",
    "verified_at",
    "unsubscribed_at",
    "unsubscribe_reason",
    "ip_address",
    "user_agent",
    "notification_frequency",
)


@pytest.fixture(autouse=True)
def blog(django_site, site_settings):
    cache.clear()  # the settings cache and the signup form's per-address limit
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


def sign_up(client, email, *, ip="198.51.100.10", agent="First browser"):
    response = client.post(
        reverse("blog:subscribe"), {"email": email}, REMOTE_ADDR=ip, HTTP_USER_AGENT=agent
    )
    assert response.status_code == 200, response.content
    return BlogSubscriber.objects.get(email=email)


def verify_url(token):
    return reverse("blog:verify", kwargs={"token": token})


def press_button(client, token, *, ip="192.0.2.44", agent="Confirming browser"):
    return client.post(verify_url(token), REMOTE_ADDR=ip, HTTP_USER_AGENT=agent)


def state(subscriber):
    return BlogSubscriber.objects.filter(pk=subscriber.pk).values(*STATE_FIELDS).get()


def issued_days_ago(days):
    """Patch the clock of new confirmation tokens, as if issued ``days`` ago."""
    then = time.time() - days * 86400
    return mock.patch("core.confirmation_tokens.time", SimpleNamespace(time=lambda: then))


def subscribed(client, email, **kwargs):
    subscriber = sign_up(client, email, **kwargs)
    assert press_button(client, subscriber.verification_token).status_code == 200
    subscriber.refresh_from_db()
    assert subscriber.verification_status == "verified"
    return subscriber


def unsubscribe(client, subscriber):
    """Press the button on the page the unsubscribe link opens."""
    client.post(reverse("blog:unsubscribe", args=[subscriber.unsubscribe_token]))
    subscriber.refresh_from_db()
    assert not subscriber.is_active


# ---------------------------------------------------------------------------
# The link opens a page; the button verifies
# ---------------------------------------------------------------------------


def test_opening_the_link_shows_a_confirm_button_and_changes_nothing(client):
    subscriber = sign_up(client, "reader@example.com")
    before = state(subscriber)

    for _scanner_visit in range(3):
        response = client.get(verify_url(subscriber.verification_token))
        assert response.status_code == 200
        assert CONFIRM_BUTTON in response.content.decode()

    assert state(subscriber) == before
    assert before["verification_status"] == "pending"


def test_pressing_the_button_verifies(client):
    subscriber = sign_up(client, "reader@example.com")

    response = press_button(client, subscriber.verification_token)

    assert response.status_code == 200
    subscriber.refresh_from_db()
    assert subscriber.verification_status == "verified"
    assert subscriber.verified_at is not None


def test_the_button_needs_the_csrf_token_of_the_page(client):
    """A form on another site can't press it."""
    subscriber = sign_up(client, "reader@example.com")
    strict = Client(enforce_csrf_checks=True)

    assert strict.post(verify_url(subscriber.verification_token)).status_code == 403
    assert state(subscriber)["verification_status"] == "pending"

    page = strict.get(verify_url(subscriber.verification_token)).content.decode()
    token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', page).group(1)
    response = strict.post(
        verify_url(subscriber.verification_token), {"csrfmiddlewaretoken": token}
    )
    assert response.status_code == 200
    assert state(subscriber)["verification_status"] == "verified"


# ---------------------------------------------------------------------------
# Links expire after 30 days; signing up again renews one
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(("days", "works"), [(29, True), (31, False)])
def test_a_link_works_for_30_days(client, days, works):
    with issued_days_ago(days):
        subscriber = sign_up(client, "reader@example.com")
    before = state(subscriber)

    opened = client.get(verify_url(subscriber.verification_token))
    pressed = press_button(client, subscriber.verification_token)

    if works:
        assert (opened.status_code, pressed.status_code) == (200, 200)
        assert state(subscriber)["verification_status"] == "verified"
    else:
        assert (opened.status_code, pressed.status_code) == (404, 404)
        assert state(subscriber) == before


@pytest.mark.parametrize(("days", "works"), [(29, True), (31, False)])
def test_a_link_sent_before_links_carried_a_date_is_dated_by_its_email(client, days, works):
    old_token = secrets.token_urlsafe(32)
    subscriber = BlogSubscriber.objects.create(
        email="old@example.com",
        verification_status="pending",
        verification_token=old_token,
        verification_sent_at=timezone.now() - timedelta(days=days),
    )

    response = press_button(client, old_token)

    assert response.status_code == (200 if works else 404)
    assert state(subscriber)["verification_status"] == ("verified" if works else "pending")


def test_signing_up_again_renews_an_expired_link(client, sent):
    with issued_days_ago(31):
        subscriber = sign_up(client, "again@example.com")
    expired = subscriber.verification_token
    sent.clear()
    cache.clear()  # the store's ten-minute limit on mail to one address has passed

    renewed = sign_up(client, "again@example.com")

    assert renewed.verification_token != expired
    assert sent == [renewed.pk]
    assert client.get(verify_url(expired)).status_code == 404
    assert CONFIRM_BUTTON in client.get(verify_url(renewed.verification_token)).content.decode()
    assert press_button(client, renewed.verification_token).status_code == 200


def test_signing_up_again_keeps_a_link_that_still_works(client):
    subscriber = sign_up(client, "again@example.com")

    again = sign_up(client, "again@example.com")

    assert again.verification_token == subscriber.verification_token


# ---------------------------------------------------------------------------
# A signup form can't undo leaving
# ---------------------------------------------------------------------------


def _left(client, email, how):
    subscriber = subscribed(client, email, ip="198.51.100.10", agent="First browser")
    if how == "unsubscribed":
        unsubscribe(client, subscriber)
    else:
        BlogSubscriber.objects.filter(pk=subscriber.pk).update(verification_status="bounced")
    return subscriber


@pytest.mark.parametrize("double_opt_in", [True, False])
@pytest.mark.parametrize("how", ["unsubscribed", "bounced"])
def test_an_anonymous_signup_leaves_the_choice_and_its_record_as_they_were(
    client, blog, sent, how, double_opt_in
):
    subscriber = _left(client, "left@example.com", how)
    before = state(subscriber)
    blog.require_double_opt_in = double_opt_in
    blog.save()
    sent.clear()
    cache.clear()  # the store's ten-minute limit on mail to one address has passed

    sign_up(client, "left@example.com", ip="203.0.113.66", agent="Someone else")

    assert state(subscriber) == before
    if how == "unsubscribed":
        assert sent == [subscriber.pk], "only a link to confirm is sent"
    else:
        assert sent == [], "nothing at all goes to an address that bounced"


# Only after unsubscribing: an address that bounced is sent no link (see above)
@pytest.mark.parametrize("how", ["unsubscribed"])
def test_confirming_the_new_link_subscribes_again_and_records_that_click(client, how):
    subscriber = _left(client, "left@example.com", how)
    cache.clear()  # the store's ten-minute limit on mail to one address has passed
    subscriber = sign_up(client, "left@example.com", ip="203.0.113.66", agent="Someone else")

    response = press_button(
        client, subscriber.verification_token, ip="192.0.2.44", agent="Confirming browser"
    )

    assert response.status_code == 200
    after = state(subscriber)
    assert after["is_active"] is True
    assert after["verification_status"] == "verified"
    assert after["unsubscribed_at"] is None
    assert (after["ip_address"], after["user_agent"]) == ("192.0.2.44", "Confirming browser")


def test_an_unused_link_stops_working_when_they_unsubscribe(client):
    subscriber = sign_up(client, "pending@example.com")
    old_token = subscriber.verification_token
    unsubscribe(client, subscriber)
    before = state(subscriber)

    assert client.get(verify_url(old_token)).status_code == 404
    assert press_button(client, old_token).status_code == 404
    assert state(subscriber) == before


def test_a_link_kept_after_staff_deactivated_someone_cannot_bring_them_back(client):
    """Staff switching a subscriber off leaves the token; it is not a link to come back."""
    subscriber = sign_up(client, "deactivated@example.com")
    BlogSubscriber.objects.filter(pk=subscriber.pk).update(is_active=False)
    before = state(subscriber)

    assert client.get(verify_url(subscriber.verification_token)).status_code == 404
    assert press_button(client, subscriber.verification_token).status_code == 404
    assert state(subscriber) == before
