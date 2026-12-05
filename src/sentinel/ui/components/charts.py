"""Dashboard figures, built from plain elements so they follow the page theme."""

import math

from sentinel.i18n import later, t
from sentinel.reports import DayStats
from sentinel.ui.layout import named

# Stack order, bottom to top. Passed and failed are never neighbours, which
# keeps them apart for red-green colour-blind readers.
SERIES: tuple[tuple[str, str, str], ...] = (
    ("passed", later("Passed"), "var(--viz-passed)"),
    ("error", later("Could not run"), "var(--viz-error)"),
    ("failed", later("Failed"), "var(--viz-failed)"),
)
RESULT_ICONS: dict[str, tuple[str, str, str]] = {
    "passed": ("check_circle", "var(--viz-passed)", later("Passed")),
    "error": ("error", "var(--viz-error)", later("Could not run")),
    "failed": ("cancel", "var(--viz-failed)", later("Failed")),
}
_MAX_TICKS = 4
_MAX_X_LABELS = 8


def axis_ticks(highest: int) -> list[int]:
    """Round tick values from 0 up to at least ``highest``, at most five of them."""
    if highest <= 0:
        return [0, 1]
    step = 1
    for exponent in range(12):
        fitting = [
            factor * 10**exponent
            for factor in (1, 2, 5)
            if math.ceil(highest / (factor * 10**exponent)) <= _MAX_TICKS
        ]
        if fitting:
            step = fitting[0]
            break
    top = math.ceil(highest / step) * step
    return list(range(0, top + 1, step))


def labelled_days(count: int) -> set[int]:
    """Which column indexes get a date label, so labels never crowd."""
    if count <= _MAX_X_LABELS:
        return set(range(count))
    stride = math.ceil(count / _MAX_X_LABELS)
    return set(range(count - 1, -1, -stride))


def day_summary(day: DayStats) -> str:
    """One sentence for a day's column, used for keyboard and screen readers."""
    when = day.day.strftime("%a %d %b")
    if not day.total:
        return t("{when}: no runs", when=when)
    return t(
        "{when}: {passed} passed, {error} could not run, {failed} failed",
        when=when,
        passed=day.passed,
        error=day.error,
        failed=day.failed,
    )


def stat_tile(
    label: str, value: str, note: str = "", change: float | None = None
) -> None:
    """A headline number with an optional comparison to the previous period."""
    from nicegui import ui

    with ui.card().classes("p-4 gap-1 grow").style("min-width: 150px"):
        ui.label(label).classes("text-sm s-muted")
        ui.label(value).classes("viz-tile-value")
        if change is not None:
            up = change >= 0
            colour = "var(--viz-up)" if up else "var(--viz-failed)"
            with ui.row().classes("items-center gap-1").style(f"color: {colour}"):
                ui.icon("arrow_upward" if up else "arrow_downward", size="14px")
                ui.label(t("{points} pts", points=f"{abs(change):.1f}")).classes(
                    "text-xs font-medium"
                )
        if note:
            ui.label(note).classes("text-xs s-muted")


def legend() -> None:
    """Names the three result series."""
    from nicegui import ui

    with ui.row().classes("items-center gap-4"):
        for _, label, colour in SERIES:
            with ui.row().classes("items-center gap-2"):
                ui.element("span").classes("viz-swatch").style(f"background: {colour}")
                ui.label(t(label)).classes("text-xs s-muted")


def _column(day: DayStats, top: int) -> None:
    from nicegui import ui

    column = ui.element("div").classes("viz-col")
    named(column.props("tabindex=0 role=img"), day_summary(day))
    with column:
        present = [item for item in SERIES if getattr(day, item[0])]
        for key, _, colour in present:
            height = getattr(day, key) / top * 100
            classes = "viz-seg viz-seg-top" if key == present[-1][0] else "viz-seg"
            ui.element("div").classes(classes).style(
                f"height: {height:.2f}%; background: {colour}"
            )
        with ui.tooltip().classes("text-xs"):
            ui.label(day.day.strftime("%A %d %B")).classes("font-medium")
            if not day.total:
                ui.label(t("No runs"))
            for key, label, colour in reversed(SERIES):
                with ui.row().classes("items-center gap-2 no-wrap"):
                    ui.element("span").classes("viz-key").style(f"background: {colour}")
                    ui.label(str(getattr(day, key))).classes("font-semibold viz-num")
                    ui.label(t(label))


def daily_results_chart(daily: list[DayStats]) -> None:
    """Runs per day, stacked by result."""
    from nicegui import ui

    ticks = axis_ticks(max((day.total for day in daily), default=0))
    top = ticks[-1]
    with ui.element("div").classes("viz-frame"):
        with ui.element("div").classes("viz-plot"):
            for tick in ticks:
                position = tick / top * 100
                if tick:
                    ui.element("div").classes("viz-grid").style(f"bottom: {position}%")
                ui.label(str(tick)).classes("viz-tick").style(f"bottom: {position}%")
            with ui.element("div").classes("viz-cols"):
                for day in daily:
                    _column(day, top)
        labelled = labelled_days(len(daily))
        with ui.element("div").classes("viz-xaxis"):
            for index, day in enumerate(daily):
                text = day.day.strftime("%d %b") if index in labelled else ""
                ui.label(text).classes("viz-xlabel")


def daily_results_table(daily: list[DayStats]) -> None:
    """The same data as the chart, as a table (days with runs only)."""
    from nicegui import ui

    rows = [
        {
            "day": day.day.strftime("%a %d %b %Y"),
            "passed": day.passed,
            "error": day.error,
            "failed": day.failed,
            "total": day.total,
        }
        for day in reversed(daily)
        if day.total
    ]
    columns = [
        {"name": "day", "label": t("Day"), "field": "day", "align": "left"},
        {"name": "passed", "label": t("Passed"), "field": "passed"},
        {"name": "error", "label": t("Could not run"), "field": "error"},
        {"name": "failed", "label": t("Failed"), "field": "failed"},
        {"name": "total", "label": t("Total"), "field": "total"},
    ]
    ui.table(columns=columns, rows=rows, row_key="day").props("flat dense").classes(
        "w-full viz-num"
    )


def meter(share: float) -> None:
    """A thin bar filled to ``share`` (0 to 1) on a lighter track of the same hue."""
    from nicegui import ui

    with ui.element("div").classes("viz-meter grow"):
        ui.element("div").style(f"width: {max(0.0, min(share, 1.0)) * 100:.1f}%")


def result_strip(statuses: list[str]) -> None:
    """Recent results, oldest to newest, as icons (shape and colour both differ)."""
    from nicegui import ui

    with ui.row().classes("items-center gap-0 no-wrap"):
        for status in statuses:
            icon, colour, label = RESULT_ICONS.get(status, RESULT_ICONS["error"])
            ui.icon(icon, size="15px").style(f"color: {colour}").tooltip(t(label))


def ranked_bar(value: int, highest: int) -> None:
    """One bar of a ranked list, with its value at the tip."""
    from nicegui import ui

    share = value / highest if highest else 0
    with ui.element("div").classes("flex items-center gap-2 w-full"):
        # The widest bar stops short of the edge, leaving room for its value.
        ui.element("div").classes("viz-bar").style(
            f"width: calc((100% - 56px) * {share:.4f})"
        )
        ui.label(f"{value:,}").classes("text-sm viz-num")
