"""The forms of a step on the API: a request, and a check on its answer."""

import json
from collections.abc import Callable
from typing import Any

from sentinel.compiler.api_rules import request_line
from sentinel.engine.api import schema_problem
from sentinel.models import ANSWER_CHECKS, METHODS, Card, Match, Step, StepType
from sentinel.platforms import PLATFORMS, Platform, available
from sentinel.i18n import later, t

OWN = "card"  # the choice "as the card": the step names no platform
CHECK_LABELS: dict[str, str] = {
    "status": later("Status"),
    "header": later("Header"),
    "body": later("Body, or a field of it"),
    "schema": later("Schema (JSON Schema)"),
    "time": later("Time (ms)"),
    "size": later("Size of the body (bytes)"),
}
# The checks that say where to look: a header's name, or a field's place.
NAMED_CHECKS = ("header", "body", "schema")
SCHEMA_SAMPLE = (
    '{"type": "object", "required": ["id", "title"], '
    '"properties": {"id": {"type": "integer"}, "title": {"type": "string"}}}'
)
_MATCH_LABELS: dict[str, str] = {
    Match.EQUALS.value: later("is exactly"),
    Match.CONTAINS.value: later("contains"),
    Match.STARTS_WITH.value: later("starts with"),
    Match.ENDS_WITH.value: later("ends with"),
    Match.REGEX.value: later("matches the pattern"),
    Match.AT_LEAST.value: later("is at least"),
    Match.AT_MOST.value: later("is at most"),
}
PLACES_HINT = later(
    "A place is status, time, size, url, header.<name>, cookie.<name>, body "
    "or body.<field>, such as body.token or body.items[0].id."
)


def parse_pairs(text: str, mark: str) -> tuple[dict[str, str], str]:
    """Lines written ``name<mark>value`` as a mapping, and the first bad line."""
    pairs: dict[str, str] = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        name, found, value = line.partition(mark)
        if not found or not name.strip():
            return {}, line.strip()
        pairs[name.strip()] = value.strip()
    return pairs, ""


def format_pairs(pairs: Any, mark: str) -> str:
    """A mapping as the lines ``parse_pairs`` reads."""
    if not isinstance(pairs, dict):
        return ""
    return "\n".join(f"{name}{mark}{value}" for name, value in pairs.items())


def body_text(body: Any) -> str:
    """A request's body as it is shown in its box."""
    if body is None:
        return ""
    return body if isinstance(body, str) else json.dumps(body, indent=2)


def parse_body(text: str) -> Any:
    """What is kept for a body typed into its box.

    JSON is kept as its lists and mappings, so the card file stays readable.
    Anything else is kept as the text it is, a body with an unquoted
    ``{{placeholder}}`` in it included: it is sent as written.
    """
    if not text.strip():
        return None
    try:
        parsed = json.loads(text)
    except ValueError:
        return text
    return parsed if isinstance(parsed, (dict, list)) else text


def parse_schema(text: str) -> tuple[Any, str]:
    """A schema typed as JSON, and why it cannot be used; None for nothing typed."""
    if not text.strip():
        return None, ""
    try:
        parsed = json.loads(text)
    except ValueError as error:
        return None, t("The schema is not JSON: {error}", error=error)
    problem = schema_problem(parsed)
    return (None, problem[:1].upper() + problem[1:]) if problem else (parsed, "")


def set_option(step: Step, key: str, value: Any) -> bool:
    """Write one option of a step, or drop it when empty. True when it changed."""
    before = step.options.get(key)
    if value in (None, "", {}):
        step.options.pop(key, None)
    else:
        step.options[key] = value
    return step.options.get(key) != before


def written_request(step: Step) -> tuple[str, str]:
    """The method and address of a request step: its options, else its text."""
    method, url = request_line(step.text) or ("GET", "")
    return (
        str(step.options.get("method") or method).upper(),
        str(step.options.get("url") or url),
    )


def set_answer_check(step: Step, on: bool) -> None:
    """Make an assert step a check on an answer, or a check on a page again."""
    if on:
        step.options = {"check": "status", "expected": "200"}
    elif step.options.get("check") in ANSWER_CHECKS:
        step.options = {}
    step.platform = None


def platform_choices(card: Card) -> dict[str, str]:
    """Where a step can run: as its card, or on a platform that is built."""
    choices = {OWN: t("As the card ({label})", label=PLATFORMS[card.platform].label)}
    return choices | {item.value: PLATFORMS[item].label for item in available()}


def set_platform(step: Step, value: str) -> None:
    """Name the platform a step runs on; ``OWN`` for the card's."""
    step.platform = None if value == OWN else Platform(value)


def _request_form(step: Step, on_change: Callable[[], None]) -> None:
    from nicegui import ui

    def keep(key: str, value: Any) -> None:
        if set_option(step, key, value):
            on_change()

    def keep_pairs(key: str, text: str, mark: str) -> None:
        pairs, bad = parse_pairs(text, mark)
        if bad:
            ui.notify(
                t("Not written name{mark}value: {bad}", mark=mark, bad=bad),
                type="negative",
            )
            return
        keep(key, pairs)

    method, url = written_request(step)
    with ui.row().classes("w-full items-start gap-3 no-wrap"):
        ui.select(
            list(METHODS),
            value=method if method in METHODS else "GET",
            label=t("Method"),
            on_change=lambda event: keep("method", event.value),
        ).props("dense outlined options-dense").style("width: 120px")
        address = ui.input(t("Address"), value=url, placeholder="/api/records")
        address.props("dense outlined").classes("grow")
        address.on("blur", lambda: keep("url", (address.value or "").strip()))
        address.tooltip(
            t(
                "A whole address, or a path starting with / that is added to the "
                "card's start URL."
            )
        )
        status = ui.input(
            t("Expected status"),
            value=str(step.options.get("status") or ""),
            placeholder=t("below 400"),
        ).props("dense outlined")
        status.style("width: 170px").tooltip(
            t(
                "200, a group such as 2xx, several with commas, or any. Empty: "
                "every status below 400 passes."
            )
        )
        status.on("blur", lambda: keep("status", (status.value or "").strip()))
    with ui.row().classes("w-full items-start gap-3 no-wrap"):
        query = ui.textarea(
            t("Query values, one per line: name = value"),
            value=format_pairs(step.options.get("query"), " = "),
            placeholder="genre = Jazz",
        ).props("dense outlined autogrow input-class='s-mono'")
        query.classes("w-1/2").tooltip(
            t(
                "Added to the address after the question mark, with spaces and "
                "other signs written the way an address needs them."
            )
        )
        query.on("blur", lambda: keep_pairs("query", query.value or "", "="))
        headers = ui.textarea(
            t("Headers, one per line"),
            value=format_pairs(step.options.get("headers"), ": "),
            placeholder="Authorization: Bearer {{token}}",
        ).props("dense outlined autogrow input-class='s-mono'")
        headers.classes("w-1/2")
        headers.on("blur", lambda: keep_pairs("headers", headers.value or "", ":"))
    body = ui.textarea(
        t("Body: JSON, or text sent as written"),
        value=body_text(step.options.get("body")),
        placeholder='{"email": "{{email}}", "password": "{{password}}"}',
    ).props("dense outlined autogrow input-class='s-mono'")
    body.classes("w-full")
    body.on("blur", lambda: keep("body", parse_body(body.value or "")))
    save = ui.textarea(
        t("Keep from the answer, one per line: name = place"),
        value=format_pairs(step.options.get("save"), " = "),
        placeholder="token = body.token",
    ).props("dense outlined autogrow input-class='s-mono'")
    save.classes("w-full")
    save.on("blur", lambda: keep_pairs("save", save.value or "", "="))
    ui.label(
        t(
            "{places_hint} A later step uses a kept value as {{{{name}}}}; "
            "one whose name says it is a secret, such as token, is shown "
            "as dots in reports.",
            places_hint=t(PLACES_HINT),
        )
    ).classes("text-xs")


def _answer_form(step: Step, on_change: Callable[[], None]) -> None:
    from nicegui import ui

    def keep(key: str, value: Any) -> None:
        if set_option(step, key, value):
            on_change()

    check = step.options.get("check")
    with ui.row().classes("w-full items-start gap-3 no-wrap"):
        ui.select(
            {key: t(label) for key, label in CHECK_LABELS.items()},
            value=check if check in ANSWER_CHECKS else None,
            label=t("Look at"),
            on_change=lambda event: keep("check", event.value),
        ).props("dense outlined options-dense").style("width: 210px")
        name = ui.input(
            t("Header, or field of the body"),
            value=str(step.options.get("name") or ""),
            placeholder="user.name",
        ).props("dense outlined")
        name.classes("grow").tooltip(
            t(
                "For a header its name. For the body the place of a field, such as "
                "user.name, items[0].id or items.length; empty for the whole body."
            )
        )
        name.on("blur", lambda: keep("name", (name.value or "").strip()))
        name.set_visibility(check in NAMED_CHECKS)
        compare = ui.select(
            {key: t(label) for key, label in _MATCH_LABELS.items()},
            value=step.options.get("match"),
            label=t("Compare"),
            on_change=lambda event: keep("match", event.value),
        ).props("dense outlined options-dense clearable")
        compare.style("width: 190px")
        expected = ui.input(
            t("Expected"),
            value=(
                ""
                if step.options.get("expected") is None
                else str(step.options["expected"])
            ),
            placeholder=t("only has to be there"),
        ).props("dense outlined")
        expected.classes("grow")
        expected.on("blur", lambda: keep("expected", (expected.value or "").strip()))
        for control in (compare, expected):
            control.set_visibility(check != "schema")
    if check == "schema":
        _schema_box(step, keep)
    ui.label(
        t(
            "The check looks at the answer of the request before it. Values are "
            "compared exactly, capital letters included."
        )
    ).classes("text-xs")


def _schema_box(step: Step, keep: Callable[[str, Any], None]) -> None:
    """The JSON Schema a body must fit, typed as JSON."""
    from nicegui import ui

    def leave() -> None:
        parsed, problem = parse_schema(box.value or "")
        if problem:
            ui.notify(problem, type="negative")
            return
        keep("schema", parsed)

    box = ui.textarea(
        t("JSON Schema the body, or the field named above, must fit"),
        value=body_text(step.options.get("schema")),
        placeholder=SCHEMA_SAMPLE,
    ).props("dense outlined autogrow input-class='s-mono'")
    box.classes("w-full").on("blur", leave)


def api_step_form(step: Step, card: Card, on_change: Callable[[], None]) -> None:
    """What a step on the API needs written out, as a form above its options."""
    from nicegui import ui

    on_api = card.platform_of(step) is Platform.API
    if step.type is StepType.REQUEST:
        _request_form(step, on_change)
        return
    if step.type is StepType.ASSERT and (on_api or card.platform is Platform.WEB):

        def choose(event: Any) -> None:
            set_answer_check(step, bool(event.value))
            on_change()

        if card.platform is Platform.WEB:
            ui.switch(
                t("Check the answer of the request before it, not the page"),
                value=step.checks_answer(),
                on_change=choose,
            )
        if on_api:
            _answer_form(step, on_change)
    if not step.is_api() and (card.platform is not Platform.WEB or step.platform):

        def move(event: Any) -> None:
            set_platform(step, event.value)
            on_change()

        ui.select(
            platform_choices(card),
            value=step.platform.value if step.platform else OWN,
            label=t("Runs on"),
            on_change=move,
        ).props("dense outlined options-dense").style("width: 260px").tooltip(
            t(
                "A step in a browser inside an API card names the web platform. "
                "A request, and a check on its answer, always run on the API."
            )
        )
