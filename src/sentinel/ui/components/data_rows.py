"""Editor for a card's data rows: one column per ``{{placeholder}}``."""

from collections.abc import Callable
from typing import Any

from sentinel.data_rows import Row, fit_rows, parse_table

# More rows than this are kept but not drawn, to keep the page quick.
MAX_SHOWN = 60
_MAX_FILE_BYTES = 2_000_000


def import_rows(text: str, columns: list[str]) -> tuple[list[Row], str, str]:
    """Rows from an uploaded file, shaped to the card's columns.

    Returns the rows, a problem that stopped the import, and a note about
    columns that did not line up.
    """
    rows, problem = parse_table(text)
    if problem:
        return [], problem, ""
    if not rows:
        return [], "The file has column names but no rows.", ""
    fitted, missing, ignored = fit_rows(rows, columns)
    if len(missing) == len(columns):
        wanted = ", ".join(columns)
        return [], f"No column in the file matches the card's columns ({wanted}).", ""
    notes = []
    if missing:
        notes.append(f"nothing for: {', '.join(missing)}")
    if ignored:
        notes.append(f"left out: {', '.join(ignored)}")
    return fitted, "", "; ".join(notes)


def data_rows_editor(
    rows: list[Row],
    columns: list[str],
    unused: list[str],
    redraw: Callable[[], None],
) -> None:
    """A table of inputs, one row per run of the card.

    ``rows`` is edited in place. ``redraw`` is called after a row is added or
    removed or a file is imported; typing in a cell does not redraw anything.
    """
    from nicegui import events, ui

    async def uploaded(event: events.UploadEventArguments) -> None:
        text = (await event.file.read()).decode("utf-8-sig", errors="replace")
        picker.reset()
        found, problem, note = import_rows(text, columns)
        if problem:
            ui.notify(problem, type="warning", timeout=8000)
            return
        rows[:] = found
        count = f"Imported {len(found)} row{'s' if len(found) != 1 else ''}"
        ui.notify(f"{count} ({note})" if note else count, type="positive")
        redraw()

    def add() -> None:
        rows.append({name: "" for name in [*columns, *unused]})
        redraw()

    def remove(index: int) -> None:
        del rows[index]
        redraw()

    def clear() -> None:
        rows.clear()
        redraw()

    def set_cell(row: Row, name: str, event: Any) -> None:
        row[name] = event.value or ""

    with ui.card().classes("w-full p-4 gap-2"):
        with ui.row().classes("w-full items-center gap-2"):
            ui.icon("table_rows", size="18px").classes("s-muted")
            ui.label("Data rows").classes("font-semibold")
            ui.label(f"{len(rows)} row{'s' if len(rows) != 1 else ''}").classes(
                "text-xs s-muted"
            )
            ui.space()
            picker = ui.upload(
                on_upload=uploaded, auto_upload=True, max_file_size=_MAX_FILE_BYTES
            ).props('accept=".csv,.tsv,.txt"')
            picker.classes("hidden")
            ui.button(
                "Import CSV",
                icon="upload_file",
                on_click=lambda: picker.run_method("pickFiles"),
            ).props("flat dense no-caps")
            ui.button("Add row", icon="add", on_click=add).props("flat dense no-caps")
            if rows:
                ui.button("Clear", icon="delete_sweep", on_click=clear).props(
                    "flat dense no-caps"
                ).classes("s-muted")
        ui.label(
            "The card runs once for every row. Each column is a {{placeholder}} "
            "from the text above; Claude compiles the card with the first row, and "
            "the other rows replay without AI. A CSV file needs the column names "
            "on its first line."
        ).classes("text-xs s-muted")
        if not rows:
            return
        shown = [*columns, *unused]
        template = f"36px repeat({len(shown)}, minmax(170px, 1fr)) 32px"
        with (
            ui.element("div").classes("w-full overflow-auto").style("max-height: 420px")
        ):
            with (
                ui.element("div")
                .classes("grid gap-2 items-center")
                .style(f"grid-template-columns: {template}; min-width: max-content")
            ):
                ui.label("#").classes("text-xs s-muted")
                for name in shown:
                    note = " (not used)" if name in unused else ""
                    ui.label(f"{{{{{name}}}}}{note}").classes("text-xs s-mono s-muted")
                ui.label("")
                for index, row in enumerate(rows[:MAX_SHOWN]):
                    ui.label(str(index + 1)).classes("text-xs s-muted")
                    for name in shown:
                        cell = ui.input(value=row.get(name, ""))
                        cell.props(
                            f'outlined dense aria-label="{name}, row {index + 1}"'
                        )
                        cell.on_value_change(
                            lambda event, row=row, name=name: set_cell(row, name, event)
                        )
                    ui.button(
                        icon="close", on_click=lambda index=index: remove(index)
                    ).props(
                        f'flat round dense size=sm aria-label="Remove row {index + 1}"'
                    ).classes(
                        "s-muted"
                    )
        if len(rows) > MAX_SHOWN:
            ui.label(
                f"Showing the first {MAX_SHOWN} of {len(rows)} rows. All of them "
                "run; to change the rest, edit the file and import it again."
            ).classes("text-xs s-muted")
