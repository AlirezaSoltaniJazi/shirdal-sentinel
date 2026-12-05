"""A yes/no dialog for destructive actions."""

from sentinel.i18n import t


async def confirm(title: str, note: str, action: str = "") -> bool:
    """Ask before doing something that cannot be undone; True means go ahead.

    ``action`` is what the button that goes ahead says: "Delete" when none
    is given. Like the title and the note, it comes in the language of the page.
    """
    from nicegui import ui

    with ui.dialog() as dialog, ui.card().classes("p-6 gap-4"):
        ui.label(title).classes("text-lg font-semibold")
        ui.label(note).classes("text-sm s-muted")
        with ui.row().classes("w-full justify-end gap-2"):
            ui.button(t("Cancel"), on_click=lambda: dialog.submit(False)).props("flat")
            ui.button(
                action or t("Delete"), on_click=lambda: dialog.submit(True)
            ).props("unelevated color=negative")
    return bool(await dialog)
