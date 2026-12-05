"""Choosing what an accessibility scan checks: the standard and what fails."""

from collections.abc import Callable
from typing import Any

from sentinel.accessibility import (
    DEFAULT_STANDARD,
    standard_choices,
    standard_from_words,
    standard_label,
)
from sentinel.models import AccessibilityWatch, Card, Impact, Step
from sentinel.i18n import later, t

GUIDE_LINK = "/guide#accessibility"
_WORDING = "wording"
_NEVER = "never"
FAIL_CHOICES: dict[str, str] = {
    Impact.MINOR.value: later("Any problem"),
    Impact.MODERATE.value: later("Moderate or worse"),
    Impact.SERIOUS.value: later("Serious or worse"),
    Impact.CRITICAL.value: later("Critical only"),
}
SCAN_CHOICES: dict[str, str] = {
    "pages": later("Each new page or screen"),
    "steps": later("After every step that acts (slower, also finds dialogs)"),
}


def _in_words(choices: dict[str, str]) -> dict[str, str]:
    """The choices of a select, in the language of the page."""
    return {key: t(label) for key, label in choices.items()}


def watch_fail_key(watch: AccessibilityWatch) -> str:
    """The "fails on" choice that stands for a card's scan settings."""
    return _NEVER if watch.report_only else watch.fail_on.value


def set_watch_fail(watch: AccessibilityWatch, key: str) -> None:
    """Put a "fails on" choice into a card's scan settings."""
    watch.report_only = key == _NEVER
    if key != _NEVER:
        watch.fail_on = Impact(key)


def step_standard_choices(text: str) -> dict[str, str]:
    """The standards a step can pick, led by the one its wording asks for."""
    worded = standard_label(standard_from_words(text))
    asked = t("As the step text says ({standard})", standard=worded)
    return {_WORDING: asked} | standard_choices()


def set_step_option(step: Step, name: str, value: str) -> None:
    """Pin a scan option on a step, or hand it back to the step's wording."""
    if value == _WORDING:
        step.options.pop(name, None)
    else:
        step.options[name] = value


def scan_options(step: Step, on_change: Callable[[], None]) -> None:
    """Selects for an Accessibility step: which standard, and what fails it."""
    from nicegui import ui

    def choose(name: str, event: Any) -> None:
        set_step_option(step, name, event.value)
        on_change()

    with ui.row().classes("w-full items-center gap-3"):
        standard = ui.select(
            step_standard_choices(step.text),
            value=step.options.get("standard", _WORDING),
            label=t("Standard and level"),
            on_change=lambda event: choose("standard", event),
        ).props("dense outlined options-dense")
        standard.style("width: 330px")
        fails = ui.select(
            {_WORDING: t("As the step text says")} | _in_words(FAIL_CHOICES),
            value=step.options.get("fail_on", _WORDING),
            label=t("Fails on"),
            on_change=lambda event: choose("fail_on", event),
        ).props("dense outlined options-dense")
        fails.style("width: 220px")
        ui.link(t("What the levels mean"), GUIDE_LINK).classes("text-xs")


def accessibility_watch(card: Callable[[], Card]) -> None:
    """The card's switch for scanning its pages while it runs, with its choices.

    ``card`` returns the card as it is right now: a run replaces the card
    object, and a choice must land on the new one.
    """
    from nicegui import ui

    def watch() -> AccessibilityWatch:
        current = card()
        if current.accessibility is None:
            current.accessibility = AccessibilityWatch()
        return current.accessibility

    def switch(event: Any) -> None:
        if event.value:
            watch()
        else:
            card().accessibility = None

    start = card().accessibility
    with ui.column().classes("w-full gap-2 pt-4"):
        with ui.row().classes("items-center gap-3"):
            enabled = ui.switch(
                t("Check accessibility while the card runs"),
                value=start is not None,
                on_change=switch,
            )
            enabled.tooltip(
                t(
                    "Every run also scans the pages the card visits. A problem fails "
                    "the card, but its steps still run to the end."
                )
            )
            ui.link(t("How this works"), GUIDE_LINK).classes("text-xs")
        with ui.row().classes("w-full items-center gap-3") as choices:
            ui.select(
                standard_choices(),
                value=start.standard if start else DEFAULT_STANDARD,
                label=t("Standard and level"),
                on_change=lambda event: setattr(watch(), "standard", event.value),
            ).props("dense outlined options-dense").style("width: 330px")
            ui.select(
                _in_words(FAIL_CHOICES) | {_NEVER: t("Never (report only)")},
                value=watch_fail_key(start) if start else Impact.MINOR.value,
                label=t("The card fails on"),
                on_change=lambda event: set_watch_fail(watch(), event.value),
            ).props("dense outlined options-dense").style("width: 220px")
            ui.select(
                _in_words(SCAN_CHOICES),
                value=start.scan if start else "pages",
                label=t("Scan"),
                on_change=lambda event: setattr(watch(), "scan", event.value),
            ).props("dense outlined options-dense").style("width: 380px")
        choices.bind_visibility_from(enabled, "value")
