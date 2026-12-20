"""A stock export re-imports with every SKU and warehouse code found, whatever they start with."""

import csv
import io

import pytest
from django.core.management import call_command

from catalog.models import StockItem
from tests.factories import ProductFactory, StockItemFactory, WarehouseFactory

pytestmark = pytest.mark.django_db

# SKUs and warehouse codes that start a formula, and ones a merchant typed with an apostrophe.
CODES = ["=X-0", "+X-1", "-X-2", "@X-3", "'plain-4", "'-X-5", "''=X-6", "'  @X-7", "' '=X-8"]


def _items(codes):
    return [
        StockItemFactory(
            product=ProductFactory(sku=f"{code}-SKU", track_inventory=True),
            warehouse=WarehouseFactory(code=f"{code}-WH", name=f"Warehouse {i}"),
            on_hand=7,
        )
        for i, code in enumerate(codes)
    ]


def _on_hand(items):
    return {item.pk: StockItem.objects.get(pk=item.pk).on_hand for item in items}


def _run_import(path):
    output = io.StringIO()
    call_command("import_stock", input=str(path), mode="replace", stdout=output)
    return output.getvalue()


def test_every_exported_row_re_imports_to_its_own_product_and_warehouse(tmp_path):
    items = _items(CODES)
    exported = tmp_path / "stock.csv"
    call_command("export_stock", output=str(exported), stdout=io.StringIO())
    StockItem.objects.filter(pk__in=[item.pk for item in items]).update(on_hand=1)

    log = _run_import(exported)

    assert "Errors:  0" in log, log
    assert _on_hand(items) == {item.pk: 7 for item in items}


def test_the_apostrophes_make_no_difference_to_what_import_stock_does(tmp_path):
    """Importing the export changes stock exactly as a file written without the guard would.

    import_stock trims spaces around a SKU, so a SKU that itself starts with spaces is
    not found either way; the apostrophes do not change that.
    """
    items = _items(["=X-0", "+X-1", "-X-2", "@X-3", "  =X-9", "\t+X-10"])
    exported = tmp_path / "stock.csv"
    call_command("export_stock", output=str(exported), stdout=io.StringIO())
    unguarded = tmp_path / "unguarded.csv"
    with unguarded.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Product SKU", "Warehouse Code", "On Hand"])
        for item in items:
            writer.writerow([item.product.sku, item.warehouse.code, 7])

    StockItem.objects.filter(pk__in=[item.pk for item in items]).update(on_hand=1)
    _run_import(unguarded)
    after_unguarded = _on_hand(items)
    StockItem.objects.filter(pk__in=[item.pk for item in items]).update(on_hand=1)
    _run_import(exported)

    assert _on_hand(items) == after_unguarded
    assert sorted(after_unguarded.values()) == [1, 1, 7, 7, 7, 7]
