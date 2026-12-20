"""Product and warehouse names never run as formulas in stock exports, and re-import unchanged."""

import csv
import io

import pytest
from django.core.management import call_command
from django.test import Client
from django.urls import reverse

from tests.factories import ProductFactory, StockItemFactory, UserFactory, WarehouseFactory

FORMULA_NAME = '=HYPERLINK("http://attacker.invalid","Open")'


@pytest.fixture
def stock_item(db):
    product = ProductFactory(name=FORMULA_NAME, sku="-SKU-1", track_inventory=True)
    warehouse = WarehouseFactory(code="WH-FORMULA", name="@Warehouse")
    return StockItemFactory(product=product, warehouse=warehouse, on_hand=7)


def test_stock_report_action_neutralises_formulas_and_keeps_counts_numeric(stock_item):
    client = Client()
    client.force_login(UserFactory(staff=True))

    response = client.post(
        reverse("admin:catalog_stockitem_changelist"),
        {"action": "export_stock_report", "_selected_action": [stock_item.pk]},
    )

    body = response.content.decode("utf-8")
    product, sku, warehouse, _region, on_hand = list(csv.reader(io.StringIO(body)))[1][:5]
    assert (product, sku, warehouse) == ("'" + FORMULA_NAME, "'-SKU-1", "'@Warehouse")
    assert on_hand == "7"
    assert ",7," in body  # written as a number, not quoted text


def test_export_stock_command_neutralises_formulas(stock_item, tmp_path):
    output = tmp_path / "stock.csv"

    call_command("export_stock", output=str(output), stdout=io.StringIO())

    rows = list(csv.reader(output.open(encoding="utf-8")))
    assert rows[1][:4] == ["'-SKU-1", "'" + FORMULA_NAME, "WH-FORMULA", "'@Warehouse"]


def test_export_stock_file_re_imports_with_a_formula_like_sku(stock_item, tmp_path):
    output = tmp_path / "stock.csv"
    call_command("export_stock", output=str(output), stdout=io.StringIO())
    stock_item.on_hand = 2
    stock_item.save(update_fields=["on_hand"])

    call_command("import_stock", input=str(output), mode="replace", stdout=io.StringIO())

    stock_item.refresh_from_db()
    assert stock_item.on_hand == 7  # the row for "-SKU-1" was found and applied


def test_a_sku_that_really_starts_with_an_apostrophe_re_imports_to_the_same_product(db, tmp_path):
    product = ProductFactory(name="Quoted", sku="'-SKU-1", track_inventory=True)
    warehouse = WarehouseFactory(code="WH-QUOTE", name="Quote warehouse")
    stock_item = StockItemFactory(product=product, warehouse=warehouse, on_hand=4)
    output = tmp_path / "stock.csv"
    call_command("export_stock", output=str(output), stdout=io.StringIO())
    stock_item.on_hand = 1
    stock_item.save(update_fields=["on_hand"])

    call_command("import_stock", input=str(output), mode="replace", stdout=io.StringIO())

    stock_item.refresh_from_db()
    assert stock_item.on_hand == 4
