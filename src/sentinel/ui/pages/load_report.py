"""The report of one load run."""

from typing import Any

from nicegui import ui

from sentinel.i18n import t
from sentinel.load_charts import clock, report_charts
from sentinel.load_exports import FORMATS, file_name
from sentinel.load_history import baselines, history, set_baseline
from sentinel.load_testing import ms_text, saved_report
from sentinel.ui.components.charts import stat_tile
from sentinel.ui.components.load_parts import box, chart_box, comparison_box, table
from sentinel.load_words import (
    break_text,
    facts,
    figure_cells,
    figure_names,
    limit_name,
    measured,
    stage_name,
)
from sentinel.ui.components.pills import status_pill
from sentinel.ui.formatting import local_time
from sentinel.ui.layout import header, page_body, page_title
from sentinel.ui.services import get_settings

_RUNS_OFFERED = 12


def _head(report: dict[str, Any]) -> None:
    with ui.row().classes("w-full items-center gap-3"):
        page_title(report["name"])
        status_pill("passed" if report["passed"] else "failed")
        ui.space()
        _baseline(report)
        _compare_with(report)
        _save_as(report)
    ui.label(facts(report, local_time(report["started_at"]))).classes(
        "text-sm s-muted -mt-3"
    )
    for warning in report.get("warnings", []):
        with ui.row().classes("items-start gap-2 no-wrap text-warning"):
            ui.icon("warning", size="18px")
            ui.label(warning).classes("text-sm s-wrap")
    title, text = break_text(report)
    if text:
        with ui.card().classes("w-full p-4 gap-1"):
            ui.label(title).classes("text-lg font-semibold")
            ui.label(text).classes("text-sm s-muted")
    elif title:
        ui.label(title).classes("text-sm font-medium")


def _tiles(report: dict[str, Any]) -> None:
    times = report["latency"]
    with ui.row().classes("w-full gap-3"):
        stat_tile(t("95% faster than"), ms_text(times["p95"]))
        stat_tile(t("Half faster than"), ms_text(times["p50"]))
        stat_tile(
            t("Requests a second"),
            f"{report['rps']:g}",
            t("{count} in all", count=f"{report['requests']:,}"),
        )
        stat_tile(
            t("Failed requests"),
            f"{report['error_rate']:g}%",
            t("{count} in all", count=f"{report['failed']:,}"),
        )


def _thresholds(report: dict[str, Any]) -> None:
    if not report["thresholds"]:
        return
    with box(t("Thresholds")):
        for verdict in report["thresholds"]:
            with ui.row().classes("w-full items-center gap-3 no-wrap py-2 viz-row"):
                status_pill("passed" if verdict["passed"] else "failed")
                wanted = measured(verdict["limit"], verdict["unit"])
                ui.label(f"{limit_name(verdict)} {wanted}").classes(
                    "text-sm grow s-wrap"
                )
                ui.label(
                    t("was {value}", value=measured(verdict["actual"], verdict["unit"]))
                ).classes("text-sm font-medium viz-num shrink-0")


def _charts(report: dict[str, Any]) -> None:
    """The run over its time, as pictures and as a table."""
    made = report_charts(report)
    if not made.charts:
        return
    for item in made.charts:
        chart_box(
            item.title,
            made.seconds,
            item.lines,
            item.unit,
            made.note,
            marks=made.marks,
            until=report["duration_s"],
        )
    with (
        ui.expansion(t("The charts as a table"), icon="table_rows")
        .classes("w-full")
        .props("dense")
    ):
        times, rates, _ = made.charts
        table(
            [t("Time"), t("Virtual users")]
            + [line.name for line in (*rates.lines, *times.lines)],
            [
                [
                    clock(point["second"]),
                    str(point["users"]),
                    f"{point['requests']:g}",
                    f"{point['failed']:g}",
                    *(
                        "–" if point[name] is None else ms_text(point[name])
                        for name in ("p99", "p95", "p50")
                    ),
                ]
                for point in made.points
            ],
        )


@ui.refreshable
def _baseline(report: dict[str, Any]) -> None:
    """Whether the card's later runs are measured against this one."""
    settings = get_settings()
    card_id, run_id = report["card_id"], report["run_id"]
    chosen = baselines(settings).get(card_id) == run_id

    def turn() -> None:
        set_baseline(settings, card_id, "" if chosen else run_id)
        _baseline.refresh()

    ui.button(
        t("Baseline") if chosen else t("Make it the baseline"),
        icon="flag" if chosen else "outlined_flag",
        on_click=turn,
    ).props(f'flat dense no-caps aria-pressed="{str(chosen).lower()}"').tooltip(
        t("sentinel load --compare baseline fails a run that is worse than this one")
    )


def _compare_with(report: dict[str, Any]) -> None:
    """The card's other runs, to set one beside this one."""
    settings = get_settings()
    others = [
        row
        for row in history(settings, report["card_id"])
        if row["run_id"] != report["run_id"]
    ]
    if not others:
        return
    marked = baselines(settings).get(report["card_id"])
    # The baseline first, however old it is.
    others.sort(key=lambda row: row["run_id"] != marked)
    with ui.dropdown_button(t("Compare with"), icon="compare_arrows") as button:
        for row in others[:_RUNS_OFFERED]:
            name = f"{local_time(row['started_at'])} · {ms_text(row['p95'])}"
            if row["run_id"] == marked:
                name = f"{t('Baseline')} · {name}"
            target = f"/load/{report['run_id']}/against/{row['run_id']}"
            ui.item(name, on_click=lambda target=target: ui.navigate.to(target))
    button.props("flat dense no-caps")


def _save_as(report: dict[str, Any]) -> None:
    """The report as a file, in each format there is."""

    def save(kind: str) -> None:
        for ending, made in FORMATS[kind].items():
            ui.download.content(made(report), f"{file_name(report)}{ending}")

    with ui.dropdown_button(t("Save as"), icon="download", auto_close=True) as button:
        for kind, label in (
            ("html", t("HTML: one page to share or print")),
            ("json", t("JSON: all of it")),
            ("csv", t("CSV: the requests and the seconds")),
            ("junit", t("JUnit XML: for a CI server")),
        ):
            ui.item(label, on_click=lambda kind=kind: save(kind))
    button.props("flat dense no-caps")


def _tables(report: dict[str, Any]) -> None:
    columns = figure_names()
    with box(
        t("Each request"),
        t("p95 is the time that 95% of the requests stayed under."),
    ):
        table(
            [t("Request"), *columns],
            [[item["line"], *figure_cells(item)] for item in report["by_request"]],
        )
    if len(report["stages"]) > 1:
        with box(t("Each part of the run")):
            table(
                [t("Part"), t("Time"), *columns],
                [
                    [
                        stage_name(stage["name"]),
                        f"{clock(stage['from_s'])}–{clock(stage['to_s'])}",
                        *figure_cells(stage),
                    ]
                    for stage in report["stages"]
                    if stage["from_s"] < report["duration_s"]
                ],
            )


def _errors(report: dict[str, Any]) -> None:
    if not report["errors"]:
        return
    with box(t("What went wrong")):
        for error in report["errors"]:
            with ui.column().classes("w-full gap-0 py-2 viz-row"):
                with ui.row().classes("w-full items-center gap-3 no-wrap"):
                    ui.label(f"{error['count']:,} ×").classes(
                        "text-sm font-semibold viz-num shrink-0"
                    )
                    ui.label(error["kind"]).classes("text-sm grow s-wrap")
                    ui.label(
                        t("first at {time}", time=clock(error["first_second"]))
                    ).classes("text-xs s-muted shrink-0")
                ui.label(error["line"]).classes("s-mono s-muted s-wrap")
                if error["example"]:
                    ui.label(error["example"]).classes("text-xs s-muted s-wrap")


@ui.page("/load/{run_id}")
def page_load_report(run_id: str) -> None:
    """What one load run found."""
    header("Performance")
    report = saved_report(get_settings(), run_id)
    with page_body():
        back = f"/card/{report['card_id']}" if report else "/"
        with ui.link(target=back).classes(
            "no-underline s-muted flex items-center gap-1"
        ):
            ui.icon("arrow_back", size="16px")
            ui.label(t("The card") if report else t("All cards")).classes("text-sm")
        if report is None:
            page_title(t("This load run does not exist"))
            return
        _head(report)
        _tiles(report)
        _thresholds(report)
        if report.get("comparison"):
            comparison_box(report["comparison"])
        _charts(report)
        _tables(report)
        _errors(report)
