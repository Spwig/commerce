"""
Marketing staff work on newsletters, not on the store's transactional email.

Newsletters are email templates of the type "newsletter" and share the editor, the
preview and the translation pages with order confirmations, password resets and so
on. The "marketing" category opens those pages for newsletters only; everything else
needs the "email" category (``email_system.views.access``).
"""

from types import SimpleNamespace

import pytest
from django.urls import reverse

from email_system.models import EmailTemplate, EmailTemplateTranslation
from tests.factories import EmailTemplateFactory

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work", "site_settings"),
]

XHR = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}
MJML = (
    "<mjml><mj-body><mj-section><mj-column><mj-text>{}</mj-text>"
    "</mj-column></mj-section></mj-body></mjml>"
)
CONTENT = {"subject": "Changed", "html_content": MJML.format("Changed"), "text_content": "Changed"}


@pytest.fixture
def mail(monkeypatch):
    """Records test emails and translation jobs instead of creating them."""
    sent, translated = [], []

    def send_template_email(**kwargs):
        sent.append((kwargs["template_type"], kwargs["to_email"]))
        return SimpleNamespace(id="outbox-id")

    def translate_template(self, template, target_languages, **kwargs):
        translated.append((template.pk, target_languages))
        return {"success": True, "jobs": target_languages}

    monkeypatch.setattr(
        "email_system.services.email_sender.EmailSendingService.send_template_email",
        send_template_email,
    )
    monkeypatch.setattr(
        "email_system.services.translation_service."
        "EmailTemplateTranslationService.translate_template",
        translate_template,
    )
    return SimpleNamespace(sent=sent, translated=translated)


@pytest.fixture
def templates(db):
    return {
        kind: EmailTemplateFactory(
            template_type=kind,
            subject="Original",
            html_content=MJML.format(f"Body of the {kind}"),
            text_content=f"Body of the {kind}",
        )
        for kind in ("newsletter", "order_confirmation", "order_shipped")
    }


def _url(name, template, *args):
    return reverse(f"email_system:{name}", args=[template.pk, *args])


def _shows_the_body(response, template, mail):
    return f"Body of the {template.template_type}" in response.content.decode()


# name -> (request, effect). ``effect`` gets the response, the template and ``mail``.
READS = {
    "open the editor": (lambda c, t: c.get(_url("template_edit", t)), _shows_the_body),
    "open the preview": (lambda c, t: c.get(_url("template_preview", t)), _shows_the_body),
    "render the preview": (lambda c, t: c.get(_url("template_preview_html", t)), _shows_the_body),
    "list the variables": (
        lambda c, t: c.get(_url("template_variables", t), **XHR),
        lambda r, t, mail: f'"template_type": "{t.template_type}"' in r.content.decode(),
    ),
    "read a translation": (
        lambda c, t: c.get(_url("edit_translation", t, "fr"), **XHR),
        _shows_the_body,
    ),
}
WRITES = {
    "save the template": (
        lambda c, t: c.post(_url("template_edit", t), CONTENT, **XHR),
        lambda r, t, mail: EmailTemplate.objects.get(pk=t.pk).subject == "Changed",
    ),
    "save a translation": (
        lambda c, t: c.post(_url("edit_translation", t, "fr"), CONTENT, **XHR),
        lambda r, t, mail: EmailTemplateTranslation.objects.filter(
            template=t, language_code="fr", subject="Changed"
        ).exists(),
    ),
    "send a test email": (
        lambda c, t: c.post(_url("send_test_email", t), {"email": "me@staff.test.invalid"}, **XHR),
        lambda r, t, mail: mail.sent == [(t.template_type, "me@staff.test.invalid")],
    ),
    "translate it": (
        lambda c, t: c.post(_url("translate_template", t), {"languages": ["fr"]}),
        lambda r, t, mail: mail.translated == [(t.pk, ["fr"])],
    ),
}
REQUESTS = {**READS, **WRITES}


def _try(client, name, template, mail):
    """Whether the request had its effect, and the response."""
    send, took_effect = REQUESTS[name]
    response = send(client, template)
    return took_effect(response, template, mail), response


@pytest.mark.parametrize("name", REQUESTS)
def test_marketing_full_role_can_work_on_a_newsletter(
    signed_in, staff_with_role, templates, mail, name
):
    client = signed_in(staff_with_role("marketer", {"marketing": "full"}))

    worked, response = _try(client, name, templates["newsletter"], mail)

    assert worked, f"HTTP {response.status_code}"


@pytest.mark.parametrize("name", REQUESTS)
def test_marketing_full_role_cannot_touch_transactional_email(
    signed_in, staff_with_role, templates, mail, name
):
    client = signed_in(staff_with_role("marketer", {"marketing": "full"}))

    worked, response = _try(client, name, templates["order_confirmation"], mail)

    assert not worked
    assert response.status_code == 403


@pytest.mark.parametrize("name", REQUESTS)
# Not an order confirmation: it carries a guest's activation link, so only the owner may
# change its template
@pytest.mark.parametrize("kind", ["newsletter", "order_shipped"])
def test_email_full_role_can_work_on_both(signed_in, staff_with_role, templates, mail, kind, name):
    client = signed_in(staff_with_role("mail-manager", {"email": "full"}))

    worked, response = _try(client, name, templates[kind], mail)

    assert worked, f"HTTP {response.status_code}"


@pytest.mark.parametrize("name", REQUESTS)
def test_marketing_view_role_can_open_a_newsletter_but_not_save_it(
    signed_in, staff_with_role, templates, mail, name
):
    # An unrelated category at full, or AdminReadOnlyMiddleware would refuse the POST.
    client = signed_in(staff_with_role("viewer", {"content": "full", "marketing": "view"}))

    worked, response = _try(client, name, templates["newsletter"], mail)

    assert worked == (name in READS)
    assert response.status_code == (200 if name in READS else 403)


@pytest.mark.parametrize("name", WRITES)
def test_email_view_access_does_not_add_up_with_full_marketing_access(
    signed_in, staff_with_role, templates, mail, name
):
    """Each category counts for itself: reading all email plus writing newsletters
    is not writing all email."""
    client = signed_in(staff_with_role("both", {"email": "view", "marketing": "full"}))

    worked, response = _try(client, name, templates["order_confirmation"], mail)

    assert not worked
    assert response.status_code == 403


@pytest.mark.parametrize("name", REQUESTS)
def test_roles_without_email_or_marketing_access_cannot_open_either(
    signed_in, content_staff, templates, mail, name
):
    client = signed_in(content_staff)

    for template in templates.values():
        worked, response = _try(client, name, template, mail)

        assert not worked
        assert response.status_code == 403
