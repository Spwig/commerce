"""Unsigned click links are accepted only for a while, and guessing addresses is throttled.

A click link without a signature is proved by the stored email, which is only for emails
sent before links were signed: emails created before EMAIL_UNSIGNED_CLICK_LINKS_BEFORE,
and for 180 days after each was sent. Addresses that aren't links of the email are limited
to 300 a minute per IP; a click on a real link is never held up.
"""

import time
from datetime import timedelta
from unittest import mock
from urllib.parse import quote

import pytest
from django.core.cache import cache
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from email_system.models import EmailEvent, EmailOutbox
from email_system.services.tracking_service import TrackingService
from tests.factories import EmailAccountFactory, EmailOutboxFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.email_system]

STORE = "testserver"
PARTNER = "https://partner.example.com/offer/"


@pytest.fixture
def store(db, settings):
    from django.contrib.sites.models import Site

    settings.SITE_URL = f"http://{STORE}"
    site, _ = Site.objects.update_or_create(pk=1, defaults={"domain": STORE, "name": "Test"})
    return site


@pytest.fixture
def sent_before_signing(store):
    """Factory: an email holding an unsigned counted link to ``address``, created ``days`` ago."""
    account = EmailAccountFactory(site=store)

    def _sent(address=PARTNER, days=0):
        outbox = EmailOutboxFactory(site=store, account=account, template_type="newsletter")
        tracking_id = TrackingService()._generate_tracking_id(str(outbox.pk))
        path = reverse("email_tracking:track_click", args=[tracking_id])
        outbox.html_body = f'<a href="http://{STORE}{path}?url={quote(address)}">Offer</a>'
        outbox.save(update_fields=["html_body"])
        if days:
            EmailOutbox.objects.filter(pk=outbox.pk).update(
                created_at=timezone.now() - timedelta(days=days)
            )
        return outbox, tracking_id

    return _sent


def click(client, tracking_id, address, signature=None, ip="198.51.100.20"):
    query = {"url": address, **({"s": signature} if signature else {})}
    return client.get(
        reverse("email_tracking:track_click", args=[tracking_id]), query, REMOTE_ADDR=ip
    )


# ---------------------------------------------------------------------------
# How long an unsigned link is accepted
# ---------------------------------------------------------------------------


def test_an_unsigned_link_of_an_email_created_before_the_cut_off_opens(
    settings, sent_before_signing
):
    settings.EMAIL_UNSIGNED_CLICK_LINKS_BEFORE = timezone.now() + timedelta(days=1)
    outbox, tracking_id = sent_before_signing()

    response = click(Client(), tracking_id, PARTNER)

    assert (response.status_code, response["Location"]) == (302, PARTNER)
    assert EmailEvent.objects.filter(email=outbox, event_type="clicked").count() == 1


def test_an_unsigned_link_of_an_email_created_after_the_cut_off_is_refused(
    settings, sent_before_signing
):
    settings.EMAIL_UNSIGNED_CLICK_LINKS_BEFORE = timezone.now() - timedelta(days=1)
    _outbox, tracking_id = sent_before_signing()

    response = click(Client(), tracking_id, PARTNER)

    assert response.status_code == 404
    assert not EmailEvent.objects.exists()


@pytest.mark.parametrize(("days", "opens"), [(179, True), (181, False)])
def test_an_unsigned_link_is_accepted_for_180_days_after_its_email(
    settings, sent_before_signing, days, opens
):
    settings.EMAIL_UNSIGNED_CLICK_LINKS_BEFORE = timezone.now() + timedelta(days=1)
    _outbox, tracking_id = sent_before_signing(days=days)

    response = click(Client(), tracking_id, PARTNER)

    assert response.status_code == (302 if opens else 404)


def test_a_signed_link_opens_whatever_the_cut_off_and_the_age_of_its_email(
    settings, sent_before_signing
):
    settings.EMAIL_UNSIGNED_CLICK_LINKS_BEFORE = timezone.now() - timedelta(days=365)
    outbox, tracking_id = sent_before_signing(days=400)
    signature = TrackingService().click_signature(tracking_id, PARTNER)

    response = click(Client(), tracking_id, PARTNER, signature)

    assert (response.status_code, response["Location"]) == (302, PARTNER)
    assert EmailEvent.objects.filter(email=outbox, event_type="clicked").count() == 1


# ---------------------------------------------------------------------------
# Guessing is throttled
# ---------------------------------------------------------------------------

LIMIT = 300


@pytest.fixture
def one_window():
    """Keep every request of a test in the same one-minute window of the rate limit.

    django-ratelimit also lets a window's count expire 65 seconds after its first
    request, so it is kept for the whole test: 300 requests take longer than that
    on a slow machine.
    """
    cache.clear()
    window = int(time.time()) + 60
    with (
        mock.patch("django_ratelimit.core._get_window", return_value=window),
        mock.patch("django_ratelimit.core.EXPIRATION_FUDGE", 3600),
    ):
        yield


def test_addresses_that_are_not_links_are_limited_per_ip(settings, sent_before_signing, one_window):
    settings.EMAIL_UNSIGNED_CLICK_LINKS_BEFORE = timezone.now() + timedelta(days=1)
    _outbox, tracking_id = sent_before_signing()
    client = Client()

    answers = {
        click(client, tracking_id, f"https://evil.example/{n}").status_code for n in range(LIMIT)
    }
    assert answers == {404}

    assert click(client, tracking_id, "https://evil.example/one-more").status_code == 429
    # Even a page of the store, once the address has guessed too often
    assert click(client, tracking_id, "/products/").status_code == 429
    # Another address is not held up by it
    other = click(client, tracking_id, "https://evil.example/x", ip="198.51.100.21")
    assert other.status_code == 404


def test_real_links_are_never_held_up(settings, sent_before_signing, one_window):
    settings.EMAIL_UNSIGNED_CLICK_LINKS_BEFORE = timezone.now() + timedelta(days=1)
    outbox, tracking_id = sent_before_signing()
    client = Client()
    for n in range(LIMIT + 1):
        click(client, tracking_id, f"https://evil.example/{n}")
    assert click(client, tracking_id, "https://evil.example/again").status_code == 429

    signed = click(
        client, tracking_id, PARTNER, TrackingService().click_signature(tracking_id, PARTNER)
    )
    in_the_email = click(client, tracking_id, PARTNER)

    assert (signed.status_code, in_the_email.status_code) == (302, 302)
    assert EmailEvent.objects.filter(email=outbox, event_type="clicked").count() == 2
