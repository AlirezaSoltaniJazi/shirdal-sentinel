"""Accessibility scans a run makes by itself, between the steps of a card."""

from urllib.parse import urlsplit

from sentinel.accessibility import standard_label
from sentinel.engine.axe import (
    detail,
    failing,
    name_worst,
    node_target,
    scan_page,
    worst_first,
)
from sentinel.engine.driver import BrowserDriver
from sentinel.engine.executor import Outcome
from sentinel.models import (
    AccessibilityWatch,
    Compiled,
    CompiledAction,
    CompiledNavigate,
    Impact,
    Locator,
    Strategy,
    Verb,
)
from sentinel.results import Status

# Actions that leave the page as it is, so there is nothing new to scan.
_IDLE_VERBS = frozenset({Verb.WAIT, Verb.HOVER, Verb.FOCUS, Verb.SCROLL_TO})
_HEADINGS = Locator(strategy=Strategy.CSS, value="h1, h2, [role=heading]")
_HEADINGS_READ = 8
Look = tuple[str, str, tuple[str, ...]]  # address, title, first headings


def _page_key(url: str) -> str:
    """An address without its query and fragment: what counts as one page."""
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}{parts.path}"


def _plural(count: int, word: str) -> str:
    return f"{count} {word}{'s' if count != 1 else ''}"


def acts(compiled: Compiled) -> bool:
    """True for a step that does something to the page, so it may look different."""
    if isinstance(compiled, CompiledAction):
        return compiled.verb not in _IDLE_VERBS
    return isinstance(compiled, CompiledNavigate)


def look_of(driver: BrowserDriver) -> Look:
    """What tells one page from the next: its address, title and headings."""
    headings = driver.read(_HEADINGS, "text", limit=_HEADINGS_READ)
    return driver.url(), driver.title(), tuple(headings)


class AccessibilityWatcher:
    """Scans pages while a card runs and reports each problem once per run.

    A problem is one rule broken by one element. A page seen again, for the
    next data row say, is scanned again, but only what is new is reported.

    A page counts as new when its address, its title or its headings changed.
    That is looked at after every step, not only after a click: the next page
    often arrives a moment later, while a check is already waiting for it, and
    an app that keeps one address for all its screens still changes its headings.
    """

    def __init__(self, watch: AccessibilityWatch) -> None:
        self._watch = watch
        self._seen: set[tuple[str, str]] = set()
        self._pages: set[str] = set()
        self._scanned: Look | None = None

    @property
    def standard(self) -> str:
        """The standard the scans check against, in words."""
        return standard_label(self._watch.standard)

    @property
    def label(self) -> str:
        """What a scan's title says it checked against."""
        return self.standard

    def after(self, driver: BrowserDriver, compiled: Compiled) -> Outcome | None:
        """Scan the page a passed step left behind, when there is a reason to.

        None when the page is the one scanned last, or when the scan showed
        nothing that is not reported yet.
        """
        acted = acts(compiled)
        every_step = self._watch.scan == "steps" and acted
        if not every_step and look_of(driver) == self._scanned:
            return None
        if not acted:
            # A check passes as soon as what it looks for is there, which can
            # be before the rest of the new page is. An action has waited already.
            driver.settle()
        return self._scan(driver)

    def _scan(self, driver: BrowserDriver) -> Outcome | None:
        url = driver.url()
        found = scan_page(
            driver, self._watch.standard, None, self._watch.disabled_rules
        )
        self._scanned = look_of(driver)
        if found.error:
            # A page that cannot be scanned, such as one that is still changing,
            # is reported but does not fail the card's own steps.
            return Outcome(message=f"This page could not be scanned. {found.error}")
        details = []
        for violation in found.violations:
            rule = violation.get("id", "")
            fresh = [
                node
                for node in violation.get("nodes", [])
                if (rule, node_target(node)) not in self._seen
            ]
            self._seen.update((rule, node_target(node)) for node in fresh)
            if fresh:
                details.append(detail(violation, fresh))
        page = _page_key(url)
        first_visit = page not in self._pages
        self._pages.add(page)
        if not details and not first_visit:
            return None
        return self._judge(worst_first(details))

    def _judge(self, details: list[dict[str, object]]) -> Outcome:
        fail_on = self._watch.fail_on
        level = "" if fail_on is Impact.MINOR else f" of impact {fail_on.value}+"
        outcome = Outcome(
            expected=f"no {self.standard} problems{level}",
            actual=_plural(len(details), "problem"),
            details=details,
        )
        if not details:
            outcome.message = f"No {self.standard} problems found on this page."
            return outcome
        found = (
            f"{_plural(len(details), 'accessibility problem')}: {name_worst(details)}"
        )
        bad = failing(details, fail_on)
        if self._watch.report_only:
            outcome.message = (
                f"{found}. Reported only: this card does not fail on them."
            )
        elif bad:
            outcome.status = Status.FAILED
            outcome.message = found
        else:
            outcome.message = (
                f"{found}. None is {fail_on.value} or worse, so the run does not fail."
            )
        return outcome
