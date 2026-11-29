"""Wording for a run in progress and for how its data rows ended."""

from typing import Any

from sentinel.engine.control import PAUSE, STOP
from sentinel.runs import skipped_rows
from sentinel.ui.run_control import RunHandle

_PHASES = {
    "starting": "Opening the browser",
    "running": "Running",
    "compiling": "Claude is compiling",
    "healing": "Claude is repairing",
}


def progress_text(handle: RunHandle, total: int) -> str:
    """What a run is doing right now, in a few words."""
    position = (handle.current or 0) + 1
    phase = _PHASES.get(handle.phase, "Running")
    in_rows = bool(handle.rows) and handle.row is not None
    if handle.paused:
        where = f" at row {(handle.row or 0) + 1} of {handle.rows}" if in_rows else ""
        return f"Paused{where}. The browser stays open until you continue."
    if handle.phase == "starting":
        text = phase
    elif handle.exploring:
        text = f"Claude is working out step {position}"
    else:
        text = f"{phase} step {position} of {total}"
        if in_rows:
            text = f"Row {(handle.row or 0) + 1} of {handle.rows}: {text.lower()}"
    if handle.language and len(handle.languages) > 1:
        place = handle.languages.index(handle.language) + 1
        lowered = text[:1].lower() + text[1:]
        text = f"{handle.language} ({place} of {len(handle.languages)}): {lowered}"
    if handle.request == STOP:
        return f"{text}. Stopping after this step…"
    if handle.request == PAUSE:
        return f"{text}. Pausing after this step…"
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
    text = f"{passed} of {len(rows)} rows passed"
    if skipped:
        text += f", {len(skipped)} skipped as already done"
    return text
