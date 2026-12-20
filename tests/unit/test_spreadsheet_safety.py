"""The shared guard that keeps exported cells from running as spreadsheet formulas."""

import csv
import datetime
import io
import itertools
import re
import unicodedata
from decimal import Decimal

import openpyxl
import pytest
from django.utils.translation import gettext_lazy
from djmoney.money import Money

from core.spreadsheet_safety import (
    FORMULA_TRIGGERS,
    MAX_CELL_LENGTH,
    SafeDictWriter,
    neutralise_formula,
    restore_neutralised,
    safe_csv_writer,
    safe_xlsx_row,
)


@pytest.mark.parametrize(
    "text",
    [
        '=HYPERLINK("http://example.invalid","x")',
        "+cmd|' /C calc'!A0",
        "-2+3",
        "@SUM(A1:A9)",
        "\t=1+1",
        "\r=1+1",
        "\n=1+1",
    ],
)
def test_text_starting_a_formula_is_prefixed_with_an_apostrophe(text):
    assert neutralise_formula(text) == "'" + text


@pytest.mark.parametrize("text", ["  =1+1", " \t+1", " @SUM(A1)", "\n\n-1"])
def test_formula_after_leading_whitespace_is_prefixed(text):
    assert neutralise_formula(text) == "'" + text


@pytest.mark.parametrize(
    "text",
    [
        "\uff1d1+1",  # full-width =
        "\uff0b1",  # full-width +
        "\uff0d1",  # full-width -
        "\uff20SUM(A1)",  # full-width @
        "\ufe661",  # small =
        "\u207c1",  # superscript =
        "\u200b=1+1",  # zero-width space
        "\ufeff=1+1",  # byte order mark
        "\u200e@x",  # left-to-right mark
        "\u00ad-1+1",  # soft hyphen
        " \u200b \uff1d1",
        "'\u200b=1",
    ],
)
def test_formula_behind_invisible_characters_or_in_full_width_is_prefixed(text):
    assert neutralise_formula(text) == "'" + text
    assert restore_neutralised("'" + text) == text


@pytest.mark.parametrize("text", ["\u200bplain", "\u200b'=1", "\uff21", "\u2212" + "5"])
def test_invisible_characters_before_plain_text_change_nothing(text):
    assert neutralise_formula(text) == text


@pytest.mark.parametrize("text", ["hello", "a=b", "1-2", "x@example.com", "'plain", "' '=1"])
def test_ordinary_text_is_left_alone(text):
    assert neutralise_formula(text) == text


@pytest.mark.parametrize(
    "text", ["-5", "+5", "-12.50", "-1,234.50", "1,234,567.89", "-0", "'-5", "''+1,000"]
)
def test_plain_numbers_keep_their_sign_without_an_apostrophe(text):
    assert neutralise_formula(text) == text
    assert restore_neutralised(text) == text


@pytest.mark.parametrize(
    "text",
    ["-1,23", "-1,2345", "-1.2.3", "-12.50 ", " -5", "-5e3", "-.5", "--5", "+-5", "-\u0663", "-5%"],
)
def test_text_that_only_looks_numeric_still_gets_an_apostrophe(text):
    assert neutralise_formula(text) == "'" + text


@pytest.mark.parametrize("text", ["'-SKU-1", "''=1+1", "'  @x", "'\n=1"])
def test_text_that_already_looks_neutralised_gets_one_more_apostrophe(text):
    # Otherwise the importer would take off an apostrophe the value really has.
    assert neutralise_formula(text) == "'" + text


@pytest.mark.parametrize(
    "value",
    [
        -5,
        -1.5,
        Decimal("-12.50"),
        datetime.date(2026, 1, 2),
        datetime.datetime(2026, 1, 2, 3, 4),
        datetime.time(3, 4),
        True,
    ],
)
def test_numbers_and_dates_are_left_alone(value):
    assert neutralise_formula(value) is value


@pytest.mark.parametrize(
    "value, expected",
    [
        (b"=1+1", "'=1+1"),
        (bytearray(b"@SUM(A1)"), "'@SUM(A1)"),
        (b"=\xff", "'=\ufffd"),
        (b"plain", "plain"),
    ],
)
def test_bytes_are_decoded_and_checked_as_text(value, expected):
    assert neutralise_formula(value) == expected


class _UserText:
    def __str__(self):
        return '=HYPERLINK("http://attacker.invalid")'


def test_other_objects_are_checked_as_the_text_they_show():
    assert neutralise_formula(_UserText()) == '\'=HYPERLINK("http://attacker.invalid")'
    amount = Money("-3.00", "USD")
    assert neutralise_formula(amount) == "'" + str(amount)
    assert neutralise_formula(Money("3.00", "USD")) == str(Money("3.00", "USD"))


def test_bytes_never_become_a_formula_cell_in_excel():
    workbook = openpyxl.Workbook(write_only=True)
    sheet = workbook.create_sheet("Export")
    sheet.append(safe_xlsx_row(sheet, [b"=1+1"]))
    buffer = io.BytesIO()
    workbook.save(buffer)
    buffer.seek(0)

    cell = openpyxl.load_workbook(buffer).worksheets[-1]["A1"]
    assert (cell.value, cell.data_type) == ("'=1+1", "s")


@pytest.mark.parametrize("value", [None, ""])
def test_empty_values_are_left_alone(value):
    assert neutralise_formula(value) == value


def test_a_lazily_translated_label_is_checked_as_text():
    assert neutralise_formula(gettext_lazy("=1+1")) == "'=1+1"


@pytest.mark.parametrize(
    "text", ["=1+1", "+cmd", "-5", "@SUM(A1)", "\t=1", "\r=1", "\n=1", "  =1+1"]
)
def test_restoring_a_neutralised_value_gives_back_the_original(text):
    assert restore_neutralised(neutralise_formula(text)) == text


@pytest.mark.parametrize(
    "value", ["'plain", "'", "' '=1", "it's", "plain", "", None, -5, Decimal("-1")]
)
def test_restoring_leaves_anything_neutralise_formula_did_not_write_alone(value):
    assert restore_neutralised(value) == value


# Every string of up to four of these pieces: triggers, apostrophes, whitespace, text and
# number punctuation.
PIECES = [
    *["'", "=", "+", "-", "@", "\t", "\r", "\n", " ", "\u00a0", "a", "1", ",", "."],
    *["\uff1d", "\u200b", "\ufeff"],  # full-width =, zero-width space, byte order mark
]
GENERATED = ["".join(p) for n in range(5) for p in itertools.product(PIECES, repeat=n)]


def _first_shown(text):
    visible = [c for c in text if not c.isspace() and unicodedata.category(c) != "Cf"]
    return unicodedata.normalize("NFKC", visible[0])[:1] if visible else ""


# Read by a spreadsheet as a number, so it may keep its sign.
PLAIN_NUMBER = re.compile(r"[+-]?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?")


def test_every_generated_string_round_trips_and_never_starts_a_formula():
    for text in GENERATED:
        exported = neutralise_formula(text)
        assert restore_neutralised(exported) == text, repr(text)
        if PLAIN_NUMBER.fullmatch(exported):
            continue
        assert exported[:1] not in FORMULA_TRIGGERS, repr(text)
        assert _first_shown(exported) not in FORMULA_TRIGGERS, repr(text)


def test_safe_csv_writer_neutralises_every_cell_and_keeps_numbers_numeric():
    out = io.StringIO()
    writer = safe_csv_writer(out)
    writer.writerow(["=1+1", -5, Decimal("-2.50"), None, "plain"])
    writer.writerows([["@x", 1]])

    assert out.getvalue().splitlines() == ['"\'=1+1",-5,-2.50,"","plain"', '"\'@x",1']


def test_safe_csv_writer_quotes_text_so_a_semicolon_cannot_split_a_cell():
    out = io.StringIO()
    safe_csv_writer(out).writerow(["x;=1+1"])

    assert out.getvalue().strip() == '"x;=1+1"'


def test_safe_dict_writer_neutralises_every_cell():
    out = io.StringIO()
    writer = SafeDictWriter(out, fieldnames=["name", "total"])
    writer.writeheader()
    writer.writerow({"name": "-cmd", "total": Decimal("-1")})
    writer.writerows([{"name": "+x", "total": 2}])

    rows = list(csv.reader(io.StringIO(out.getvalue())))
    assert rows == [["name", "total"], ["'-cmd", "-1"], ["'+x", "2"]]


def _utf16_units(text):
    return len(text.encode("utf-16-le")) // 2


def test_csv_writers_cut_text_to_what_one_cell_holds():
    out = io.StringIO()
    safe_csv_writer(out).writerow(["=" + "a" * 40000, "\U0001f600" * 20000, "short"])
    SafeDictWriter(out, fieldnames=["text"]).writerow({"text": "b" * 40000})

    rows = list(csv.reader(io.StringIO(out.getvalue())))
    formula, emoji, short = rows[0]
    assert len(formula) == MAX_CELL_LENGTH and formula.startswith("'=")
    # 16,383 emoji take 32,766 units; half of the next one is not kept.
    assert _utf16_units(emoji) == MAX_CELL_LENGTH - 1
    assert short == "short"
    assert len(rows[1][0]) == MAX_CELL_LENGTH


def test_excel_rows_cut_text_to_what_one_cell_holds():
    workbook = openpyxl.Workbook(write_only=True)
    sheet = workbook.create_sheet("Export")
    sheet.append(safe_xlsx_row(sheet, ["x" * 40000]))
    buffer = io.BytesIO()
    workbook.save(buffer)
    buffer.seek(0)

    assert len(openpyxl.load_workbook(buffer).worksheets[-1]["A1"].value) == MAX_CELL_LENGTH


def test_neutralise_and_restore_never_cut_text():
    text = "=" + "a" * 40000
    assert restore_neutralised(neutralise_formula(text)) == text


@pytest.mark.parametrize("write_only", [False, True])
def test_safe_xlsx_row_stores_text_as_text_never_as_a_formula(write_only):
    workbook = openpyxl.Workbook(write_only=write_only)
    sheet = workbook.create_sheet("Export") if write_only else workbook.active
    sheet.append(safe_xlsx_row(sheet, ["=1+1", "plain", 5, None]))
    buffer = io.BytesIO()
    workbook.save(buffer)
    buffer.seek(0)

    cells = list(openpyxl.load_workbook(buffer).worksheets[-1].iter_rows(values_only=False))[0]
    assert [(cell.value, cell.data_type) for cell in cells[:3]] == [
        ("'=1+1", "s"),
        ("plain", "s"),
        (5, "n"),
    ]
