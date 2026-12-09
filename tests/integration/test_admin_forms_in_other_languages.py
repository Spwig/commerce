"""
The admin works in every language, not only in English.

Forms with their own template picked their parts by English names. In another language the
parts were missing, and a product could not be saved without them.
"""

import re
from html import unescape

import pytest
from django.contrib import admin
from django.urls import reverse
from django.utils import translation

from catalog.models import Product
from tests.factories import MediaAssetFactory, ProductFactory, StockItemFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

LANGUAGES = ["en", "de", "fr", "ja", "zh-hans", "ar"]


@pytest.fixture
def open_page(client, admin_user, site_settings):
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")

    def _open(language, name, *args):
        with translation.override(language):
            url = reverse(name, args=args)
        response = client.get(url)
        assert response.status_code == 200
        return url, response

    return _open


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("product_type", ["simple", "bundle", "configurable", "booking"])
def test_product_form_has_all_its_parts(open_page, language, product_type):
    product = ProductFactory(product_type=product_type)

    _url, page = open_page(language, "admin:catalog_product_change", product.pk)

    product_admin = admin.site._registry[Product]
    request = page.wsgi_request
    parts = [
        inline(Product, admin.site).get_formset(request, product).get_default_prefix()
        for inline in product_admin.get_inlines(request, product)
    ]
    html = page.content.decode()
    assert [part for part in parts if f'name="{part}-TOTAL_FORMS"' not in html] == []


@pytest.mark.parametrize("language", LANGUAGES)
def test_gift_card_stock_and_media_forms_have_their_fields(open_page, warehouse, language):
    stock = StockItemFactory(product=ProductFactory(), warehouse=warehouse)
    image = MediaAssetFactory(title="Tea pot")

    _url, page = open_page(language, "admin:catalog_stockitem_change", stock.pk)
    assert 'name="movements-TOTAL_FORMS"' in page.content.decode()

    _url, page = open_page(language, "admin:media_library_mediaasset_change", image.pk)
    html = page.content.decode()
    assert re.search(r'name="title"[^>]*value="Tea pot"', unescape(html))
    for field in ("alt_text", "folder", "is_public"):
        assert f'name="{field}"' in html, field
