"""Campaign emails: links are counted and signed, and personal values stay text.

A campaign counts its links to the store and to the other sites it links to itself. A
subscriber's own value inside a link (``href="/[[first_name]]"``) can't make it point to
another site and still be counted: a counted link is signed to open where it points, so
that would make the store's click address a redirect to anywhere. Here the campaign is
compiled by the real MJML step and queued by ``send_campaign_to_subscriber``; the HTML
is read as a mail client would, with ``html.parser``.
"""

from html.parser import HTMLParser
from unittest import mock
from urllib.parse import parse_qs, urlsplit

from django.test import Client

from email_marketing.block_registry import _safe_url
from email_marketing.models import Campaign
from email_marketing.services.campaigns import send_campaign_to_subscriber
from email_system.models import EmailEvent, EmailOutbox

from .base import MarketingTestCase

PARTNER = "https://partner.example.com/offer/?a=1&b=2"
PHOTO = "https://example.com/static/photo.png"

HOSTILE_NAMES = [
    'Eve" onmouseover="alert(1)',
    '"><a href="https://evil.example/">x</a>',
    "O'Brien \"Bob\" <b> & 'q'",
]


class _Page(HTMLParser):
    def __init__(self, body):
        super().__init__(convert_charrefs=True)
        self.elements = []
        self.text = []
        self.feed(body)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, attrs))

    handle_startendtag = handle_starttag

    def handle_data(self, data):
        self.text.append(data)

    def all(self, tag):
        return [dict(attrs) for name, attrs in self.elements if name == tag]

    def reading(self):
        return " ".join("".join(self.text).split())


class CampaignLinkTests(MarketingTestCase):
    def setUp(self):
        super().setUp()
        # Deliver whatever the sandbox state of the host, so the email is queued and tracked
        patcher = mock.patch(
            "core.sandbox.email_guard.sandbox_filter_recipient",
            side_effect=lambda to_email: ("send", to_email),
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        self.client = Client()

    def send(self, subscriber, *components):
        campaign = Campaign.objects.create(
            site=self.site,
            name="Spring",
            subject="Spring",
            message_type="newsletter",
            html_content=(
                "<mjml><mj-body><mj-section><mj-column>"
                + "".join(components)
                + "</mj-column></mj-section></mj-body></mjml>"
            ),
            from_account=self.account,
            status=Campaign.STATUS_DRAFT,
        )
        result = send_campaign_to_subscriber(campaign, subscriber)
        self.assertTrue(result["queued"], result)
        return EmailOutbox.objects.get(pk=result["outbox_id"])

    def test_a_campaign_link_to_another_site_is_counted_signed_and_opens(self):
        sub = self.make_anon_emailable("reader@example.com")
        outbox = self.send(
            sub,
            '<mj-button href="https://partner.example.com/offer/?a=1&amp;b=2">Offer</mj-button>',
        )
        counted = [
            a["href"]
            for a in _Page(outbox.html_body).all("a")
            if "/track/click/" in a["href"]
            and parse_qs(urlsplit(a["href"]).query)["url"] == [PARTNER]
        ]
        self.assertEqual(len(counted), 1, "the link to the other site is counted")
        query = parse_qs(urlsplit(counted[0]).query)
        self.assertTrue(query.get("s"), "and signed")

        parts = urlsplit(counted[0])
        response = self.client.get(f"{parts.path}?{parts.query}")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], PARTNER)
        clicks = EmailEvent.objects.filter(email=outbox, event_type="clicked")
        self.assertEqual([c.event_data for c in clicks], [{"url": PARTNER}])

    def test_a_subscriber_name_in_a_campaign_adds_no_attribute_or_element(self):
        for index, name in enumerate(HOSTILE_NAMES):
            with self.subTest(name=name):
                sub = self.make_anon_emailable(f"reader{index}@example.com")
                sub.first_name = name
                sub.save(update_fields=["first_name"])

                page = _Page(
                    self.send(
                        sub,
                        f'<mj-image src="{PHOTO}" alt="[[first_name]]"'
                        ' title="Say &quot;hi&quot; &amp; wave" />',
                        "<mj-text>Hi [[first_name]], spring is here.</mj-text>",
                    ).html_body
                )

                for tag, attrs in page.elements:
                    names = [attr for attr, _value in attrs]
                    self.assertFalse([a for a in names if a.startswith("on")], (tag, attrs))
                    self.assertEqual(len(names), len(set(names)), tag)
                self.assertFalse(page.all("b"))
                self.assertFalse([a for a in page.all("a") if "evil.example" in a.get("href", "")])
                [photo] = [img for img in page.all("img") if img.get("src") == PHOTO]
                self.assertEqual(photo["alt"], name)
                self.assertEqual(photo["title"], 'Say "hi" & wave')
                self.assertIn(f"Hi {name}, spring is here.", page.reading())

    def counted_urls(self, outbox):
        """The addresses the counted links of an email open, by the click redirect."""
        return [
            parse_qs(urlsplit(a["href"]).query)["url"][0]
            for a in _Page(outbox.html_body).all("a")
            if "/track/click/" in a.get("href", "")
        ]

    def test_a_subscriber_value_that_sends_a_link_to_another_site_is_not_signed(self):
        hostile = {
            "/evil.example/steal": '<mj-button href="/[[first_name]]">Shop</mj-button>',
            "evil.example": '<mj-button href="https://[[first_name]]/">Shop</mj-button>',
            "\\evil.example": '<mj-button href="/[[first_name]]">Shop</mj-button>',
        }
        for index, (name, component) in enumerate(hostile.items()):
            with self.subTest(name=name):
                sub = self.make_anon_emailable(f"hostile{index}@example.com")
                sub.first_name = name
                sub.save(update_fields=["first_name"])

                outbox = self.send(
                    sub,
                    component,
                    '<mj-button href="https://partner.example.com/offer/?a=1&amp;b=2">'
                    "Offer</mj-button>",
                    '<mj-button href="https://example.com/sale/">Sale</mj-button>',
                )

                counted = self.counted_urls(outbox)
                self.assertFalse([u for u in counted if "evil.example" in u], counted)
                self.assertIn(PARTNER, counted, "the campaign's own links are still counted")
                self.assertIn("https://example.com/sale/", [u.split("?")[0] for u in counted])

    def test_a_subscriber_value_inside_a_link_to_a_site_the_campaign_names_is_counted(self):
        sub = self.make_anon_emailable("named@example.com")
        sub.first_name = "Ann"
        sub.save(update_fields=["first_name"])

        outbox = self.send(
            sub, '<mj-button href="https://partner.example.com/hi/[[first_name]]">Hi</mj-button>'
        )

        self.assertIn("https://partner.example.com/hi/Ann", self.counted_urls(outbox))


class SafeUrlTests(MarketingTestCase):
    def test_a_path_on_the_store_is_kept(self):
        for value in ("/", "/sale/", "/en/products/?page=2", "#top"):
            with self.subTest(value=value):
                self.assertEqual(_safe_url(value), value)

    def test_an_address_that_leads_to_another_site_without_a_scheme_is_refused(self):
        for value in ("//evil.example/", "/\\evil.example/", "/\t/evil.example/", "/\n\\evil"):
            with self.subTest(value=value):
                self.assertEqual(_safe_url(value), "")
