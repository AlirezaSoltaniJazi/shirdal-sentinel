"""What the pages that come from the Devices page have in common: their head."""

from collections.abc import Callable
from typing import Any

from sentinel.i18n import t


def toggle_pause(button: Any, paused: bool, redraw: Callable[[], None]) -> bool:
    """Hold a live page still, or let it move again; returns whether it holds.

    The Pause button is made to say what pressing it does now, and a page
    that moves again is drawn with what came in the meantime.
    """
    paused = not paused
    button.set_text(t("Go on") if paused else t("Pause"))
    button.props(f"icon={'play_arrow' if paused else 'pause'}")
    if not paused:
        redraw()
    return paused


async def offer_running(
    tools: Any, picker: Any, chosen: str, first: dict[str, str] | None = None
) -> tuple[list[Any], str]:
    """Find the devices that are running, and offer them in a page's picker.

    Returns them with the one that is chosen: the one the page was opened
    for, or the only one that is running. ``first`` is what a page offers
    before the devices, such as a browser.
    """
    from nicegui import run

    from sentinel import devices

    found = await run.io_bound(devices.list_devices, tools)
    running = [d for part in found.values() for d in part.devices if d.running]
    if not chosen and len(running) == 1:
        chosen = running[0].id
    if picker is not None:
        own = first or {}
        picker.set_options(own | {d.id: f"{d.name} · {d.system}" for d in running})
        known = bool(chosen) and (
            chosen in own or devices.find(running, chosen) is not None
        )
        picker.set_value(chosen if known else None)
    return running, chosen


def back_to_devices() -> None:
    """The way back to the Devices page, at the top of a page that came from it."""
    from nicegui import ui

    with ui.link(target="/devices").classes(
        "no-underline s-muted flex items-center gap-1"
    ):
        ui.icon("arrow_back", size="16px")
        ui.label(t("All devices")).classes("text-sm")


def live_head(
    title: str,
    pause: Callable[[Any], None],
    clear: Callable[[], None],
    save: Callable[[], None],
    save_tip: str = "",
) -> None:
    """The way back to the devices, the title, and Pause, Clear and Save.

    ``pause`` is handed the Pause button, so it can change what it says.
    """
    from nicegui import ui

    from sentinel.ui.layout import page_title

    back_to_devices()
    with ui.row().classes("w-full items-center justify-between"):
        page_title(title)
        with ui.row().classes("items-center gap-2"):
            button = ui.button(t("Pause"), icon="pause").props("flat no-caps")
            button.on_click(lambda: pause(button))
            ui.button(t("Clear"), icon="clear_all", on_click=clear).props(
                "flat no-caps"
            )
            kept = ui.button(t("Save"), icon="download", on_click=save)
            kept.props("outline no-caps")
            if save_tip:
                kept.tooltip(save_tip)
