"""Only real links are counted: the href of an <a> tag, the one a browser follows.

The click wrapper used to rewrite every ``href="..."`` in the HTML, so the web font
stylesheet in the head of every MJML email (<link href>) was loaded through the click
redirect and counted whenever a mail app opened the email, and text that merely read like
a link was wrapped too. Now only the first quoted href of an <a> tag is rewritten, and
everything else in the HTML stays exactly as it was.
"""

import re
from html.parser import HTMLParser
from unittest import mock

import pytest

from email_system.models import EmailTemplate
from email_system.services.template_renderer import TemplateRenderer
from email_system.services.tracking_service import TrackingService
from tests.factories import EmailAccountFactory, EmailOutboxFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.email_system]

STORE = "testserver"
FONTS = "https://fonts.googleapis.com/css?family=Ubuntu:300,400,500,700"


@pytest.fixture
def store(db, settings, site_settings):
    from django.contrib.sites.models import Site

    settings.SITE_URL = f"http://{STORE}"
    site, _ = Site.objects.update_or_create(pk=1, defaults={"domain": STORE, "name": "Test"})
    return site


@pytest.fixture
def outbox(store):
    return EmailOutboxFactory(
        site=store, account=EmailAccountFactory(site=store), template_type="newsletter"
    )


def tracked(outbox, body, *, campaign=True):
    """The body with click tracking, as a campaign (every link counted) or a template email."""
    return TrackingService().add_tracking(body, str(outbox.pk), count_offsite_links=campaign)


class _Elements(HTMLParser):
    def __init__(self, body):
        super().__init__(convert_charrefs=True)
        self.elements = []
        self.feed(body)

    def handle_starttag(self, tag, attrs):
        # A browser keeps the first of two attributes of the same name
        first = {}
        for name, value in attrs:
            first.setdefault(name, value)
        self.elements.append((tag, first))

    handle_startendtag = handle_starttag

    def first(self, tag, **match):
        return next(
            attrs
            for name, attrs in self.elements
            if name == tag and all(attrs.get(k) == v for k, v in match.items())
        )


# The body of an email: one real link, and every other place an href can appear
BODY = (
    "<html><head>"
    f'<link href="{FONTS}" rel="stylesheet" type="text/css">'
    "</head><body>"
    '<map name="m"><area shape="rect" coords="0,0,10,10" href="https://partner.example.com/area/"></map>'
    '<img src="https://partner.example.com/p.png" alt=\'see href="https://evil.example/in-alt"\'>'
    f'<a title=\'Hi href="https://evil.example/in-title"\' href="http://{STORE}/real/">Real</a>'
    '<p>Visit href="https://evil.example/in-text" today</p>'
    "</body></html>"
)


@pytest.mark.parametrize("campaign", [True, False], ids=["campaign", "template email"])
def test_only_the_href_of_a_link_is_rewritten(outbox, campaign):
    out = tracked(outbox, BODY, campaign=campaign)

    assert "/track/click/" in _Elements(out).first("a")["href"]
    # Put the link's address and the open pixel back: the rest is exactly as written
    restored = re.sub(r'<img src="[^"]*/track/open/[^"]*"[^>]*/>', "", out)
    restored = re.sub(
        r'href="http://testserver/email/track/click/[^"]*"',
        f'href="http://{STORE}/real/"',
        restored,
    )
    assert restored == BODY


def test_the_web_font_stylesheet_is_not_counted(outbox):
    out = tracked(outbox, BODY)

    assert f'<link href="{FONTS}"' in out
    assert _Elements(out).first("link")["href"] == FONTS


def test_an_image_map_area_is_not_counted(outbox):
    out = tracked(outbox, BODY)

    assert _Elements(out).first("area")["href"] == "https://partner.example.com/area/"


def test_an_href_written_inside_another_attribute_is_not_counted(outbox):
    out = tracked(outbox, BODY)
    page = _Elements(out)

    assert page.first("img")["alt"] == 'see href="https://evil.example/in-alt"'
    assert page.first("a")["title"] == 'Hi href="https://evil.example/in-title"'
    assert not [address for address in _counted(out) if "evil.example" in address]


def test_text_that_reads_like_a_link_is_not_counted(outbox):
    out = tracked(outbox, BODY)

    assert '<p>Visit href="https://evil.example/in-text" today</p>' in out


def test_the_real_link_is_counted_and_signed(outbox):
    out = tracked(outbox, BODY)

    href = _Elements(out).first("a")["href"]
    assert "/track/click/" in href and "&s=" in href
    assert [address.split("?")[0] for address in _counted(out)] == [f"http://{STORE}/real/"]


@pytest.mark.parametrize(
    "tag",
    [
        '<a href="https://partner.example.com/first/" href="https://evil.example/second/">x</a>',
        "<a data-note='x' href='https://partner.example.com/first/'>x</a>",
    ],
    ids=["two hrefs", "single quotes"],
)
def test_the_first_quoted_href_of_a_link_is_the_one_counted(outbox, tag):
    out = tracked(outbox, f"<body>{tag}</body>")

    counted = _counted(out)
    assert counted == ["https://partner.example.com/first/"]
    assert "https://evil.example/second/" not in counted


def test_a_template_email_does_not_count_its_web_font(store):
    """Through the renderer: MJML puts a Google Fonts stylesheet in every email's head."""
    outbox = EmailOutboxFactory(
        site=store, account=EmailAccountFactory(site=store), template_type="cart_abandoned_1h"
    )
    renderer = TemplateRenderer()
    renderer.theme_service = mock.Mock(generate_theme_css=lambda: "", get_email_context=lambda: {})
    template = EmailTemplate(
        template_type="cart_abandoned_1h",
        subject="Hi",
        html_content=(
            "<mjml><mj-body><mj-section><mj-column>"
            f'<mj-button href="http://{STORE}/cart/">Back to your cart</mj-button>'
            "</mj-column></mj-section></mj-body></mjml>"
        ),
        text_content="Hi",
    )
    _subject, body, _text = renderer.render_template(
        template, {"shop_url": f"http://{STORE}"}, email_outbox_id=str(outbox.pk)
    )
    page = _Elements(body)

    stylesheets = [
        attrs["href"] for tag, attrs in page.elements if tag == "link" and "href" in attrs
    ]
    assert stylesheets, "the email loads a web font"
    assert not [href for href in stylesheets if "/track/click/" in href]
    assert _counted(body) == [f"http://{STORE}/cart/" + _UTM]


_UTM = "?utm_source=email&utm_medium=email&utm_campaign=cart_abandoned_1h"


def _counted(body):
    """The address behind every counted link of the body."""
    from urllib.parse import parse_qs, urlsplit

    page = _Elements(body)
    return [
        parse_qs(urlsplit(attrs["href"]).query)["url"][0]
        for tag, attrs in page.elements
        if "/track/click/" in attrs.get("href", "")
    ]
