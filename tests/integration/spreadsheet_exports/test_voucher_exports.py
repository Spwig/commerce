"""Voucher exports write text as text, keep numbers numeric, and re-import unchanged.

The CSV and Excel exports are the admin actions on the voucher list. The re-import goes
through the voucher import wizard (upload page, then preview page), as a merchant would.
"""

import csv
import io
from decimal import Decimal

import openpyxl
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse

from tests.factories import UserFactory
from vouchers.models import VoucherCode
from vouchers.services.voucher_importer import EXPORT_COLUMNS, _voucher_row

from .sheet_checks import (
    SEMICOLON_VALUE,
    TRIGGER_PREFIXES,
    assert_neutralised,
    assert_no_live_formula,
    assert_semicolon_locale_safe,
    assert_xlsx_has_no_live_formula,
    csv_rows,
    hostile,
    xlsx_cell_for,
)

pytestmark = pytest.mark.django_db

TEXT_COLUMNS = ("code", "name", "description", "external_id")


def _voucher(code, name, description="", external_id=""):
    return VoucherCode.objects.create(
        code=code,
        name=name,
        description=description,
        external_id=external_id,
        discount_type="percentage",
        discount_value=Decimal("10.00"),
        application_scope="cart",
        max_uses_total=100,
        days_valid=30,
        current_uses=7,
    )


@pytest.fixture
def vouchers():
    """Per trigger: a voucher with it in every text column."""
    return [
        _voucher(
            # Codes are typed without surrounding spaces; the rest is free text.
            code=f"{prefix.strip()}CODE-{i}",
            name=hostile(f"name{i}", prefix),
            description=hostile(f"description{i}", prefix),
            external_id=f"{prefix}ext-{i}",
        )
        for i, prefix in enumerate(TRIGGER_PREFIXES)
    ]


@pytest.fixture
def staff_client():
    client = Client()
    client.force_login(UserFactory(staff=True))
    return client


def _export(client, action, vouchers):
    response = client.post(
        reverse("admin:vouchers_vouchercode_changelist"),
        {"action": action, "_selected_action": [v.pk for v in vouchers]},
    )
    assert response.status_code == 200
    return response


def _text(voucher):
    return [getattr(voucher, column) for column in TEXT_COLUMNS]


# --------------------------------------------------------------------------- CSV


def test_csv_export_writes_every_voucher_text_column_as_text(staff_client, vouchers):
    response = _export(staff_client, "export_vouchers", vouchers)

    assert response["Content-Type"] == "text/csv"
    assert_no_live_formula(response)
    for voucher in vouchers:
        assert_neutralised(response, *_text(voucher))


def test_csv_export_keeps_a_semicolon_description_in_one_cell(staff_client):
    voucher = _voucher("SEMI", "Semicolon", description=SEMICOLON_VALUE)

    response = _export(staff_client, "export_vouchers", [voucher])

    assert_semicolon_locale_safe(response)


def test_csv_export_keeps_counts_numbers_and_flags_bare(staff_client):
    voucher = _voucher("NUMBERS", "Numbers")

    response = _export(staff_client, "export_vouchers", [voucher])

    columns = dict(zip(*csv_rows(response), strict=True))
    assert (columns["days_valid"], columns["max_uses_total"], columns["current_uses"]) == (
        "30",
        "100",
        "7",
    )
    line = response.content.decode("utf-8").splitlines()[1]
    # days_valid, max_uses_total, (no per-customer limit), current_uses: bare numbers.
    assert ',30,100,"",7,' in line
    # The five yes/no flags are bare, so the spreadsheet reads TRUE/FALSE.
    flags = [columns[name] for name in EXPORT_COLUMNS[15:20]]
    assert "," + ",".join(flags) + "," in line
    assert set(flags) <= {"True", "False"}


# --------------------------------------------------------------------------- Excel


def test_excel_export_stores_every_voucher_text_column_as_text(staff_client, vouchers):
    response = _export(staff_client, "export_vouchers_xlsx", vouchers)

    assert_xlsx_has_no_live_formula(response)
    for voucher in vouchers:
        for value in _text(voucher):
            cell = xlsx_cell_for(response, "'" + value)
            assert cell.data_type == "s", (value, cell.data_type)


def test_excel_export_keeps_counts_numeric_and_flags_boolean(staff_client):
    voucher = _voucher("NUMBERS", "Numbers")

    response = _export(staff_client, "export_vouchers_xlsx", [voucher])

    sheet = openpyxl.load_workbook(io.BytesIO(response.content)).active
    cells = dict(zip([cell.value for cell in sheet[1]], sheet[2], strict=True))
    for column, value in (("days_valid", 30), ("max_uses_total", 100), ("current_uses", 7)):
        assert (cells[column].value, cells[column].data_type) == (value, "n")
    assert (cells["is_active"].value, cells["is_active"].data_type) == (True, "b")


# --------------------------------------------------------------------------- round trip


def _reimport(client, filename, content):
    """Upload an export through the voucher import wizard and confirm the preview."""
    upload = client.post(
        reverse("admin:vouchers_vouchercode_import"),
        {
            "file": SimpleUploadedFile(filename, content),
            "discount_type": "percentage",
            "discount_value": "10.00",
            "application_scope": "cart",
            "currency_code": "USD",
            "is_active": "on",
        },
    )
    assert upload.status_code == 302, upload.content[:2000]
    confirm = client.post(
        reverse("admin:vouchers_vouchercode_import_preview"),
        {**{f"map_{column}": column for column in TEXT_COLUMNS}, "duplicate_strategy": "skip"},
    )
    assert confirm.status_code == 302, confirm.content[:2000]


def _snapshot(vouchers):
    return {v.code: [v.name, v.description, v.external_id] for v in vouchers}


def _reimported(codes):
    return {
        v.code: [v.name, v.description, v.external_id]
        for v in VoucherCode.objects.filter(code__in=codes)
    }


@pytest.mark.parametrize(
    "action, filename",
    [("export_vouchers", "vouchers.csv"), ("export_vouchers_xlsx", "vouchers.xlsx")],
)
def test_exported_vouchers_re_import_with_their_text_unchanged(
    staff_client, vouchers, action, filename
):
    plain = _voucher("PLAIN", "'plain", description="it's fine", external_id="'00123")
    exported = [*vouchers, plain]
    before = _snapshot(exported)
    content = _export(staff_client, action, exported).content
    VoucherCode.objects.all().delete()

    _reimport(staff_client, filename, content)

    # The importer trims spaces around every cell, so a value that starts with spaces
    # comes back without them, exactly as it would from a file without the apostrophes.
    expected = {code: [text.strip() for text in texts] for code, texts in before.items()}
    assert _reimported(before) == expected
    # Text that starts a formula without leading spaces comes back exactly.
    assert _reimported(["=CODE-0", "+CODE-1", "-CODE-2", "@CODE-3"]) == {
        code: before[code] for code in ["=CODE-0", "+CODE-1", "-CODE-2", "@CODE-3"]
    }
    # An apostrophe the merchant typed is theirs, and stays.
    assert _reimported(["PLAIN"]) == {"PLAIN": ["'plain", "it's fine", "'00123"]}


def test_the_apostrophes_make_no_difference_to_what_is_imported(staff_client, vouchers):
    """Importing the export gives the same vouchers as a file written without the guard."""
    before = _snapshot(vouchers)
    safe_export = _export(staff_client, "export_vouchers", vouchers).content
    unguarded = io.StringIO()
    writer = csv.writer(unguarded)
    writer.writerow(EXPORT_COLUMNS)
    for voucher in vouchers:
        writer.writerow(_voucher_row(voucher))
    VoucherCode.objects.all().delete()

    _reimport(staff_client, "unguarded.csv", unguarded.getvalue().encode("utf-8"))
    from_unguarded = _reimported(before)
    VoucherCode.objects.all().delete()
    _reimport(staff_client, "vouchers.csv", safe_export)

    assert _reimported(before) == from_unguarded
    assert len(from_unguarded) == len(vouchers)


def test_a_semicolon_description_re_imports_unchanged(staff_client):
    voucher = _voucher("SEMI", "Semicolon", description=SEMICOLON_VALUE)
    content = _export(staff_client, "export_vouchers", [voucher]).content
    voucher.delete()

    _reimport(staff_client, "vouchers.csv", content)

    assert VoucherCode.objects.get(code="SEMI").description == SEMICOLON_VALUE


@pytest.mark.parametrize(
    "action, filename",
    [("export_vouchers", "vouchers.csv"), ("export_vouchers_xlsx", "vouchers.xlsx")],
)
@pytest.mark.parametrize("name", ["'=1+1", "''-cmd", "'  @SUM(A1)", "'\t=1"])
def test_a_merchant_typed_apostrophe_before_a_formula_survives_a_round_trip(
    staff_client, action, filename, name
):
    voucher = _voucher("QUOTED", name)
    content = _export(staff_client, action, [voucher]).content
    voucher.delete()

    _reimport(staff_client, filename, content)

    assert VoucherCode.objects.get(code="QUOTED").name == name


def test_a_double_quote_far_down_the_file_re_imports_unchanged(staff_client):
    # The list is newest first, so the quoted voucher, created first, is the last row.
    quoted = _voucher("ZQUOTE", 'Say "hi"')
    plain = [_voucher(f"V{i:03d}", f"Voucher {i}") for i in range(80)]
    content = _export(staff_client, "export_vouchers", [quoted, *plain]).content
    assert b"ZQUOTE" not in content[:4096]
    VoucherCode.objects.all().delete()

    _reimport(staff_client, "vouchers.csv", content)

    assert VoucherCode.objects.get(code="ZQUOTE").name == 'Say "hi"'
