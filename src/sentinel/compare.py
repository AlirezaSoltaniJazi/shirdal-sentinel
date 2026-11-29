"""Compares two folders of exported records, field by field.

Each folder holds the files an extract step saved for one system, for example
the same card run against a training and a test environment. Files with the
same name are the same record. The result says, per record, which fields differ,
and is also written as small tables that a card with data rows can import to
bring the second system in line with the first.
"""

import csv
import json
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

_READABLE = (".json", ".csv", ".tsv", ".txt")


@dataclass
class Difference:
    """One field that is not the same in both systems."""

    record: str  # what the file is named after, such as a product number
    form: str  # which form of the record, when a record has several files
    field: str
    source: str
    target: str


@dataclass
class Comparison:
    """Everything found when two folders were compared."""

    differences: list[Difference] = field(default_factory=list)
    compared: int = 0  # files present in both folders
    only_in_source: list[str] = field(default_factory=list)
    only_in_target: list[str] = field(default_factory=list)
    unreadable: list[str] = field(default_factory=list)
    one_sided: int = 0  # fields that only one of the two files has
    error: str = ""

    @property
    def by_field(self) -> Counter[str]:
        """How many records differ in each field."""
        return Counter(item.field for item in self.differences)


def split_name(file_name: str) -> tuple[str, str]:
    """``LP0932.country.json`` -> record ``LP0932`` and form ``country``."""
    stem = Path(file_name).stem
    record, _, form = stem.partition(".")
    return record, form


def read_fields_file(path: Path) -> dict[str, str] | None:
    """Field names and values from a file an extract step saved; None if unreadable."""
    try:
        text = path.read_text(encoding="utf-8")
        if path.suffix.lower() == ".json":
            rows = [list(item.values()) for item in json.loads(text)]
        else:
            mark = {".tsv": "\t"}.get(path.suffix.lower(), ",")
            table = list(
                csv.reader(text.splitlines(), delimiter=mark, skipinitialspace=True)
            )
            rows = table[1:]
    except OSError, ValueError, AttributeError, TypeError:
        return None
    found: dict[str, str] = {}
    for row in rows:
        if len(row) < 2:
            continue
        found[str(row[0]).strip()] = str(row[1]).strip()
    return found or None


def _field_differences(
    record: str,
    form: str,
    left: dict[str, str],
    right: dict[str, str],
    skipped: set[str],
) -> list[Difference]:
    """The fields of one record that do not hold the same value on both sides."""
    found = []
    for label, old in left.items():
        # A field one side did not read is unknown, not empty: comparing it
        # would report a difference that may not exist.
        if label.casefold() in skipped or label not in right:
            continue
        if old != right[label]:
            found.append(Difference(record, form, label, old, right[label]))
    return found


def compare_folders(
    source: Path, target: Path, ignore: tuple[str, ...] = ()
) -> Comparison:
    """Compare every file both folders have; ``source`` is the one to trust."""
    result = Comparison()
    for folder in (source, target):
        if not folder.is_dir():
            result.error = f"{folder} is not a folder"
            return result
    skipped = {name.casefold() for name in ignore}
    ours = {
        path.name: path for path in source.iterdir() if path.suffix.lower() in _READABLE
    }
    theirs = {
        path.name: path for path in target.iterdir() if path.suffix.lower() in _READABLE
    }
    result.only_in_source = sorted(set(ours) - set(theirs))
    result.only_in_target = sorted(set(theirs) - set(ours))
    for name in sorted(set(ours) & set(theirs)):
        left, right = read_fields_file(ours[name]), read_fields_file(theirs[name])
        if left is None or right is None:
            result.unreadable.append(name)
            continue
        result.compared += 1
        result.one_sided += len(set(left) ^ set(right))
        record, form = split_name(name)
        result.differences += _field_differences(record, form, left, right, skipped)
    return result


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.casefold()).strip("-") or "field"


def write_report(
    comparison: Comparison, folder: Path, source_name: str, target_name: str
) -> list[Path]:
    """Write the differences as one table, plus one table per field.

    ``differences.csv`` lists everything. Each file under ``by-field`` holds
    the records that differ in one field with the value they should get,
    ready to be imported as the data rows of a card that sets that field.
    """
    folder.mkdir(parents=True, exist_ok=True)
    written = [folder / "differences.csv"]
    with written[0].open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["product", "form", "field", source_name, target_name])
        for item in comparison.differences:
            writer.writerow(
                [item.record, item.form, item.field, item.source, item.target]
            )
    groups: dict[tuple[str, str], list[Difference]] = {}
    for item in comparison.differences:
        groups.setdefault((item.form, item.field), []).append(item)
    parts = folder / "by-field"
    if parts.is_dir():
        for stale in parts.glob("*.csv"):
            stale.unlink()
    for (form, label), items in sorted(groups.items()):
        parts.mkdir(parents=True, exist_ok=True)
        name = "-".join(
            part for part in (_slug(form) if form else "", _slug(label)) if part
        )
        path = parts / f"{name}.csv"
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["product", "value", "current"])
            for item in items:
                writer.writerow([item.record, item.source, item.target])
        written.append(path)
    return written


def summary(comparison: Comparison, source_name: str, target_name: str) -> str:
    """A short text report of a comparison."""
    if comparison.error:
        return comparison.error
    records = {(item.record, item.form) for item in comparison.differences}
    lines = [
        f"{comparison.compared} record files compared, {source_name} being the one "
        f"to trust: {len(records)} differ, {len(comparison.differences)} field "
        "differences."
    ]
    for label, count in comparison.by_field.most_common():
        lines.append(f"  {count:4}  {label}")
    if comparison.only_in_source:
        names = ", ".join(comparison.only_in_source[:10])
        more = len(comparison.only_in_source) - 10
        lines.append(
            f"Missing in {target_name} ({len(comparison.only_in_source)}): {names}"
            + (f" and {more} more" if more > 0 else "")
        )
    if comparison.only_in_target:
        lines.append(f"Only in {target_name}: {len(comparison.only_in_target)} files")
    if comparison.one_sided:
        lines.append(
            f"{comparison.one_sided} fields were read on one side only and were "
            "not compared."
        )
    if comparison.unreadable:
        lines.append(f"Could not be read: {', '.join(comparison.unreadable[:10])}")
    return "\n".join(lines)
