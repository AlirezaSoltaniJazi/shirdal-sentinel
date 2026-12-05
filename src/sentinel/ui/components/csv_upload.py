"""A button that picks a CSV file and hands its text over."""

from collections.abc import Callable

from sentinel.i18n import t

MAX_FILE_BYTES = 2_000_000


def import_button(on_text: Callable[[str], None], tooltip: str = "") -> None:
    """An "Import CSV" button. ``on_text`` gets the text of the chosen file.

    The file is read as UTF-8, with or without the mark Excel puts in front.
    """
    from nicegui import events, ui

    async def uploaded(event: events.UploadEventArguments) -> None:
        text = (await event.file.read()).decode("utf-8-sig", errors="replace")
        picker.reset()
        on_text(text)

    picker = ui.upload(
        on_upload=uploaded, auto_upload=True, max_file_size=MAX_FILE_BYTES
    ).props('accept=".csv,.tsv,.txt"')
    picker.classes("hidden")
    button = ui.button(
        t("Import CSV"),
        icon="upload_file",
        on_click=lambda: picker.run_method("pickFiles"),
    ).props("flat dense no-caps")
    if tooltip:
        button.tooltip(tooltip)
