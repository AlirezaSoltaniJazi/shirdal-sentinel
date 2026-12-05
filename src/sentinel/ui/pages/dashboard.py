"""Report dashboard: how the cards have been doing over a chosen period."""

from collections.abc import Callable
from datetime import UTC
from typing import Any

from nicegui import app, ui

from sentinel.i18n import later, t, t_n
from sentinel.reports import (
    CARD_SORTS,
    DEFAULT_CARD_SORT,
    RANGES,
    CardStats,
    Report,
    build_report,
    period_start,
    sort_cards,
)
from sentinel.ui.components.charts import (
    daily_results_chart,
    daily_results_table,
    legend,
    meter,
    ranked_bar,
    result_strip,
    stat_tile,
)
from sentinel.ui.components.pills import impact_pill
from sentinel.ui.components.step_result import format_duration
from sentinel.ui.formatting import time_ago
from sentinel.ui.layout import header, named, page_body, page_title
from sentinel.ui.board_tabs import group_names, tag_names
from sentinel.ui.list_filters import cards_matching
from sentinel.ui.services import get_cards, get_runs

_CARD_GRID = "grid-template-columns: minmax(170px, 2fr) 1.5fr 56px 80px 76px 150px 84px"
# The columns of the card table: sort key (None: not sortable), title, whether
# it is right-aligned, and a tooltip.
_CARD_COLUMNS: tuple[tuple[str | None, str, bool, str], ...] = (
    ("name", later("Card"), False, ""),
    ("pass_rate", later("Pass rate"), False, ""),
    ("runs", later("Runs"), True, ""),
    ("avg_time", later("Avg time"), True, ""),
    (
        "cost",
        "Claude",
        True,
        later("Spent on compiling and repairing this card's steps in the period"),
    ),
    (
        None,
        later("Recent results"),
        False,
        later("Up to the last 10 runs, newest on the right"),
    ),
    ("last_run", later("Last run"), True, ""),
)


def _load(days: int, only: set[str] | None = None) -> Report:
    """Runs of the period plus the one before it, for the comparison.

    ``only`` narrows the report to the runs of those cards.
    """
    since = period_start(days * 2).astimezone(UTC).isoformat(timespec="seconds")
    records = get_runs().since(since)
    if only is not None:
        records = [record for record in records if record.card_id in only]
    return build_report(records, days)


def _report_filters(chosen: dict[str, Any], changed: Callable[[], None]) -> None:
    """Narrow the whole report to a group, to tags, or to cards by name."""
    loads = get_cards().list()

    def put(name: str, value: Any) -> None:
        chosen[name] = value
        app.storage.user["report_filter"] = dict(chosen)
        changed()

    groups = {"": t("All groups")} | {name: name for name in group_names(loads)}
    with ui.row().classes("items-center gap-3"):
        ui.select(
            groups,
            value=chosen["group"] if chosen["group"] in groups else "",
            label=t("Group"),
            on_change=lambda event: put("group", event.value or ""),
        ).props("outlined dense options-dense").style("width: 200px")
        ui.select(
            tag_names(loads),
            value=[tag for tag in chosen["tags"] if tag in tag_names(loads)],
            label=t("Tags"),
            multiple=True,
            on_change=lambda event: put("tags", list(event.value or [])),
        ).props("outlined dense options-dense use-chips clearable").style(
            "width: 260px"
        )
        search = ui.input(placeholder=t("Search by card"), value=chosen["text"])
        search.props("outlined dense clearable debounce=300").style("width: 240px")
        named(search, t("Search the report by card"))
        search.on_value_change(lambda event: put("text", event.value or ""))
        with search.add_slot("prepend"):
            ui.icon("search", size="18px")


def _tiles(report: Report) -> None:
    rate = report.pass_rate
    with ui.row().classes("w-full gap-4 items-stretch"):
        stat_tile(
            t("Runs"),
            f"{report.total:,}",
            t(
                "{passed} passed · {not_passed} not passed",
                passed=f"{report.passed:,}",
                not_passed=f"{report.failed + report.error:,}",
            ),
        )
        stat_tile(
            t("Pass rate"),
            "—" if rate is None else f"{rate * 100:.0f}%",
            (
                t("vs previous {days} days", days=report.days)
                if report.pass_rate_change is not None
                else ""
            ),
            report.pass_rate_change,
        )
        stat_tile(t("Average run time"), format_duration(report.avg_duration_ms))
        stat_tile(
            t("Claude spend"),
            f"${report.cost_usd:.2f}",
            t(
                "{tokens} tokens, compiling only",
                tokens=f"{report.input_tokens + report.output_tokens:,}",
            ),
        )
        stat_tile(
            t("Repaired runs"),
            f"{report.healed:,}",
            t("passed after a locator repair"),
        )


def _daily(report: Report) -> None:
    with ui.card().classes("w-full p-4 gap-3"):
        with ui.row().classes("w-full items-center justify-between"):
            ui.label(t("Runs per day")).classes("font-semibold")
            legend()
        daily_results_chart(report.daily)
        with (
            ui.expansion(t("View as table"))
            .classes("w-full s-muted")
            .props("dense header-class='text-xs'")
        ):
            daily_results_table(report.daily)


def _card_row(card: CardStats) -> None:
    row = ui.element("div").classes("grid items-center gap-3 py-2 viz-row w-full")
    with row.style(_CARD_GRID):
        with ui.row().classes("items-center gap-2 min-w-0 no-wrap"):
            ui.link(card.name, f"/card/{card.card_id}").classes("text-sm truncate")
            if card.flaky:
                ui.label(t("Flaky")).classes("s-pill").style(
                    "color: var(--s-muted); border: 1px solid var(--s-border)"
                ).tooltip(
                    t("Recent results keep switching between passed and not passed")
                )
        with ui.row().classes("items-center gap-2 no-wrap"):
            meter(card.pass_rate)
            ui.label(f"{card.pass_rate * 100:.0f}%").classes("text-sm viz-num").style(
                "width: 40px; text-align: right"
            )
        ui.label(f"{card.runs:,}").classes("text-sm viz-num text-right")
        ui.label(format_duration(card.avg_duration_ms)).classes(
            "text-sm viz-num text-right"
        )
        ui.label(f"${card.cost_usd:.2f}" if card.cost_usd else "—").classes(
            "text-sm viz-num text-right"
        )
        result_strip(card.recent)
        ui.link(time_ago(card.last_started_at), f"/runs/{card.last_run_id}").classes(
            "text-xs text-right"
        )


def _chosen_sort() -> tuple[str, bool]:
    """The column and direction this person last ordered the card table by."""
    stored = app.storage.user.get("report_sort") or {}
    by = stored.get("by")
    if by not in CARD_SORTS:
        return DEFAULT_CARD_SORT, CARD_SORTS[DEFAULT_CARD_SORT][1]
    return by, bool(stored.get("descending", CARD_SORTS[by][1]))


def _column_head(
    column: tuple[str | None, str, bool, str],
    chosen: tuple[str, bool],
    on_sort: Callable[[str], None],
) -> None:
    """One title of the card table; a click on a sortable one orders by it."""
    key, title, right, tip = column
    title, tip = t(title), t(tip)
    if key is None:
        head = ui.label(title).classes("viz-head")
    else:
        head = ui.button(title, color=None, on_click=lambda: on_sort(key))
        head.props("flat dense no-caps no-wrap padding='2px 0'").classes("viz-head")
        if key == chosen[0]:
            head.props(f"icon-right={'south' if chosen[1] else 'north'}")
            named(
                head,
                (
                    t("{title}, sorted largest first", title=title)
                    if chosen[1]
                    else t("{title}, sorted smallest first", title=title)
                ),
            )
            head.style("color: inherit")
        tip = tip or t("Click to sort; click again to turn the order round")
    head.style(f"justify-self: {'end' if right else 'start'}")
    if tip:
        head.tooltip(tip)


@ui.refreshable
def _cards(report: Report) -> None:
    """The table of cards, ordered by the chosen column."""
    chosen = _chosen_sort()

    def sort(key: str) -> None:
        by, descending = chosen
        descending = (not descending) if key == by else CARD_SORTS[key][1]
        app.storage.user["report_sort"] = {"by": key, "descending": descending}
        _cards.refresh()

    with ui.card().classes("w-full p-4 gap-1"):
        ui.label(t("Cards")).classes("font-semibold pb-1")
        with (
            ui.element("div")
            .classes("grid gap-3 pb-2 w-full items-center")
            .style(_CARD_GRID)
        ):
            for column in _CARD_COLUMNS:
                _column_head(column, chosen, sort)
        for card in sort_cards(report.cards, *chosen):
            _card_row(card)


def _failing_steps(report: Report) -> None:
    with ui.card().classes("p-4 gap-2 grow").style("flex-basis: 380px"):
        ui.label(t("Steps that stop runs most often")).classes("font-semibold")
        if not report.step_failures:
            ui.label(t("No step failed in this period.")).classes("text-sm s-muted")
            return
        highest = report.step_failures[0].count
        for item in report.step_failures:
            with ui.column().classes("w-full gap-0 pt-2 viz-row"):
                with ui.row().classes(
                    "w-full items-baseline justify-between no-wrap gap-3"
                ):
                    ui.label(item.step_text or t("(no text)")).classes(
                        "text-sm truncate"
                    )
                    ui.link(item.card_name, f"/runs/{item.last_run_id}").classes(
                        "text-xs shrink-0"
                    )
                ranked_bar(item.count, highest)
                if item.last_message:
                    ui.label(item.last_message).classes("text-xs s-muted line-clamp-2")


def _violations(report: Report) -> None:
    with ui.card().classes("p-4 gap-2 grow").style("flex-basis: 380px"):
        ui.label(t("Accessibility rules broken most often")).classes("font-semibold")
        if not report.violations:
            ui.label(t("No accessibility violations in this period.")).classes(
                "text-sm s-muted"
            )
            return
        ui.label(t("Bars count affected elements across all runs.")).classes(
            "text-xs s-muted"
        )
        highest = report.violations[0].elements
        for item in report.violations:
            with ui.column().classes("w-full gap-0 pt-2 viz-row"):
                with ui.row().classes(
                    "w-full items-center justify-between no-wrap gap-3"
                ):
                    ui.label(item.help or item.rule).classes("text-sm truncate")
                    impact_pill(item.impact)
                ranked_bar(item.elements, highest)
                ui.label(
                    t_n(
                        item.runs,
                        "{rule} · in {count} run",
                        "{rule} · in {count} runs",
                        rule=item.rule,
                    )
                ).classes("text-xs s-muted")


@ui.page("/dashboard")
def page_dashboard() -> None:
    """Results, cost and weak spots for the last 7, 30 or 90 days."""
    header("Dashboard")
    stored = app.storage.user.get("report_days", 30)
    start = stored if stored in RANGES else 30

    kept = app.storage.user.get("report_filter") or {}
    chosen: dict[str, Any] = {
        "group": str(kept.get("group") or ""),
        "tags": [str(tag) for tag in kept.get("tags") or []],
        "text": str(kept.get("text") or ""),
        "days": start,
    }

    @ui.refreshable
    def content(days: int) -> None:
        only = cards_matching(
            get_cards().list(), chosen["group"], chosen["tags"], chosen["text"]
        )
        report = _load(days, only)
        if not report.total:
            with ui.card().classes("w-full p-10 items-center gap-2"):
                ui.icon("insights", size="40px").classes("s-muted")
                ui.label(
                    t("No runs in the last {days} days for these cards", days=days)
                    if only is not None
                    else t("No runs in the last {days} days", days=days)
                ).classes("text-lg font-semibold")
                ui.label(
                    t("Change the filters above.")
                    if only is not None
                    else t("Run a card, then come back.")
                ).classes("text-sm s-muted")
            return
        _tiles(report)
        _daily(report)
        _cards(report)
        with ui.row().classes("w-full gap-4 items-stretch"):
            _failing_steps(report)
            _violations(report)

    def change(event: object) -> None:
        days = getattr(event, "value", 30)
        app.storage.user["report_days"] = days
        chosen["days"] = days
        content.refresh(days)

    with page_body("max-w-6xl"):
        page_title(t("Dashboard"))
        ui.toggle(
            {days: t("Last {days} days", days=days) for days in RANGES},
            value=start,
            on_change=change,
        ).props("unelevated no-caps toggle-color=primary padding='6px 14px'").classes(
            "-mt-2"
        ).style(
            "border: 1px solid var(--s-border); border-radius: 8px; overflow: hidden"
        )
        _report_filters(chosen, lambda: content.refresh(chosen["days"]))
        content(start)
