"""The platform health check as the System page shows it."""

import sys

from sentinel import health
from sentinel.health import ATTENTION, MISSING, OFF, READY, Item, Section
from sentinel.i18n import t
from sentinel.ui.colour_vision import BAD, GOOD, IDLE, WARN
from sentinel.ui.layout import named
from sentinel.ui.services import get_settings

# state: (icon, colour)
_LOOKS: dict[str, tuple[str, str]] = {
    READY: ("check_circle", GOOD),
    ATTENTION: ("warning", WARN),
    MISSING: ("cancel", BAD),
    OFF: ("remove_circle_outline", IDLE),
}


_BREAK = "overflow-wrap: anywhere"
_DETAILS = f"flex: 1 1 260px; min-width: 0; {_BREAK}"


def item_look(item: Item) -> tuple[str, str]:
    """The icon and the colour of an item: an extra that is not there is no fault."""
    spare = item.optional and item.state != READY
    return _LOOKS[OFF if spare else item.state]


def section_look(section: Section) -> tuple[str, str]:
    """The icon and the colour of a platform. Extras nobody installed are grey."""
    extras_only = all(item.optional for item in section.items)
    if extras_only and any(item.state != READY for item in section.items):
        return _LOOKS[OFF]
    return _LOOKS[section.state]


def said(text: str) -> str:
    """A text of the check in the language of the page.

    A text with values in it is put together again, and a value that is a text
    itself is said the same way. A path, a version or what a program printed
    has no other words and comes back as it is.
    """
    if not isinstance(text, health.Text):
        return t(text)
    values = {
        name: said(value) if isinstance(value, str) else value
        for name, value in text.values.items()
    }
    return t(text.text, **values)


def opens(section: Section) -> bool:
    """True for a platform that shows its items at once: one with something to do."""
    return section.state in (ATTENTION, MISSING)


def _copy(command: str) -> None:
    from nicegui import ui

    ui.clipboard.write(command)
    ui.notify(t("Copied"), type="positive", timeout=1200)


def _command(command: str) -> None:
    from nicegui import ui

    with ui.row().classes("w-full items-start gap-1 no-wrap"):
        ui.label(command).classes("s-mono text-sm grow min-w-0").style(
            "white-space: pre-wrap; overflow-wrap: anywhere"
        )
        button = ui.button(icon="content_copy", on_click=lambda: _copy(command))
        button.props("flat dense round size=sm").classes("s-muted")
        named(button, t("Copy the command")).tooltip(t("Copy the command"))


def _item(item: Item) -> None:
    from nicegui import ui

    icon, colour = item_look(item)
    ready = item.state == READY
    with ui.row().classes("w-full items-start gap-3 py-2 viz-row"):
        ui.icon(icon, size="18px").style(f"color: {colour}; margin-top: 1px")
        with ui.column().classes("gap-0 shrink-0").style("width: 200px"):
            ui.label(said(item.name)).classes("text-sm s-wrap")
            if item.optional:
                ui.label(t("optional")).classes("text-xs s-muted")
        ui.label(item.version).classes("s-mono text-sm shrink-0 s-wrap").style(
            "width: 120px"
        )
        # On a narrow window the details go under the name, at full width.
        with ui.column().classes("gap-1").style(_DETAILS):
            if item.found:
                tone = " s-muted" if ready else " font-medium"
                ui.label(said(item.found)).classes("text-sm" + tone).style(_BREAK)
            if item.about:
                ui.label(said(item.about)).classes("text-xs s-muted s-wrap")
            if ready:
                return
            if item.fix:
                ui.label(said(item.fix)).classes("text-sm s-wrap")
            if item.command:
                _command(item.command)


def _section(section: Section) -> None:
    from nicegui import ui

    icon, colour = section_look(section)
    box = ui.expansion(value=opens(section)).classes("w-full viz-row").props("dense")
    with box.add_slot("header"):
        with ui.row().classes("w-full items-center gap-3 no-wrap"):
            ui.icon(section.icon, size="20px").classes("s-muted")
            ui.label(said(section.title)).classes("font-medium").style("width: 90px")
            ui.icon(icon, size="18px").style(f"color: {colour}")
            ui.label(said(section.summary)).classes("text-sm").style(f"color: {colour}")
    with box:
        ui.label(said(section.about)).classes("text-sm s-muted pb-1")
        for item in section.items:
            _item(item)


def _looking(title: str) -> None:
    from nicegui import ui

    with ui.row().classes("w-full items-center gap-3 px-4 py-2 viz-row"):
        ui.spinner(size="xs")
        ui.label(t(title)).classes("font-medium").style("width: 90px")
        ui.label(t("Looking…")).classes("text-sm s-muted")


def health_check() -> None:
    """The card: every platform with its state, and its items when opened.

    Each platform shows as soon as its own check is done, so one slow tool
    holds back its own platform only.
    """
    import asyncio

    from nicegui import run, ui

    places: dict[str, ui.column] = {}

    async def look_at(key: str, computer: health.Computer) -> None:
        places[key].clear()
        with places[key]:
            _looking(health.TITLES[key])
        found = await run.io_bound(health.check, get_settings(), computer, [key])
        places[key].clear()
        with places[key]:
            _section(found[0])

    async def look() -> None:
        computer = health.Computer()
        await asyncio.gather(*(look_at(key, computer) for key in health.SECTIONS))

    with ui.card().classes("w-full p-4 gap-1"):
        with ui.row().classes("w-full items-center justify-between"):
            ui.label(t("Platform health check")).classes("font-semibold")
            ui.button(t("Check again"), icon="refresh", on_click=look).props(
                "outline no-caps dense"
            ).classes("px-3")
        ui.label(
            t(
                "Is everything in place that each platform needs? Each item says "
                "whether it is there, which version, and how to put it right. The "
                "check only looks: it installs nothing and changes nothing."
            )
        ).classes("text-sm s-muted pb-1")
        if sys.platform != "darwin":
            ui.label(t(health.OTHER_SYSTEM)).classes("text-sm text-warning pb-1")
        for key in health.SECTIONS:
            places[key] = ui.column().classes("w-full gap-0")
    ui.timer(0.1, look, once=True)
