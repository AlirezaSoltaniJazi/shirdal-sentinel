"""What an iPhone has that the Record Shop's two screens do not: picker wheels,
a code typed into boxes, and a page many screens long."""

import struct
import time
import zlib
from typing import Any
from xml.etree import ElementTree

import pytest

from sentinel.engine import ios
from sentinel.engine.app import Screen
from sentinel.engine.appium import AppiumError
from sentinel.engine.executor import execute
from sentinel.engine.ios import IosDriver, IosNode, moved
from sentinel.models import CompiledAction, Locator, Strategy, Target, Verb
from sentinel.results import Status

APP = "dev.sentinel.recordshop"
KIND = "XCUIElementType"
WIDE, HIGH = 393, 852
MONTHS = [
    "January", "February", "March", "April", "May", "June", "July", "August",
    "September", "October", "November", "December",
]  # fmt: skip
FORMATS = ["LP, 12 inch", "EP, 10 inch", "Single, 7 inch", "Cassette", "Compact disc"]
# What iOS answers when no field has the keyboard as it sees it.
NO_FIELD = "unable to find an element using '(null)', value '(null)'"
TURNED = "selectPickerWheelValue"
# What it answers, after two seconds, when a wheel was asked past its end.
NO_ROW = "Picker wheel value has not been changed after 2 seconds timeout"
BACK_ONE = "\b\x7f"  # what takes one character back out of a field


def _png(rows: list[bytes], passes: int = 0) -> bytes:
    """A picture with these lines, each twelve bytes: four dots of colour."""

    def part(name: bytes, body: bytes) -> bytes:
        check = struct.pack(">I", zlib.crc32(name + body))
        return struct.pack(">I", len(body)) + name + body + check

    head = struct.pack(">IIBBBBB", 4, len(rows), 8, 2, 0, 0, passes)
    lines = b"".join(b"\x00" + row for row in rows)
    return (
        b"\x89PNG\r\n\x1a\n"
        + part(b"IHDR", head)
        + part(b"IDAT", zlib.compress(lines))
        + part(b"IEND", b"")
    )


class Wheel:
    """One wheel of a picker: its rows and the one it stands on."""

    def __init__(self, rows: list[str], at: int = 0, around: bool = False) -> None:
        self.rows, self.at, self.around = rows, at, around

    @property
    def value(self) -> str:
        return self.rows[self.at]

    def step(self, rows: int) -> bool:
        """Turn by so many rows. False when it stayed where it was: at the
        end of a wheel that does not go round."""
        was = self.at
        if self.around:
            self.at = (self.at + rows) % len(self.rows)
        else:
            self.at = min(max(self.at + rows, 0), len(self.rows) - 1)
        return self.at != was


class FakeForm:  # pylint: disable=too-many-instance-attributes
    """A screen of the shop with a Format field that opens a wheel, the three
    wheels of a release date and a gift code in six boxes; and its terms, a
    page many screens long. It answers as an iPhone does."""

    def __init__(self, screens: int = 12) -> None:
        self.calls: list[tuple[Any, ...]] = []
        self.month = Wheel(MONTHS, 0, around=True)
        self.day = Wheel([str(day) for day in range(1, 32)], 14, around=True)
        self.year = Wheel([str(year) for year in range(1990, 2011)], 10)
        self.format = Wheel(FORMATS)
        self.format_open = False  # the wheel of the Format field is up
        self.chosen = ""  # what the Format field reads
        self.code = ""
        self.page = "form"
        self.at, self.end = 0, screens  # how far the terms are scrolled
        self.reads = 0  # how often the screen was described
        self.waits: list[dict[str, Any]] = []  # what the driver was told
        self.beside = 0  # how often a wheel sent to a row stops one row on
        self.pictures = True
        self.pictures_left: int | None = None  # after so many, none can be taken
        self.restless = False  # every picture differs from the one before
        self.taken = 0  # pictures so far: the spinner differs in each
        self.glides = 0  # pictures in which the line of the status still moves
        self.field_seen = True  # the field behind the boxes is on the screen
        self.two_wheels = False  # the Format field brings up two wheels
        self.entered = 0  # how often Return was pressed

    # ── the screen ────────────────────────────────────────────────────────

    def _tree(self) -> tuple[Any, dict[int, str]]:
        """The screen, and what the device calls the views a test hands on."""
        names: dict[int, str] = {}

        def view(
            parent: Any,
            kind: str,
            box: tuple[int, int, int, int],
            known: str = "",
            **says: Any,
        ) -> Any:
            left, top, wide, high = box
            said = {"type": KIND + kind, "enabled": "true", "visible": "true"}
            said |= {"x": left, "y": top, "width": wide, "height": high} | says
            made = ElementTree.SubElement(
                parent, KIND + kind, {name: str(value) for name, value in said.items()}
            )
            if known:
                names[id(made)] = known
            return made

        whole = (0, 0, WIDE, HIGH)
        root = ElementTree.Element("AppiumAUT")
        app = view(root, "Application", whole, name="Record Shop", bundleId=APP)
        window = view(app, "Window", whole)
        if self.page == "terms":
            page = view(window, "WebView", (0, 100, WIDE, 650))
            view(page, "StaticText", (16, 120, 361, 40), label=f"Section {self.at + 1}")
            done = "Read to the end" if self.at >= self.end else "Scroll to the end"
            view(
                window,
                "StaticText",
                (16, 760, 200, 40),
                name="terms_status",
                label=done,
            )
            return root, names
        view(
            window, "TextField", (16, 100, 361, 34), "field", name="format",
            value=self.chosen or "Format", placeholderValue="Format",
        )  # fmt: skip
        date = view(window, "DatePicker", (16, 142, 361, 292), name="released")
        picker = view(date, "Picker", (16, 142, 361, 292))
        for place, name in enumerate(("month", "day", "year")):
            box = (16 + 120 * place, 142, 120, 292)
            wheel: Wheel = getattr(self, name)
            view(picker, "PickerWheel", box, f"wheel:{name}", value=wheel.value)
        boxes = view(window, "Other", (16, 436, 361, 45), "boxes", name="code_boxes")
        for place in range(6):
            digit = self.code[place] if place < len(self.code) else "-"
            box = (16 + 60 * place, 436, 60, 45)
            view(boxes, "StaticText", box, name=f"code_{place + 1}", label=digit)
        # The field that takes the digits has no size: only the boxes are seen.
        if self.field_seen:
            view(
                boxes, "TextView", (16, 436, 0, 0), "input", name="code_input",
                value=self.code, visible="false",
            )  # fmt: skip
        status = f"Code {self.code} accepted" if len(self.code) == 6 else "No code yet"
        view(window, "StaticText", (16, 490, 361, 20), name="code_status", label=status)
        if self.format_open:
            keyboard = view(app, "Window", (0, 560, WIDE, 292))
            lone = view(keyboard, "Picker", (0, 560, WIDE, 292), name="formats")
            view(
                lone, "PickerWheel", (0, 560, WIDE, 292), "wheel:format",
                value=self.format.value,
            )  # fmt: skip
            if self.two_wheels:
                view(lone, "PickerWheel", (200, 560, 193, 292), value="Mono")
        return root, names

    def source(self) -> str:
        self.reads += 1
        return ElementTree.tostring(self._tree()[0], encoding="unicode")

    def screenshot(self) -> bytes:
        """A picture: its top line is a spinner, the rest moves with the page."""
        if not self.pictures or self.pictures_left == 0:
            raise AppiumError("no picture could be taken")
        if self.pictures_left is not None:
            self.pictures_left -= 1
        self.taken += 1
        moves = self.at * 7 if self.page == "terms" else 0
        moves += self.taken * 11 if self.restless else 0
        rows = [bytes([self.taken % 256]) * 12]
        rows += [bytes([(moves + row) % 256]) * 12 for row in range(1, 40)]
        if self.glides > 0:
            self.glides -= 1
            rows[35] = rows[36] = bytes([255 - self.taken % 200]) * 12
        return _png(rows)

    # ── what the device is asked ──────────────────────────────────────────

    def find(self, using: str, value: str) -> list[str]:
        assert using == "xpath"
        root, names = self._tree()
        return [
            names[id(seen)] for seen in root.findall("." + value) if id(seen) in names
        ]

    def _wheel(self, element: str) -> Wheel:
        wheel: Wheel = getattr(self, element.removeprefix("wheel:"))
        return wheel

    def attribute(self, element: str, name: str) -> str:
        assert name == "value"
        return self._wheel(element).value if element.startswith("wheel:") else self.code

    def write(self, element: str, text: str, clear: bool = False) -> None:
        self.calls.append(("write", element, text, clear))
        if not element.startswith("wheel:"):
            # A field is emptied when asked. Boxes have no text of their own,
            # and the device empties nothing there: it only types.
            held = "" if clear and element == "input" else self.code
            for sign in text:
                if sign == "\b":
                    held = held[:-1]
                elif sign == "\n":
                    self.entered += 1
                elif sign != "\x7f":
                    held += sign
            self.code = held[:6]
            return
        wheel = self._wheel(element)
        if text not in wheel.rows:
            return  # any other words leave a wheel where it stands, silently
        was = wheel.at
        wheel.at = wheel.rows.index(text)
        if self.beside > 0:
            self.beside -= 1
            wheel.step(1)
        self._heard(element, wheel.at != was)

    def _heard(self, element: str, turned: bool) -> None:
        """An app hears of a choice when its wheel was turned, and only then."""
        if turned and element == "wheel:format":
            self.chosen = self.format.value

    def active(self) -> str:
        raise AppiumError(NO_FIELD)

    def type_text(self, text: str, clear: bool = False) -> None:
        self.write(self.active(), text, clear)

    def mobile(self, command: str, **arguments: Any) -> Any:
        self.calls.append((command, arguments))
        if command == TURNED:
            assert arguments["offset"] == 0.15
            rows = 1 if arguments["order"] == "next" else -1
            if not self._wheel(arguments["elementId"]).step(rows):
                raise AppiumError(NO_ROW)
            self._heard(arguments["elementId"], True)
        return {"bundleId": APP} if command == "activeAppInfo" else None

    def tap(self, x: int, y: int, hold_ms: int = 60) -> None:
        self.calls.append(("tap", x, y, hold_ms))
        if self.page == "form" and 100 <= y < 134:
            self.format_open = True

    def swipe(
        self, start: tuple[int, int], end: tuple[int, int], duration_ms: int = 450
    ) -> None:
        """A swipe moves the terms by a screen, a flick by three."""
        self.calls.append(("swipe", start, end, duration_ms))
        far = 3 if duration_ms < 200 else 1
        if self.page == "terms" and end[1] < start[1]:
            self.at = min(self.at + far, self.end)
        elif self.page == "terms" and end[1] > start[1]:
            self.at = max(self.at - far, 0)

    def settings(self, **values: Any) -> None:
        self.waits.append(values)

    def said(self, kind: str) -> list[tuple[Any, ...]]:
        """The calls of one kind, in the order they came."""
        return [call for call in self.calls if call[0] == kind]


@pytest.fixture
def form() -> FakeForm:
    return FakeForm()


@pytest.fixture
def driver(form: FakeForm) -> IosDriver:  # pylint: disable=redefined-outer-name
    return IosDriver(form, APP, pace=0)  # type: ignore[arg-type]


def _id(name: str) -> Locator:
    return Locator(strategy=Strategy.TEST_ID, value=name)


def _wheel(place: int) -> Locator:
    """A wheel by its place among all the screen shows, from 1."""
    path = f"(//{KIND}PickerWheel)[{place}]"
    return Locator(strategy=Strategy.XPATH, value=path)


def _do(
    driver: IosDriver,  # pylint: disable=redefined-outer-name
    verb: str,
    locator: Locator | None = None,
    value: str | None = None,
) -> Any:
    target = Target(primary=locator) if locator else None
    return execute(
        driver, CompiledAction(verb=Verb(verb), target=target, value=value), 300
    )


# pylint: disable=redefined-outer-name
class TestAPathThatCounts:
    def test_a_place_among_all_a_path_finds(self, form: FakeForm) -> None:
        screen = Screen(form.source(), IosNode)
        wheels = [node.value for node in screen.nodes if node.kind == "PickerWheel"]
        assert wheels == ["January", "15", "2000"]
        for place, value in enumerate(wheels, start=1):
            assert [node.value for node in screen.find(_wheel(place))] == [value]
        assert screen.find(_wheel(0)) == [] and screen.find(_wheel(4)) == []
        boxed = f"(//{KIND}StaticText[contains(@name, 'code_')])[6]"
        found = screen.find(Locator(strategy=Strategy.XPATH, value=boxed))
        assert [node.get("name") for node in found] == ["code_6"]
        # A place inside a path is counted among brothers, as it was.
        inside = f"//{KIND}Picker/{KIND}PickerWheel[2]"
        found = screen.find(Locator(strategy=Strategy.XPATH, value=inside))
        assert [node.value for node in found] == ["15"]


class TestWheels:
    def test_a_wheel_is_turned_to_the_row_a_step_names(
        self, form: FakeForm, driver: IosDriver
    ) -> None:
        assert _do(driver, "select", _wheel(1), "March").passed
        assert form.month.value == "March"
        assert driver.read(_wheel(1), "value") == ["March"]
        # Filling a wheel turns it as well: there is nothing to type into.
        assert _do(driver, "fill", _wheel(3), "1998").passed
        assert _do(driver, "type", _wheel(2), "28").passed
        assert (form.day.value, form.year.value) == ("28", "1998")
        # A wheel has no rows to touch and takes no keyboard: it is handed
        # its value, and what it then shows is read back.
        assert form.said("write") == [
            ("write", "wheel:month", "March", False),
            ("write", "wheel:year", "1998", False),
            ("write", "wheel:day", "28", False),
        ]
        assert form.said("tap") == [] and form.said(TURNED) == []

    def test_a_wheel_that_stops_beside_its_row_is_sent_again(
        self, form: FakeForm, driver: IosDriver
    ) -> None:
        form.beside = 1
        assert _do(driver, "select", _wheel(2), "28").passed
        assert form.day.value == "28" and len(form.said("write")) == 2
        # One that never gets there by itself is turned row by row.
        form.calls.clear()
        form.beside = 3
        assert _do(driver, "select", _wheel(2), "3").passed
        assert form.day.value == "3" and len(form.said("write")) == 3
        # The rows next to where it stands are looked at first: one on, and
        # back past where it stood to the one before.
        assert form.said(TURNED) == [
            (TURNED, {"elementId": "wheel:day", "order": "next", "offset": 0.15}),
            (TURNED, {"elementId": "wheel:day", "order": "previous", "offset": 0.15}),
            (TURNED, {"elementId": "wheel:day", "order": "previous", "offset": 0.15}),
        ]

    def test_words_in_other_capitals_are_found_row_by_row(
        self, form: FakeForm, driver: IosDriver
    ) -> None:
        # iOS turns a wheel only to words it is given exactly, and says
        # nothing when it turned none.
        assert _do(driver, "select", _wheel(1), "march").passed
        assert form.month.value == "March" and form.said(TURNED)
        # A wheel that does not go round cannot be turned back past its first
        # row: the device says so after two seconds, which is the end of the
        # wheel and no failure, and the rows after are looked at.
        form.format_open = True
        form.calls.clear()
        assert _do(driver, "select", _wheel(4), "single, 7 INCH").passed
        assert form.format.value == "Single, 7 inch"
        turned = [call[1]["order"] for call in form.said(TURNED)]
        assert turned == ["next", "previous", "previous", "next", "next"]

    def test_only_the_same_words_are_the_same_value(
        self, form: FakeForm, driver: IosDriver
    ) -> None:
        # A wheel that was left where it stood must not pass for the row
        # that was asked for because its words begin the same.
        assert _do(driver, "select", _wheel(2), "1").passed
        assert form.day.value == "1"
        short = _do(driver, "select", _wheel(3), "20")
        assert short.status is Status.FAILED and "no value '20'" in short.message
        assert form.year.value == "2000"
        form.format_open = True
        part = _do(driver, "select", _wheel(4), "single")
        assert part.status is Status.FAILED and form.format.value == "LP, 12 inch"

    def test_a_value_a_wheel_has_not(self, form: FakeForm, driver: IosDriver) -> None:
        missing = _do(driver, "select", _wheel(1), "Smarch")
        assert missing.status is Status.FAILED
        assert missing.message == "select failed: the wheel has no value 'Smarch'"
        # The months go round: once round is all of them.
        turned = [call[1]["order"] for call in form.said(TURNED)]
        assert turned == ["next"] + ["previous"] * 13
        assert form.month.value == "January"
        form.calls.clear()
        missing = _do(driver, "fill", _wheel(3), "1066")
        assert missing.message == (
            "fill failed: the wheel has no value '1066' within 30 rows of where "
            "it stood: write the value as the wheel shows it"
        )
        # The years end: back to the first of them, then on to the last. The
        # wheel is put back where it stood.
        turned = [call[1]["order"] for call in form.said(TURNED)]
        assert turned == ["next"] + ["previous"] * 12 + ["next"] * 21
        assert form.year.value == "2000"
        nothing = _do(driver, "select", _wheel(1), " ")
        assert nothing.message.endswith(
            "a wheel is turned to a value, and the step has none"
        )

    def test_a_picker_stands_for_its_one_wheel(
        self, form: FakeForm, driver: IosDriver
    ) -> None:
        form.format_open = True
        assert _do(driver, "select", _id("formats"), "Cassette").passed
        assert form.format.value == "Cassette" and form.said("tap") == []
        several = _do(driver, "select", _id("released"), "March")
        assert several.message == (
            "select failed: this picker has 3 wheels: point the step at one of "
            "them, such as (//XCUIElementTypePickerWheel)[2]"
        )
        assert form.month.value == "January"

    def test_a_field_that_opens_a_wheel(
        self, form: FakeForm, driver: IosDriver
    ) -> None:
        # The field is touched, and the wheel that comes up is turned: the
        # three of the date were there before, and stay as they are.
        assert _do(driver, "select", _id("format"), "Compact disc").passed
        assert form.said("tap") == [("tap", 196, 117, 60)]
        assert form.chosen == "Compact disc"
        assert driver.read(_id("format"), "value") == ["Compact disc"]
        assert (form.month.value, form.day.value) == ("January", "15")

    def test_a_wheel_that_comes_up_on_the_row_that_is_asked_for(
        self, form: FakeForm, driver: IosDriver
    ) -> None:
        # An app hears of a choice only when its wheel is turned: left where
        # it came up, the step would pass and the field stay empty.
        assert _do(driver, "select", _id("format"), "LP, 12 inch").passed
        assert form.chosen == "LP, 12 inch"
        assert [call[1]["order"] for call in form.said(TURNED)] == ["next"]
        assert form.said("write") == [("write", "wheel:format", "LP, 12 inch", False)]
        # On its last row it is turned back the other way.
        last = FakeForm()
        last.format.at = len(FORMATS) - 1
        turning = IosDriver(last, APP, pace=0)  # type: ignore[arg-type]
        assert _do(turning, "select", _id("format"), "compact disc").passed
        assert last.chosen == "Compact disc"
        assert [call[1]["order"] for call in last.said(TURNED)][:2] == [
            "next",
            "previous",
        ]
        # A wheel a step points at itself is left alone when it stands right:
        # turning the month of a date away can change its day.
        assert _do(driver, "select", _wheel(1), "January").passed
        assert [call[1]["elementId"] for call in form.said(TURNED)] == ["wheel:format"]

    def test_only_a_wheel_the_touch_brought_up_is_turned(
        self, form: FakeForm, driver: IosDriver, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        left: list[str] = []
        monkeypatch.setattr(driver, "_leave", lambda: left.append("left"))
        # A wheel of the date reads January. It is no option to touch, and
        # the wheel that came up is the one asked for January.
        month = _do(driver, "select", _id("format"), "January")
        assert month.message.startswith("select failed: the wheel has no value")
        assert form.said("tap") == [("tap", 196, 117, 60)]
        assert [call[1] for call in form.said("write")] == ["wheel:format"] * 4
        assert form.month.value == "January" and form.format.value == "LP, 12 inch"
        # A view that opens nothing has no option to choose, and the wheels
        # that are on the screen for something else are not turned.
        form.calls.clear()
        nowhere = _do(driver, "select", _id("code_status"), "Cassette")
        assert nowhere.message == "select failed: the list has no option 'Cassette'"
        assert form.said("write") == [] and left == ["left"]
        # A field that opens several wheels cannot be given one value. The
        # screen is not left for that: nothing was opened that needs closing.
        several = FakeForm()
        several.two_wheels = True
        opening = IosDriver(several, APP, pace=0)  # type: ignore[arg-type]
        monkeypatch.setattr(opening, "_leave", lambda: left.append("left again"))
        both = _do(opening, "select", _id("format"), "Cassette")
        assert both.message == (
            "select failed: the field opened 2 wheels: point the step at one of "
            "them, such as (//XCUIElementTypePickerWheel)[2]"
        )
        assert several.said("write") == [] and left == ["left"]


class TestACodeInBoxes:
    def test_the_text_goes_to_the_field_the_boxes_hold(
        self, form: FakeForm, driver: IosDriver
    ) -> None:
        # The boxes are touched, which brings the keyboard up; but iOS names
        # no field as having it, and that used to be the end of the step.
        with pytest.raises(AppiumError, match="null"):
            form.active()
        assert _do(driver, "type", _id("code_boxes"), "123456").passed
        assert form.said("tap") == [("tap", 196, 458, 60)]
        # The boxes are no field, but hold the one that takes the digits.
        assert form.said("write") == [("write", "input", "123456", False)]
        assert driver.read(_id("code_status"), "text") == ["Code 123456 accepted"]
        # Filling empties it first.
        assert _do(driver, "fill", _id("code_boxes"), "654321").passed
        assert form.said("write")[-1] == ("write", "input", "654321", True)
        assert form.code == "654321"

    def test_boxes_that_show_no_field_are_emptied_key_by_key(
        self, form: FakeForm, driver: IosDriver
    ) -> None:
        form.field_seen = False
        assert _do(driver, "type", _id("code_boxes"), "123").passed
        assert form.said("write") == [("write", "boxes", "123", False)]
        # The device empties a view that has a text of its own, and boxes
        # have none: asked to empty them it does nothing, and what was
        # filled would come after what was there. So a key is pressed for
        # each character the six boxes show.
        assert _do(driver, "fill", _id("code_boxes"), "654321").passed
        emptied = BACK_ONE * 6
        assert form.said("write")[-1] == ("write", "boxes", emptied + "654321", False)
        assert form.code == "654321"
        assert _do(driver, "clear", _id("code_boxes")).passed
        assert form.said("write")[-1] == ("write", "boxes", emptied, False)
        assert form.code == ""

    def test_return_where_ios_names_no_field(
        self, form: FakeForm, driver: IosDriver
    ) -> None:
        sent = CompiledAction(
            verb=Verb.FILL,
            target=Target(primary=_id("code_boxes")),
            value="12345",
            submit=True,
        )
        assert execute(driver, sent, 300).passed
        # Return is pressed in the view the text was handed to.
        assert form.said("write")[-2:] == [
            ("write", "input", "12345", True),
            ("write", "input", "\n", False),
        ]
        assert form.entered == 1
        # A wheel has no keyboard: nothing is pressed after it was turned.
        turned = CompiledAction(
            verb=Verb.FILL, target=Target(primary=_wheel(1)), value="March", submit=True
        )
        assert execute(driver, turned, 300).passed
        assert form.said("write")[-1] == ("write", "wheel:month", "March", False)
        # After anything else was done, there is nowhere to press it.
        assert _do(driver, "click", _id("code_status")).passed
        nowhere = _do(driver, "press", value="enter")
        assert nowhere.status is Status.FAILED and "(null)" in nowhere.message
        assert form.entered == 1

    def test_a_view_of_no_size_is_not_touched(
        self, form: FakeForm, driver: IosDriver
    ) -> None:
        hidden = Screen(form.source(), IosNode).find(_id("code_input"))[0]
        assert hidden.box == (16, 436, 16, 436) and not hidden.shown
        assert _do(driver, "type", _id("code_input"), "123456").passed
        # A touch where it is would land on whatever is in that corner.
        assert form.said("tap") == []
        assert form.said("write") == [("write", "input", "123456", False)]
        assert form.code == "123456"

    def test_a_view_that_is_gone_says_so(
        self, form: FakeForm, driver: IosDriver, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(form, "find", lambda using, value: [])
        gone = _do(driver, "type", _id("code_boxes"), "123456")
        assert gone.status is Status.FAILED
        assert gone.message == "type failed: the element is no longer on the screen"

    def test_the_view_is_asked_for_as_the_device_searches(
        self, form: FakeForm, driver: IosDriver, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        asked: list[tuple[str, str]] = []
        find = form.find

        def noting(using: str, value: str) -> list[str]:
            # Before the touch, which may put other views on the screen and
            # so move the place of this one.
            assert form.said("tap") == []
            asked.append((using, value))
            return find(using, value)

        monkeypatch.setattr(form, "find", noting)
        assert _do(driver, "type", _id("code_boxes"), "1").passed
        # The screen is described inside one more pair of tags than the
        # device searches: a path that kept them would find nothing.
        place = f"/{KIND}Application[1]/{KIND}Window[1]/{KIND}Other[1]"
        assert asked == [("xpath", f"{place}/{KIND}TextView[1]")]
        assert form.said("tap") == [("tap", 196, 458, 60)]


class TestALongPage:
    @pytest.fixture
    def terms(self, form: FakeForm, driver: IosDriver) -> FakeForm:
        form.page = "terms"
        driver.look()
        return form

    def test_scrolling_to_an_end_reads_no_screen(
        self, terms: FakeForm, driver: IosDriver
    ) -> None:
        reads = terms.reads
        assert _do(driver, "scroll_to", value="bottom").passed
        assert terms.at == terms.end == 12
        # Whether the page moved is told from pictures of it. Describing a
        # long page in words takes seconds, and that after every swipe.
        assert terms.reads == reads
        # Four flicks reach the end, and a fifth moves nothing. The spinner
        # at the top of every picture is no movement.
        flicks = terms.said("swipe")
        assert flicks == [("swipe", (196, 681), (196, 171), 60)] * 5
        # The driver is told not to wait for a page that glides on, and to
        # wait again once the swipe is done.
        still, waiting = {"animationCoolOffTimeout": 0}, {"animationCoolOffTimeout": 2}
        assert terms.waits == [still, waiting] * 5
        assert driver.read(_id("terms_status"), "text") == ["Read to the end"]
        terms.calls.clear()
        assert _do(driver, "scroll_to", value="top").passed
        assert terms.at == 0
        assert terms.said("swipe") == [("swipe", (196, 171), (196, 681), 60)] * 5

    def test_a_swipe_reads_no_screen_either(
        self, terms: FakeForm, driver: IosDriver
    ) -> None:
        reads, pictures = terms.reads, terms.taken
        assert _do(driver, "swipe", value="up").passed
        assert terms.at == 1 and terms.reads == reads
        # How large the screen is comes from the last reading of it.
        assert terms.said("swipe") == [("swipe", (196, 681), (196, 171), 450)]
        # It is watched in pictures until it has come to rest.
        assert terms.taken - pictures == 2
        assert terms.waits == [
            {"animationCoolOffTimeout": 0},
            {"animationCoolOffTimeout": 2},
        ]

    def test_what_was_swiped_is_watched_until_it_rests(
        self, terms: FakeForm, driver: IosDriver
    ) -> None:
        # The status is a short line of the screen. Swiped, it glides on for
        # three pictures: few lines of the whole screen, all of its own.
        terms.glides, pictures = 3, terms.taken
        assert _do(driver, "swipe", _id("terms_status"), "left").passed
        assert terms.said("swipe") == [("swipe", (176, 780), (56, 780), 450)]
        # Three in which it moves, one in which it has stopped, and one more
        # that shows the same.
        assert terms.taken - pictures == 5 and terms.glides == 0

    def test_a_page_without_an_end_is_scrolled_for_so_long(
        self, driver: IosDriver, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        endless = FakeForm(screens=10**9)
        endless.page = "terms"
        scrolling = IosDriver(endless, APP, pace=0)  # type: ignore[arg-type]
        monkeypatch.setattr(ios, "_SCROLL_S", 0.2)
        began = time.monotonic()
        assert _do(scrolling, "scroll_to", value="bottom").passed
        assert 0 < endless.at < endless.end and time.monotonic() - began < 5
        del driver

    def test_without_pictures_the_screen_is_read(
        self, form: FakeForm, driver: IosDriver
    ) -> None:
        form.page, form.end, form.pictures = "terms", 5, False
        assert _do(driver, "scroll_to", value="bottom").passed
        # As on Android: swipe by swipe, until the screen reads the same.
        assert form.at == 5 and len(form.said("swipe")) == 6
        assert {call[3] for call in form.said("swipe")} == {450}

    def test_a_picture_that_cannot_be_taken_on_the_way(
        self, terms: FakeForm, driver: IosDriver
    ) -> None:
        # Two pictures before the first flick, two after it, then none: the
        # page is then at screen 6 of 8, and must not pass for scrolled.
        terms.end, terms.pictures_left = 8, 4
        assert _do(driver, "scroll_to", value="bottom").passed
        assert terms.at == 8
        # The rest of the way the screen is read, swipe by swipe.
        assert [call[3] for call in terms.said("swipe")] == [60, 60, 450, 450, 450]

    def test_a_screen_that_never_rests_is_read(
        self, terms: FakeForm, driver: IosDriver
    ) -> None:
        # Where something large keeps moving, two pictures always differ and
        # tell nothing of the page: it would be flicked for two minutes.
        terms.end, terms.restless = 3, True
        assert _do(driver, "scroll_to", value="bottom").passed
        assert terms.at == 3
        assert [call[3] for call in terms.said("swipe")] == [450] * 4

    def test_a_driver_that_cannot_be_told_to_wait_or_not_still_swipes(
        self, terms: FakeForm, driver: IosDriver, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def refused(**values: Any) -> None:
            raise AppiumError(f"unknown setting {sorted(values)}")

        monkeypatch.setattr(terms, "settings", refused)
        assert _do(driver, "scroll_to", value="bottom").passed
        assert terms.at == terms.end


class TestTwoPictures:
    @staticmethod
    def _lines(shift: int = 0, top: int = 0, high: int = 40) -> list[bytes]:
        return [bytes([top]) * 12] + [
            bytes([row + shift]) * 12 for row in range(1, high)
        ]

    def test_what_moved_between_two_pictures(self) -> None:
        still = _png(self._lines())
        assert not moved(still, still)
        # A spinner, the clock or the bar at the edge of a list is on few
        # lines of a picture; a page that was scrolled changes most of them.
        assert not moved(still, _png(self._lines(top=200)))
        assert moved(still, _png(self._lines(shift=9)))
        some = self._lines()
        for row in range(6):
            some[row] = b"\xff" * 12
        assert not moved(still, _png(some))  # six lines of forty
        some[6] = b"\xff" * 12
        assert moved(still, _png(some))
        # What still glides on is asked for more strictly, and in the part
        # of the screen that was swiped: a short row of pictures is small.
        row = self._lines()
        for line in (20, 21, 22, 23):
            row[line] = b"\xff" * 12
        assert not moved(still, _png(row)) and moved(still, _png(row), 0.08)
        assert moved(still, _png(row), band=(0.5, 0.6))
        assert not moved(still, _png(row), band=(0.0, 0.5))
        assert not moved(still, _png(row), band=(0.75, 2.0))

    def test_pictures_that_cannot_be_compared_line_by_line(self) -> None:
        still = _png(self._lines())
        # Another size, or no picture at all: it is taken as having moved.
        assert moved(still, _png(self._lines(high=41)))
        assert moved(still, b"no picture") and moved(b"no picture", still)
        assert not moved(b"the same bytes", b"the same bytes")
        # Lines written in passes are not in order.
        assert moved(_png(self._lines(), passes=1), _png(self._lines(top=1), passes=1))
        broken = still[:60] + b"\x00" * 8 + still[68:]
        assert moved(still, broken)

    def test_what_a_wheel_shows_for_what_a_step_asked(self) -> None:
        reads = ios._reads  # pylint: disable=protected-access
        assert reads("March", "March") and reads("March", " march ")
        assert reads("PM", "pm") and reads("Single, 7 inch", "single,  7 INCH")
        # A wheel that counts says what it counts: a clock shows "3 o'clock".
        assert reads("3 o\u2019clock", "3") and reads("05 minutes", "5")
        assert reads("05", "5") and not reads("30 minutes", "3")
        # Words that only begin the same are another row of the wheel.
        assert not reads("15", "1") and not reads("70.5", "70")
        assert not reads("10:30", "10") and not reads("2 of 12 inch", "2")
        assert not reads("Single, 7 inch", "single")
        assert not reads("Guinea-Bissau", "Guinea") and not reads("March", "May")
        assert not reads("March", "") and not reads("", "March")
