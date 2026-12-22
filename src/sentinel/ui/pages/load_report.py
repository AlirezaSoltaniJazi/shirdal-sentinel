"""The report of one load run."""

from typing import Any

from nicegui import ui

from sentinel.i18n import t
from sentinel.load_charts import Line, clock, report_charts
from sentinel.load_exports import FORMATS, file_name
from sentinel.load_testing import ms_text, saved_report
from sentinel.ui.components.charts import stat_tile
from sentinel.ui.components.load_section import chart
from sentinel.load_words import (
    facts,
    figure_cells,
    figure_names,
    limit_name,
    measured,
    span_text,
    stage_name,
    users_text,
)
from sentinel.ui.components.pills import status_pill
from sentinel.ui.formatting import local_time
from sentinel.ui.layout import header, page_body, page_title
from sentinel.ui.services import get_settings


def _box(title: str, note: str = "") -> Any:
    """A card of the page with its name on top."""
    card = ui.card().classes("w-full p-4 gap-2")
    with card:
        with ui.column().classes("gap-0"):
            ui.label(title).classes("font-semibold")
            if note:
                ui.label(note).classes("text-xs s-muted")
    return card


def _table(columns: list[str], rows: list[list[str]]) -> None:
    """Figures in rows: the first column is words, the others numbers."""
    ui.table(
        columns=[
            {
                "name": str(index),
                "label": label,
                "field": str(index),
                "align": "left" if index == 0 else "right",
            }
            for index, label in enumerate(columns)
        ],
        rows=[
            {"id": number} | {str(index): cell for index, cell in enumerate(row)}
            for number, row in enumerate(rows)
        ],
        row_key="id",
    ).props("flat dense wrap-cells").classes("w-full viz-num")


def _legend(lines: list[Line]) -> None:
    with ui.row().classes("items-center gap-4"):
        for line in lines:
            with ui.row().classes("items-center gap-2"):
                ui.element("span").classes("viz-key").style(
                    f"background: {line.colour}"
                )
                ui.label(line.name).classes("text-xs s-muted")


def _head(report: dict[str, Any]) -> None:
    with ui.row().classes("w-full items-center gap-3"):
        page_title(report["name"])
        status_pill("passed" if report["passed"] else "failed")
        ui.space()
        _save_as(report)
    ui.label(facts(report, local_time(report["started_at"]))).classes(
        "text-sm s-muted -mt-3"
    )
    for warning in report.get("warnings", []):
        with ui.row().classes("items-start gap-2 no-wrap text-warning"):
            ui.icon("warning", size="18px")
            ui.label(warning).classes("text-sm s-wrap")
    broke = report.get("breakpoint")
    if broke:
        with ui.card().classes("w-full p-4 gap-1"):
            ui.label(
                t("It broke at {users}", users=users_text(broke["users"]))
            ).classes("text-lg font-semibold")
            ui.label(
                t(
                    "{limit} {wanted} was {actual} after {time}, at {rate} requests "
                    "a second.",
                    limit=limit_name(broke | {"name": broke["threshold"]}),
                    wanted=measured(broke["limit"], broke["unit"]),
                    actual=measured(broke["actual"], broke["unit"]),
                    time=span_text(broke["second"]),
                    rate=f"{broke['rps']:g}",
                )
            ).classes("text-sm s-muted")
    elif report["shape"] == "breakpoint" and report["ended"] == "finished":
        ui.label(
            t("Nothing broke up to {users}.", users=users_text(report["peak_users"]))
        ).classes("text-sm font-medium")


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
    with _box(t("Thresholds")):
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
        with _box(item.title, made.note):
            if len(item.lines) > 1:
                _legend(item.lines)
            chart(
                item.title,
                made.seconds,
                item.lines,
                item.unit,
                marks=made.marks,
                until=report["duration_s"],
            )
    with (
        ui.expansion(t("The charts as a table"), icon="table_rows")
        .classes("w-full")
        .props("dense")
    ):
        times, rates, _ = made.charts
        _table(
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
    with _box(
        t("Each request"),
        t("p95 is the time that 95% of the requests stayed under."),
    ):
        _table(
            [t("Request"), *columns],
            [[item["line"], *figure_cells(item)] for item in report["by_request"]],
        )
    if len(report["stages"]) > 1:
        with _box(t("Each part of the run")):
            _table(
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
    with _box(t("What went wrong")):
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
    header("Runs")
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
        _charts(report)
        _tables(report)
        _errors(report)
