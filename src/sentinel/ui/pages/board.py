"""Home page: the board of test cards."""

from collections import Counter
from collections.abc import Callable
from typing import Any

from nicegui import app, ui

from sentinel.cards import CardLoad
from sentinel.models import AppConfig, Card, CardKind, Step, StepType
from sentinel.runs import RunRecord
from sentinel.platforms import DEVICES, PLATFORMS, Platform, is_available
from sentinel.ui.board_tabs import (
    ALL,
    board_tabs,
    cards_in_tab,
    cards_of_platform,
    group_names,
    new_card_platform,
    platform_buttons,
    platform_choices,
    platform_from,
    tag_names,
)
from sentinel.ui.board_view import BoardView, arrange, chip_counts, view_from
from sentinel.ui.services import get_cards, get_favorites, get_runs, get_settings
from sentinel.ui.components.board_filters import board_filters
from sentinel.ui.components.card_menu import card_menu
from sentinel.ui.components.card_place import group_input, permanent_switch
from sentinel.ui.components.record_dialog import record_flow_dialog
from sentinel.ui.components.pills import (
    TYPE_HEX,
    TYPE_LABELS,
    group_pill,
    status_pill,
    tag_pill,
)
from sentinel.ui.formatting import time_ago
from sentinel.ui.layout import header, name_link, named, page_body, page_title
from sentinel.i18n import later, t, t_n

# Card kinds offered when creating a card: label and a one-line explanation.
_KINDS: dict[str, tuple[str, str]] = {
    CardKind.STEPS.value: (
        later("Steps"),
        later(
            "You write one step per line and pick its type. "
            "Most control, fewest tokens."
        ),
    ),
    CardKind.FREE.value: (
        later("Free description"),
        later(
            "You describe the test in your own words. Claude follows it once on the "
            "real page and saves the steps it took."
        ),
    ),
}


# What the new-card dialog asks for where a card starts, per platform: the
# field's label, an example, a tooltip, and how such a card is written.
_START: dict[Platform, tuple[str, str, str, str]] = {
    Platform.WEB: (later("Start URL (optional)"), "https://example.com", "", ""),
    Platform.API: (
        later("Address of the API (optional)"),
        "https://api.example.com",
        later("A request whose address is a path, such as /orders, is added to it."),
        later(
            "You write one step per line: a request, then the checks on its "
            "answer. No AI is used."
        ),
    ),
    Platform.ANDROID: (
        later("App: its package name"),
        "com.example.shop",
        later(
            "The name Android knows the app by. The run opens this app on the "
            "device before the first step."
        ),
        later(
            "You write one step per line and pick its type. Claude finds the "
            "element on the screen once, as it does on a web page."
        ),
    ),
}
_START[Platform.IOS] = (
    later("App: its bundle id"),
    "com.example.shop",
    later(
        "The name iOS knows the app by. The run opens this app on the simulator "
        "before the first step."
    ),
    _START[Platform.ANDROID][3],
)


def _platform_picker(chosen: Platform, choose: Callable[[Platform], None]) -> None:
    """One button per platform. One that is not built yet is shown and cannot
    be chosen."""
    buttons: dict[Platform, ui.button] = {}

    def mark(now: Platform) -> None:
        for platform, button in buttons.items():
            on = platform is now
            button.props(
                add="unelevated" if on else "outline",
                remove="outline" if on else "unelevated",
            )
            button.props(f'aria-pressed="{str(on).lower()}"')

    def pick(platform: Platform) -> None:
        mark(platform)
        choose(platform)

    with named(ui.row().classes("w-full gap-2").props('role="group"'), t("Platform")):
        for platform, label, ready in platform_buttons():
            button = ui.button(
                label,
                icon=PLATFORMS[platform].icon,
                on_click=lambda platform=platform: pick(platform),
            ).props("no-caps dense")
            button.classes("px-3").set_enabled(ready)
            button.tooltip(
                t(PLATFORMS[platform].about)
                if ready
                else t(
                    "{label} cards are under development and will be added soon.",
                    label=PLATFORMS[platform].label,
                )
            )
            buttons[platform] = button
    mark(chosen)


def _new_card_dialog(groups: list[str], section: Platform) -> ui.dialog:
    """The dialog that makes a card: of which platform, its name and where it starts."""
    chosen: dict[str, Any] = {
        "platform": new_card_platform(section),
        "url": "",
        "kind": CardKind.STEPS.value,
    }

    @ui.refreshable
    def by_platform() -> None:
        """What depends on the platform: where the card starts, how it is written."""
        web = chosen["platform"] is Platform.WEB
        label, sample, tip, how = _START[chosen["platform"]]
        url = ui.input(
            t(label),
            value=chosen["url"],
            placeholder=sample,
            on_change=lambda event: chosen.update(url=event.value or ""),
        )
        url.props("outlined").classes("w-full")
        if tip:
            url.tooltip(t(tip))
        ui.label(t("How do you want to write it?")).classes("text-sm font-medium")
        if not web:
            # Claude works a free card out in a browser, which only web cards have.
            ui.label(t(how)).classes("text-xs s-muted -mt-3")
            return
        kind = ui.radio(
            {key: t(label) for key, (label, _) in _KINDS.items()},
            value=chosen["kind"],
        ).classes("-mt-3")
        hint = ui.label(t(_KINDS[chosen["kind"]][1])).classes("text-xs s-muted -mt-3")

        def choose_kind(event: Any) -> None:
            chosen["kind"] = event.value
            hint.set_text(t(_KINDS[event.value][1]))

        kind.on_value_change(choose_kind)

    with (
        ui.dialog() as dialog,
        ui.card().classes("p-6 gap-4").style("width: 560px; max-width: 94vw"),
    ):
        ui.label(t("New test card")).classes("text-lg font-semibold")
        ui.label(t("What does it test?")).classes("text-sm font-medium")

        def choose_platform(platform: Platform) -> None:
            chosen["platform"] = platform
            if platform is not Platform.WEB:
                chosen["kind"] = CardKind.STEPS.value
            by_platform.refresh()

        _platform_picker(chosen["platform"], choose_platform)
        name = ui.input(t("Name"), placeholder=t("Search for Box")).props(
            "outlined autofocus"
        )
        name.classes("w-full")
        by_platform()
        group = group_input("", groups, lambda value: None).classes("w-full")
        permanent = permanent_switch(False)

        def create() -> None:
            title = (name.value or "").strip()
            if not title:
                ui.notify(t("Give the card a name"), type="warning")
                return
            platform: Platform = chosen["platform"]
            start = str(chosen["url"]).strip()
            card = Card(name=title, start_url=start, kind=CardKind(chosen["kind"]))
            card.platform = platform
            if platform in DEVICES:
                # What was typed is the app, not an address.
                card.start_url, card.app = "", AppConfig(id=start)
            card.group = (group.value or "").strip()
            if start and card.kind is CardKind.STEPS and platform is Platform.WEB:
                card.steps.append(Step(type=StepType.NAVIGATE, text=f"open {start}"))
            get_cards().save(card, permanent=bool(permanent.value))
            # Back on the board, the section of the new card is the one shown.
            app.storage.user["board_platform"] = platform.value
            dialog.close()
            ui.navigate.to(f"/card/{card.id}")

        name.on("keydown.enter", create)
        with ui.row().classes("w-full justify-end gap-2"):
            ui.button(t("Cancel"), on_click=dialog.close).props("flat")
            ui.button(t("Create card"), on_click=create).props("unelevated")
    return dialog


def _type_dots(card: Card) -> None:
    counts = Counter(step.type.value for step in card.steps)
    with ui.row().classes("items-center gap-3"):
        for step_type, label in TYPE_LABELS.items():
            if counts[step_type]:
                with ui.row().classes("items-center gap-1").tooltip(t(label)):
                    ui.element("span").classes("s-dot").style(
                        f"background: {TYPE_HEX[step_type]}"
                    )
                    ui.label(str(counts[step_type])).classes("text-xs s-muted")


def _star(card: Card, starred: bool, on_change: Callable[[], None]) -> None:
    """The favourite mark of a tile; a click flips it without opening the card."""

    def flip() -> None:
        get_favorites().toggle(card.id)
        on_change()

    says = t("Remove from favourites") if starred else t("Add to favourites")
    star = ui.button(icon="star" if starred else "star_border")
    named(star, says).props("flat round dense size=sm")
    star.props(f'aria-pressed="{str(starred).lower()}"')
    star.classes("s-accent" if starred else "s-muted").on("click.stop", flip)
    star.tooltip(says)


def _kind_notes(card: Card, permanent: bool) -> None:
    """Small notes under the name: a free card, a permanent card."""
    notes = []
    if card.kind is CardKind.FREE:
        notes.append(("notes", t("Free description"), ""))
    if permanent:
        notes.append(
            ("push_pin", t("Permanent"), t("Saved in the committed cards folder"))
        )
    if notes:
        with ui.row().classes("items-center gap-3 s-muted"):
            for icon, text, tip in notes:
                with ui.row().classes("items-center gap-1") as note:
                    ui.icon(icon, size="14px")
                    ui.label(text).classes("text-xs")
                if tip:
                    note.tooltip(tip)


def _tile(
    load: CardLoad,
    last: RunRecord | None,
    starred: bool,
    known: tuple[list[str], list[str]],
    redraw: Callable[[], None],
) -> None:
    """One card of the board. ``known`` holds every group and every tag in use."""
    card = load.card
    assert card is not None

    def open_card(card_id: str = card.id) -> None:
        ui.navigate.to(f"/card/{card_id}")

    with ui.card().classes("s-tile p-4 gap-3 w-full min-w-0").on("click", open_card):
        with ui.row().classes("w-full items-start justify-between no-wrap gap-2"):
            with ui.column().classes("gap-1 min-w-0"):
                name_link(
                    card.name,
                    f"/card/{card.id}",
                    "text-base font-semibold leading-tight s-wrap",
                )
                _kind_notes(card, load.permanent)
            with ui.row().classes("items-center gap-1 no-wrap"):
                status_pill(last.status if last else "never")
                _star(card, starred, redraw)
                card_menu(card, known[0], known[1], redraw)
        if card.description:
            ui.label(card.description).classes(
                "text-sm s-muted line-clamp-2 s-wrap w-full"
            )
        with ui.row().classes("w-full items-center justify-between"):
            _type_dots(card)
            if last:
                ui.label(time_ago(last.started_at)).classes("text-xs s-muted")
        pending = card.ai_steps_pending()
        if pending or card.tags or card.group:
            with ui.row().classes("items-center gap-2"):
                if card.group:
                    group_pill(card.group)
                for tag in card.tags:
                    tag_pill(tag)
                if card.plan_stale():
                    ui.label(t("description to compile")).classes(
                        "text-xs text-warning"
                    )
                elif pending:
                    ui.label(
                        t_n(
                            pending,
                            "{count} step to compile",
                            "{count} steps to compile",
                        )
                    ).classes("text-xs text-warning")


def _broken_tile(load: CardLoad) -> None:
    with ui.card().classes("p-4 gap-2 w-full"):
        with ui.row().classes("items-center gap-2 text-negative"):
            ui.icon("report", size="18px")
            ui.label(t("Unreadable card file")).classes("font-semibold")
        ui.label(load.error or "").classes("text-sm s-muted s-wrap")


def _empty() -> None:
    with ui.card().classes("w-full p-10 items-center gap-3"):
        ui.icon("style", size="40px").classes("s-muted")
        ui.label(t("No test cards yet")).classes("text-lg font-semibold")
        ui.label(
            t(
                "A card is one test case. Write its steps in plain English; "
                "Claude compiles them once, and after that they replay for free."
            )
        ).classes("text-sm s-muted text-center max-w-md")


def _coming_soon(platform: Platform) -> None:
    """What a section says while its platform is still under development."""
    info = PLATFORMS[platform]
    with ui.card().classes("w-full p-10 items-center gap-2"):
        ui.icon(info.icon, size="36px").classes("s-muted")
        ui.label(t("{label} cards are under development", label=info.label)).classes(
            "text-lg font-semibold"
        )
        ui.label(t(info.about)).classes("text-sm s-muted text-center max-w-md")
        ui.label(t("They will be added soon.")).classes("text-sm s-muted")
        ui.label(
            t(
                "One card will be able to cross platforms: get a token from the API, "
                "use it on the web, and check the result in an app."
            )
        ).classes("text-xs s-muted text-center max-w-md pt-2")


@ui.refreshable
def _board() -> None:
    """The heading, the tabs when there is more than All, and the cards.

    It reads the cards again each time it is drawn, so a change made from a
    card's menu shows at once.
    """
    every = get_cards().list()
    platform = platform_from(app.storage.user.get("board_platform"))
    loads = cards_of_platform(every, platform)
    latest = get_runs().last_by_card()
    favorites = get_favorites().ids()
    known = (group_names(loads), tag_names(loads))
    dialog = _new_card_dialog(known[0], platform)
    ready = is_available(platform)

    def choose_platform(event: Any) -> None:
        app.storage.user["board_platform"] = event.value
        _board.refresh()

    with ui.row().classes("w-full items-center justify-between"):
        with ui.column().classes("gap-0"):
            page_title(t("Test cards"))
            ui.label(
                t_n(
                    len(loads),
                    "{count} {label} card",
                    "{count} {label} cards",
                    label=PLATFORMS[platform].label,
                )
            ).classes("text-sm s-muted")
        with ui.row().classes("items-center gap-2"):
            on_web = platform is Platform.WEB
            look = ui.button(
                t("Inspector"),
                icon="ads_click",
                on_click=lambda: ui.navigate.to(
                    "/inspector?device=browser" if on_web else "/inspector"
                ),
            ).props("flat no-caps")
            look.tooltip(
                t(
                    "Press an element on a page or on a device's screen to get its "
                    "locators, and add it to a card"
                )
            )
            look.set_visibility(platform is not Platform.API)
            on_device = platform in (Platform.ANDROID, Platform.IOS)
            record = ui.button(
                t("Record a flow"),
                icon="fiber_manual_record",
                on_click=lambda: (
                    ui.navigate.to("/inspector")
                    if on_device
                    else record_flow_dialog(get_settings(), known[0])
                ),
            ).props("outline")
            record.tooltip(
                t(
                    "On the Inspector: choose the device, press Record a flow, and "
                    "do the flow there; every tap becomes a step"
                )
                if on_device
                else t("Do the flow in a browser; every action becomes a step")
            )
            new = ui.button(t("New card"), icon="add", on_click=dialog.open)
            new.props("unelevated")
            new.tooltip(t("A card of any platform that is built: you choose which"))
            # A flow is recorded in a browser or on a device, not on an API.
            record.set_enabled(ready and platform is not Platform.API)
    sections = ui.toggle(
        platform_choices(every), value=platform.value, on_change=choose_platform
    )
    named(sections, t("Platform")).props("no-caps unelevated toggle-color=primary")
    if not ready:
        _coming_soon(platform)
        return
    if not loads:
        _empty()
        return
    tabs = board_tabs(loads, favorites)
    chosen = app.storage.user.get("board_tab", ALL)
    if chosen not in {tab.key for tab in tabs}:
        chosen = ALL

    def choose(event: Any) -> None:
        app.storage.user["board_tab"] = event.value
        _board.refresh()

    if len(tabs) > 1:
        with (
            ui.tabs(value=chosen, on_change=choose)
            .props("dense no-caps align=left inline-label")
            .classes("w-full")
        ):
            for tab in tabs:
                ui.tab(tab.key, label=f"{tab.label} ({tab.count})", icon=tab.icon)
    _cards_of_tab(cards_in_tab(loads, favorites, chosen), latest, favorites, known)


def _cards_of_tab(
    shown: list[CardLoad],
    latest: dict[str, RunRecord],
    favorites: set[str],
    known: tuple[list[str], list[str]],
) -> None:
    """The search, sort and filter bar, and under it the cards that match.

    Only the cards are drawn again when a filter changes, so the search box
    keeps the cursor while you type.
    """
    view = view_from(app.storage.user.get("board_view"))

    def changed() -> None:
        app.storage.user["board_view"] = view.to_dict()
        cards.refresh()

    def clear() -> None:
        kept = BoardView(sort=view.sort, reverse=view.reverse)
        app.storage.user["board_view"] = kept.to_dict()
        _board.refresh()

    @ui.refreshable
    def cards() -> None:
        matching = arrange(shown, latest, favorites, view)
        if view.filtering:
            ui.label(
                t(
                    "Showing {count} of {count2} cards",
                    count=len(matching),
                    count2=len(shown),
                )
            ).classes("text-sm s-muted")
        if not matching:
            with ui.card().classes("w-full p-8 items-center gap-2"):
                ui.icon("filter_alt_off", size="32px").classes("s-muted")
                ui.label(t("No card matches these filters")).classes("font-medium")
                ui.button(t("Clear filters"), on_click=clear).props("flat no-caps")
            return
        grid = "w-full gap-4 grid-cols-1 md:grid-cols-2 lg:grid-cols-3"
        with ui.grid().classes(grid):
            for load in matching:
                if load.card is None:
                    _broken_tile(load)
                    continue
                starred = load.card.id in favorites
                _tile(load, latest.get(load.card.id), starred, known, _board.refresh)

    board_filters(view, chip_counts(shown, latest, favorites), changed, clear)
    cards()


@ui.page("/")
def page_board() -> None:
    """Board of all cards with their latest result."""
    header("Cards")
    with page_body("max-w-6xl"):
        _board()
