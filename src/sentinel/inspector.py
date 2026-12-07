"""The Inspector: the screen of a device as a picture, and the locators of
what is on it.

A person presses an element on the picture. Sentinel says what the device
tells about that element and which locators find it and nothing else, built
the way a compiled step gets its locators: each guess is kept only when the
screen confirms it. A locator can then go into a card as a step that needs no
AI.

Nothing on the device is changed by looking. The screen is touched only when
a person asks for a tap, a swipe, a key or some typing.
"""

import struct
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sentinel.i18n import later
from sentinel.config import Settings
from sentinel.engine.app import DIRECTIONS, AppDriver, Node, Screen
from sentinel.engine.device import DeviceSessions
from sentinel.engine.locators import MAX_LOCATORS, build_target
from sentinel.models import Card, Check, Locator, Step, StepType, Strategy, Verb
from sentinel.platforms import Platform

# What a step added from the Inspector does with the element.
TAP = "tap"
TYPE = "type"
VISIBLE = "visible"
TEXT = "text"
USES: dict[str, str] = {
    TAP: later("Tap it"),
    TYPE: later("Type into it"),
    VISIBLE: later("Check that it is visible"),
    TEXT: later("Check what it reads"),
}
# The yes-or-no things a device says about a view, in the order they are shown.
FLAGS = (
    "enabled",
    "clickable",
    "checkable",
    "checked",
    "selected",
    "focused",
    "scrollable",
    "password",
    "heading",
)
KEYS = ("back", "home", "enter")
_PNG = b"\x89PNG\r\n\x1a\n"
_NAME_LENGTH = 40


def picture_size(picture: bytes) -> tuple[int, int]:
    """How wide and how high a PNG picture is, in pixels; 0, 0 for none."""
    if len(picture) < 24 or not picture.startswith(_PNG):
        return 0, 0
    width, height = struct.unpack(">II", picture[16:24])
    return int(width), int(height)


@dataclass(frozen=True)
class Mark:
    """One view on the picture: where it is, and what it is called."""

    number: int  # the view's place in the screen's tree
    box: tuple[int, int, int, int]  # left, top, right, bottom, in the picture
    kind: str
    name: str


@dataclass
class View:
    """The screen at one moment: its picture and the views on it."""

    picture: bytes = b""
    width: int = 0
    height: int = 0
    app: str = ""
    marks: list[Mark] = field(default_factory=list)
    problem: str = ""


@dataclass
class Picked:
    """One view a person pressed: what the device says about it, and the
    locators that find it and nothing else, the first one tried first."""

    number: int
    box: tuple[int, int, int, int]  # in the picture
    kind: str
    role: str
    name: str
    facts: list[tuple[str, str]] = field(default_factory=list)
    attributes: dict[str, str] = field(default_factory=dict)
    locators: list[Locator] = field(default_factory=list)
    problem: str = ""
    parent: int | None = None
    # The part of it that was pressed, when the press meant the control the
    # part belongs to: the span inside a button.
    part: int | None = None
    press: str = "tap"  # what touching it is called: a finger taps, a mouse clicks


@dataclass
class Timing:
    """How long the locators of an element took to find it, just now.

    A browser is asked for each locator, so each has a time of its own. A
    device's screen is read once and looked into: ``reading_ms`` is that one
    reading, which every locator needs, and each locator's own time is the
    looking alone.
    """

    reading_ms: float = 0.0
    # For each locator, in the order they were given: how long finding took,
    # and how many elements it found.
    found: list[tuple[float, int]] = field(default_factory=list)
    problem: str = ""


TIMED = 5  # how often a locator is tried; the middle time is the one shown


def middle(times: list[float]) -> float:
    """The middle of some times: one slow try does not speak for the others."""
    ordered = sorted(times)
    return ordered[len(ordered) // 2] if ordered else 0.0


def timed(
    count: Callable[[Locator], int], locators: list[Locator]
) -> list[tuple[float, int]]:
    """For each locator: how long ``count`` took to say how many elements it
    finds, the middle of several tries, and that number."""
    found = []
    for locator in locators:
        tries, many = [], 0
        for _ in range(TIMED):
            began = time.perf_counter()
            many = count(locator)
            tries.append((time.perf_counter() - began) * 1000)
        found.append((middle(tries), many))
    return found


def ms_text(ms: float) -> str:
    """A time for a person to read: ``0.3 ms``, ``4.2 ms``, ``42 ms``."""
    if ms < 10:
        return f"{ms:.1f} ms"
    return f"{ms:.0f} ms"


def area(box: tuple[int, int, int, int]) -> int:
    """How much of the screen a box takes."""
    left, top, right, bottom = box
    return max(right - left, 0) * max(bottom - top, 0)


def pressable(screen: Screen) -> list[Node]:
    """The views a person can press on the picture: those that are shown."""
    return [node for node in screen.nodes if node.shown and not node.frame]


def node_at(screen: Screen, x: float, y: float) -> Node | None:
    """The view at a point, in the units the device counts in.

    Of the views that hold the point, the smallest: a button, and not the
    row or the screen it sits in. Of two of one size, the one further down
    the tree, which is drawn on top.
    """
    holding = [
        node
        for node in pressable(screen)
        if node.box[0] <= x < node.box[2] and node.box[1] <= y < node.box[3]
    ]
    if not holding:
        return None
    return min(holding, key=lambda node: (area(node.box), -node.number))


def facts_of(node: Node) -> list[tuple[str, str]]:
    """What the device says about a view, as rows of a name and a value."""
    left, top, right, bottom = node.box
    # An empty field reads its hint, which is not its text.
    only_hint = bool(node.hint) and node.text == node.hint and not node.value
    rows = [
        (later("Kind"), node.cls),
        (later("Role"), node.role),
        (later("Id"), node.short_id),
        (later("Text"), "" if only_hint else node.text),
        (later("Label"), node.label),
        (later("Hint"), node.hint),
        (later("Value"), node.value if node.value != node.text else ""),
        (later("Is"), ", ".join(flag for flag in FLAGS if node.on(flag))),
        (later("Place"), f"{left}, {top} · {right - left} × {bottom - top}"),
    ]
    return [(name, value) for name, value in rows if value]


def name_of(node: Node) -> str:
    """What a view is called in a step: its words, else its id, else its kind."""
    words = " ".join(node.name.split())
    if len(words) > _NAME_LENGTH:
        words = words[: _NAME_LENGTH - 1].rstrip() + "…"
    return words or node.short_id or node.kind


def locator_yaml(locator: Locator) -> str:
    """A locator as it is written in a card's options: one line of YAML."""
    import yaml

    raw = locator.model_dump(mode="json", exclude_defaults=True)
    line = yaml.safe_dump(raw, default_flow_style=True, sort_keys=False, width=10**6)
    return line.strip()


def step_for(picked: Picked, use: str, value: str = "") -> Step:
    """A step that does ``use`` with a picked view, found by its locators.

    The step carries its locators as options, so it never uses Claude.

    Raises:
        ValueError: When no locator finds the view, or ``use`` is not known.
    """
    if not picked.locators:
        raise ValueError("no locator finds this element on its own")
    first, *others = (
        locator.model_dump(mode="json", exclude_defaults=True)
        for locator in picked.locators
    )
    options: dict[str, Any] = {"locator": first}
    if others:
        options["fallbacks"] = others
    kind = picked.role or picked.kind
    # A view with no words and no id is called by its kind alone.
    what = f"the {kind}" if picked.name == picked.kind else f"the {kind} {picked.name}"
    if use == TAP:
        options["verb"] = Verb.CLICK.value
        text = f"{picked.press} {what}"
        return Step(type=StepType.ACTION, text=text, options=options)
    if use == TYPE:
        options |= {"verb": Verb.FILL.value, "value": value}
        text = f'type "{value}" into {what}'
        return Step(type=StepType.ACTION, text=text, options=options)
    if use == VISIBLE:
        options["check"] = Check.VISIBLE.value
        return Step(type=StepType.ASSERT, text=f"{what} is visible", options=options)
    if use == TEXT:
        options |= {"check": Check.TEXT.value, "expected": value, "match": "equals"}
        text = f'{what} says "{value}"'
        return Step(type=StepType.ASSERT, text=text, options=options)
    raise ValueError(f"an element is not used to '{use}'")


class Inspector:
    """One device, looked at: its screen, the view a person pressed, a finger.

    ``scale`` is how many pixels of the picture one unit of the device takes:
    Android counts in pixels, iOS in points.
    """

    keys = KEYS  # the keys the page offers
    press = "tap"

    def __init__(
        self,
        driver: AppDriver,
        order: tuple[Strategy, ...],
        device: str = "",
        close: Callable[[], None] | None = None,
    ) -> None:
        self._driver = driver
        self._order = driver.locator_order(order)
        self._close = close
        self._screen: Screen | None = None
        self.scale = 1.0
        self.device = device
        self._film: Path | None = None  # where a recording goes, while one is made

    @classmethod
    def open(
        cls, settings: Settings, platform: Platform, device: str = ""
    ) -> "tuple[Inspector | None, str]":
        """Reach a device as it is. Returns the Inspector, or why there is none."""
        card = Card(name="Inspector", platform=platform)
        sessions = DeviceSessions(settings, card, platform)
        found = sessions.attach(device)
        if found.driver is None:
            sessions.close()
            return None, found.error or "The device could not be reached."
        opened = cls(found.driver, settings.locator_order, found.device, sessions.close)
        return opened, ""

    def close(self) -> None:
        """Let the device go, and stop Appium if it was started for this."""
        if self._close is not None:
            self._close()
            self._close = None

    # ── looking ───────────────────────────────────────────────────────────

    def _in_picture(self, box: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
        left, top, right, bottom = (round(edge * self.scale) for edge in box)
        return left, top, right, bottom

    def look(self) -> View:
        """Read the screen anew: its picture, and every view that is shown."""
        screen = self._driver.look(fresh=True)
        picture = self._driver.picture()
        width, height = picture_size(picture)
        if not picture or not width:
            return View(problem="The device gave no picture of its screen.")
        self._screen = screen
        self.scale = 1.0
        if screen.nodes and self._driver.NODE.IN_POINTS:
            wide = screen.nodes[0].box[2] - screen.nodes[0].box[0]
            self.scale = width / wide if wide > 0 else 1.0
        marks = [
            Mark(node.number, self._in_picture(node.box), node.kind, name_of(node))
            for node in pressable(screen)
        ]
        # The biggest first: drawn in this order, a small view lies on top
        # of the one that holds it, as the press on the picture chooses.
        marks.sort(key=lambda mark: (-area(mark.box), mark.number))
        return View(picture, width, height, screen.app, marks)

    # ── captures ──────────────────────────────────────────────────────────

    def picture(self) -> tuple[bytes, str]:
        """A picture of the screen as it shows now, as PNG, or why there is none."""
        picture = self._driver.picture()
        if not picture_size(picture)[0]:
            return b"", "The device gave no picture of its screen."
        return picture, ""

    def film(self, path: Path) -> str:
        """Have Appium record the screen, to be written into ``path`` when it
        stops. Returns what went wrong, or nothing.

        Appium records a real iPhone this way, with FFmpeg on its PATH.
        """
        problem = self._driver.start_recording()
        self._film = None if problem else path
        return problem

    def stop_film(self) -> str:
        """Stop recording, and write the video. Returns what went wrong, or nothing."""
        path, self._film = self._film, None
        if path is None:
            return "Nothing is being recorded."
        video, problem = self._driver.stop_recording()
        if video:
            try:
                path.write_bytes(video)
            except OSError as error:
                return str(error)
        return problem

    def pick_at(self, x: float, y: float) -> Picked | None:
        """The view at a point of the picture, with its locators."""
        if self._screen is None:
            return None
        node = node_at(self._screen, x / self.scale, y / self.scale)
        return self._picked(node) if node is not None else None

    def pick(self, number: int) -> Picked | None:
        """A view by its place in the tree of the screen last read."""
        if self._screen is None or not 0 <= number < len(self._screen.nodes):
            return None
        return self._picked(self._screen.nodes[number])

    def pick_pressed(self, number: int) -> Picked | None:
        """The view a press on the picture means: on a device, that view."""
        return self.pick(number)

    def _picked(self, node: Node) -> Picked:
        screen = self._screen
        assert screen is not None  # nosec B101: a view is picked from a screen
        ref = self._driver.mark(node, screen)
        try:
            built = build_target(
                self._driver, ref, self._order, max_locators=MAX_LOCATORS
            )
        finally:
            self._driver.clear_refs()
        target = built.target
        above = node.parent
        while above is not None and (above.frame or not above.shown):
            above = above.parent
        return Picked(
            number=node.number,
            box=self._in_picture(node.box),
            kind=node.kind,
            role=node.role,
            name=name_of(node),
            facts=facts_of(node),
            attributes={key: value for key, value in node.attrs.items() if value},
            locators=[target.primary, *target.fallbacks] if target else [],
            problem=built.error or "",
            parent=above.number if above is not None else None,
        )

    def focused(self) -> Picked | None:
        """The field the device says has the keyboard, on the screen last read."""
        if self._screen is None:
            return None
        holding = [node for node in pressable(self._screen) if node.on("focused")]
        return self._picked(holding[-1]) if holding else None

    def time(self, locators: list[Locator]) -> Timing:
        """Read the screen anew and time each locator on it."""
        began = time.perf_counter()
        screen = self._driver.look(fresh=True)
        reading = (time.perf_counter() - began) * 1000
        if not screen.nodes:
            return Timing(problem="The device gave nothing of its screen to look in.")
        found = timed(lambda locator: len(screen.find(locator)), locators)
        return Timing(reading_ms=reading, found=found)

    # ── touching ──────────────────────────────────────────────────────────

    def restart(self, app: str) -> str:
        """Close an app and open it again, as a run opens the app of a card."""
        return self._driver.goto(app).error or ""

    def tap(self, x: float, y: float) -> str:
        """Touch a point of the picture. Returns what went wrong, or nothing."""
        done = self._driver.touch(round(x / self.scale), round(y / self.scale))
        return done.error or ""

    def swipe(self, direction: str) -> str:
        """Drag a finger over the screen: ``up`` shows what is further down."""
        if direction not in DIRECTIONS:
            return f"swipe takes one of: {', '.join(DIRECTIONS)}"
        return self._driver.perform(Verb.SWIPE, None, direction, 0).error or ""

    def key(self, name: str) -> str:
        """Press a key of the device, such as ``back`` or ``home``."""
        return self._driver.perform(Verb.PRESS, None, name, 0).error or ""

    def type_text(self, text: str) -> str:
        """Type into the field that has the keyboard."""
        return self._driver.type_text(text).error or ""
