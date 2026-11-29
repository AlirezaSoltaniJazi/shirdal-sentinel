"""Shows how an element's locators changed: added, kept and removed lines."""

from sentinel.locator_store import DiffLine

_CLASSES = {"+": "s-diff-add", "-": "s-diff-del", " ": "s-muted"}
_LABELS = {"+": "added", "-": "removed", " ": "unchanged"}


def locator_diff_view(lines: list[DiffLine]) -> None:
    """A ranked locator list with a sign in front of every line.

    The sign carries the meaning, so the view does not depend on colour. The
    first line that is not removed is the locator the step will use first.
    """
    from nicegui import ui

    with ui.column().classes("w-full gap-0 s-code s-mono"):
        first = True
        for line in lines:
            with ui.row().classes(f"w-full gap-2 no-wrap {_CLASSES[line.sign]}"):
                sign = "−" if line.sign == "-" else line.sign or " "
                ui.label(sign).classes("w-3 shrink-0 font-bold").props(
                    f'aria-label="{_LABELS[line.sign]}"'
                )
                ui.label(line.text).classes("break-all grow")
                if first and line.sign != "-":
                    ui.label("used first").classes("shrink-0 font-sans text-xs")
                    first = False
