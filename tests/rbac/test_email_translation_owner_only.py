"""Translating the store's emails never reaches the templates only the owner changes.

Translating everything, or changing the store's default language, used to translate the
password reset and other credential templates too, and a translated string that carried
template syntax of its own went into the email as code. Now those templates are left to
the owner, and a translation that adds template syntax is refused.
"""

from unittest import mock

import pytest

from email_system.models import EmailTemplateTranslation
from email_system.services.site_language_translation_service import (
    SiteLanguageTranslationService,
)
from email_system.services.translation_service import (
    EmailTemplateTranslationService,
    adds_template_syntax,
)
from tests.factories import EmailTemplateFactory
from translations.models import TranslationJob

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work", "site_settings"),
]


@pytest.fixture
def system_templates():
    return {
        t: EmailTemplateFactory(template_type=t, is_system=True, language_code="en")
        for t in ("password_reset", "back_in_stock", "order_confirmation")
    }


def _types_translated(translate):
    return {call.kwargs["template"].template_type for call in translate.call_args_list}


def test_translating_all_skips_the_owners_templates_for_staff(system_templates, staff_with_role):
    staff = staff_with_role("settings-full", {"settings": "full"})

    with mock.patch.object(
        EmailTemplateTranslationService, "translate_template", return_value={"jobs": []}
    ) as translate:
        EmailTemplateTranslationService().bulk_translate_all_templates(["es"], user=staff)

    assert _types_translated(translate) == {"back_in_stock"}


def test_translating_all_includes_the_owners_templates_for_the_owner(system_templates, owner):
    with mock.patch.object(
        EmailTemplateTranslationService, "translate_template", return_value={"jobs": []}
    ) as translate:
        EmailTemplateTranslationService().bulk_translate_all_templates(["es"], user=owner)

    assert _types_translated(translate) == set(system_templates)


def test_changing_the_default_language_skips_the_owners_templates(system_templates):
    with mock.patch.object(
        EmailTemplateTranslationService,
        "translate_template",
        return_value={"success": True, "jobs": [1]},
    ) as translate:
        SiteLanguageTranslationService().auto_translate_for_site_language("it")

    translated = _types_translated(translate)
    assert "password_reset" not in translated
    assert "order_confirmation" not in translated
    assert "password_reset" in system_templates


def test_a_translation_that_adds_template_syntax_is_detected():
    assert adds_template_syntax("Reset your password", "Reset {{ evil_url }}")
    assert adds_template_syntax("Hello", "{% include 'x' %} Hola")
    assert not adds_template_syntax("Hello {{ name }}", "Hola {{ name }}")


def _completed_job(template, translated_text):
    return TranslationJob.objects.create(
        job_type="single",
        status="completed",
        source_language="en",
        target_languages=["es"],
        content_type="email_template",
        translated_data={
            "template_id": str(template.id),
            "language": "es",
            "source_content": {
                "translatable_strings": {"k1": "Reset your password"},
                "templates_with_placeholders": {
                    "subject": "__TRANSLATE_k1__",
                    "html_content": "<p>__TRANSLATE_k1__</p>",
                    "text_content": "__TRANSLATE_k1__",
                },
            },
            "translated_content": {"translatable_strings": {"k1": translated_text}},
        },
    )


def test_a_translated_string_that_adds_template_syntax_is_not_saved(caplog):
    template = EmailTemplateFactory(template_type="back_in_stock", language_code="en")
    job = _completed_job(template, "Restablecer {{ reset_url }}")

    EmailTemplateTranslationService().handle_translation_complete(job.id)

    assert "refused" in caplog.text
    assert not EmailTemplateTranslation.objects.filter(template=template).exists()


def test_a_plain_translation_is_not_refused(caplog):
    template = EmailTemplateFactory(template_type="back_in_stock", language_code="en")
    job = _completed_job(template, "Restablecer su contraseña")

    EmailTemplateTranslationService().handle_translation_complete(job.id)

    assert "refused" not in caplog.text


def test_missing_eligible_templates_are_still_scheduled_when_only_owner_templates_exist():
    from email_system.services.site_language_translation_service import (
        CREDENTIAL_TEMPLATE_TYPES,
    )

    EmailTemplateFactory(template_type="review_request", is_system=True, language_code="en")
    for template_type in CREDENTIAL_TEMPLATE_TYPES:
        EmailTemplateFactory(template_type=template_type, is_system=True, language_code="nl")

    with mock.patch.object(
        EmailTemplateTranslationService,
        "translate_template",
        return_value={"success": True, "jobs": [1]},
    ) as translate:
        result = SiteLanguageTranslationService().auto_translate_for_site_language("nl")

    assert not result.get("already_exists"), result
    assert _types_translated(translate) == {"review_request"}
