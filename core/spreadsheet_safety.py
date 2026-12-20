"""
Exports that a spreadsheet opens.

Excel, LibreOffice and Google Sheets run a cell as a formula when its text starts with
``=``, ``+``, ``-`` or ``@`` (also after spaces, tabs or line breaks, invisible characters
such as a zero-width space, and in their full-width forms such as ``＝``). A customer name,
an address or a search term typed by a visitor can therefore run as a formula when the
merchant opens an export, for example ``=HYPERLINK(...)`` sending data elsewhere.

Every CSV or Excel export goes through this module. Text that would start a formula
gets an apostrophe in front, so the spreadsheet shows it as text. Only text is changed:
numbers and dates are written as they are, so those columns stay numeric. Anything else
is checked as the text the spreadsheet will show: bytes are decoded, and other objects
(translated labels, model instances, amounts with a currency) are turned into text.

An importer that reads one of these exports back (stock, vouchers) uses
``restore_neutralised`` to take that apostrophe off again, so a round trip leaves the
value unchanged. Use it only where the file is one of our own exports. For that to hold
for every value, text that already looks neutralised (apostrophes in front of text that
starts a formula, such as a SKU ``'-SKU-1``) gets one more apostrophe on export, and the
importer takes exactly one off.

The writers also cut text to 32,767 characters, the most one cell holds: a longer
string corrupts an Excel workbook, and Excel may split a longer CSV cell. Only the
writers cut, so neutralise_formula and restore_neutralised stay exact inverses.

The CSV writers also put every text cell in quotes. Without quotes, Excel in a language
that separates columns with ``;`` splits a cell such as ``x;=1+1`` in two, and the
second half would start with ``=``.
"""

import csv
import re
import unicodedata
from datetime import date, datetime, time
from decimal import Decimal

# What a spreadsheet reads as the start of a formula.
FORMULA_TRIGGERS = ("=", "+", "-", "@", "\t", "\r", "\n")

# A plain ASCII number such as "-12.50" or "-1,234.50": a spreadsheet reads it as a
# number, not a formula, so it keeps its sign without an apostrophe in front.
_PLAIN_NUMBER = re.compile(r"[+-]?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?")

# Values written as they are, so number and date columns stay numbers and dates.
PLAIN_VALUE_TYPES = (bool, int, float, Decimal, date, datetime, time)


def _as_cell_value(value):
    """Return ``value`` as it is when it is plain, else as the text a spreadsheet shows."""
    if value is None or isinstance(value, PLAIN_VALUE_TYPES):
        return value
    if isinstance(value, bytes | bytearray | memoryview):
        return bytes(value).decode("utf-8", errors="replace")
    return str(value)


def _first_visible_character(text):
    """The first character of ``text`` a spreadsheet shows, in its plain form, or ""."""
    for char in text:
        # Skip whitespace and invisible format characters (zero-width space, BOM, marks).
        if char.isspace() or unicodedata.category(char) == "Cf":
            continue
        # NFKC turns full-width and other compatibility forms, such as "＝", into "=".
        return unicodedata.normalize("NFKC", char)[:1]
    return ""


def _needs_apostrophe(text):
    """Whether an export puts an apostrophe in front of ``text``."""
    # Text that starts a formula, also after spaces or line breaks, and the same text
    # behind any number of apostrophes, which restore_neutralised would otherwise
    # shorten on import. Plain numbers are exempt.
    rest = text.lstrip("'")
    if _PLAIN_NUMBER.fullmatch(rest):
        return False
    return rest[:1] in FORMULA_TRIGGERS or _first_visible_character(rest) in FORMULA_TRIGGERS


def neutralise_formula(value):
    """Prefix text that a spreadsheet would run as a formula with an apostrophe."""
    value = _as_cell_value(value)
    if isinstance(value, str) and _needs_apostrophe(value):
        return "'" + value
    return value


def restore_neutralised(value):
    """Remove the apostrophe neutralise_formula put in front, when importing our own export."""
    if isinstance(value, str) and value[:1] == "'" and _needs_apostrophe(value[1:]):
        return value[1:]
    return value


# The most text one spreadsheet cell holds, counted in UTF-16 units as Excel does.
MAX_CELL_LENGTH = 32767


def _fit_cell(value):
    """Cut text to the most one spreadsheet cell holds."""
    if not isinstance(value, str) or len(value) <= MAX_CELL_LENGTH // 2:
        return value  # short enough even if every character takes two UTF-16 units
    units = value.encode("utf-16-le", errors="surrogatepass")
    if len(units) <= 2 * MAX_CELL_LENGTH:
        return value
    value = units[: 2 * MAX_CELL_LENGTH].decode("utf-16-le", errors="surrogatepass")
    if "\ud800" <= value[-1] <= "\udbff":
        value = value[:-1]  # don't keep half of a character that takes two units
    return value


def _export_cell(value):
    """Return ``value`` ready for a spreadsheet cell: formula neutralised, text cut to fit."""
    return _fit_cell(neutralise_formula(value))


def neutralise_row(row):
    """Return the cells of ``row`` ready for a spreadsheet export."""
    return [_export_cell(cell) for cell in row]


class SafeCsvWriter:
    """A ``csv.writer`` that neutralises formulas in every cell it writes."""

    def __init__(self, writer):
        self._writer = writer

    @property
    def dialect(self):
        """The dialect of the underlying writer."""
        return self._writer.dialect

    def writerow(self, row):
        """Write one row with formulas neutralised."""
        return self._writer.writerow(neutralise_row(row))

    def writerows(self, rows):
        """Write several rows with formulas neutralised."""
        for row in rows:
            self.writerow(row)


def safe_csv_writer(fileobj, **kwargs):
    """Return a CSV writer for a spreadsheet export: formulas neutralised, text quoted."""
    kwargs.setdefault("quoting", csv.QUOTE_NONNUMERIC)
    return SafeCsvWriter(csv.writer(fileobj, **kwargs))


class SafeDictWriter(csv.DictWriter):
    """A ``csv.DictWriter`` for a spreadsheet export: formulas neutralised, text quoted."""

    def __init__(self, fileobj, fieldnames, *args, **kwargs):
        kwargs.setdefault("quoting", csv.QUOTE_NONNUMERIC)
        super().__init__(fileobj, fieldnames, *args, **kwargs)

    def writerow(self, rowdict):
        """Write one row with formulas neutralised."""
        return super().writerow({key: _export_cell(value) for key, value in rowdict.items()})

    def writerows(self, rowdicts):
        """Write several rows with formulas neutralised."""
        for rowdict in rowdicts:
            self.writerow(rowdict)


def safe_xlsx_row(worksheet, values):
    """Return ``values`` for ``worksheet.append`` with every text cell stored as text."""
    from openpyxl.cell import WriteOnlyCell

    row = []
    for value in values:
        value = _export_cell(value)
        if isinstance(value, str):
            # openpyxl stores any string that starts with "=" as a formula unless told not to.
            cell = WriteOnlyCell(worksheet, value=value)
            cell.data_type = "s"
            value = cell
        row.append(value)
    return row
