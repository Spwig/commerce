"""Public CDNs are allowed only on the pages that load from them.

The site-wide policy used to allow script from cdn.jsdelivr.net and
cdnjs.cloudflare.com on every page, for the code editor (email templates) and the
API docs. Anyone can publish a script on those CDNs, so markup injected into any
admin page could load one. Static files are served before the CSP middleware runs,
so document types among them get a sandbox policy of their own.
"""

import re
from wsgiref.headers import Headers

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from core.media_serving import MEDIA_DOCUMENT_CSP
from core.static_headers import STATIC_DOCUMENT_CSP, add_static_document_headers

CDNS = ("cdn.jsdelivr.net", "cdnjs.cloudflare.com")
MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"


def _directive(policy, name):
    for part in policy.split(";"):
        words = part.split()
        if words and words[0] == name:
            return words[1:]
    return None


@pytest.mark.parametrize("directive", ["script-src", "style-src", "font-src"])
def test_the_site_wide_policy_allows_no_public_cdn(directive):
    for policy in (settings.CONTENT_SECURITY_POLICY, settings.CONTENT_SECURITY_POLICY_REPORT_ONLY):
        sources = " ".join(str(source) for source in policy["DIRECTIVES"][directive])
        assert not [cdn for cdn in CDNS if cdn in sources]


def test_the_site_wide_policy_allows_no_base_element_and_no_plugins():
    directives = settings.CONTENT_SECURITY_POLICY["DIRECTIVES"]
    assert directives["base-uri"] == ["'none'"]
    assert directives["object-src"] == ["'none'"]


@pytest.fixture
def owner_client(db, site_settings):
    owner = get_user_model().objects.create_superuser("owner", "owner@test.invalid", "x")
    client = Client()
    client.force_login(owner, backend=MODEL_BACKEND)
    return client


@pytest.fixture
def email_template(db, site_settings):
    from tests.factories import EmailTemplateFactory

    return EmailTemplateFactory(
        template_type="order_confirmation",
        subject="Hello",
        html_content=(
            "<mjml><mj-body><mj-section><mj-column><mj-text>Hi</mj-text>"
            "</mj-column></mj-section></mj-body></mjml>"
        ),
        text_content="Hi",
    )


def test_the_email_template_editor_may_load_its_editor_from_the_cdn(owner_client, email_template):
    response = owner_client.get(reverse("email_system:template_edit", args=[email_template.pk]))

    assert response.status_code == 200
    policy = response["Content-Security-Policy"]
    assert "https://cdnjs.cloudflare.com" in _directive(policy, "script-src")
    assert "cdn.jsdelivr.net" not in policy
    # The live preview frame shows staff-written HTML: sandboxed in the markup too.
    assert re.search(r'<iframe[^>]*id="preview-iframe"[^>]*\ssandbox\s', response.content.decode())


def test_other_admin_pages_may_not_load_from_a_cdn(owner_client):
    response = owner_client.get(reverse("email_system:template_list"))

    policy = response["Content-Security-Policy"]
    assert not [cdn for cdn in CDNS if cdn in policy]


def test_the_email_template_preview_is_sandboxed(owner_client, email_template):
    response = owner_client.get(
        reverse("email_system:template_preview_html", args=[email_template.pk])
    )

    policy = response["Content-Security-Policy"]
    assert "sandbox" in [part.strip() for part in policy.split(";")]
    assert _directive(policy, "frame-ancestors") == ["'self'"]


def test_an_email_template_preview_error_is_escaped(owner_client, email_template):
    email_template.html_content = "<mjml>{% <script>alert(1)</script> %}</mjml>"
    email_template.save()

    response = owner_client.get(
        reverse("email_system:template_preview_html", args=[email_template.pk])
    )

    assert b"<script>alert(1)</script>" not in response.content


@pytest.mark.parametrize("name", ["redoc", "swagger-ui"])
def test_the_api_docs_may_load_from_their_cdn(owner_client, name):
    response = owner_client.get(reverse(name))

    assert response.status_code == 200
    assert "https://cdn.jsdelivr.net" in _directive(
        response["Content-Security-Policy"], "script-src"
    )


@pytest.mark.parametrize(
    "url",
    [
        "/static/design/themes/x/current/theme/page.html",
        "/static/design/themes/x/current/theme/page.HTM",
        "/static/utilities/y/current/icon.abc123.svg",
        "/static/payment_provider/z/current/feed.xml",
    ],
)
def test_static_documents_are_sandboxed(url):
    headers = Headers([])

    add_static_document_headers(headers, "/unused", url)

    assert headers["Content-Security-Policy"] == STATIC_DOCUMENT_CSP
    assert headers["X-Content-Type-Options"] == "nosniff"


@pytest.mark.parametrize(
    "url,content_type",
    [
        ("/static/x/feed.rss", "application/rss+xml"),
        ("/static/x/feed.atom", "application/atom+xml"),
        ("/static/x/places.kml", "application/vnd.google-earth.kml+xml"),
        ("/static/x/list.xspf", "application/xspf+xml"),
        ("/static/x/page.xhtml", "application/xhtml+xml"),
        ("/static/x/no-extension", "text/html; charset=utf-8"),
    ],
)
def test_static_files_served_as_html_or_xml_are_sandboxed(url, content_type):
    headers = Headers([("Content-Type", content_type)])

    add_static_document_headers(headers, "/unused", url)

    assert headers["Content-Security-Policy"] == STATIC_DOCUMENT_CSP


@pytest.mark.parametrize(
    "url,content_type",
    [
        ("/static/core/admin/js/admin-utils.js", "text/javascript; charset=utf-8"),
        ("/static/design/themes/x/a.css", "text/css; charset=utf-8"),
        ("/static/design/themes/x/tokens.json", "application/json"),
        ("/static/design/themes/x/preview.webp", "image/webp"),
    ],
)
def test_static_scripts_and_styles_keep_working(url, content_type):
    headers = Headers([("Content-Type", content_type)])

    add_static_document_headers(headers, "/unused", url)

    assert headers["Content-Security-Policy"] is None
    assert headers["X-Content-Type-Options"] == "nosniff"


def test_static_and_uploaded_documents_get_the_same_policy():
    assert STATIC_DOCUMENT_CSP == MEDIA_DOCUMENT_CSP
    assert settings.WHITENOISE_ADD_HEADERS_FUNCTION is add_static_document_headers


@pytest.mark.parametrize("cdn", ["cdn.jsdelivr.net", "cdnjs.cloudflare.com", "unpkg.com"])
def test_merchant_content_may_not_load_from_a_public_script_cdn(cdn):
    from design.content_sanitizer import ContentSanitizer

    assert ContentSanitizer(tier="B").sanitize_url(f"https://{cdn}/x/y/p.js") is None


def test_the_affiliate_portal_strings_reach_its_script_as_json(db, site_settings):
    """The strings sit in a json_script island, so a quote or "</script>" in one stays text."""
    import json

    from affiliate.views import affiliate_portal_strings

    user = get_user_model().objects.create_user("visitor", "visitor@test.invalid", "x")
    client = Client()
    client.force_login(user, backend=MODEL_BACKEND)

    response = client.get(reverse("affiliate:portal"))

    assert response.status_code == 200
    island = re.search(
        r'<script id="affiliate-portal-i18n" type="application/json">(.*?)</script>',
        response.content.decode(),
        re.S,
    )
    assert island, "the portal's string island is missing"
    assert json.loads(island.group(1)) == {k: str(v) for k, v in affiliate_portal_strings().items()}
