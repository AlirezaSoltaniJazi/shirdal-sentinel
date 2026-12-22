"""A button that picks a file, a CSV file as a rule, and hands its text over."""

from collections.abc import Callable

from sentinel.i18n import t

MAX_FILE_BYTES = 2_000_000


def import_button(
    on_text: Callable[[str], None],
    tooltip: str = "",
    label: str = "",
    accept: str = ".csv,.tsv,.txt",
    most: int = MAX_FILE_BYTES,
) -> None:
    """An "Import CSV" button, or another ``label`` for another kind of
    file. ``on_text`` gets the text of the chosen file.

    The file is read as UTF-8, with or without the mark Excel puts in front.
    """
    from nicegui import events, ui

    async def uploaded(event: events.UploadEventArguments) -> None:
        text = (await event.file.read()).decode("utf-8-sig", errors="replace")
        picker.reset()
        on_text(text)

    picker = ui.upload(on_upload=uploaded, auto_upload=True, max_file_size=most).props(
        f'accept="{accept}"'
    )
    picker.classes("hidden")
    button = ui.button(
        label or t("Import CSV"),
        icon="upload_file",
        on_click=lambda: picker.run_method("pickFiles"),
    ).props("flat dense no-caps")
    if tooltip:
        button.tooltip(tooltip)
