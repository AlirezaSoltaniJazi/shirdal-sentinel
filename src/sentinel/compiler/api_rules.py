"""Rules that turn a step on the API into its instruction. No AI is involved.

A request is written out in the step's options, or for a simple one in its
text: ``GET /api/records``. A check names what it looks at in the answer.
"""

import re
from typing import Any

from sentinel.engine.api import (
    as_text,
    place_problem,
    schema_problem,
    status_problem,
)
from sentinel.models import (
    ANSWER_CHECKS,
    METHODS,
    AnswerPart,
    Compiled,
    CompiledAction,
    CompiledAnswer,
    CompiledRequest,
    Match,
    Step,
    StepType,
    Verb,
)

_REQUEST_LINE = re.compile(rf"^\s*({'|'.join(METHODS)})\s+(\S+)", re.IGNORECASE)
_TEXTS = ("headers", "query", "form", "save")


def request_line(text: str) -> tuple[str, str] | None:
    """The method and address a step's text starts with, if it does."""
    found = _REQUEST_LINE.match(text)
    return (found.group(1).upper(), found.group(2)) if found else None


def _request(step: Step) -> CompiledRequest:
    options: dict[str, Any] = dict(step.options)
    written = request_line(step.text)
    if written:
        options.setdefault("method", written[0])
        options.setdefault("url", written[1])
    if not str(options.get("url") or "").strip():
        raise ValueError(
            "A request needs an address: write it in the step, such as "
            "GET /api/records, or in the options (url)"
        )
    options["url"] = str(options["url"]).strip()
    if options.get("status") is not None:
        options["status"] = str(options["status"]).strip()
    for key in _TEXTS:
        if isinstance(options.get(key), dict):
            # YAML reads 5 and true as a number and a yes: here they are text.
            options[key] = {
                str(name): as_text(value) for name, value in options[key].items()
            }
    compiled = CompiledRequest.model_validate(options)
    problem = status_problem(compiled.status) if compiled.status else ""
    problems = [problem, *map(place_problem, compiled.save.values())]
    for found in problems:
        if found:
            raise ValueError(found)
    return compiled


def _default_match(part: AnswerPart, named: bool) -> Match:
    """How a check compares when the step does not say."""
    if part in (AnswerPart.TIME, AnswerPart.SIZE):
        return Match.AT_MOST
    if part is AnswerPart.HEADER or (part is AnswerPart.BODY and not named):
        return Match.CONTAINS
    return Match.EQUALS


def _answer(step: Step) -> CompiledAnswer:
    options: dict[str, Any] = dict(step.options)
    if options.get("check") not in ANSWER_CHECKS:
        raise ValueError(
            "A check on an answer says what it looks at, in its options: "
            f"check: {', '.join(part.value for part in AnswerPart)}"
        )
    part = AnswerPart(options["check"])
    name = str(options.get("name") or "").strip()
    options["name"] = name or None
    if options.get("expected") is not None:
        options["expected"] = as_text(options["expected"])
    options.setdefault("match", _default_match(part, bool(name)).value)
    if "schema" in options:
        # In the card it is called what it is; the model cannot call a field so.
        options["json_schema"] = options.pop("schema")
    if part is AnswerPart.SCHEMA:
        problem = schema_problem(options.get("json_schema"))
        if problem:
            raise ValueError(f"A check on the shape needs a schema: {problem}")
    compiled = CompiledAnswer.model_validate(options)
    if part is AnswerPart.HEADER and not name:
        raise ValueError("A check on a header needs the header's name (name)")
    # A header, or a field of the body, can be checked for being there at all.
    may_be_bare = part in (AnswerPart.HEADER, AnswerPart.SCHEMA) or (
        part is AnswerPart.BODY and name
    )
    if compiled.expected is None and not may_be_bare:
        raise ValueError(f"A check on the {part.value} needs an expected value")
    if part is AnswerPart.STATUS and compiled.match is Match.EQUALS:
        problem = status_problem(compiled.expected or "")
        if problem:
            raise ValueError(problem)
    if part in (AnswerPart.TIME, AnswerPart.SIZE):
        unit = "milliseconds" if part is AnswerPart.TIME else "bytes"
        try:
            float(compiled.expected or "")
        except ValueError as error:
            raise ValueError(
                f"A check on the {part.value} needs a number of {unit}"
            ) from error
    return compiled


def build_api_step(step: Step) -> Compiled:
    """The instruction of a step that runs on the API.

    Raises:
        ValueError: When the step is not written out well enough to run.
    """
    if step.type is StepType.REQUEST:
        return _request(step)
    if step.type is StepType.ASSERT:
        return _answer(step)
    if step.type is StepType.ACTION and step.options.get("verb") == Verb.WAIT.value:
        return CompiledAction(verb=Verb.WAIT, value=str(step.options.get("value", 1)))
    raise ValueError(
        f"A step of type {step.type.value} works in a browser: give it the web "
        "platform (platform: web). On the API a step is a request, a check on "
        "its answer, or a wait"
    )
