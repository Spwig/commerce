"""Product descriptions show only the editor's formatting.

Descriptions (and their translations) were stored as typed and printed with
|safe on product pages. They are now cleaned on save and again when shown, so a
description stored before this release is inert too.
"""

from decimal import Decimal

import pytest
from django.template.loader import render_to_string

from catalog.models import Category, Product

PAYLOAD = '<p>Soft</p><img src=x onerror="alert(1)"><script>alert(2)</script>'


def _product(**fields):
    category, _ = Category.objects.get_or_create(slug="safety", defaults={"name": "Safety"})
    defaults = {"name": "Shirt", "sku": "SAFE-1", "price": Decimal("10.00"), "category": category}
    return Product.objects.create(**{**defaults, **fields})


def _assert_inert(html):
    lowered = html.lower()
    assert "<script" not in lowered and "onerror" not in lowered and "javascript:" not in lowered


@pytest.mark.django_db
def test_product_descriptions_are_cleaned_when_saved():
    product = _product(
        short_description=PAYLOAD,
        full_description='<h2>About</h2><a href="javascript:alert(1)">x</a>',
        translations={
            "es": {
                "short_description": "<script>x()</script><b>Suave</b>",
                "description_html": '<p onclick="x()">Hola</p>',
                "name": "<b>Camisa</b>",
            }
        },
    )

    product.refresh_from_db()
    assert product.short_description == '<p>Soft</p><img src="x">'
    assert product.full_description == "<h2>About</h2><a>x</a>"
    assert product.translations["es"]["short_description"] == "<b>Suave</b>"
    assert product.translations["es"]["description_html"] == "<p>Hola</p>"
    # Not a rich text field: left alone (it is shown escaped).
    assert product.translations["es"]["name"] == "<b>Camisa</b>"


@pytest.mark.django_db
@pytest.mark.parametrize(
    "template",
    [
        "page_builder/product/_info.html",
        "page_builder/product/_tabs.html",
    ],
)
def test_stored_description_markup_is_inert_on_the_product_page(template):
    product = _product()
    Product.objects.filter(pk=product.pk).update(
        short_description=PAYLOAD, full_description=PAYLOAD
    )
    product.refresh_from_db()

    html = render_to_string(template, {"product": product})

    _assert_inert(html)


@pytest.mark.django_db
def test_the_product_api_returns_cleaned_descriptions():
    from catalog.serializer_mixins import TranslatedFieldsMixin

    product = _product(sku="API-1")
    Product.objects.filter(pk=product.pk).update(
        short_description=PAYLOAD,
        full_description=PAYLOAD,
        translations={"en": {"short_description_text": "<img src=x onerror=alert(3)>"}},
    )
    product.refresh_from_db()
    mixin = TranslatedFieldsMixin()

    _assert_inert(mixin.get_translated_short_description(product))
    _assert_inert(mixin.get_translated_description(product))
