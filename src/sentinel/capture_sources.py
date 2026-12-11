"""Where a screen capture comes from: an Android device or an iOS simulator.

A picture is asked of the system's own tools: ``adb`` for Android, Xcode's
``simctl`` for a simulator. A recording uses the recorder a run's video uses,
which takes a long Android recording in parts. The whole screen is captured
by the browser the web app is open in, and a web page by the browser
Sentinel opens for it (``inspector_web``). A real iPhone answers only
Appium, so the Inspector, which holds it through Appium, captures it.
"""

import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from sentinel.device_video import NO_ADB, NO_XCODE, ScreenVideo
from sentinel.devices import PHONE, Device, Tools
from sentinel.platforms import Platform

PNG_START = b"\x89PNG\r\n\x1a\n"
REAL_IPHONE = (
    "A real iPhone is captured from the Inspector: open it there, then press "
    "Take a screenshot or Start recording."
)
_TIMEOUT_S = 30.0

Runner = Callable[..., Any]


def about_device(device: Device) -> str:
    """The device and its system, such as ``Pixel 9 Android 16``."""
    return f"{device.model or device.name} {device.system}".strip()


def is_real_iphone(device: Device) -> bool:
    """True for an iPhone or iPad itself, which only Appium reaches."""
    return device.platform is Platform.IOS and device.kind == PHONE


def _taken(command: list[str], run: Runner) -> tuple[bytes, str]:
    """What a program wrote, or why it wrote nothing."""
    try:
        # A fixed program with a fixed list of arguments, and no shell.
        done = run(command, capture_output=True, timeout=_TIMEOUT_S, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        return b"", str(error)
    if done.returncode != 0:
        said = done.stderr.decode(errors="replace").strip().splitlines()
        return b"", said[-1] if said else "The device gave no picture."
    return done.stdout, ""


def device_picture(
    device: Device, tools: Tools, run: Runner = subprocess.run
) -> tuple[bytes, str]:
    """A picture of the device's screen, as PNG, or why there is none."""
    if is_real_iphone(device):
        return b"", REAL_IPHONE
    if device.platform is Platform.IOS:
        if tools.xcrun is None:
            return b"", NO_XCODE
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "screen.png"
            command = [tools.xcrun, "simctl", "io", device.serial or device.id]
            _, problem = _taken([*command, "screenshot", "--type=png", str(path)], run)
            picture = path.read_bytes() if path.is_file() else b""
    else:
        if tools.adb is None:
            return b"", NO_ADB
        command = [tools.adb, "-s", device.serial, "exec-out", "screencap", "-p"]
        picture, problem = _taken(command, run)
    if not picture.startswith(PNG_START):
        return b"", problem or "The device gave no picture."
    return picture, ""


class DeviceRecording:
    """A recording of a device's screen, from Start to Stop."""

    def __init__(self, device: Device, tools: Tools) -> None:
        self.device = device
        # pylint: disable-next=consider-using-with
        self._work = tempfile.TemporaryDirectory()
        self._video = ScreenVideo(device, tools, Path(self._work.name))

    def begin(self) -> str:
        """Start. Returns why it could not, or nothing."""
        if is_real_iphone(self.device):
            return REAL_IPHONE
        return self._video.begin()

    def finish(self) -> list[Path]:
        """Stop, and give the recorded files in their order."""
        names = self._video.finish()
        return [Path(self._work.name) / name for name in names]

    @property
    def problem(self) -> str:
        """What is to be said of the video that was recorded, if anything."""
        return self._video.problem

    def close(self) -> None:
        """Stop if still recording, and let the files go."""
        if self._video.started:
            self._video.finish()
        self._work.cleanup()
