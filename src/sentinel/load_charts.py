"""The charts of a load report, drawn as SVG.

Drawn here and not by a library of the browser, so the web app and a report
kept as a file show the same picture. The colours are variables of the page
(``--viz-1`` and the others), so a chart follows its light and dark side.
"""

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from html import escape
from typing import Any

from sentinel.i18n import t
from sentinel.load_words import stage_name

WIDTH, HEIGHT = 860, 220
LEFT, RIGHT, TOP, BOTTOM = 52, 12, 14, 24
MOST_POINTS = 120  # a longer run has several seconds in one point
_TIME_STEPS = (1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 900, 1800, 3600, 7200, 14400)
_MOST_TIMES = 8  # labels under a chart


@dataclass(frozen=True)
class Line:
    """One line of a chart: its name, its colour and a value for each point."""

    name: str
    colour: str
    values: Sequence[float | None]
    dashed: bool = False


@dataclass(frozen=True)
class Mark:
    """A moment of the run to point out."""

    second: float
    name: str
    strong: bool = False


def clock(second: float) -> str:
    """A moment of a run: ``0:05``, ``12:30``, ``1:02:00``."""
    whole = int(second)
    hours, minutes, seconds = whole // 3600, whole // 60 % 60, whole % 60
    if hours:
        return f"{hours}:{minutes:02}:{seconds:02}"
    return f"{minutes}:{seconds:02}"


def condensed(
    timeline: list[dict[str, Any]], most: int = MOST_POINTS
) -> tuple[list[dict[str, Any]], int]:
    """A run in at most ``most`` points, and how many seconds are in each.

    Requests and failures become the mean of their seconds, so they stay a
    rate; users and times keep the highest, so no peak is smoothed away. A
    point with no answer has no times: that is a gap, not an instant answer.
    """
    span = max(1, math.ceil(len(timeline) / most))
    points = []
    for start in range(0, len(timeline), span):
        part = timeline[start : start + span]
        answered = [row for row in part if row["requests"]]
        point: dict[str, Any] = {
            "second": part[0]["second"],
            "users": max(row["users"] for row in part),
        }
        for name in ("requests", "failed"):
            point[name] = round(sum(row[name] for row in part) / len(part), 1)
        for name in ("p50", "p95", "p99"):
            point[name] = max((row[name] for row in answered), default=None)
        points.append(point)
    return points, span


def _ticks(highest: float) -> list[float]:
    """Round values from 0 to at least ``highest``."""
    if highest <= 0:
        return [0, 1]
    size = 10.0 ** math.floor(math.log10(highest))
    step = next(
        (part for part in (size / 5, size / 2, size, size * 2) if highest / part <= 5),
        size * 2,
    )
    count = math.ceil(highest / step - 1e-9)
    return [round(step * number, 6) for number in range(count + 1)]


def _path(values: Sequence[float | None], xs: list[float], top: float) -> str:
    """The way of a line, lifted where a point has no value."""
    parts, down = [], False
    for x, value in zip(xs, values):
        if value is None:
            down = False
            continue
        parts.append(f"{'L' if down else 'M'}{x:.1f} {_y(value, top):.1f}")
        if not down:
            parts.append("h0.01")  # a point alone is a dot, not nothing
        down = True
    return "".join(parts)


def _y(value: float, top: float) -> float:
    return HEIGHT - BOTTOM - value / top * (HEIGHT - TOP - BOTTOM)


def _said(value: float | None, unit: str) -> str:
    return "–" if value is None else f"{value:g}{unit}"


def line_chart(
    title: str,
    seconds: Sequence[float],
    lines: Sequence[Line],
    unit: str = "",
    marks: Sequence[Mark] = (),
    until: float = 0,
    said: Callable[[float], str] = clock,
    under: Callable[[float], str] | None = None,
) -> str:
    """A chart of some lines over the time of a run.

    ``until`` is where the time ends, for a run that is still going on. Every
    point says its values when it is pointed at. ``said`` names a place on the
    axis, for a chart over something else than the time of a run, and ``under``
    names it below the chart, where there is less room.
    """
    end = max(until, *seconds, 1) if seconds else max(until, 1)
    ticks = _ticks(max((v for line in lines for v in line.values if v), default=0))
    top = ticks[-1]
    wide = WIDTH - LEFT - RIGHT

    def x_of(second: float) -> float:
        return LEFT + min(second / end, 1) * wide

    xs = [x_of(second) for second in seconds]
    floor = HEIGHT - BOTTOM
    parts = [
        f'<svg class="viz-lines" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" '
        f'aria-label="{escape(title)}">'
    ]
    for tick in ticks:
        y = _y(tick, top)
        kind = "viz-line-grid" if tick else "viz-line-axis"
        parts.append(
            f'<line class="{kind}" x1="{LEFT}" x2="{WIDTH - RIGHT}" '
            f'y1="{y:.1f}" y2="{y:.1f}"/><text x="{LEFT - 6}" y="{y + 4:.1f}" '
            f'text-anchor="end">{tick:g}{unit}</text>'
        )
    step = next((s for s in _TIME_STEPS if end / s <= _MOST_TIMES), math.ceil(end / 8))
    for number in range(int(end // step) + 1):
        x = x_of(number * step)
        parts.append(
            f'<text x="{x:.1f}" y="{HEIGHT - 6}" text-anchor="middle">'
            f"{escape((under or said)(number * step))}</text>"
        )
    for mark in marks:
        x = x_of(mark.second)
        kind = "viz-line-break" if mark.strong else "viz-line-mark"
        parts.append(
            f'<line class="{kind}" x1="{x:.1f}" x2="{x:.1f}" y1="{TOP}" y2="{floor}"/>'
        )
        if mark.strong:
            side = "end" if x > WIDTH / 2 else "start"
            shift = -5 if side == "end" else 5
            parts.append(
                f'<text x="{x + shift:.1f}" y="{TOP + 8}" text-anchor="{side}">'
                f"{escape(mark.name)}</text>"
            )
    for line in lines:
        parts.append(
            f'<path class="viz-line{" viz-line-limit" if line.dashed else ""}" '
            f'style="stroke: {line.colour}" '
            f'd="{_path(line.values, xs, top)}"/>'
        )
    room = wide / max(len(xs), 1)
    named = sorted(marks, key=lambda mark: mark.second)
    for index, x in enumerate(xs):
        words = [said(seconds[index])]
        part = [mark.name for mark in named if mark.second <= seconds[index]]
        words[0] += f" · {part[-1]}" if part else ""
        words += [f"{line.name}: {_said(line.values[index], unit)}" for line in lines]
        dots = "".join(
            f'<circle r="4" cx="{x:.1f}" cy="{_y(value, top):.1f}" '
            f'style="fill: {line.colour}"/>'
            for line in lines
            if (value := line.values[index]) is not None
        )
        parts.append(
            f'<g class="viz-point"><rect x="{x - room / 2:.1f}" y="{TOP}" '
            f'width="{room:.1f}" height="{floor - TOP}"/>'
            f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{TOP}" y2="{floor}"/>{dots}'
            f"<title>{escape(chr(10).join(words))}</title></g>"
        )
    return "".join([*parts, "</svg>"])


@dataclass(frozen=True)
class Chart:
    """One of the charts of a report."""

    title: str
    lines: list[Line]
    unit: str = ""


@dataclass(frozen=True)
class ReportCharts:
    """The charts of a report, and what they share."""

    points: list[dict[str, Any]]
    seconds: list[float]
    marks: list[Mark]
    note: str  # what a point stands for, when it is more than a second
    charts: list[Chart]


def whole_seconds(report: dict[str, Any]) -> list[dict[str, Any]]:
    """The seconds of a run without the last one when it was cut short: its
    few requests would look like a drop."""
    rows: list[dict[str, Any]] = report["timeline"]
    whole = [row for row in rows if row["second"] + 0.8 < report["duration_s"]]
    return whole or rows[:1]


def _marks(report: dict[str, Any]) -> list[Mark]:
    marks = [
        Mark(stage["from_s"], stage_name(stage["name"])) for stage in report["stages"]
    ]
    broke = report.get("breakpoint")
    if broke:
        marks.append(Mark(broke["second"], t("it broke here"), strong=True))
    return marks


def report_charts(report: dict[str, Any]) -> ReportCharts:
    """The run over its time: how fast, how much, and by how many users. No
    charts for a run that ended before its first second."""
    points, span = condensed(whole_seconds(report))

    def line(name: str, colour: str, key: str) -> Line:
        return Line(name, f"var(--{colour})", [point[key] for point in points])

    note = t(
        "A point is {count} seconds: the highest time and number of users in "
        "them, and the mean rate.",
        count=span,
    )
    charts = [
        # In the order they are drawn: the one that thresholds are about is on
        # top of the slower one, which is often the same.
        Chart(
            t("Response time"),
            [
                line(t("99% faster than"), "viz-3", "p99"),
                line(t("95% faster than"), "viz-2", "p95"),
                line(t("Half faster than"), "viz-1", "p50"),
            ],
            " ms",
        ),
        Chart(
            t("Requests and failures"),
            [
                line(t("Requests a second"), "viz-1", "requests"),
                line(t("Failed a second"), "viz-failed", "failed"),
            ],
        ),
        Chart(t("Virtual users"), [line(t("Virtual users"), "viz-1", "users")]),
    ]
    return ReportCharts(
        points,
        [point["second"] for point in points],
        _marks(report),
        note if span > 1 else "",
        charts if points else [],
    )


def trend_charts(runs: list[dict[str, Any]]) -> list[Chart]:
    """A card's runs over time, oldest first, each figure with its threshold."""

    def figure(title: str, name: str, limit: str, colour: str, unit: str) -> Chart:
        lines = [Line(title, f"var(--{colour})", [run[name] for run in runs])]
        limits = [run["limits"].get(limit) for run in runs]
        if any(value is not None for value in limits):
            lines.append(Line(t("Threshold"), "var(--viz-failed)", limits, dashed=True))
        return Chart(title, lines, unit)

    return [
        figure(t("95% faster than"), "p95", "p95", "viz-2", " ms"),
        figure(t("Failed requests"), "error_rate", "errors", "viz-1", "%"),
        figure(t("Requests a second"), "rps", "rps", "viz-1", ""),
    ]


def both_charts(
    before: dict[str, Any], after: dict[str, Any]
) -> tuple[list[float], list[Chart]]:
    """Two runs over their time, drawn over each other from their first second."""
    runs = [whole_seconds(run) for run in (before, after)]
    length = max((row["second"] for rows in runs for row in rows), default=-1) + 1
    span = max(1, math.ceil(length / MOST_POINTS))
    starts = range(0, length, span)
    parts: list[dict[int, list[dict[str, Any]]]] = [{}, {}]
    for part, rows in zip(parts, runs, strict=True):
        for row in rows:
            part.setdefault(row["second"] // span, []).append(row)

    def values(part: dict[int, list[dict[str, Any]]], name: str) -> list[float | None]:
        found: list[float | None] = []
        for number in range(len(starts)):
            some = part.get(number, [])
            if name == "requests":
                rate = sum(row[name] for row in some) / max(len(some), 1)
                found.append(round(rate, 1) if some else None)
            else:
                times = (row[name] for row in some if row["requests"])
                found.append(max(times, default=None))
        return found

    return [float(start) for start in starts], [
        Chart(
            title,
            [
                Line(t("Before"), "var(--viz-1)", values(parts[0], name)),
                Line(t("Now"), "var(--viz-2)", values(parts[1], name)),
            ],
            unit,
        )
        for title, name, unit in (
            (t("95% faster than"), "p95", " ms"),
            (t("Requests a second"), "requests", ""),
        )
        if length
    ]


# Read by the web app and written into a report kept as a file.
CHART_CSS = """
:root { --viz-1: #257de0; --viz-2: #f47230; --viz-3: #00b894; }
.body--dark { --viz-1: #338ced; --viz-2: #e76624; --viz-3: #00a888; }
.viz-lines { width: 100%; height: auto; display: block; direction: ltr; }
.viz-lines text {
    font-size: 11px; fill: var(--s-muted); font-variant-numeric: tabular-nums;
}
.viz-line { fill: none; stroke-width: 2; stroke-linejoin: round; stroke-linecap: round; }
.viz-line-limit { stroke-width: 1.5; stroke-dasharray: 6 5; }
.viz-line-grid { stroke: var(--viz-grid); }
.viz-line-axis { stroke: var(--viz-axis); }
.viz-line-mark { stroke: var(--viz-axis); stroke-dasharray: 3 4; }
.viz-line-break { stroke: var(--viz-failed); stroke-width: 1.5; }
.viz-point rect { fill: transparent; }
.viz-point line { stroke: var(--viz-axis); }
.viz-point circle { stroke: var(--s-surface); stroke-width: 2; }
.viz-point line, .viz-point circle { opacity: 0; pointer-events: none; }
.viz-point:hover line, .viz-point:hover circle { opacity: 1; }
"""
