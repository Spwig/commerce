"""No page that compiles MJML reads a file of the server for an ``<mj-include>``.

``<mj-include path="…">`` made the MJML compiler read whichever file it named into the
email: a settings file with the store's keys, for anyone who could edit or preview a
template. Here each page that compiles MJML is given one, as staff with full Email access
and as the owner would send it: the template editor (the template and its translation),
the translation editor, the live preview, the template previews, the send itself and a
campaign. None of them saves it, and the file never comes back in a page or an email.
"""

import json

import pytest
from django.urls import reverse
from django.utils import translation
from mjml.mjml2html import mjml_to_html

from email_marketing.models import Campaign, Subscriber
from email_marketing.services.campaigns import send_campaign_to_subscriber
from email_system.models import EmailAccount, EmailOutbox, EmailTemplateTranslation
from email_system.services.email_sender import EmailSendingService
from tests.factories import EmailAccountFactory, EmailTemplateFactory
from tests.rbac.owner_mail import make_live_store

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work", "live_store", "store_account"),
]

MARKER = "wp27-server-file-canary-7f3a"
SAFE_MJML = (
    "<mjml><mj-body><mj-section><mj-column><mj-text>Back in stock: {{ product_name }}"
    "</mj-text></mj-column></mj-section></mj-body></mjml>"
)
INCLUDES = [
    '<mjml><mj-body><mj-include path="{path}" /></mj-body></mjml>',
    '<mjml><mj-head><mj-include path="{path}" type="css" /></mj-head><mj-body></mj-body></mjml>',
    '<mjml><mj-body><MJ-INCLUDE\n  path="{path}" type="html"></MJ-INCLUDE></mj-body></mjml>',
]


@pytest.fixture
def live_store(monkeypatch, settings, site_settings):
    return make_live_store(monkeypatch, settings, site_settings)


@pytest.fixture
def store_account(live_store):
    return EmailAccountFactory(default=True, purpose=EmailAccount.PURPOSE_BOTH)


@pytest.fixture
def server_file(tmp_path):
    """A file of the server, such as the one holding the store's keys."""
    path = tmp_path / "secrets.env"
    path.write_text(f"SECRET_KEY={MARKER}\n<mj-text>{MARKER}</mj-text>\n")
    return path


@pytest.fixture(params=INCLUDES, ids=["body", "head-css", "upper-case"])
def include_mjml(request, server_file):
    return request.param.format(path=server_file)


@pytest.fixture
def email_staff(staff_with_role):
    return staff_with_role("mail-full", {"email": "full"})


@pytest.fixture
def template():
    return EmailTemplateFactory(
        template_type="back_in_stock", html_content=SAFE_MJML, text_content="Back in stock"
    )


@pytest.fixture(params=["email_staff", "owner"])
def editor(request, signed_in):
    """Whoever edits templates: Email staff, and the owner too."""
    return signed_in(request.getfixturevalue(request.param))


def _edit(client, template, html_content, language="en"):
    with translation.override(language):
        url = reverse("email_system:template_edit", args=[template.pk])
    return client.post(
        url,
        {"subject": "Back in stock", "html_content": html_content, "text_content": "Hi"},
        HTTP_X_REQUESTED_WITH="XMLHttpRequest",
    )


def test_the_compiler_itself_would_read_the_file(server_file):
    """What the pages below refuse: MJML on its own puts the file into the email."""
    html = mjml_to_html(f'<mjml><mj-body><mj-include path="{server_file}" /></mj-body></mjml>')

    assert MARKER in html["html"]


def test_the_template_editor_refuses_an_include(editor, template, include_mjml):
    response = _edit(editor, template, include_mjml)

    assert response.status_code == 400
    assert MARKER not in response.content.decode()
    template.refresh_from_db()
    assert template.html_content == SAFE_MJML


def test_the_template_editor_refuses_an_include_in_a_translation(editor, template, include_mjml):
    french = EmailTemplateTranslation.objects.create(
        template=template, language_code="fr", subject="De retour", html_content=SAFE_MJML
    )

    response = _edit(editor, template, include_mjml, language="fr")

    assert response.status_code == 400
    assert MARKER not in response.content.decode()
    french.refresh_from_db()
    assert french.html_content == SAFE_MJML


def test_the_translation_editor_refuses_an_include(editor, template, include_mjml):
    response = editor.post(
        reverse("email_system:edit_translation", args=[template.pk, "de"]),
        {"subject": "Wieder da", "html_content": include_mjml, "text_content": "Hi"},
    )

    assert response.json()["success"] is False
    assert MARKER not in response.content.decode()
    assert not EmailTemplateTranslation.objects.filter(template=template).exists()


def test_the_live_preview_refuses_an_include(editor, include_mjml):
    response = editor.post(
        reverse("email_system:preview_render"),
        json.dumps({"mjml_content": include_mjml}),
        content_type="application/json",
    )

    assert MARKER not in response.content.decode()
    assert "mj-include" in response.json().get("error", ""), response.content


@pytest.mark.parametrize("view", ["template_preview", "template_preview_html"])
def test_a_template_preview_never_shows_an_included_file(editor, template, include_mjml, view):
    """A template stored with an include, from before 1.9.2, previews without the file."""
    type(template).objects.filter(pk=template.pk).update(html_content=include_mjml)

    response = editor.get(reverse(f"email_system:{view}", args=[template.pk]) + "?language=en")

    page = response.content.decode()
    assert response.status_code in (200, 500), "the preview shows its error"
    assert "is not supported" in page, "refused for the include, not another reason"
    assert MARKER not in page


def test_sending_from_a_template_with_an_include_never_mails_the_file(template, include_mjml):
    type(template).objects.filter(pk=template.pk).update(html_content=include_mjml)

    with pytest.raises(ValueError):
        EmailSendingService.send_template_email(
            to_email="jane@customer.test.invalid",
            template_type="back_in_stock",
            context={"product_name": "Mug"},
            dispatch=False,
        )

    assert not EmailOutbox.objects.filter(html_body__contains=MARKER).exists()
    assert not EmailOutbox.objects.filter(status="queued").exists()


def test_a_campaign_with_an_include_is_never_sent(store_account, include_mjml):
    campaign = Campaign.objects.create(
        site_id=1,
        name="Spring",
        subject="Spring",
        message_type="newsletter",
        html_content=include_mjml,
        from_account=store_account,
        status=Campaign.STATUS_DRAFT,
    )
    reader = Subscriber.objects.create(
        site_id=1,
        email="reader@customer.test.invalid",
        status=Subscriber.STATUS_ACTIVE,
        marketing_opt_in=True,
        marketing_verified=True,
    )

    with pytest.raises(ValueError):
        send_campaign_to_subscriber(campaign, reader)

    assert not EmailOutbox.objects.filter(html_body__contains=MARKER).exists()


def test_a_translation_with_an_include_is_never_saved(template, include_mjml):
    from django.core.exceptions import ValidationError

    with pytest.raises(ValidationError):
        EmailTemplateTranslation.objects.create(
            template=template, language_code="es", subject="Hola", html_content=include_mjml
        )

    assert not EmailTemplateTranslation.objects.filter(template=template).exists()
