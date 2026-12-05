"""The Appearance card of the Settings page: how Sentinel looks in this browser."""

from sentinel.ui.themes import THEMES, Theme, choose, chosen

ABOUT = (
    "How Sentinel looks in this browser. It is kept for this browser alone "
    "and used at once; the switch in the top bar turns each theme light or dark."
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
        ui.label(theme.about).classes("text-xs s-muted mt-1")


def appearance_card() -> None:
    """The themes to choose from. A choice is used at once."""
    from nicegui import ui

    current = chosen().key
    with ui.card().classes("w-full p-5 gap-4"):
        ui.label("Appearance").classes("font-semibold")
        ui.label(ABOUT).classes("text-sm s-muted -mt-2")
        ui.label("Theme").classes("text-sm font-medium").props("id=s-theme-label")
        with ui.row().classes("w-full gap-3 -mt-2") as tiles:
            for theme in THEMES.values():
                _theme_tile(theme, current)
        tiles.props('role="group" aria-labelledby="s-theme-label"')
