"""Runs one compiled step against the browser. No AI is involved here."""

import re
import time
from pathlib import Path
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from sentinel.accessibility import STANDARDS
from sentinel.config import NETWORKS
from sentinel.engine.axe import detail, failing, name_worst, scan_page, worst_first
from sentinel.engine.driver import BrowserDriver, DriverResult
from sentinel.engine.extract import (
    Table,
    add_to,
    keep_fields,
    leave_out,
    pick_columns,
    read_back,
    read_fields,
    read_table,
    record_rules,
    safe_file_name,
    to_bytes,
)
from sentinel.engine.locators import Learned, Resolution, relearn, resolve
from sentinel.models import (
    ABSENCE_CHECKS,
    BROWSER_VALUE_VERBS,
    PAGE_CHECKS,
    WAIT_STATES,
    Check,
    Compiled,
    CompiledAccessibility,
    CompiledAction,
    CompiledAssert,
    CompiledExtract,
    CompiledNavigate,
    Locator,
    Match,
    Strategy,
    Target,
    Verb,
)
from sentinel.results import Status

_STATE_CHECKS: dict[Check, tuple[str, bool]] = {
    Check.VISIBLE: ("visible", True),
    Check.HIDDEN: ("visible", False),
    Check.ENABLED: ("enabled", True),
    Check.DISABLED: ("enabled", False),
    Check.CHECKED: ("checked", True),
    Check.UNCHECKED: ("checked", False),
    Check.FOCUSED: ("focused", True),
}
ACCESSIBILITY_STANDARDS: tuple[str, ...] = tuple(STANDARDS)


# How long an optional step waits for its element before it is left out, and
# how long a skip check waits for what it looks for before the run goes on.
_OPTIONAL_WAIT_MS = 5000


@dataclass
class Outcome:
    """Result of executing one compiled step."""

    status: Status = Status.PASSED
    message: str = ""
    expected: str | None = None
    actual: str | None = None
    healed: bool = False
    target_missing: bool = False
    details: list[dict[str, Any]] = field(default_factory=list)
    # When a fallback found the element: which one, and the relearned locators.
    found_by: str = ""
    repair: Learned | None = None
    file: str = ""  # name of the file an extract step saved
    skip_rest: bool = False  # a skip check held: the steps after it are skipped
    # What a request step kept from its answer for the steps that follow.
    saved: dict[str, str] = field(default_factory=dict)
    # A request and its answer, for the report; None for every other step.
    exchange: dict[str, Any] | None = None
    # Values seen while the step ran that no report may show, such as a token.
    hidden: list[str] = field(default_factory=list)
    # How long the step took to find its element, and the locator that found
    # it; None for a step that looks for none.
    found_ms: float | None = None
    found_with: str = ""

    @property
    def passed(self) -> bool:
        """True when the step did what it should."""
        return self.status is Status.PASSED


def compare(actual: str, expected: str, mode: Match, ignore_case: bool) -> bool:
    """Compare one actual value with the expected one."""
    if mode in (Match.AT_LEAST, Match.AT_MOST):
        try:
            left, right = float(actual), float(expected)
        except ValueError:
            return False
        return left >= right if mode is Match.AT_LEAST else left <= right
    if mode is Match.REGEX:
        try:
            flags = re.IGNORECASE if ignore_case else 0
            return re.search(expected, actual, flags) is not None
        except re.error:
            return False
    left, right = actual.strip(), expected.strip()
    if ignore_case:
        left, right = left.casefold(), right.casefold()
    match mode:
        case Match.EQUALS:
            return left == right
        case Match.STARTS_WITH:
            return left.startswith(right)
        case Match.ENDS_WITH:
            return left.endswith(right)
        case _:
            return right in left


def _poll(probe: Callable[[], tuple[bool, str]], timeout_ms: int) -> tuple[bool, str]:
    """Retry a check until it holds or the timeout passes; returns the last actual."""
    deadline = time.monotonic() + timeout_ms / 1000
    while True:
        ok, actual = probe()
        if ok or time.monotonic() >= deadline:
            return ok, actual
        time.sleep(0.15)


def _missing(target: Target, tried: list[str]) -> Outcome:
    what = target.description or target.primary.describe()
    return Outcome(
        status=Status.FAILED,
        message=f"Could not find {what} (tried: {', '.join(tried)})",
        target_missing=True,
    )


def _healed_note(target: Target, used: Locator) -> str:
    return (
        f"Primary locator {target.primary.describe()} no longer matches; "
        f"used fallback {used.describe()}"
    )


def _note_found(outcome: Outcome, found: Resolution) -> None:
    """Keep how long finding the element took, and what found it."""
    if found.locator is not None:
        outcome.found_ms = round(found.took_ms, 1)
        outcome.found_with = found.locator.describe()


def _note_fallback(
    driver: BrowserDriver,
    outcome: Outcome,
    target: Target,
    used: Locator,
    order: tuple[Strategy, ...] | None,
) -> None:
    """Mark a step as healed and, when asked, relearn the element's locators.

    This runs before the step acts, while the element is still on the page.
    """
    outcome.healed = True
    outcome.message = _healed_note(target, used)
    outcome.found_by = used.describe()
    if order is not None:
        outcome.repair = relearn(driver, target, used, order)


def _why_not_opened(error: str) -> str:
    """The browser's error, with a plain reason in front when it is a known one."""
    if "CONNECTION_REFUSED" in error:
        return f"nothing is answering at that address. Is the site running? ({error})"
    return error


def _navigate(driver: BrowserDriver, compiled: CompiledNavigate) -> Outcome:
    result = driver.goto(compiled.url)
    if not result.success:
        reason = _why_not_opened(result.error or "")
        return Outcome(
            status=Status.FAILED,
            message=f"Could not open {compiled.url or 'the app'}: {reason}",
        )
    return Outcome(message=f"Opened {compiled.url or 'the app'}")


def _hand_over(driver: BrowserDriver, compiled: CompiledAction, site: str) -> Outcome:
    """Give the browser a value written ``name=value``: a cookie, an entry of
    its storage, or a header for every request."""
    name, mark, value = (compiled.value or "").partition("=")
    name = name.strip()
    what = compiled.verb.value.removeprefix("set_").replace("_", " ")
    if not name or not mark:
        return Outcome(
            status=Status.ERROR,
            message=f"A {what} is written name=value, such as session={{{{token}}}}",
        )
    if compiled.verb is Verb.SET_HEADER:
        result = driver.set_header(name, value.strip())
        done = f"Every request of the browser now carries the header {name}"
    else:
        # A cookie and a storage entry belong to a site: the one that is
        # open, or before any page is open the one the card starts at.
        page = driver.url()
        site = page if page.startswith(("http://", "https://")) else site
        if not site.startswith(("http://", "https://")):
            return Outcome(
                status=Status.ERROR,
                message=f"A {what} belongs to a site: open a page first, or "
                "give the card a start URL",
            )
        if compiled.verb is Verb.SET_COOKIE:
            ok = driver.set_cookie(name, value, site)
            result = DriverResult(ok, None if ok else "the browser refused it")
        else:
            kept = compiled.verb is Verb.SET_SESSION_STORAGE
            result = driver.set_storage(name, value, site, session=kept)
        done = f"Set the {what} {name}"
    if not result.success:
        return Outcome(
            status=Status.FAILED, message=f"Could not set the {what}: {result.error}"
        )
    return Outcome(message=done)


def _page_action(
    driver: BrowserDriver, compiled: CompiledAction, site: str = ""
) -> Outcome | None:
    """Do an action that is about the whole browser; None for any other action."""
    value = (compiled.value or "").strip()
    if compiled.verb in BROWSER_VALUE_VERBS:
        return _hand_over(driver, compiled, site)
    match compiled.verb:
        case Verb.RELOAD | Verb.HARD_RELOAD:
            hard = compiled.verb is Verb.HARD_RELOAD
            result = driver.reload(hard=hard)
            done = "Reloaded the page" + (
                " without the browser's cache" if hard else ""
            )
        case Verb.CLEAR_COOKIES:
            result = driver.clear_cookies(value)
            done = f"Cleared the cookie '{value}'" if value else "Cleared every cookie"
        case Verb.NETWORK:
            network = NETWORKS.get(value.lower())
            if network is None:
                return Outcome(
                    status=Status.ERROR,
                    message=f"Unknown connection '{value}'. Use one of: "
                    f"{', '.join(NETWORKS)}",
                )
            result = driver.set_network(network)
            done = f"Connection: {network.label}"
        case _:
            return None
    if not result.success:
        what = compiled.verb.value.replace("_", " ")
        return Outcome(status=Status.FAILED, message=f"{what} failed: {result.error}")
    return Outcome(message=done)


def _wait_until(
    driver: BrowserDriver, compiled: CompiledAction, timeout_ms: int
) -> Outcome:
    """Wait until an element is visible, hidden, enabled or disabled."""
    state = (compiled.value or WAIT_STATES[0]).strip().lower()
    target = compiled.target
    if state not in WAIT_STATES or target is None:
        problem = (
            "'wait until' needs an element"
            if target is None
            else f"'wait until' cannot wait for '{state}'. Use one of: "
            f"{', '.join(WAIT_STATES)}"
        )
        return Outcome(status=Status.ERROR, message=problem)
    what, wanted = _STATE_CHECKS[Check(state)]
    started = time.monotonic()
    locator = target.primary
    if state != "hidden":
        # Something that is not there yet is waited for like any other element.
        found = resolve(driver, target, timeout_ms)
        if not found.found or found.locator is None:
            return _missing(target, found.tried)
        locator = found.locator
    left = max(timeout_ms - int((time.monotonic() - started) * 1000), 0)
    held, _ = _poll(lambda: (driver.state(locator, what) is wanted, state), left)
    waited = time.monotonic() - started
    name = target.description or target.primary.describe()
    if not held:
        return Outcome(
            status=Status.FAILED,
            message=f"Waited {waited:.1f} s, but {name} was still not {state}",
        )
    return Outcome(message=f"Waited {waited:.1f} s until {name} was {state}")


def _action(
    driver: BrowserDriver,
    compiled: CompiledAction,
    timeout_ms: int,
    order: tuple[Strategy, ...] | None,
    site: str = "",
) -> Outcome:
    about_page = _page_action(driver, compiled, site)
    if about_page is not None:
        if about_page.passed and compiled.verb not in BROWSER_VALUE_VERBS:
            driver.settle()
        return about_page
    if compiled.verb is Verb.WAIT_UNTIL:
        return _wait_until(driver, compiled, timeout_ms)
    outcome = Outcome()
    locator: Locator | None = None
    if compiled.target is not None:
        patience = (
            min(timeout_ms, _OPTIONAL_WAIT_MS) if compiled.optional else timeout_ms
        )
        # Something that may be missing is not searched the whole screen for.
        found = resolve(driver, compiled.target, patience, not compiled.optional)
        if not found.found and compiled.optional:
            what = compiled.target.description or compiled.target.primary.describe()
            return Outcome(message=f"Left out: {what} is not on the page")
        if not found.found:
            return _missing(compiled.target, found.tried)
        locator = found.locator
        _note_found(outcome, found)
        if found.used_fallback and locator is not None:
            _note_fallback(driver, outcome, compiled.target, locator, order)
    result = driver.perform(compiled.verb, locator, compiled.value, timeout_ms)
    if result.success and compiled.submit and compiled.verb is Verb.FILL:
        # Enter goes to the keyboard, not to the field looked up again: typing
        # leaves the field focused, and some pages change a field's label once
        # it has text in it, so a second lookup can miss the field it just filled.
        result = driver.perform(Verb.PRESS, None, "Enter", timeout_ms)
    if not result.success:
        outcome.status = Status.FAILED
        outcome.message = f"{compiled.verb.value} failed: {result.error}"
        return outcome
    driver.settle()
    return outcome


def _expectation(compiled: CompiledAssert) -> str:
    parts = ["not"] if compiled.negate else []
    parts.append(compiled.check.value)
    if compiled.name:
        parts.append(compiled.name)
    if compiled.expected is not None:
        parts.append(f"{compiled.match.value} '{compiled.expected}'")
    if compiled.first:
        parts.append(f"(first {compiled.first})")
    return " ".join(parts)


def _probe(
    driver: BrowserDriver, compiled: CompiledAssert, locator: Locator | None
) -> tuple[bool, str]:
    """Evaluate an assertion once; returns (holds, description of what was seen)."""
    check = compiled.check
    expected = compiled.expected or ""

    def same(actual: str) -> bool:
        return compare(actual, expected, compiled.match, compiled.ignore_case)

    if check is Check.URL:
        return same(driver.url()), driver.url()
    if check is Check.TITLE:
        return same(driver.title()), driver.title()
    if locator is None:
        return False, "no target"
    if check in _STATE_CHECKS:
        what, wanted = _STATE_CHECKS[check]
        actual = driver.state(locator, what)
        return actual is wanted, what if actual else f"not {what}"
    if check is Check.COUNT:
        number = driver.count(locator)
        mode = compiled.match if compiled.match is not Match.CONTAINS else Match.EQUALS
        return compare(str(number), expected, mode, False), str(number)
    if check is Check.EACH_TEXT:
        texts = driver.read(locator, "text", limit=compiled.first or 200)
        if not texts or (compiled.first and len(texts) < compiled.first):
            return False, f"only {len(texts)} elements: {texts}"
        return all(same(text) for text in texts), str(texts)
    if check is Check.BACKGROUND_IMAGE:
        values = driver.read(locator, "css", "background-image", limit=1)
        actual = values[0] if values else ""
        return "url(" in actual, actual or "none"
    what, name = {
        Check.TEXT: ("text", None),
        Check.VALUE: ("value", None),
        Check.ATTRIBUTE: ("attribute", compiled.name),
        Check.CSS: ("css", compiled.name),
    }[check]
    values = driver.read(locator, what, name, limit=1)
    if not values:
        return False, "element not found"
    return same(values[0]), values[0]


def _assert(
    driver: BrowserDriver,
    compiled: CompiledAssert,
    timeout_ms: int,
    order: tuple[Strategy, ...] | None,
) -> Outcome:
    outcome = Outcome(expected=_expectation(compiled))
    locator: Locator | None = None
    target = compiled.target
    if compiled.skip_rest:
        timeout_ms = min(timeout_ms, _OPTIONAL_WAIT_MS)
    if compiled.check not in PAGE_CHECKS:
        if target is None:
            return Outcome(status=Status.ERROR, message="This check needs a target")
        locator = target.primary
        if compiled.check not in ABSENCE_CHECKS and not compiled.negate:
            found = resolve(driver, target, timeout_ms, not compiled.skip_rest)
            if not found.found and compiled.skip_rest:
                return skip_or_go_on(outcome, False, "element not found")
            if not found.found:
                missing = _missing(target, found.tried)
                missing.expected = outcome.expected
                return missing
            locator = found.locator
            _note_found(outcome, found)
            if found.used_fallback and locator is not None:
                _note_fallback(driver, outcome, target, locator, order)

    def probe() -> tuple[bool, str]:
        holds, seen = _probe(driver, compiled, locator)
        return holds != compiled.negate, seen

    ok, actual = _poll(probe, timeout_ms)
    if compiled.skip_rest:
        return skip_or_go_on(outcome, ok, actual)
    outcome.actual = actual
    if not ok:
        outcome.status = Status.FAILED
        outcome.message = f"Expected {outcome.expected}, but got: {actual}"
    return outcome


def skip_or_go_on(outcome: Outcome, holds: bool, actual: str) -> Outcome:
    """The result of a skip check: skip what follows when it holds, else go on."""
    outcome.actual = actual
    if holds:
        outcome.status = Status.SKIPPED
        outcome.skip_rest = True
        outcome.message = (
            f"Already done: this check holds (got: {actual}). "
            "The steps after it are skipped."
        )
    else:
        outcome.message = f"Not done yet (got: {actual}), so the run goes on."
    return outcome


def _accessibility(driver: BrowserDriver, compiled: CompiledAccessibility) -> Outcome:
    found = scan_page(
        driver, compiled.standard, compiled.scope, compiled.disabled_rules
    )
    if found.error:
        return Outcome(status=Status.ERROR, message=found.error)
    details = worst_first(
        [
            detail(violation, violation.get("nodes", []))
            for violation in found.violations
        ]
    )
    bad = failing(details, compiled.fail_on)
    outcome = Outcome(
        expected=(
            f"no {compiled.standard} violations of impact {compiled.fail_on.value}+"
        ),
        actual=f"{len(bad)} violations",
        details=details,
    )
    if bad:
        outcome.status = Status.FAILED
        outcome.message = f"{len(bad)} accessibility violations: {name_worst(bad)}"
    return outcome


def _read_rows(
    driver: BrowserDriver, compiled: CompiledExtract, locator: Locator, timeout_ms: int
) -> tuple[Table, list[str], list[str], str]:
    """Read what an extract step saves: the rows, the column keys to keep, the
    names to give them (none: the page's own headers) and what went wrong."""
    if compiled.what == "fields":
        table = read_fields(driver, locator)
        problem = table.problem or keep_fields(table, compiled.columns)
        return table, ["p1", "p2"], [], problem
    next_page = compiled.next_page.primary if compiled.next_page else None
    if compiled.what == "records":
        rules = record_rules(compiled.row, compiled.cells, compiled.key)
        table = read_table(driver, locator, next_page, timeout_ms, rules)
        return table, list(compiled.cells), [], table.problem
    table = read_table(driver, locator, next_page, timeout_ms)
    keys, problem = pick_columns(table, compiled.columns)
    return table, keys, compiled.columns, table.problem or problem


def _record_rules(
    compiled: CompiledExtract, table: Table, save_dirs: tuple[Path, ...], name: str
) -> str:
    """Leave out the records the step's rules exclude and, when asked, add the
    ones this run saved before. Returns what to say about it."""
    if compiled.what != "records":
        return ""
    removed = leave_out(table, compiled.drop_if, compiled.at_most)
    note = ""
    if compiled.append and save_dirs:
        # The first folder is this run's own, so a new run starts afresh.
        earlier = read_back(save_dirs[0] / name)
        new = add_to(earlier, table, compiled.key)
        if earlier:
            note = f", {new} of them new in this step"
    if removed:
        note += f". Left out by the rules: {removed}"
    return note


def _extract(
    driver: BrowserDriver,
    compiled: CompiledExtract,
    timeout_ms: int,
    order: tuple[Strategy, ...] | None,
    save_dirs: tuple[Path, ...],
) -> Outcome:
    outcome = Outcome()
    found = resolve(driver, compiled.target, timeout_ms)
    if not found.found or found.locator is None:
        return _missing(compiled.target, found.tried)
    _note_found(outcome, found)
    if found.used_fallback:
        _note_fallback(driver, outcome, compiled.target, found.locator, order)
    if not driver.state(found.locator, "visible"):
        # A hidden form or table still has fields and rows, but they are not
        # what the page shows, so saving them would record something untrue.
        what = compiled.target.description or "the element"
        outcome.status = Status.FAILED
        outcome.message = f"Could not save {what}: it is not shown on the page"
        return outcome
    deadline = time.monotonic() + timeout_ms / 1000
    while True:
        table, keys, names, problem = _read_rows(
            driver, compiled, found.locator, timeout_ms
        )
        # A page that is still loading shows an empty form or table for a
        # moment: look again until something is there or the time is up.
        if table.rows or compiled.allow_empty or time.monotonic() >= deadline:
            break
        time.sleep(0.5)
    if not problem and not table.rows and not compiled.allow_empty:
        problem = "it has no rows"
    name = safe_file_name(compiled.file)
    if problem:
        what = compiled.target.description or "the table"
        outcome.status = Status.FAILED
        outcome.message = f"Could not save {what}: {problem}"
        return outcome
    extra = _record_rules(compiled, table, save_dirs, name)
    content = to_bytes(table, keys, names, name)
    try:
        for folder in save_dirs:
            folder.mkdir(parents=True, exist_ok=True)
            (folder / name).write_bytes(content)
    except OSError as error:
        outcome.status = Status.ERROR
        outcome.message = f"Could not write {name}: {error}"
        return outcome
    count = len(table.rows)
    outcome.file = name if save_dirs else ""
    outcome.actual = f"{count} {'fields' if compiled.what == 'fields' else 'rows'}"
    where = f"to {save_dirs[-1] / name}" if save_dirs else "(no folder to save in)"
    unit = "field" if compiled.what == "fields" else "row"
    note = f"Saved {count} {unit}{'s' if count != 1 else ''} {where}"
    if table.pages > 1:
        note += f", from {table.pages} pages"
    note += extra
    outcome.message = f"{outcome.message}. {note}" if outcome.message else note
    return outcome


def execute(
    driver: BrowserDriver,
    compiled: Compiled,
    timeout_ms: int,
    relearn_order: tuple[Strategy, ...] | None = None,
    save_dirs: tuple[Path, ...] = (),
    site: str = "",
) -> Outcome:
    """Run one compiled step in the browser and report what happened.

    With ``relearn_order``, a step that had to use a fallback locator also
    returns freshly built locators for its element in ``Outcome.repair``.
    An extract step writes its file into every folder of ``save_dirs``.
    ``site`` is the card's start URL: where a cookie or a storage entry goes
    when no page is open yet.
    """
    match compiled:
        case CompiledNavigate():
            return _navigate(driver, compiled)
        case CompiledAction():
            return _action(driver, compiled, timeout_ms, relearn_order, site)
        case CompiledAssert():
            return _assert(driver, compiled, timeout_ms, relearn_order)
        case CompiledAccessibility():
            return _accessibility(driver, compiled)
        case CompiledExtract():
            return _extract(driver, compiled, timeout_ms, relearn_order, save_dirs)
    return Outcome(
        status=Status.ERROR,
        message="This step is about a server's API and cannot run in a browser",
    )
