"""Every MJML compile keeps escaped values escaped.

MJML decodes a component's attributes once and writes them out as they are, so an escaped
quote in a value (a customer's name, or a quote a template author wrote) would end the
attribute in the HTML. ``compile_mjml`` protects them, and every path that compiles MJML
goes through it: the template renderer, the campaign render, the campaign builder preview,
the template editor's preview and check, and the template preview pages.
"""

from html.parser import HTMLParser
from unittest import mock

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from email_marketing.models import Campaign, CampaignBlock
from email_marketing.services.campaigns import _render_mjml
from email_system.models import EmailTemplate
from email_system.services.mjml_compiler import compile_mjml
from email_system.services.template_renderer import TemplateRenderer
from email_system.tests import test_mjml_compiler as guard
from tests.factories import EmailTemplateFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.email_system]

PHOTO = "https://example.com/photo.png"
# What an author writes, or autoescape makes of a customer's  x" onmouseover="alert(1)
ESCAPED = "x&quot; onmouseover=&quot;alert(1)"
READS = 'x" onmouseover="alert(1)'


def mjml(*components, head=""):
    return (
        f"<mjml>{head}<mj-body><mj-section><mj-column>"
        + "".join(components)
        + "</mj-column></mj-section></mj-body></mjml>"
    )


SOURCE = mjml(f'<mj-image src="{PHOTO}" alt="{ESCAPED}" />', "<mj-text>Hello</mj-text>")


class _Page(HTMLParser):
    def __init__(self, body):
        super().__init__(convert_charrefs=True)
        self.elements = []
        self.feed(body)

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, attrs))

    handle_startendtag = handle_starttag


def assert_value_stays_in_its_attribute(html):
    page = _Page(html)
    handlers = [
        (tag, name) for tag, attrs in page.elements for name, _ in attrs if name.startswith("on")
    ]
    assert handlers == []
    [photo] = [dict(attrs) for tag, attrs in page.elements if dict(attrs).get("src") == PHOTO]
    assert photo["alt"] == READS


@pytest.fixture
def owner(db, site_settings, django_site):
    user = get_user_model().objects.create_superuser(
        "compile-owner", "compile-owner@staff.test.invalid", "not-a-real-password"
    )
    client = Client()
    client.force_login(user, backend="django.contrib.auth.backends.ModelBackend")
    return client


# ---------------------------------------------------------------------------
# Each path
# ---------------------------------------------------------------------------


def test_the_template_renderer(site_settings, django_site):
    renderer = TemplateRenderer()
    renderer.theme_service = mock.Mock(generate_theme_css=lambda: "", get_email_context=lambda: {})
    template = EmailTemplate(
        template_type="order_shipped", subject="Hi", html_content=SOURCE, text_content="Hi"
    )

    _subject, html, _text = renderer.render_template(template, {}, enable_tracking=False)

    assert_value_stays_in_its_attribute(html)


def test_the_campaign_render():
    assert_value_stays_in_its_attribute(_render_mjml(SOURCE))


def test_the_campaign_builder_preview(owner, django_site):
    campaign = Campaign.objects.create(
        site=django_site, name="Spring", subject="Spring", message_type="newsletter"
    )
    CampaignBlock.objects.create(
        campaign=campaign, block_type="image", content={"src": PHOTO, "alt": READS}, order=0
    )

    response = owner.get(reverse("email_marketing_api:preview_campaign", args=[campaign.id]))

    assert response.status_code == 200
    assert_value_stays_in_its_attribute(response.json()["html"])


def test_the_template_editors_live_preview(owner):
    response = owner.post(
        reverse("email_system:preview_render"),
        data={"mjml_content": SOURCE},
        content_type="application/json",
        HTTP_X_REQUESTED_WITH="XMLHttpRequest",
    )

    assert response.status_code == 200
    assert_value_stays_in_its_attribute(response.json()["html"])


def test_the_template_preview_pages(owner):
    template = EmailTemplateFactory(template_type="order_shipped", html_content=SOURCE)

    page = owner.get(reverse("email_system:template_preview", args=[template.pk]))
    raw = owner.get(reverse("email_system:template_preview_html", args=[template.pk]))

    assert page.status_code == 200 and raw.status_code == 200
    assert_value_stays_in_its_attribute(page.context["html_body"])
    assert_value_stays_in_its_attribute(raw.content.decode())


# ---------------------------------------------------------------------------
# What is protected, and what is left for MJML to read
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "image",
    [
        f'<mj-image src="{PHOTO}" alt={ESCAPED.replace(" ", "")} />',
        f'<mj-image src="{PHOTO}"alt="{ESCAPED}" />',
        f"<mj-image src='{PHOTO}' alt='x&#x27; onmouseover=&#x27;alert(1)' />",
    ],
    ids=["a value without quotes", "attributes without a space", "single quotes"],
)
def test_a_tag_that_does_not_read_cleanly_is_protected_as_a_whole(image):
    page = _Page(compile_mjml(mjml(image))["html"])

    handlers = [name for tag, attrs in page.elements for name, _ in attrs if name.startswith("on")]
    assert handlers == []
    [photo] = [dict(attrs) for tag, attrs in page.elements if dict(attrs).get("src") == PHOTO]
    assert "onmouseover" in photo["alt"], "the value is still the image's alt text"


SELECTOR_HEAD = (
    "<mj-head><mj-html-attributes>"
    '<mj-selector path=".custom &gt; div">'
    '<mj-html-attribute name="data-id">42</mj-html-attribute>'
    "</mj-selector></mj-html-attributes></mj-head>"
)


def test_an_mj_selector_path_still_selects():
    html = compile_mjml(mjml('<mj-text css-class="custom">Hi</mj-text>', head=SELECTOR_HEAD))[
        "html"
    ]

    assert [attrs for tag, attrs in _Page(html).elements if ("data-id", "42") in attrs]


def test_a_template_with_an_mj_selector_can_still_be_saved(owner):
    template = EmailTemplateFactory(template_type="order_shipped", is_system=False)
    source = mjml('<mj-text css-class="custom">Hi</mj-text>', head=SELECTOR_HEAD)

    response = owner.post(
        reverse("email_system:template_edit", args=[template.pk]),
        {"subject": "Shipped", "html_content": source, "text_content": "Hi"},
        HTTP_X_REQUESTED_WITH="XMLHttpRequest",
    )

    assert response.status_code == 200, response.content
    template.refresh_from_db()
    assert template.html_content == source


# ---------------------------------------------------------------------------
# The guard that keeps every compile on this path
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "source",
    [
        "from mjml.mjml2html import mjml_to_html\n",
        "from mjml.mjml2html import mjml_to_html as render\n",
        "from mjml import mjml2html\n",
        "import mjml\n",
        "def build(source):\n    import mjml.mjml2html as compiler\n    return compiler\n",
    ],
    ids=["direct import", "renamed", "submodule", "package", "inside a function"],
)
def test_the_guard_fails_for_a_module_that_compiles_mjml_itself(tmp_path, settings, source):
    (tmp_path / guard.COMPILER_MODULE).parent.mkdir(parents=True)
    (tmp_path / guard.COMPILER_MODULE).write_text("from mjml.mjml2html import mjml_to_html\n")
    (tmp_path / "shop_app").mkdir()
    (tmp_path / "shop_app" / "emails.py").write_text(source)
    settings.BASE_DIR = tmp_path

    with pytest.raises(AssertionError, match="shop_app/emails.py"):
        guard.test_no_module_compiles_mjml_other_than_through_compile_mjml()


def test_the_guard_passes_for_a_module_that_uses_compile_mjml(tmp_path, settings):
    (tmp_path / guard.COMPILER_MODULE).parent.mkdir(parents=True)
    (tmp_path / guard.COMPILER_MODULE).write_text("from mjml.mjml2html import mjml_to_html\n")
    (tmp_path / "shop_app").mkdir()
    (tmp_path / "shop_app" / "emails.py").write_text(
        "from email_system.services.mjml_compiler import compile_mjml\n"
    )
    settings.BASE_DIR = tmp_path

    guard.test_no_module_compiles_mjml_other_than_through_compile_mjml()
