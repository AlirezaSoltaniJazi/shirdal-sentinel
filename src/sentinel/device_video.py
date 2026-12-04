"""A video of a device's screen while a card runs on it.

It is recorded with what the systems bring themselves: the screen recorder of
an Android device, reached through ``adb``, and Xcode's for a simulator. No
program is installed for it.

Android's recorder ends a file by itself after three minutes, so the video of
a longer run comes in parts: ``device.mp4``, ``device-2.mp4`` and so on.
"""

import os
import signal
import subprocess
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sentinel.devices import PHONE, Device, Run, Tools, run_program
from sentinel.platforms import Platform

VIDEO_NAME = "device.mp4"
PART_S = 170  # a part ends just before Android's own three minutes do
NO_ADB = "adb was not found, so the screen of the device is not recorded."
NO_XCODE = "Xcode's tools were not found, so the simulator is not recorded."
REAL_IPHONE = "The screen of a real iPhone is not recorded yet."
REFUSED = "The device's screen recorder did not start."
_ON_DEVICE = "/data/local/tmp"  # where a part is kept until the run is over
_STARTS_IN_S = 1.5  # a recorder that is gone by then never started
_ENDS_IN_S = 20.0  # how long a recorder gets to finish its file


def part_name(number: int) -> str:
    """The file of a part: ``device.mp4``, then ``device-2.mp4``."""
    return VIDEO_NAME if number <= 1 else f"device-{number}.mp4"


def _end(process: Any, interrupt: Callable[[], None]) -> None:
    """Have a recorder finish its file: it is asked first, and stopped after
    a while when it does not."""
    if process.poll() is not None:
        return
    interrupt()
    try:
        process.wait(timeout=_ENDS_IN_S)
    except subprocess.TimeoutExpired:
        process.kill()


@dataclass
class ScreenVideo:  # pylint: disable=too-many-instance-attributes
    """The recording of one device for the time one card runs on it."""

    device: Device
    tools: Tools
    folder: Path  # where the run keeps what it found
    run: Run = run_program
    opener: Callable[..., Any] = subprocess.Popen
    pause: Callable[[float], None] = time.sleep
    started: bool = False
    _process: Any = None
    _filming: threading.Thread | None = None
    _over: threading.Event = field(default_factory=threading.Event)
    _parts: list[str] = field(default_factory=list)  # the files on the device

    def _start(self, command: list[str]) -> Any:
        # A fixed program with a fixed list of arguments, and no shell.
        return self.opener(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def begin(self) -> str:
        """Start to record. Returns why it could not, or nothing."""
        if self.device.platform is Platform.IOS:
            problem = self._begin_simulator()
        else:
            problem = self._begin_android()
        self.started = not problem
        return problem

    def finish(self) -> list[str]:
        """Stop, and keep the video with the run. Returns the names of its
        files: none when nothing was recorded."""
        if not self.started:
            return []
        self.started = False
        if self.device.platform is Platform.IOS:
            return self._finish_simulator()
        return self._finish_android()

    # ── a simulator: Xcode records straight into the run's folder ─────────

    def _begin_simulator(self) -> str:
        if self.device.kind == PHONE:
            return REAL_IPHONE
        if self.tools.xcrun is None:
            return NO_XCODE
        self.folder.mkdir(parents=True, exist_ok=True)
        target = str(self.folder / VIDEO_NAME)
        command = [self.tools.xcrun, "simctl", "io", self.device.serial]
        command += ["recordVideo", "--codec", "h264", "--force", target]
        try:
            self._process = self._start(command)
        except OSError as error:
            return f"{REFUSED} ({error})"
        self.pause(_STARTS_IN_S)
        return REFUSED if self._process.poll() is not None else ""

    def _finish_simulator(self) -> list[str]:
        process = self._process
        # Asked with Ctrl-C, Xcode's recorder writes the end of the file.
        _end(process, lambda: os.kill(process.pid, signal.SIGINT))
        written = self.folder / VIDEO_NAME
        return [VIDEO_NAME] if written.is_file() and written.stat().st_size else []

    # ── Android: recorded on the device in parts, fetched afterwards ──────

    def _adb(self, *arguments: str, timeout_s: float = 20.0) -> tuple[int, str]:
        adb = self.tools.adb or "adb"
        return self.run([adb, "-s", self.device.serial, *arguments], timeout_s)

    def _begin_android(self) -> str:
        if self.tools.adb is None:
            return NO_ADB
        self._over.clear()
        self._filming = threading.Thread(target=self._film, daemon=True)
        self._filming.start()
        self.pause(_STARTS_IN_S)
        if not self._filming.is_alive():
            self._parts.clear()
            return REFUSED
        return ""

    def _film(self) -> None:
        """Record part after part until the run is over."""
        tag = f"sentinel-{os.getpid()}-{int(time.time())}"
        while not self._over.is_set():
            remote = f"{_ON_DEVICE}/{tag}-{len(self._parts) + 1}.mp4"
            began = time.monotonic()
            try:
                process = self._start(
                    [
                        self.tools.adb or "adb",
                        "-s",
                        self.device.serial,
                        "shell",
                        "screenrecord",
                        "--time-limit",
                        str(PART_S),
                        remote,
                    ]
                )
            except OSError:
                return
            self._parts.append(remote)
            while process.poll() is None and not self._over.wait(0.2):
                pass
            if process.poll() is None:
                # Asked with Ctrl-C, the recorder writes the end of its file.
                _end(process, lambda: self._adb("shell", "pkill", "-2", "screenrecord"))
            elif time.monotonic() - began < _STARTS_IN_S:
                return  # it ended at once: this device does not record

    def _finish_android(self) -> list[str]:
        self._over.set()
        if self._filming is not None:
            self._filming.join(timeout=_ENDS_IN_S + 10)
        self.folder.mkdir(parents=True, exist_ok=True)
        kept: list[str] = []
        for remote in self._parts:
            name = part_name(len(kept) + 1)
            local = self.folder / name
            self._adb("pull", remote, str(local), timeout_s=180)
            self._adb("shell", "rm", "-f", remote)
            if local.is_file() and local.stat().st_size:
                kept.append(name)
            else:
                local.unlink(missing_ok=True)
        self._parts.clear()
        return kept
