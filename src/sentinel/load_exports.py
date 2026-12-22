"""The report of a load run as a file for others: HTML to read, JSON and CSV
to work with, and JUnit XML for a CI server that shows test results."""

import csv
import io
import json
import re
from collections.abc import Callable, Iterable
from html import escape
from pathlib import Path
from typing import Any
from xml.sax.saxutils import quoteattr

from sentinel.i18n import current, t
from sentinel.load_charts import CHART_CSS, clock, line_chart, report_charts
from sentinel.load_testing import ms_text
from sentinel.load_words import (
    break_text,
    change_name,
    change_text,
    change_verdict,
    ended,
    facts,
    figure_cells,
    figure_names,
    limit_name,
    measured,
    shape_name,
    stage_name,
    unlike_note,
    users_text,
)

# What XML 1.0 has no way to write, not even as a number.
_NOT_XML = re.compile(r"[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")


def as_json(report: dict[str, Any]) -> str:
    """The whole report, as it is kept."""
    return json.dumps(report, indent=2, ensure_ascii=False) + "\n"


# ── CSV ───────────────────────────────────────────────────────────────────


def _csv(rows: Iterable[Iterable[Any]]) -> str:
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerows(rows)
    return out.getvalue()


def requests_csv(report: dict[str, Any]) -> str:
    """The figures of each request, and of all of them in the last row."""
    head = ["request", "requests", "failed", "error_rate_percent", "rps"]
    names = ["min", "avg", "p50", "p90", "p95", "p99", "max"]
    rows = [*report["by_request"], {"line": "all", **report}]
    return _csv(
        [
            [*head, *(f"{name}_ms" for name in names)],
            *(
                [
                    row["line"],
                    row["requests"],
                    row["failed"],
                    row["error_rate"],
                    row["rps"],
                    *(row["latency"][name] for name in names),
                ]
                for row in rows
            ),
        ]
    )


def timeline_csv(report: dict[str, Any]) -> str:
    """The run second by second. A second without an answer has no times."""
    names = ["second", "users", "requests", "failed"]
    times = ["p50", "p95", "p99"]
    return _csv(
        [
            [*names, *(f"{name}_ms" for name in times)],
            *(
                [
                    *(row[name] for name in names),
                    *(row[name] if row["requests"] else "" for name in times),
                ]
                for row in report["timeline"]
            ),
        ]
    )


# ── JUnit ─────────────────────────────────────────────────────────────────


def _attribute(text: Any) -> str:
    return quoteattr(_NOT_XML.sub("", str(text)))


def as_junit(report: dict[str, Any]) -> str:
    """One test for the run and one for each threshold.

    The test of the run fails for what no threshold says: a smoke run with an
    error, a server that broke, or no answer at all.
    """
    suite = f"load.{report['card_id']}"
    broken = [item for item in report["thresholds"] if not item["passed"]]
    tests: list[tuple[str, str]] = []
    said = ""
    worse = (report.get("comparison") or {}).get("worse")
    if not report["passed"] and not broken and not worse:
        errors = "; ".join(f"{e['count']} x {e['kind']}" for e in report["errors"][:5])
        said = errors or "; ".join(report["warnings"]) or ended(report["ended"])
    run = f"{shape_name(report['shape'])}, {users_text(report['peak_users'])}"
    tests.append((run, said))
    for item in report["thresholds"]:
        limit, actual = (
            measured(item[side], item["unit"]) for side in ("limit", "actual")
        )
        # What a breakpoint run broke at fails it only when it has to.
        held = item["passed"] or report["passed"]
        name = f"{limit_name(item)} {limit}"
        tests.append((name, "" if held else t("was {value}", value=actual)))
    for item in (report.get("comparison") or {}).get("changes", []):
        if item["decides"]:
            worse = item["verdict"] == "worse"
            name = t("Not worse than before: {what}", what=change_name(item))
            tests.append((name, change_text(item) if worse else ""))
    failures = sum(1 for _, problem in tests if problem)
    counts = (
        f'tests="{len(tests)}" failures="{failures}" errors="0" skipped="0" '
        f'time="{report["duration_s"]}"'
    )
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f"<testsuites {counts}>",
        f"  <testsuite name={_attribute(report['name'])} {counts} "
        f"timestamp={_attribute(report['started_at'])}>",
    ]
    for number, (name, problem) in enumerate(tests):
        took = report["duration_s"] if number == 0 else 0
        start = (
            f"    <testcase classname={_attribute(suite)} name={_attribute(name)} "
            f'time="{took}"'
        )
        if problem:
            lines += [
                f"{start}>",
                f"      <failure message={_attribute(problem)}/>",
                "    </testcase>",
            ]
        else:
            lines.append(f"{start}/>")
    return "\n".join([*lines, "  </testsuite>", "</testsuites>", ""])


# ── HTML ──────────────────────────────────────────────────────────────────

_LIGHT = """--s-page: #f7f6f2; --s-surface: #ffffff; --s-text: #1c1b18;
  --s-muted: #5f5b52; --s-border: #e4e0d5; --good: #17653a; --bad: #b3261e;
  --viz-grid: #e9ebf1; --viz-axis: #c5c9d6; --viz-failed: #d03b3b;"""
_DARK = """--s-page: #11131c; --s-surface: #181a27; --s-text: #e8e9f0;
  --s-muted: #a5a9ba; --s-border: #2b2e40; --good: #6fd39a; --bad: #ff9a92;
  --viz-grid: #262939; --viz-axis: #3a3e52; --viz-failed: #e05a5a;
  --viz-1: #338ced; --viz-2: #e76624; --viz-3: #00a888;"""
_CSS = f"""
{CHART_CSS}
:root {{ color-scheme: light dark; {_LIGHT} }}
@media screen and (prefers-color-scheme: dark) {{ :root {{ {_DARK} }} }}
body {{ margin: 0; background: var(--s-page); color: var(--s-text);
  font: 15px/1.5 system-ui, -apple-system, 'Segoe UI', sans-serif; }}
main {{ max-width: 980px; margin: 0 auto; padding: 28px 20px; }}
h1 {{ font-size: 24px; margin: 0; }} h2 {{ font-size: 16px; margin: 0 0 8px; }}
section, .tile {{ background: var(--s-surface); border: 1px solid var(--s-border);
  border-radius: 12px; padding: 16px; margin-top: 16px; break-inside: avoid; }}
.tiles {{ display: grid; gap: 12px; margin-top: 16px;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); }}
.tile {{ margin: 0; }} .tile b {{ display: block; font-size: 26px; font-weight: 600; }}
.muted {{ color: var(--s-muted); font-size: 13px; }}
.good {{ color: var(--good); font-weight: 600; }}
.bad {{ color: var(--bad); font-weight: 600; }}
.scroll {{ overflow-x: auto; }}
table {{ border-collapse: collapse; width: 100%; font-size: 13.5px;
  font-variant-numeric: tabular-nums; }}
th, td {{ padding: 6px 10px; border-top: 1px solid var(--s-border); text-align: end; }}
th {{ border-top: 0; color: var(--s-muted); font-weight: 600; }}
th:first-child, td:first-child {{ text-align: start; overflow-wrap: anywhere; }}
.key {{ display: inline-block; width: 12px; height: 3px; border-radius: 2px;
  margin-inline: 0 6px; vertical-align: middle; }}
.keys span + span.name {{ margin-inline-end: 16px; }}
"""


def _table(head: list[str], rows: list[list[str]]) -> str:
    """A table. Its cells are HTML already."""
    top = "".join(f'<th scope="col">{escape(cell)}</th>' for cell in head)
    body = "".join(
        f"<tr>{''.join(f'<td>{cell}</td>' for cell in row)}</tr>" for row in rows
    )
    return (
        f'<div class="scroll" tabindex="0"><table><thead><tr>{top}</tr></thead>'
        f"<tbody>{body}</tbody></table></div>"
    )


def _section(title: str, body: str, note: str = "") -> str:
    said = f'<p class="muted">{escape(note)}</p>' if note else ""
    return f"<section><h2>{escape(title)}</h2>{said}{body}</section>"


def _verdict(passed: bool) -> str:
    mark, words, tone = (
        ("✓", t("Passed"), "good") if passed else ("✕", t("Failed"), "bad")
    )
    return f'<span class="{tone}">{mark} {escape(words)}</span>'


def _compared(comparison: dict[str, Any]) -> str:
    tones = {"worse": "bad", "better": "good", "same": "muted"}
    rows = [
        [
            escape(change_name(item)),
            escape(measured(item["before"], item["unit"])),
            escape(measured(item["after"], item["unit"])),
            f'<span class="{tones[item["verdict"]]}">'
            f"{escape(change_verdict(item))}</span>",
        ]
        for item in comparison["changes"]
    ]
    head = [t("Figure"), t("Before"), t("Now"), t("Change")]
    when = comparison["started_at"].replace("T", " ")
    title = t("Compared with the run of {when}", when=when)
    return _section(title, _table(head, rows), unlike_note(comparison))


def as_html(report: dict[str, Any]) -> str:
    """The report as one page that needs nothing else: no network, no script."""
    language = current()
    times = report["latency"]
    when = report["started_at"].replace("T", " ")
    tiles = (
        (t("95% faster than"), ms_text(times["p95"]), ""),
        (t("Half faster than"), ms_text(times["p50"]), ""),
        (
            t("Requests a second"),
            f"{report['rps']:g}",
            t("{count} in all", count=f"{report['requests']:,}"),
        ),
        (
            t("Failed requests"),
            f"{report['error_rate']:g}%",
            t("{count} in all", count=f"{report['failed']:,}"),
        ),
    )
    parts = [
        f"<header><h1>{escape(report['name'])}</h1>"
        f"<p>{_verdict(report['passed'])} "
        f'<span class="muted">{escape(facts(report, when))}</span></p></header>',
        *(f"<p>⚠ {escape(warning)}</p>" for warning in report["warnings"]),
        '<div class="tiles">',
        *(
            f'<div class="tile"><span class="muted">{escape(label)}</span>'
            f'<b>{escape(value)}</b><span class="muted">{escape(note)}</span></div>'
            for label, value, note in tiles
        ),
        "</div>",
    ]
    title, text = break_text(report)
    if title:
        parts.append(_section(title, f"<p>{escape(text)}</p>" if text else ""))
    if report["thresholds"]:
        rows = [
            [
                escape(f"{limit_name(item)} {measured(item['limit'], item['unit'])}"),
                escape(measured(item["actual"], item["unit"])),
                _verdict(item["passed"]),
            ]
            for item in report["thresholds"]
        ]
        head = [t("Threshold"), t("Measured"), t("Result")]
        parts.append(_section(t("Thresholds"), _table(head, rows)))
    if report.get("comparison"):
        parts.append(_compared(report["comparison"]))
    charts = report_charts(report)
    for chart in charts.charts:
        keys = "".join(
            f'<span class="key" style="background: {line.colour}"></span>'
            f'<span class="name muted">{escape(line.name)}</span>'
            for line in chart.lines
            if len(chart.lines) > 1
        )
        drawn = line_chart(
            chart.title,
            charts.seconds,
            chart.lines,
            chart.unit,
            charts.marks,
            report["duration_s"],
        )
        legend = f'<div class="keys">{keys}</div>' if keys else ""
        parts.append(_section(chart.title, legend + drawn, charts.note))
    columns = figure_names()
    rows = [
        [escape(item["line"]), *figure_cells(item)] for item in report["by_request"]
    ]
    note = t("p95 is the time that 95% of the requests stayed under.")
    parts.append(
        _section(t("Each request"), _table([t("Request"), *columns], rows), note)
    )
    if len(report["stages"]) > 1:
        rows = [
            [
                escape(stage_name(stage["name"])),
                f"{clock(stage['from_s'])}–{clock(stage['to_s'])}",
                *figure_cells(stage),
            ]
            for stage in report["stages"]
            if stage["from_s"] < report["duration_s"]
        ]
        head = [t("Part"), t("Time"), *columns]
        parts.append(_section(t("Each part of the run"), _table(head, rows)))
    if report["errors"]:
        rows = [
            [
                f"{escape(error['kind'])}<br>"
                f'<span class="muted">{escape(error["example"])}</span>',
                escape(error["line"]),
                f"{error['count']:,}",
                clock(error["first_second"]),
            ]
            for error in report["errors"]
        ]
        head = [t("Problem"), t("Request"), t("How often"), t("First at")]
        parts.append(_section(t("What went wrong"), _table(head, rows)))
    made = f"Sentinel {report['sentinel_version']}"
    return (
        f'<!DOCTYPE html>\n<html lang="{language.code}" dir="{language.direction}">'
        '<head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{escape(report['name'])}</title><style>{_CSS}</style></head>"
        f"<body><main>{''.join(parts)}"
        f'<p class="muted">{escape(made)}</p></main></body></html>\n'
    )


# ── files ─────────────────────────────────────────────────────────────────

# Each format: the endings of its files, and what is in them.
FORMATS: dict[str, dict[str, Callable[[dict[str, Any]], str]]] = {
    "html": {".html": as_html},
    "json": {".json": as_json},
    "csv": {"-requests.csv": requests_csv, "-timeline.csv": timeline_csv},
    "junit": {".junit.xml": as_junit},
}


def formats_of(text: str) -> list[str]:
    """The formats named in ``html,junit``.

    Raises:
        ValueError: For a format there is none of.
    """
    names = [name.strip().lower() for name in text.split(",") if name.strip()]
    for name in names:
        if name not in FORMATS:
            raise ValueError(
                f"'{name}' is no format of a report: use {', '.join(FORMATS)}"
            )
    return list(dict.fromkeys(names))


def file_name(report: dict[str, Any]) -> str:
    """What the files of a report are called, before their endings."""
    return re.sub(r"[^\w.-]+", "-", str(report["card_id"])).strip(".-") or "load"


def export(report: dict[str, Any], formats: list[str], folder: Path) -> list[Path]:
    """Write a report in some formats into a folder; returns the files."""
    folder.mkdir(parents=True, exist_ok=True)
    written = []
    for name in formats:
        for ending, made in FORMATS[name].items():
            path = folder / f"{file_name(report)}{ending}"
            # A server can answer with half a character, which UTF-8 cannot hold.
            path.write_text(
                made(report),
                encoding="utf-8",
                errors="backslashreplace",
                newline="\n",
            )
            written.append(path)
    return written
