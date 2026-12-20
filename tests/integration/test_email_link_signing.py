"""A store-signed link to another site exists only where the store wrote the link.

A counted link is signed to open wherever it points. In an email made from a template a
customer's own text, a name for one, can come out of the MJML step reading like a link, so
those emails count only links to the store and leave links to other sites as written.
Campaign emails, whose every link the merchant wrote, still count all links (see
``email_marketing/tests/test_campaign_link_signing.py``). A link of an email sent before
links were signed opens only when it is the address of a real link in that email.
"""

import html
import re
from datetime import timedelta
from html.parser import HTMLParser
from unittest import mock
from urllib.parse import parse_qs, quote, unquote, urlsplit

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from email_system.models import EmailEvent, EmailTemplate
from email_system.services.template_renderer import TemplateRenderer
from email_system.services.tracking_service import TrackingService
from tests.factories import EmailAccountFactory, EmailOutboxFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.email_system]

STORE = "testserver"
PARTNER = "https://partner.example.com/offer/?a=1&b=2"

# Counted template emails: their links are wrapped to count clicks
COUNTED_TEMPLATE_TYPES = ["blog_subscriber_welcome", "cart_abandoned_1h"]

# A customer's name that reads like a link once the MJML step has decoded its quotes
LINK_SHAPED_NAMES = [
    'href="https://evil.example/x"',
    "' href='https://evil.example/x",
    '"><a href="https://evil.example/x">x</a>',
    'Eve" href="https://evil.example/x',
]

_TRACKED = re.compile(r"/email/track/click/[^\s\"'<>/]+/\?url=[^&\s\"'<>]+(?:&s=[0-9a-f]+)?")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


@pytest.fixture
def store(db, settings, site_settings):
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
def render(store):
    """Factory: render an MJML template as the store sends it, and store the email."""
    account = EmailAccountFactory(site=store)

    def _render(mjml, template_type, **context):
        outbox = EmailOutboxFactory(site=store, account=account, template_type=template_type)
        renderer = TemplateRenderer()
        renderer.theme_service = mock.Mock(
            generate_theme_css=lambda: "", get_email_context=lambda: {}
        )
        template = EmailTemplate(
            template_type=template_type,
            subject="Hello",
            html_content=mjml,
            text_content="Hello",
        )
        _subject, body, _text = renderer.render_template(
            template, {"shop_url": f"http://{STORE}", **context}, email_outbox_id=str(outbox.pk)
        )
        outbox.html_body = body
        outbox.save(update_fields=["html_body"])
        return outbox

    return _render


def mjml(*components):
    return (
        "<mjml><mj-body><mj-section><mj-column>"
        + "".join(components)
        + "</mj-column></mj-section></mj-body></mjml>"
    )


class _Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.hrefs.extend(value for name, value in attrs if name == "href")


def link_addresses(body):
    """The address of every real link in the email, as a mail client reads it."""
    parser = _Links()
    parser.feed(body)
    return parser.hrefs


def counted_target(link):
    return unquote(parse_qs(urlsplit(link).query)["url"][0])


def every_counted_address(body):
    """Every click address anywhere in the email, in a link or not."""
    return _TRACKED.findall(html.unescape(body))


def legacy_link(tracking_id, address):
    """A counted link as the store wrote it before links were signed."""
    path = reverse("email_tracking:track_click", args=[tracking_id])
    return f"http://{STORE}{path}?url={quote(address)}"


def click(client, tracking_id, address):
    return client.get(reverse("email_tracking:track_click", args=[tracking_id]), {"url": address})


# ---------------------------------------------------------------------------
# Emails made from a template
# ---------------------------------------------------------------------------


class TestTemplateEmails:
    @pytest.mark.parametrize("template_type", COUNTED_TEMPLATE_TYPES)
    def test_a_link_to_another_site_stays_as_written(self, render, template_type):
        outbox = render(
            mjml(
                '<mj-button href="https://partner.example.com/offer/?a=1&amp;b=2">Offer</mj-button>',
                f'<mj-button href="http://{STORE}/blog/">Blog</mj-button>',
            ),
            template_type,
        )
        addresses = link_addresses(outbox.html_body)

        assert PARTNER in addresses
        assert "https://spwig.com" in addresses, "the footer link to another site is not counted"
        counted = [a for a in addresses if "/track/click/" in a]
        assert [urlsplit(counted_target(a)).hostname for a in counted] == [STORE]

    @pytest.mark.parametrize("template_type", COUNTED_TEMPLATE_TYPES)
    def test_a_link_to_the_store_is_counted_signed_and_opens(
        self, render, anon_client, template_type
    ):
        outbox = render(
            mjml(f'<mj-button href="http://{STORE}/blog/">Blog</mj-button>'), template_type
        )
        [link] = [a for a in link_addresses(outbox.html_body) if "/track/click/" in a]
        assert parse_qs(urlsplit(link).query)["s"], "the counted link is signed"

        parts = urlsplit(link)
        response = anon_client.get(f"{parts.path}?{parts.query}")

        assert response.status_code == 302
        landing = urlsplit(response["Location"])
        assert (landing.hostname, landing.path) == (STORE, "/blog/")
        assert EmailEvent.objects.filter(email=outbox, event_type="clicked").count() == 1

    @pytest.mark.parametrize("name", LINK_SHAPED_NAMES)
    @pytest.mark.parametrize("template_type", COUNTED_TEMPLATE_TYPES)
    def test_a_customer_name_never_becomes_a_signed_link_to_another_site(
        self, render, anon_client, template_type, name
    ):
        outbox = render(
            mjml(
                "<mj-text>Hi {{ customer_name }}, welcome.</mj-text>",
                f'<mj-image src="http://{STORE}/static/logo.png" alt="{{{{ customer_name }}}}"'
                f' title="{{{{ customer_name }}}}" href="http://{STORE}/blog/" />',
                f'<mj-button href="http://{STORE}/blog/">Read the blog</mj-button>',
            ),
            template_type,
            customer_name=name,
        )

        counted = every_counted_address(outbox.html_body)
        assert counted, "the store links of the email are counted"
        for address in counted:
            assert urlsplit(counted_target(address)).hostname == STORE
            response = anon_client.get(address)
            assert response.status_code in (302, 404)
            if response.status_code == 302:
                assert "evil.example" not in response["Location"]
        assert not [a for a in link_addresses(outbox.html_body) if "evil.example" in a]


# ---------------------------------------------------------------------------
# Emails sent before links were signed
# ---------------------------------------------------------------------------


@pytest.fixture
def sent_before_signing(store):
    """Factory: a stored email with ``body`` around links wrapped without a signature."""
    account = EmailAccountFactory(site=store)

    def _sent(make_body, template_type="blog_subscriber_welcome"):
        outbox = EmailOutboxFactory(site=store, account=account, template_type=template_type)
        tracking_id = TrackingService()._generate_tracking_id(str(outbox.pk))
        outbox.html_body = make_body(lambda address: legacy_link(tracking_id, address))
        outbox.save(update_fields=["html_body"])
        return outbox, tracking_id

    return _sent


def _email_with_text_links(wrap):
    """An email where a name came out as text reading like a counted link, next to a real one."""
    return (
        "<html><body>"
        f'<p>Hi href="{wrap("https://evil.example/in-text")}", welcome.</p>'
        f'<img src="http://{STORE}/logo.png" alt="Hi href="{wrap("https://evil.example/in-alt")}"">'
        f'<a href="{wrap(PARTNER)}">Hi href="{wrap("https://evil.example/in-link-text")}"</a>'
        "</body></html>"
    )


class TestEmailsSentBeforeLinksWereSigned:
    @pytest.mark.parametrize(
        "address",
        [
            "https://evil.example/in-text",
            "https://evil.example/in-alt",
            "https://evil.example/in-link-text",
        ],
    )
    def test_a_counted_address_that_is_only_text_in_the_email_is_refused(
        self, anon_client, sent_before_signing, address
    ):
        outbox, tracking_id = sent_before_signing(_email_with_text_links)
        assert quote(address) in outbox.html_body, "the address is in the stored email"

        response = click(anon_client, tracking_id, address)

        assert response.status_code == 404
        assert not EmailEvent.objects.filter(event_type="clicked").exists()

    def test_a_real_link_of_the_same_email_still_opens(self, anon_client, sent_before_signing):
        outbox, tracking_id = sent_before_signing(_email_with_text_links)

        response = click(anon_client, tracking_id, PARTNER)

        assert (response.status_code, response["Location"]) == (302, PARTNER)
        assert EmailEvent.objects.filter(email=outbox, event_type="clicked").count() == 1

    def test_a_counted_address_in_another_attribute_of_a_link_is_refused(
        self, anon_client, sent_before_signing
    ):
        address = "https://evil.example/in-link-title"

        def body(wrap):
            return f'<a href="{wrap(PARTNER)}" title="Hi href="{wrap(address)}"">Offer</a>'

        _outbox, tracking_id = sent_before_signing(body)

        response = click(anon_client, tracking_id, address)

        assert response.status_code == 404
