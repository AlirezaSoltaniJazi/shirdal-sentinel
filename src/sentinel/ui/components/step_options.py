"""The box in which a step's options are edited as YAML."""

from collections.abc import Callable
from typing import Any

import yaml

from sentinel.models import CHECK_STEPS, Step, StepType
from sentinel.i18n import later, t


def options_text(step: Step) -> str:
    """A step's options as the YAML shown in the box; empty when it has none."""
    if not step.options:
        return ""
    return yaml.safe_dump(step.options, sort_keys=False).strip()


def soft_switch(step: Step, on_change: Callable[[], None]) -> None:
    """The choice between a hard and a soft check, for a step that checks something."""
    from nicegui import ui

    def choose(event: Any) -> None:
        step.soft = bool(event.value)
        on_change()

    switch = ui.switch(
        t("Soft check: go on with the next step when this one fails"),
        value=step.soft,
        on_change=choose,
    )
    switch.tooltip(
        t(
            "Off, a hard check: when it fails, the steps after it are skipped. "
            "On, a soft check: the failure is recorded and the run goes on, so "
            "every check gets its say. The card fails either way."
        )
    )


# Actions that need no element and no Claude: what the list shows, and the
# options each one writes on the step.
READY_ACTIONS: dict[str, tuple[str, dict[str, str]]] = {
    "reload": (later("Refresh the page (soft refresh)"), {"verb": "reload"}),
    "hard_reload": (
        later("Refresh without the cache (hard refresh)"),
        {"verb": "hard_reload"},
    ),
    "clear_cookies": (later("Clear every cookie"), {"verb": "clear_cookies"}),
    "offline": (later("Connection: offline"), {"verb": "network", "value": "offline"}),
    "weak": (later("Connection: weak"), {"verb": "network", "value": "weak"}),
    "medium": (later("Connection: medium"), {"verb": "network", "value": "medium"}),
    "strong": (later("Connection: strong"), {"verb": "network", "value": "strong"}),
    "top": (
        later("Scroll to the top of the page"),
        {"verb": "scroll_to", "value": "top"},
    ),
    "bottom": (
        later("Scroll to the bottom of the page"),
        {"verb": "scroll_to", "value": "bottom"},
    ),
    "wait": (later("Wait 5 seconds"), {"verb": "wait", "value": "5"}),
    "back": (
        later("Press the Back key (in an app)"),
        {"verb": "press", "value": "back"},
    ),
    "swipe_up": (
        later("Swipe up: show what is further down (in an app)"),
        {"verb": "swipe", "value": "up"},
    ),
    "swipe_down": (
        later("Swipe down: show what is further up (in an app)"),
        {"verb": "swipe", "value": "down"},
    ),
    # Each hands the browser a value an earlier step kept, such as a token.
    "cookie": (
        later("Give the site a cookie"),
        {"verb": "set_cookie", "value": "session={{token}}"},
    ),
    "storage": (
        later("Put an entry into the site's local storage"),
        {"verb": "set_storage", "value": "token={{token}}"},
    ),
    "session_storage": (
        later("Put an entry into the site's session storage"),
        {"verb": "set_session_storage", "value": "token={{token}}"},
    ),
    "header": (
        later("Send a header with every request of the browser"),
        {"verb": "set_header", "value": "Authorization=Bearer {{token}}"},
    ),
}


def ready_action_of(step: Step) -> str | None:
    """The ready-made action a step's options stand for, if they are one."""
    own = {key: str(value) for key, value in step.options.items()}
    for key, (_, options) in READY_ACTIONS.items():
        if own == options:
            return key
    return None


def use_ready_action(step: Step, key: str) -> None:
    """Make a step the ready-made action: its options, and its text if it has none."""
    label, options = READY_ACTIONS[key]
    step.options = dict(options)
    if not step.text.strip() or ready_text(step.text):
        step.text = label[:1].lower() + label[1:]


def ready_text(text: str) -> bool:
    """True for a text a ready-made action wrote, which the next one may replace."""
    labels = {label.lower() for label, _ in READY_ACTIONS.values()}
    return text.strip().lower() in labels


def ready_actions(step: Step, on_change: Callable[[], None]) -> None:
    """A list of actions that need no element, for an Action step."""
    from nicegui import ui

    def choose(event: Any) -> None:
        if event.value:
            use_ready_action(step, event.value)
            on_change()

    picker = ui.select(
        {key: t(label) for key, (label, _) in READY_ACTIONS.items()},
        value=ready_action_of(step),
        label=t("Ready-made action (no AI)"),
        on_change=choose,
    ).props("dense outlined options-dense clearable")
    picker.style("width: 330px").tooltip(
        t(
            "Things done to the browser and not to an element: refreshing, cookies, "
            "the connection, scrolling the page, and handing it a value an API "
            "step kept, such as a token (change the name and the value in the "
            "options below). Choosing one fills in those options. To wait until "
            "an element shows, write the step in words, such as 'wait until the "
            "spinner is gone'."
        )
    )


def step_timeout(step: Step) -> None:
    """How long this one step waits (the explicit wait); empty for the card's time."""
    from nicegui import ui

    def keep(event: Any) -> None:
        try:
            seconds = float(event.value)
        except TypeError, ValueError:
            seconds = 0.0
        step.timeout = seconds if 0 < seconds <= 3600 else None

    wait = ui.number(
        t("Explicit wait: this step waits up to"),
        value=step.timeout,
        min=0.5,
        max=3600,
        suffix="s",
        placeholder=t("As the card says"),
        on_change=keep,
    ).props("dense outlined clearable")
    wait.style("width: 330px").tooltip(
        t(
            "How long this step looks for its element, or waits for its check to "
            "hold, before it fails. Empty: the card's implicit wait, or the "
            "project's. Use it for the one step that is slow, such as a report "
            "that takes a minute to load."
        )
    )


LOCATOR_HINT = later(
    "Options (YAML). Give a locator here to skip Claude entirely, e.g. "
    "{locator}, or name a saved element: {element}"
)
API_HINT = later(
    "Options (YAML): everything the form above writes, and what it has no "
    "field for, such as {form}, {redirects} or {ignore_case}"
)
# The examples the hints name: YAML, which reads the same in every language.
HINT_SAMPLES: dict[str, str] = {
    "locator": "check: visible / locator: {strategy: css, value: '#logo'}",
    "element": "element: search_button",
    "form": "form: {name: value}",
    "redirects": "redirects: false",
    "ignore_case": "ignore_case: true",
}


def options_editor(
    step: Step,
    apply: Callable[[Step, str], None],
    on_change: Callable[[], None] | None = None,
    hint: str = LOCATOR_HINT,
) -> None:
    """A YAML box for a step's options; ``apply`` gets the text once it changed.

    With ``on_change``, a step that checks something also gets its switch
    between a hard and a soft check.
    """
    from nicegui import ui

    if on_change is not None:
        with ui.row().classes("w-full items-center gap-3"):
            if step.type is StepType.ACTION:
                ready_actions(step, on_change)
            if step.type is not StepType.NAVIGATE and not step.checks_answer():
                step_timeout(step)
        if step.type in CHECK_STEPS:
            soft_switch(step, on_change)

    def leave(text: str | None) -> None:
        if (text or "").strip() != options_text(step):
            apply(step, text or "")

    with ui.column().classes("w-full gap-1"):
        ui.label(t(hint, **HINT_SAMPLES)).classes("text-xs")
        box = ui.textarea(value=options_text(step))
        box.props("outlined dense autogrow input-class='s-mono'").classes("w-full")
        box.on("blur", lambda _: leave(box.value))
