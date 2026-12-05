"""Small coloured labels: run status, step type and step state."""

from sentinel.i18n import later, t
from sentinel.ui.colour_vision import BAD, BUSY, GOOD, IDLE, WARN, mark, tint

_STATUS: dict[str, tuple[str, str, str]] = {
    # key: (label, text colour, icon)
    "passed": (later("Passed"), GOOD, "check_circle"),
    "failed": (later("Failed"), BAD, "cancel"),
    "error": (later("Could not run"), WARN, "error"),
    "skipped": (later("Skipped"), IDLE, "remove_circle_outline"),
    "stopped": (later("Stopped"), IDLE, "stop_circle"),
    "running": (later("Running"), BUSY, "sync"),
    "never": (later("Never run"), IDLE, "radio_button_unchecked"),
}
TYPE_HEX: dict[str, str] = {
    name: mark(name)
    for name in ("navigate", "action", "assert", "accessibility", "extract", "request")
}
TYPE_LABELS: dict[str, str] = {
    "navigate": later("Navigate"),
    "action": later("Action"),
    "assert": later("Assert"),
    "accessibility": later("Accessibility"),
    "extract": later("Extract"),
    "request": later("Request"),
}
TYPE_ICONS: dict[str, str] = {
    "navigate": "public",
    "action": "ads_click",
    "assert": "fact_check",
    "accessibility": "accessibility_new",
    "extract": "table_view",
    "request": "swap_horiz",
}
# Checks a run adds by itself. They are not step types, so a step cannot be one.
CHECK_TYPES: dict[str, tuple[str, str, str]] = {
    # key: (label, colour, icon)
    "accessibility": (
        later("Accessibility"),
        mark("accessibility"),
        "accessibility_new",
    ),
    "localization": (later("Localization"), mark("localization"), "translate"),
}
LEVEL_HEX: dict[str, str] = {
    "untranslated": BAD,
    "content": mark("moderate"),
    "format": mark("navigate"),
}
_STATE: dict[str, tuple[str, str, str]] = {
    # key: (label, colour, tooltip)
    "ready": (
        later("Compiled"),
        GOOD,
        later("Compiled. Replays without using Claude."),
    ),
    "review": (
        later("Review"),
        WARN,
        later(
            "Claude repaired this step after its element changed. "
            "Check the new locator."
        ),
    ),
    "stale": (
        later("Needs compile"),
        WARN,
        later("New or edited. Claude compiles it on the next 'Compile & run'."),
    ),
    "rule": (
        later("No AI needed"),
        mark("navigate"),
        later("Worked out by rules on every run. Costs nothing."),
    ),
}
STATUS_HEX: dict[str, str] = {key: value[1] for key, value in _STATUS.items()}
STATUS_LABELS: dict[str, str] = {key: value[0] for key, value in _STATUS.items()}
STATUS_ICONS: dict[str, str] = {key: value[2] for key, value in _STATUS.items()}
IMPACT_HEX: dict[str, str] = {
    "critical": BAD,
    "serious": mark("serious"),
    "moderate": mark("moderate"),
    "minor": IDLE,
}
IMPACT_LABELS: dict[str, str] = {
    "critical": later("Critical"),
    "serious": later("Serious"),
    "moderate": later("Moderate"),
    "minor": later("Minor"),
}


def _pill(label: str, colour: str, icon: str | None = None, tooltip: str = "") -> None:
    from nicegui import ui

    with (
        ui.element("span")
        .classes("s-pill")
        .style(f"color: {colour}; background: {tint(colour)}") as pill
    ):
        if icon:
            ui.icon(icon, size="14px")
        ui.label(label)
    if tooltip:
        pill.tooltip(tooltip)


def status_pill(status: str) -> None:
    """Run or step outcome."""
    label, colour, icon = _STATUS.get(status, _STATUS["never"])
    _pill(t(label), colour, icon)


def type_pill(step_type: str) -> None:
    """Step type, in its own colour."""
    label, colour, icon = CHECK_TYPES.get(step_type, (step_type, IDLE, None))
    _pill(
        t(TYPE_LABELS.get(step_type, label)),
        TYPE_HEX.get(step_type, colour),
        TYPE_ICONS.get(step_type, icon),
    )


def state_pill(state: str) -> None:
    """Whether a step is compiled, stale, rule-based or waiting for review."""
    label, colour, tooltip = _STATE[state]
    _pill(t(label), colour, tooltip=t(tooltip))


def step_pills(state: str, soft: bool) -> None:
    """A step's state and, for a soft check, a mark that says so."""
    state_pill(state)
    if soft:
        _pill(
            t("Soft"),
            IDLE,
            tooltip=t(
                "A soft check: when it fails, the run goes on with the next step."
            ),
        )


def impact_pill(impact: str) -> None:
    """Severity of an accessibility violation."""
    _pill(
        t(IMPACT_LABELS.get(impact, impact.capitalize())), IMPACT_HEX.get(impact, IDLE)
    )


def tag_pill(tag: str) -> None:
    """A card tag."""
    _pill(tag, IDLE)


def group_pill(group: str) -> None:
    """The group a card is filed under."""
    _pill(group, BUSY, "folder", tooltip=t("Group"))
