"""The Inspector for a web page: the page as a picture, and the locators of
what is on it.

It answers the same questions as the Inspector for a device. The browser is
one Sentinel opens for it, the one a card would run in, with a saved profile
when one is chosen. Playwright answers only the thread that opened the
browser, so one thread of its own holds the browser and does every job.
"""

import queue
import re
import threading
from collections.abc import Callable
from concurrent.futures import Future
from pathlib import Path
from typing import Any, TypeVar

from playwright.sync_api import Error as PlaywrightError

from sentinel.i18n import later
from sentinel.config import BROWSERS, Settings
from sentinel.engine.app import DIRECTIONS
from sentinel.engine.driver import ElementFacts, PlaywrightDriver
from sentinel.engine.locators import build_target, implicit_role
from sentinel.engine.session import open_session
from sentinel.inspector import Mark, Picked, Timing, View, area, picture_size, timed
from sentinel.models import Locator, SessionConfig, Strategy

_JS_DIR = Path(__file__).parent / "engine" / "js"
_PICKS_JS = (_JS_DIR / "picks.js").read_text(encoding="utf-8")
_PICK_JS = (_JS_DIR / "pick.js").read_text(encoding="utf-8")
MAX_ITEMS = 3000  # how many elements of one page are listed
KEYS = ("back", "reload", "enter")
BLANK = "about:blank"
_REF = "p1"
_SCROLL = 0.6  # how much of the window one swipe moves the page
_TEXT_SHOWN = 200
_HIDDEN = "•••"
_GONE = "The browser was closed. Open the address again."
Job = TypeVar("Job")


def _first_line(error: Exception) -> str:
    lines = [line.strip() for line in str(error).splitlines() if line.strip()]
    return lines[0] if lines else "no reason given"


def facts_of(
    facts: ElementFacts, seen: dict[str, Any], box: tuple[int, int, int, int]
) -> list[tuple[str, str]]:
    """What the page says about an element, as rows of a name and a value."""
    left, top, right, bottom = box
    flags = [str(flag) for flag in seen.get("flags", [])]
    secret = "password" in flags
    value = str(seen.get("value") or "")
    text = facts.text if len(facts.text) <= _TEXT_SHOWN else facts.text[:199] + "…"
    rows = [
        (later("Kind"), f"{facts.tag} type={facts.type}" if facts.type else facts.tag),
        (later("Role"), implicit_role(facts)),
        (later("Id"), facts.id),
        (
            later("Test id"),
            f"{facts.test_attr}={facts.test_id}" if facts.test_id else "",
        ),
        (later("Text"), text),
        (later("Label"), facts.aria_label or facts.label_text),
        (later("Hint"), facts.placeholder),
        (later("Alt"), facts.alt),
        (later("Title"), facts.title),
        (later("Link"), facts.href),
        (later("Value"), _HIDDEN if secret and value else value),
        (later("Classes"), " ".join(facts.classes)),
        (later("Is"), ", ".join(flags)),
        (later("Place"), f"{left}, {top} · {right - left} × {bottom - top}"),
    ]
    return [(name, value) for name, value in rows if value]


def _version_in(agent: str) -> str:
    """The browser's version a user agent gives, such as ``143.0.0.0``."""
    found = re.search(r"(?:Edg|Chrome|Firefox|Version)/([\d.]+)", agent)
    return found.group(1) if found else ""


class PageInspector:  # pylint: disable=too-many-instance-attributes
    """One page in a browser, looked at: its picture, the element a person
    pressed, and a mouse and a keyboard.

    ``scale`` is how many pixels of the picture one pixel of the page's own
    counting takes: a screen with fine dots draws several for each.
    """

    keys = KEYS
    press = "click"

    def __init__(self, order: tuple[Strategy, ...], device: str = "") -> None:
        self._order = order
        self._driver: PlaywrightDriver | None = None
        self._jobs: queue.Queue[tuple[Callable[[], Any], Future[Any]] | None] = (
            queue.Queue()
        )
        self._thread: threading.Thread | None = None
        self._items: list[dict[str, Any]] = []
        self.scale = 1.0
        self.device = device

    # ── the browser, and the one thread that holds it ─────────────────────

    @classmethod
    def open(
        cls, settings: Settings, session: SessionConfig, headless: bool = True
    ) -> "tuple[PageInspector | None, str]":
        """Open the browser a card with ``session`` would run in.

        Returns the Inspector, or why there is none.
        """
        known = BROWSERS.get(settings.browser.name)
        label = known.label if known else settings.browser.name
        found = cls(settings.locator_order, label)
        ready: Future[str] = Future()
        found._thread = threading.Thread(
            target=found._serve, args=(settings, session, headless, ready)
        )
        found._thread.start()
        problem = ready.result()
        if problem:
            found._thread.join()
            return None, problem
        return found, ""

    def _serve(
        self, settings: Settings, session: SessionConfig, headless: bool, ready: Any
    ) -> None:
        """Hold the browser, and do the jobs that are asked until it is closed."""
        with open_session(settings, session, headless=headless) as opened:
            if opened.driver is None:
                ready.set_result(opened.error or "The browser did not open.")
                return
            self._driver = opened.driver
            self._order = opened.driver.locator_order(self._order)
            ready.set_result("")
            while True:
                job = self._jobs.get()
                if job is None:
                    break
                work, answer = job
                try:
                    answer.set_result(work())
                except Exception as error:  # pylint: disable=broad-exception-caught
                    # Whatever went wrong is for the one who asked.
                    answer.set_exception(error)
            self._driver = None

    def _ask(self, work: Callable[[], Job]) -> Job:
        """Have the browser's thread do a job, and wait for what it gives."""
        if self._thread is None or not self._thread.is_alive():
            raise PlaywrightError(_GONE)
        answer: Future[Job] = Future()
        self._jobs.put((work, answer))
        return answer.result()

    def close(self) -> None:
        """Close the browser."""
        thread, self._thread = self._thread, None
        if thread is not None and thread.is_alive():
            self._jobs.put(None)
            thread.join(timeout=20)

    def _page(self) -> Any:
        if self._driver is None:
            raise PlaywrightError(_GONE)
        return self._driver.page

    def _done(self, work: Callable[[], Any]) -> str:
        """Do something to the page. Returns what went wrong, or nothing."""

        def job() -> str:
            work()
            if self._driver is not None:
                self._driver.settle()
            return ""

        try:
            return self._ask(job)
        except PlaywrightError as error:
            return _first_line(error)

    # ── looking ───────────────────────────────────────────────────────────

    def _in_picture(self, item: dict[str, Any]) -> tuple[int, int, int, int]:
        left, top, right, bottom = (
            round(float(item[edge]) * self.scale)
            for edge in ("left", "top", "right", "bottom")
        )
        return left, top, right, bottom

    def _look(self) -> View:
        page = self._page()
        raw = page.evaluate(_PICKS_JS, MAX_ITEMS)
        picture = page.screenshot(animations="disabled")
        width, height = picture_size(picture)
        if not width:
            return View(problem="The browser gave no picture of the page.")
        self.scale = width / raw["width"] if raw["width"] else 1.0
        self._items = list(raw["items"])
        marks = [
            Mark(
                int(item["number"]),
                self._in_picture(item),
                str(item["tag"]),
                str(item["name"] or item["tag"]),
            )
            for item in self._items
        ]
        marks.sort(key=lambda mark: (-area(mark.box), mark.number))
        return View(picture, width, height, page.url, marks)

    def look(self) -> View:
        """Read the page anew: its picture, and every element in the window."""
        try:
            return self._ask(self._look)
        except PlaywrightError as error:
            self._items = []
            return View(problem=_first_line(error))

    def _pick(self, number: int) -> Picked | None:
        driver, page = self._driver, self._page()
        if driver is None or not 0 <= number < len(self._items):
            return None
        item = self._items[number]
        seen = page.evaluate(_PICK_JS, [number, _REF])
        if seen is None:
            return None
        try:
            built = build_target(driver, _REF, self._order)
            facts = built.facts or driver.facts(_REF)
        finally:
            driver.clear_refs()
        if facts is None:
            return None
        box, target = self._in_picture(item), built.target
        attributes = {str(k): str(v) for k, v in seen["attributes"].items() if v}
        if "password" in seen["flags"] and "value" in attributes:
            attributes["value"] = _HIDDEN
        return Picked(
            number=number,
            box=box,
            kind=facts.tag,
            role=implicit_role(facts),
            name=str(item["name"] or facts.tag),
            facts=facts_of(facts, seen, box),
            attributes=attributes,
            locators=[target.primary, *target.fallbacks] if target else [],
            problem=built.error or "",
            parent=int(item["parent"]) if int(item["parent"]) >= 0 else None,
            press=self.press,
        )

    def pick(self, number: int) -> Picked | None:
        """An element by its number in the page last read."""
        try:
            return self._ask(lambda: self._pick(number))
        except PlaywrightError:
            return None

    def pick_pressed(self, number: int) -> Picked | None:
        """The element a press on the picture means.

        A press on a part of a button, a link or a field means that control,
        which is the one with the id, the name and the test id; a press on a
        label means its field. The part itself is kept as ``part``.
        """
        if not 0 <= number < len(self._items):
            return None
        control = int(self._items[number].get("control", -1))
        if control < 0 or control == number:
            return self.pick(number)
        found = self.pick(control)
        if found is not None:
            found.part = number
        return found

    def pick_at(self, x: float, y: float) -> Picked | None:
        """The element at a point of the picture: the smallest one there, or
        the control it is a part of."""
        across, down = x / self.scale, y / self.scale
        holding = [
            item
            for item in self._items
            if item["left"] <= across < item["right"]
            and item["top"] <= down < item["bottom"]
        ]
        if not holding:
            return None
        found = min(
            holding,
            key=lambda item: (
                (item["right"] - item["left"]) * (item["bottom"] - item["top"]),
                -item["number"],
            ),
        )
        return self.pick_pressed(int(found["number"]))

    def _time(self, locators: list[Locator]) -> Timing:
        driver = self._driver
        if driver is None:
            return Timing(problem=_GONE)
        return Timing(found=timed(driver.count, locators))

    def time(self, locators: list[Locator]) -> Timing:
        """Ask the page for each locator, and time the answer."""
        try:
            return self._ask(lambda: self._time(locators))
        except PlaywrightError as error:
            return Timing(problem=_first_line(error))

    # ── touching ──────────────────────────────────────────────────────────

    # ── screen captures ───────────────────────────────────────────────────

    def picture(self) -> tuple[bytes, str]:
        """A picture of the window as it shows now, as PNG, or why there is none."""
        try:
            return self._ask(lambda: self._page().screenshot(animations="disabled")), ""
        except PlaywrightError as error:
            return b"", _first_line(error)

    def film(self, path: Path) -> str:
        """Start to record the page into ``path``. Returns what went wrong."""

        def job() -> str:
            page = self._page()
            size = page.viewport_size or {"width": 1280, "height": 800}
            page.screencast.start(path=str(path), size=size)
            return ""

        try:
            return self._ask(job)
        except PlaywrightError as error:
            return _first_line(error)

    def stop_film(self) -> str:
        """Stop recording, and write the video. Returns what went wrong, or nothing."""
        try:
            return self._ask(lambda: self._page().screencast.stop() or "")
        except PlaywrightError as error:
            return _first_line(error)

    def browser_name(self) -> str:
        """The browser and its version, such as ``Google Chrome 143.0.7499.40``."""

        def job() -> str:
            page = self._page()
            browser = page.context.browser
            # A saved profile's browser does not say its version: its
            # user agent does, in part.
            version = (
                browser.version
                if browser
                else _version_in(str(page.evaluate("navigator.userAgent")))
            )
            return f"{self.device} {version}".strip()

        try:
            return self._ask(job)
        except PlaywrightError:
            return self.device

    def goto(self, url: str) -> str:
        """Open an address. Returns what went wrong, or nothing."""

        def job() -> str:
            if self._driver is None:
                return _GONE
            return self._driver.goto(url).error or ""

        try:
            return self._ask(job)
        except PlaywrightError as error:
            return _first_line(error)

    def tap(self, x: float, y: float) -> str:
        """Click a point of the picture."""
        across, down = x / self.scale, y / self.scale
        return self._done(lambda: self._page().mouse.click(across, down))

    def swipe(self, direction: str) -> str:
        """Scroll the page: ``up`` shows what is further down."""
        if direction not in DIRECTIONS:
            return f"swipe takes one of: {', '.join(DIRECTIONS)}"

        def scroll() -> None:
            page = self._page()
            size = page.viewport_size or {"width": 1280, "height": 720}
            wide, high = size["width"] * _SCROLL, size["height"] * _SCROLL
            moves = {
                "up": (0, high),
                "down": (0, -high),
                "left": (wide, 0),
                "right": (-wide, 0),
            }
            page.mouse.wheel(*moves[direction])

        return self._done(scroll)

    def key(self, name: str) -> str:
        """Go back a page, load the page again, or press Enter."""
        if name == "back":
            return self._done(lambda: self._page().go_back())
        if name == "reload":
            return self._done(lambda: self._page().reload())
        if name == "enter":
            return self._done(lambda: self._page().keyboard.press("Enter"))
        return f"a page has no key called '{name}'; use one of: {', '.join(KEYS)}"

    def type_text(self, text: str) -> str:
        """Type into the field that has the cursor."""
        return self._done(lambda: self._page().keyboard.type(text))
