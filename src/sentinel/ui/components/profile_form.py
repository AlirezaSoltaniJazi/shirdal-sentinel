"""Dialog for changing a saved profile's name and start page."""

from collections.abc import Callable

from sentinel.i18n import t


async def profile_form(
    name: str, url: str, save: Callable[[str, str], str | None]
) -> bool:
    """Edit a profile; True when it was saved.

    ``save`` receives the new name and start page and returns an error message
    to show, or None when the change was written. The dialog stays open on an
    error so nothing typed is lost.
    """
    from nicegui import ui

    with ui.dialog() as dialog, ui.card().classes("p-6 gap-4"):
        ui.label(t("Edit profile")).classes("text-lg font-semibold")
        name_box = ui.input(t("Name"), value=name).props("outlined dense autofocus")
        url_box = ui.input(
            t("Start page (optional)"),
            value=url,
            placeholder="https://example.com/login",
        ).props("outlined dense")
        for box in (name_box, url_box):
            box.style("width: 440px; max-width: 80vw")
        ui.label(
            t("Renaming keeps the saved logins and every card that uses this profile.")
        ).classes("text-xs s-muted")

        def submit() -> None:
            error = save(name_box.value or "", url_box.value or "")
            if error:
                ui.notify(error, type="warning")
                return
            dialog.submit(True)

        name_box.on("keydown.enter", submit)
        url_box.on("keydown.enter", submit)
        with ui.row().classes("w-full justify-end gap-2"):
            ui.button(t("Cancel"), on_click=lambda: dialog.submit(False)).props("flat")
            ui.button(t("Save"), on_click=submit).props("unelevated")
    return bool(await dialog)
