"""Voucher text never runs as a formula in the CSV or Excel export, and re-imports unchanged."""

import csv
import io
from decimal import Decimal

import openpyxl
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from tests.factories import UserFactory
from vouchers.models import VoucherCode
from vouchers.services.voucher_importer import (
    EXPORT_COLUMNS,
    export_queryset,
    import_batch,
    parse_file,
)

pytestmark = pytest.mark.django_db

FORMULA_NAME = '=HYPERLINK("http://attacker.invalid","Claim")'


@pytest.fixture
def vouchers():
    VoucherCode.objects.create(
        code="FORMULA-1",
        name=FORMULA_NAME,
        description="+cmd|' /C calc'!A0",
        discount_type="percentage",
        discount_value=Decimal("10.00"),
        application_scope="cart",
    )
    return VoucherCode.objects.filter(code="FORMULA-1")


def test_csv_export_neutralises_voucher_text(vouchers):
    response = export_queryset(vouchers, fmt="csv")

    row = list(csv.reader(io.StringIO(response.content.decode("utf-8"))))[1]
    assert row[1:3] == ["'" + FORMULA_NAME, "'+cmd|' /C calc'!A0"]


def test_excel_export_stores_voucher_text_as_text_not_a_formula(vouchers):
    response = export_queryset(vouchers, fmt="xlsx")

    sheet = openpyxl.load_workbook(io.BytesIO(response.content)).active
    name = sheet.cell(row=2, column=EXPORT_COLUMNS.index("name") + 1)
    assert (name.value, name.data_type) == ("'" + FORMULA_NAME, "s")
    current_uses = sheet.cell(row=2, column=EXPORT_COLUMNS.index("current_uses") + 1)
    assert current_uses.data_type == "n"


def _export_delete_and_re_import(queryset, fmt):
    exported = export_queryset(queryset, fmt=fmt).content
    queryset.delete()
    parsed = parse_file(SimpleUploadedFile(f"vouchers.{fmt}", exported))
    return import_batch(
        parsed=parsed,
        mapping={"code": "code", "name": "name", "description": "description"},
        batch_settings={
            "discount_type": "percentage",
            "discount_value": Decimal("10.00"),
            "application_scope": "cart",
            "start_date": timezone.now(),
            "is_active": True,
        },
        dup_strategy="skip",
        user=UserFactory(),
    )


@pytest.mark.parametrize("fmt", ["csv", "xlsx"])
def test_exported_vouchers_re_import_with_their_text_unchanged(vouchers, fmt):
    result = _export_delete_and_re_import(vouchers, fmt)

    assert result.imported == 1
    restored = VoucherCode.objects.get(code="FORMULA-1")
    assert (restored.name, restored.description) == (FORMULA_NAME, "+cmd|' /C calc'!A0")


@pytest.mark.parametrize("fmt", ["csv", "xlsx"])
def test_text_that_already_starts_with_an_apostrophe_re_imports_unchanged(fmt):
    VoucherCode.objects.create(
        code="'-CODE-1",
        name="'=already text",
        description="''-twice",
        discount_type="percentage",
        discount_value=Decimal("10.00"),
        application_scope="cart",
    )

    result = _export_delete_and_re_import(VoucherCode.objects.filter(code="'-CODE-1"), fmt)

    assert result.imported == 1
    restored = VoucherCode.objects.get(code="'-CODE-1")
    assert (restored.name, restored.description) == ("'=already text", "''-twice")
