"""Screen captures: their names, the library, the formats they are saved in,
the devices they come from and the addresses that serve them."""

import asyncio
import json
import os
import platform
import subprocess
from collections.abc import Coroutine
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.responses import FileResponse
from starlette.requests import Request

from sentinel import captures
from sentinel.capture_sources import (
    PNG_START,
    REAL_IPHONE,
    about_device,
    device_picture,
)
from sentinel.captures import (
    IMAGE,
    VIDEO,
    capture_name,
    delete_capture,
    find_capture,
    free_path,
    list_captures,
    make_thumb,
    run_ffmpeg,
    save_image,
    save_video,
    video_facts,
    slug,
    this_computer,
    thumb_path,
)
from sentinel.config import (
    ScreenCaptureSettings,
    load_settings,
    save_settings,
    validate_values,
)
from sentinel.devices import EMULATOR, PHONE, SIMULATOR, Device, Tools
from sentinel.platforms import Platform
from sentinel.ui import capture_routes
from sentinel.ui.capture_shortcut import clean, label
from starlette.requests import ClientDisconnect


def _picture(folder: Path) -> bytes:
    path = folder / "source.png"
    code, said = run_ffmpeg(
        ["-f", "lavfi", "-i", "testsrc=size=64x48", "-frames:v", "1", str(path)]
    )
    assert code == 0, said
    return path.read_bytes()


def _video(path: Path) -> Path:
    """A real one-second video, made by FFmpeg from its own test picture."""
    source = ["-f", "lavfi", "-i", "testsrc=size=160x120:rate=10", "-t", "1"]
    code, said = run_ffmpeg([*source, str(path)])
    assert code == 0, said
    return path


class TestNames:
    def test_a_name_says_what_when_and_on_what(self) -> None:
        taken = datetime(2026, 12, 6, 15, 30, 45)
        name = capture_name(IMAGE, taken, "Pixel 9 Android 16", "png")
        assert name == "image-2026-12-06_15-30-45-Pixel-9-Android-16.png"
        name = capture_name(VIDEO, taken, "macOS 27.2", "mp4")
        assert name == "video-2026-12-06_15-30-45-macOS-27.2.mp4"
        assert capture_name(IMAGE, taken, " · ", "jpg") == (
            "image-2026-12-06_15-30-45.jpg"
        )

    def test_odd_characters_become_one_dash(self) -> None:
        assert slug("iPhone 17 Pro · iOS 26.5") == "iPhone-17-Pro-iOS-26.5"
        assert slug("Google Chrome 143.0.7499.40") == "Google-Chrome-143.0.7499.40"
        assert slug("../../etc") == "etc"

    def test_a_name_already_taken_gets_a_number(self, tmp_path: Path) -> None:
        (tmp_path / "image-a.png").write_bytes(b"1")
        (tmp_path / "image-a-2.png").write_bytes(b"2")
        assert free_path(tmp_path, "image-a.png").name == "image-a-3.png"
        assert free_path(tmp_path, "image-b.png").name == "image-b.png"

    def test_the_computer_names_its_system_and_version(self) -> None:
        name = this_computer()
        assert len(name.split()) >= 2, name
        if platform.system() == "Darwin":
            assert name == f"macOS {platform.mac_ver()[0]}"

    def test_a_device_names_its_model_and_system(self) -> None:
        phone = Device(
            Platform.ANDROID, PHONE, "R5C", "Galaxy", "Android 15", model="SM-S921B"
        )
        assert about_device(phone) == "SM-S921B Android 15"
        emulator = Device(
            Platform.ANDROID, EMULATOR, "Pixel_9", "Pixel 9", "Android 16"
        )
        assert about_device(emulator) == "Pixel 9 Android 16"


class TestLibrary:
    def test_lists_captures_newest_first_and_nothing_else(self, tmp_path: Path) -> None:
        for name, when in (
            ("image-old.png", 100),
            ("video-new.mp4", 300),
            ("image-mid.webp", 200),
        ):
            path = tmp_path / name
            path.write_bytes(b"x")
            os.utime(path, (when, when))
        (tmp_path / "notes.txt").write_text("not a capture")
        (tmp_path / ".hidden.png").write_bytes(b"x")
        (tmp_path / ".thumbs").mkdir()
        found = list_captures(tmp_path)
        assert [capture.name for capture in found] == [
            "video-new.mp4",
            "image-mid.webp",
            "image-old.png",
        ]
        assert [capture.kind for capture in found] == [VIDEO, IMAGE, IMAGE]
        assert list_captures(tmp_path / "missing") == []

    def test_only_a_capture_in_the_folder_is_found(self, tmp_path: Path) -> None:
        (tmp_path / "image-a.png").write_bytes(b"x")
        (tmp_path / "notes.txt").write_text("x")
        outside = tmp_path.parent / "outside.png"
        outside.write_bytes(b"x")
        assert find_capture(tmp_path, "image-a.png") == tmp_path / "image-a.png"
        for name in (
            "notes.txt",
            "../outside.png",
            "sub/image-a.png",
            "..",
            ".x.png",
            "a\\b.png",
        ):
            assert find_capture(tmp_path, name) is None, name

    def test_delete_takes_the_small_picture_too(self, tmp_path: Path) -> None:
        (tmp_path / "video-a.mp4").write_bytes(b"x")
        thumb = thumb_path(tmp_path, "video-a.mp4")
        thumb.parent.mkdir()
        thumb.write_bytes(b"x")
        assert delete_capture(tmp_path, "video-a.mp4")
        assert not thumb.exists() and not (tmp_path / "video-a.mp4").exists()
        assert not delete_capture(tmp_path, "video-a.mp4")
        assert not delete_capture(tmp_path, "../x.mp4")


class TestFormats:
    @pytest.mark.parametrize(
        ("image_format", "ending", "start"),
        [
            ("png", ".png", PNG_START),
            ("jpeg", ".jpg", b"\xff\xd8"),
            ("webp", ".webp", b"RIFF"),
        ],
    )
    def test_a_picture_is_saved_in_the_chosen_format(
        self, tmp_path: Path, image_format: str, ending: str, start: bytes
    ) -> None:
        choices = ScreenCaptureSettings(image_format=image_format, image_quality=80)
        saved = save_image(
            choices, tmp_path / "lib", _picture(tmp_path), "Pixel 9 Android 16"
        )
        assert saved.error == "" and saved.path is not None
        assert saved.path.suffix == ending
        assert saved.path.name.startswith("image-")
        assert saved.path.name.endswith(f"-Pixel-9-Android-16{ending}")
        assert saved.path.read_bytes().startswith(start)
        assert [c.name for c in list_captures(tmp_path / "lib")] == [saved.path.name]

    def test_no_picture_is_not_saved(self, tmp_path: Path) -> None:
        saved = save_image(ScreenCaptureSettings(), tmp_path, b"", "x")
        assert saved.path is None and saved.error

    def test_a_failed_conversion_says_why_and_leaves_nothing(
        self, tmp_path: Path
    ) -> None:
        choices = ScreenCaptureSettings(image_format="jpeg")
        saved = save_image(choices, tmp_path, b"not a picture", "x")
        assert saved.path is None and saved.error
        assert list_captures(tmp_path) == []

    @pytest.mark.parametrize(
        ("video_format", "ending"),
        [("mp4", ".mp4"), ("webm", ".webm"), ("gif", ".gif")],
    )
    def test_a_recording_is_saved_in_the_chosen_format(
        self, tmp_path: Path, video_format: str, ending: str
    ) -> None:
        recorded = _video(tmp_path / "page.webm")
        choices = ScreenCaptureSettings(video_format=video_format)
        saved = save_video(choices, tmp_path / "lib", [recorded], "Chromium 143.0")
        assert saved.error == "" and saved.path is not None
        assert saved.path.suffix == ending
        assert saved.path.name.endswith(f"-Chromium-143.0{ending}")
        assert recorded.is_file()  # what was given stays where it was
        assert _streams(saved.path)

    @pytest.mark.parametrize("lasted", [3.0, 0.5])
    def test_a_recording_whose_clock_was_wrong_plays_as_long_as_it_took(
        self, tmp_path: Path, lasted: float
    ) -> None:
        """Appium's recording of an iPhone can play too slow or too fast."""
        recorded = _video(tmp_path / "screen.mp4")
        saved = save_video(
            ScreenCaptureSettings(), tmp_path / "lib", [recorded], "x", lasted=lasted
        )
        assert saved.path is not None, saved.error
        facts = video_facts(saved.path)
        assert facts is not None and abs(facts.seconds - lasted) < 0.25

    def test_a_recording_that_took_about_as_long_is_kept_as_it_is(
        self, tmp_path: Path
    ) -> None:
        recorded = _video(tmp_path / "screen.mp4")
        saved = save_video(
            ScreenCaptureSettings(), tmp_path / "lib", [recorded], "x", lasted=1.02
        )
        assert (
            saved.path is not None and saved.path.read_bytes() == recorded.read_bytes()
        )

    def test_the_parts_of_a_long_recording_become_one_video(
        self, tmp_path: Path
    ) -> None:
        parts = [_video(tmp_path / "device.mp4"), _video(tmp_path / "device-2.mp4")]
        saved = save_video(ScreenCaptureSettings(), tmp_path / "lib", parts, "Pixel 9")
        assert saved.path is not None, saved.error
        assert 1.8 <= _seconds(saved.path) <= 2.2

    def test_nothing_recorded_is_not_saved(self, tmp_path: Path) -> None:
        empty = tmp_path / "device.mp4"
        empty.write_bytes(b"")
        saved = save_video(
            ScreenCaptureSettings(), tmp_path, [empty, tmp_path / "gone.mp4"], "x"
        )
        assert saved.path is None and saved.error

    def test_a_video_gets_a_small_picture_once(self, tmp_path: Path) -> None:
        _video(tmp_path / "video-a.mp4")
        thumb = make_thumb(tmp_path, "video-a.mp4")
        assert thumb is not None and thumb.read_bytes().startswith(b"\xff\xd8")
        calls: list[list[str]] = []
        again = make_thumb(
            tmp_path, "video-a.mp4", lambda args, _: calls.append(args) or (0, "")
        )
        assert again == thumb and calls == []
        assert make_thumb(tmp_path, "missing.mp4") is None


def _streams(path: Path) -> bool:
    """True when FFmpeg reads the whole video without an error."""
    return run_ffmpeg(["-i", str(path), "-f", "null", "-"])[0] == 0


def _seconds(path: Path) -> float:
    """How long a video plays, as FFmpeg counts it while reading it whole."""
    done = subprocess.run(  # nosec B603
        [captures.ffmpeg(), "-hide_banner", "-i", str(path), "-f", "null", "-"],
        capture_output=True,
        check=False,
    )
    times = [
        part.split("time=")[1].split()[0]
        for part in done.stderr.decode().replace("\r", "\n").splitlines()
        if "time=" in part
    ]
    hours, minutes, seconds = times[-1].split(":")
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


class TestSettings:
    def test_defaults_and_the_folder_inside_the_project(self, tmp_path: Path) -> None:
        settings = load_settings(tmp_path)
        assert settings.screen_captures == ScreenCaptureSettings()
        assert settings.captures_dir == (tmp_path / ".sentinel" / "captures").resolve()

    def test_saved_choices_are_read_back(self, tmp_path: Path) -> None:
        values = {
            "screen_captures": {
                "folder": "shots",
                "image_format": "webp",
                "image_quality": 70,
                "video_format": "gif",
            }
        }
        assert save_settings(tmp_path, values).success
        settings = load_settings(tmp_path)
        assert settings.screen_captures == ScreenCaptureSettings(
            "shots", "webp", 70, "gif"
        )
        assert settings.captures_dir == (tmp_path / "shots").resolve()

    def test_a_full_path_is_kept(self, tmp_path: Path) -> None:
        elsewhere = tmp_path / "elsewhere"
        assert save_settings(
            tmp_path, {"screen_captures": {"folder": str(elsewhere)}}
        ).success
        assert load_settings(tmp_path / "").captures_dir == elsewhere.resolve()

    @pytest.mark.parametrize(
        "captures_values",
        [
            {"image_format": "bmp"},
            {"video_format": "avi"},
            {"image_quality": 0},
            {"image_quality": 101},
            {"folder": "  "},
        ],
    )
    def test_wrong_choices_are_refused(self, captures_values: dict[str, Any]) -> None:
        assert validate_values({"screen_captures": captures_values})


class _Done(SimpleNamespace):
    pass


def _runner(code: int, out: bytes = b"", err: bytes = b"") -> Any:
    asked: list[list[str]] = []

    def run(command: list[str], **_: Any) -> _Done:
        asked.append(command)
        return _Done(returncode=code, stdout=out, stderr=err)

    run.asked = asked  # type: ignore[attr-defined]
    return run


class TestDevices:
    android = Device(
        Platform.ANDROID,
        EMULATOR,
        "Pixel_9",
        "Pixel 9",
        "Android 16",
        serial="emulator-5554",
    )
    simulator = Device(
        Platform.IOS, SIMULATOR, "UDID-1", "iPhone 17", "iOS 26.5", serial="UDID-1"
    )
    tools = Tools(adb="/sdk/adb", xcrun="/usr/bin/xcrun")

    def test_android_gives_its_screen_as_png(self) -> None:
        run = _runner(0, PNG_START + b"rest")
        picture, problem = device_picture(self.android, self.tools, run)
        assert problem == "" and picture.startswith(PNG_START)
        assert run.asked == [
            ["/sdk/adb", "-s", "emulator-5554", "exec-out", "screencap", "-p"]
        ]

    def test_a_device_that_gives_no_picture_says_why(self) -> None:
        picture, problem = device_picture(
            self.android, self.tools, _runner(1, err=b"device offline\n")
        )
        assert picture == b"" and problem == "device offline"
        picture, problem = device_picture(
            self.android, self.tools, _runner(0, b"garbage")
        )
        assert picture == b"" and problem

    def test_a_simulator_is_asked_through_simctl(self) -> None:
        def run(command: list[str], **_: Any) -> _Done:
            Path(command[-1]).write_bytes(PNG_START + b"x")
            return _Done(returncode=0, stdout=b"", stderr=b"")

        picture, problem = device_picture(self.simulator, self.tools, run)
        assert problem == "" and picture.startswith(PNG_START)

    def test_without_the_tools_or_on_a_real_iphone_it_says_so(self) -> None:
        assert device_picture(self.android, Tools(), _runner(0))[1]
        assert device_picture(self.simulator, Tools(), _runner(0))[1]
        iphone = Device(Platform.IOS, PHONE, "000-1", "iPhone", "iOS 26")
        assert device_picture(iphone, self.tools, _runner(0))[1] == REAL_IPHONE


def _request(body: bytes, content_type: str) -> Request:
    chunks = [body[:7], body[7:]]

    async def receive() -> dict[str, Any]:
        part = chunks.pop(0) if chunks else b""
        return {"type": "http.request", "body": part, "more_body": bool(chunks)}

    scope = {
        "type": "http",
        "method": "POST",
        "path": "/captures/upload",
        "headers": [(b"content-type", content_type.encode())],
        "query_string": b"",
    }
    return Request(scope, receive)


def _answer(work: Coroutine[Any, Any, Any]) -> Any:
    """Await an address's answer in a thread of its own: the session's
    browser holds an event loop on this one."""
    with ThreadPoolExecutor(1) as worker:
        return worker.submit(asyncio.run, work).result()


class TestAddresses:
    @pytest.fixture(autouse=True)
    def _folder(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        settings = load_settings(tmp_path)
        monkeypatch.setattr(capture_routes, "get_settings", lambda: settings)
        self.folder = settings.captures_dir

    def test_a_capture_is_served_and_nothing_else(self) -> None:
        self.folder.mkdir(parents=True)
        (self.folder / "image-a.png").write_bytes(PNG_START)
        shown = _answer(capture_routes.capture_file("image-a.png"))
        assert isinstance(shown, FileResponse)
        saved = _answer(capture_routes.capture_file("image-a.png", download=True))
        assert "attachment" in saved.headers["content-disposition"]
        for name in ("../pyproject.toml", "notes.txt", "missing.png"):
            assert _answer(capture_routes.capture_file(name)).status_code == 404

    def test_a_picture_of_the_screen_is_saved_with_this_computer_s_name(
        self, tmp_path: Path
    ) -> None:
        request = _request(_picture(tmp_path), "image/png")
        answer = _answer(capture_routes.capture_upload(request, IMAGE))
        said = json.loads(answer.body)
        assert said["error"] == ""
        assert said["name"].startswith("image-") and said["name"].endswith(".png")
        assert slug(this_computer()) in said["name"]
        assert find_capture(self.folder, said["name"]) is not None
        assert list((self.folder / captures.WORK).iterdir()) == []

    def test_an_upload_that_is_cut_off_leaves_nothing_behind(self) -> None:
        # The tab was closed while the browser was sending a recording.
        sent = [b"half of a recording"]

        async def receive() -> dict[str, Any]:
            if sent:
                return {"type": "http.request", "body": sent.pop(), "more_body": True}
            return {"type": "http.disconnect"}

        scope = {
            "type": "http",
            "method": "POST",
            "path": "/captures/upload",
            "headers": [(b"content-type", b"video/webm")],
            "query_string": b"",
        }
        with pytest.raises(ClientDisconnect):
            _answer(capture_routes.capture_upload(Request(scope, receive), VIDEO))
        assert list((self.folder / captures.WORK).iterdir()) == []

    def test_a_recording_of_the_screen_is_converted(self, tmp_path: Path) -> None:
        recorded = _video(tmp_path / "screen.webm").read_bytes()
        answer = _answer(
            capture_routes.capture_upload(
                _request(recorded, "video/webm;codecs=vp9"), VIDEO
            )
        )
        said = json.loads(answer.body)
        assert said["error"] == "" and said["name"].endswith(".mp4")

    def test_an_unknown_kind_is_refused(self) -> None:
        answer = _answer(
            capture_routes.capture_upload(_request(b"x", "text/plain"), "music")
        )
        assert answer.status_code == 400


class TestUploadsAtTheEdges:
    @pytest.fixture(autouse=True)
    def _folder(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        settings = load_settings(tmp_path)
        monkeypatch.setattr(capture_routes, "get_settings", lambda: settings)
        self.folder = settings.captures_dir

    def test_a_recording_too_large_is_refused_and_not_kept(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(capture_routes, "MOST_BYTES", 10)
        answer = _answer(
            capture_routes.capture_upload(_request(b"x" * 40, "video/webm"), VIDEO)
        )
        said = json.loads(answer.body)
        assert said == {"name": "", "error": "The recording is too large to keep."}
        assert list((self.folder / captures.WORK).iterdir()) == []
        assert list_captures(self.folder) == []

    def test_something_that_is_no_capture_is_refused_before_it_is_read(self) -> None:
        read: list[int] = []

        async def receive() -> dict[str, Any]:
            read.append(1)
            return {"type": "http.request", "body": b"x", "more_body": False}

        scope = {"type": "http", "method": "POST", "path": "/", "headers": []}
        answer = _answer(capture_routes.capture_upload(Request(scope, receive), "song"))
        assert answer.status_code == 400 and not read
        assert not (self.folder / captures.WORK).exists()

    def test_bytes_that_are_no_picture_leave_nothing_behind(self) -> None:
        request = _request(b"this is not a picture at all", "image/png")
        said = json.loads(_answer(capture_routes.capture_upload(request, IMAGE)).body)
        assert said["name"] == "" and said["error"]
        assert list((self.folder / captures.WORK).iterdir()) == []


class TestShortcut:
    """The keys that take a screenshot from any page."""

    @pytest.mark.parametrize(
        ("pressed", "kept"),
        [
            ("Ctrl+Shift+KeyS", "Ctrl+Shift+KeyS"),
            ("Meta+Digit4", "Meta+Digit4"),
            ("Alt+Backquote", "Alt+Backquote"),
            # The keys held are kept in one order, whatever order they came in.
            ("Shift+Meta+Ctrl+KeyS", "Ctrl+Shift+Meta+KeyS"),
            # A function key needs no other key, and may have Shift.
            ("F8", "F8"),
            ("Shift+F12", "Shift+F12"),
        ],
    )
    def test_a_shortcut_is_kept_in_one_way(self, pressed: str, kept: str) -> None:
        assert clean(pressed) == kept

    @pytest.mark.parametrize(
        "pressed",
        [
            "",
            # Taken from every box one types in.
            "KeyS",
            "Shift+KeyS",
            "Digit4",
            # Keys the keyboard needs to move about a page and leave a dialog.
            "Ctrl+Tab",
            "Alt+Escape",
            # A key that is only held, a key held twice, and no key at all.
            "Ctrl+ShiftLeft",
            "Ctrl+Ctrl+KeyS",
            "Ctrl+",
            "Hyper+KeyS",
            "Ctrl+<script>",
        ],
    )
    def test_what_is_no_shortcut_is_not_kept(self, pressed: str) -> None:
        assert clean(pressed) == ""

    def test_a_shortcut_is_shown_as_its_keyboard_names_the_keys(self) -> None:
        assert label("Ctrl+Shift+KeyS") == "Ctrl+Shift+S"
        assert label("Ctrl+Alt+Meta+Digit4", mac=True) == "Control+Option+Command+4"
        assert label("Shift+F8", mac=True) == "Shift+F8"
        assert label("Alt+Backquote") == "Alt+Backquote"
