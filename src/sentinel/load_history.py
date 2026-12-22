"""The load runs that are kept: how they went over time, which one of a card
the others are measured against, and how two of them differ."""

from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote

from sentinel.config import Settings
from sentinel.load_exports import file_name
from sentinel.load_report_file import moment, read_report
from sentinel.load_testing import (
    REPORT_SUFFIX,
    save_report,
    saved_report,
)
from sentinel.runs import new_run_id

BASELINE = "baseline"  # how the command names a card's baseline
DEFAULT_TOLERANCE = 20.0  # percent a run may be worse than the one before it
# Below this a time is as much the computer's mood as the server's: 3 ms that
# became 5 are no slower server, though they are 67% more.
LEAST_MS = 10.0
LEAST_POINTS = 1.0  # percentage points of failed requests
_TIMES = ("avg", "p50", "p90", "p95", "p99")
# What decides whether a run got worse. The others are shown with them.
_DECIDING = ("p95", "errors", "rps")

# Reports that were read before, by file: what the lists show of each. A report
# holds every second of its run, and a list needs a few numbers of it.
_READ: dict[Path, tuple[tuple[int, int], dict[str, Any] | None]] = {}


def brief(report: dict[str, Any]) -> dict[str, Any]:
    """What a list of runs and a trend need of a report."""
    limits = {
        verdict["name"]: verdict["limit"]
        for verdict in report["thresholds"]
        if not verdict["scope"]
    }
    return {
        **{
            name: str(report[name])
            for name in ("run_id", "card_id", "name", "shape", "started_at")
        },
        **{
            name: report[name]
            for name in ("passed", "peak_users", "duration_s", "error_rate", "rps")
        },
        "environment": report.get("environment") or "",
        "p95": report["latency"]["p95"],
        "limits": limits,
    }


def history(settings: Settings, card_id: str = "") -> list[dict[str, Any]]:
    """Every kept load run in brief, newest first; of one card if it is named."""
    folder = settings.load_dir
    found = []
    for path in folder.glob(f"*{REPORT_SUFFIX}") if folder.is_dir() else []:
        try:
            stat = path.stat()
        except OSError:
            continue  # removed since it was listed
        stamp = (stat.st_mtime_ns, stat.st_size)
        if _READ.get(path, (None,))[0] != stamp:
            _READ[path] = (stamp, _brief_of(path))
        row = _READ[path][1]
        if row is not None and card_id in ("", row["card_id"]):
            found.append(row)
    return sorted(
        found, key=lambda row: (moment(row["started_at"]), row["run_id"]), reverse=True
    )


def _brief_of(path: Path) -> dict[str, Any] | None:
    try:
        report = read_report(path.read_text(encoding="utf-8"))
    except OSError, ValueError:
        return None
    # The name of the file says which run it is, as it does for its page.
    return brief(report | {"run_id": path.name.removesuffix(REPORT_SUFFIX)})


# ── baselines ─────────────────────────────────────────────────────────────


def _baseline_file(settings: Settings, card_id: str) -> Path:
    # A file for each card, so two commands at once do not undo each other.
    return settings.load_dir / "baselines" / f"{quote(card_id, safe='')}.txt"


def baselines(settings: Settings) -> dict[str, str]:
    """The run each card is measured against, by the card's id."""
    found = {}
    folder = settings.load_dir / "baselines"
    for path in folder.glob("*.txt") if folder.is_dir() else []:
        try:
            found[unquote(path.stem)] = path.read_text(encoding="utf-8").strip()
        except OSError, ValueError:
            continue
    return found


def set_baseline(settings: Settings, card_id: str, run_id: str) -> None:
    """Measure a card's runs against this one; an empty id: against none."""
    path = _baseline_file(settings, card_id)
    if not run_id:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    draft = path.with_name(f"{path.name}.{new_run_id()}")
    draft.write_text(run_id, encoding="utf-8")
    draft.replace(path)


def can_be_baseline(report: dict[str, Any]) -> bool:
    """Whether later runs can be measured against a run: it passed and was not
    cut short, or it is a breakpoint run that found where the server breaks."""
    if report["shape"] == "breakpoint" and report["ended"] == "breakpoint":
        return True
    return bool(report["passed"]) and report["ended"] == "finished"


def to_compare_with(
    settings: Settings, card_id: str, name: str
) -> tuple[dict[str, Any] | None, str]:
    """The report a run is to be compared with, or why there is none.

    ``name`` is ``baseline``, the id of a kept run, a report's JSON file, or a
    folder with a ``<card>.json`` in it, as ``--export json`` writes them.
    """
    if name == BASELINE:
        run_id = baselines(settings).get(card_id, "")
        found = saved_report(settings, run_id) if run_id else None
        if found is None:
            return None, (
                f"The card '{card_id}' has no baseline: make one of its runs the "
                "baseline with --set-baseline, or on its report in the web app."
            )
        return found, ""
    found = saved_report(settings, name)
    if found is None:
        path = Path(name)
        if path.is_dir():
            path = path / f"{file_name({'card_id': card_id})}.json"
        try:
            text = path.read_text(encoding="utf-8")
        except OSError, ValueError:
            return None, f"'{name}' is no kept load run and no report to compare with."
        try:
            found = {"run_id": path.name, **read_report(text)}
        except ValueError as error:
            return None, f"'{path}' is not the report of a load run ({error})."
    if found["card_id"] != card_id:
        return None, (
            f"'{name}' is a run of the card '{found['card_id']}', not of '{card_id}'."
        )
    return found, ""


# ── keeping and taking in ─────────────────────────────────────────────────


def prune(settings: Settings, just_ran: str = "") -> list[str]:
    """Remove the oldest reports past the runs to keep, as set for every run;
    returns their ids. A baseline stays, since the runs after it need it, and
    so does the run that just ended, whatever the dates of the others say."""
    keep = settings.capture.keep_runs
    if keep <= 0:
        return []
    held = {*baselines(settings).values(), just_ran}
    old = [
        row["run_id"] for row in history(settings)[keep:] if row["run_id"] not in held
    ]
    for run_id in old:
        path = settings.load_dir / f"{run_id}{REPORT_SUFFIX}"
        path.unlink(missing_ok=True)
        _READ.pop(path, None)
    return old


def take_in(settings: Settings, text: str) -> str:
    """Keep a report from elsewhere, such as from a CI job, with the others.
    Returns its id.

    Raises:
        ValueError: When it is not the report of a load run.
    """
    try:
        report = {"run_id": new_run_id(), **read_report(text)}
        run_id = report["run_id"]
        kept = saved_report(settings, run_id)
        if kept is not None and kept != report:
            run_id = report["run_id"] = new_run_id()  # another run's id
        save_report(settings, report, run_id)
    except ValueError as error:
        raise ValueError(f"This is not the report of a load run ({error})") from error
    return run_id


# ── two runs beside each other ────────────────────────────────────────────


def _change(
    scope: str,
    name: str,
    unit: str,
    before: float,
    after: float,
    tolerance: float,
    deciding: tuple[str, ...],
) -> dict[str, Any]:
    """One figure of two runs, and whether it is better, worse or the same."""
    if name in ("rps", "users"):  # fewer is worse
        gap = before - after
    else:
        gap = after - before
    percent = round((after - before) / before * 100, 1) if before else None
    if name == "errors":
        beyond = abs(gap) > LEAST_POINTS
    else:
        beyond = abs(gap) > before * tolerance / 100
        if unit == "ms":
            beyond = beyond and abs(gap) >= LEAST_MS
    return {
        "scope": scope,
        "name": name,
        "unit": unit,
        "before": before,
        "after": after,
        "percent": percent,
        "verdict": ("worse" if gap > 0 else "better") if beyond else "same",
        "decides": name in deciding,
    }


def compare(
    report: dict[str, Any], base: dict[str, Any], tolerance: float = DEFAULT_TOLERANCE
) -> dict[str, Any]:
    """How a run differs from an earlier one.

    A time is worse when it grew by more than ``tolerance`` percent and by
    10 ms, the rate when it fell by more than that, and the failures when
    their share grew by more than one percentage point. The p95, the failures
    and the rate decide, and the p95 of each request. Of two breakpoint runs,
    how many users the server took decides: their times are those of a climb.
    """
    climbs = report["shape"] == base["shape"] == "breakpoint"
    deciding = ("users",) if climbs else _DECIDING

    def figures(
        scope: str, after: dict[str, Any], before: dict[str, Any]
    ) -> list[dict[str, Any]]:
        names = _TIMES if not scope else ("p95",)
        found = [
            _change(
                scope,
                name,
                "ms",
                before["latency"][name],
                after["latency"][name],
                tolerance,
                deciding,
            )
            for name in names
        ]
        if scope:
            return found
        return [
            *found,
            _change(
                scope,
                "errors",
                "%",
                before["error_rate"],
                after["error_rate"],
                0,
                deciding,
            ),
            _change(
                scope, "rps", "rps", before["rps"], after["rps"], tolerance, deciding
            ),
        ]

    changes = figures("", report, base)
    earlier = {item["line"]: item for item in base["by_request"]}
    for item in report["by_request"]:
        before = earlier.get(item["line"])
        if before is not None and before["requests"] and item["requests"]:
            changes += figures(item["line"], item, before)
    if climbs:
        users = (base["peak_users"], report["peak_users"])
        changes.insert(0, _change("", "users", "users", *users, tolerance, deciding))
    # Runs of another kind can be set beside each other, but not judged alike.
    unlike = [
        name
        for name in ("shape", "environment", "peak_users")
        if (report.get(name) or "") != (base.get(name) or "")
        and not (climbs and name == "peak_users")
    ]
    return {
        "run_id": base.get("run_id", ""),
        "started_at": base["started_at"],
        "tolerance": tolerance,
        "changes": changes,
        "unlike": unlike,
        "worse": any(c["verdict"] == "worse" and c["decides"] for c in changes),
    }
