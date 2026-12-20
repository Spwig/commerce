"""The form page's file upload messages are storefront strings in native dialogs.

The form page's script showed its upload limits with ``AdminModal.alert``. The
page loads no admin styles, so the call threw and the message never appeared.
It now uses the browser's own dialog. The texts are registered storefront
strings, rendered with ``{% mtrans %}`` into ``data-msg-*`` attributes, so a
merchant can translate them like any other storefront text.
"""

import html

import pytest
from django.contrib.auth.models import AnonymousUser
from django.contrib.sessions.backends.db import SessionStore
from django.core.cache import cache
from django.template.loader import render_to_string
from django.test import RequestFactory

from form_builder.models import Form
from translations.models import SiteLanguage, UITranslationOverride
from translations.ui_string_registry import UI_STRING_REGISTRY

pytestmark = pytest.mark.django_db

MESSAGES = {
    "data-msg-too-many-files": "form_builder.too_many_files",
    "data-msg-file-too-large": "form_builder.file_too_large",
    "data-msg-file-type-not-allowed": "form_builder.file_type_not_allowed",
}


def _render_form_page():
    form = Form.objects.create(name="Contact", slug="contact", title="Contact us", is_active=True)
    request = RequestFactory().get("/")
    request.user = AnonymousUser()
    request.session = SessionStore()
    return render_to_string("form_builder/form_render.html", {"form": form}, request=request)


def test_the_form_page_gives_its_script_the_registered_upload_messages():
    page = _render_form_page()

    for attribute, key in MESSAGES.items():
        assert f'{attribute}="{html.escape(UI_STRING_REGISTRY[key])}"' in page


def test_a_merchant_translation_of_an_upload_message_is_used_and_escaped():
    english = SiteLanguage.objects.create(code="en", name="English", is_active=True)
    UITranslationOverride.objects.create(
        language=english,
        overrides={"form_builder.too_many_files": 'Up to {count} "files" <only>'},
    )
    cache.delete("ui_trans_overrides:en")

    page = _render_form_page()

    assert 'data-msg-too-many-files="Up to {count} &quot;files&quot; &lt;only&gt;"' in page
    cache.delete("ui_trans_overrides:en")
