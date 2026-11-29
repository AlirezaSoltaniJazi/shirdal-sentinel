"""A yes/no dialog for destructive actions."""


async def confirm(title: str, note: str, action: str = "Delete") -> bool:
    """Ask before doing something that cannot be undone; True means go ahead."""
    from nicegui import ui

    with ui.dialog() as dialog, ui.card().classes("p-6 gap-4"):
        ui.label(title).classes("text-lg font-semibold")
        ui.label(note).classes("text-sm s-muted")
        with ui.row().classes("w-full justify-end gap-2"):
            ui.button("Cancel", on_click=lambda: dialog.submit(False)).props("flat")
            ui.button(action, on_click=lambda: dialog.submit(True)).props(
                "unelevated color=negative"
            )
    return bool(await dialog)
