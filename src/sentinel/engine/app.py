"""An app on a device, behind the interface the engine uses for a browser.

The device describes its screen as a tree of views. Sentinel reads that tree,
finds a step's element in it by the same kinds of locator a web card has, and
touches the screen where the element is. So compiling, replaying, fallbacks
and self-healing work for an app as they do for a page.

What is the same on every kind of device is here. What Android and iOS call
things, and how each opens an app or presses a key, is in ``android.py`` and
``ios.py``.
"""

import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

from sentinel.config import NetworkInfo
from sentinel.engine.appium import AppiumError, DeviceSession
from sentinel.engine.driver import (
    DriverResult,
    ElementFacts,
    PageSnapshot,
    says_no,
    wait_seconds,
)
from sentinel.models import Locator, Strategy, Verb

ONLY_IN_A_BROWSER = "works in a browser, not in an app"
MAX_SWIPES = 8  # how far a screen is scrolled in search of an element
_FRESH_S = 0.25  # how long one reading of the screen is trusted
_AFTER_TYPING_S = 0.4
_SAID_TEXT = re.compile(r"\[normalize-space\(\)=")
# The paths people and Claude write most: every view, or the views of one
# class, with conditions on their attributes.
_PLAIN_PATH = re.compile(r"^//(\*|[\w.$]+)((?:\[[^\[\]]+\])*)$")
_CONDITION = re.compile(
    r"^(?:(contains|starts-with)\(\s*@([\w-]+)\s*,\s*(['\"])(.*?)\3\s*\)"
    r"|@([\w-]+)\s*=\s*(['\"])(.*?)\6)$"
)
# A place counted through everything a path finds: ``(//a[@b='c'])[2]``.
_COUNTED_PATH = re.compile(r"^\((.+)\)\[(\d+)\]$", re.DOTALL)
DIRECTIONS = ("up", "down", "left", "right")


@dataclass(eq=False)
class Node:
    """One view on the screen.

    A device has its own names for what a view says and is. Each platform
    answers the questions below in its own subclass; everything else about a
    view is asked through them.
    """

    number: int  # its place in the tree, counted from 0
    cls: str  # the kind of view, as the device names it
    attrs: dict[str, str]
    depth: int
    path: str  # where it is in the tree, as an XPath
    element: Any = None
    parent: "Node | None" = None
    children: list["Node"] = field(default_factory=list)

    # The attribute that holds a view's text, for a path that asks for a text,
    # and the one that holds its id.
    TEXT_ATTRIBUTE = "text"
    ID_ATTRIBUTE = "id"
    # True where a view's edges are counted in points, of which a picture of
    # the screen has several pixels each.
    IN_POINTS = False

    def get(self, name: str) -> str:
        """An attribute as the device gave it; empty when it has none."""
        return self.attrs.get(name, "")

    @property
    def text(self) -> str:
        """What the view reads."""
        raise NotImplementedError

    @property
    def label(self) -> str:
        """What a screen reader says for the view."""
        raise NotImplementedError

    @property
    def hint(self) -> str:
        """The grey text of an empty field."""
        raise NotImplementedError

    @property
    def short_id(self) -> str:
        """The view's id, as a person writes it."""
        raise NotImplementedError

    @property
    def ids(self) -> tuple[str, ...]:
        """Every way the view's id can be written in a locator."""
        return (self.short_id,) if self.short_id else ()

    def on(self, flag: str) -> bool:
        """True when the view is ``enabled``, ``checked``, ``focused``,
        ``selected``, ``clickable``, ``checkable``, ``scrollable``, a
        ``password`` field or a ``heading``."""
        raise NotImplementedError

    @property
    def box(self) -> tuple[int, int, int, int]:
        """The view's left, top, right and bottom edge."""
        raise NotImplementedError

    @property
    def role(self) -> str:
        """What the view is to a person: a button, a text, a switch."""
        raise NotImplementedError

    @property
    def value(self) -> str:
        """What a field holds: nothing while it only shows its hint."""
        raise NotImplementedError

    @property
    def kind(self) -> str:
        """The kind of view in one word, for the outline."""
        return self.cls.rpartition(".")[2]

    @property
    def frame(self) -> bool:
        """True for the app or the window itself, which holds every view and
        is none a step is about."""
        return False

    @property
    def shown(self) -> bool:
        """True when the view is on the screen and takes some of it."""
        left, top, right, bottom = self.box
        return self.on("shown") and right > left and bottom > top

    @property
    def centre(self) -> tuple[int, int]:
        """The middle of the view: where a finger touches it."""
        left, top, right, bottom = self.box
        return (left + right) // 2, (top + bottom) // 2

    @property
    def name(self) -> str:
        """What the view is called: its text, else its description or hint."""
        return self.text or self.label or self.hint

    @staticmethod
    def app_of(nodes: list["Node"]) -> str:
        """The app that is on the screen, as the device names it."""
        raise NotImplementedError


def _same(actual: str, wanted: str, exact: bool) -> bool:
    if exact:
        return actual == wanted.strip()
    return wanted.strip().casefold() in actual.casefold()


class Screen:
    """Everything on the screen at one moment."""

    def __init__(self, source: str, kind: type[Node]) -> None:
        self.nodes: list[Node] = []
        self._kind = kind
        try:
            self._root = ElementTree.fromstring(source)
        except ElementTree.ParseError:
            self._root = ElementTree.Element("hierarchy")
        self._by_element: dict[int, Node] = {}
        for element in self._root:
            self._add(element, None, 0, f"/{self._root.tag}")

    def _add(self, element: Any, parent: Node | None, depth: int, base: str) -> None:
        siblings = parent.element if parent else self._root
        alike = [item for item in siblings if item.tag == element.tag]
        path = f"{base}/{element.tag}[{alike.index(element) + 1}]"
        cls = element.get("class") or element.tag
        node = self._kind(len(self.nodes), cls, dict(element.attrib), depth, path)
        node.element, node.parent = element, parent
        if parent is not None:
            parent.children.append(node)
        self.nodes.append(node)
        self._by_element[id(element)] = node
        for child in element:
            self._add(child, node, depth + 1, path)

    @property
    def app(self) -> str:
        """The app that is on the screen, as the device names it."""
        return self._kind.app_of(self.nodes)

    def _by_conditions(self, path: str) -> list[Node] | None:
        """The views a path such as ``//*[contains(@text, 'Box')]`` finds; None
        for a path that is not of that plain kind."""
        found = _PLAIN_PATH.match(path)
        if not found:
            return None
        tests: list[tuple[str, str, str]] = []
        for part in re.findall(r"\[([^\[\]]+)\]", found.group(2)):
            for condition in re.split(r"\s+and\s+", part.strip()):
                read = _CONDITION.match(condition.strip())
                if not read:
                    return None
                how = read.group(1) or "equals"
                tests.append(
                    (
                        how,
                        read.group(2) or read.group(5),
                        read.group(4) or read.group(7) or "",
                    )
                )

        def holds(node: Node) -> bool:
            for how, name, wanted in tests:
                actual = node.get(name)
                if how == "contains" and wanted not in actual:
                    return False
                if how == "starts-with" and not actual.startswith(wanted):
                    return False
                if how == "equals" and actual != wanted:
                    return False
            return True

        kind = found.group(1)
        return [node for node in self.nodes if kind in ("*", node.cls) and holds(node)]

    def _by_path(self, path: str) -> list[Node]:
        """The views an XPath finds: a path with conditions on attributes, or
        one that names its way through the tree."""
        counted = _COUNTED_PATH.match(path.strip())
        if counted:
            # The tree is searched one step at a time, so a place among all
            # that a whole path finds is counted here, from 1.
            place = int(counted.group(2))
            return self._by_path(counted.group(1))[max(place, 1) - 1 : place]
        # A path Sentinel wrote itself asks for a text; a view keeps its text
        # in an attribute.
        path = _SAID_TEXT.sub(f"[@{self._kind.TEXT_ATTRIBUTE}=", path.strip())
        plain = self._by_conditions(path)
        if plain is not None:
            return plain
        top = f"/{self._root.tag}"
        if path.startswith(top):
            path = "." + path.removeprefix(top)
        elif path.startswith("//"):
            path = "." + path
        try:
            found = self._root.findall(path)
        except SyntaxError, KeyError:
            return []
        return [
            self._by_element[id(item)] for item in found if id(item) in self._by_element
        ]

    def find(self, locator: Locator) -> list[Node]:
        """The views a locator points at, in the order they are on the screen."""
        value, exact = locator.value, locator.exact
        match locator.strategy:
            case Strategy.TEST_ID:
                found = [node for node in self.nodes if value in node.ids]
            case Strategy.LABEL:
                found = [
                    n for n in self.nodes if n.label and _same(n.label, value, exact)
                ]
            case Strategy.TEXT:
                found = [
                    n for n in self.nodes if n.text and _same(n.text, value, exact)
                ]
            case Strategy.PLACEHOLDER:
                found = [
                    n for n in self.nodes if n.hint and _same(n.hint, value, exact)
                ]
            case Strategy.ROLE:
                found = [
                    node
                    for node in self.nodes
                    if node.role == value
                    and (
                        locator.name is None
                        or any(
                            _same(said, locator.name, exact)
                            for said in (node.text, node.label, node.hint)
                            if said
                        )
                    )
                ]
            case Strategy.XPATH:
                found = self._by_path(value)
            case _:
                found = []  # CSS, alt and title belong to web pages
        if locator.nth is not None:
            return found[locator.nth : locator.nth + 1] if locator.nth >= 0 else []
        return found

    def listed(self) -> list[Node]:
        """The views worth a line in the outline: those that are shown, and
        say or do something."""
        return [
            node
            for node in self.nodes
            if node.shown
            and not node.frame
            and (
                node.name
                or node.on("clickable")
                or node.on("checkable")
                or node.on("scrollable")
            )
        ]


def _line(ref: str, node: Node, depth: int) -> str:
    """One line of the outline: ``e4 textbox "Search" id=q hint="Search records"``."""
    parts = [" " * depth + ref, node.role or node.kind]
    if node.name:
        parts.append(f'"{node.name[:80]}"')
    if node.short_id:
        parts.append(f"id={node.short_id}")
    if node.label and node.label != node.name:
        parts.append(f'label="{node.label[:60]}"')
    if node.hint and node.hint != node.name:
        parts.append(f'hint="{node.hint[:60]}"')
    for flag in ("checked", "selected", "scrollable", "password"):
        if node.on(flag):
            parts.append(flag)
    if not node.on("enabled"):
        parts.append("disabled")
    return " ".join(parts)


def _no(what: str) -> DriverResult:
    return DriverResult(success=False, error=f"{what} {ONLY_IN_A_BROWSER}")


class AppDriver:  # pylint: disable=too-many-public-methods
    """``BrowserDriver`` for an app on a device, on top of an Appium session.

    How an app is opened, which keys a device has and what the screen the app
    is on is called differ per platform: a subclass says so.
    """

    NODE: type[Node] = Node

    def __init__(
        self, session: DeviceSession, app_id: str = "", pace: float = 1.0
    ) -> None:
        self._session = session
        self._app_id = app_id
        # How long the app is given to react, as a share of the usual time.
        self._pace = pace
        self._screen: Screen | None = None
        self._said = ""  # the screen as the device last described it
        self._read_at = 0.0
        self._refs: dict[str, Node] = {}
        self._outlined: Screen | None = None  # the screen the refs belong to

    # ── reading the screen ────────────────────────────────────────────────

    def look(self, fresh: bool = False) -> Screen:
        """What is on the screen now; one reading serves for a moment."""
        stale = time.monotonic() - self._read_at > _FRESH_S
        if fresh or stale or self._screen is None:
            try:
                self._said = self._session.source()
            except AppiumError:
                self._said = "<hierarchy/>"
            self._screen = Screen(self._said, self.NODE)
            self._read_at = time.monotonic()
        return self._screen

    def _changed(self) -> None:
        """The screen was touched: the next reading must be a new one."""
        self._read_at = 0.0

    def _first(self, locator: Locator) -> Node | None:
        found = self.look().find(locator)
        return found[0] if found else None

    def url(self) -> str:
        """The app on the screen and, where the device says, its current screen."""
        return self.look().app

    def title(self) -> str:
        """The app on the screen, as the device names it."""
        return self.look().app

    def _start(self, app: str) -> None:
        """Close an app if it is open, and open it."""
        raise NotImplementedError

    def _follow(self, link: str) -> None:
        """Open a link in the card's app."""
        raise NotImplementedError

    def _key(self, name: str) -> str:
        """Press a key of the device; returns why it could not be, or nothing."""
        raise NotImplementedError

    def _leave(self) -> None:
        """Close what is open on top of the screen, such as a list of options."""
        self._key("back")

    def settle(self) -> None:
        """Give the app a moment to draw what a touch caused."""
        time.sleep(0.35 * self._pace)
        self._changed()

    def count(self, locator: Locator) -> int:
        """How many views a locator matches right now."""
        return len(self.look().find(locator))

    def read(
        self, locator: Locator, what: str, name: str | None = None, limit: int = 200
    ) -> list[str]:
        """Text, value or an attribute of every match. An app has no CSS."""
        nodes = self.look().find(locator)[:limit]
        if what == "text":
            return [node.text or node.label for node in nodes]
        if what == "value":
            return [node.value for node in nodes]
        if what == "attribute" and name:
            return [node.get(name) for node in nodes]
        return []

    def state(self, locator: Locator, what: str) -> bool:
        """Whether the first match is visible, enabled, checked or focused."""
        node = self._first(locator)
        if node is None:
            return False
        if what == "visible":
            return node.shown
        if what == "checked":
            return node.on("checked") or node.on("selected")
        return node.on(what)

    def screenshot(self, path: Path) -> bool:
        """Save a picture of the screen; False if it could not be taken."""
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(self._session.screenshot())
        except AppiumError, OSError, ValueError:
            return False
        return True

    def picture(self) -> bytes:
        """A picture of the screen, as PNG; nothing when it could not be taken."""
        try:
            return self._session.screenshot()
        except AppiumError, ValueError:
            return b""

    def start_recording(self) -> str:
        """Have Appium record the screen. Returns what went wrong, or nothing."""
        try:
            self._session.start_recording()
        except AppiumError as error:
            return str(error)
        return ""

    def stop_recording(self) -> tuple[bytes, str]:
        """Stop recording: the video, as MP4, or why there is none."""
        try:
            video = self._session.stop_recording()
        except (AppiumError, ValueError) as error:
            return b"", str(error)
        return (video, "") if video else (b"", "Appium recorded nothing.")

    # ── the outline Claude reads, and what it says about one view ─────────

    def snapshot(self, max_chars: int) -> PageSnapshot:
        """Outline the screen and give each listed view a ref."""
        screen = self.look(fresh=True)
        self._outlined, self._refs = screen, {}
        lines: list[str] = []
        depths: dict[int, int] = {}
        used, truncated = 0, False
        for node in screen.listed():
            above = node.parent
            while above is not None and above.number not in depths:
                above = above.parent
            depth = depths[above.number] + 1 if above is not None else 0
            ref = f"e{len(self._refs) + 1}"
            line = _line(ref, node, depth)
            if used + len(line) + 1 > max_chars:
                truncated = True
                break
            depths[node.number] = depth
            self._refs[ref] = node
            lines.append(line)
            used += len(line) + 1
        return PageSnapshot(
            text="\n".join(lines),
            count=len(lines),
            truncated=truncated,
            url=self.url(),
            title=screen.app,
        )

    def facts(self, ref: str) -> ElementFacts | None:
        """Describe the view carrying a ref from the last outline."""
        node = self._refs.get(ref)
        if node is None:
            return None
        return ElementFacts(
            tag=node.cls,
            role=node.role,
            test_id=node.short_id,
            test_attr=self.NODE.ID_ATTRIBUTE,
            aria_label=node.label,
            placeholder=node.hint,
            text=node.text,
            own_text=node.text,
            accessible_name=node.name,
            xpath=node.path,
        )

    def matches_ref(self, locator: Locator, ref: str) -> bool:
        """True when a locator finds exactly the view carrying ``ref``."""
        node = self._refs.get(ref)
        if node is None or self._outlined is None:
            return False
        return self._outlined.find(locator) == [node]

    def frame_path(self, ref: str) -> list[str]:
        """An app has no frames."""
        del ref
        return []

    def row_texts(self, ref: str) -> list[str]:
        """The other texts of the row a view sits in: those next to it."""
        node = self._refs.get(ref)
        row = node.parent if node else None
        if node is None or row is None:
            return []
        return [item.text for item in row.children if item is not node and item.text]

    def tag(self, locator: Locator) -> str | None:
        """Give the first view a locator matches a ref, as an outline would."""
        screen = self._outlined or self.look()
        found = screen.find(locator)
        if not found:
            return None
        self._outlined = screen
        ref = f"e{len(self._refs) + 1}"
        self._refs[ref] = found[0]
        return ref

    def mark(self, node: Node, screen: Screen) -> str:
        """Give one view of a screen a ref, as an outline would."""
        if self._outlined is not screen:
            self._outlined, self._refs = screen, {}
        ref = f"e{len(self._refs) + 1}"
        self._refs[ref] = node
        return ref

    def place(self, locator: Locator) -> Locator:
        """An app has no frames: a locator is where it is."""
        return locator

    def clear_refs(self) -> None:
        """Forget the refs of the last outline."""
        self._refs, self._outlined = {}, None

    # ── touching the screen ───────────────────────────────────────────────

    def goto(self, url: str) -> DriverResult:
        """Open the card's app afresh, another app by its package, or a link."""
        target = url.strip()
        try:
            if "://" in target:
                self._follow(target)
            else:
                app = target if "." in target else self._app_id
                if not app:
                    return DriverResult(
                        success=False,
                        error="the card names no app: give it one in its settings",
                    )
                self._start(app)
                self._wait_for(app)
        except AppiumError as error:
            return DriverResult(success=False, error=str(error))
        self.settle()
        return DriverResult()

    def _wait_for(self, app: str, patience_s: float = 10.0) -> None:
        """Wait until an app that was just opened has drawn its first screen."""
        deadline = time.monotonic() + patience_s
        while time.monotonic() < deadline:
            screen = self.look(fresh=True)
            if screen.app == app and screen.listed():
                return
            time.sleep(0.3)

    def touch(self, x: int, y: int) -> DriverResult:
        """Touch a point of the screen, wherever it is."""
        try:
            self._session.tap(x, y)
        except AppiumError as error:
            return DriverResult(success=False, error=str(error))
        self.settle()
        return DriverResult()

    def type_text(self, text: str) -> DriverResult:
        """Type into the field that has the keyboard."""
        try:
            self._session.type_text(text)
        except AppiumError as error:
            return DriverResult(success=False, error=str(error))
        time.sleep(_AFTER_TYPING_S * self._pace)
        self._changed()
        return DriverResult()

    def _whole(self) -> tuple[int, int, int, int]:
        """The edges of the screen."""
        screen = self.look()
        return screen.nodes[0].box if screen.nodes else (0, 0, 1080, 1920)

    def _swipe(
        self, direction: str, within: Node | None = None, duration_ms: int = 450
    ) -> None:
        """Move the content of the screen, or of one list. ``up`` moves it
        up, which shows what is below. A shorter swipe is a flick, which
        sends the content further."""
        left, top, right, bottom = within.box if within else self._whole()
        across, down = (left + right) // 2, (top + bottom) // 2
        reach_x, reach_y = (right - left) * 3 // 10, (bottom - top) * 3 // 10
        ends = {
            "up": ((across, down + reach_y), (across, down - reach_y)),
            "down": ((across, down - reach_y), (across, down + reach_y)),
            "left": ((across + reach_x, down), (across - reach_x, down)),
            "right": ((across - reach_x, down), (across + reach_x, down)),
        }
        start, end = ends[direction]
        self._session.swipe(start, end, duration_ms)
        self.settle()

    def locator_order(self, usual: tuple[Strategy, ...]) -> tuple[Strategy, ...]:
        """In an app, a view's id comes first: it stays when the wording changes,
        and a text often is what the app is showing at that moment."""
        first = (Strategy.TEST_ID, Strategy.LABEL)
        return first + tuple(item for item in usual if item not in first)

    def reveal(self, locator: Locator) -> bool:
        """Scroll until a view is on the screen: down to the end, then back up.

        A long list only holds the rows that are showing, so a view further
        down is not there to be found until the list is scrolled to it.
        """
        self.look(fresh=True)
        for direction in ("up", "down"):
            for _ in range(MAX_SWIPES):
                # Each swipe costs one reading of the screen: a long screen
                # takes seconds to describe itself.
                before = self._said
                try:
                    self._swipe(direction)
                except AppiumError:
                    return False
                if self.look(fresh=True).find(locator):
                    return True
                if self._said == before:
                    break  # the end of what can be scrolled
        return False

    def _to_the_end(self, direction: str) -> None:
        """Swipe until a swipe moves nothing: the end of what can be scrolled."""
        for _ in range(MAX_SWIPES):
            before = self._session.source()
            self._swipe(direction)
            if self._session.source() == before:
                break

    def _on_screen(self, verb: Verb, value: str) -> DriverResult:
        """An action that needs no view: a key, a swipe, scrolling to an end."""
        if verb is Verb.PRESS:
            problem = self._key(value.lower() or "enter")
            if problem:
                return DriverResult(success=False, error=problem)
        elif verb is Verb.SWIPE:
            if value.lower() not in DIRECTIONS:
                return DriverResult(
                    success=False,
                    error=f"swipe takes one of: {', '.join(DIRECTIONS)}",
                )
            self._swipe(value.lower())
        elif verb is Verb.SCROLL_TO:
            self._to_the_end("down" if value.lower() == "top" else "up")
        else:
            return _no(f"'{verb.value}'")
        return DriverResult()

    def _tick(self, locator: Locator, wanted: bool) -> None:
        node = self._first(locator)
        if node is None or node.on("checked") is wanted:
            return
        self._session.tap(*node.centre)
        self.settle()
        after = self._first(locator)
        if after is not None and after.on("checked") is not wanted:
            raise AppiumError(
                f"touching it did not turn it {'on' if wanted else 'off'}"
            )

    def _choose(self, node: Node, label: str) -> None:
        """Open a dropdown and touch the option that reads ``label``."""
        self._session.tap(*node.centre)
        self.settle()
        option = Locator(strategy=Strategy.TEXT, value=label)
        found = self.look(fresh=True).find(option)
        if not found:
            self._leave()
            raise AppiumError(f"the list has no option '{label}'")
        self._session.tap(*found[0].centre)

    def _write(self, node: Node, text: str, clear: bool) -> None:
        """Give a view a text: it is touched, and the field that takes the
        keyboard is typed into."""
        self._session.tap(*node.centre)
        self._session.type_text(text, clear=clear)

    def _act(self, verb: Verb, locator: Locator, value: str) -> DriverResult:
        node = self._first(locator)
        if node is None:
            return DriverResult(success=False, error="the element is not on the screen")
        if verb in (Verb.CLICK, Verb.FOCUS):
            self._session.tap(*node.centre)
        elif verb is Verb.DOUBLE_CLICK:
            self._session.tap(*node.centre)
            self._session.tap(*node.centre)
        elif verb is Verb.LONG_PRESS:
            self._session.tap(*node.centre, hold_ms=900)
        elif verb in (Verb.FILL, Verb.TYPE, Verb.CLEAR):
            self._write(
                node, "" if verb is Verb.CLEAR else value, verb is not Verb.TYPE
            )
            # The keyboard needs a moment before it takes the next key, such
            # as the Enter that sends what was typed.
            time.sleep(_AFTER_TYPING_S * self._pace)
        elif verb is Verb.PRESS:
            self._session.tap(*node.centre)
            return self._on_screen(verb, value)
        elif verb is Verb.SELECT:
            self._choose(node, value)
        elif verb in (Verb.CHECK, Verb.UNCHECK):
            self._tick(locator, verb is Verb.CHECK and not says_no(value))
        elif verb is Verb.SWIPE:
            if value.lower() not in DIRECTIONS:
                return DriverResult(
                    success=False,
                    error=f"swipe takes one of: {', '.join(DIRECTIONS)}",
                )
            self._swipe(value.lower(), node)
        elif verb is Verb.SCROLL_TO:
            pass  # it was scrolled to when it was found
        else:
            return _no(f"'{verb.value}'")
        return DriverResult()

    def perform(
        self, verb: Verb, locator: Locator | None, value: str | None, timeout_ms: int
    ) -> DriverResult:
        """Do an action on the screen, or on the view a locator points at."""
        del timeout_ms
        text = (value or "").strip()
        try:
            if verb is Verb.WAIT:
                time.sleep(wait_seconds(value))
                return DriverResult()
            if locator is None:
                result = self._on_screen(verb, text)
            else:
                # What is typed goes in as it was written, spaces included.
                typed = value or "" if verb in (Verb.FILL, Verb.TYPE) else text
                result = self._act(verb, locator, typed)
        except AppiumError as error:
            return DriverResult(success=False, error=str(error))
        finally:
            self._changed()
        return result

    # ── what only a browser has ───────────────────────────────────────────

    def collect(self, locator: Locator, **options: Any) -> dict[str, Any] | None:
        """Tables are read from web pages only: an app gives nothing."""
        del locator, options
        nothing: dict[str, Any] | None = None
        return nothing

    def run_axe(self, options: dict[str, Any], scope: str | None) -> DriverResult:
        """Accessibility scans need a web page."""
        del options, scope
        return _no("An accessibility scan")

    def reload(self, hard: bool = False) -> DriverResult:
        """An app has no refresh."""
        del hard
        return _no("Refreshing")

    def clear_cookies(self, name: str = "") -> DriverResult:
        """An app has no cookies."""
        del name
        return _no("Clearing cookies")

    def set_network(self, network: NetworkInfo) -> DriverResult:
        """The connection of a device is not changed from here."""
        del network
        return _no("Changing the connection")

    def set_cookie(self, name: str, value: str, url: str) -> bool:
        """An app has no cookies."""
        del name, value, url
        return False

    def set_storage(
        self, name: str, value: str, site: str, session: bool = False
    ) -> DriverResult:
        """An app has no browser storage."""
        del name, value, site, session
        return _no("Browser storage")

    def set_header(self, name: str, value: str) -> DriverResult:
        """The requests of an app are its own."""
        del name, value
        return _no("A header for every request")

    def page_texts(self) -> dict[str, Any]:
        """Localization checks read web pages."""
        return {"lang": "", "texts": []}

    def locale_facts(self, locale: str) -> dict[str, Any]:
        """Localization checks read web pages."""
        del locale
        return {}
