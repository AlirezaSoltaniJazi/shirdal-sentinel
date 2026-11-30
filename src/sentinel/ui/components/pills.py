"""Small coloured labels: run status, step type and step state."""

_STATUS: dict[str, tuple[str, str, str]] = {
    # key: (label, text colour, icon)
    "passed": ("Passed", "#16a34a", "check_circle"),
    "failed": ("Failed", "#dc2626", "cancel"),
    "error": ("Could not run", "#d97706", "error"),
    "skipped": ("Skipped", "#8b93a7", "remove_circle_outline"),
    "stopped": ("Stopped", "#8b93a7", "stop_circle"),
    "running": ("Running", "#4f46e5", "sync"),
    "never": ("Never run", "#8b93a7", "radio_button_unchecked"),
}
TYPE_HEX: dict[str, str] = {
    "navigate": "#0284c7",
    "action": "#4f46e5",
    "assert": "#0d9488",
    "accessibility": "#9333ea",
    "extract": "#b45309",
    "request": "#be123c",
}
TYPE_LABELS: dict[str, str] = {
    "navigate": "Navigate",
    "action": "Action",
    "assert": "Assert",
    "accessibility": "Accessibility",
    "extract": "Extract",
    "request": "Request",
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
    "accessibility": ("Accessibility", "#9333ea", "accessibility_new"),
    "localization": ("Localization", "#be185d", "translate"),
}
LEVEL_HEX: dict[str, str] = {
    "untranslated": "#dc2626",
    "content": "#d97706",
    "format": "#0284c7",
}
_STATE: dict[str, tuple[str, str, str]] = {
    # key: (label, colour, tooltip)
    "ready": ("Compiled", "#16a34a", "Compiled. Replays without using Claude."),
    "review": (
        "Review",
        "#d97706",
        "Claude repaired this step after its element changed. Check the new locator.",
    ),
    "stale": (
        "Needs compile",
        "#d97706",
        "New or edited. Claude compiles it on the next 'Compile & run'.",
    ),
    "rule": (
        "No AI needed",
        "#0284c7",
        "Worked out by rules on every run. Costs nothing.",
    ),
}
STATUS_HEX: dict[str, str] = {key: value[1] for key, value in _STATUS.items()}
STATUS_LABELS: dict[str, str] = {key: value[0] for key, value in _STATUS.items()}
STATUS_ICONS: dict[str, str] = {key: value[2] for key, value in _STATUS.items()}
IMPACT_HEX: dict[str, str] = {
    "critical": "#dc2626",
    "serious": "#ea580c",
    "moderate": "#d97706",
    "minor": "#8b93a7",
}


def _pill(label: str, colour: str, icon: str | None = None, tooltip: str = "") -> None:
    from nicegui import ui

    with (
        ui.element("span")
        .classes("s-pill")
        .style(f"color: {colour}; background: {colour}1a") as pill
    ):
        if icon:
            ui.icon(icon, size="14px")
        ui.label(label)
    if tooltip:
        pill.tooltip(tooltip)


def status_pill(status: str) -> None:
    """Run or step outcome."""
    label, colour, icon = _STATUS.get(status, _STATUS["never"])
    _pill(label, colour, icon)


def type_pill(step_type: str) -> None:
    """Step type, in its own colour."""
    label, colour, icon = CHECK_TYPES.get(step_type, (step_type, "#8b93a7", None))
    _pill(
        TYPE_LABELS.get(step_type, label),
        TYPE_HEX.get(step_type, colour),
        TYPE_ICONS.get(step_type, icon),
    )


def state_pill(state: str) -> None:
    """Whether a step is compiled, stale, rule-based or waiting for review."""
    label, colour, tooltip = _STATE[state]
    _pill(label, colour, tooltip=tooltip)


def step_pills(state: str, soft: bool) -> None:
    """A step's state and, for a soft check, a mark that says so."""
    state_pill(state)
    if soft:
        _pill(
            "Soft",
            "#667085",
            tooltip="A soft check: when it fails, the run goes on with the next step.",
        )


def impact_pill(impact: str) -> None:
    """Severity of an accessibility violation."""
    _pill(impact.capitalize(), IMPACT_HEX.get(impact, "#8b93a7"))


def tag_pill(tag: str) -> None:
    """A card tag."""
    _pill(tag, "#667085")


def group_pill(group: str) -> None:
    """The group a card is filed under."""
    _pill(group, "#4f46e5", "folder", tooltip="Group")
