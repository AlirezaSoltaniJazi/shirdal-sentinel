"""Every load run that was kept, how a card's runs went over time, and two of
them beside each other."""

from typing import Any

from nicegui import app, ui

from sentinel.i18n import t, t_n
from sentinel.load_charts import both_charts, trend_charts
from sentinel.load_history import baselines, compare, history, take_in
from sentinel.load_testing import ms_text, saved_report
from sentinel.load_words import shape_name, span_text, users_text
from sentinel.ui.components.csv_upload import import_button
from sentinel.ui.components.load_parts import chart_box, comparison_box
from sentinel.ui.components.pills import status_pill
from sentinel.ui.formatting import local_time
from sentinel.ui.layout import header, name_link, page_body, page_title
from sentinel.ui.services import get_settings

_ROWS_SHOWN = 200
_TREND_RUNS = 60  # more would be drawn over each other
_REPORT_BYTES = 50_000_000  # a report has every second of a run of hours
_FILTERS = ("card", "shape", "environment", "result")


def filtered(rows: list[dict[str, Any]], view: dict[str, str]) -> list[dict[str, Any]]:
    """The runs that fit every filter that is set."""

    def value(row: dict[str, Any], name: str) -> str:
        if name == "result":
            return "passed" if row["passed"] else "failed"
        return str(row["card_id" if name == "card" else name])

    return [
        row
        for row in rows
        if all(view.get(name) in (None, "", value(row, name)) for name in _FILTERS)
    ]


def choices(rows: list[dict[str, Any]]) -> dict[str, dict[str, str]]:
    """What each filter can be set to, for the runs there are."""
    names: dict[str, str] = {}
    for row in rows:  # newest first: a card's latest name is the one shown
        names.setdefault(row["card_id"], row["name"])
    shapes = sorted({row["shape"] for row in rows})
    places = sorted({row["environment"] for row in rows} - {""})
    return {
        "card": {"": t("Every card")} | names,
        "shape": {"": t("Every shape")} | {name: shape_name(name) for name in shapes},
        "environment": {"": t("Every environment")} | {name: name for name in places},
        "result": {
            "": t("Every result"),
            "passed": t("Passed"),
            "failed": t("Failed"),
        },
    }


def _row(row: dict[str, Any], baseline: bool) -> None:
    with ui.row().classes("w-full items-center gap-3 py-2 viz-row"):
        with ui.element("div").style("width: 100px"):
            status_pill("passed" if row["passed"] else "failed")
        with ui.column().classes("gap-0 grow min-w-0"):
            with ui.row().classes("items-center gap-2"):
                name_link(row["name"], f"/load/{row['run_id']}", "text-sm font-medium")
                if baseline:
                    ui.label(t("Baseline")).classes("text-xs s-muted s-chip")
            parts = [
                local_time(row["started_at"]),
                shape_name(row["shape"]),
                users_text(row["peak_users"]),
                span_text(row["duration_s"]),
                row["environment"],
            ]
            ui.label(" · ".join(part for part in parts if part)).classes(
                "text-xs s-muted"
            )
        ui.label(
            t(
                "95% under {time}, {share}% failed",
                time=ms_text(row["p95"]),
                share=f"{row['error_rate']:g}",
            )
        ).classes("text-xs s-muted viz-num")


def _trends(rows: list[dict[str, Any]]) -> None:
    """How the runs of one card went, from the oldest to the newest."""
    runs = rows[:_TREND_RUNS][::-1]
    if len({row["card_id"] for row in runs}) != 1 or len(runs) < 2:
        ui.label(
            t("Choose a card with two runs or more to see how it does over time.")
        ).classes("text-sm s-muted")
        return
    days = [local_time(row["started_at"]) for row in runs]

    def said(place: float) -> str:
        """The day under the chart, and the day and time of a point."""
        return days[int(place)] if place < len(days) else ""

    for item in trend_charts(runs):
        chart_box(
            item.title,
            [float(number) for number in range(len(runs))],
            item.lines,
            item.unit,
            said=said,
            under=lambda place: said(place).split(",")[0],
        )


@ui.page("/performance")
def page_performance(card: str = "") -> None:
    """Every load run, searched by card, shape, environment and result."""
    header("Performance")
    settings = get_settings()
    kept = app.storage.user.get("performance_view")
    view: dict[str, str] = (
        {name: str(kept.get(name) or "") for name in _FILTERS}
        if isinstance(kept, dict)
        else {}
    )
    if card:
        view = {"card": card}

    def put(name: str, value: Any) -> None:
        view[name] = value or ""
        app.storage.user["performance_view"] = dict(view)
        listed.refresh()

    def bring(text: str) -> None:
        try:
            run_id = take_in(settings, text)
        except ValueError:
            ui.notify(
                t("This file is not the report of a load run"),
                type="negative",
                timeout=8000,
            )
            return
        ui.navigate.to(f"/load/{run_id}")

    @ui.refreshable
    def listed() -> None:
        rows = history(settings)
        if not rows:
            ui.label(
                t(
                    "No load run yet. Open an API card and press Run load, or use "
                    "sentinel load."
                )
            ).classes("text-sm s-muted")
            return
        with ui.row().classes("w-full items-center gap-3"):
            labels = {
                "card": t("Card"),
                "shape": t("Shape"),
                "environment": t("Environment"),
                "result": t("Result"),
            }
            for name, options in choices(rows).items():
                if view.get(name) not in options:
                    view[name] = ""  # its runs are gone
                ui.select(
                    options,
                    value=view[name],
                    label=labels[name],
                    on_change=lambda event, name=name: put(name, event.value),
                ).props("outlined dense options-dense").style(
                    f"width: {280 if name == 'card' else 170}px"
                )
        shown = filtered(rows, view)
        _trends(shown)
        ui.label(
            t_n(len(shown), "{count} load run", "{count} load runs")
            if len(shown) <= _ROWS_SHOWN
            else t(
                "The newest {shown} of {count} load runs",
                shown=_ROWS_SHOWN,
                count=len(shown),
            )
        ).classes("text-sm s-muted")
        marked = set(baselines(settings).items())
        if shown:
            with ui.card().classes("w-full p-4 gap-0"):
                for row in shown[:_ROWS_SHOWN]:
                    _row(row, (row["card_id"], row["run_id"]) in marked)

    with page_body():
        with ui.row().classes("w-full items-center"):
            page_title(t("Performance"))
            ui.space()
            import_button(
                bring,
                t("A load report saved as JSON, such as one from a CI job"),
                label=t("Import a report"),
                accept=".json",
                most=_REPORT_BYTES,
            )
        listed()


@ui.page("/load/{run_id}/against/{other}")
def page_load_compare(run_id: str, other: str) -> None:
    """Two load runs beside each other: the earlier one is what was before."""
    header("Performance")
    settings = get_settings()
    found = [saved_report(settings, run_id), saved_report(settings, other)]
    with page_body():
        with ui.link(target=f"/load/{run_id}").classes(
            "no-underline s-muted flex items-center gap-1"
        ):
            ui.icon("arrow_back", size="16px")
            ui.label(t("The report")).classes("text-sm")
        reports = [report for report in found if report is not None]
        if len(reports) < 2:
            page_title(t("This load run does not exist"))
            return
        before, after = sorted(reports, key=lambda report: str(report["started_at"]))
        page_title(after["name"])
        ui.label(
            t(
                "{after}, beside {before}",
                after=local_time(after["started_at"]),
                before=local_time(before["started_at"]),
            )
        ).classes("text-sm s-muted -mt-3")
        comparison_box(compare(after, before))
        seconds, charts = both_charts(before, after)
        for item in charts:
            chart_box(item.title, seconds, item.lines, item.unit)
