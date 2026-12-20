"""Every CSV or Excel file the store writes goes through core/spreadsheet_safety.py.

Excel, LibreOffice and Google Sheets run a cell as a formula when its text starts with
= + - @ (or a tab or line break). The shared helpers neutralise that in every cell, so a
new export that writes with csv.writer, csv.DictWriter, openpyxl's append, tablib or
pandas directly would bring the problem back. This test reads the source of every
first-party module and fails when one does, unless it is on the short allowlist below.

It reads the code without importing it, so it needs no database.
"""

import ast
import os
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent

# The shared helper itself wraps csv.writer and csv.DictWriter.
HELPER_MODULE = "core/spreadsheet_safety.py"

# Writers that are allowed to bypass the helper, and why. Keep this list short: a new
# export should use safe_csv_writer, SafeDictWriter, safe_xlsx_row or neutralise_row.
ALLOWLIST = {
    # Writes only the fixed column names of an import template, which the code defines.
    "migration/admin.py::MigrationJobAdmin.download_template": "fixed header row",
    # Marketplace product feeds (tab-separated for Google Merchant Center by default).
    # Every cell goes through CSVFeedFormatter.escape_text, the feed's own formula guard,
    # which also flattens line breaks the way the marketplaces expect.
    "product_feeds/services/formatters/csv_formatter.py::CSVFeedFormatter.format_feed": (
        "marketplace feed"
    ),
    "product_feeds/services/formatters/csv_formatter.py::CSVFeedFormatter.format_item": (
        "marketplace feed"
    ),
    "product_feeds/services/formatters/csv_formatter.py::CSVFeedFormatter.stream_feed": (
        "marketplace feed"
    ),
}

# Not first-party application code: tests write fixture files, the rest is generated,
# vendored or not part of the repository.
SKIPPED_DIRS = {
    ".git",
    "node_modules",
    "staticfiles",
    "media",
    "components_data",
    "internal_tools",
    "migrations",
    "tests",
    "__pycache__",
}

# Quick text check before parsing, so only modules that could write a file are parsed.
MARKERS = ("csv", "openpyxl", "tablib", "xlsxwriter", "to_excel", "to_csv")

XLSX_HELPER = "safe_xlsx_row"
ROW_HELPERS = {"neutralise_row", "neutralise_formula"}
WORKBOOK_FACTORIES = {"Workbook", "load_workbook"}
WORKSHEET_ATTRIBUTES = {"active", "worksheets"}
WORKSHEET_METHODS = {"create_sheet", "get_sheet_by_name", "copy_worksheet"}


class _ExportWriterFinder(ast.NodeVisitor):
    """Collect the places in one module that write spreadsheet cells without the helper."""

    def __init__(self):
        self.csv_modules = set()  # names bound to the csv module
        self.csv_writers = set()  # writer / DictWriter imported from csv
        self.openpyxl_modules = set()  # names bound to openpyxl
        self.workbook_factories = set()  # Workbook / load_workbook imported from openpyxl
        self.imports_tablib = False
        self.imports_xlsxwriter = False
        self.uses_row_helper = False
        self.workbooks = set()  # names holding an openpyxl workbook
        self.worksheets = set()  # names holding a worksheet
        self.scope = []
        self.findings = []  # (qualified name, what)

    # ---- imports ------------------------------------------------------------------

    def visit_Import(self, node):
        for alias in node.names:
            bound = alias.asname or alias.name.split(".")[0]
            if alias.name == "csv":
                self.csv_modules.add(bound)
            elif alias.name.split(".")[0] == "openpyxl":
                self.openpyxl_modules.add(bound)
            elif alias.name.split(".")[0] == "tablib":
                self.imports_tablib = True
            elif alias.name.split(".")[0] == "xlsxwriter":
                self.imports_xlsxwriter = True
                self._flag(node, "imports xlsxwriter")

    def visit_ImportFrom(self, node):
        module = node.module or ""
        for alias in node.names:
            bound = alias.asname or alias.name
            if module == "csv" and alias.name in {"writer", "DictWriter"}:
                self.csv_writers.add(bound)
            elif module.split(".")[0] == "openpyxl" and alias.name in WORKBOOK_FACTORIES:
                self.workbook_factories.add(bound)
            elif module.split(".")[0] == "tablib":
                self.imports_tablib = True
            elif module.split(".")[0] == "xlsxwriter":
                self.imports_xlsxwriter = True
                self._flag(node, "imports xlsxwriter")
            if alias.name in ROW_HELPERS or alias.name == XLSX_HELPER:
                self.uses_row_helper = True
        self.generic_visit(node)

    # ---- scopes -------------------------------------------------------------------

    def _visit_scope(self, node):
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    def visit_FunctionDef(self, node):
        self._visit_scope(node)

    def visit_AsyncFunctionDef(self, node):
        self._visit_scope(node)

    def visit_ClassDef(self, node):
        for base in node.bases:
            if self._is_csv_writer(base):
                self._flag(node, "subclasses a csv writer")
        self._visit_scope(node)

    def _flag(self, node, what):
        self.findings.append((".".join(self.scope) or "<module>", what, node.lineno))

    # ---- what a name refers to ----------------------------------------------------

    def _is_csv_writer(self, func):
        if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
            return func.value.id in self.csv_modules and func.attr in {"writer", "DictWriter"}
        return isinstance(func, ast.Name) and func.id in self.csv_writers

    def _is_workbook_factory(self, func):
        if isinstance(func, ast.Attribute):
            root = func
            while isinstance(root, ast.Attribute):
                root = root.value
            return (
                isinstance(root, ast.Name)
                and root.id in self.openpyxl_modules
                and func.attr in WORKBOOK_FACTORIES
            )
        return isinstance(func, ast.Name) and func.id in self.workbook_factories

    def _is_worksheet_source(self, value):
        """``wb.active``, ``wb.create_sheet(...)``, ``wb["Sheet"]``, ``wb.worksheets[0]``."""
        if isinstance(value, ast.Call):
            value = value.func
            return (
                isinstance(value, ast.Attribute)
                and isinstance(value.value, ast.Name)
                and value.value.id in self.workbooks
                and value.attr in WORKSHEET_METHODS
            )
        if isinstance(value, ast.Subscript):
            value = value.value
            if isinstance(value, ast.Name):
                return value.id in self.workbooks
        return (
            isinstance(value, ast.Attribute)
            and isinstance(value.value, ast.Name)
            and value.value.id in self.workbooks
            and value.attr in WORKSHEET_ATTRIBUTES
        )

    def _is_worksheet(self, node):
        return (isinstance(node, ast.Name) and node.id in self.worksheets) or (
            self._is_worksheet_source(node)
        )

    # ---- assignments and calls ----------------------------------------------------

    def _bind(self, targets, value):
        names = [t.id for t in targets if isinstance(t, ast.Name)]
        if isinstance(value, ast.Call) and self._is_workbook_factory(value.func):
            self.workbooks.update(names)
        elif self._is_worksheet_source(value):
            self.worksheets.update(names)

    def visit_Assign(self, node):
        self._bind(node.targets, node.value)
        for target in node.targets:
            # ws["A1"] = value / ws.cell(...).value = value
            if isinstance(target, ast.Subscript) and self._is_worksheet(target.value):
                self._flag(node, "assigns a worksheet cell")
        self.generic_visit(node)

    def visit_AnnAssign(self, node):
        if node.value is not None:
            self._bind([node.target], node.value)
        self.generic_visit(node)

    def visit_For(self, node):
        # for ws in wb.worksheets: ...
        if (
            isinstance(node.target, ast.Name)
            and isinstance(node.iter, ast.Attribute)
            and isinstance(node.iter.value, ast.Name)
            and node.iter.value.id in self.workbooks
        ):
            self.worksheets.add(node.target.id)
        self.generic_visit(node)

    def visit_Call(self, node):
        func = node.func
        if self._is_csv_writer(func):
            self._flag(node, "calls csv.writer / csv.DictWriter")
        elif isinstance(func, ast.Attribute) and func.attr in {"to_csv", "to_excel"}:
            self._flag(node, f"calls {func.attr}()")
        elif isinstance(func, ast.Attribute) and self._is_worksheet(func.value):
            if func.attr == "append" and not _is_safe_row(node):
                self._flag(node, "appends a worksheet row without safe_xlsx_row")
            elif func.attr == "cell" and (
                len(node.args) > 2 or any(k.arg == "value" for k in node.keywords)
            ):
                self._flag(node, "writes a worksheet cell value")
        if isinstance(func, ast.Name) and func.id in ROW_HELPERS | {XLSX_HELPER}:
            self.uses_row_helper = True
        if isinstance(func, ast.Attribute) and func.attr in ROW_HELPERS | {XLSX_HELPER}:
            self.uses_row_helper = True
        self.generic_visit(node)


def _is_safe_row(call):
    """An appended row built by safe_xlsx_row, or a header of literal column names."""
    if len(call.args) != 1:
        return False
    (row,) = call.args
    if isinstance(row, ast.Call):
        name = row.func.attr if isinstance(row.func, ast.Attribute) else getattr(row.func, "id", "")
        if name == XLSX_HELPER:
            return True
        # list(EXPORT_COLUMNS): a module constant of column names.
        if name in {"list", "tuple"} and len(row.args) == 1:
            arg = row.args[0]
            return isinstance(arg, ast.Name) and arg.id.isupper()
    if isinstance(row, ast.List | ast.Tuple):
        return all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in row.elts)
    return False


def find_unguarded_writers(source, path):
    """Return ``path::qualified.name`` entries that write spreadsheet cells without the helper."""
    tree = ast.parse(source, filename=path)
    finder = _ExportWriterFinder()
    # Bind workbooks and worksheets in a first pass, so use before definition order in
    # the file (a helper method defined above the one that builds the workbook) is seen.
    finder.visit(tree)
    workbooks, worksheets = finder.workbooks, finder.worksheets
    finder = _ExportWriterFinder()
    finder.workbooks, finder.worksheets = set(workbooks), set(worksheets)
    finder.visit(tree)
    findings = [f"{path}::{name}" for name, _what, _line in finder.findings]
    if finder.imports_tablib and not finder.uses_row_helper:
        findings.append(f"{path}::<module> (tablib without neutralise_row)")
    return sorted(set(findings))


def _first_party_modules():
    for dirpath, dirnames, filenames in os.walk(REPO_ROOT):
        dirnames[:] = [
            d
            for d in dirnames
            if d not in SKIPPED_DIRS and not d.startswith(".") and "venv" not in d
        ]
        for filename in filenames:
            if not filename.endswith(".py") or filename.startswith("test_"):
                continue
            if filename == "conftest.py":
                continue
            path = Path(dirpath) / filename
            yield path.relative_to(REPO_ROOT).as_posix(), path


def _repository_findings():
    findings = []
    for relative, path in _first_party_modules():
        if relative == HELPER_MODULE:
            continue
        try:
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if not any(marker in source for marker in MARKERS):
            continue
        findings.extend(find_unguarded_writers(source, relative))
    return findings


# --------------------------------------------------------------------------- the guard


def test_every_spreadsheet_export_writes_through_the_shared_helper():
    unexpected = [f for f in _repository_findings() if f not in ALLOWLIST]
    assert unexpected == [], (
        "These write CSV or Excel cells without core.spreadsheet_safety. Use "
        "safe_csv_writer / SafeDictWriter for CSV, safe_xlsx_row for openpyxl, or "
        "neutralise_row before tablib, so a cell can't run as a formula when the file is "
        f"opened: {unexpected}"
    )


def test_the_allowlist_has_no_stale_entries():
    found = set(_repository_findings())
    stale = [entry for entry in ALLOWLIST if entry not in found]
    assert stale == [], f"allowlisted writers that no longer exist; remove them: {stale}"


# --------------------------------------------------------------------------- the scanner


def _flagged(source):
    return find_unguarded_writers(source, "app/views.py")


@pytest.mark.parametrize(
    "source",
    [
        "import csv\ndef export(r):\n    w = csv.writer(r)\n    w.writerow(['x'])\n",
        "import csv\ndef export(r):\n    w = csv.DictWriter(r, fieldnames=['a'])\n",
        "import csv as c\ndef export(r):\n    c.writer(r)\n",
        "from csv import writer\ndef export(r):\n    writer(r)\n",
        "from csv import DictWriter as DW\ndef export(r):\n    DW(r, ['a'])\n",
        "import csv\nclass Out(csv.DictWriter):\n    pass\n",
    ],
)
def test_a_plain_csv_writer_is_flagged(source):
    assert _flagged(source) != []


@pytest.mark.parametrize(
    "source",
    [
        "import openpyxl\ndef export(rows):\n    wb = openpyxl.Workbook()\n"
        "    ws = wb.active\n    for r in rows:\n        ws.append(r)\n",
        "from openpyxl import Workbook\ndef export(rows):\n    wb = Workbook(write_only=True)\n"
        "    ws = wb.create_sheet('S')\n    ws.append(rows[0])\n",
        "import openpyxl\ndef export(v):\n    wb = openpyxl.Workbook()\n    wb.active['A1'] = v\n",
        "import openpyxl\ndef export(v):\n    wb = openpyxl.Workbook()\n    ws = wb.active\n"
        "    ws.cell(row=1, column=1, value=v)\n",
        "import openpyxl\ndef export(rows):\n    wb = openpyxl.Workbook()\n"
        "    for ws in wb.worksheets:\n        ws.append(rows)\n",
    ],
)
def test_an_unguarded_openpyxl_row_or_cell_is_flagged(source):
    assert _flagged(source) != []


@pytest.mark.parametrize(
    "source",
    [
        "import pandas as pd\ndef export(df, r):\n    df.to_csv(r)\n",
        "def export(df, r):\n    df.to_excel(r)\n",
        "import xlsxwriter\n",
        "import tablib\ndef export(rows):\n    d = tablib.Dataset(*rows)\n    return d.csv\n",
    ],
)
def test_other_spreadsheet_writers_are_flagged(source):
    assert _flagged(source) != []


@pytest.mark.parametrize(
    "source",
    [
        "from core.spreadsheet_safety import safe_csv_writer\n"
        "def export(r):\n    safe_csv_writer(r).writerow(['=1'])\n",
        "from core.spreadsheet_safety import SafeDictWriter\n"
        "def export(r):\n    SafeDictWriter(r, ['a']).writeheader()\n",
        "import openpyxl\nfrom core.spreadsheet_safety import safe_xlsx_row\nCOLUMNS = ('a',)\n"
        "def export(rows):\n    wb = openpyxl.Workbook(write_only=True)\n"
        "    ws = wb.create_sheet('S')\n    ws.append(list(COLUMNS))\n"
        "    ws.append(['Name', 'Total'])\n"
        "    for r in rows:\n        ws.append(safe_xlsx_row(ws, r))\n",
        "import tablib\nfrom core.spreadsheet_safety import neutralise_row\n"
        "def export(rows):\n    d = tablib.Dataset()\n"
        "    for r in rows:\n        d.append(neutralise_row(r))\n    return d.csv\n",
        "import csv\ndef read(f):\n    return list(csv.reader(f)) + list(csv.DictReader(f))\n",
        "def collect(rows):\n    out = []\n    for r in rows:\n        out.append(r)\n",
        "import openpyxl\ndef read(f):\n    wb = openpyxl.load_workbook(f)\n"
        "    return [row for row in wb.active.iter_rows(values_only=True)]\n",
    ],
)
def test_writers_that_use_the_helper_and_readers_are_not_flagged(source):
    assert _flagged(source) == []


def test_a_finding_names_the_function_that_writes():
    source = "import csv\nclass ThingAdmin:\n    def export(self, r):\n        csv.writer(r)\n"
    assert _flagged(source) == ["app/views.py::ThingAdmin.export"]
