"""Licence key, licence pool and digital asset exports write customer and product text as text.

A customer chooses their email address ("=" and "+" may start one), and licence keys,
file names and versions arrive from imports and licence providers.
"""

import pytest
from django.test import Client
from django.urls import reverse

from catalog.models import DigitalAsset, LicenseKey, LicensePool
from tests.factories import OrderFactory, OrderItemFactory, ProductFactory, UserFactory

from .sheet_checks import (
    SEMICOLON_VALUE,
    TRIGGER_PREFIXES,
    assert_neutralised,
    assert_no_live_formula,
    assert_semicolon_locale_safe,
    csv_rows,
    hostile,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def staff_client():
    client = Client()
    client.force_login(UserFactory(staff=True))
    return client


def _post_action(client, changelist, action, objects):
    return client.post(
        reverse(changelist),
        {"action": action, "_selected_action": [obj.pk for obj in objects]},
    )


def _asset(i, prefix):
    product = ProductFactory(
        name=hostile(f"product{i}", prefix), sku=f"{prefix}SKU-{i}", digital=True
    )
    return DigitalAsset.objects.create(
        product=product,
        filename=f"{prefix}file{i}.zip",
        file_size=2 * 1024 * 1024,
        version=f"{prefix}1+{i}",
        file_type=f"{prefix}application/zip",
    )


def _issued_key(i, prefix):
    asset = _asset(i, prefix)
    customer = UserFactory(email=f"{prefix}cmd{i}@example.com")
    # A plain number such as -1002 is written as a number; this one is text.
    order = OrderFactory(user=customer, order_number=f"{prefix}ORD-{i}")
    return LicenseKey.objects.create(
        key=f"{prefix}KEY-{i}",
        digital_asset=asset,
        user=customer,
        order_item=OrderItemFactory(order=order, product=asset.product),
        max_activations=3,
    )


def _key_text(key):
    """The key-export columns that hold imported or customer-chosen text."""
    return [
        key.key,
        key.digital_asset.product.name,
        key.digital_asset.filename,
        key.user.email,
        key.order_item.order.order_number,
    ]


# --------------------------------------------------------------------------- licence keys


def test_licence_key_export_writes_every_text_column_as_text(staff_client):
    keys = [_issued_key(i, prefix) for i, prefix in enumerate(TRIGGER_PREFIXES)]

    response = _post_action(
        staff_client, "admin:catalog_licensekey_changelist", "export_license_keys", keys
    )

    assert response.status_code == 200
    assert response["Content-Type"] == "text/csv"
    assert_no_live_formula(response)
    for key in keys:
        assert_neutralised(response, *_key_text(key))


def test_licence_key_export_keeps_a_semicolon_email_in_one_cell_and_counts_numeric(
    staff_client,
):
    key = LicenseKey.objects.create(
        key="PLAIN-KEY",
        user=UserFactory(email=SEMICOLON_VALUE + "@example.com"),
        max_activations=3,
        current_activations=2,
    )

    response = _post_action(
        staff_client, "admin:catalog_licensekey_changelist", "export_license_keys", [key]
    )

    assert_semicolon_locale_safe(response, SEMICOLON_VALUE + "@example.com")
    header, row = csv_rows(response)
    columns = dict(zip(header, row, strict=True))
    assert (columns["Max Activations"], columns["Current Activations"]) == ("3", "2")
    assert ",3,2," in response.content.decode("utf-8")


# --------------------------------------------------------------------------- licence pools


def test_licence_pool_export_writes_pool_names_and_imported_keys_as_text(staff_client):
    pools = []
    for i, prefix in enumerate(TRIGGER_PREFIXES):
        pool = LicensePool.objects.create(
            name=hostile(f"pool{i}", prefix), product=ProductFactory(), total_keys=1
        )
        LicenseKey.objects.create(
            license_pool=pool,
            key=f"{prefix}POOLKEY-{i}",
            key_type=f"{prefix}type{i}",
            status=f"{prefix}s{i}",
            max_activations=5,
        )
        pools.append(pool)

    response = _post_action(
        staff_client, "admin:catalog_licensepool_changelist", "export_pool_keys", pools
    )

    assert response.status_code == 200
    assert_no_live_formula(response)
    for pool in pools:
        key = LicenseKey.objects.get(license_pool=pool)
        assert_neutralised(response, pool.name, key.key, key.key_type, key.status)


def test_licence_pool_export_keeps_a_semicolon_name_in_one_cell(staff_client):
    pool = LicensePool.objects.create(name=SEMICOLON_VALUE, product=ProductFactory(), total_keys=1)
    LicenseKey.objects.create(license_pool=pool, max_activations=5)

    response = _post_action(
        staff_client, "admin:catalog_licensepool_changelist", "export_pool_keys", [pool]
    )

    assert_semicolon_locale_safe(response)
    assert csv_rows(response)[1][3] == "5"
    assert ",5," in response.content.decode("utf-8")


# --------------------------------------------------------------------------- digital assets


def test_digital_asset_report_writes_every_text_column_as_text(staff_client):
    assets = [_asset(i, prefix) for i, prefix in enumerate(TRIGGER_PREFIXES)]

    response = _post_action(
        staff_client, "admin:catalog_digitalasset_changelist", "export_asset_report", assets
    )

    assert response.status_code == 200
    assert_no_live_formula(response)
    for asset in assets:
        assert_neutralised(
            response,
            asset.filename,
            asset.product.name,
            asset.product.sku,
            asset.version,
            asset.file_type,
        )


def test_digital_asset_report_keeps_a_semicolon_file_name_in_one_cell(staff_client):
    asset = DigitalAsset.objects.create(
        product=ProductFactory(digital=True), filename=SEMICOLON_VALUE, file_size=1024
    )

    response = _post_action(
        staff_client, "admin:catalog_digitalasset_changelist", "export_asset_report", [asset]
    )

    assert_semicolon_locale_safe(response)
    header, row = csv_rows(response)
    columns = dict(zip(header, row, strict=True))
    assert (columns["Total Downloads"], columns["License Keys Generated"]) == ("0", "0")
