"""Shared page frame: header, navigation and the dark-mode switch."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from sentinel.system_info import sentinel_version
from sentinel import i18n
from sentinel.i18n import later, t

# The logo: the Shirdal, the griffin of Persian myth, on a sentinel's shield.
ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
LOGO_URL = "/assets/logo.png"

NavItem = tuple[str, str, str]
# The menu down the left side of every page. Each page has its name in
# English, which the pages also use to say which one is open, its address and
# its icon. The pages stand in groups, named for what they are used for, so
# the eye finds one among many; help and setup stand apart, at the menu's foot.
NAV_GROUPS: tuple[tuple[str, tuple[NavItem, ...]], ...] = (
    (
        later("Build"),
        (
            (later("Cards"), "/", "style"),
            (later("Locators"), "/locators", "healing"),
            (later("Test data"), "/data", "badge"),
            (later("Profiles"), "/profiles", "account_circle"),
        ),
    ),
    (
        later("Run"),
        (
            (later("Devices"), "/devices", "devices"),
            (later("Test distribution"), "/distribution", "hub"),
        ),
    ),
    (
        later("Checks"),
        (
            (later("Accessibility"), "/accessibility", "accessibility_new"),
            (later("Localization"), "/localization", "translate"),
        ),
    ),
    (
        later("Results"),
        (
            (later("Runs"), "/runs", "history"),
            (later("Dashboard"), "/dashboard", "insights"),
            (later("Performance"), "/performance", "speed"),
            (later("Captures"), "/captures", "photo_library"),
        ),
    ),
)
NAV_FOOT: tuple[NavItem, ...] = (
    (later("Guide"), "/guide", "menu_book"),
    (later("Settings"), "/settings", "settings"),
    (later("System"), "/system", "info"),
)
NAV_ITEMS: tuple[NavItem, ...] = (
    *(item for _, items in NAV_GROUPS for item in items),
    *NAV_FOOT,
)
# Below this width the menu folds away, and the button in the bar opens it.
_MENU_FOLDS_BELOW = 1024
_MENU_WIDTH = 224
MENU = later("Menu")
# A language written from the right has the menu on the right, but Quasar
# keeps its room on the left, under the menu: the room moves to the right.
_MENU_CSS = f"""
[dir="rtl"] .q-page-container[style*="padding-left"] {{
    padding-left: 0 !important; padding-right: {_MENU_WIDTH}px !important;
}}
"""
_KIND_ICONS = {
    later("Page"): "web",
    later("Guide"): "menu_book",
    later("Card"): "style",
    later("Profile"): "account_circle",
}
_LONGEST_SHOWN = 18  # characters of an environment's name in the top bar
SKIP = later("Skip to the content")
MAIN_ID = "s-main"


def _environment_picker() -> None:
    """Which environment the runs read their values from, and a way to change it."""
    from nicegui import ui

    from sentinel.secrets import known_environments
    from sentinel.ui.services import get_settings
    from sentinel.variables import open_store

    settings = get_settings()
    store = open_store(settings)

    def use(name: str) -> None:
        problem = store.use(name)
        if problem:
            ui.notify(problem, type="warning")
            return
        ui.notify(t("Runs now read the values of {name}.", name=name), type="positive")
        shown.refresh()

    seen: dict[str, Any] = {"name": store.default(), "stamp": store.stamp()}

    def follow() -> None:
        # The default can change elsewhere: on the Test data page, by an
        # import, in another tab. The bar must not show a stale one. Every
        # open page asks every two seconds, so the files are read only when
        # one of them was written.
        stamp = store.stamp()
        if stamp == seen["stamp"]:
            return
        seen["stamp"] = stamp
        if store.default() != seen["name"]:
            shown.refresh()

    @ui.refreshable
    def shown() -> None:
        current = seen["name"] = store.default()
        label = current if len(current) <= _LONGEST_SHOWN else current[:17] + "…"
        with ui.dropdown_button(
            label or t("Environment"), icon="dns", auto_close=True
        ) as button:
            for name in known_environments(store, settings.environments):
                item = ui.item(name, on_click=lambda name=name: use(name))
                if name == current:
                    item.classes("font-semibold")
        button.props("flat dense no-caps").classes("s-muted")
        named(button, t("Environment of the runs"))
        button.tooltip(
            t(
                "Runs read the values of {current}. Its variables are under "
                "Test data.",
                current=current,
            )
            if current
            else t(
                "No environment is chosen yet. Pick the one the runs should "
                "read their values from."
            )
        )

    shown()
    ui.timer(2.0, follow)


_VERSION_STYLE = "font-size: 10px; line-height: 1; margin-top: 3px"


def version_label() -> str:
    """The version of Sentinel as the top bar shows it under the name."""
    return f"v{sentinel_version()}"


def header(active: str = "") -> Callable[[], None]:
    """Top bar. Every page calls this first.

    Returns a function that redraws the count of locator changes waiting for
    approval, for pages that change that count.
    """
    from nicegui import app, ui

    from sentinel.ui.capture_shortcut import listen
    from sentinel.ui.colour_vision import chosen_set, marks_css, signals_css
    from sentinel.ui.themes import chosen, theme_css

    refresh_badge: Callable[[], None] = lambda: None

    theme, signals = chosen(), chosen_set()
    ui.colors(
        primary=theme.light.accent,
        positive=signals.fill_good,
        negative=signals.fill_bad,
        warning="#d97706",
    )
    ui.add_css(theme_css(theme) + signals_css(signals) + marks_css() + _MENU_CSS)
    # A screen reader reads the page in the language it is told, and a
    # language that is written from the right has its page laid out so.
    language = i18n.current()
    ui.add_head_html(
        f'<script>document.documentElement.lang = "{language.code}";'
        f'document.documentElement.dir = "{language.direction}";</script>'
    )
    # The shortcut that takes a screenshot is heard on every page.
    listen()
    dark = ui.dark_mode(value=app.storage.user.get("dark", False))

    def toggle_dark() -> None:
        dark.value = not dark.value
        app.storage.user["dark"] = dark.value
        toggle.props(f"icon={'light_mode' if dark.value else 'dark_mode'}")

    with ui.header().classes("items-center px-4 py-2 gap-2 no-wrap"):
        # The first stop of the Tab key: past the bar and the menu, to what
        # the page is for.
        ui.link(t(SKIP), f"#{MAIN_ID}").classes("s-skip")
        fold = ui.button(icon="menu").props("flat round dense").classes("s-muted")
        named(fold, t(MENU)).tooltip(t(MENU))
        home = ui.link(target="/").classes("flex items-center gap-2 no-underline mr-4")
        with named(home, t("Sentinel: the cards")):
            ui.element("img").props(f'src="{LOGO_URL}" alt=""').style(
                "width: 30px; height: 30px"
            )
            with ui.column().classes("gap-0"):
                ui.label("Sentinel").classes("text-lg font-bold leading-none s-accent")
                ui.label(version_label()).classes("s-muted").style(_VERSION_STYLE)
        _search_button()
        ui.space()
        _environment_picker()
        toggle = (
            ui.button(on_click=toggle_dark)
            .props(
                f"flat round dense icon={'light_mode' if dark.value else 'dark_mode'}"
            )
            .classes("s-muted")
        )
        toggle.tooltip(t("Switch between light and dark"))
        named(toggle, t("Switch between light and dark"))
    with ui.left_drawer(bordered=True).props(
        f"breakpoint={_MENU_FOLDS_BELOW} width={_MENU_WIDTH}"
    ) as drawer:
        refresh_badge = _menu(active)
    fold.on_click(drawer.toggle)
    return refresh_badge


def _menu_link(item: NavItem, active: str) -> Callable[[], None] | None:
    """One page of the menu; returns the redraw of its count, if it has one."""
    from nicegui import ui

    label, target, icon = item
    classes = "s-nav no-underline flex items-center gap-3 w-full"
    link = ui.link(target=target)
    if label == active:
        classes += " s-nav-active"
        link.props('aria-current="page"')
    with link.classes(classes):
        ui.icon(icon, size="20px")
        ui.label(t(label)).classes("grow")
        if label == "Locators":
            return _waiting_badge()
    return None


def _menu(active: str) -> Callable[[], None]:
    """The pages, group by group, and help and setup at the foot.

    Returns the redraw of the count of locator changes waiting for approval.
    """
    from nicegui import ui

    redraw: Callable[[], None] = lambda: None
    menu = ui.element("nav").classes("h-full w-full flex flex-col gap-1 p-3")
    with named(menu, t(MENU)):
        for number, (group, items) in enumerate(NAV_GROUPS):
            caption = f"s-menu-group-{number}"
            ui.label(t(group)).classes("s-menu-group").props(f'id="{caption}"')
            with (
                ui.element("div")
                .classes("flex flex-col gap-1")
                .props(f'role="group" aria-labelledby="{caption}"')
            ):
                for item in items:
                    redraw = _menu_link(item, active) or redraw
        ui.space()
        ui.separator()
        for item in NAV_FOOT:
            _menu_link(item, active)
    return redraw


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
                t("Nothing found")
                if len(query.strip()) >= 2
                else t("Type two letters or more")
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
                    ui.label(t(hit.kind)).classes("text-xs s-muted shrink-0")

    with ui.dialog().props("position=top") as dialog:
        with ui.card().classes("p-4 gap-2").style("width: 620px; max-width: 94vw"):
            box = ui.input(placeholder=t("Search cards, the guide, pages and profiles"))
            box.props("outlined dense autofocus clearable debounce=200").classes(
                "w-full"
            )
            named(box, t("Search")).on_value_change(look)
            box.on("keydown.enter", open_first)
            with box.add_slot("prepend"):
                ui.icon("search", size="20px")
            results()
    button = ui.button(t("Search"), icon="search", on_click=dialog.open)
    button.props("flat no-caps dense").classes("s-nav")


def _waiting_badge() -> Callable[[], None]:
    """A count next to "Locators" when repairs wait for approval; returns its redraw."""
    from nicegui import ui

    from sentinel.ui.services import get_locators

    @ui.refreshable
    def badge() -> None:
        waiting = len(get_locators().pending())
        if waiting:
            badge_shown = ui.badge(str(waiting), color="warning").props("rounded")
            named(badge_shown, t("{count} waiting for approval", count=waiting))

    badge()
    return badge.refresh


@contextmanager
def page_body(width: str = "max-w-5xl") -> Iterator[None]:
    """Centered content column used by every page."""
    from nicegui import ui

    column = ui.column().classes(f"w-full {width} mx-auto px-6 py-6 gap-5 s-fade")
    with column.props(f'id="{MAIN_ID}" tabindex="-1"'):
        yield


def page_title(text: str) -> Any:
    """The name of a page, as its one heading of the first level."""
    from nicegui import ui

    title = ui.label(text).classes("text-2xl font-bold")
    return title.props('role="heading" aria-level="1"')


def named(element: Any, name: str) -> Any:
    """Give an element the name a screen reader says for it."""
    element.props["aria-label"] = name
    return element


def named_group(name: str, gap: str = "gap-1") -> Any:
    """A row of controls that a screen reader names as one group."""
    from nicegui import ui

    row = ui.row().classes(f"items-center {gap}").props('role="group"')
    return named(row, name)


def pressable(element: Any, name: str, press: Callable[[], Any]) -> Any:
    """Let the keyboard reach and press an element that a click presses: it
    is a stop of the Tab key, is called ``name``, and Enter presses it."""
    element.props('role="button" tabindex="0"')
    named(element, name)
    element.on("click", press)
    element.on("keydown.enter", press)
    return element


def name_link(text: str, target: str, classes: str = "") -> Any:
    """The name of a tile as a link, so the keyboard opens what a click on
    the tile opens. It looks like the name it is."""
    from nicegui import ui

    return ui.link(text, target).classes(f"s-name-link {classes}")
