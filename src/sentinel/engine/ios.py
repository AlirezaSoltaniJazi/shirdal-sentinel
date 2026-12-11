"""What iOS calls things: its views, its keys, and how an app is opened."""

import struct
import time
import zlib
from collections.abc import Iterator

from sentinel.engine.app import AppDriver, Node, Screen
from sentinel.engine.appium import AppiumError
from sentinel.models import Locator, Strategy

_PREFIX = "XCUIElementType"
_FIELDS = ("TextField", "SecureTextField", "SearchField", "TextView")
_ROLES: dict[str, str] = {
    "Button": "button",
    "Link": "link",
    "StaticText": "text",
    "Switch": "switch",
    "Toggle": "switch",
    "CheckBox": "checkbox",
    "RadioButton": "radio",
    "Image": "img",
    "Icon": "img",
    "Slider": "slider",
    "PickerWheel": "combobox",
    "Picker": "combobox",
    "ProgressIndicator": "progressbar",
    "ActivityIndicator": "progressbar",
    "Table": "list",
    "CollectionView": "list",
    "WebView": "document",
    "Alert": "dialog",
    "Sheet": "dialog",
    "TabBar": "tablist",
    **dict.fromkeys(_FIELDS, "textbox"),
}
_TOUCHED = ("Button", "Link", "Cell", "Switch", "Toggle", "Key", "MenuItem")
_SCROLLED = ("Table", "CollectionView", "ScrollView", "WebView")
KEYS = ("enter", "back", "home")
_WHEEL = "PickerWheel"
_PICKERS = ("Picker", "DatePicker")
_WHEEL_TRIES = 3  # a wheel that is sent to a row sometimes stops next to it
_WHEEL_ROWS = 30  # how far from where it stands a wheel is searched row by row
_FLICK_MS = 60  # a swipe this short sends a long page on by some screens
_SCROLL_S = 120.0  # how long a screen is scrolled to one of its ends at most
_STILL_LOOKS = 20  # how many pictures a screen gets to come to rest
# How long the device's driver waits after a touch for the screen to rest,
# when it is left to: the driver's own two seconds.
_REST_S = 2
_MOVED = 0.15  # the share of a picture's lines that differ once a page moved
# The share that still differs while something glides on. Lower, so that a
# short row of pictures that is still moving is not taken for a spinner.
_GLIDING = 0.08
_PNG = b"\x89PNG\r\n\x1a\n"
_PICTURE_BYTES = 256 * 1024 * 1024  # no picture of a screen unpacks to more


def _lines(png: bytes) -> list[bytes]:
    """The lines of a picture, top to bottom, as the file keeps them; none
    for a file that cannot be read that way.

    Each line is kept by how it differs from the one above. That is enough
    to tell which lines of two pictures are the same, and costs no more than
    unpacking the file.
    """
    if not png.startswith(_PNG):
        return []
    at, packed, high = len(_PNG), [], 0
    while at + 8 <= len(png):
        size, name = struct.unpack(">I4s", png[at : at + 8])
        body = png[at + 8 : at + 8 + size]
        if name == b"IHDR" and len(body) >= 13:
            high = struct.unpack(">I", body[4:8])[0]
            if body[12]:
                return []  # written in passes: its lines are not in order
        elif name == b"IDAT":
            packed.append(body)
        at += 12 + size
    try:
        raw = zlib.decompressobj().decompress(b"".join(packed), _PICTURE_BYTES)
    except zlib.error:
        return []
    if not high or not raw or len(raw) % high:
        return []
    step = len(raw) // high
    return [raw[start : start + step] for start in range(0, len(raw), step)]


def moved(
    before: bytes,
    after: bytes,
    share: float = _MOVED,
    band: tuple[float, float] = (0.0, 1.0),
) -> bool:
    """Whether what a screen shows moved between two pictures of it.

    Something small that never rests, such as a spinner, the clock or the
    bar at the edge of a list, is on few lines of the picture: it is no
    movement. A page that was scrolled differs on most of them. ``band`` is
    the part of the picture to look at, from its top (0) to its bottom (1).
    """
    if before == after:
        return False
    first, second = _lines(before), _lines(after)
    if not first or len(first) != len(second):
        return True
    top = int(max(band[0], 0.0) * len(first))
    bottom = max(int(min(band[1], 1.0) * len(first)), top + 1)
    pairs = list(zip(first[top:bottom], second[top:bottom]))
    differing = sum(1 for one, other in pairs if one != other)
    return differing > share * len(pairs)


def _reads(shown: str, wanted: str) -> bool:
    """Whether a wheel that shows ``shown`` stands on the value a step asked
    for: the same words, or the words it begins with. The hour wheel of a
    clock shows "3 o'clock" for 3, and a list of countries "Sweden, +46"."""
    have, want = shown.strip().casefold(), wanted.strip().casefold()
    if not want or not have.startswith(want):
        return False
    return len(have) == len(want) or not have[len(want)].isalnum()


def _under(node: Node) -> Iterator[Node]:
    """Every view inside a view, top to bottom."""
    for child in node.children:
        yield child
        yield from _under(child)


class IosNode(Node):
    """One view of an iOS app, as XCUITest describes it."""

    TEXT_ATTRIBUTE = "label"
    ID_ATTRIBUTE = "name"
    IN_POINTS = True

    @property
    def kind(self) -> str:
        """The kind of view without its long first part: ``Button``."""
        return self.cls.removeprefix(_PREFIX)

    @property
    def frame(self) -> bool:
        """The app and its window hold every view and are none themselves."""
        return self.kind in ("Application", "Window")

    @property
    def text(self) -> str:
        """What the view reads: for a field what is in it, else its label."""
        if self.kind in _FIELDS:
            return (self.get("value") or self.get("label")).strip()
        return (self.get("label") or self.get("value")).strip()

    @property
    def label(self) -> str:
        """What a screen reader says for the view: its accessibility label."""
        return self.get("label").strip()

    @property
    def hint(self) -> str:
        """The grey text of an empty field."""
        return self.get("placeholderValue").strip()

    @property
    def short_id(self) -> str:
        """The view's accessibility identifier.

        A view that was given none carries its label in that place, which is
        no id: it changes with the wording.
        """
        name = self.get("name").strip()
        return "" if name == self.label else name

    @property
    def ids(self) -> tuple[str, ...]:
        """What the device gives as the view's name, identifier or not."""
        name = self.get("name").strip()
        return (name,) if name else ()

    def on(self, flag: str) -> bool:
        """Whether the view is what a flag asks, from its kind and its traits."""
        traits = self.get("traits")
        answers = {
            "shown": self.get("visible") == "true",
            "enabled": self.get("enabled") == "true",
            "checked": self.kind in ("Switch", "Toggle", "CheckBox")
            and self.get("value") in ("1", "true"),
            "selected": "Selected" in traits or self.get("selected") == "true",
            "focused": self.get("focused") == "true",
            "clickable": self.kind in _TOUCHED or "Button" in traits,
            "checkable": self.kind in ("Switch", "Toggle", "CheckBox"),
            "scrollable": self.kind in _SCROLLED,
            "password": self.kind == "SecureTextField",
            "heading": "Header" in traits,
        }
        return answers.get(flag, False)

    @property
    def box(self) -> tuple[int, int, int, int]:
        """The view's left, top, right and bottom edge, in points."""
        try:
            left, top = float(self.get("x") or 0), float(self.get("y") or 0)
            wide, high = float(self.get("width") or 0), float(self.get("height") or 0)
        except ValueError:
            return 0, 0, 0, 0
        return int(left), int(top), int(left + wide), int(top + high)

    @property
    def role(self) -> str:
        """What the view is to a person: a button, a text, a switch."""
        role = _ROLES.get(self.kind, "")
        if role == "text" and self.on("heading"):
            return "heading"
        if not role and "Button" in self.get("traits") and self.name:
            return "button"
        return role

    @property
    def value(self) -> str:
        """What a field holds: nothing while it only shows its hint."""
        held = self.get("value").strip()
        return "" if self.kind in _FIELDS and held == self.hint else held

    @staticmethod
    def app_of(nodes: list[Node]) -> str:
        """The bundle id of the app that is on the screen."""
        return next(
            (node.get("bundleId") for node in nodes if node.get("bundleId")), ""
        )


class IosDriver(AppDriver):  # pylint: disable=too-many-public-methods
    """An iOS app on a simulator or an iPhone."""

    NODE = IosNode
    _rested = b""  # the screen at rest after the last swipe, as a picture

    def url(self) -> str:
        """The app on the screen and the title of its current screen."""
        screen = self.look()
        try:
            seen = self._session.mobile("activeAppInfo") or {}
        except AppiumError:
            seen = {}
        app = str(seen.get("bundleId") or screen.app)
        top = next((n for n in screen.nodes if n.kind == "NavigationBar"), None)
        title = top.get("name") if top is not None else ""
        return f"{app}/{title}" if title else app

    def _start(self, app: str) -> None:
        self._session.mobile("terminateApp", bundleId=app)
        self._session.mobile("launchApp", bundleId=app)

    # ── what iOS does in its own way ──────────────────────────────────────

    def _element(self, node: Node) -> str:
        """A view of the screen as the device itself knows it, which is what
        a value is handed to."""
        # The device describes the screen inside one more pair of tags than
        # it searches.
        found = self._session.find("xpath", node.path.removeprefix("/AppiumAUT"))
        if not found:
            raise AppiumError("the element is no longer on the screen")
        return found[0]

    @staticmethod
    def _wheels(screen: Screen) -> list[Node]:
        """The picker wheels a screen shows."""
        return [node for node in screen.nodes if node.kind == _WHEEL and node.shown]

    @staticmethod
    def _wheel(node: Node) -> Node | None:
        """The wheel a step means: the view it points at, or the one wheel
        of the picker it points at. None for any other view."""
        if node.kind == _WHEEL:
            return node
        if node.kind not in _PICKERS:
            return None
        wheels = [inner for inner in _under(node) if inner.kind == _WHEEL]
        if len(wheels) > 1:
            raise AppiumError(
                f"this picker has {len(wheels)} wheels: point the step at one "
                "of them, such as (//XCUIElementTypePickerWheel)[2]"
            )
        return wheels[0] if wheels else None

    def _turn(self, wheel: Node, wanted: str) -> None:
        """Turn a picker wheel to the row that reads ``wanted``.

        iOS does not list the rows of a wheel, so there is none to touch. It
        turns a wheel to a row whose words it is given exactly, and leaves
        the wheel where it stands for any other words, without a complaint:
        so what the wheel shows is read back. Words written another way, or
        a wheel that stopped next to its row, are found row by row.
        """
        if not wanted.strip():
            raise AppiumError("a wheel is turned to a value, and the step has none")
        element = self._element(wheel)
        for _ in range(_WHEEL_TRIES):
            self._session.write(element, wanted)
            if _reads(self._session.attribute(element, "value"), wanted):
                return
        began = last = self._session.attribute(element, "value")
        away = 0  # how many rows the wheel is from where it stood
        # The row next to it first, on either side, where a wheel that was
        # sent to a row stops; then the rows before, then the rows after.
        passes = (("next", 1), ("previous", _WHEEL_ROWS + 1), ("next", 2 * _WHEEL_ROWS))
        for order, rows in passes:
            for _ in range(rows):
                self._session.mobile(
                    "selectPickerWheelValue",
                    elementId=element,
                    order=order,
                    offset=0.15,
                )
                shown = self._session.attribute(element, "value")
                if _reads(shown, wanted):
                    return
                if shown == last:
                    break  # the end of the wheel
                away += 1 if order == "next" else -1
                if away and shown == began:
                    # A wheel that goes round, such as the months: all seen.
                    raise AppiumError(f"the wheel has no value '{wanted}'")
                last = shown
        raise AppiumError(
            f"the wheel has no value '{wanted}' within {_WHEEL_ROWS} rows of "
            "where it stood: write the value as the wheel shows it"
        )

    def _choose(self, node: Node, label: str) -> None:
        """Choose from a list: an option is touched, a picker wheel is turned.

        A field that opens a wheel is touched first, and the wheel that comes
        up is the one that is turned.
        """
        wheel = self._wheel(node)
        if wheel is None:
            before = {seen.path for seen in self._wheels(self.look())}
            self._session.tap(*node.centre)
            self.settle()
            screen = self.look(fresh=True)
            option = screen.find(Locator(strategy=Strategy.TEXT, value=label))
            if option:
                self._session.tap(*option[0].centre)
                return
            shown = self._wheels(screen)
            came = [seen for seen in shown if seen.path not in before] or shown
            if len(came) != 1:
                self._leave()
                raise AppiumError(f"the list has no option '{label}'")
            wheel = came[0]
        self._turn(wheel, label)

    def _write(self, node: Node, text: str, clear: bool) -> None:
        """Give a view a text: a field has it typed, a wheel is turned to it.

        The text goes to the field that took the keyboard when the view was
        touched. iOS names no such field for an input an app keeps out of
        sight, such as the one behind the boxes of a one-time code: the text
        is then handed to the view the step found, and so it is for a view
        that takes no room on the screen, which no finger can touch.
        """
        wheel = self._wheel(node)
        if wheel is not None:
            self._turn(wheel, text)
            return
        left, top, right, bottom = node.box
        field = ""
        if right > left and bottom > top:
            self._session.tap(*node.centre)
            try:
                field = self._session.active()
            except AppiumError:
                field = ""
        self._session.write(field or self._element(node), text, clear)

    def _whole(self) -> tuple[int, int, int, int]:
        """The edges of the screen, from the last reading of it, however old.

        How large the screen is does not change with what is on it, and a
        long page takes seconds to describe: it is not read again only to
        learn where a swipe starts.
        """
        seen = self._screen
        if seen is not None and seen.nodes:
            return seen.nodes[0].box
        return super()._whole()

    def _still(self, within: Node | None = None) -> bytes:
        """A picture of the screen once it has come to rest, as far as it
        does; nothing when no picture can be taken. With ``within``, it is
        that view which is watched."""
        band = (0.0, 1.0)
        high = self._whole()[3]
        if within is not None and high > 0:
            band = (within.box[1] / high, within.box[3] / high)
        last = self.picture()
        for _ in range(_STILL_LOOKS):
            if not last:
                break
            time.sleep(0.15 * self._pace)
            now = self.picture()
            if not moved(last, now, _GLIDING, band):
                return now
            last = now
        return last

    def _driver_waits(self, waits: bool) -> None:
        """Have the device's driver wait after a touch until the screen has
        come to rest, or not. A driver that cannot be told goes on as it is."""
        try:
            self._session.settings(animationCoolOffTimeout=_REST_S if waits else 0)
        except AppiumError:
            pass

    def _swipe(
        self, direction: str, within: Node | None = None, duration_ms: int = 450
    ) -> None:
        """Move the content of the screen, or of one list, and wait until it
        has come to rest.

        A page that was swiped glides on. The device's driver waits for that
        for two seconds, and when a long page is still gliding then, for five
        seconds more. So it is told not to wait, and the screen is watched in
        pictures here until it rests.
        """
        self._driver_waits(False)
        try:
            super()._swipe(direction, within, duration_ms)
        finally:
            self._driver_waits(True)
        self._rested = self._still(within)
        if not self._rested:
            # No picture to watch the screen in: the time the driver waits.
            time.sleep(_REST_S * self._pace)
        self._changed()

    def _to_the_end(self, direction: str) -> None:
        """Flick until a flick moves nothing: the end of what can be scrolled.

        Whether the screen moved is told from two pictures of it. Describing
        the screen in words, as a search for an element needs, takes seconds
        for a long page, and that long again after every swipe.
        """
        before = self._still()
        if not before:
            super()._to_the_end(direction)
            return
        deadline = time.monotonic() + _SCROLL_S
        while time.monotonic() < deadline:
            self._swipe(direction, duration_ms=_FLICK_MS)
            after = self._rested
            if not after or not moved(before, after):
                return
            before = after

    def _follow(self, link: str) -> None:
        self._session.mobile("deepLink", url=link, bundleId=self._app_id)

    def _back(self) -> str:
        """Touch the back button of the screen: iOS has no Back key."""
        screen = self.look(fresh=True)
        button = Locator(strategy=Strategy.XPATH, value=f"//{_PREFIX}NavigationBar")
        for top in screen.find(button):
            for item in top.children:
                if item.kind == "Button" and item.shown:
                    self._session.tap(*item.centre)
                    return ""
        return "this screen has no back button to touch: iOS has no Back key"

    def _key(self, name: str) -> str:
        if name in ("enter", "return"):
            self._session.type_text("\n")
        elif name == "back":
            return self._back()
        elif name == "home":
            self._session.mobile("pressButton", name="home")
        else:
            return f"iOS has no key called '{name}'; use one of: {', '.join(KEYS)}"
        return ""
