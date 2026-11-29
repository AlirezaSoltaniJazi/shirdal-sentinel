"""Scanning a page with axe-core and judging what it found."""

from dataclasses import dataclass, field
from typing import Any

from sentinel.accessibility import STANDARDS
from sentinel.engine.driver import BrowserDriver
from sentinel.models import IMPACT_ORDER, Impact

_SHOWN_TARGETS = 5
_HTML_CHARS = 180  # of an element's HTML, enough to recognise it
_WHY_CHARS = 240


@dataclass
class Scan:
    """What axe-core found on the page, or why it could not look."""

    violations: list[dict[str, Any]] = field(default_factory=list)
    error: str = ""


def impact_rank(impact: str | None) -> int:
    """Where a severity stands, from 0 (minor) to 3 (critical)."""
    try:
        return IMPACT_ORDER.index(Impact(impact or "minor"))
    except ValueError:
        return 0


def scan_page(
    driver: BrowserDriver,
    standard: str,
    scope: str | None = None,
    disabled_rules: list[str] | None = None,
) -> Scan:
    """Run the rules of one standard on the page, or on the part in ``scope``."""
    known = STANDARDS.get(standard)
    if known is None:
        return Scan(error=f"Unknown accessibility standard '{standard}'")
    options: dict[str, Any] = {
        "runOnly": {"type": "tag", "values": list(known.tags)},
        "resultTypes": ["violations"],
    }
    if disabled_rules:
        options["rules"] = {rule: {"enabled": False} for rule in disabled_rules}
    result = driver.run_axe(options, scope)
    if not result.success:
        return Scan(error=f"axe-core failed: {result.error}")
    return Scan(violations=list(result.data.get("violations", [])))


def node_target(node: dict[str, Any]) -> str:
    """The selector axe-core gives for one affected element."""
    return ", ".join(map(str, node.get("target", [])))


def _why(node: dict[str, Any]) -> str:
    """What is wrong with one element, from axe-core's own summary of it."""
    lines = [
        line.strip() for line in str(node.get("failureSummary") or "").splitlines()
    ]
    reasons = [line for line in lines if line and not line.endswith(":")]
    return " ".join(reasons)[:_WHY_CHARS]


def _element(node: dict[str, Any]) -> dict[str, str]:
    """One affected element: where it is, what it looks like and what is wrong."""
    html = " ".join(str(node.get("html") or "").split())
    if len(html) > _HTML_CHARS:
        html = html[:_HTML_CHARS] + "…"
    return {"target": node_target(node), "html": html, "why": _why(node)}


def detail(violation: dict[str, Any], nodes: list[dict[str, Any]]) -> dict[str, Any]:
    """One broken rule as it is kept in a run's report."""
    return {
        "id": violation.get("id", ""),
        "impact": violation.get("impact") or "minor",
        "help": violation.get("help", ""),
        "help_url": violation.get("helpUrl", ""),
        "nodes": len(nodes),
        "targets": [node_target(node) for node in nodes[:_SHOWN_TARGETS]],
        "elements": [_element(node) for node in nodes[:_SHOWN_TARGETS]],
    }


def worst_first(details: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Broken rules ordered from critical to minor."""
    return sorted(details, key=lambda item: -impact_rank(item["impact"]))


def failing(details: list[dict[str, Any]], fail_on: Impact) -> list[dict[str, Any]]:
    """The broken rules that are at least as severe as ``fail_on``."""
    threshold = IMPACT_ORDER.index(fail_on)
    return [item for item in details if impact_rank(item["impact"]) >= threshold]


def name_worst(details: list[dict[str, Any]], limit: int = 4) -> str:
    """The first few broken rules with their severity, for a one-line message."""
    return ", ".join(f"{item['id']} ({item['impact']})" for item in details[:limit])
