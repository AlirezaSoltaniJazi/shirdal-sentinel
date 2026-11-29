"""Data rows: one card, run once for every row of a small table.

A card names its columns in ``{{column}}`` placeholders, in its description or
in its steps. It is compiled with the first row, and the row's values are then
swapped back for the placeholders, so the saved steps fit every row and the
other rows replay without AI.
"""

import csv
import io
import re
from typing import Any

Row = dict[str, str]
PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_ -]*?)\s*\}\}")
_COLUMN = re.compile(r"^[A-Za-z_][A-Za-z0-9_ -]*$")
# A shorter value would also match unrelated text, such as the "1" in "h1".
MIN_VALUE_LENGTH = 3
# A cell holding this asks for an empty value ("clear the field"). A cell that
# is simply blank means "this row has nothing for that column": steps using it
# are left out.
EMPTY = "<empty>"


def placeholders(text: str) -> list[str]:
    """Column names used in a text, in order of first use."""
    return list(dict.fromkeys(match.group(1) for match in PLACEHOLDER.finditer(text)))


def render_text(text: str, row: Row) -> str:
    """Fill a row's values into the placeholders; unknown names are left alone."""
    return PLACEHOLDER.sub(lambda match: row.get(match.group(1), match.group(0)), text)


def _walk(value: Any, change: Any) -> Any:
    if isinstance(value, str):
        return change(value)
    if isinstance(value, list):
        return [_walk(item, change) for item in value]
    if isinstance(value, dict):
        return {key: _walk(item, change) for key, item in value.items()}
    return value


def render(value: Any, row: Row) -> Any:
    """Fill a row into every text of a nested structure."""
    return _walk(value, lambda text: render_text(text, row))


def anchors(row: Row) -> list[str]:
    """The row's values that are distinctive enough to find an element by."""
    values = {value.strip() for value in row.values()}
    return sorted(
        (value for value in values if len(value) >= MIN_VALUE_LENGTH),
        key=len,
        reverse=True,
    )


def values_of(row: Row) -> Row:
    """The row as a run uses it: ``<empty>`` cells become empty values."""
    return {name: "" if text.strip() == EMPTY else text for name, text in row.items()}


def blank(row: Row, names: list[str]) -> list[str]:
    """Those of ``names`` the row has no value for at all (not even ``<empty>``)."""
    return [name for name in names if name in row and not row[name].strip()]


def for_compiling(row: Row, names: list[str]) -> Row:
    """The columns one step uses, with a stand-in where the row asks for empty.

    A step is compiled once and then fits every row, so it is compiled with a
    value that can be recognised and swapped back for the placeholder.
    """
    cells = {name: row[name] for name in names if name in row}
    return {
        name: f"{name} sample" if text.strip() in ("", EMPTY) else text
        for name, text in cells.items()
    }


def templatize(value: Any, row: Row, whole: bool = False) -> Any:
    """Swap a row's values back for their placeholders, longest value first.

    Values shorter than three characters are too common to swap wherever they
    appear. With ``whole``, a text that is exactly one of the row's values is
    swapped whatever its length: "No" as a field's value, but not inside "Note".
    """
    exact = {
        text.strip(): f"{{{{{name}}}}}"
        for name, text in row.items()
        if whole and text.strip()
    }
    pairs = sorted(
        (
            (text.strip(), f"{{{{{name}}}}}")
            for name, text in row.items()
            if len(text.strip()) >= MIN_VALUE_LENGTH
        ),
        key=lambda pair: len(pair[0]),
        reverse=True,
    )

    def change(text: str) -> str:
        if text.strip() in exact:
            return exact[text.strip()]
        for literal, placeholder in pairs:
            text = text.replace(literal, placeholder)
        return text

    return _walk(value, change)


def row_label(row: Row, limit: int = 60) -> str:
    """Short description of a row for reports: ``product=2842671``."""
    text = ", ".join(f"{name}={value}" for name, value in row.items())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def parse_table(text: str) -> tuple[list[Row], str]:
    """Rows from pasted text: column names on the first line, then one row per line.

    Values are separated by commas, semicolons or tabs (quote a value that
    contains the separator), so a CSV file and a block copied from a
    spreadsheet both work. Returns the rows and, if the text could not be
    used, why.
    """
    lines = [line for line in text.lstrip("\ufeff").splitlines() if line.strip()]
    if not lines:
        return [], ""
    delimiter = next((mark for mark in ("\t", ";") if mark in lines[0]), ",")
    source = io.StringIO("\n".join(lines))
    table = list(csv.reader(source, delimiter=delimiter, skipinitialspace=True))
    names = [name.strip() for name in table[0]]
    bad = [name for name in names if not _COLUMN.match(name)]
    if bad or len(set(names)) != len(names):
        return [], (
            "The first line must name the columns, for example: product, name. "
            "Use letters, digits, spaces, - and _ only, each name once."
        )
    rows = []
    for number, cells in enumerate(table[1:], start=2):
        if len(cells) != len(names):
            return [], (
                f"Line {number} has {len(cells)} values, but the first line "
                f"names {len(names)} column{'s' if len(names) != 1 else ''}."
            )
        rows.append(
            {name: cell.strip() for name, cell in zip(names, cells, strict=True)}
        )
    return rows, ""


def format_table(rows: list[Row]) -> str:
    """Rows as the text ``parse_table`` reads."""
    if not rows:
        return ""
    names = list(rows[0])
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(names)
    for row in rows:
        writer.writerow([row.get(name, "") for name in names])
    return buffer.getvalue().rstrip("\n")


def _key(name: str) -> str:
    """A column name with case, spaces and punctuation ignored."""
    return re.sub(r"[^a-z0-9]", "", name.casefold())


def fit_rows(
    rows: list[Row], columns: list[str]
) -> tuple[list[Row], list[str], list[str]]:
    """Rows reshaped to a card's columns.

    A file's column matches a card column when their names agree apart from
    case, spaces and punctuation, so "Music Genre" fills ``music_genre``.
    Returns the rows, the card columns the file had nothing for, and the file
    columns that were left out.
    """
    given = list(rows[0]) if rows else []
    source = {_key(name): name for name in given}
    pairs = {column: source.get(_key(column)) for column in columns}
    fitted = [
        {column: (row.get(name, "") if name else "") for column, name in pairs.items()}
        for row in rows
    ]
    missing = [column for column, name in pairs.items() if name is None]
    used = {name for name in pairs.values() if name}
    return fitted, missing, [name for name in given if name not in used]


def shape_rows(rows: list[Row], columns: list[str]) -> list[Row]:
    """Rows with every card column present, card columns first."""
    extra = [name for row in rows for name in row if name not in columns]
    order = [*columns, *dict.fromkeys(extra)]
    return [{name: row.get(name, "") for name in order} for row in rows]


def clean_rows(rows: list[Row]) -> list[Row]:
    """Rows with their values trimmed, without the ones that are entirely empty."""
    trimmed = [{name: value.strip() for name, value in row.items()} for row in rows]
    return [row for row in trimmed if any(row.values())]
