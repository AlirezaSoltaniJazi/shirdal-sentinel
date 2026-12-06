"""Checking one web page without writing a card: for accessibility, or for
localization in a main language and the languages it is translated into.

The page is checked the way a card's run checks its pages. A card of one
step, made for the check, opens the address in the browser a card would run
in, and the run's own scans look at what the page shows. The card is not
saved, unless it is kept to run again.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlsplit

from sentinel.compiler.compiler import Compiler
from sentinel.config import Settings, for_card
from sentinel.engine.control import RUN, STOP
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.engine.session import Sessions, resolve_headless
from sentinel.models import (
    AccessibilityWatch,
    Card,
    CompiledNavigate,
    Localization,
    SessionConfig,
    Step,
    StepMeta,
    StepType,
)
from sentinel.results import CardResult, Status

CLEAN = ""  # no saved profile: a browser that starts empty
_SCHEME = re.compile(r"^[a-z][a-z0-9+.-]*://", re.IGNORECASE)
# This computer, or one on the local network, is reached over plain http.
_LOCAL = re.compile(r"^(?:localhost\b|\d{1,3}(?:\.\d{1,3}){3}\b|\[)", re.IGNORECASE)


@dataclass
class Found:
    """What one scan of the page found: in one language, for localization.

    ``error`` says why the page could not be looked at; ``details`` holds one
    entry per problem, as a card's run reports them.
    """

    language: str = ""
    details: list[dict[str, Any]] = field(default_factory=list)
    error: str = ""


@dataclass
class PageCheck:
    """What a check of one page found, or why it could not look at all."""

    found: list[Found] = field(default_factory=list)
    error: str = ""
    stopped: bool = False


def address_of(text: str) -> str | None:
    """The full address of what a person typed, or None when it is not one.

    ``example.com/shop`` is read as ``https://example.com/shop``, and
    ``localhost:3000`` or ``192.168.1.20/shop`` as an address over http.
    """
    clean = text.strip()
    if not clean or re.search(r"\s", clean):
        return None
    if not _SCHEME.match(clean):
        host = clean.split("/", 1)[0]
        if "." not in host and not _LOCAL.match(host):
            return None
        clean = ("http://" if _LOCAL.match(host) else "https://") + clean
    try:
        parts = urlsplit(clean)
    except ValueError:
        return None
    if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
        return None
    return clean


def check_card(
    name: str,
    url: str,
    profile: str = CLEAN,
    window: bool = False,
    accessibility: AccessibilityWatch | None = None,
    localization: Localization | None = None,
) -> Card:
    """The card that checks one page: a single step that opens the address.

    With ``profile`` the browser is the saved profile's, signed in as it was
    left. ``window`` shows the browser instead of hiding it.
    """
    step = Step(type=StepType.NAVIGATE, text=url, compiled=CompiledNavigate(url=url))
    step.meta = StepMeta(
        source_hash=step.source_hash(),
        compiled_at=datetime.now(UTC).isoformat(timespec="seconds"),
    )
    session = SessionConfig(headless=not window)
    if profile != CLEAN:
        session = SessionConfig(mode="profile", profile=profile, headless=not window)
    return Card(
        name=name,
        start_url=url,
        steps=[step],
        session=session,
        accessibility=accessibility,
        localization=localization,
    )


def found_in(result: CardResult) -> PageCheck:
    """What the run of a check card found, one entry per language it ran in."""
    if result.error:
        return PageCheck(error=result.error)
    check = PageCheck()
    for step in result.steps:
        if step.auto:
            check.found.append(Found(step.language, list(step.details or [])))
        elif step.status is Status.FAILED:
            check.found.append(Found(step.language, error=step.message))
    return check


def run_check(
    settings: Settings, card: Card, stopped: Callable[[], bool] | None = None
) -> PageCheck:
    """Open the page and look at it, as the card's run would.

    ``stopped`` is asked before each language: True ends the check there.
    The browser is opened and closed in the thread that calls this.
    """
    settings = for_card(settings, card.session)
    sessions = Sessions(settings, card, resolve_headless(card.session.headless))
    options = RunOptions(
        timeout_ms=settings.browser.timeout_ms,
        control=(lambda: STOP if stopped() else RUN) if stopped else None,
        open_language=sessions.open_language,
    )
    languages = card.localization.languages if card.localization else [None]
    try:
        driver = sessions.open(languages[0]).driver
        if driver is None:
            problem = sessions.opened.error or "The browser did not open."
            return PageCheck(error=problem)
        result = CardRunner(driver, Compiler(settings, None), options).run(card)
    finally:
        sessions.close()
    check = found_in(result)
    check.stopped = bool(stopped and stopped())
    return check
