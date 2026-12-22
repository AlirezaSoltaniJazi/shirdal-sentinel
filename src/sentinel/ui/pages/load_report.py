"""The report of one load run."""

from typing import Any

from nicegui import ui

from sentinel.i18n import t
from sentinel.load_charts import Line, Mark, clock, condensed
from sentinel.load_testing import ms_text, saved_report
from sentinel.ui.components.charts import stat_tile
from sentinel.ui.components.load_section import chart
from sentinel.ui.components.load_words import (
    ended,
    limit_name,
    measured,
    shape_name,
    span_text,
    stage_name,
    users_text,
)
from sentinel.ui.components.pills import status_pill
from sentinel.ui.formatting import local_time
from sentinel.ui.layout import header, page_body, page_title
from sentinel.ui.services import get_settings

_TIMES = ("p50", "p90", "p95", "p99", "max")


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
    parts = [
        local_time(report["started_at"]),
        shape_name(report["shape"]),
        t("up to {users}", users=users_text(report["peak_users"])),
        span_text(report["duration_s"]),
        ended(report["ended"]),
    ]
    if report.get("environment"):
        parts.append(t("environment {name}", name=report["environment"]))
    ui.label(" · ".join(parts)).classes("text-sm s-muted -mt-3")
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


def _marks(report: dict[str, Any]) -> list[Mark]:
    marks = [
        Mark(stage["from_s"], stage_name(stage["name"])) for stage in report["stages"]
    ]
    broke = report.get("breakpoint")
    if broke:
        marks.append(Mark(broke["second"], t("it broke here"), strong=True))
    return marks


def whole_seconds(report: dict[str, Any]) -> list[dict[str, Any]]:
    """The seconds of a run without the last one when it was cut short: its
    few requests would look like a drop."""
    rows: list[dict[str, Any]] = report["timeline"]
    whole = [row for row in rows if row["second"] + 0.8 < report["duration_s"]]
    return whole or rows[:1]


def _charts(report: dict[str, Any]) -> None:
    """The run over its time: how fast, how much, and by how many users."""
    points, span = condensed(whole_seconds(report))
    if not points:
        return
    seconds = [point["second"] for point in points]
    marks = _marks(report)

    def values(name: str) -> list[Any]:
        return [point[name] for point in points]

    note = (
        t(
            "A point is {count} seconds: the highest time and number of users in "
            "them, and the mean rate.",
            count=span,
        )
        if span > 1
        else ""
    )
    # In the order they are drawn: the one that thresholds are about is on top
    # of the slower one, which is often the same.
    times = [
        Line(t("99% faster than"), "var(--viz-3)", values("p99")),
        Line(t("95% faster than"), "var(--viz-2)", values("p95")),
        Line(t("Half faster than"), "var(--viz-1)", values("p50")),
    ]
    rates = [
        Line(t("Requests a second"), "var(--viz-1)", values("requests")),
        Line(t("Failed a second"), "var(--viz-failed)", values("failed")),
    ]
    users = [Line(t("Virtual users"), "var(--viz-1)", values("users"))]
    whole = report["duration_s"]
    for title, lines, unit in (
        (t("Response time"), times, " ms"),
        (t("Requests and failures"), rates, ""),
        (t("Virtual users"), users, ""),
    ):
        with _box(title, note):
            if len(lines) > 1:
                _legend(lines)
            chart(title, seconds, lines, unit, marks=marks, until=whole)
    with (
        ui.expansion(t("The charts as a table"), icon="table_rows")
        .classes("w-full")
        .props("dense")
    ):
        _table(
            [t("Time"), t("Virtual users")] + [line.name for line in (*rates, *times)],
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
                for point in points
            ],
        )


def _figures(numbers: dict[str, Any]) -> list[str]:
    return [
        f"{numbers['requests']:,}",
        f"{numbers['error_rate']:g}%",
        f"{numbers['rps']:g}",
        *(ms_text(numbers["latency"][name]) for name in _TIMES),
    ]


def _tables(report: dict[str, Any]) -> None:
    columns = [
        t("Requests"),
        t("Failed"),
        t("a second"),
        "p50",
        "p90",
        "p95",
        "p99",
        t("Slowest"),
    ]
    with _box(
        t("Each request"),
        t("p95 is the time that 95% of the requests stayed under."),
    ):
        _table(
            [t("Request"), *columns],
            [[item["line"], *_figures(item)] for item in report["by_request"]],
        )
    if len(report["stages"]) > 1:
        with _box(t("Each part of the run")):
            _table(
                [t("Part"), t("Time"), *columns],
                [
                    [
                        stage_name(stage["name"]),
                        f"{clock(stage['from_s'])}–{clock(stage['to_s'])}",
                        *_figures(stage),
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
