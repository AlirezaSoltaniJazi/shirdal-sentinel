"""The Appearance card of the Settings page: how Sentinel looks in this
browser, and which language it speaks."""

from typing import Any

from sentinel import i18n
from sentinel.i18n import LANGUAGES, later, t
from sentinel.ui.colour_vision import choose_safe, safe_chosen
from sentinel.ui.themes import THEMES, Theme, choose, chosen

ABOUT = later(
    "How Sentinel looks and which language it speaks in this browser. It is "
    "kept for this browser alone and used at once; the switch in the top bar "
    "turns each theme light or dark."
)
SAFE_LABEL = later("Colours for colour-blind people")
SAFE_ABOUT = later(
    "Passed is blue and failed is orange, where they are green and red by "
    "habit: colours that stay apart for every kind of colour blindness. "
    "Each result also has an icon and a word."
)
LANGUAGE_ABOUT = later(
    "A text that has no translation yet is shown in English. The guide, and "
    "what a run writes down, stay in English."
)


def swatches(theme: Theme) -> tuple[str, str, str]:
    """Three colours that tell a theme from the others: its accent, its dark
    page and its light page."""
    return theme.light.primary, theme.dark.page, theme.light.page


def _theme_tile(theme: Theme, current: str) -> None:
    from nicegui import ui

    def pick() -> None:
        if choose(theme.key):
            ui.navigate.reload()

    pressed = "true" if theme.key == current else "false"
    tile = ui.element("button").classes("s-theme")
    tile.props(f'type="button" aria-pressed="{pressed}"').on("click", pick)
    with tile:
        with ui.row().classes("items-center gap-1 no-wrap"):
            for colour in swatches(theme):
                ui.element("span").classes("s-swatch").style(f"background: {colour}")
            ui.label(theme.name).classes("font-semibold ml-2")
            if theme.key == current:
                ui.icon("check_circle", size="18px").classes("s-accent ml-auto")
        ui.label(t(theme.about)).classes("text-xs s-muted mt-1")


def appearance_card() -> None:
    """The themes to choose from. A choice is used at once."""
    from nicegui import ui

    current = chosen().key
    with ui.card().classes("w-full p-5 gap-4"):
        ui.label(t("Appearance")).classes("font-semibold")
        ui.label(t(ABOUT)).classes("text-sm s-muted -mt-2")
        _language()
        ui.label(t("Theme")).classes("text-sm font-medium").props("id=s-theme-label")
        with ui.row().classes("w-full gap-3 -mt-2") as tiles:
            for theme in THEMES.values():
                _theme_tile(theme, current)
        tiles.props('role="group" aria-labelledby="s-theme-label"')
        _colour_vision()


def _colour_vision() -> None:
    """The switch to the colours of results for colour-blind people, with
    the results as this browser shows them now."""
    from nicegui import ui

    from sentinel.ui.components.pills import status_pill

    def switch(event: Any) -> None:
        choose_safe(bool(event.value))
        ui.navigate.reload()

    ui.separator()
    with ui.row().classes("w-full items-center gap-3"):
        ui.switch(t(SAFE_LABEL), value=safe_chosen(), on_change=switch)
        for status in ("passed", "failed", "error"):
            status_pill(status)
    ui.label(t(SAFE_ABOUT)).classes("text-xs s-muted -mt-2")


def _language() -> None:
    """The language of the web app. Each is listed in its own words."""
    from nicegui import ui

    def pick(event: Any) -> None:
        if i18n.choose(str(event.value)):
            ui.navigate.reload()

    choice = ui.select(
        {code: language.label for code, language in LANGUAGES.items()},
        value=i18n.current().code,
        label=t("Language"),
        on_change=pick,
    )
    choice.props("outlined dense options-dense").style("max-width: 320px")
    ui.label(t(LANGUAGE_ABOUT)).classes("text-xs s-muted -mt-2")
    ui.separator()
