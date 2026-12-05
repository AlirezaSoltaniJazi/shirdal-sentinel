"""The saved elements, the locator changes waiting for approval, and the
history of every element."""

from collections import Counter
from collections.abc import Callable
from typing import Any

from nicegui import ui

from sentinel.i18n import later, t, t_n
from sentinel.locator_store import (
    ACTIVE,
    PROPOSED,
    ElementRow,
    approve,
    describe_locator,
    fact_changes,
    group_by_site,
    locator_diff,
    reject,
)
from sentinel.ui.components.board_filters import chip_row, chips_to_show
from sentinel.elements import ElementLibrary
from sentinel.locator_times import LOOKED_AT
from sentinel.ui.components.locator_diff import locator_diff_view
from sentinel.ui.components.locator_speed import ABOUT as SPEED_ABOUT
from sentinel.ui.components.locator_speed import locator_speed
from sentinel.ui.components.saved_elements import saved_elements
from sentinel.ui.list_filters import LOCATOR_STATUSES, filter_elements
from sentinel.ui.layout import header, named, page_body, page_title
from sentinel.ui.services import get_cards, get_locators, get_runs, get_settings

_HISTORY_ROWS = 1000
SAVED, REPAIRS, SPEED = "saved", "repairs", "speed"
_NO_SITE = later("Page not recorded")
_STATUS_LABELS = {
    "active": later("In use"),
    "proposed": later("Waiting"),
    "superseded": later("Replaced"),
    "rejected": later("Rejected"),
    "outdated": later("Dropped"),
}
Decide = Callable[[ElementRow, bool], None]


def _title(row: ElementRow) -> str:
    number = int(row.doc.get("step_index", 0)) + 1
    card = row.doc.get("card_name") or row.card_id
    return t(
        "{card} · step {number}: {step}",
        card=card,
        number=number,
        step=row.doc.get("step_text", ""),
    )


def _proposal(row: ElementRow, decide: Decide) -> None:
    """One repair: where it happened, what changed, and the two decisions."""
    with ui.card().classes("w-full p-4 gap-3"):
        with ui.row().classes("w-full items-start gap-3 no-wrap"):
            ui.icon("healing", size="22px").classes("text-warning mt-1")
            with ui.column().classes("gap-0 grow min-w-0"):
                ui.link(_title(row), f"/card/{row.card_id}").classes("font-medium")
                ui.label(row.page or t("Page not recorded")).classes(
                    "text-xs s-muted break-all"
                )
        if row.doc.get("reason"):
            ui.label(row.doc["reason"]).classes("text-sm")
        locator_diff_view(locator_diff(row.before, row.locators))
        changes = fact_changes(
            row.doc.get("before_facts", {}), row.doc.get("facts", {})
        )
        if changes:
            ui.label(t("What changed on the element")).classes("text-xs s-muted")
            with ui.column().classes("w-full gap-0 s-code s-mono"):
                for change in changes:
                    ui.label(change).classes("break-all")
        with ui.row().classes("w-full justify-end gap-2"):
            ui.button(t("Reject"), on_click=lambda: decide(row, False)).props("flat")
            ui.button(
                t("Approve"), icon="check", on_click=lambda: decide(row, True)
            ).props("unelevated")


def _history_row(row: ElementRow) -> None:
    label = t(_STATUS_LABELS.get(row.status, row.status))
    first = describe_locator(row.locators[0]) if row.locators else t("no locators")
    summary = f"v{row.version} · {label} · {_title(row)}"
    when = row.created_at[:16].replace("T", " ")
    with ui.expansion(summary, caption=f"{when} · {first}").classes("w-full"):
        with ui.column().classes("w-full gap-2 pb-2"):
            ui.label(row.page or t("Page not recorded")).classes(
                "text-xs s-muted break-all"
            )
            with ui.column().classes("w-full gap-0 s-code s-mono"):
                for index, raw in enumerate(row.locators, start=1):
                    ui.label(f"{index}. {describe_locator(raw)}").classes("break-all")
            facts = row.doc.get("facts") or {}
            if facts:
                ui.label(t("The element")).classes("text-xs s-muted")
                with ui.column().classes("w-full gap-0 s-code s-mono"):
                    for key in sorted(facts):
                        ui.label(f"{key}: {facts[key]}").classes("break-all")


def _site_heading(site: str, note: str) -> None:
    """The base address of a site, above the locator changes found on it."""
    with ui.row().classes("w-full items-center gap-2 pt-1"):
        ui.icon("public", size="18px").classes("s-muted")
        ui.label(site or t(_NO_SITE)).classes("font-medium break-all")
        ui.label(note).classes("text-xs s-muted")


def _site_history(site: str, rows: list[ElementRow], opened: bool) -> None:
    """Every recorded version on one site, drawn when the site is opened."""
    in_use = sum(1 for row in rows if row.status == ACTIVE)
    caption = t_n(
        len(rows),
        "{count} version, {in_use} in use",
        "{count} versions, {in_use} in use",
        in_use=in_use,
    )
    group = ui.expansion(
        site or t(_NO_SITE), caption=caption, icon="public", value=opened
    )
    with group.classes("w-full"):
        body = ui.column().classes("w-full gap-0")
    drawn = False

    def draw() -> None:
        nonlocal drawn
        if drawn or not group.value:
            return
        drawn = True
        with body:
            for row in rows:
                _history_row(row)

    group.on_value_change(draw)
    draw()


def _nothing_waiting() -> None:
    """What stands in place of the changes to approve when there are none."""
    with ui.card().classes("w-full p-8 items-center gap-2"):
        ui.icon("verified", size="36px").classes("s-muted")
        ui.label(t("Nothing to approve")).classes("font-medium")
        ui.label(
            t(
                "When a run finds an element only through a fallback locator, "
                "the corrected locators show up here."
            )
        ).classes("text-sm s-muted text-center")


def _filters(
    learned: list[ElementRow], chosen: dict[str, Any], changed: Callable[[], None]
) -> None:
    """Search and status chips: the search narrows both lists, the chips the history."""

    def typed(event: Any) -> None:
        chosen["text"] = event.value or ""
        changed()

    counts = Counter(row.status for row in learned)
    with ui.column().classes("w-full gap-2"):
        search = ui.input(placeholder=t("Search by card, step, page or locator"))
        search.props("outlined dense clearable debounce=250").style("width: 360px")
        named(search, t("Search locators")).on_value_change(typed)
        with search.add_slot("prepend"):
            ui.icon("search", size="18px")
        chip_row(
            t("History"),
            chips_to_show(
                {key: t(label) for key, label in LOCATOR_STATUSES.items()},
                counts,
                chosen["statuses"],
            ),
            chosen["statuses"],
            changed,
        )


def first_tab(asked: str, waiting: int) -> str:
    """The part of the page that shows first: the one that was asked for, the
    repairs while one waits for a decision, else the saved elements."""
    if asked in (SAVED, REPAIRS, SPEED):
        return asked
    return REPAIRS if waiting else SAVED


def _repairs(refresh_badge: Callable[[], None]) -> None:
    """The changes waiting for a decision, and the history of every element."""
    store = get_locators()

    def redraw() -> None:
        waiting.refresh()
        history.refresh()
        refresh_badge()

    def decide(row: ElementRow, accept: bool) -> None:
        result = (
            approve(store, get_cards(), row.id) if accept else reject(store, row.id)
        )
        if not result.success:
            ui.notify(result.error or t("Could not do that"), type="warning")
        elif accept:
            ui.notify(
                t("Approved. The card now uses the new locators."), type="positive"
            )
        else:
            ui.notify(t("Rejected. The card keeps its locators."), type="info")
        redraw()

    def approve_all() -> None:
        rows = store.pending()
        done = sum(1 for row in rows if approve(store, get_cards(), row.id).success)
        ui.notify(
            t("Approved {done} of {count} changes", done=done, count=len(rows)),
            type="positive",
        )
        redraw()

    chosen: dict[str, Any] = {"text": "", "statuses": []}

    def narrowed() -> None:
        waiting.refresh()
        history.refresh()

    @ui.refreshable
    def waiting() -> None:
        rows = filter_elements(store.pending(), chosen["text"], [])
        with ui.row().classes("w-full items-center"):
            ui.label(t("Waiting for approval ({count})", count=len(rows))).classes(
                "font-semibold"
            )
            ui.space()
            if len(rows) > 1:
                ui.button(
                    t("Approve all"), icon="done_all", on_click=approve_all
                ).props("flat no-caps")
        if not rows:
            _nothing_waiting()
            return
        for site, found in group_by_site(rows):
            _site_heading(
                site,
                t_n(len(found), "{count} change waiting", "{count} changes waiting"),
            )
            for row in found:
                _proposal(row, decide)

    @ui.refreshable
    def history() -> None:
        every = [row for row in store.history(_HISTORY_ROWS) if row.status != PROPOSED]
        rows = filter_elements(every, chosen["text"], chosen["statuses"])
        ui.label(t("History")).classes("font-semibold pt-2")
        if not rows:
            ui.label(
                t("Nothing in the history matches these filters.")
                if every
                else t(
                    "No elements recorded yet. They are recorded when a step is "
                    "compiled and passes."
                )
            ).classes("text-sm s-muted")
            return
        in_use = sum(1 for row in rows if row.status == ACTIVE)
        sites = group_by_site(rows)
        ui.label(
            t_n(
                len(sites),
                "Latest {versions} versions on {count} site, {in_use} in use, "
                "grouped by the site's base address. Older versions are kept "
                "when an element's locators change.",
                "Latest {versions} versions on {count} sites, {in_use} in use, "
                "grouped by the site's base address. Older versions are kept "
                "when an element's locators change.",
                versions=len(rows),
                in_use=in_use,
            )
        ).classes("text-sm s-muted -mt-3")
        with ui.card().classes("w-full p-0"):
            for site, found in sites:
                _site_history(site, found, opened=len(sites) == 1)

    learned = store.history(_HISTORY_ROWS)
    _filters([row for row in learned if row.status != PROPOSED], chosen, narrowed)
    waiting()
    history()


@ui.page("/locators")
def page_locators(tab: str = "") -> None:
    """Keep saved elements, approve or reject locator repairs and browse what
    was learned."""
    refresh_badge = header("Locators")
    with page_body():
        page_title(t("Locators"))
        count = len(get_locators().pending())
        first = first_tab(tab, count)
        with ui.tabs(value=first).props("no-caps dense inline-label") as tabs:
            tabs.classes("self-start")
            ui.tab(SAVED, t("Saved elements"), icon="bookmarks")
            ui.tab(
                REPAIRS,
                t("Repairs ({count})", count=count) if count else t("Repairs"),
                icon="healing",
            )
            ui.tab(SPEED, t("Speed"), icon="timer")
        with (
            ui.tab_panels(tabs, value=first)
            .classes("w-full bg-transparent")
            .props("animated=false")
        ):
            with ui.tab_panel(SAVED).classes("p-0 gap-4"):
                ui.label(
                    t(
                        "An element saved under a name, with how each platform "
                        "finds it: a locator for the web, Android and iOS, or a "
                        "common one for every platform that has none of its own. "
                        "A step uses it with element: its_name, and follows when "
                        "the element changes."
                    )
                ).classes("text-sm s-muted max-w-2xl")
                saved_elements(
                    ElementLibrary(get_settings().elements_path),
                    lambda: get_cards().list(),
                )
            with ui.tab_panel(REPAIRS).classes("p-0 gap-4"):
                ui.label(
                    t(
                        "Each element a step works on keeps up to ten verified "
                        "locators. If the first one stops matching, a run carries "
                        "on with the next and proposes a corrected set here. A "
                        "card only changes after you approve."
                    )
                ).classes("text-sm s-muted max-w-2xl")
                _repairs(refresh_badge)
            with ui.tab_panel(SPEED).classes("p-0 gap-4"):
                ui.label(t(SPEED_ABOUT, count=LOOKED_AT)).classes(
                    "text-sm s-muted max-w-2xl"
                )
                locator_speed(lambda: get_runs().recent(LOOKED_AT))
