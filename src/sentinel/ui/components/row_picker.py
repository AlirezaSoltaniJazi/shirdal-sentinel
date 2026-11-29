"""A small dialog asking which data row a run should start at."""


async def pick_row(total: int, suggested: int = 1) -> int | None:
    """Ask for a row number from 1 to ``total``; None when cancelled."""
    from nicegui import ui

    with ui.dialog() as dialog, ui.card().classes("p-6 gap-4"):
        ui.label("Run from a chosen row").classes("text-lg font-semibold")
        ui.label(
            f"This card has {total} rows. The rows before the one you pick are "
            "left out of this run."
        ).classes("text-sm s-muted")
        number = ui.number(
            "Start at row", value=min(max(suggested, 1), total), min=1, max=total
        )
        number.props("outlined dense autofocus").classes("w-full")

        def submit() -> None:
            try:
                chosen = int(number.value)
            except TypeError, ValueError:
                chosen = 0
            if 1 <= chosen <= total:
                dialog.submit(chosen)
            else:
                ui.notify(f"Give a row from 1 to {total}", type="warning")

        number.on("keydown.enter", submit)
        with ui.row().classes("w-full justify-end gap-2"):
            ui.button("Cancel", on_click=lambda: dialog.submit(None)).props("flat")
            ui.button("Run", icon="play_arrow", on_click=submit).props("unelevated")
    chosen = await dialog
    return int(chosen) if chosen else None
