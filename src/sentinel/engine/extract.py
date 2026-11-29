"""Reads a table, grid or list off the page and writes it to a file. No AI here."""

import csv
import io
import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sentinel.engine.driver import BrowserDriver
from sentinel.models import Locator, Verb, parse_cell

MAX_ROWS = 20000
MAX_PASSES = 400  # scroll steps per page of a grid
MAX_PAGES = 200
_QUIET_PASSES = 2  # scroll steps with nothing new before a page counts as read
_PAUSE_S = 0.2
_FIELD_PASSES = 60  # scroll steps through one form
_QUIET_FIELD_PASSES = 4  # scroll steps with no new field before a form counts as read
_SAFE_NAME = re.compile(r"[^A-Za-z0-9._-]+")
FORMATS = (".txt", ".csv", ".tsv", ".json", ".xlsx")
# Search results often load more as the page is scrolled, which takes longer
# than a grid drawing rows it already has.
_RECORD_QUIET_PASSES = 6
_NEXT_CLICK_MS = 4000  # first try at the next-page button, before a pop-up is closed
_RECORD_PAUSE_S = 0.5
# A whole or decimal number as a person writes it, without leading zeros: a
# code such as 0353 stays text in a spreadsheet.
_NUMBER = re.compile(r"-?(0|[1-9]\d*)(\.\d+)?")
_SHEET_NAME = re.compile(r"[\[\]:*?/\\]")
_COLUMN_WIDTHS = (8, 60)  # narrowest and widest spreadsheet column, in characters


@dataclass
class Table:
    """Rows read from the page: column key to text, in page order."""

    headers: dict[str, str] = field(default_factory=dict)
    rows: list[dict[str, str]] = field(default_factory=list)
    reported: int | None = None  # how many rows the grid says it has, header included
    pages: int = 1
    problem: str = ""


def safe_file_name(name: str | None) -> str:
    """A bare file name with a known extension; never a path."""
    given = Path(name or "").name
    suffix = Path(given).suffix if Path(given).suffix.lower() in FORMATS else ""
    stem = given[: len(given) - len(suffix)] if suffix else given
    stem = _SAFE_NAME.sub("-", stem).strip("-.") or "extract"
    return f"{stem}{suffix or '.txt'}"


def _merge(
    table: Table,
    seen: dict[str, dict[str, str]],
    raw: dict[str, Any],
    records: bool = False,
) -> int:
    """Add one reading of the page to the table; returns how many rows were new."""
    for key, text in raw["headers"].items():
        if text or key not in table.headers:
            table.headers[key] = text
    table.reported = raw.get("reported") or table.reported
    added = 0
    for row in raw["rows"]:
        cells = {key: str(value) for key, value in row["cells"].items()}
        if not any(cells.values()):
            continue
        if records:
            # A record's key is its own, so it also holds on the next page, and
            # a record that comes up again is the same record: the first stays.
            key = f"key:{row['key']}" if row["key"] else json.dumps(cells)
            if key in seen:
                continue
        else:
            # A grid with pinned columns draws one row as several elements
            # that share a key; without a key, the row's own text tells rows
            # apart.
            key = f"{table.pages}:{row['key']}" if row["key"] else json.dumps(cells)
            if key in seen:
                seen[key].update(cells)
                continue
        seen[key] = cells
        table.rows.append(cells)
        added += 1
    return added


def record_rules(row: str, cells: dict[str, str], key: str = "") -> dict[str, Any]:
    """What the page reader needs to read repeated blocks: see ``parse_cell``.

    ``key`` names the column that tells records apart.
    """
    parsed = {name: parse_cell(spec) for name, spec in cells.items()}
    return {"row": row, "cells": parsed, "key": key}


def leave_out(table: Table, drop_if: dict[str, str], at_most: dict[str, float]) -> int:
    """Remove the rows the rules exclude; returns how many were removed.

    A row goes when a ``drop_if`` column matches its pattern, whatever the
    case, or when an ``at_most`` column holds a number above its limit. A value
    that is not a number passes ``at_most``.
    """
    tests = {name: re.compile(text, re.IGNORECASE) for name, text in drop_if.items()}

    def excluded(row: dict[str, str]) -> bool:
        if any(test.search(row.get(name, "")) for name, test in tests.items()):
            return True
        for name, limit in at_most.items():
            try:
                if float(row.get(name, "")) > limit:
                    return True
            except ValueError:
                continue
        return False

    kept = [row for row in table.rows if not excluded(row)]
    removed = len(table.rows) - len(kept)
    table.rows = kept
    return removed


def _as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def read_back(path: Path) -> list[dict[str, str]]:
    """The rows of a file an extract step saved before, by column name.

    Returns nothing when the file is not there or cannot be read.
    """
    suffix = path.suffix.lower()
    try:
        if suffix == ".json":
            data = json.loads(path.read_text(encoding="utf-8"))
            return [{str(k): _as_text(v) for k, v in item.items()} for item in data]
        if suffix == ".xlsx":
            from openpyxl import load_workbook

            values = load_workbook(path, read_only=True).active.values
            lines = [[_as_text(value) for value in line] for line in values]
        elif suffix in (".csv", ".tsv"):
            text = path.read_text(encoding="utf-8")
            mark = "\t" if suffix == ".tsv" else ","
            lines = list(csv.reader(io.StringIO(text), delimiter=mark))
        else:
            return []
    except OSError, ValueError, KeyError, AttributeError:
        return []
    if not lines:
        return []
    return [dict(zip(lines[0], line, strict=False)) for line in lines[1:]]


def add_to(earlier: list[dict[str, str]], table: Table, key: str) -> int:
    """Put the rows saved earlier in front of the table's own.

    Returns how many of the table's rows were new. Two rows are the same when
    their ``key`` column is; without a key, when every column is.
    """

    def mark(row: dict[str, str]) -> str:
        return (key and row.get(key)) or json.dumps(row, sort_keys=True)

    merged = [{name: row.get(name, "") for name in table.headers} for row in earlier]
    seen = {mark(row) for row in merged}
    new = 0
    for row in table.rows:
        if mark(row) not in seen:
            seen.add(mark(row))
            merged.append(row)
            new += 1
    table.rows = merged
    return new


def _read_page(
    driver: BrowserDriver,
    locator: Locator,
    table: Table,
    seen: dict[str, Any],
    records: dict[str, Any] | None = None,
) -> int:
    """Read every row of the current page, scrolling to make hidden rows appear."""
    raw = driver.collect(locator, reset=True, records=records)
    if raw is None or raw.get("problem"):
        reason = f": {raw['problem']}" if raw else ""
        table.problem = (
            f"the {'records' if records else 'table'} could not be read{reason}"
        )
        return 0
    added = _merge(table, seen, raw, bool(records))
    quiet = 0
    for _ in range(MAX_PASSES):
        if len(table.rows) >= MAX_ROWS:
            break
        raw = driver.collect(locator, scroll=True, records=records)
        if raw is None:
            break
        new = _merge(table, seen, raw, bool(records))
        added += new
        if records:
            # Search results may load more once the end of the list is in
            # view. So the list is scrolled all the way down, and at the end a
            # few more looks give the next batch time to arrive.
            at_end = not raw["moved"]
            quiet = quiet + 1 if at_end and not new else 0
            if quiet >= _RECORD_QUIET_PASSES:
                break
            time.sleep(_RECORD_PAUSE_S if at_end else _PAUSE_S)
            continue
        quiet = 0 if new else quiet + 1
        if not raw["moved"] or quiet >= _QUIET_PASSES:
            break
        time.sleep(_PAUSE_S)
    return added


def _can_go_on(driver: BrowserDriver, button: Locator) -> bool:
    if driver.count(button) == 0 or not driver.state(button, "enabled"):
        return False
    return "true" not in driver.read(button, "attribute", "aria-disabled", limit=1)


def _click_next(driver: BrowserDriver, button: Locator, timeout_ms: int) -> bool:
    """Click the next-page button; True when the click went through.

    Some sites open a pop-up over the results after a page or two, which blocks
    the click. Escape closes most pop-ups, so it is pressed and the click is
    tried once more.
    """
    if driver.perform(
        Verb.CLICK, button, None, min(timeout_ms, _NEXT_CLICK_MS)
    ).success:
        return True
    driver.perform(Verb.PRESS, None, "Escape", timeout_ms)
    return driver.perform(Verb.CLICK, button, None, timeout_ms).success


def read_table(
    driver: BrowserDriver,
    locator: Locator,
    next_page: Locator | None = None,
    timeout_ms: int = 10000,
    records: dict[str, Any] | None = None,
) -> Table:
    """Read all rows under ``locator``, following ``next_page`` while it adds rows.

    With ``records`` (see ``record_rules``) repeated blocks are read instead of
    table rows, one row per block.
    """
    table = Table()
    seen: dict[str, Any] = {}
    _read_page(driver, locator, table, seen, records)
    while next_page is not None and not table.problem and table.pages < MAX_PAGES:
        if len(table.rows) >= MAX_ROWS or not _can_go_on(driver, next_page):
            break
        if not _click_next(driver, next_page, timeout_ms):
            break
        driver.settle()
        table.pages += 1
        if _read_page(driver, locator, table, seen, records) == 0:
            table.pages -= 1  # the button did nothing: that was the last page
            break
    return table


def _merge_fields(found: dict[str, str], raw: dict[str, Any]) -> int:
    """Add one reading of a form; returns how many fields were new."""
    added = 0
    for row in raw["rows"]:
        label, value = row["cells"].get("p1", ""), row["cells"].get("p2", "")
        if label not in found:
            found[label] = value
            added += 1
        elif value and not found[label]:
            found[label] = value
    return added


def read_fields(driver: BrowserDriver, locator: Locator) -> Table:
    """Read the labelled fields of the form under ``locator``: label and value.

    The form is scrolled from top to bottom while reading, because some apps
    only draw a section of a form once it comes into view; without that the
    lower sections would be missing, and not always the same ones.
    """
    table = Table(headers={"p1": "Field", "p2": "Value"})
    raw = driver.collect(locator, fields=True, reset=True)
    if raw is None:
        table.problem = "the form could not be read"
        return table
    found: dict[str, str] = {}
    _merge_fields(found, raw)
    quiet = 0
    for _ in range(_FIELD_PASSES):
        time.sleep(_PAUSE_S)
        raw = driver.collect(locator, fields=True, scroll=True)
        if raw is None:
            break
        quiet = 0 if _merge_fields(found, raw) else quiet + 1
        # At the bottom, a few more looks give the last section time to draw.
        if quiet >= _QUIET_FIELD_PASSES or (not raw["moved"] and quiet >= 2):
            break
    driver.collect(locator, fields=True, reset=True)
    table.rows = [{"p1": label, "p2": value} for label, value in found.items()]
    return table


def keep_fields(table: Table, wanted: list[str]) -> str:
    """Narrow a table of form fields to the wanted labels; returns what is missing."""
    if not wanted:
        return ""
    kept, missing = [], []
    for name in wanted:
        want = _norm(name)
        labels = [(_norm(row.get("p1", "")), row) for row in table.rows]
        found = next((row for label, row in labels if label == want), None)
        found = found or next(
            (row for label, row in labels if label.startswith(want)), None
        )
        if found is None:
            missing.append(name)
        else:
            kept.append(found)
    if missing:
        known = ", ".join(row.get("p1", "") for row in table.rows) or "none"
        return f"no field called {', '.join(missing)}. Fields here: {known}"
    table.rows = kept
    return ""


def _norm(text: str) -> str:
    return " ".join(text.casefold().split())


def pick_columns(table: Table, wanted: list[str]) -> tuple[list[str], str]:
    """Column keys for the wanted header names, and what could not be found.

    A name matches a header that equals it, else one that starts with it, else
    one that contains it, so "Product ID" finds "Product ID (Product)". With no
    names, every column that has a header or any text is used.
    """
    if not wanted:
        used = {key for row in table.rows for key, value in row.items() if value}
        keys = [key for key in table.headers if key in used]
        keys += sorted(used - set(keys))
        return keys, ""
    headers = {key: _norm(text) for key, text in table.headers.items() if text}
    keys, missing = [], []
    for name in wanted:
        want = _norm(name)
        tests = (
            lambda text, want=want: text == want,
            lambda text, want=want: text.startswith(want),
            lambda text, want=want: want in text,
        )
        found = next(
            (
                key
                for test in tests
                for key, text in headers.items()
                if test(text) and key not in keys
            ),
            None,
        )
        if found is None:
            missing.append(name)
        else:
            keys.append(found)
    if missing:
        known = ", ".join(text for text in table.headers.values() if text) or "none"
        return [], f"no column called {', '.join(missing)}. Columns here: {known}"
    return keys, ""


def _spreadsheet(titles: list[str], records: list[list[str]], name: str) -> bytes:
    """An Excel workbook: a bold header row that stays in view, a filter on every
    column, numbers as numbers and web addresses as links."""
    from openpyxl import Workbook
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter

    book = Workbook()
    sheet = book.active
    sheet.title = _SHEET_NAME.sub(" ", name)[:31] or "Sheet1"
    sheet.append(titles)
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for line, record in enumerate(records, start=2):
        for column, text in enumerate(record, start=1):
            cell = sheet.cell(row=line, column=column)
            if _NUMBER.fullmatch(text):
                cell.value = float(text) if "." in text else int(text)
                continue
            cell.value = text
            # Text read from a page stays text, also when it starts with "=".
            cell.data_type = "s"
            if text.startswith(("http://", "https://")):
                cell.hyperlink = text
                cell.style = "Hyperlink"
    low, high = _COLUMN_WIDTHS
    for column, title in enumerate(titles, start=1):
        longest = max([len(title), *(len(record[column - 1]) for record in records)])
        sheet.column_dimensions[get_column_letter(column)].width = min(
            max(longest + 2, low), high
        )
    sheet.freeze_panes = "A2"
    if records:
        sheet.auto_filter.ref = sheet.dimensions
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def to_bytes(table: Table, keys: list[str], names: list[str], file_name: str) -> bytes:
    """The chosen columns as the content of ``file_name``, in the format its
    extension asks for."""
    suffix = Path(file_name).suffix.lower()
    if suffix != ".xlsx":
        return render(table, keys, names, suffix).encode("utf-8")
    titles = names or [table.headers.get(key) or key for key in keys]
    records = [[row.get(key, "") for key in keys] for row in table.rows]
    return _spreadsheet(titles, records, Path(file_name).stem)


def render(table: Table, keys: list[str], names: list[str], suffix: str) -> str:
    """The chosen columns as text in the format the extension asks for."""
    titles = names or [table.headers.get(key) or key for key in keys]
    records = [[row.get(key, "") for key in keys] for row in table.rows]
    if suffix == ".json":
        data = [dict(zip(titles, record, strict=True)) for record in records]
        return json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if suffix in (".csv", ".tsv"):
        buffer = io.StringIO()
        writer = csv.writer(
            buffer, delimiter="\t" if suffix == ".tsv" else ",", lineterminator="\n"
        )
        writer.writerows([titles, *records])
        return buffer.getvalue()
    lines = [", ".join(titles), *(", ".join(record) for record in records)]
    return "\n".join(lines) + "\n"
