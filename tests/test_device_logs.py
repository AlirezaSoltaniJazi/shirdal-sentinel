"""Device logs: reading logcat and the iOS logs, filtering them, keeping them."""

import io
import json
import plistlib
from pathlib import Path
from typing import Any

import pytest

from sentinel import device_logs, devices
from sentinel.cli import main
from sentinel.device_logs import (
    NO_IPHONE_LOG,
    Filter,
    LogLine,
    LogStream,
    RunLog,
    command_for,
    follow,
    level_of,
    names_of,
    parse_logcat,
    parse_simulator,
    parse_syslog,
    save,
)
from sentinel.devices import EMULATOR, PHONE, RUNNING, SIMULATOR, Device, Tools
from sentinel.platforms import Platform
from sentinel.ui.pages.device_log import LEVEL_CLASSES, file_name, shown

ADB, XCRUN = "/sdk/platform-tools/adb", "/usr/bin/xcrun"
TOOLS = Tools(adb=ADB, emulator=None, xcrun=XCRUN)
PIXEL = Device(
    Platform.ANDROID,
    EMULATOR,
    "Pixel_9",
    "Pixel 9",
    "Android 16",
    RUNNING,
    "emulator-5554",
)
IPHONE_17 = Device(
    Platform.IOS, SIMULATOR, "SIM-1", "iPhone 17", "iOS 26.5", RUNNING, "SIM-1"
)
REAL_IPHONE = Device(Platform.IOS, PHONE, "00008130-A", "Ada's iPhone", state=RUNNING)
SHOP = "dev.sentinel.recordshop"
LOGCAT = """--------- beginning of main
12-03 10:47:12.100  3831  3831 I RecordShop: Searched for 'blue': 3 found
12-03 10:47:12.200  3831  3840 D InsetsController: hide(ime())
12-03 10:47:12.300   987   987 W Coversheet: Rom update: slow
12-03 10:47:12.400  3831  3831 E RecordShop: Sold out, cannot be ordered: Kind of Blue
12-03 10:47:12.500   501   600 A libc    : Fatal signal 11 in tid 3831 (dev.sentinel.recordshop)
not a line of the log
"""


def _simulator(message: str, kind: str = "Default", **more: Any) -> str:
    entry = {
        "timestamp": "2026-12-03 10:47:12.345678+0000",
        "messageType": kind,
        "eventMessage": message,
        "processImagePath": "/Apps/RecordShop.app/RecordShop",
        "processID": 4242,
        "subsystem": "",
    } | more
    return json.dumps(entry) + "\n"


class FakeProgram:
    """Stands in for the program that follows a log: it prints fixed lines."""

    def __init__(self, text: str) -> None:
        self.stdout = io.StringIO(text)
        self.stopped = False

    def poll(self) -> int | None:
        """Running until it was told to stop."""
        return 0 if self.stopped else None

    def wait(self, timeout: float | None = None) -> int:
        """It ends at once."""
        del timeout
        return 0

    def terminate(self) -> None:
        """Stop."""
        self.stopped = True


def _stream(
    device: Device, text: str, names: dict[int, str] | None = None
) -> LogStream:
    """A stream that reads fixed lines, read to its end."""
    asked: list[list[str]] = []

    def run(command: list[str], timeout_s: float = 20) -> tuple[int, str]:
        del timeout_s
        asked.append(command)
        table = "PID NAME\n" + "".join(
            f"{pid} {name}\n" for pid, name in (names or {}).items()
        )
        return 0, table

    stream = LogStream(device, TOOLS, opener=lambda *a, **k: FakeProgram(text), run=run)
    assert stream.start() == ""
    for _ in range(200):
        if len(stream.lines_after(0)) >= text.count("\n") - 2 or not text:
            break
        __import__("time").sleep(0.01)
    return stream


class TestReadingALine:
    def test_logcat(self) -> None:
        line = parse_logcat(
            "12-03 10:47:12.100  3831  3840 I RecordShop: Searched: 3", {3831: SHOP}
        )
        assert line == LogLine(
            "12-03 10:47:12.100", "I", SHOP, 3831, "RecordShop", "Searched: 3"
        )
        assert (
            line.text()
            == "12-03 10:47:12.100 I dev.sentinel.recordshop RecordShop: Searched: 3"
        )
        # A tag can have spaces before its colon, and a crash is fatal.
        crash = parse_logcat(
            "12-03 10:47:12.500   501   600 A libc    : Fatal signal 11"
        )
        assert crash is not None and (crash.level, crash.tag, crash.process) == (
            "F",
            "libc",
            "",
        )
        assert crash.text() == "12-03 10:47:12.500 F 501 libc: Fatal signal 11"
        assert parse_logcat("--------- beginning of main") is None
        assert parse_logcat("") is None

    def test_a_simulator(self) -> None:
        line = parse_simulator(_simulator("Searched for 'blue': 3 found"))
        assert line == LogLine(
            "12-03 10:47:12.345",
            "I",
            "RecordShop",
            4242,
            "",
            "Searched for 'blue': 3 found",
        )
        assert (
            line.text()
            == "12-03 10:47:12.345 I RecordShop Searched for 'blue': 3 found"
        )
        fault = parse_simulator(
            _simulator("boom", "Fault", subsystem="com.apple.UIKit")
        )
        assert fault is not None and (fault.level, fault.tag) == (
            "F",
            "com.apple.UIKit",
        )
        assert parse_simulator(_simulator("quiet", "Debug")).level == "D"  # type: ignore[union-attr]
        for no_entry in (
            "Filtering the log data using ...",
            "{not json",
            '{"other": 1}',
        ):
            assert parse_simulator(no_entry) is None

    def test_a_real_iphone(self) -> None:
        line = parse_syslog(
            "Dec  3 10:47:12 Adas-iPhone RecordShop(UIKitCore)[4242] <Notice>: Searched: 3"
        )
        assert line == LogLine(
            "Dec  3 10:47:12", "I", "RecordShop", 4242, "UIKitCore", "Searched: 3"
        )
        plain = parse_syslog(
            "Dec  3 10:47:13 Adas-iPhone kernel[0] <Error>: out of space"
        )
        assert plain is not None and (plain.process, plain.level, plain.tag) == (
            "kernel",
            "E",
            "",
        )
        assert parse_syslog("[connected]") is None


class TestFiltering:
    LINES = [
        LogLine("t", "I", SHOP, 1, "RecordShop", "Searched for 'blue': 3 found"),
        LogLine("t", "D", SHOP, 1, "InsetsController", "hide(ime())"),
        LogLine("t", "W", "com.android.systemui", 2, "Coversheet", "slow"),
        LogLine("t", "E", SHOP, 1, "RecordShop", "Sold out: Kind of Blue"),
        LogLine("t", "F", "", 3, "libc", "Fatal signal 11"),
    ]

    def _kept(self, **wanted: str) -> list[str]:
        return [line.level for line in self.LINES if Filter(**wanted).takes(line)]

    def test_by_app_by_level_and_by_words(self) -> None:
        assert self._kept() == ["I", "D", "W", "E", "F"]
        assert self._kept(app=SHOP) == ["I", "D", "E"]
        assert self._kept(app="RECORDSHOP") == [
            "I",
            "D",
            "E",
        ]  # part of a name, any case
        assert self._kept(level="W") == ["W", "E", "F"]
        assert self._kept(words="blue") == ["I", "E"]
        assert self._kept(words="sold KIND") == ["E"]
        assert self._kept(app=SHOP, level="E", words="blue") == ["E"]
        assert self._kept(app="nothing") == []

    def test_a_level_by_any_of_its_names(self) -> None:
        assert [
            level_of(name) for name in ("warning", "W", "Warn", "ERROR", "fatal")
        ] == [
            "W",
            "W",
            "W",
            "E",
            "F",
        ]
        assert level_of("") == "V" and level_of("loud") == "V"

    def test_what_the_page_shows(self) -> None:
        assert [line.level for line in shown(self.LINES, Filter(level="W"))] == [
            "W",
            "E",
            "F",
        ]
        assert [line.level for line in shown(self.LINES, Filter(), most=2)] == [
            "E",
            "F",
        ]
        assert set(LEVEL_CLASSES) == set(device_logs.LEVELS)
        assert file_name(PIXEL, SHOP) == "Pixel-9-dev.sentinel.recordshop.log"
        assert file_name(REAL_IPHONE, "") == "Ada-s-iPhone.log"


class TestTheProgramThatFollows:
    def test_each_kind_of_device_has_its_own(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        assert command_for(PIXEL, TOOLS) == (
            [ADB, "-s", "emulator-5554", "logcat", "-v", "threadtime", "-T", "200"],
            "",
        )
        simulator, problem = command_for(IPHONE_17, TOOLS)
        assert problem == "" and simulator[:5] == [
            XCRUN,
            "simctl",
            "spawn",
            "SIM-1",
            "log",
        ]
        assert "ndjson" in simulator
        monkeypatch.setattr(
            device_logs.shutil, "which", lambda name: "/opt/bin/idevicesyslog"
        )
        assert command_for(REAL_IPHONE, TOOLS) == (
            ["/opt/bin/idevicesyslog", "-u", "00008130-A"],
            "",
        )
        monkeypatch.setattr(device_logs.shutil, "which", lambda name: None)
        assert command_for(REAL_IPHONE, TOOLS) == ([], NO_IPHONE_LOG)
        assert "adb was not found" in command_for(PIXEL, Tools())[1]
        assert "Xcode was not found" in command_for(IPHONE_17, Tools())[1]


class TestAStream:
    def test_lines_are_read_numbered_and_named_by_their_app(self) -> None:
        stream = _stream(PIXEL, LOGCAT, {3831: SHOP, 987: "com.android.systemui"})
        lines = stream.lines_after(0)
        assert [(line.number, line.level, line.process) for line in lines] == [
            (1, "I", SHOP),
            (2, "D", SHOP),
            (3, "W", "com.android.systemui"),
            (4, "E", SHOP),
            (5, "F", ""),  # a process nobody could name
        ]
        assert [line.number for line in stream.lines_after(3)] == [4, 5]
        assert stream.running
        stream.stop()
        assert (
            not stream.running and len(stream.lines_after(0)) == 5
        )  # what was read stays

    def test_only_so_many_lines_are_remembered(self) -> None:
        text = "".join(
            f"12-03 10:00:00.{n:03}  1  1 I T: line {n}\n" for n in range(30)
        )
        stream = LogStream(
            PIXEL, TOOLS, keep=10, opener=lambda *a, **k: FakeProgram(text)
        )
        stream.start()
        for _ in range(200):
            if stream.lines_after(29):
                break
            __import__("time").sleep(0.01)
        kept = stream.lines_after(0)
        assert [line.number for line in kept] == list(range(21, 31))
        assert kept[-1].message == "line 29"

    def test_a_log_that_cannot_be_read_says_why(self) -> None:
        nothing = LogStream(PIXEL, Tools())
        assert "adb was not found" in nothing.start() and not nothing.running

        def broken(*args: Any, **kwargs: Any) -> None:
            raise OSError("no such file")

        failed = LogStream(PIXEL, TOOLS, opener=broken)
        assert failed.start() == "The log could not be read: no such file"

    def test_following_until_the_log_ends(self) -> None:
        stream = _stream(PIXEL, LOGCAT, {3831: SHOP})
        written: list[str] = []
        stream.stop()  # the program ended: what it printed is all there is
        kept = follow(
            stream, Filter(app=SHOP, level="I"), written.append, pause=lambda s: None
        )
        assert [line.level for line in kept] == ["I", "E"]
        assert written[0] == (
            "12-03 10:47:12.100 I dev.sentinel.recordshop RecordShop: "
            "Searched for 'blue': 3 found\n"
        )


class TestKeeping:
    def test_lines_are_saved_without_what_must_stay_out(self, tmp_path: Path) -> None:
        lines = [
            LogLine("t", "I", SHOP, 1, "RecordShop", "token abc123 taken"),
            LogLine("t", "E", SHOP, 1, "RecordShop", "boom"),
        ]
        path = tmp_path / "run" / "device.log"
        count = save(lines, path, lambda text: text.replace("abc123", "••••••"))
        assert count == 2 and path.read_text(encoding="utf-8").splitlines() == [
            "t I dev.sentinel.recordshop RecordShop: token •••••• taken",
            "t E dev.sentinel.recordshop RecordShop: boom",
        ]
        assert save([], tmp_path / "empty.log") == 0

    def test_a_run_keeps_the_apps_own_lines_and_the_errors_about_it(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(device_logs.time, "sleep", lambda seconds: None)
        stream = LogStream(
            PIXEL,
            TOOLS,
            opener=lambda *a, **k: FakeProgram(LOGCAT),
            run=lambda command, t=20: (0, f"PID NAME\n3831 {SHOP}\n"),
        )
        log = RunLog(stream, SHOP)
        log.begin()
        for _ in range(200):
            if len(stream.lines_after(0)) >= 4:
                break
            __import__("time").sleep(0.01)
        written = tmp_path / "device.log"
        assert log.finish(written) == 4
        kept = written.read_text(encoding="utf-8")
        assert "Searched for 'blue': 3 found" in kept and "hide(ime())" in kept
        # The crash is told by the system, and names the app: it is kept.
        assert "Fatal signal 11 in tid 3831 (dev.sentinel.recordshop)" in kept
        assert "Coversheet" not in kept  # another app's line

    def test_inside_an_ios_app_only_its_own_lines_and_what_went_wrong(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(device_logs.time, "sleep", lambda seconds: None)
        text = (
            _simulator("Searched for 'blue': 3 found")
            + _simulator("layout pass", "Debug", subsystem="com.apple.UIKit")
            + _simulator("haptics failed", "Error", subsystem="com.apple.UIKit")
            + _simulator("other app", processImagePath="/Apps/Maps.app/Maps")
        )
        stream = LogStream(IPHONE_17, TOOLS, opener=lambda *a, **k: FakeProgram(text))
        log = RunLog(stream, SHOP, names=[SHOP, "recordshop", "RecordShop"])
        log.begin()
        for _ in range(200):
            if len(stream.lines_after(0)) >= 2:
                break
            __import__("time").sleep(0.01)
        assert log.finish(tmp_path / "device.log") == 2
        kept = (tmp_path / "device.log").read_text(encoding="utf-8").splitlines()
        assert kept == [
            "12-03 10:47:12.345 I RecordShop Searched for 'blue': 3 found",
            "12-03 10:47:12.345 E RecordShop com.apple.UIKit: haptics failed",
        ]
        unread = RunLog(LogStream(PIXEL, Tools()), SHOP)
        unread.begin()
        assert not unread.started and unread.finish(tmp_path / "none.log") == 0

    def test_what_an_apps_lines_are_named_by(self, tmp_path: Path) -> None:
        app = tmp_path / "RecordShop.app"
        app.mkdir()
        with (app / "Info.plist").open("wb") as about:
            plistlib.dump({"CFBundleExecutable": "RecordShop"}, about)

        def run(command: list[str], timeout_s: float = 20) -> tuple[int, str]:
            del timeout_s
            assert command[:3] == [XCRUN, "simctl", "get_app_container"]
            return 0, f"{app}\n"

        assert names_of(PIXEL, TOOLS, SHOP, run) == [SHOP]
        assert names_of(IPHONE_17, TOOLS, SHOP, run) == [
            SHOP,
            "recordshop",
            "RecordShop",
        ]
        # A real iPhone cannot be asked: the last word of the id is tried.
        assert names_of(REAL_IPHONE, TOOLS, "com.example.Shop", run) == [
            "com.example.Shop",
            "Shop",
        ]
        assert names_of(
            IPHONE_17, TOOLS, SHOP, lambda c, t=20: (1, "not installed")
        ) == [
            SHOP,
            "recordshop",
        ]


class TestWhatIsOnADevice:
    def test_the_apps_a_person_installed(self) -> None:
        def run(command: list[str], timeout_s: float = 20) -> tuple[int, str]:
            del timeout_s
            if command[0] == ADB:
                return (
                    0,
                    "package:io.appium.settings\npackage:dev.sentinel.recordshop\n",
                )
            return 0, (
                '"com.apple.Maps" = { ApplicationType = System; CFBundleExecutable = Maps; };\n'
                '"dev.sentinel.recordshop" = { ApplicationType = User; '
                "CFBundleExecutable = RecordShop; };\n"
            )

        assert device_logs.apps_of(PIXEL, TOOLS, run) == [SHOP, "io.appium.settings"]
        assert device_logs.apps_of(IPHONE_17, TOOLS, run) == ["RecordShop"]
        assert device_logs.apps_of(REAL_IPHONE, TOOLS, run) == []

    def test_the_processes_of_an_android_device(self) -> None:
        listed = "  PID NAME\n    1 init\n 3831 dev.sentinel.recordshop\nbad line\n"
        found = device_logs.processes_of(PIXEL, TOOLS, lambda c, t=20: (0, listed))
        assert found == {1: "init", 3831: SHOP}
        assert (
            device_logs.processes_of(IPHONE_17, TOOLS, lambda c, t=20: (0, listed))
            == {}
        )


class TestTheCommand:
    def test_following_the_one_device_that_is_running(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        listing = {
            Platform.ANDROID: devices.Listing([PIXEL]),
            Platform.IOS: devices.Listing([]),
        }
        monkeypatch.setattr(devices, "find_tools", lambda: TOOLS)
        monkeypatch.setattr(devices, "list_devices", lambda tools: listing)
        monkeypatch.setattr(
            device_logs,
            "LogStream",
            lambda device, tools: _stopped(_stream(device, LOGCAT, {3831: SHOP})),
        )
        saved = tmp_path / "shop.log"
        assert (
            main(["logs", "--app", SHOP, "--level", "info", "--save", str(saved)]) == 0
        )
        said = capsys.readouterr()
        assert said.out.splitlines() == [
            "12-03 10:47:12.100 I dev.sentinel.recordshop RecordShop: Searched for 'blue': 3 found",
            "12-03 10:47:12.400 E dev.sentinel.recordshop RecordShop: Sold out, cannot be "
            "ordered: Kind of Blue",
        ]
        assert "Saved 2 lines" in said.err and len(saved.read_text().splitlines()) == 2
        assert main(["logs", "Pixel 9", "--grep", "sold", "--seconds", "1"]) == 0
        assert "Sold out" in capsys.readouterr().out

    def test_it_asks_which_device_when_that_is_not_clear(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        both = {
            Platform.ANDROID: devices.Listing([PIXEL]),
            Platform.IOS: devices.Listing([IPHONE_17]),
        }
        monkeypatch.setattr(devices, "find_tools", lambda: TOOLS)
        monkeypatch.setattr(devices, "list_devices", lambda tools: both)
        assert main(["logs"]) == 2
        assert "Running now: Pixel 9, iPhone 17" in capsys.readouterr().err
        monkeypatch.setattr(devices, "list_devices", lambda tools: {})
        assert main(["logs", "Pixel 9"]) == 2
        assert "Running now: none" in capsys.readouterr().err


def _stopped(stream: LogStream) -> LogStream:
    """A stream whose program has ended, so following it ends too."""
    start = stream.start
    del start
    stream.start = lambda: ""  # type: ignore[method-assign]
    stream.stop()
    return stream
