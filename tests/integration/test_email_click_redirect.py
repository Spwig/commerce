"""A counted link in an email leads only where the email pointed.

The click redirect used to follow any address for any tracking id, so a link on the
store's own domain could send people anywhere. A counted link now carries a signature of
the email's tracking id and its address. A link in an email sent before links were signed
proves itself by appearing, exactly as it was wrapped, in the stored email. Anything else
may only lead to a page of the store, and is not counted.
"""

import html
import json
import re
import uuid
from datetime import timedelta
from urllib.parse import parse_qs, quote, urljoin, urlsplit

import pytest
from django.conf import settings as django_settings
from django.test import Client, override_settings
from django.urls import reverse
from django.utils import timezone

from email_system.confidential import may_count_clicks
from email_system.models import EmailEvent, EmailOutbox
from email_system.services.tracking_service import TrackingService
from tests.factories import EmailAccountFactory, EmailOutboxFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.email_system]

# The host the test client asks for, which is also the store's site domain
STORE = "testserver"
PARTNER = "https://partner.example.com/offer/spring/"
EVIL = "https://evil.example/"

_HREF = re.compile(r'href="([^"]*)"')


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


@pytest.fixture
def store(db, settings):
    from django.contrib.sites.models import Site

    settings.SITE_URL = f"http://{STORE}"
    # Emails created now still count as sent before links were signed, whatever the date
    settings.EMAIL_UNSIGNED_CLICK_LINKS_BEFORE = timezone.now() + timedelta(days=1)
    site, _ = Site.objects.update_or_create(pk=1, defaults={"domain": STORE, "name": "Test"})
    return site


@pytest.fixture
def anon_client():
    return Client()


@pytest.fixture
def send(store):
    """Factory: an email as the store sends it, its links wrapped by the tracker.

    Like a campaign, whose every link the merchant wrote, so links to other sites count too.
    """
    account = EmailAccountFactory(site=store)

    def _send(body, template_type="newsletter"):
        outbox = EmailOutboxFactory(site=store, account=account, template_type=template_type)
        outbox.html_body = TrackingService().add_tracking(
            f"<html><body>{body}</body></html>",
            str(outbox.pk),
            count_clicks=may_count_clicks(template_type),
            count_offsite_links=True,
        )
        outbox.save(update_fields=["html_body"])
        return outbox

    return _send


@pytest.fixture
def sent_before_signing(store):
    """Factory: an email sent before links were signed, with links to ``addresses``.

    Such a link quoted the address once and carried no signature.
    """
    account = EmailAccountFactory(site=store)

    def _sent(*addresses, template_type="newsletter"):
        outbox = EmailOutboxFactory(site=store, account=account, template_type=template_type)
        tracking_id = TrackingService()._generate_tracking_id(str(outbox.pk))
        path = reverse("email_tracking:track_click", args=[tracking_id])
        links = "".join(
            f'<a href="http://{STORE}{path}?url={quote(address)}">link</a>' for address in addresses
        )
        outbox.html_body = f"<html><body>{links}</body></html>"
        outbox.save(update_fields=["html_body"])
        return outbox, tracking_id

    return _sent


def counted_links(outbox):
    """The counted links of an email, as a mail client reads the HTML."""
    return [html.unescape(h) for h in _HREF.findall(outbox.html_body) if "/track/click/" in h]


def open_link(client, link):
    """Open a link of the store with the test client."""
    parts = urlsplit(link)
    return client.get(f"{parts.path}?{parts.query}")


def click(client, tracking_id, url, signature=None):
    query = {"url": url}
    if signature is not None:
        query["s"] = signature
    return client.get(reverse("email_tracking:track_click", args=[tracking_id]), query)


def clicks(outbox=None):
    events = EmailEvent.objects.filter(event_type="clicked")
    if outbox is not None:
        events = events.filter(email=outbox)
    return [event.event_data for event in events]


def unknown_tracking_id():
    """A tracking id in the form the store makes, of an email that does not exist."""
    return f"{uuid.uuid4()}-{uuid.uuid4().hex[:16]}"


# ---------------------------------------------------------------------------
# Links the store wrapped in an email it sent
# ---------------------------------------------------------------------------


class TestCountedLinksOfASentEmail:
    def test_a_counted_link_opens_its_address_and_counts_one_click(self, anon_client, send):
        outbox = send(f'<a href="{PARTNER}">Offer</a>')
        [link] = counted_links(outbox)
        assert parse_qs(urlsplit(link).query)["s"], "a new counted link is signed"

        response = open_link(anon_client, link)

        assert response.status_code == 302
        assert response["Location"] == PARTNER
        assert clicks(outbox) == [{"url": PARTNER}]

    def test_a_link_with_several_parameters_and_a_fragment_arrives_intact(self, anon_client, send):
        outbox = send(
            '<a href="https://partner.example.com/search/?q=red&amp;size=m&amp;page=2#results">'
            "Red</a>"
        )
        [link] = counted_links(outbox)

        response = open_link(anon_client, link)

        assert response.status_code == 302
        assert (
            response["Location"]
            == "https://partner.example.com/search/?q=red&size=m&page=2#results"
        )

    def test_a_store_link_with_several_parameters_keeps_them_apart_when_tagged(
        self, anon_client, send
    ):
        """The campaign tags are added to the parameters the browser would have sent."""
        outbox = send(f'<a href="http://{STORE}/search/?q=red&amp;size=m#results">Red</a>')
        [link] = counted_links(outbox)

        response = open_link(anon_client, link)

        assert response.status_code == 302
        landing = urlsplit(response["Location"])
        assert landing.hostname == STORE
        assert landing.fragment == "results"
        assert parse_qs(landing.query) == {
            "q": ["red"],
            "size": ["m"],
            "utm_source": ["email"],
            "utm_medium": ["email"],
            "utm_campaign": ["newsletter"],
        }

    @pytest.mark.parametrize(
        "href",
        [
            "tel:+6561234567",
            "mailto:help@partner.example.com?subject=Hi&amp;body=There",
            "MAILTO:help@partner.example.com",
            "sms:+6561234567",
        ],
    )
    def test_phone_mail_and_message_links_are_not_wrapped(self, send, href):
        outbox = send(f'<a href="{href}">Contact</a><a href="{PARTNER}">Offer</a>')

        assert f'href="{href}"' in outbox.html_body
        assert len(counted_links(outbox)) == 1, "the web link next to it is still counted"

    @pytest.mark.parametrize(
        "href",
        [
            f"http://{STORE}/marketing/unsubscribe/the-token/",
            f"http://{STORE}/en/account/unsubscribe/the-token/",
            f"http://{STORE}/en/blog/unsubscribe/the-token/",
            f"http://{STORE}/en/blog/preferences/the-token/",
            "/en/account/preferences/",
        ],
    )
    def test_unsubscribe_and_preference_links_are_not_wrapped(self, send, href):
        outbox = send(f'<a href="{href}">Opt out</a><a href="{PARTNER}">Offer</a>')

        assert f'href="{href}"' in outbox.html_body
        [counted] = counted_links(outbox)
        assert "the-token" not in counted

    def test_the_campaign_unsubscribe_route_is_one_the_tracker_leaves_alone(self):
        """The real Campaign Studio route, so the list above does not drift from it."""
        path = reverse("email_marketing:unsubscribe", args=["the-token"])
        assert TrackingService()._is_unsubscribe_url(f"http://{STORE}{path}")


# ---------------------------------------------------------------------------
# Emails sent before links were signed
# ---------------------------------------------------------------------------


class TestEmailsSentBeforeLinksWereSigned:
    def test_an_unsigned_link_that_is_in_the_email_opens_and_counts(
        self, anon_client, sent_before_signing
    ):
        outbox, tracking_id = sent_before_signing(PARTNER)

        response = click(anon_client, tracking_id, PARTNER)

        assert response.status_code == 302
        assert response["Location"] == PARTNER
        assert clicks(outbox) == [{"url": PARTNER}]

    @pytest.mark.parametrize(
        "address",
        [
            "https://partner.example.com/offer/",  # the link, shortened
            "https://partner.example.com/",
            PARTNER + "?next=https://evil.example/",  # the link, extended
            EVIL,
        ],
    )
    def test_an_address_that_is_not_a_link_of_the_email_is_refused(
        self, anon_client, sent_before_signing, address
    ):
        outbox, tracking_id = sent_before_signing(PARTNER)

        response = click(anon_client, tracking_id, address)

        assert response.status_code == 404
        assert clicks() == []

    def test_a_link_of_one_email_does_not_open_under_another_emails_id(
        self, anon_client, sent_before_signing
    ):
        sent_before_signing(PARTNER)
        _other, other_id = sent_before_signing("https://partner.example.com/other/")

        response = click(anon_client, other_id, PARTNER)

        assert response.status_code == 404
        assert clicks() == []

    def test_a_link_of_an_email_does_not_open_under_another_id_of_that_email(
        self, anon_client, sent_before_signing
    ):
        """The whole tracking id is part of the link, not just the email it names."""
        _outbox, tracking_id = sent_before_signing(PARTNER)
        suffix = "0" * 16 if not tracking_id.endswith("0" * 16) else "1" * 16
        same_email_other_id = f"{tracking_id[:-16]}{suffix}"

        response = click(anon_client, same_email_other_id, PARTNER)

        assert response.status_code == 404
        assert clicks() == []


# ---------------------------------------------------------------------------
# Links the store did not make
# ---------------------------------------------------------------------------


OFF_SITE = [
    EVIL,
    "http://evil.example/",
    "//evil.example",
    "//evil.example/path",
    "/\\evil.example",
    "\\\\evil.example",
    "https:evil.example",
    f"https://{STORE}.evil.example/",
    f"https://{STORE}@evil.example/",
    "javascript:alert(1)",
    "JavaScript:alert(document.domain)",
    "data:text/html,<script>alert(1)</script>",
]


class TestLinksTheStoreDidNotMake:
    @pytest.mark.parametrize("address", OFF_SITE)
    def test_an_address_off_the_store_that_is_not_in_the_email_is_refused(
        self, anon_client, sent_before_signing, address
    ):
        _outbox, tracking_id = sent_before_signing(PARTNER)

        response = click(anon_client, tracking_id, address)

        assert response.status_code == 404
        assert clicks() == []

    def test_encoded_slashes_do_not_lead_off_the_store(self, anon_client, sent_before_signing):
        _outbox, tracking_id = sent_before_signing(PARTNER)
        path = reverse("email_tracking:track_click", args=[tracking_id])

        response = anon_client.get(f"{path}?url=/%2F%2Fevil.example")

        assert response.status_code == 404
        assert clicks() == []

    def test_an_address_encoded_twice_stays_a_page_of_the_store(
        self, anon_client, sent_before_signing
    ):
        """The address is decoded once, so ``%2F`` stays part of a path of the store."""
        outbox, tracking_id = sent_before_signing(PARTNER)

        response = click(anon_client, tracking_id, "/%2F%2Fevil.example")

        assert response.status_code == 302
        assert response["Location"] == "/%2F%2Fevil.example"
        assert urlsplit(urljoin(f"http://{STORE}/", response["Location"])).hostname == STORE
        assert clicks() == []

    @pytest.mark.parametrize(
        "wrong",
        ["forged", "for another address", "for another email", "with another key", "cut short"],
    )
    def test_a_wrong_signature_does_not_open_an_address_off_the_store(
        self, anon_client, sent_before_signing, wrong
    ):
        _outbox, tracking_id = sent_before_signing(PARTNER)
        _other, other_id = sent_before_signing(PARTNER)
        service = TrackingService()
        signature = {
            "forged": "0" * 20,
            "for another address": service.click_signature(tracking_id, PARTNER),
            "for another email": service.click_signature(other_id, EVIL),
            "with another key": service.click_signature(
                tracking_id, EVIL, secret="not-the-key-of-this-store"
            ),
            "cut short": service.click_signature(tracking_id, EVIL)[:10],
        }[wrong]

        response = click(anon_client, tracking_id, EVIL, signature)

        assert response.status_code == 404
        assert clicks() == []

    def test_a_correct_signature_for_the_address_does_open_it(
        self, anon_client, sent_before_signing
    ):
        """The counterpart of the test above: what makes the difference is the signature."""
        outbox, tracking_id = sent_before_signing(PARTNER)
        signature = TrackingService().click_signature(tracking_id, EVIL)

        response = click(anon_client, tracking_id, EVIL, signature)

        assert (response.status_code, response["Location"]) == (302, EVIL)
        assert clicks(outbox) == [{"url": EVIL}]

    @pytest.mark.parametrize("address", ["javascript:alert(1)", "data:text/html,hi"])
    def test_a_signature_does_not_make_a_script_address_open(
        self, anon_client, sent_before_signing, address
    ):
        """The tracker never wraps such a link, so no signature for one is genuine."""
        _outbox, tracking_id = sent_before_signing(PARTNER)
        signature = TrackingService().click_signature(tracking_id, address)

        response = click(anon_client, tracking_id, address, signature)

        assert response.status_code == 404
        assert clicks() == []

    @pytest.mark.parametrize(
        "tracking_id",
        [
            "unknown",
            "not-a-tracking-id",
            "x" * 53,
            # Fixed values: a parametrised id must be the same on every test worker
            "0f1e2d3c-4b5a-4697-8877-665544332211-zzzzzzzzzzzzzzzz",
            "0f1e2d3c-4b5a-4697-8877-665544332211-aaaaaaaaaaaaaaa",
        ],
    )
    def test_an_unknown_or_garbage_id_does_not_open_an_address_off_the_store(
        self, anon_client, store, tracking_id
    ):
        if tracking_id == "unknown":
            tracking_id = unknown_tracking_id()

        response = click(anon_client, tracking_id, PARTNER)

        assert response.status_code == 404
        assert clicks() == []


# ---------------------------------------------------------------------------
# Hand-made links to a page of the store
# ---------------------------------------------------------------------------


class TestHandMadeLinksToTheStore:
    @pytest.mark.parametrize("address", ["/products/", f"http://{STORE}/sale/?a=1&b=2"])
    def test_a_store_page_with_an_unknown_id_opens_without_counting(
        self, anon_client, store, address
    ):
        response = click(anon_client, unknown_tracking_id(), address)

        assert (response.status_code, response["Location"]) == (302, address)
        assert not EmailEvent.objects.exists()

    def test_a_store_page_with_a_garbage_id_opens_without_counting(self, anon_client, store):
        response = click(anon_client, "not-a-tracking-id", "/products/")

        assert (response.status_code, response["Location"]) == (302, "/products/")
        assert not EmailEvent.objects.exists()

    def test_a_store_page_that_is_not_in_a_real_email_is_not_counted_for_it(
        self, anon_client, sent_before_signing
    ):
        outbox, tracking_id = sent_before_signing(PARTNER)

        response = click(anon_client, tracking_id, "/cart/")

        assert (response.status_code, response["Location"]) == (302, "/cart/")
        assert clicks(outbox) == []


# ---------------------------------------------------------------------------
# Emails with secrets
# ---------------------------------------------------------------------------


class TestEmailsWithSecrets:
    @pytest.mark.parametrize("template_type", ["password_reset", "order_confirmation"])
    @pytest.mark.parametrize("link", ["in the email", "signed"])
    def test_a_click_records_only_the_host(
        self, anon_client, sent_before_signing, template_type, link
    ):
        address = f"http://{STORE}/en/account/reset/abc/the-secret-token/?k=the-secret-key"
        if link == "in the email":
            outbox, tracking_id = sent_before_signing(address, template_type=template_type)
            signature = None
        else:
            outbox, tracking_id = sent_before_signing(template_type=template_type)
            signature = TrackingService().click_signature(tracking_id, address)

        response = click(anon_client, tracking_id, address, signature)

        assert (response.status_code, response["Location"]) == (302, address)
        assert clicks(outbox) == [{"host": STORE}]
        stored = json.dumps(clicks(outbox))
        assert "the-secret-token" not in stored and "the-secret-key" not in stored


# ---------------------------------------------------------------------------
# A new secret key
# ---------------------------------------------------------------------------


NEW_KEY = "a-new-secret-key-for-this-store-" + "k" * 32


class TestANewSecretKey:
    def test_a_signed_link_still_opens_and_counts_after_the_key_changes(self, anon_client, send):
        outbox = send(f'<a href="{PARTNER}">Offer</a>')
        [link] = counted_links(outbox)

        with override_settings(SECRET_KEY=NEW_KEY, SECRET_KEY_FALLBACKS=[]):
            response = open_link(anon_client, link)

        assert (response.status_code, response["Location"]) == (302, PARTNER)
        assert clicks(outbox) == [{"url": PARTNER}]

    def test_after_the_key_changes_the_link_is_proved_by_the_email_or_the_old_key(
        self, anon_client, send
    ):
        """Without the stored email, only a key the link was signed with opens it."""
        old_key = django_settings.SECRET_KEY
        outbox = send(f'<a href="{PARTNER}">Offer</a>')
        [link] = counted_links(outbox)
        EmailOutbox.objects.filter(pk=outbox.pk).update(html_body="<html><body></body></html>")

        with override_settings(SECRET_KEY=NEW_KEY, SECRET_KEY_FALLBACKS=[]):
            refused = open_link(anon_client, link)
        with override_settings(SECRET_KEY=NEW_KEY, SECRET_KEY_FALLBACKS=[old_key]):
            opened = open_link(anon_client, link)

        assert refused.status_code == 404
        assert (opened.status_code, opened["Location"]) == (302, PARTNER)
        assert clicks(outbox) == [{"url": PARTNER}]

    def test_a_signed_link_opens_after_its_email_is_deleted_without_counting(
        self, anon_client, send
    ):
        outbox = send(f'<a href="{PARTNER}">Offer</a>')
        [link] = counted_links(outbox)
        EmailOutbox.objects.filter(pk=outbox.pk).delete()

        response = open_link(anon_client, link)

        assert (response.status_code, response["Location"]) == (302, PARTNER)
        assert not EmailEvent.objects.exists()
