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

    def step(self, rows: int) -> None:
        if self.around:
            self.at = (self.at + rows) % len(self.rows)
        else:
            self.at = min(max(self.at + rows, 0), len(self.rows) - 1)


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
        self.taken = 0  # pictures so far: the spinner differs in each
        self.glides = 0  # pictures in which the line of the status still moves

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
        return root, names

    def source(self) -> str:
        self.reads += 1
        return ElementTree.tostring(self._tree()[0], encoding="unicode")

    def screenshot(self) -> bytes:
        """A picture: its top line is a spinner, the rest moves with the page."""
        if not self.pictures:
            raise AppiumError("no picture could be taken")
        self.taken += 1
        moves = self.at * 7 if self.page == "terms" else 0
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
            self.code = (text if clear else self.code + text)[:6]
            return
        wheel = self._wheel(element)
        if text not in wheel.rows:
            return  # any other words leave a wheel where it stands, silently
        wheel.at = wheel.rows.index(text)
        if self.beside > 0:
            self.beside -= 1
            wheel.step(1)
        self.chosen = self.format.value if element == "wheel:format" else self.chosen

    def active(self) -> str:
        raise AppiumError(NO_FIELD)

    def mobile(self, command: str, **arguments: Any) -> Any:
        self.calls.append((command, arguments))
        if command == TURNED:
            assert arguments["offset"] == 0.15
            self._wheel(arguments["elementId"]).step(
                1 if arguments["order"] == "next" else -1
            )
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

    def test_words_written_another_way_are_found_row_by_row(
        self, form: FakeForm, driver: IosDriver
    ) -> None:
        # iOS turns a wheel only to words it is given exactly, and says
        # nothing when it turned none.
        assert _do(driver, "select", _wheel(1), "march").passed
        assert form.month.value == "March" and form.said(TURNED)
        form.format_open = True
        assert _do(driver, "select", _wheel(4), "single").passed
        assert form.format.value == "Single, 7 inch"
        # The start of a word is not the word: 1 is not 15.
        assert _do(driver, "select", _wheel(2), "1").passed
        assert form.day.value == "1"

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
        # The years end: back to the first of them, then on to the last.
        turned = [call[1]["order"] for call in form.said(TURNED)]
        assert turned == ["next"] + ["previous"] * 12 + ["next"] * 21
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
        # A view that opens nothing has no option to choose.
        form.calls.clear()
        nowhere = _do(driver, "select", _id("code_status"), "Cassette")
        assert nowhere.message == "select failed: the list has no option 'Cassette'"
        assert form.said("write") == []


class TestACodeInBoxes:
    def test_the_text_goes_to_the_view_the_step_found(
        self, form: FakeForm, driver: IosDriver
    ) -> None:
        # The boxes are touched, which brings the keyboard up; but iOS names
        # no field as having it, and that used to be the end of the step.
        with pytest.raises(AppiumError, match="null"):
            form.active()
        assert _do(driver, "type", _id("code_boxes"), "123456").passed
        assert form.said("tap") == [("tap", 196, 458, 60)]
        assert form.said("write") == [("write", "boxes", "123456", False)]
        assert driver.read(_id("code_status"), "text") == ["Code 123456 accepted"]
        # Filling empties it first.
        assert _do(driver, "fill", _id("code_boxes"), "654321").passed
        assert form.said("write")[-1] == ("write", "boxes", "654321", True)
        assert form.code == "654321"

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
            asked.append((using, value))
            return find(using, value)

        monkeypatch.setattr(form, "find", noting)
        assert _do(driver, "type", _id("code_boxes"), "1").passed
        # The screen is described inside one more pair of tags than the
        # device searches: a path that kept them would find nothing.
        assert asked == [
            ("xpath", f"/{KIND}Application[1]/{KIND}Window[1]/{KIND}Other[1]")
        ]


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
        # A clock shows "3 o'clock" for 3, a list of countries more than a name.
        assert reads("3 o’clock", "3") and reads("Single, 7 inch", "single")
        assert not reads("30 minutes", "3") and not reads("15", "1")
        assert not reads("Single, 7 inch", "Sing") and not reads("March", "May")
        assert not reads("March", "") and not reads("", "March")
