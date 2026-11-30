"""The small browser interface the engine talks to, and its Playwright version.

Everything above this file (locators, actions, assertions, compiler) depends
only on ``BrowserDriver``, so the browser layer can be swapped without
touching cards, the compiler or the web app.
"""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import urlsplit

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Frame, FrameLocator
from playwright.sync_api import Locator as PwLocator
from playwright.sync_api import Page, expect

from sentinel.config import NetworkInfo
from sentinel.models import Locator, Strategy, Verb

_JS_DIR = Path(__file__).parent / "js"
_SNAPSHOT_JS = (_JS_DIR / "snapshot.js").read_text(encoding="utf-8")
_FACTS_JS = (_JS_DIR / "facts.js").read_text(encoding="utf-8")
_EXTRACT_JS = (_JS_DIR / "extract.js").read_text(encoding="utf-8")
_ROW_TEXTS_JS = (_JS_DIR / "row_texts.js").read_text(encoding="utf-8")
_TEXTS_JS = (_JS_DIR / "texts.js").read_text(encoding="utf-8")
_LOCALE_FACTS_JS = (_JS_DIR / "locale_facts.js").read_text(encoding="utf-8")
_CLEAR_REFS_JS = (
    "() => document.querySelectorAll('[data-sentinel-ref]')"
    ".forEach(el => el.removeAttribute('data-sentinel-ref'))"
)
_READ_JS = """
(els, arg) => els.slice(0, arg.limit).map((el) => {
  if (arg.what === 'text') return (el.innerText ?? el.textContent ?? '').trim();
  if (arg.what === 'value') return el.value ?? '';
  if (arg.what === 'attribute') return el.getAttribute(arg.name) ?? '';
  if (arg.what === 'css') return getComputedStyle(el).getPropertyValue(arg.name);
  return '';
})
"""
# Resolves once the DOM has not changed for a short while (or a cap is hit), so
# an outline is never taken in the middle of a page update.
_DOM_QUIET_JS = """
() => new Promise((resolve) => {
  const QUIET = 250, CAP = 2500;
  let timer = setTimeout(done, QUIET);
  const cap = setTimeout(done, CAP);
  const observer = new MutationObserver(() => {
    clearTimeout(timer);
    timer = setTimeout(done, QUIET);
  });
  observer.observe(document.documentElement, {
    childList: true, subtree: true, attributes: true, characterData: true,
  });
  function done() {
    observer.disconnect();
    clearTimeout(timer);
    clearTimeout(cap);
    resolve(true);
  }
})
"""
# Limits on embedded frames in one outline, so a page full of ad or tracking
# frames cannot make it slow or huge.
MAX_FRAMES = 8
MAX_FRAME_DEPTH = 3
MAX_WAIT_S = 300.0
_MIN_NAVIGATION_MS = 30000
READ_KINDS = ("text", "value", "attribute", "css")
STATE_KINDS = ("visible", "enabled", "checked", "focused")


@dataclass
class PageSnapshot:
    """Compact outline of the page, as sent to Claude."""

    text: str
    count: int
    truncated: bool
    url: str
    title: str


_NO_WORDS = frozenset({"no", "false", "off", "0", "unchecked"})


def says_no(value: str | None) -> bool:
    """True for a value that asks for a box or switch to be off, such as ``No``."""
    return (value or "").strip().lower() in _NO_WORDS


def _tick(target: PwLocator, wanted: bool, timeout: int) -> None:
    """Put a checkbox or switch into the wanted state.

    Many web apps redraw a switch a moment after the click instead of at
    once. So the new state is waited for, not read straight after the click.
    """
    if target.is_checked(timeout=timeout) is wanted:
        return
    target.click(timeout=timeout)
    try:
        expect(target).to_be_checked(checked=wanted, timeout=timeout)
    except AssertionError as error:
        state = "on" if wanted else "off"
        raise PlaywrightError(f"Clicking it did not turn it {state}") from error


def _choose(target: PwLocator, label: str, timeout: int) -> None:
    """Choose the option labelled ``label`` in a dropdown.

    A real ``select`` takes the option directly. Most web apps build their
    own: a button that opens a list of options when clicked. There the list is
    opened and the option with exactly that label is clicked; if there is no
    such option the list is closed again and the step fails.
    """
    if target.evaluate("element => element.tagName === 'SELECT'", timeout=timeout):
        try:
            target.select_option(label=label, timeout=min(timeout, 3000))
        except PlaywrightError:
            target.select_option(value=label, timeout=timeout)
        return
    if target.get_attribute("aria-expanded", timeout=timeout) != "true":
        target.click(timeout=timeout)
    document = target.locator("xpath=ancestor-or-self::html")
    option = document.get_by_role("option", name=label, exact=True)
    try:
        option.filter(visible=True).click(timeout=timeout)
    except PlaywrightError:
        try:
            target.press("Escape", timeout=1000)
        except PlaywrightError:
            pass
        raise


_SNAPSHOT_NAME = re.compile(r"""^-\s+'?[\w-]+\s+"((?:[^"\\]|\\.)*)\"""")


def name_in_aria_snapshot(snapshot: str) -> str:
    """The accessible name on the first line of an ARIA snapshot, or ``""``.

    The line reads ``- link "Go to record":``; an element without a name has
    no quoted part.
    """
    lines = snapshot.strip().splitlines()
    found = _SNAPSHOT_NAME.match(lines[0]) if lines else None
    if found is None:
        return ""
    name = found.group(1).replace('\\"', '"')
    return name.replace("''", "'") if lines[0].startswith("- '") else name


@dataclass
class ElementFacts:
    """Attributes of one tagged element, used to build locator candidates."""

    tag: str = ""
    type: str = ""
    role: str = ""
    id: str = ""
    test_id: str = ""
    test_attr: str = ""
    aria_label: str = ""
    label_text: str = ""
    placeholder: str = ""
    alt: str = ""
    title: str = ""
    text: str = ""
    own_text: str = ""  # text directly inside the element, not in its children
    accessible_name: str = ""  # the name its role is announced with
    name_attr: str = ""
    href: bool = False
    link: str = ""  # the href itself, when short enough to be a handle
    classes: list[str] = field(default_factory=list)  # hand-written class names
    has_list: bool = False
    multiple: bool = False
    level: int | None = None
    css_path: str = ""
    xpath: str = ""


@dataclass
@dataclass
class _Outline:
    """Running totals while a page and its frames are outlined."""

    left: int  # characters still allowed
    count: int = 0
    dropped: int = 0
    frames: int = 0


@dataclass
class DriverResult:
    """Outcome of a browser operation that can fail in an expected way."""

    success: bool = True
    error: str | None = None
    data: dict[str, Any] = field(default_factory=dict)


# The driver is the one place where the engine touches the browser, so it is
# wide on purpose: everything else stays free of Playwright.
class BrowserDriver(Protocol):  # pylint: disable=too-many-public-methods
    """What the engine needs from a browser."""

    def goto(self, url: str) -> DriverResult:
        """Open a URL and wait for the page to load."""

    def url(self) -> str:
        """Current page URL."""

    def title(self) -> str:
        """Current page title."""

    def settle(self) -> None:
        """Wait briefly for navigation and network activity to calm down."""

    def count(self, locator: Locator) -> int:
        """How many elements a locator matches right now (0 if it is invalid)."""

    def perform(
        self, verb: Verb, locator: Locator | None, value: str | None, timeout_ms: int
    ) -> DriverResult:
        """Do an action on the element a locator points at."""

    def read(
        self, locator: Locator, what: str, name: str | None = None, limit: int = 200
    ) -> list[str]:
        """Read text, value, an attribute or a CSS property from every match."""

    def state(self, locator: Locator, what: str) -> bool:
        """Whether the first match is visible / enabled / checked / focused."""

    def collect(
        self,
        locator: Locator,
        scroll: bool = False,
        reset: bool = False,
        fields: bool = False,
        records: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        """Read the rows of a table, grid or list, or the fields of a form."""

    def snapshot(self, max_chars: int) -> PageSnapshot:
        """Outline the page and tag each listed element with a ref."""

    def facts(self, ref: str) -> ElementFacts | None:
        """Describe the element carrying a ref from the last snapshot."""

    def matches_ref(self, locator: Locator, ref: str) -> bool:
        """True when a locator matches exactly the element carrying ``ref``."""

    def frame_path(self, ref: str) -> list[str]:
        """Selectors of the iframes around the element carrying ``ref``."""

    def row_texts(self, ref: str) -> list[str]:
        """Texts of the other cells in the table or list row around an element."""

    def tag(self, locator: Locator) -> str | None:
        """Give the first element a locator matches a ref, as a snapshot would."""

    def place(self, locator: Locator) -> Locator:
        """Point a locator at the frame of the last snapshot where it matches."""

    def clear_refs(self) -> None:
        """Remove the snapshot refs from the page."""

    def screenshot(self, path: Path) -> bool:
        """Save a screenshot; False if it could not be taken."""

    def run_axe(self, options: dict[str, Any], scope: str | None) -> DriverResult:
        """Run axe-core; ``data['violations']`` holds what it found."""

    def reload(self, hard: bool = False) -> DriverResult:
        """Load the page again; ``hard`` without the browser's cache."""

    def clear_cookies(self, name: str = "") -> DriverResult:
        """Forget every cookie, or only the ones called ``name``."""

    def set_network(self, network: NetworkInfo) -> DriverResult:
        """Give the browser a connection: offline, slowed down, or as it is."""

    def set_cookie(self, name: str, value: str, url: str) -> bool:
        """Give the site at ``url`` a cookie before a page of it is opened."""

    def set_storage(
        self, name: str, value: str, site: str, session: bool = False
    ) -> DriverResult:
        """Put an entry into the local or session storage of the site at ``site``."""

    def set_header(self, name: str, value: str) -> DriverResult:
        """Send a header with every request the browser makes from now on."""

    def reveal(self, locator: Locator) -> bool:
        """Scroll until an element that is not there yet is; False if it never is."""

    def locator_order(self, usual: tuple[Strategy, ...]) -> tuple[Strategy, ...]:
        """The order in which locator strategies are tried on this kind of screen."""

    def page_texts(self) -> dict[str, Any]:
        """The texts the page shows (``texts``) and its ``lang`` attribute."""

    def locale_facts(self, locale: str) -> dict[str, Any]:
        """How a language writes numbers, dates and times; empty if unknown."""


def _first_line(error: Exception) -> str:
    text = str(error).strip()
    return text.splitlines()[0] if text else error.__class__.__name__


class PlaywrightDriver:  # pylint: disable=too-many-public-methods
    """``BrowserDriver`` on top of a Playwright page."""

    def __init__(self, page: Page, timeout_ms: int = 10000) -> None:
        self._page = page
        self._timeout_ms = timeout_ms
        # From the last snapshot: which frame each ref lives in, and the
        # selector chain that leads to that frame.
        self._ref_frames: dict[str, tuple[Frame, tuple[str, ...]]] = {}
        self._throttle: Any = None  # the browser connection that slows the network
        self._headers: dict[str, str] = {}  # sent with every request, once set
        page.set_default_timeout(timeout_ms)

    @property
    def page(self) -> Page:
        """The underlying Playwright page."""
        return self._page

    def _scope(self, locator: Locator) -> Page | FrameLocator:
        """Where a locator searches: the page, or the frame it names."""
        scope: Page | FrameLocator = self._page
        for selector in locator.frame:
            scope = scope.frame_locator(f"css={selector}")
        return scope

    def _locate(self, locator: Locator) -> PwLocator:
        page = self._scope(locator)
        value = locator.value
        match locator.strategy:
            case Strategy.ROLE:
                options: dict[str, Any] = {}
                if locator.name:
                    options["name"] = locator.name
                    options["exact"] = locator.exact
                if locator.level is not None:
                    options["level"] = locator.level
                found = page.get_by_role(value, **options)  # type: ignore[arg-type]
            case Strategy.LABEL:
                found = page.get_by_label(value, exact=locator.exact)
            case Strategy.PLACEHOLDER:
                found = page.get_by_placeholder(value, exact=locator.exact)
            case Strategy.ALT:
                found = page.get_by_alt_text(value, exact=locator.exact)
            case Strategy.TITLE:
                found = page.get_by_title(value, exact=locator.exact)
            case Strategy.TEXT:
                found = page.get_by_text(value, exact=locator.exact)
            case Strategy.TEST_ID:
                found = page.locator(
                    ",".join(
                        f'[{attr}="{_css_string(value)}"]'
                        for attr in (
                            "data-testid",
                            "data-test-id",
                            "data-test",
                            "data-qa",
                        )
                    )
                )
            case Strategy.CSS:
                found = page.locator(f"css={value}")
            case Strategy.XPATH:
                found = page.locator(f"xpath={value}")
        if locator.nth is not None:
            found = found.nth(locator.nth)
        return found

    def goto(self, url: str) -> DriverResult:
        """Open a URL and wait until the page has settled."""
        try:
            # Opening a page can take far longer than finding an element on it.
            patience = max(self._timeout_ms * 3, _MIN_NAVIGATION_MS)
            self._page.goto(url, wait_until="domcontentloaded", timeout=patience)
        except PlaywrightError as error:
            return DriverResult(success=False, error=_first_line(error))
        self.settle()
        return DriverResult()

    def url(self) -> str:
        """Current page URL."""
        return self._page.url

    def title(self) -> str:
        """Current page title, or an empty string mid-navigation."""
        try:
            return self._page.title()
        except PlaywrightError:
            return ""

    def settle(self) -> None:
        """Wait for loading, network and DOM changes to calm down."""
        for state, timeout in (("domcontentloaded", 5000), ("networkidle", 2500)):
            try:
                self._page.wait_for_load_state(state, timeout=timeout)  # type: ignore[arg-type]
            except PlaywrightError:
                pass
        try:
            self._page.evaluate(_DOM_QUIET_JS)
        except PlaywrightError:
            pass  # a navigation interrupted the wait; the page is loading anyway

    def count(self, locator: Locator) -> int:
        """Number of matches right now; 0 for an invalid locator."""
        try:
            return self._locate(locator).count()
        except PlaywrightError:
            return 0

    def perform(
        self, verb: Verb, locator: Locator | None, value: str | None, timeout_ms: int
    ) -> DriverResult:
        """Run an action with Playwright's own waiting and checks."""
        try:
            if verb is Verb.WAIT:
                self._page.wait_for_timeout(wait_seconds(value) * 1000)
                return DriverResult()
            if locator is None:
                return self._act_on_page(verb, value)
            self._act(self._locate(locator), verb, value, timeout_ms)
        except PlaywrightError as error:
            return DriverResult(success=False, error=_first_line(error))
        return DriverResult()

    def _act_on_page(self, verb: Verb, value: str | None) -> DriverResult:
        """An action that needs no element: a key press, or scrolling the page."""
        if verb is Verb.PRESS:
            self._page.keyboard.press(value or "Enter")
        elif verb is Verb.SCROLL_TO:
            top = (value or "bottom").strip().lower() == "top"
            height = "0" if top else "document.documentElement.scrollHeight"
            self._page.evaluate(f"window.scrollTo(0, {height})")
        else:
            return DriverResult(success=False, error=f"'{verb}' needs a target")
        return DriverResult()

    @staticmethod
    def _act(target: PwLocator, verb: Verb, value: str | None, timeout: int) -> None:
        match verb:
            case Verb.CLICK:
                target.click(timeout=timeout)
            case Verb.DOUBLE_CLICK:
                target.dblclick(timeout=timeout)
            case Verb.FILL:
                target.fill(value or "", timeout=timeout)
            case Verb.TYPE:
                # Real key presses, sent to whatever holds the focus: a code
                # split over several one-character boxes moves on by itself.
                target.click(timeout=timeout)
                target.page.keyboard.type(value or "", delay=20)
            case Verb.CLEAR:
                target.clear(timeout=timeout)
            case Verb.PRESS:
                target.press(value or "Enter", timeout=timeout)
            case Verb.SELECT:
                _choose(target, value or "", timeout)
            case Verb.CHECK:
                _tick(target, not says_no(value), timeout)
            case Verb.UNCHECK:
                _tick(target, False, timeout)
            case Verb.HOVER:
                target.hover(timeout=timeout)
            case Verb.FOCUS:
                target.focus(timeout=timeout)
            case Verb.SCROLL_TO:
                target.scroll_into_view_if_needed(timeout=timeout)

    def read(
        self, locator: Locator, what: str, name: str | None = None, limit: int = 200
    ) -> list[str]:
        """Read one property from every match in a single round trip."""
        try:
            values = self._locate(locator).evaluate_all(
                _READ_JS, {"what": what, "name": name or "", "limit": limit}
            )
        except PlaywrightError:
            return []
        return [str(value) for value in values]

    def state(self, locator: Locator, what: str) -> bool:
        """Whether the first match is visible, enabled, checked or focused."""
        try:
            target = self._locate(locator).first
            match what:
                case "visible":
                    return target.is_visible()
                case "enabled":
                    return target.count() > 0 and target.is_enabled(timeout=1000)
                case "checked":
                    return target.count() > 0 and target.is_checked(timeout=1000)
                case "focused":
                    return target.count() > 0 and bool(
                        target.evaluate("el => el === document.activeElement")
                    )
        except PlaywrightError:
            return False
        return False

    def collect(
        self,
        locator: Locator,
        scroll: bool = False,
        reset: bool = False,
        fields: bool = False,
        records: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        """Read the rows under the first match; None when it cannot be read.

        ``reset`` scrolls the rows back to the top first; ``scroll`` moves them
        down afterwards so that a grid drawing only part of its rows shows more.
        With ``fields`` the labelled fields of a form are read instead, one row
        per field: its label and its current value. With ``records`` repeated
        blocks are read: ``row`` is the CSS selector of one block and ``cells``
        says where each column's value sits in it.
        """
        options = {"scroll": scroll, "reset": reset, "fields": fields}
        try:
            raw = self._locate(locator).first.evaluate(
                _EXTRACT_JS, {**options, "records": records}, timeout=5000
            )
        except PlaywrightError:
            return None
        return dict(raw) if isinstance(raw, dict) else None

    def snapshot(self, max_chars: int) -> PageSnapshot:
        """Outline the page and tag the listed elements with refs."""
        self._ref_frames = {}
        totals = _Outline(left=max_chars)
        lines = self._outline(self._page.main_frame, (), 0, totals)
        if totals.dropped:
            lines.append(
                f"… outline cut short: {totals.dropped} more elements not shown"
            )
        return PageSnapshot(
            text="\n".join(lines),
            count=totals.count,
            truncated=totals.dropped > 0,
            url=self._page.url,
            title=self.title(),
        )

    def _outline(
        self, frame: Frame, chain: tuple[str, ...], depth: int, totals: _Outline
    ) -> list[str]:
        """Outline one document, with each visible iframe's document under it."""
        raw = frame.evaluate(
            _SNAPSHOT_JS,
            {"maxChars": max(totals.left, 0), "start": totals.count, "depth": depth},
        )
        for number in range(totals.count + 1, totals.count + raw["count"] + 1):
            self._ref_frames[f"e{number}"] = (frame, chain)
        totals.count += raw["count"]
        totals.left -= raw["chars"]
        totals.dropped += raw["dropped"]
        inner = {entry["line"]: entry for entry in raw["frames"]}
        lines: list[str] = []
        for index, line in enumerate(raw["lines"]):
            lines.append(line)
            entry = inner.get(index)
            if entry is None or len(chain) >= MAX_FRAME_DEPTH:
                continue
            if totals.frames >= MAX_FRAMES or totals.left <= 0:
                continue
            child, selector = self._enter(frame, entry["ref"])
            if child is None or selector is None:
                continue
            totals.frames += 1
            lines += self._outline(
                child, (*chain, selector), entry["depth"] + 1, totals
            )
        return lines

    def _enter(self, parent: Frame, ref: str) -> tuple[Frame | None, str | None]:
        """The document inside an iframe and a selector that finds the iframe again.

        Either is None when the frame cannot be reached or no selector matches
        only that iframe; its content is then left out, since a step on it could
        not be replayed.
        """
        try:
            handle = parent.query_selector(f'[data-sentinel-ref="{ref}"]')
            child = handle.content_frame() if handle else None
            raw = parent.evaluate(_FACTS_JS, ref)
            if child is None or raw is None:
                return None, None
            guesses = [f"#{raw['id']}"] if raw["id"] else []
            for attribute, value in (
                ("name", raw["nameAttr"]),
                ("title", raw["title"]),
            ):
                if value:
                    guesses.append(f'iframe[{attribute}="{_css_string(value)}"]')
            if raw["cssPath"]:
                guesses.append(raw["cssPath"])
            for guess in guesses:
                found = parent.locator(f"css={guess}")
                if found.count() != 1:
                    continue
                if found.get_attribute("data-sentinel-ref", timeout=1000) != ref:
                    continue
                self._wait_for_frame(child)
                return child, guess
        except PlaywrightError:
            pass
        return None, None

    @staticmethod
    def _wait_for_frame(frame: Frame) -> None:
        """Give an embedded document a moment to finish drawing itself."""
        try:
            frame.wait_for_load_state("domcontentloaded", timeout=3000)
            frame.evaluate(_DOM_QUIET_JS)
        except PlaywrightError:
            pass

    def frame_path(self, ref: str) -> list[str]:
        """Selectors of the iframes around the element carrying ``ref``."""
        return list(self._ref_frames.get(ref, (None, ()))[1])

    def row_texts(self, ref: str) -> list[str]:
        """Short texts of the other cells in the row around an element.

        Empty when the element is not inside a table, grid or list row. The
        element's own cell is left out: it says what the element is, not
        which row it is in.
        """
        frame = self._ref_frames.get(ref, (self._page.main_frame, ()))[0]
        try:
            return [str(text) for text in frame.evaluate(_ROW_TEXTS_JS, ref)]
        except PlaywrightError:
            return []

    def tag(self, locator: Locator) -> str | None:
        """Give the first element a locator matches a ref; None if there is none.

        The ref works with ``facts`` and ``matches_ref`` like one from a
        snapshot, and is removed again by ``clear_refs``.
        """
        ref = "t1"
        try:
            handle = self._locate(locator).first.element_handle(timeout=1000)
            frame = handle.owner_frame() if handle else None
            if handle is None or frame is None:
                return None
            handle.evaluate(
                "(el, ref) => el.setAttribute('data-sentinel-ref', ref)", ref
            )
        except PlaywrightError:
            return None
        self._ref_frames[ref] = (frame, tuple(locator.frame))
        return ref

    def place(self, locator: Locator) -> Locator:
        """Point a locator at the frame of the last snapshot where it matches.

        The page itself is tried first, then each frame in outline order. A
        locator that matches nowhere is returned unchanged.
        """
        if locator.frame or self.count(locator) > 0:
            return locator
        chains = dict.fromkeys(chain for _, chain in self._ref_frames.values() if chain)
        for chain in chains:
            inside = locator.model_copy(update={"frame": list(chain)})
            if self.count(inside) > 0:
                return inside
        return locator

    def facts(self, ref: str) -> ElementFacts | None:
        """Attributes of the element carrying a snapshot ref."""
        frame = self._ref_frames.get(ref, (self._page.main_frame, ()))[0]
        try:
            raw = frame.evaluate(_FACTS_JS, ref)
        except PlaywrightError:
            return None
        if raw is None:
            return None
        return ElementFacts(
            tag=raw["tag"],
            type=raw["type"],
            role=raw["role"],
            id=raw["id"],
            test_id=raw["testId"],
            test_attr=raw["testAttr"],
            aria_label=raw["ariaLabel"],
            label_text=raw["labelText"],
            placeholder=raw["placeholder"],
            alt=raw["alt"],
            title=raw["title"],
            text=raw["text"],
            own_text=raw["ownText"],
            accessible_name=self._accessible_name(frame, ref),
            name_attr=raw["nameAttr"],
            href=raw["href"],
            link=raw["link"],
            classes=list(raw["classes"]),
            has_list=raw["hasList"],
            multiple=raw["multiple"],
            level=raw["level"],
            css_path=raw["cssPath"],
            xpath=raw["xpath"],
        )

    @staticmethod
    def _accessible_name(frame: Frame, ref: str) -> str:
        """The name the element's role is announced with, as Playwright sees it.

        It can come from inside the element: a button holding only an icon is
        named by that icon's label, which none of its own attributes show.
        """
        try:
            element = frame.locator(f'[data-sentinel-ref="{ref}"]')
            return name_in_aria_snapshot(element.aria_snapshot(timeout=1000))
        except PlaywrightError:
            return ""

    def matches_ref(self, locator: Locator, ref: str) -> bool:
        """True when the locator matches only the element with ``ref``."""
        try:
            found = self._locate(locator)
            if found.count() != 1:
                return False
            return found.get_attribute("data-sentinel-ref", timeout=1000) == ref
        except PlaywrightError:
            return False

    def clear_refs(self) -> None:
        """Remove snapshot refs from the page and its frames."""
        for frame in self._page.frames:
            try:
                frame.evaluate(_CLEAR_REFS_JS)
            except PlaywrightError:
                pass

    def screenshot(self, path: Path) -> bool:
        """Save a screenshot; False when that was not possible."""
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            self._page.screenshot(path=str(path))
        except PlaywrightError, OSError:
            return False
        return True

    def run_axe(self, options: dict[str, Any], scope: str | None) -> DriverResult:
        """Run axe-core in the page and return its violations."""
        from axe_playwright_python.sync_playwright import Axe

        try:
            results = Axe().run(self._page, context=scope, options=options)
        except PlaywrightError as error:
            return DriverResult(success=False, error=_first_line(error))
        return DriverResult(data={"violations": results.response.get("violations", [])})

    def reload(self, hard: bool = False) -> DriverResult:
        """Load the page again. ``hard`` leaves the browser's cache out of it.

        Browsers have no "hard reload" to call. Watching the requests of a page
        makes the browser answer none of them from its cache, which is what a
        hard reload does, so the requests are watched for the time of the reload.
        """
        patience = max(self._timeout_ms * 3, _MIN_NAVIGATION_MS)
        try:
            if hard:
                self._page.route("**/*", _pass_on)
            self._page.reload(wait_until="domcontentloaded", timeout=patience)
        except PlaywrightError as error:
            return DriverResult(success=False, error=_first_line(error))
        finally:
            if hard:
                try:
                    self._page.unroute("**/*", _pass_on)
                except PlaywrightError:
                    pass
        self.settle()
        return DriverResult()

    def clear_cookies(self, name: str = "") -> DriverResult:
        """Forget every cookie, or only the ones called ``name``."""
        try:
            if name:
                self._page.context.clear_cookies(name=name)
            else:
                self._page.context.clear_cookies()
        except PlaywrightError as error:
            return DriverResult(success=False, error=_first_line(error))
        return DriverResult()

    def set_network(self, network: NetworkInfo) -> DriverResult:
        """Give the browser a connection: offline, slowed down, or as it is.

        Going offline works in every browser. Slowing the connection down is
        something only Chrome, Edge and Chromium can be told to do.
        """
        context = self._page.context
        slowed = bool(network.down_kbps or network.up_kbps or network.latency_ms)
        try:
            context.set_offline(network.offline)
            if not slowed and self._throttle is None:
                return DriverResult()  # nothing to slow down, nothing to undo
            if self._throttle is None:
                # Kept open: the limit lasts as long as this connection to the browser.
                self._throttle = context.new_cdp_session(self._page)
            self._throttle.send(
                "Network.emulateNetworkConditions",
                {
                    "offline": False,
                    "latency": network.latency_ms,
                    # Bytes per second; -1 switches the limit off.
                    "downloadThroughput": network.down_kbps * 125 or -1,
                    "uploadThroughput": network.up_kbps * 125 or -1,
                },
            )
        except PlaywrightError as error:
            if not slowed:
                return DriverResult()
            if self._throttle is None:
                return DriverResult(
                    success=False,
                    error="only Chrome, Edge and Chromium can slow the connection "
                    "down; going offline works in every browser",
                )
            return DriverResult(success=False, error=_first_line(error))
        return DriverResult()

    def set_cookie(self, name: str, value: str, url: str) -> bool:
        """Set a cookie for the site at ``url``; False if the browser refused it.

        Set this way the cookie goes out with the very first request, so a
        site that picks its language on the server sees it.
        """
        try:
            self._page.context.add_cookies([{"name": name, "value": value, "url": url}])
        except PlaywrightError:
            return False
        return True

    def set_storage(
        self, name: str, value: str, site: str, session: bool = False
    ) -> DriverResult:
        """Put an entry into the local or session storage of a site.

        On an open page of the site it is written at once. Otherwise it is
        written before the scripts of the first page of that site that opens,
        and only then: what the app does with the entry afterwards, such as
        removing it when a person signs out, is left alone.
        """
        parts = urlsplit(site)
        origin = f"{parts.scheme}://{parts.netloc}"
        store = "sessionStorage" if session else "localStorage"
        write = f"{store}.setItem({json.dumps(name)}, {json.dumps(value)});"
        here = urlsplit(self._page.url)
        try:
            if f"{here.scheme}://{here.netloc}" == origin:
                self._page.evaluate(f"() => {{ {write} }}")
            else:
                done = json.dumps(f"sentinel-set:{store}:{name}")
                self._page.context.add_init_script(
                    f"if (location.origin === {json.dumps(origin)}) {{ try {{ "
                    f"if (!sessionStorage.getItem({done})) {{ {write} "
                    f"sessionStorage.setItem({done}, '1'); }} }} catch (error) {{}} }}"
                )
        except PlaywrightError as error:
            return DriverResult(success=False, error=_first_line(error))
        return DriverResult()

    def set_header(self, name: str, value: str) -> DriverResult:
        """Send a header with every request the browser makes from now on."""
        self._headers[name] = value
        try:
            self._page.context.set_extra_http_headers(self._headers)
        except PlaywrightError as error:
            return DriverResult(success=False, error=_first_line(error))
        return DriverResult()

    def reveal(self, locator: Locator) -> bool:
        """A page holds its elements wherever it is scrolled to: one that is
        not found is not further down either."""
        del locator
        return False

    def locator_order(self, usual: tuple[Strategy, ...]) -> tuple[Strategy, ...]:
        """On a page, the order the project's settings give."""
        del self
        return usual

    def page_texts(self) -> dict[str, Any]:
        """Every text a person can read on the page, with where it is.

        Empty when the page cannot be read, for example while it is loading.
        """
        try:
            raw = self._page.evaluate(_TEXTS_JS)
        except PlaywrightError:
            return {"lang": "", "texts": []}
        return dict(raw) if isinstance(raw, dict) else {"lang": "", "texts": []}

    def locale_facts(self, locale: str) -> dict[str, Any]:
        """Number, date and time formats of a language, from the browser's own data."""
        try:
            raw = self._page.evaluate(_LOCALE_FACTS_JS, locale)
        except PlaywrightError:
            return {}
        return dict(raw) if isinstance(raw, dict) else {}


def _pass_on(route: Any) -> None:
    """Let a request through unchanged."""
    route.continue_()


def wait_seconds(value: str | None) -> float:
    """Seconds a ``wait`` action pauses for: the number in ``value``, capped."""
    try:
        seconds = float((value or "").strip())
    except ValueError:
        return 0.0
    return min(max(seconds, 0.0), MAX_WAIT_S)


def _css_string(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')
