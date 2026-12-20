"""A customer's text in an MJML attribute stays inside that attribute.

MJML decodes the attributes of its components once and writes them out as they are, so
a value the template engine had escaped used to come out raw: a name such as
``Eve" onmouseover="..."`` in ``alt="{{ name }}"`` added an event handler, and
``"><a href=...>`` added a real link. The rendered HTML is read here as a mail client
would, with ``html.parser``. Campaign emails have the same tests in
``email_marketing/tests/test_campaign_link_signing.py``.
"""

from html.parser import HTMLParser
from unittest import mock
from urllib.parse import parse_qs, urlsplit

import pytest
from django.test import Client
from mjml.mjml2html import mjml_to_html

from email_system.models import EmailTemplate
from email_system.services.template_renderer import TemplateRenderer
from tests.factories import EmailAccountFactory, EmailOutboxFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.email_system]

STORE = "testserver"

HOSTILE_NAMES = [
    'Eve" onmouseover="alert(1)',
    '"><a href="https://evil.example/">x</a>',
    "O'Brien \"Bob\" <b> & 'q'",
]

LOGO = f"http://{STORE}/static/logo.png"
PRODUCTS = f"http://{STORE}/products/?a=1&amp;b=2"
CART = f"http://{STORE}/cart/?x=1&amp;y=2"

TEMPLATE = (
    "<mjml><mj-body><mj-section><mj-column>"
    f'<mj-image src="{LOGO}" alt="{{{{ name }}}}" title="{{{{ name }}}}" href="{PRODUCTS}" />'
    f'<mj-button href="{CART}">Hi {{{{ name }}}}</mj-button>'
    "<mj-text>Dear {{ name }}, thank you.</mj-text>"
    f'<mj-image src="http://{STORE}/static/wave.png" alt="Say &quot;hi&quot; &amp; wave" />'
    "</mj-column></mj-section></mj-body></mjml>"
)


class _Page(HTMLParser):
    """Every element of the body, with its attributes, and the text a reader sees."""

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

    def image(self, src):
        [image] = [attrs for attrs in self.all("img") if attrs.get("src") == src]
        return image

    def reading(self):
        return " ".join("".join(self.text).split())


@pytest.fixture
def store(db, settings, site_settings):
    from django.contrib.sites.models import Site

    settings.SITE_URL = f"http://{STORE}"
    site, _ = Site.objects.update_or_create(pk=1, defaults={"domain": STORE, "name": "Test"})
    return site


@pytest.fixture
def render(store):
    """Factory: an email made from ``TEMPLATE`` for a customer called ``name``."""
    account = EmailAccountFactory(site=store)

    def _render(name, *, tracking=False, template_type="blog_subscriber_welcome", source=TEMPLATE):
        outbox = EmailOutboxFactory(site=store, account=account, template_type=template_type)
        renderer = TemplateRenderer()
        renderer.theme_service = mock.Mock(
            generate_theme_css=lambda: "", get_email_context=lambda: {}
        )
        template = EmailTemplate(
            template_type=template_type, subject="Hi", html_content=source, text_content="Hi"
        )
        _subject, body, _text = renderer.render_template(
            template,
            {"name": name, "shop_url": f"http://{STORE}"},
            email_outbox_id=str(outbox.pk),
            enable_tracking=tracking,
        )
        return body

    return _render


@pytest.mark.parametrize("name", HOSTILE_NAMES)
def test_a_customer_value_in_an_mjml_attribute_adds_no_attribute_or_element(render, name):
    page = _Page(render(name))

    for tag, attrs in page.elements:
        names = [attr for attr, _value in attrs]
        assert not [attr for attr in names if attr.startswith("on")], (tag, attrs)
        assert len(names) == len(set(names)), f"an attribute repeats on <{tag}>"
    assert not page.all("b")
    assert {a["href"] for a in page.all("a")} == {
        "http://testserver/products/?a=1&b=2",
        "http://testserver/cart/?x=1&y=2",
        "https://spwig.com",
    }


@pytest.mark.parametrize("name", HOSTILE_NAMES)
def test_a_customer_value_reads_exactly_in_alt_title_and_text(render, name):
    page = _Page(render(name))

    logo = page.image(LOGO)
    assert logo["alt"] == name
    assert logo["title"] == name
    reading = page.reading()
    assert f"Hi {name}" in reading
    assert f"Dear {name}, thank you." in reading


def test_a_quote_the_template_wrote_in_an_attribute_stays_inside_it(render):
    page = _Page(render("Ann"))

    assert page.image(f"http://{STORE}/static/wave.png")["alt"] == 'Say "hi" & wave'


def test_template_links_written_with_amp_are_unchanged(render):
    """The same links as the MJML step wrote before customer values were protected."""
    body = render("Ann")
    unprotected = mjml_to_html(TEMPLATE.replace("{{ name }}", "Ann"))["html"]

    for address in ("http://testserver/products/?a=1&b=2", "http://testserver/cart/?x=1&y=2"):
        assert address in {a["href"] for a in _Page(body).all("a")}
        assert address in {a["href"] for a in _Page(unprotected).all("a")}
    assert "&amp;amp;" not in body


def test_a_counted_template_link_written_with_amp_opens_with_its_parameters(render):
    body = render("Ann", tracking=True)
    [counted] = [
        a["href"]
        for a in _Page(body).all("a")
        if "/track/click/" in a["href"] and "products" in a["href"]
    ]

    parts = urlsplit(counted)
    response = Client().get(f"{parts.path}?{parts.query}")

    assert response.status_code == 302
    landing = urlsplit(response["Location"])
    assert (landing.hostname, landing.path) == (STORE, "/products/")
    query = parse_qs(landing.query)
    assert (query["a"], query["b"]) == (["1"], ["2"])
