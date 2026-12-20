"""A merchant's translation of a storefront text is shown as text, never as markup.

``{% mtrans %}`` returned the merchant's translation unescaped: a custom
template node's output isn't autoescaped. Staff who may only edit translations
could set "Checkout" to markup that then ran for every visitor, checkout
included. The tag now escapes its output as ``{{ value }}`` is, and a
translation is only stored as text of at most 2000 characters, whether it is
saved, imported or auto-translated. None of the registry's English defaults
contain markup, so nothing relied on it being unescaped.
"""

import json
from unittest import mock

import pytest
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.template import Context, Template
from django.test import Client, RequestFactory
from django.urls import reverse

from translations.context_processors import js_ui_translations
from translations.models import SiteLanguage, UITranslationOverride
from translations.ui_string_registry import MAX_UI_TRANSLATION_LENGTH

pytestmark = pytest.mark.django_db

MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"


@pytest.fixture
def english():
    language = SiteLanguage.objects.create(code="en", name="English", is_active=True)
    cache.delete("ui_trans_overrides:en")
    yield language
    cache.delete("ui_trans_overrides:en")


@pytest.fixture
def translator(django_user_model):
    user = django_user_model.objects.create_superuser("translator", "t@example.invalid", "pw")
    client = Client()
    client.force_login(user, backend=MODEL_BACKEND)
    return client


def _override(language, overrides):
    UITranslationOverride.objects.update_or_create(
        language=language, defaults={"overrides": overrides}
    )
    cache.delete(f"ui_trans_overrides:{language.code}")


def _render(source):
    return Template("{% load merchant_trans %}" + source).render(Context({}))


def test_markup_in_a_translation_is_escaped_in_text_and_in_an_attribute(english):
    _override(english, {"checkout.checkout": "<b>Pay</b>"})

    html = _render(
        '<p>{% mtrans "Checkout" %}</p>{% mtrans "Checkout" as label %}<a title="{{ label }}">x</a>'
    )

    assert "<p>&lt;b&gt;Pay&lt;/b&gt;</p>" in html
    assert 'title="&lt;b&gt;Pay&lt;/b&gt;"' in html
    assert "<b>" not in html


def test_a_translation_cannot_leave_an_attribute(english):
    _override(english, {"checkout.checkout": '" onmouseover="alert(1)'})

    html = _render('{% mtrans "Checkout" as label %}<a title="{{ label }}">x</a>')

    assert html.count('"') == 2
    assert "&quot; onmouseover=&quot;alert(1)" in html


def test_an_english_default_still_reads_the_same():
    html = _render('<p>{% mtrans "Shipping & taxes calculated at checkout" %}</p>')

    assert html == "<p>Shipping &amp; taxes calculated at checkout</p>"


@pytest.mark.parametrize(
    "value",
    [["Pay"], {"text": "Pay"}, 42, "x" * (MAX_UI_TRANSLATION_LENGTH + 1)],
    ids=["list", "dict", "number", "too long"],
)
def test_saving_a_translation_that_is_not_short_text_gets_400(english, translator, value):
    response = translator.post(
        reverse("translations_api:ui_translations_save", args=["en"]),
        json.dumps({"translations": {"checkout.checkout": value}}),
        content_type="application/json",
    )

    assert response.status_code == 400
    assert response.json()["invalid_keys"] == ["checkout.checkout"]
    assert not UITranslationOverride.objects.filter(language=english).exists()


def test_saving_a_text_translation_works(english, translator):
    response = translator.post(
        reverse("translations_api:ui_translations_save", args=["en"]),
        json.dumps({"translations": {"checkout.checkout": "Pay now"}}),
        content_type="application/json",
    )

    assert response.status_code == 200, response.content
    assert UITranslationOverride.objects.get(language=english).overrides == {
        "checkout.checkout": "Pay now"
    }


def test_an_import_skips_values_that_are_not_short_text(english, translator):
    pack = {
        "language_code": "en",
        "strings": {
            "checkout.checkout": "Pay now",
            "cart.shopping_cart": ["not", "text"],
            "common.home": "x" * (MAX_UI_TRANSLATION_LENGTH + 1),
        },
    }
    upload = SimpleUploadedFile("pack.json", json.dumps(pack).encode(), "application/json")

    response = translator.post(
        reverse("translations_api:ui_translations_import_apply", args=["en"]), {"file": upload}
    )

    assert response.status_code == 200, response.content
    assert response.json()["imported"] == 1
    assert UITranslationOverride.objects.get(language=english).overrides == {
        "checkout.checkout": "Pay now"
    }


def test_auto_translation_stores_only_text_for_keys_it_asked_for():
    from translations.tasks import auto_translate_ui_strings

    # Inactive, so creating it starts no real auto-translation; the task doesn't mind.
    french = SiteLanguage.objects.create(code="fr", name="French", is_active=False)

    client = mock.Mock()
    client.is_available.return_value = True

    def translate(items):
        return [
            {"id": items[0]["id"], "success": True, "translated_text": "Bonjour"},
            {"id": items[1]["id"], "success": True, "translated_text": ["not", "text"]},
            {"id": "not.a.key", "success": True, "translated_text": "Injected"},
        ]

    client.translate_batch.side_effect = translate
    with mock.patch("translations.tasks.get_translator_client", return_value=client):
        auto_translate_ui_strings.apply(args=[french.id]).get()

    stored = UITranslationOverride.objects.get(language=french).overrides
    assert "Bonjour" in stored.values()
    assert all(isinstance(value, str) for value in stored.values())
    assert "not.a.key" not in stored


def test_the_storefront_scripts_get_english_for_a_stored_value_that_is_not_text(english):
    _override(english, {"js.product_added": ["broken"], "js.error_adding": "Oops"})
    request = RequestFactory().get("/")

    strings = json.loads(js_ui_translations(request)["js_ui_translations"])

    assert strings["js.product_added"] == "Product added to cart!"
    assert strings["js.error_adding"] == "Oops"
