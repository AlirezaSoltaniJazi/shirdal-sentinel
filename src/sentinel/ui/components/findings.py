"""What a scan found on a page: a summary line, then one row per problem."""

from collections import Counter
from typing import Any

from sentinel.i18n import later, t, t_n
from sentinel.localization import LEVEL_LABELS
from sentinel.models import IMPACT_ORDER, LocalizationLevel
from sentinel.ui.colour_vision import IDLE, on_tint
from sentinel.ui.components.pills import IMPACT_HEX, IMPACT_LABELS, LEVEL_HEX

# Severities from worst to mildest, as they are listed and counted.
_WORST_FIRST = [impact.value for impact in reversed(IMPACT_ORDER)]
_LEVELS = [level.value for level in LocalizationLevel]
_KINDS: dict[str, str] = {
    "placeholder": later("placeholder of a field"),
    "title": later("tooltip"),
    "alt": later("description of an image"),
    "label": later("label for screen readers"),
    "value": later("button text"),
}
# What a count is of, as the chip beside its number says it: "2 serious".
_COUNTED: dict[str, str] = {
    "critical": later("critical"),
    "serious": later("serious"),
    "moderate": later("moderate"),
    "minor": later("minor"),
    LocalizationLevel.UNTRANSLATED.value: later("not translated"),
    LocalizationLevel.CONTENT.value: later("content"),
    LocalizationLevel.FORMAT.value: later("format"),
}


def severity_counts(details: list[dict[str, Any]]) -> list[tuple[str, int]]:
    """How many problems there are of each severity, worst first, none left out."""
    counts = Counter(item.get("impact", "minor") for item in details)
    return [(impact, counts[impact]) for impact in _WORST_FIRST if counts[impact]]


def elements_of(item: dict[str, Any]) -> list[dict[str, str]]:
    """The affected elements of one problem.

    Runs saved before the HTML of an element was kept only have its selector.
    """
    kept = item.get("elements")
    if kept:
        return [dict(element) for element in kept]
    return [
        {"target": str(target), "html": "", "why": ""}
        for target in item.get("targets", [])
    ]


def total_elements(details: list[dict[str, Any]]) -> int:
    """How many elements all the problems affect together."""
    return sum(int(item.get("nodes", 0)) for item in details)


def _count_chip(label: str, count: int, colour: str) -> None:
    from nicegui import ui

    with ui.element("span").classes("s-pill").style(on_tint(colour)):
        ui.label(str(count)).classes("font-bold")
        ui.label(label)


def _element_block(element: dict[str, str]) -> None:
    from nicegui import ui

    with ui.column().classes("w-full gap-0 s-code"):
        if element.get("html"):
            ui.label(element["html"]).classes("s-mono break-all")
        ui.label(element.get("target", "")).classes("s-mono s-muted break-all")
        if element.get("why"):
            ui.label(element["why"]).classes("text-xs pt-1")


def _problem_row(item: dict[str, Any], open_at_start: bool) -> None:
    """One problem: a line to scan, which opens to show the elements it is about."""
    from nicegui import ui

    impact = str(item.get("impact", "minor"))
    colour = IMPACT_HEX.get(impact, IDLE)
    count = int(item.get("nodes", 0))
    elements = elements_of(item)
    with (
        ui.expansion(value=open_at_start)
        .classes("w-full s-finding")
        .props("dense switch-toggle-side")
        .style(f"--s-accent: {colour}") as row
    ):
        with row.add_slot("header"):
            with ui.row().classes("w-full items-center gap-3 no-wrap"):
                ui.label(t(IMPACT_LABELS.get(impact, impact.capitalize()))).classes(
                    "s-pill shrink-0"
                ).style(on_tint(colour))
                with ui.column().classes("gap-0 grow min-w-0"):
                    ui.label(item.get("help", "")).classes("text-sm font-medium s-wrap")
                    ui.label(
                        t_n(
                            count,
                            "{rule} · {count} element",
                            "{rule} · {count} elements",
                            rule=item.get("id", ""),
                        )
                    ).classes("text-xs s-muted")
        with ui.column().classes("w-full gap-2 pb-2"):
            # In the part that opens, not on the line that opens it: a link
            # inside that line would be one control inside another.
            if item.get("help_url"):
                ui.link(t("How to fix"), item["help_url"], new_tab=True).classes(
                    "text-sm s-fix-link"
                )
            for element in elements:
                _element_block(element)
            if count > len(elements):
                ui.label(t("and {count} more", count=count - len(elements))).classes(
                    "text-xs s-muted"
                )


def accessibility_findings(details: list[dict[str, Any]]) -> None:
    """The problems an accessibility scan found: counts by severity, then each one.

    A short list starts open, so the elements are in view at once; a long one
    starts closed, so it can be read as a list first.
    """
    from nicegui import ui

    if not details:
        return
    with ui.column().classes("w-full gap-2"):
        with ui.row().classes("items-center gap-2"):
            for impact, count in severity_counts(details):
                _count_chip(
                    t(_COUNTED.get(impact, impact)), count, IMPACT_HEX.get(impact, IDLE)
                )
            elements = total_elements(details)
            ui.label(
                t_n(elements, "on {count} element", "on {count} elements")
            ).classes("text-xs s-muted")
        with ui.column().classes("w-full gap-1"):
            for item in details:
                _problem_row(item, open_at_start=len(details) <= 2)


def level_counts(details: list[dict[str, Any]]) -> list[tuple[str, int]]:
    """How many localization problems there are of each level, none left out."""
    counts = Counter(item.get("level", "") for item in details)
    return [(level, counts[level]) for level in _LEVELS if counts[level]]


def place_of(item: dict[str, Any]) -> str:
    """Where a text is: its element, and what it is when it is not plain text."""
    kind = t(_KINDS.get(str(item.get("kind") or ""), ""))
    where = str(item.get("where") or "")
    return f"{where} · {kind}" if kind and where else where or kind


def _text_row(item: dict[str, Any]) -> None:
    from nicegui import ui

    with ui.column().classes("w-full gap-0 s-code"):
        with ui.row().classes("w-full items-baseline gap-2 no-wrap"):
            ui.label(item.get("text", "")).classes("s-mono break-all grow")
            if item.get("note"):
                ui.label(item["note"]).classes("text-xs shrink-0")
        ui.label(f"{item.get('help', '')} · {place_of(item)}").classes(
            "text-xs s-muted"
        )


def localization_findings(details: list[dict[str, Any]]) -> None:
    """The problems a localization check found, grouped by level."""
    from nicegui import ui

    if not details:
        return
    with ui.column().classes("w-full gap-2"):
        with ui.row().classes("items-center gap-2"):
            for level, count in level_counts(details):
                _count_chip(t(_COUNTED[level]), count, LEVEL_HEX[level])
        for level, count in level_counts(details):
            title = f"{t(LEVEL_LABELS[level])} ({count})"
            with (
                ui.expansion(title, value=True)
                .classes("w-full s-finding")
                .props("dense switch-toggle-side header-class='text-sm font-medium'")
                .style(f"--s-accent: {LEVEL_HEX[level]}")
            ):
                with ui.column().classes("w-full gap-1 pb-2"):
                    for item in details:
                        if item.get("level") == level:
                            _text_row(item)


def findings(result: dict[str, Any]) -> None:
    """What a check found, shown the way that fits its kind."""
    details = result.get("details") or []
    if details and "level" in details[0]:
        localization_findings(details)
    else:
        accessibility_findings(details)
