"""A video of a device's screen while a card runs: recorded, stopped and kept."""

import re
import subprocess
import time
from pathlib import Path
from typing import Any

import pytest

from sentinel import device_video, pytest_plugin
from sentinel.captures import ffmpeg, run_ffmpeg, video_facts
from sentinel.config import CaptureSettings, Settings
from sentinel.capture_sources import DeviceRecording
from sentinel.device_video import (
    ENDED_EARLY,
    NO_ADB,
    NO_XCODE,
    REAL_IPHONE,
    REFUSED,
    VIDEO_NAME,
    ScreenVideo,
    hold_last_picture,
    part_name,
)
from sentinel.devices import PHONE, Device, Tools
from sentinel.engine.device import DeviceOpen
from sentinel.engine.runner import RunOptions
from sentinel.models import AppConfig, Card, SessionConfig, Step, StepType
from sentinel.platforms import Platform
from sentinel.pytest_plugin import _device_video, _run_card
from sentinel.results import CardResult
from sentinel.runs import RunRecord

PIXEL = Device(Platform.ANDROID, "emulator", "Pixel", "Pixel", serial="emulator-5554")
IPHONE = Device(Platform.IOS, "simulator", "A1", "iPhone 17", serial="A1-B2")
TOOLS = Tools(adb="/sdk/adb", xcrun="/usr/bin/xcrun")


class Recorder:
    """A screen recorder that is not there: it runs until it is asked to end."""

    def __init__(self, ends_at_once: bool = False) -> None:
        self.pid = 4321
        self.code: int | None = 1 if ends_at_once else None
        self.killed = False

    def poll(self) -> int | None:
        return self.code

    def wait(self, timeout: float = 0) -> int:
        deadline = time.monotonic() + min(timeout, 2)
        while self.code is None and time.monotonic() < deadline:
            time.sleep(0.01)
        return self.code or 0

    def kill(self) -> None:
        self.killed, self.code = True, -9


class Adb:
    """The device as ``adb`` shows it: recorders started, files fetched."""

    def __init__(self, ends_at_once: bool = False) -> None:
        self.started: list[list[str]] = []
        self.asked: list[list[str]] = []
        self.recorders: list[Recorder] = []
        self.ends_at_once = ends_at_once
        self.empty: set[str] = set()  # files that come out with nothing in them

    def open(self, command: list[str], **how: Any) -> Recorder:
        del how
        self.started.append(command)
        self.recorders.append(Recorder(self.ends_at_once))
        return self.recorders[-1]

    def run(self, command: list[str], timeout_s: float = 20.0) -> tuple[int, str]:
        del timeout_s
        self.asked.append(command)
        if "pkill" in command:
            for recorder in self.recorders:
                recorder.code = recorder.code if recorder.code is not None else 0
        if "pull" in command:
            remote, local = command[-2], Path(command[-1])
            local.write_bytes(b"" if remote in self.empty else b"video")
        return 0, ""


def _video(
    device: Device, tmp_path: Path, adb: Adb, tools: Tools = TOOLS
) -> ScreenVideo:
    return ScreenVideo(
        device,
        tools,
        tmp_path / "run",
        run=adb.run,
        opener=adb.open,
        pause=lambda seconds: time.sleep(0.05),
        hold=lambda video, seconds: "",
    )


def _recorded(path: Path, pictures: int) -> Path:
    """A real H.264 video of so many pictures, fifteen to the second."""
    source = ["-f", "lavfi", "-i", "testsrc=size=64x48:rate=15"]
    wanted = ["-frames:v", str(pictures), "-pix_fmt", "yuv420p", str(path)]
    code, said = run_ffmpeg([*source, *wanted])
    assert code == 0, said
    return path


def _seconds(path: Path) -> float:
    facts = video_facts(path)
    assert facts is not None
    return facts.seconds


def test_the_files_of_a_video() -> None:
    assert part_name(1) == VIDEO_NAME == "device.mp4"
    assert part_name(2) == "device-2.mp4"


class TestAndroid:
    def test_the_screen_is_recorded_on_the_device_and_fetched(
        self, tmp_path: Path
    ) -> None:
        adb = Adb()
        video = _video(PIXEL, tmp_path, adb)
        assert video.begin() == "" and video.started
        started = adb.started[0]
        assert started[:5] == [
            "/sdk/adb",
            "-s",
            "emulator-5554",
            "shell",
            "screenrecord",
        ]
        assert started[5:7] == ["--time-limit", "170"]
        remote = started[-1]
        assert remote.startswith("/data/local/tmp/sentinel-") and remote.endswith(
            "-1.mp4"
        )
        assert video.finish() == ["device.mp4"]
        assert (tmp_path / "run" / "device.mp4").read_bytes() == b"video"
        shell = [command[3:] for command in adb.asked]
        # Asked to end, so the file is whole; fetched; taken off the device.
        assert shell == [
            ["shell", "pkill", "-2", "screenrecord"],
            ["pull", remote, str(tmp_path / "run" / "device.mp4")],
            ["shell", "rm", "-f", remote],
        ]
        assert not adb.recorders[0].killed
        assert video.finish() == []

    def test_a_long_run_comes_in_parts(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(device_video, "_STARTS_IN_S", 0)
        adb = Adb()
        video = _video(PIXEL, tmp_path, adb)
        assert video.begin() == ""
        adb.recorders[0].code = 0  # Android's three minutes are over
        deadline = time.monotonic() + 3
        while len(adb.recorders) < 2 and time.monotonic() < deadline:
            time.sleep(0.02)
        assert len(adb.recorders) == 2
        assert video.finish() == ["device.mp4", "device-2.mp4"]
        assert adb.started[1][-1].endswith("-2.mp4")

    def test_a_part_with_nothing_in_it_is_not_kept(self, tmp_path: Path) -> None:
        adb = Adb()
        video = _video(PIXEL, tmp_path, adb)
        assert video.begin() == ""
        adb.empty.add(adb.started[0][-1])
        assert video.finish() == []
        assert not (tmp_path / "run" / "device.mp4").exists()

    def test_a_device_that_does_not_record_says_so(self, tmp_path: Path) -> None:
        adb = Adb(ends_at_once=True)
        video = _video(PIXEL, tmp_path, adb)
        assert video.begin() == REFUSED and not video.started
        assert video.finish() == [] and adb.asked == []
        assert len(adb.started) == 1  # it is not tried over and over

    def test_without_adb_nothing_is_started(self, tmp_path: Path) -> None:
        adb = Adb()
        video = _video(PIXEL, tmp_path, adb, Tools())
        assert video.begin() == NO_ADB and adb.started == []


class TestASimulator:
    def test_xcode_records_into_the_folder_of_the_run(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        adb = Adb()
        video = _video(IPHONE, tmp_path, adb)
        assert video.begin() == ""
        target = tmp_path / "run" / "device.mp4"
        assert adb.started[0] == [
            "/usr/bin/xcrun",
            "simctl",
            "io",
            "A1-B2",
            "recordVideo",
            "--codec",
            "h264",
            "--force",
            str(target),
        ]

        def interrupted(pid: int, sign: int) -> None:
            assert (pid, sign) == (4321, device_video.signal.SIGINT)
            target.write_bytes(b"video")
            adb.recorders[0].code = 0

        monkeypatch.setattr(device_video.os, "kill", interrupted)
        held: list[tuple[Path, float]] = []

        def hold(written: Path, seconds: float) -> str:
            held.append((written, seconds))
            return "too short"

        video.hold = hold
        began = time.monotonic()
        time.sleep(0.2)
        assert video.finish() == ["device.mp4"]
        assert not adb.recorders[0].killed
        # Its last picture is held for as long as the recorder ran: from
        # when it was started until it was asked to end.
        assert [written for written, _ in held] == [target]
        assert 0.2 <= held[0][1] <= time.monotonic() - began + 0.5
        assert video.problem == "too short"

    def test_a_recorder_that_was_gone_before_the_end(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(
            device_video.os, "kill", lambda pid, sign: pytest.fail("gone already")
        )
        adb = Adb()
        video = _video(IPHONE, tmp_path, adb)
        video.hold = lambda written, seconds: pytest.fail("for how long is not known")
        assert video.begin() == ""
        (tmp_path / "run" / "device.mp4").write_bytes(b"video")
        adb.recorders[0].code = 1  # the simulator was restarted, say
        # Its last picture is not held to the end of the run: the recorder
        # saw only the start of it, and the video would show a still screen
        # for steps that moved it.
        assert video.finish() == ["device.mp4"]
        assert video.problem == ENDED_EARLY and "only up to then" in ENDED_EARLY

    def test_a_video_that_cannot_be_looked_at_is_kept_as_it_is(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        target = tmp_path / "run" / "device.mp4"

        def interrupted(pid: int, sign: int) -> None:
            target.write_bytes(b"video")
            adb.recorders[0].code = 0

        def broken(written: Path, seconds: float) -> str:
            raise RuntimeError("no FFmpeg program was found")

        monkeypatch.setattr(device_video.os, "kill", interrupted)
        adb = Adb()
        video = _video(IPHONE, tmp_path, adb)
        video.hold = broken
        assert video.begin() == ""
        # The end of a card does not hang on FFmpeg: the video is kept.
        assert video.finish() == ["device.mp4"] and target.read_bytes() == b"video"
        assert video.problem == (
            "The video of the simulator is kept as it was recorded, and may "
            "end before the run did: no FFmpeg program was found"
        )

    def test_a_recording_on_the_captures_page_says_the_same(self) -> None:
        recording = DeviceRecording(IPHONE, TOOLS)
        assert recording.problem == ""
        recording._video.problem = ENDED_EARLY  # pylint: disable=protected-access
        assert recording.problem == ENDED_EARLY
        recording.close()

    def test_an_android_video_is_left_as_it_was_fetched(self, tmp_path: Path) -> None:
        adb = Adb()
        video = _video(PIXEL, tmp_path, adb)
        video.hold = lambda written, seconds: pytest.fail("not a simulator's")
        assert video.begin() == ""
        assert video.finish() == ["device.mp4"] and video.problem == ""

    def test_a_recorder_that_does_not_end_is_stopped(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(device_video, "_ENDS_IN_S", 0.05)
        monkeypatch.setattr(device_video.os, "kill", lambda pid, sign: None)

        class Deaf(Recorder):
            def wait(self, timeout: float = 0) -> int:
                raise device_video.subprocess.TimeoutExpired("xcrun", timeout)

        adb = Adb()
        deaf = Deaf()
        video = _video(IPHONE, tmp_path, adb)
        video.opener = lambda command, **how: deaf
        assert video.begin() == ""
        assert video.finish() == [] and deaf.killed

    def test_what_cannot_be_recorded_says_why(self, tmp_path: Path) -> None:
        adb = Adb()
        phone = Device(Platform.IOS, PHONE, "00008", "My iPhone", serial="00008")
        assert _video(phone, tmp_path, adb).begin() == REAL_IPHONE
        assert _video(IPHONE, tmp_path, adb, Tools()).begin() == NO_XCODE
        assert adb.started == []
        gone = Adb(ends_at_once=True)
        assert _video(IPHONE, tmp_path, gone).begin() == REFUSED

        def missing(command: list[str], **how: Any) -> Any:
            raise OSError("no such program")

        broken = _video(IPHONE, tmp_path, adb)
        broken.opener = missing
        assert broken.begin() == f"{REFUSED} (no such program)"


class TestAScreenThatDoesNotChange:
    """Xcode's recorder writes a picture only when the screen changes."""

    def test_one_picture_lasts_as_long_as_it_was_recorded_for(
        self, tmp_path: Path
    ) -> None:
        video = _recorded(tmp_path / "device.mp4", 1)
        assert _seconds(video) < 0.1  # a video of no length
        assert hold_last_picture(video, 31.0) == ""
        assert 30.9 <= _seconds(video) <= 31.1
        assert run_ffmpeg(["-i", str(video), "-f", "null", "-"])[0] == 0
        assert [path.name for path in tmp_path.iterdir()] == ["device.mp4"]

    def test_what_did_not_change_at_the_end_is_put_back(self, tmp_path: Path) -> None:
        video = _recorded(tmp_path / "device.mp4", 45)
        assert 2.9 <= _seconds(video) <= 3.1
        assert hold_last_picture(video, 12.5) == ""
        assert 12.3 <= _seconds(video) <= 12.6
        # Every picture is still there, when it was: nothing is encoded anew.
        said = subprocess.run(
            [ffmpeg(), "-i", str(video), "-f", "null", "-"],
            capture_output=True,
            check=False,
        ).stderr.decode(errors="replace")
        assert re.search(r"frame=\s*45\b", said)

    def test_a_video_about_as_long_as_its_recording_is_left_alone(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        video = _recorded(tmp_path / "device.mp4", 45)
        whole = video.read_bytes()
        monkeypatch.setattr(
            device_video, "run_ffmpeg", lambda *asked: pytest.fail("not needed")
        )
        # A recorder takes a moment to start: so much is no missing end.
        assert hold_last_picture(video, 4.5) == ""
        assert hold_last_picture(video, 1.0) == ""
        assert video.read_bytes() == whole
        # What is no video is left as it is, and nothing is said of it.
        broken = tmp_path / "broken.mp4"
        broken.write_bytes(b"video")
        assert hold_last_picture(broken, 30.0) == ""
        assert broken.read_bytes() == b"video"

    def test_a_video_that_stays_too_short_is_said_to_be(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        video = _recorded(tmp_path / "device.mp4", 1)
        whole = video.read_bytes()

        def failing(arguments: list[str], timeout_s: float = 0) -> tuple[int, str]:
            Path(arguments[-1]).write_bytes(b"half a file")
            return 1, "no such filter"

        monkeypatch.setattr(device_video, "run_ffmpeg", failing)
        said = hold_last_picture(video, 40.0)
        assert said == (
            "The video of the simulator shows 0.1 s of the 40 s it was recorded "
            "for: Xcode's recorder writes a picture only when the screen "
            "changes, and the last one could not be held to the end."
        )
        assert video.read_bytes() == whole
        assert [path.name for path in tmp_path.iterdir()] == ["device.mp4"]


class TestInARun:
    @staticmethod
    def _settings(tmp_path: Path, video: bool) -> Settings:
        return Settings(
            root=tmp_path,
            cards_dir=tmp_path,
            data_dir=tmp_path,
            capture=CaptureSettings(video=video),
        )

    @staticmethod
    def _card(video: bool | None = None) -> Card:
        return Card(
            name="Shop",
            platform=Platform.ANDROID,
            app=AppConfig(id="com.example.shop"),
            session=SessionConfig(video=video),
        )

    def test_the_card_or_the_settings_ask_for_it(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        begun: list[Any] = []

        class Filming:
            def __init__(self, device: Device, tools: Tools, folder: Path) -> None:
                begun.append((device, folder))

            @staticmethod
            def begin() -> str:
                return ""

        monkeypatch.setattr(pytest_plugin, "ScreenVideo", Filming)
        monkeypatch.setattr(pytest_plugin, "find_tools", Tools)
        opened = DeviceOpen(device="Pixel 9", serial="emulator-5554")
        kept = RunOptions(artifacts_dir=tmp_path / "run")
        off, on = self._settings(tmp_path, False), self._settings(tmp_path, True)
        assert _device_video(off, self._card(), opened, kept) is None
        assert _device_video(on, self._card(False), opened, kept) is None
        # A run that keeps nothing has no folder for a video.
        assert _device_video(on, self._card(), opened, RunOptions()) is None
        assert _device_video(on, self._card(), DeviceOpen(), kept) is None
        assert begun == []
        assert _device_video(on, self._card(), opened, kept) is not None
        assert _device_video(off, self._card(True), opened, kept) is not None
        device, folder = begun[0]
        assert (device.platform, device.serial) == (Platform.ANDROID, "emulator-5554")
        assert folder == tmp_path / "run" and len(begun) == 2

    def test_a_video_that_cannot_be_made_is_said_once_and_the_run_goes_on(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(pytest_plugin, "find_tools", Tools)
        monkeypatch.setattr(pytest_plugin, "_NOTES", [])
        opened = DeviceOpen(device="Pixel 9", serial="emulator-5554")
        kept = RunOptions(artifacts_dir=tmp_path / "run")
        on = self._settings(tmp_path, True)
        assert _device_video(on, self._card(), opened, kept) is None
        assert _device_video(on, self._card(), opened, kept) is None
        notes = pytest_plugin._NOTES  # pylint: disable=protected-access
        assert notes == [f"The screen of the device was not recorded: {NO_ADB}"]

    def test_what_is_to_be_said_of_a_video_is_in_the_closing_lines(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        opened = DeviceOpen(driver=object(), device="iPhone 17", serial="A1-B2")  # type: ignore[arg-type]

        class Sessions:
            def __init__(self, *asked: Any) -> None:
                del asked

            @staticmethod
            def open() -> DeviceOpen:
                return opened

            @staticmethod
            def close() -> None:
                return None

        class Filmed:
            problem = "The video of the simulator shows 0.1 s of the 40 s"

            @staticmethod
            def finish() -> list[str]:
                return ["device.mp4"]

        ran = CardResult(card_id="shop", name="Shop")
        monkeypatch.setattr(pytest_plugin, "DeviceSessions", Sessions)
        monkeypatch.setattr(pytest_plugin, "_device_log", lambda *asked: None)
        monkeypatch.setattr(pytest_plugin, "_network_log", lambda *asked: None)
        monkeypatch.setattr(pytest_plugin, "_device_video", lambda *asked: Filmed())
        monkeypatch.setattr(pytest_plugin, "_in_browser", lambda *asked: ran)
        monkeypatch.setattr(pytest_plugin, "_NOTES", [])

        class Compiling:
            settings = self._settings(tmp_path, True)

        card = self._card()
        card.steps = [
            Step(type=StepType.ACTION, options={"verb": "press", "value": "back"})
        ]
        result = _run_card(card, Compiling(), RunOptions(), True, lambda event: None)  # type: ignore[arg-type]
        assert result.videos == [{"device": "iPhone 17", "file": "device.mp4"}]
        assert pytest_plugin._NOTES == [  # pylint: disable=protected-access
            Filmed.problem
        ]

    def test_the_run_knows_the_files_of_the_device(self) -> None:
        record = RunRecord(
            "r1", "shop", "Shop", "passed", "", 1, 0, 0, 0.0, False, None
        )
        assert record.device_videos() == []
        record.videos = [
            {"language": "", "file": "video.webm"},
            {"device": "Pixel 9 · Android 16", "file": "device.mp4"},
            {"device": "Pixel 9 · Android 16", "file": "device-2.mp4"},
        ]
        assert record.device_videos() == ["device.mp4", "device-2.mp4"]
        # The browser's video is still the one of the run's language.
        assert record.video_of("") == "video.webm"
        record.videos = record.videos[1:]
        assert record.video_of("") is None
