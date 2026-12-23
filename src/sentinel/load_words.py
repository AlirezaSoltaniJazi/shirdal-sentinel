"""The words of load runs, in the language of the page."""

from typing import Any

from sentinel.i18n import later, t, t_n
from sentinel.load_testing import ms_text

SHAPES: dict[str, tuple[str, str]] = {
    "smoke": (
        later("Smoke"),
        later("One user for a short while: does the card work at all?"),
    ),
    "load": (
        later("Load"),
        later("Up to the users, held, and down again: the traffic you expect."),
    ),
    "stress": (
        later("Stress"),
        later("In steps to three times the users, and back: does it recover?"),
    ),
    "spike": (
        later("Spike"),
        later("A few users, then all of them at once, then a few: a sudden burst."),
    ),
    "soak": (
        later("Soak"),
        later("The users held for a long time: leaks and slow decline."),
    ),
    "breakpoint": (
        later("Breakpoint"),
        later("More and more users, until a threshold breaks: how many it takes."),
    ),
    "custom": (later("Custom"), later("The stages you list, one after another.")),
}
LIMITS: dict[str, str] = {
    "p95": later("95% faster than"),
    "p99": later("99% faster than"),
    "p90": later("90% faster than"),
    "p50": later("Half faster than"),
    "avg": later("Average at most"),
    "max": later("Slowest at most"),
    "errors": later("Failed at most"),
    "rps": later("Requests a second at least"),
}
_ENDED: dict[str, str] = {
    "finished": later("Ran to the end"),
    "stopped": later("Stopped by hand"),
    "max_errors": later("Stopped: too many errors"),
    "breakpoint": later("Stopped: a threshold broke"),
}
# The parts of a run, as the engine names them; some end in a number of users.
_STAGES: dict[str, str] = {
    "start": later("start"),
    "ramp up": later("ramp up"),
    "hold": later("hold"),
    "ramp down": later("ramp down"),
    "before": later("before"),
    "spike": later("spike"),
    "peak": later("peak"),
    "drop": later("drop"),
    "after": later("after"),
    "climb": later("climb"),
    "recovery": later("recovery"),
}
_COUNTED_STAGES: dict[str, str] = {
    "up to": later("up to {number}"),
    "hold": later("hold {number}"),
    "back to": later("back to {number}"),
    "stage": later("stage {number}"),
}


def shape_name(shape: str) -> str:
    """What a shape is called."""
    return t(SHAPES[shape][0]) if shape in SHAPES else shape


def stage_name(name: str) -> str:
    """What a part of a run is called."""
    if name in _STAGES:
        return t(_STAGES[name])
    words, _, number = name.rpartition(" ")
    if words in _COUNTED_STAGES and number.isdigit():
        return t(_COUNTED_STAGES[words], number=number)
    return name


def ended(why: str) -> str:
    """Why a run ended."""
    return t(_ENDED.get(why, why))


def users_text(count: int) -> str:
    """A number of virtual users."""
    return t_n(count, "{count} user", "{count} users")


def span_text(seconds: float) -> str:
    """A length of time: ``45 s``, ``5 min``, ``1 h 30 min``."""
    whole = round(seconds)
    parts = (
        (whole // 3600, "h"),
        (whole % 3600 // 60, "min"),
        (whole % 60, "s"),
    )
    return " ".join(f"{count} {unit}" for count, unit in parts if count) or "0 s"


def measured(value: float, unit: str) -> str:
    """A limit or what was measured against it, with its unit."""
    if unit == "ms":
        return ms_text(value)
    if unit == "users":
        return f"{value:g}"
    return f"{value:g}%" if unit == "%" else f"{value:g}/s"


def limit_name(verdict: dict[str, Any]) -> str:
    """What a threshold asks for, and of which request when not of them all."""
    name = t(LIMITS.get(verdict["name"], verdict["name"]))
    return f"{verdict['scope']}: {name}" if verdict["scope"] else name


def figure_names() -> list[str]:
    """The headings over ``figure_cells``."""
    return [
        t("Requests"),
        t("Failed"),
        t("a second"),
        *("p50", "p90", "p95", "p99"),
        t("Slowest"),
    ]


def figure_cells(numbers: dict[str, Any]) -> list[str]:
    """The figures of a request, or of a part of a run, as a table has them."""
    return [
        f"{numbers['requests']:,}",
        f"{numbers['error_rate']:g}%",
        f"{numbers['rps']:g}",
        *(
            ms_text(numbers["latency"][name])
            for name in ("p50", "p90", "p95", "p99", "max")
        ),
    ]


def facts(report: dict[str, Any], when: str) -> str:
    """The line under the name of a report: when it ran, and how."""
    parts = [
        when,
        shape_name(report["shape"]),
        t("up to {users}", users=users_text(report["peak_users"])),
        span_text(report["duration_s"]),
        ended(report["ended"]),
    ]
    if report.get("environment"):
        parts.append(t("environment {name}", name=report["environment"]))
    return " · ".join(parts)


def break_text(report: dict[str, Any]) -> tuple[str, str]:
    """Where a breakpoint run broke, as a title and a sentence. The title alone
    when nothing broke; both empty for a run that looked for no break."""
    broke = report.get("breakpoint")
    if broke:
        return t("It broke at {users}", users=users_text(broke["users"])), t(
            "{limit} {wanted} was {actual} after {time}, at {rate} requests "
            "a second.",
            limit=limit_name(broke | {"name": broke["threshold"]}),
            wanted=measured(broke["limit"], broke["unit"]),
            actual=measured(broke["actual"], broke["unit"]),
            time=span_text(broke["second"]),
            rate=f"{broke['rps']:g}",
        )
    if report["shape"] == "breakpoint" and report["ended"] == "finished":
        return (
            t("Nothing broke up to {users}.", users=users_text(report["peak_users"])),
            "",
        )
    return "", ""


# ── two runs beside each other ────────────────────────────────────────────

_FIGURES: dict[str, str] = {
    "avg": later("Average time"),
    "p50": later("Half faster than"),
    "p90": later("90% faster than"),
    "p95": later("95% faster than"),
    "p99": later("99% faster than"),
    "errors": later("Failed requests"),
    "rps": later("Requests a second"),
    "users": later("Users it took"),
}
_VERDICTS = {"worse": later("worse"), "better": later("better"), "same": later("same")}
_UNLIKE = {
    "shape": later("another shape"),
    "environment": later("another environment"),
    "peak_users": later("another number of users"),
}


def change_name(change: dict[str, Any]) -> str:
    """Which figure is compared, and of which request."""
    name = t(_FIGURES[change["name"]])
    return f"{change['scope']}: {name}" if change["scope"] else name


def change_verdict(change: dict[str, Any]) -> str:
    """How far a figure moved and what that means: ``+31.2% · worse``."""
    words = t(_VERDICTS[change["verdict"]])
    if change["percent"] is None or not change["percent"]:
        return words
    return f"{change['percent']:+g}% · {words}"


def change_text(change: dict[str, Any]) -> str:
    """A figure before and now, in a line."""
    before, after = (
        measured(change[side], change["unit"]) for side in ("before", "after")
    )
    return f"{before} → {after} ({change_verdict(change)})"


def unlike_note(comparison: dict[str, Any]) -> str:
    """Why two runs should not be judged alike; empty when they can be."""
    if not comparison["unlike"]:
        return ""
    names = ", ".join(t(_UNLIKE[name]) for name in comparison["unlike"])
    return t("The two runs are not alike: {what}.", what=names)
