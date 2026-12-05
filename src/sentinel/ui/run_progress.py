"""Wording for a run in progress and for how its data rows ended."""

from typing import Any

from sentinel.engine.control import PAUSE, STOP
from sentinel.i18n import later, t
from sentinel.runs import skipped_rows
from sentinel.ui.run_control import RunHandle

# What a run is doing: as the words that start the line, and as the words
# that go on after a colon, such as "Row 2 of 9: running step 1 of 4".
_DOING: dict[str, tuple[str, str]] = {
    "starting": (later("Opening the browser"), later("opening the browser")),
    "exploring": (
        later("Claude is working out step {position}"),
        later("claude is working out step {position}"),
    ),
    "running": (
        later("Running step {position} of {total}"),
        later("running step {position} of {total}"),
    ),
    "compiling": (
        later("Claude is compiling step {position} of {total}"),
        later("claude is compiling step {position} of {total}"),
    ),
    "healing": (
        later("Claude is repairing step {position} of {total}"),
        later("claude is repairing step {position} of {total}"),
    ),
}


def _doing(handle: RunHandle) -> str:
    """The key of ``_DOING`` for what a run is at."""
    if handle.phase == "starting":
        return "starting"
    if handle.exploring:
        return "exploring"
    return handle.phase if handle.phase in _DOING else "running"


def progress_text(handle: RunHandle, total: int) -> str:
    """What a run is doing right now, in a few words."""
    in_rows = bool(handle.rows) and handle.row is not None
    row = (handle.row or 0) + 1
    if handle.paused:
        if in_rows:
            return t(
                "Paused at row {row} of {rows}. "
                "The browser stays open until you continue.",
                row=row,
                rows=handle.rows,
            )
        return t("Paused. The browser stays open until you continue.")
    doing = _doing(handle)
    first, after = _DOING[doing]
    step = {"position": (handle.current or 0) + 1, "total": total}
    # With several languages the line starts with the language, and
    # everything else goes on after it.
    several = bool(handle.language) and len(handle.languages) > 1
    if in_rows and doing not in ("starting", "exploring"):
        place = {"row": row, "rows": handle.rows, "doing": t(after, **step)}
        text = (
            t("row {row} of {rows}: {doing}", **place)
            if several
            else t("Row {row} of {rows}: {doing}", **place)
        )
    else:
        text = t(after if several else first, **step)
    if several:
        text = t(
            "{language} ({place} of {count}): {doing}",
            language=handle.language,
            place=handle.languages.index(handle.language) + 1,
            count=len(handle.languages),
            doing=text,
        )
    if handle.request == STOP:
        return t("{doing}. Stopping after this step…", doing=text)
    if handle.request == PAUSE:
        return t("{doing}. Pausing after this step…", doing=text)
    return f"{text}…"


def row_summary(summary: dict[str, Any]) -> str:
    """For a card with data rows: how many rows passed, and how many were skipped.

    A row passed when every one of its steps did. A row is skipped when a skip
    check found its work already done. Other skipped steps only follow a
    failure or a stop, so a row holding one is not done.
    """
    steps = summary.get("steps", [])
    skipped = set(skipped_rows(steps))
    rows: dict[int, bool] = {}
    for step in steps:
        number = step.get("row")
        if number is not None:
            good = step.get("status") == "passed"
            rows[number] = rows.get(number, True) and good
    if not rows:
        return ""
    passed = sum(1 for number, good in rows.items() if good and number not in skipped)
    if skipped:
        return t(
            "{passed} of {count} rows passed, {skipped} skipped as already done",
            passed=passed,
            count=len(rows),
            skipped=len(skipped),
        )
    return t("{passed} of {count} rows passed", passed=passed, count=len(rows))
