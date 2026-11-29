"""Shared page frame: header, navigation and the dark-mode switch."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any

NAV_ITEMS: tuple[tuple[str, str, str], ...] = (
    ("Cards", "/", "style"),
    ("Runs", "/runs", "history"),
    ("Locators", "/locators", "healing"),
    ("Dashboard", "/dashboard", "insights"),
    ("Profiles", "/profiles", "account_circle"),
    ("Test data", "/data", "badge"),
    ("Settings", "/settings", "settings"),
    ("System", "/system", "info"),
    ("Guide", "/guide", "menu_book"),
)
# The search stands in the bar just before this page's link.
_SEARCH_BEFORE = "Guide"
_KIND_ICONS = {
    "Page": "web",
    "Guide": "menu_book",
    "Card": "style",
    "Profile": "account_circle",
}
PRIMARY = "#4f46e5"


def header(active: str = "") -> Callable[[], None]:
    """Top bar. Every page calls this first.

    Returns a function that redraws the count of locator changes waiting for
    approval, for pages that change that count.
    """
    from nicegui import app, ui

    refresh_badge: Callable[[], None] = lambda: None

    ui.colors(
        primary=PRIMARY, positive="#16a34a", negative="#dc2626", warning="#d97706"
    )
    dark = ui.dark_mode(value=app.storage.user.get("dark", False))

    def toggle_dark() -> None:
        dark.value = not dark.value
        app.storage.user["dark"] = dark.value
        toggle.props(f"icon={'light_mode' if dark.value else 'dark_mode'}")

    with ui.header().classes("items-center px-6 py-2 gap-2"):
        with ui.link(target="/").classes("flex items-center gap-2 no-underline mr-6"):
            ui.icon("shield", size="26px").style(f"color: {PRIMARY}")
            ui.label("Sentinel").classes("text-lg font-bold").style(f"color: {PRIMARY}")
        for label, target, icon in NAV_ITEMS:
            if label == _SEARCH_BEFORE:
                _search_button()
            classes = "s-nav no-underline flex items-center gap-2"
            if label == active:
                classes += " s-nav-active"
            with ui.link(target=target).classes(classes):
                ui.icon(icon, size="18px")
                ui.label(label)
                if label == "Locators":
                    refresh_badge = _waiting_badge()
        ui.space()
        toggle = (
            ui.button(on_click=toggle_dark)
            .props(
                f"flat round dense icon={'light_mode' if dark.value else 'dark_mode'}"
            )
            .classes("s-muted")
        )
        toggle.tooltip("Switch between light and dark")
        toggle.props('aria-label="Switch between light and dark"')
    return refresh_badge


def _search_button() -> None:
    """The search of the top bar: a button that opens a box to type in.

    It finds pages, sections of the guide, cards and profiles. Enter opens the
    first thing found.
    """
    from nicegui import ui

    from sentinel.profiles import list_profiles
    from sentinel.ui.guide import guide_sections
    from sentinel.ui.search import search
    from sentinel.ui.services import get_cards, get_settings

    found: list[Any] = []

    def look(event: Any) -> None:
        found[:] = search(
            event.value or "",
            get_cards().list(),
            guide_sections(),
            list_profiles(get_settings()),
        )
        results.refresh(event.value or "")

    def open_first() -> None:
        if found:
            ui.navigate.to(found[0].link)

    @ui.refreshable
    def results(query: str = "") -> None:
        if not found:
            hint = (
                "Nothing found"
                if len(query.strip()) >= 2
                else "Type two letters or more"
            )
            ui.label(hint).classes("text-sm s-muted px-1 py-2")
            return
        with (
            ui.column()
            .classes("w-full gap-0")
            .style("max-height: 60vh; overflow-y: auto")
        ):
            for hit in found:
                with ui.link(target=hit.link).classes(
                    "no-underline w-full s-hit flex items-center gap-3 no-wrap"
                ):
                    ui.icon(_KIND_ICONS.get(hit.kind, "search"), size="18px").classes(
                        "s-muted"
                    )
                    with ui.column().classes("gap-0 min-w-0 grow"):
                        ui.label(hit.title).classes("text-sm font-medium s-wrap")
                        ui.label(hit.detail).classes("text-xs s-muted s-wrap")
                    ui.label(hit.kind).classes("text-xs s-muted shrink-0")

    with ui.dialog().props("position=top") as dialog:
        with ui.card().classes("p-4 gap-2").style("width: 620px; max-width: 94vw"):
            box = ui.input(placeholder="Search cards, the guide, pages and profiles")
            box.props("outlined dense autofocus clearable debounce=200").classes(
                "w-full"
            )
            box.props('aria-label="Search"').on_value_change(look)
            box.on("keydown.enter", open_first)
            with box.add_slot("prepend"):
                ui.icon("search", size="20px")
            results()
    button = ui.button("Search", icon="search", on_click=dialog.open)
    button.props("flat no-caps dense").classes("s-nav")


def _waiting_badge() -> Callable[[], None]:
    """A count next to "Locators" when repairs wait for approval; returns its redraw."""
    from nicegui import ui

    from sentinel.ui.services import get_locators

    @ui.refreshable
    def badge() -> None:
        waiting = len(get_locators().pending())
        if waiting:
            ui.badge(str(waiting), color="warning").props(
                f'rounded aria-label="{waiting} waiting for approval"'
            )

    badge()
    return badge.refresh


@contextmanager
def page_body(width: str = "max-w-5xl") -> Iterator[None]:
    """Centered content column used by every page."""
    from nicegui import ui

    with ui.column().classes(f"w-full {width} mx-auto px-6 py-6 gap-5 s-fade"):
        yield
