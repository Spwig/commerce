"""How a spreadsheet would read an exported file, for the export tests in this package.

These checks deliberately do not import ``core.spreadsheet_safety``: they describe what
Excel, LibreOffice and Google Sheets do with a cell, so they also hold against an export
that does not use the shared helper at all.
"""

import csv
import io
import re

import openpyxl

# A cell whose text starts with one of these (also after leading spaces) runs as a formula.
FORMULA_TRIGGERS = ("=", "+", "-", "@", "\t", "\r", "\n")

# One hostile value per way a spreadsheet can be made to start a formula.
TRIGGER_PREFIXES = ("=", "+", "-", "@", "  =", "\t=", "\r=", "\n=")

# A plain number such as -5, 12.50 or -1,234.50: a spreadsheet reads it as a number, not a
# formula.
PLAIN_NUMBER = re.compile(r"^[+-]?(\d+|\d{1,3}(,\d{3})+)(\.\d+)?$")

# Quoting is what keeps this in one cell when the spreadsheet splits columns on ";".
SEMICOLON_VALUE = "x;=1+1"


def hostile(tag, prefix="="):
    """A value that runs as a formula when opened, marked with ``tag`` to find its column."""
    return f'{prefix}HYPERLINK("http://attacker.invalid/{tag}","{tag}")'


def hostile_values(tag):
    """One hostile value for ``tag`` per formula trigger."""
    return [hostile(f"{tag}{i}", prefix) for i, prefix in enumerate(TRIGGER_PREFIXES)]


def starts_formula(text):
    """True when a spreadsheet would run ``text`` as a formula."""
    if not isinstance(text, str) or not text:
        return False
    if PLAIN_NUMBER.match(text.strip()):
        return False
    return text[0] in FORMULA_TRIGGERS or text.lstrip()[:1] in FORMULA_TRIGGERS


def as_text(body):
    """The decoded text of an export body (bytes, str or a response)."""
    if hasattr(body, "streaming_content"):
        body = b"".join(body.streaming_content)
    elif hasattr(body, "content"):
        body = body.content
    if isinstance(body, bytes):
        body = body.decode("utf-8-sig")
    return body


def csv_rows(body):
    """The rows of a CSV export, read the way a comma-locale spreadsheet reads them."""
    return list(csv.reader(io.StringIO(as_text(body))))


def csv_cells(body):
    """Every cell of a CSV export."""
    return [cell for row in csv_rows(body) for cell in row]


def assert_no_live_formula(body):
    """No cell of the CSV export would run as a formula in a comma-locale spreadsheet."""
    live = [cell for cell in csv_cells(body) if starts_formula(cell)]
    assert live == [], f"cells that would run as formulas: {live!r}"


def assert_neutralised(body, *values):
    """Each value appears with an apostrophe in front, and never as it was."""
    cells = csv_cells(body)
    for value in values:
        assert "'" + value in cells, f"{value!r} is not in the export as text: {cells!r}"
        assert value not in cells, f"{value!r} is in the export as a live formula"


def semicolon_locale_cells(body):
    """The cells a spreadsheet that separates columns with ";" would make of a CSV export.

    Such a spreadsheet keeps text between double quotes together and starts a new cell at
    every ";" outside quotes. Returns the cells that start in the middle of a CSV field,
    which is where a value such as x;=1+1 would put a formula.
    """
    text = as_text(body)
    new_cells = []
    in_quotes = False
    current = []
    at_record_start = True
    for char in text:
        if char == '"':
            in_quotes = not in_quotes
            current.append(char)
        elif char == ";" and not in_quotes:
            if not at_record_start:
                new_cells.append("".join(current))
            current = []
            at_record_start = False
        elif char in "\r\n" and not in_quotes:
            if not at_record_start:
                new_cells.append("".join(current))
            current = []
            at_record_start = True
        else:
            current.append(char)
    if current and not at_record_start:
        new_cells.append("".join(current))
    return new_cells


def assert_semicolon_locale_safe(body, value=SEMICOLON_VALUE):
    """``value`` is one quoted cell, and no ";" outside quotes starts a formula cell."""
    text = as_text(body)
    quoted = '"' + value.replace('"', '""') + '"'
    assert re.search(r"(^|,)" + re.escape(quoted) + r"(,|\r?\n|$)", text, re.M), (
        f"{value!r} is not written as one quoted cell"
    )
    live = [cell for cell in semicolon_locale_cells(text) if starts_formula(cell.strip('"'))]
    assert live == [], f"cells a ';' spreadsheet would run as formulas: {live!r}"


def assert_unquoted_number(body, number):
    """``number`` is written as a bare number, so a spreadsheet keeps it numeric."""
    text = as_text(body)
    assert re.search(r"(^|,)" + re.escape(str(number)) + r"(,|\r?\n|$)", text, re.M), (
        f"{number!r} is not a bare number in the export"
    )


def xlsx_cells(content):
    """Every non-empty cell of every sheet of an .xlsx export, as openpyxl loads it."""
    workbook = openpyxl.load_workbook(io.BytesIO(as_text_bytes(content)))
    return [
        cell
        for sheet in workbook.worksheets
        for row in sheet.iter_rows()
        for cell in row
        if cell.value is not None
    ]


def as_text_bytes(content):
    """The raw bytes of an .xlsx export (bytes or a response)."""
    if hasattr(content, "streaming_content"):
        return b"".join(content.streaming_content)
    return content.content if hasattr(content, "content") else content


def assert_xlsx_has_no_live_formula(content):
    """No cell of the workbook is a formula, and no text cell would start one."""
    formulas = [cell.coordinate for cell in xlsx_cells(content) if cell.data_type == "f"]
    assert formulas == [], f"formula cells: {formulas}"
    live = [
        cell.value
        for cell in xlsx_cells(content)
        if isinstance(cell.value, str) and starts_formula(cell.value)
    ]
    assert live == [], f"text cells that would run as formulas: {live!r}"


def xlsx_cell_for(content, text):
    """The cell whose value is ``text``."""
    matches = [cell for cell in xlsx_cells(content) if cell.value == text]
    assert matches, f"no cell holds {text!r}"
    return matches[0]
