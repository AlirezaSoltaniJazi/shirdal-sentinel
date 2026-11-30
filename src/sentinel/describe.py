"""Plain-language summaries of compiled steps, for reports and the web app."""

from sentinel.accessibility import standard_label
from sentinel.models import (
    BROWSER_VALUE_VERBS,
    AnswerPart,
    Check,
    Compiled,
    CompiledAccessibility,
    CompiledAction,
    CompiledAnswer,
    CompiledAssert,
    CompiledExtract,
    CompiledNavigate,
    CompiledRequest,
    Impact,
    Match,
    Step,
    StepType,
    Target,
    Verb,
)

_VERB_PHRASES: dict[Verb, str] = {
    Verb.CLICK: "Click",
    Verb.DOUBLE_CLICK: "Double-click",
    Verb.FILL: "Type into",
    Verb.TYPE: "Type key by key into",
    Verb.CLEAR: "Clear",
    Verb.PRESS: "Press a key on",
    Verb.SELECT: "Choose an option in",
    Verb.CHECK: "Tick",
    Verb.UNCHECK: "Untick",
    Verb.HOVER: "Hover over",
    Verb.FOCUS: "Focus",
    Verb.SCROLL_TO: "Scroll to",
    Verb.WAIT: "Wait",
}
# What an action on the whole browser does, for the verbs that take no element.
_BROWSER_PHRASES: dict[Verb, str] = {
    Verb.RELOAD: "Refresh the page",
    Verb.HARD_RELOAD: "Refresh the page without the browser's cache",
    Verb.SET_COOKIE: "Give the site the cookie",
    Verb.SET_STORAGE: "Put into the site's local storage:",
    Verb.SET_SESSION_STORAGE: "Put into the site's session storage:",
    Verb.SET_HEADER: "Send with every request of the browser the header",
}
_PART_PHRASES: dict[AnswerPart, str] = {
    AnswerPart.STATUS: "The status of the answer",
    AnswerPart.HEADER: "The header",
    AnswerPart.BODY: "The body of the answer",
    AnswerPart.TIME: "The time the answer took, in milliseconds,",
    AnswerPart.SIZE: "The size of the answer's body, in bytes,",
    AnswerPart.SCHEMA: "The body of the answer",
}
_MATCH_PHRASES: dict[Match, str] = {
    Match.CONTAINS: "contains",
    Match.EQUALS: "is exactly",
    Match.REGEX: "matches the pattern",
    Match.STARTS_WITH: "starts with",
    Match.ENDS_WITH: "ends with",
    Match.AT_LEAST: "is at least",
    Match.AT_MOST: "is at most",
}
STEP_STATES = ("ready", "review", "stale", "rule")


def target_name(target: Target | None) -> str:
    """How to refer to a target in a sentence."""
    if target is None:
        return "the page"
    return target.description or target.primary.describe()


def _browser_action(compiled: CompiledAction) -> str | None:
    """What an action on the whole browser does; None for an action on an element."""
    value = (compiled.value or "").strip()
    if compiled.verb in BROWSER_VALUE_VERBS:
        return f"{_BROWSER_PHRASES[compiled.verb]} {value.partition('=')[0].strip()}"
    if compiled.verb is Verb.CLEAR_COOKIES:
        return f"Clear the cookie {value}" if value else "Clear every cookie"
    if compiled.verb is Verb.NETWORK:
        return f"Connection: {value}"
    if compiled.verb is Verb.WAIT_UNTIL:
        return f"Wait until {target_name(compiled.target)} is {value or 'visible'}"
    if compiled.verb is Verb.SWIPE:
        where = f" inside {target_name(compiled.target)}" if compiled.target else ""
        return f"Swipe {value}{where}"
    if compiled.verb is Verb.LONG_PRESS:
        return f"Hold a finger on {target_name(compiled.target)}"
    return _BROWSER_PHRASES.get(compiled.verb)


def _action(compiled: CompiledAction) -> str:
    about_browser = _browser_action(compiled)
    if about_browser is not None:
        return about_browser
    name = target_name(compiled.target)
    if compiled.verb is Verb.FILL:
        ending = ", then press Enter" if compiled.submit else ""
        return f'Type "{compiled.value}" into {name}{ending}'
    if compiled.verb is Verb.TYPE:
        return f'Type "{compiled.value}" key by key, starting in {name}'
    if compiled.verb is Verb.PRESS:
        where = f" on {name}" if compiled.target else ""
        return f"Press {compiled.value or 'Enter'}{where}"
    if compiled.verb is Verb.SELECT:
        return f'Choose "{compiled.value}" in {name}'
    if compiled.verb is Verb.WAIT:
        return f"Wait {compiled.value} seconds"
    if compiled.verb is Verb.CHECK and compiled.value:
        return f'Set {name} to "{compiled.value}" (Yes ticks it, No unticks it)'
    return f"{_VERB_PHRASES[compiled.verb]} {name}"


def _assert(compiled: CompiledAssert) -> str:
    name = target_name(compiled.target)
    no = "not " if compiled.negate else ""
    comparison = f'{_MATCH_PHRASES[compiled.match]} "{compiled.expected}"'
    match compiled.check:
        case Check.URL | Check.TITLE:
            return f"The page {compiled.check.value} {no}{comparison}"
        case Check.TEXT:
            return f"The text of {name} {no}{comparison}"
        case Check.VALUE:
            return f"The value of {name} {no}{comparison}"
        case Check.EACH_TEXT:
            scope = (
                f"Each of the first {compiled.first}"
                if compiled.first
                else "Every one of"
            )
            return f"{scope} {name} {no}{comparison}"
        case Check.COUNT:
            mode = (
                compiled.match if compiled.match is not Match.CONTAINS else Match.EQUALS
            )
            return (
                f'The number of {name} {no}{_MATCH_PHRASES[mode]} {compiled.expected}'
            )
        case Check.ATTRIBUTE:
            return f'Attribute "{compiled.name}" of {name} {no}{comparison}'
        case Check.CSS:
            return f'CSS "{compiled.name}" of {name} {no}{comparison}'
        case Check.BACKGROUND_IMAGE:
            verb = "has no" if compiled.negate else "has a"
            return _sentence(f"{name} {verb} background image")
        case _:
            return _sentence(f"{name} is {no}{compiled.check.value}")


def _request(compiled: CompiledRequest) -> str:
    text = f"Send {compiled.method} {compiled.url}"
    if compiled.status:
        text += f", expecting status {compiled.status}"
    if compiled.save:
        text += f", and keep {', '.join(compiled.save)}"
    return text


def _answer(compiled: CompiledAnswer) -> str:
    what = _PART_PHRASES[compiled.check]
    if compiled.name and compiled.check is AnswerPart.HEADER:
        what = f'{what} "{compiled.name}"'
    elif compiled.name and compiled.check in (AnswerPart.BODY, AnswerPart.SCHEMA):
        what = f'The field "{compiled.name}" of the answer'
    no = "not " if compiled.negate else ""
    if compiled.check is AnswerPart.SCHEMA:
        return f"{what} {'does not fit' if compiled.negate else 'fits'} its schema"
    if compiled.expected is None:
        return f"{what} is {no}there"
    return f'{what} {no}{_MATCH_PHRASES[compiled.match]} "{compiled.expected}"'


def _sentence(text: str) -> str:
    """Capitalise the first letter only, leaving names inside the text alone."""
    return text[:1].upper() + text[1:]


def _accessibility(compiled: CompiledAccessibility) -> str:
    standard = standard_label(compiled.standard)
    where = f" inside {compiled.scope}" if compiled.scope else ""
    level = (
        "any violation"
        if compiled.fail_on is Impact.MINOR
        else f"{compiled.fail_on.value} or worse"
    )
    return f"Accessibility scan{where}: {standard}, fails on {level}"


def _extract(compiled: CompiledExtract) -> str:
    everything = "every field" if compiled.what == "fields" else "every column"
    what = ", ".join(compiled.columns or compiled.cells) or everything
    pages = ", following the next-page button" if compiled.next_page else ""
    name = target_name(compiled.target)
    return f"Save {what} of {name} to {compiled.file}{pages}"


def describe_compiled(compiled: Compiled) -> str:
    """One sentence saying exactly what a compiled step will do."""
    match compiled:
        case CompiledNavigate():
            return f"Open {compiled.url or 'the app'}"
        case CompiledAction():
            return _action(compiled)
        case CompiledAssert():
            check = _assert(compiled)
            if compiled.skip_rest:
                return f"Skip the steps after this one when: {check}"
            return check
        case CompiledAccessibility():
            return _accessibility(compiled)
        case CompiledExtract():
            return _extract(compiled)
        case CompiledRequest():
            return _request(compiled)
        case CompiledAnswer():
            check = _answer(compiled)
            if compiled.skip_rest:
                return f"Skip the steps after this one when: {check}"
            return check
    return ""


def describe_step(step: Step) -> str:
    """What a compiled step will do, and whether a failure of it stops the run."""
    text = describe_compiled(step.compiled) if step.compiled is not None else ""
    return (
        f"{text} · soft check: the run goes on if it fails" if step.is_soft() else text
    )


def step_state(step: Step) -> str:
    """Where a step stands: ``ready``, ``review``, ``stale`` or ``rule``.

    ``rule`` steps need no AI and are worked out fresh on every run.
    """
    if not step.is_stale():
        return "review" if step.meta and step.meta.needs_review else "ready"
    if not step.needs_ai():
        return "rule"
    return "stale"


def default_text(step_type: StepType) -> str:
    """Placeholder example shown for an empty step of each type."""
    return {
        StepType.NAVIGATE: "open example.com",
        StepType.ACTION: "search Box",
        StepType.ASSERT: "top 5 record titles should contain box",
        StepType.ACCESSIBILITY: "page has no serious accessibility problems",
        StepType.EXTRACT: "save the name and price of every record to records.csv",
        StepType.REQUEST: "GET /api/records?genre=Jazz",
    }[step_type]
