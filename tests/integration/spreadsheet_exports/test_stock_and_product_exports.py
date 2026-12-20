"""Product, SKU, warehouse and region names export as text from every stock and product export.

Imported catalogues bring these names in from other platforms, so any of them can start a
formula. Quantities stay numbers.
"""

import io
import json
from decimal import Decimal

import pytest
from django.core.management import call_command
from django.test import Client
from django.urls import reverse

from tests.factories import (
    ProductFactory,
    SalesRegionFactory,
    StockItemFactory,
    UserFactory,
    WarehouseFactory,
)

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


def _stock_item(i, prefix):
    region = SalesRegionFactory(name=hostile(f"region{i}", prefix), code=f"{prefix}R{i}")
    warehouse = WarehouseFactory(
        name=hostile(f"warehouse{i}", prefix), code=f"{prefix}WH{i}", region=region
    )
    product = ProductFactory(
        name=hostile(f"product{i}", prefix), sku=f"{prefix}SKU-{i}", track_inventory=True
    )
    return StockItemFactory(product=product, warehouse=warehouse, on_hand=7, allocated=2)


def _stock_text(item):
    """The text columns of a stock row, as the store holds them."""
    return [
        item.product.name,
        item.product.sku,
        item.warehouse.name,
        item.warehouse.code,
        item.warehouse.region.name,
        item.warehouse.region.code,
    ]


@pytest.fixture
def stock_items():
    """One stock item per formula trigger, with it in every name and code."""
    return [_stock_item(i, prefix) for i, prefix in enumerate(TRIGGER_PREFIXES)]


@pytest.fixture
def staff_client():
    client = Client()
    client.force_login(UserFactory(staff=True))
    return client


def _stock_report(client, items):
    return client.post(
        reverse("admin:catalog_stockitem_changelist"),
        {"action": "export_stock_report", "_selected_action": [item.pk for item in items]},
    )


def _bulk_action(client, action, products):
    return client.post(
        reverse("admin:catalog_product_bulk_action"),
        data=json.dumps({"action": action, "product_ids": [p.pk for p in products]}),
        content_type="application/json",
    )


# --------------------------------------------------------------------------- stock report


def test_stock_report_writes_every_name_and_sku_as_text(staff_client, stock_items):
    response = _stock_report(staff_client, stock_items)

    assert response.status_code == 200
    assert_no_live_formula(response)
    for item in stock_items:
        # The report lists product, SKU, warehouse and region names (not the codes).
        product, sku, warehouse, _code, region, _region_code = _stock_text(item)
        assert_neutralised(response, product, sku, warehouse, region)


def test_stock_report_keeps_a_semicolon_product_name_in_one_cell(staff_client):
    item = StockItemFactory(product=ProductFactory(name=SEMICOLON_VALUE, track_inventory=True))

    response = _stock_report(staff_client, [item])

    assert_semicolon_locale_safe(response)


def test_stock_report_quantities_stay_numbers(staff_client):
    item = StockItemFactory(on_hand=9, allocated=2, low_stock_threshold=4)

    response = _stock_report(staff_client, [item])

    row = csv_rows(response)[1]
    assert row[4:8] == ["9", "2", "7", "4"]
    # On hand, allocated, available and threshold are bare numbers, not quoted text.
    assert ",9,2,7,4," in response.content.decode("utf-8")


# --------------------------------------------------------------------------- export_stock


def test_export_stock_command_writes_every_name_and_code_as_text(stock_items, tmp_path):
    output = tmp_path / "stock.csv"

    call_command("export_stock", output=str(output), stdout=io.StringIO())

    body = output.read_bytes()
    assert_no_live_formula(body)
    for item in stock_items:
        assert_neutralised(body, *_stock_text(item))


def test_export_stock_command_keeps_a_semicolon_warehouse_name_in_one_cell(tmp_path):
    StockItemFactory(warehouse=WarehouseFactory(name=SEMICOLON_VALUE, code="SEMI"))
    output = tmp_path / "stock.csv"

    call_command("export_stock", output=str(output), stdout=io.StringIO())

    assert_semicolon_locale_safe(output.read_bytes())


def test_export_stock_command_quantities_stay_numbers(tmp_path):
    StockItemFactory(on_hand=9, allocated=2, low_stock_threshold=4)
    output = tmp_path / "stock.csv"

    call_command("export_stock", output=str(output), stdout=io.StringIO())

    assert ',9,2,7,4,"IN_STOCK"' in output.read_text(encoding="utf-8")


# --------------------------------------------------------------------------- product list


def test_product_list_export_writes_every_name_and_sku_as_text(staff_client, stock_items):
    products = [item.product for item in stock_items]

    response = _bulk_action(staff_client, "export", products)

    assert response.status_code == 200
    assert response["Content-Type"] == "text/csv"
    assert_no_live_formula(response)
    for product in products:
        assert_neutralised(response, product.name, product.sku)


def test_product_list_export_keeps_a_semicolon_name_in_one_cell_and_ids_numeric(staff_client):
    product = ProductFactory(name=SEMICOLON_VALUE)

    response = _bulk_action(staff_client, "export", [product])

    assert_semicolon_locale_safe(response)
    assert response.content.decode("utf-8").splitlines()[1].startswith(f"{product.pk},")


# --------------------------------------------------------------------------- customs


def _customs_product(i, prefix):
    return ProductFactory(
        name=hostile(f"customs{i}", prefix),
        sku=f"{prefix}CUSTOMS-{i}",
        hs_code=f"{prefix}1+{i}",
        # Two letters at most: "=A", or the whitespace and the trigger.
        country_of_origin=prefix + "A" if len(prefix) == 1 else prefix[-2:],
        export_license_number=f"{prefix}LIC-{i}",
        unit_price_for_customs=Decimal("12.50"),
    )


def test_customs_export_writes_every_customs_text_column_as_text(staff_client):
    products = [_customs_product(i, prefix) for i, prefix in enumerate(TRIGGER_PREFIXES)]

    response = _bulk_action(staff_client, "export_customs", products)

    assert response.status_code == 200
    assert_no_live_formula(response)
    for product in products:
        assert_neutralised(
            response,
            product.sku,
            product.name,
            product.hs_code,
            product.country_of_origin,
            product.export_license_number,
        )


def test_customs_export_keeps_the_declared_value_a_number(staff_client):
    product = ProductFactory(
        name=SEMICOLON_VALUE,
        sku="CUSTOMS-NUM",
        hs_code="610910",
        country_of_origin="DE",
        unit_price_for_customs=Decimal("12.50"),
    )

    response = _bulk_action(staff_client, "export_customs", [product])

    assert_semicolon_locale_safe(response)
    assert ',"DE",12.50,' in response.content.decode("utf-8")
