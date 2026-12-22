"""Load runs as the command line and the web app start them: the card's load
settings with any change asked for, its secrets for the environment chosen,
the guard against loading production by mistake, and the report kept on disk.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from sentinel.config import Settings
from sentinel.engine.load import LoadOptions, LoadRun, LoadSink
from sentinel.load_profile import LoadProfile
from sentinel.models import Card
from sentinel.platforms import Platform
from sentinel.runs import new_run_id, run_folder
from sentinel.secrets import missing_message, read_source, resolve, split
from sentinel.variables import open_store

# Environment names a load run refuses unless told it may: a load test there
# slows the service for its real users.
PRODUCTION_NAMES = frozenset({"production", "prod", "live"})
REPORT_SUFFIX = ".load.json"
_PARTS = frozenset(
    "run_id card_id name shape started_at duration_s ended passed peak_users "
    "requests failed error_rate rps latency by_request errors timeline stages "
    "thresholds warnings sentinel_version".split()
)


def is_production(environment: str) -> bool:
    """True for an environment whose name says it serves real users."""
    return environment.strip().casefold() in PRODUCTION_NAMES


def with_changes(card: Card, changes: dict[str, Any]) -> Card:
    """The card with its load settings changed, as a command can ask.

    A card without load settings gets the usual ones, so any API card can be
    run under load straight away. Changes of None are left out.

    Raises:
        ValueError: When the changed settings are not valid.
    """
    given = {name: value for name, value in changes.items() if value is not None}
    if card.load is None and not given and card.platform is not Platform.API:
        return card
    raw = card.load.model_dump(exclude_defaults=True) if card.load else {}
    if given.get("shape") and given["shape"] != "custom":
        raw.pop("stages", None)  # another shape replaces the card's own stages
    try:
        profile = LoadProfile.model_validate(raw | given)
    except ValidationError as error:
        problems = "; ".join(item["msg"] for item in error.errors())
        raise ValueError(f"The load settings are not valid: {problems}") from error
    return card.model_copy(update={"load": profile})


@dataclass
class Prepared:
    """A load run ready to start, or why it cannot start."""

    run: LoadRun | None = None
    problem: str = ""
    environment: str = ""
    warnings: list[str] = field(default_factory=list)


def prepare_run(
    card: Card,
    settings: Settings,
    environment: str = "",
    allow_production: bool = False,
    max_users: int | None = None,
    on_tick: LoadSink | None = None,
) -> Prepared:
    """Everything a load run of a card needs, read and checked before it starts."""
    source = read_source(
        settings.root, open_store(settings), environment, settings.environments
    )
    if source.problem and (card.outside() or environment):
        return Prepared(problem=source.problem)
    if is_production(source.environment) and not allow_production:
        return Prepared(
            problem=(
                f"The environment is {source.environment}: a load run there slows "
                "the service for its real users. Choose another environment, or "
                "say that this one is meant (--allow-production)."
            ),
            environment=source.environment,
        )
    values, missing = resolve(card, source.values)
    if missing:
        return Prepared(problem=missing_message(missing, source.environment))
    secrets, variables = split(card, values, source)
    options = LoadOptions(
        secrets=secrets,
        variables=variables,
        timeout_ms=settings.browser.timeout_ms,
        environment=source.environment if card.outside() else "",
        on_tick=on_tick,
        max_users=settings.load.max_users if max_users is None else max_users,
    )
    try:
        run = LoadRun(card, options)
    except ValueError as error:
        return Prepared(problem=str(error))
    return Prepared(run=run, environment=options.environment)


def save_report(settings: Settings, report: dict[str, Any], run_id: str = "") -> Path:
    """Keep a load report with the others, and say where it is."""
    run_id = run_id or new_run_id()
    folder = settings.load_dir
    if run_folder(folder, run_id) is None:
        raise ValueError(f"'{run_id}' cannot name a report")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{run_id}{REPORT_SUFFIX}"
    path.write_text(
        json.dumps({"run_id": run_id, **report}, indent=2), encoding="utf-8"
    )
    return path


def is_report(report: Any) -> bool:
    """True for a report with every part that is shown. A file someone wrote or
    another version left can lack one."""
    return isinstance(report, dict) and _PARTS <= report.keys()


def saved_report(settings: Settings, run_id: str) -> dict[str, Any] | None:
    """One kept load report; None when there is none that can be read."""
    if run_folder(settings.load_dir, run_id) is None:
        return None
    try:
        path = settings.load_dir / f"{run_id}{REPORT_SUFFIX}"
        report = json.loads(path.read_text(encoding="utf-8"))
    except OSError, ValueError:
        return None
    return report if is_report(report) else None


def saved_reports(
    settings: Settings, card_id: str = "", most: int = 0
) -> list[dict[str, Any]]:
    """The load reports kept so far, newest first; of one card if it is named,
    and at most ``most`` of them if that is given."""
    folder = settings.load_dir
    if not folder.is_dir():
        return []
    found = []
    for path in sorted(folder.glob(f"*{REPORT_SUFFIX}"), reverse=True):
        try:
            report = json.loads(path.read_text(encoding="utf-8"))
        except OSError, ValueError:
            continue
        if is_report(report) and card_id in ("", report["card_id"]):
            found.append(report)
            if len(found) == most:
                break
    return found


# ── the report in a terminal ──────────────────────────────────────────────


def ms_text(value: float) -> str:
    """A time as a report shows it: ``84 ms``, ``12.30 s``."""
    return f"{value / 1000:.2f} s" if value >= 10_000 else f"{value:.0f} ms"


def _limit(verdict: dict[str, Any]) -> tuple[str, str]:
    unit = verdict["unit"]
    if unit == "ms":
        return ms_text(verdict["limit"]), ms_text(verdict["actual"])
    if unit == "%":
        return f"{verdict['limit']:g}%", f"{verdict['actual']:g}%"
    return f"{verdict['limit']:g}/s", f"{verdict['actual']:g}/s"


def _table(header: list[str], rows: list[list[str]]) -> list[str]:
    widths = [max(len(str(cell)) for cell in column) for column in zip(header, *rows)]

    def line(cells: list[str]) -> str:
        first, *rest = cells
        return "  ".join(
            [str(first).ljust(widths[0])]
            + [str(cell).rjust(width) for cell, width in zip(rest, widths[1:])]
        )

    return [line(header), line(["-" * width for width in widths]), *map(line, rows)]


ENDED = {
    "finished": "ran to the end",
    "stopped": "stopped by hand",
    "max_errors": "stopped: too many errors",
    "breakpoint": "stopped: a threshold broke",
}


def _compared(comparison: dict[str, Any]) -> list[str]:
    """The figures beside those of the run it was compared with."""

    def value(change: dict[str, Any], side: str) -> str:
        number, unit = change[side], change["unit"]
        return ms_text(number) if unit == "ms" else f"{number:g}{'%' * (unit == '%')}"

    marks = {"worse": "WORSE", "better": "better", "same": ""}
    rows = [
        [
            f"{c['name']} of {c['scope']}" if c["scope"] else c["name"],
            value(c, "before"),
            value(c, "after"),
            "" if c["percent"] is None else f"{c['percent']:+g}%",
            marks[c["verdict"]],
        ]
        for c in comparison["changes"]
    ]
    lines = [
        "",
        f"Compared with the run of {comparison['started_at']} "
        f"(up to {comparison['tolerance']:g}% worse is allowed):",
        *_table(["", "before", "now", "change", ""], rows),
    ]
    if comparison["unlike"]:
        names = ", ".join(name.replace("_", " ") for name in comparison["unlike"])
        lines.append(f"The two runs are not alike: another {names}.")
    return lines


def summary(report: dict[str, Any]) -> str:
    """A load report as a terminal shows it."""
    times = report["latency"]
    lines = [
        f"{'PASSED' if report['passed'] else 'FAILED'}  {report['name']}  "
        f"({report['shape']}, up to {report['peak_users']} users, "
        f"{report['duration_s']:g} s, {ENDED.get(report['ended'], report['ended'])})",
    ]
    if report.get("environment"):
        lines.append(f"Environment: {report['environment']}")
    lines += [
        f"Requests: {report['requests']}  failed: {report['failed']} "
        f"({report['error_rate']:g}%)  rate: {report['rps']:g}/s",
        f"Times: avg {ms_text(times['avg'])}  p50 {ms_text(times['p50'])}  "
        f"p95 {ms_text(times['p95'])}  p99 {ms_text(times['p99'])}  "
        f"max {ms_text(times['max'])}",
        "",
    ]
    rows = [
        [
            item["line"],
            str(item["requests"]),
            f"{item['error_rate']:g}%",
            f"{item['rps']:g}",
            *(
                ms_text(item["latency"][name])
                for name in ("p50", "p90", "p95", "p99", "max")
            ),
        ]
        for item in report["by_request"]
    ]
    lines += _table(
        ["Request", "count", "errors", "rps", "p50", "p90", "p95", "p99", "max"], rows
    )
    if report["thresholds"]:
        lines += ["", "Thresholds:"]
        for verdict in report["thresholds"]:
            limit, actual = _limit(verdict)
            scope = f" of {verdict['scope']}" if verdict["scope"] else ""
            mark = "ok  " if verdict["passed"] else "FAIL"
            lines.append(f"  {mark} {verdict['name']}{scope}: {actual} (limit {limit})")
    broke = report.get("breakpoint")
    if broke:
        scope = f" of {broke['scope']}" if broke["scope"] else ""
        lines += [
            "",
            f"Breakpoint: {broke['threshold']}{scope} broke at {broke['users']} users, "
            f"{broke['rps']:g} requests a second, after {broke['second']} s.",
        ]
    elif report["shape"] == "breakpoint":
        lines += ["", f"Breakpoint: nothing broke up to {report['peak_users']} users."]
    if report.get("comparison"):
        lines += _compared(report["comparison"])
    if report["errors"]:
        lines += ["", "Errors:"]
        for error in report["errors"][:10]:
            lines.append(
                f"  {error['count']} x {error['kind']} ({error['line']}, first at "
                f"{error['first_second']} s)"
            )
    for warning in report["warnings"]:
        lines += ["", f"Note: {warning}"]
    return "\n".join(lines)


def progress(tick: dict[str, Any]) -> str:
    """One line of how a running load test goes."""
    return (
        f"[{tick['second']:>4}/{tick['of']} s] users {tick['users']:>4}  "
        f"requests {tick['requests']:>7}  failed {tick['failed']:>5}  "
        f"{tick['rps']:>7.1f}/s  p95 {ms_text(tick['p95'])}"
    )
