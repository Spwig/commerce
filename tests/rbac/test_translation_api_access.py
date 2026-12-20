"""
Regression tests: the generic translation API writes only what the user may write.

``/api/translation/<app.model>/<id>/<field>/...`` takes the model and the field
from the URL, so it has to decide for each model and field:

* the user needs the model's own view/change permission,
* ``save_field/`` accepts editable text fields only, whatever the user may edit,
* writes need a CSRF token.
"""

import json
from decimal import Decimal

import pytest
from django.test import Client
from django.urls import reverse

from core.models import SiteSettings
from tests.factories import ProductFactory
from tests.rbac.conftest import MODEL_BACKEND

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work"),
]


def _url(action, model, pk, field):
    return reverse(
        {
            "save_field": "api_save_field_value",
            "save": "api_save_generic_translations",
            "translate": "api_translate_generic_field",
            "status": "api_generic_translation_status",
        }[action],
        kwargs={"model_type": model, "object_id": pk, "field_key": field},
    )


def _save_field(client, model, pk, field, value, **extra):
    return client.post(
        _url("save_field", model, pk, field),
        data=json.dumps({"value": value}),
        content_type="application/json",
        **extra,
    )


@pytest.fixture
def product(db):
    return ProductFactory(name="Teapot", price=Decimal("40.00"), status="published")


@pytest.fixture
def store(db):
    SiteSettings.objects.filter(pk=1).update(site_url="https://shop.example.com")
    return SiteSettings.objects.get(pk=1)


def test_content_only_staff_cannot_change_the_store_address(signed_in, content_staff, store):
    response = _save_field(
        signed_in(content_staff), "core.sitesettings", 1, "site_url", "https://other.example.com"
    )

    store.refresh_from_db()
    assert store.site_url == "https://shop.example.com"
    assert response.status_code == 403


def test_content_only_staff_cannot_rename_or_reprice_a_product(signed_in, content_staff, product):
    client = signed_in(content_staff)

    name = _save_field(client, "catalog.product", product.pk, "name", "Defaced")
    price = _save_field(client, "catalog.product", product.pk, "price", "0.01")

    product.refresh_from_db()
    assert product.name == "Teapot"
    assert product.price.amount == Decimal("40.00")
    assert [name.status_code, price.status_code] == [403, 403]


def test_content_only_staff_cannot_read_or_save_product_translations(
    signed_in, content_staff, product
):
    client = signed_in(content_staff)

    status = client.get(_url("status", "catalog.product", product.pk, "name"))
    save = client.post(
        _url("save", "catalog.product", product.pk, "name"),
        data=json.dumps({"translations": {"es": "Defaced"}}),
        content_type="application/json",
    )
    translate = client.post(
        _url("translate", "catalog.product", product.pk, "name"),
        data=json.dumps({"text": "Teapot", "languages": ["es"]}),
        content_type="application/json",
    )

    product.refresh_from_db()
    assert "Defaced" not in json.dumps(product.translations)
    assert "Teapot" not in status.content.decode()
    assert [status.status_code, save.status_code, translate.status_code] == [403, 403, 403]


def test_catalog_full_role_can_save_a_product_name_but_not_its_price(
    signed_in, staff_with_role, product
):
    client = signed_in(staff_with_role("catalogue", {"catalog": "full"}))

    name = _save_field(client, "catalog.product", product.pk, "name", "Cast-iron teapot")
    price = _save_field(client, "catalog.product", product.pk, "price", "0.01")

    product.refresh_from_db()
    assert product.name == "Cast-iron teapot"
    assert product.price.amount == Decimal("40.00"), f"HTTP {price.status_code}: price was set"
    assert [name.status_code, price.status_code] == [200, 400]


@pytest.mark.parametrize("field", ["status", "id", "price_currency", "translations", "save"])
def test_only_editable_free_text_fields_can_be_saved(signed_in, owner, product, field):
    """Choices, keys, JSON and plain attributes are refused even for the owner."""
    response = _save_field(signed_in(owner), "catalog.product", product.pk, field, "EUR")

    before = (product.status, product.translations, product.price)
    product.refresh_from_db()
    assert (product.status, product.translations, product.price) == before
    assert response.status_code == 400


def test_catalog_view_role_can_read_translation_status_but_not_save(
    signed_in, staff_with_role, product
):
    client = signed_in(staff_with_role("reader", {"content": "full", "catalog": "view"}))

    status = client.get(_url("status", "catalog.product", product.pk, "name"))
    save = _save_field(client, "catalog.product", product.pk, "name", "Defaced")

    product.refresh_from_db()
    assert product.name == "Teapot"
    assert [status.status_code, save.status_code] == [200, 403]


def test_saving_a_field_needs_a_csrf_token(owner, product):
    client = Client(enforce_csrf_checks=True)
    client.force_login(owner, backend=MODEL_BACKEND)

    forged = _save_field(client, "catalog.product", product.pk, "name", "Forged")
    product.refresh_from_db()
    assert product.name == "Teapot"
    assert forged.status_code == 403

    token = "a" * 32
    client.cookies["csrftoken"] = token
    genuine = _save_field(
        client, "catalog.product", product.pk, "name", "Genuine", HTTP_X_CSRFTOKEN=token
    )
    product.refresh_from_db()
    assert (genuine.status_code, product.name) == (200, "Genuine")


def _save_translation(client, model, pk, field, text, lang="es"):
    return client.post(
        _url("save", model, pk, field),
        data=json.dumps({"translations": {lang: text}}),
        content_type="application/json",
    )


def test_owner_can_save_a_page_translation_from_the_page_form(signed_in, owner):
    from tests.factories import PageFactory

    page = PageFactory(title="About us", slug="about-us-tr")

    response = _save_translation(
        signed_in(owner), "page_builder.page", page.pk, "title", "Nosotros"
    )

    page.refresh_from_db()
    assert response.status_code == 200
    assert page.translations["es"]["title"] == "Nosotros"


def test_owner_can_save_a_form_field_translation_from_the_form_builder(signed_in, owner):
    from form_builder.models import Form, FormField

    form = Form.objects.create(name="contact-tr", title="Contact")
    field = FormField.objects.create(
        form=form, field_name="email", field_type="text", label="Email"
    )

    response = _save_translation(
        signed_in(owner), "form_builder.formfield", field.pk, "label", "Correo"
    )

    field.refresh_from_db()
    assert response.status_code == 200
    assert field.translations["es"]["label"] == "Correo"


def test_owner_can_save_an_affiliate_feature_item_translation(signed_in, owner):
    from affiliate.models import AffiliateSettings

    settings_row = AffiliateSettings.objects.first() or AffiliateSettings.objects.create()
    client = signed_in(owner)

    ok = _save_translation(
        client, "affiliate.affiliatesettings", settings_row.pk, "features.0.title", "Ganar"
    )
    undeclared_sub = _save_translation(
        client, "affiliate.affiliatesettings", settings_row.pk, "features.0.icon", "x"
    )
    undeclared_parent = _save_translation(
        client, "affiliate.affiliatesettings", settings_row.pk, "secrets.0.title", "x"
    )

    settings_row.refresh_from_db()
    assert settings_row.translations["es"]["features.0.title"] == "Ganar"
    assert [ok.status_code, undeclared_sub.status_code, undeclared_parent.status_code] == [
        200,
        400,
        400,
    ]


def test_an_undeclared_page_field_is_still_refused(signed_in, owner):
    from tests.factories import PageFactory

    page = PageFactory(title="Terms", slug="terms-tr")

    response = _save_translation(signed_in(owner), "page_builder.page", page.pk, "slug", "x")

    page.refresh_from_db()
    assert response.status_code == 400
    assert "slug" not in json.dumps(page.translations)
