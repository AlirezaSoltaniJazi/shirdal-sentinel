"""Talks to an Appium server, which drives a phone, a tablet or an emulator.

Appium speaks the W3C WebDriver protocol: JSON over HTTP. Only the handful of
commands Sentinel needs are spoken here, so no client library is involved.
The server is started for a run when none is answering, and stopped after it.
"""

import base64
import functools
import json
import os
import shutil
import subprocess
import tempfile
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from sentinel.programs import stop_all

DEFAULT_URL = "http://127.0.0.1:4723"
# Warm, Appium answers in seconds. Its first start on a fresh machine, such as
# a CI runner, loads Node and the driver, and can take a minute or more.
START_WAIT_S = 120.0
_ELEMENT = "element-6066-11e4-a52e-4f735466cecf"  # the key of an element's id
_LOCAL = ("127.0.0.1", "localhost", "::1")
NOT_INSTALLED = (
    "Appium is not installed, or not on the PATH. Install it with "
    "'npm install -g appium', then 'appium driver install uiautomator2'."
)
# How long Appium records a screen at most: half an hour, as long as the
# Android driver allows.
RECORDING_S = 1800
# Writing out a long recording takes a while.
_RECORDING_WAIT_S = 600.0


class AppiumError(Exception):
    """A command the device or the server refused, with its reason."""


def _first_line(text: str) -> str:
    lines = [line.strip() for line in str(text).splitlines() if line.strip()]
    return lines[0] if lines else "no reason given"


class Appium:
    """One Appium server, reached over HTTP."""

    def __init__(self, url: str = DEFAULT_URL, timeout_s: float = 120.0) -> None:
        self.url = url.rstrip("/")
        self._timeout_s = timeout_s

    def call(
        self, method: str, path: str, body: Any = None, timeout_s: float = 0
    ) -> Any:
        """Send one command and return the ``value`` of its answer.

        Raises:
            AppiumError: When the server cannot be reached or refuses the command.
        """
        if urlsplit(self.url).scheme not in ("http", "https"):
            raise AppiumError("the address of Appium must start with http://")
        data = None if body is None else json.dumps(body).encode("utf-8")
        headers = {"Content-Type": "application/json; charset=utf-8"}
        asked = Request(self.url + path, data=data, headers=headers, method=method)
        try:
            # The scheme was checked above: http and https only.
            with urlopen(asked, timeout=timeout_s or self._timeout_s) as reply:
                answer = json.loads(reply.read() or b"{}")
        except HTTPError as error:
            raise AppiumError(_refusal(error)) from error
        except (URLError, OSError, ValueError) as error:
            reason = getattr(error, "reason", None) or error
            raise AppiumError(f"Appium did not answer: {reason}") from error
        return answer.get("value") if isinstance(answer, dict) else None

    def ready(self) -> bool:
        """True when the server answers and takes sessions."""
        try:
            status = self.call("GET", "/status", timeout_s=3)
        except AppiumError:
            return False
        return not isinstance(status, dict) or bool(status.get("ready", True))


def _refusal(error: HTTPError) -> str:
    """Why the server refused a command, from the answer it sent with the error."""
    try:
        value = json.loads(error.read() or b"{}").get("value") or {}
    except ValueError:
        value = {}
    message = value.get("message") if isinstance(value, dict) else ""
    return _first_line(message or f"Appium answered {error.code}")


_ON_WINDOWS = os.name == "nt"


def on_this_computer(url: str) -> bool:
    """True for an address of this computer, where a run can start Appium itself."""
    return urlsplit(url).hostname in _LOCAL


@functools.cache
def _lent_ffmpeg() -> "tempfile.TemporaryDirectory[str] | None":
    """A folder that holds the FFmpeg Sentinel comes with, under the name
    Appium looks for; None when it cannot be made. Kept once made, and
    removed when Sentinel stops."""
    # Imported here: finding the program looks at the disk.
    from sentinel.captures import ffmpeg  # pylint: disable=import-outside-toplevel

    # Kept open on purpose: the cache holds it until Sentinel stops.
    # pylint: disable-next=consider-using-with
    folder = tempfile.TemporaryDirectory(prefix="sentinel-ffmpeg-")
    name = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
    try:
        os.symlink(ffmpeg(), os.path.join(folder.name, name))
    except OSError, RuntimeError:
        folder.cleanup()
        return None
    return folder


def server_environment() -> dict[str, str]:
    """What an Appium started here runs with: this program's environment,
    with FFmpeg on the PATH when there is none, so that Appium can record the
    screen of an iPhone."""
    environment = dict(os.environ)
    lent = _lent_ffmpeg() if shutil.which("ffmpeg") is None else None
    if lent is not None:
        path = environment.get("PATH", "")
        environment["PATH"] = os.pathsep.join(filter(None, [lent.name, path]))
    return environment


def start_server(url: str = DEFAULT_URL) -> tuple[subprocess.Popen[bytes] | None, str]:
    """Start Appium at a local address and wait until it answers.

    Returns the running program, or None and why it was not started.
    """
    parts = urlsplit(url)
    if not on_this_computer(url):
        return None, f"nothing answers at {url}, and it is not on this computer"
    program = shutil.which("appium")
    if program is None:
        return None, NOT_INSTALLED
    command = [program, "--address", "127.0.0.1", "--port", str(parts.port or 4723)]
    try:
        # A fixed program with a fixed list of arguments, and no shell.
        running = subprocess.Popen(  # pylint: disable=consider-using-with
            [*command, "--log-level", "error"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=server_environment(),
        )
    except OSError as error:
        return None, f"Appium could not be started: {error}"
    server = Appium(url)
    deadline = time.monotonic() + START_WAIT_S
    while time.monotonic() < deadline:
        if running.poll() is not None:
            return None, "Appium stopped as soon as it was started"
        if server.ready():
            return running, ""
        time.sleep(0.4)
    stop_server(running)
    return None, f"Appium did not answer at {url} within {START_WAIT_S:g} s"


def stop_server(running: subprocess.Popen[bytes] | None) -> None:
    """Stop a server this run started."""
    if running is None or running.poll() is not None:
        return
    if _ON_WINDOWS:
        # Appium is a script there, and what was started is the shell that
        # reads it: ended alone, it leaves the server running at its port.
        stop_all(running.pid)
    else:
        running.terminate()
    try:
        running.wait(timeout=10)
    except subprocess.TimeoutExpired:
        running.kill()


def _touch(*steps: dict[str, Any]) -> dict[str, Any]:
    """One finger doing a row of things, as the protocol wants it written."""
    finger = {
        "type": "pointer",
        "id": "finger",
        "parameters": {"pointerType": "touch"},
        "actions": list(steps),
    }
    return {"actions": [finger]}


def _move(x: int, y: int, duration_ms: int = 0) -> dict[str, Any]:
    return {"type": "pointerMove", "duration": duration_ms, "x": int(x), "y": int(y)}


_DOWN = {"type": "pointerDown", "button": 0}
_UP = {"type": "pointerUp", "button": 0}


class DeviceSession:
    """One session on a device: what is on its screen, and a finger to touch it."""

    def __init__(
        self, server: Appium, session_id: str, capabilities: dict[str, Any]
    ) -> None:
        self._server = server
        self._path = f"/session/{session_id}"
        self.capabilities = capabilities

    @classmethod
    def open(cls, server: Appium, capabilities: dict[str, Any]) -> "DeviceSession":
        """Ask the server for a session with these capabilities.

        Raises:
            AppiumError: When no device takes it.
        """
        asked = {"capabilities": {"alwaysMatch": capabilities, "firstMatch": [{}]}}
        # The first session on an iOS simulator builds a helper app first.
        answer = server.call("POST", "/session", asked, timeout_s=600)
        if not isinstance(answer, dict) or not answer.get("sessionId"):
            raise AppiumError("Appium opened no session")
        return cls(server, str(answer["sessionId"]), answer.get("capabilities") or {})

    def _call(
        self, method: str, path: str, body: Any = None, timeout_s: float = 0
    ) -> Any:
        return self._server.call(method, self._path + path, body, timeout_s)

    def source(self) -> str:
        """Everything on the screen, as the XML the device describes it with."""
        return str(self._call("GET", "/source") or "")

    def screenshot(self) -> bytes:
        """A picture of the screen, as PNG."""
        return base64.b64decode(self._call("GET", "/screenshot") or "")

    def start_recording(self, seconds: int = RECORDING_S) -> None:
        """Have the device record its screen, for ``seconds`` at most.

        An iPhone's recording is H.264, which keeps it small; the program
        that writes it, FFmpeg, must be on the PATH of Appium.
        """
        options = {"timeLimit": str(seconds), "forceRestart": True}
        options["videoType"] = "libx264"  # an Android device does not use it
        self._call("POST", "/appium/start_recording_screen", {"options": options})

    def stop_recording(self) -> bytes:
        """Stop recording the screen. The video, as MP4; nothing when none was
        recorded."""
        value = self._call(
            "POST",
            "/appium/stop_recording_screen",
            {"options": {}},
            timeout_s=_RECORDING_WAIT_S,
        )
        return base64.b64decode(value or "")

    def mobile(self, command: str, **arguments: Any) -> Any:
        """Run one of Appium's own commands, such as ``activateApp``."""
        body = {"script": f"mobile: {command}", "args": [arguments]}
        return self._call("POST", "/execute/sync", body)

    def tap(self, x: int, y: int, hold_ms: int = 60) -> None:
        """Touch a point of the screen; ``hold_ms`` makes it a long press."""
        pause = {"type": "pause", "duration": hold_ms}
        self._call("POST", "/actions", _touch(_move(x, y), _DOWN, pause, _UP))

    def swipe(
        self, start: tuple[int, int], end: tuple[int, int], duration_ms: int = 450
    ) -> None:
        """Drag a finger from one point to another."""
        steps = (_move(*start), _DOWN, _move(*end, duration_ms=duration_ms), _UP)
        self._call("POST", "/actions", _touch(*steps))

    def settings(self, **values: Any) -> None:
        """Change how the device's driver works for the rest of the session."""
        self._call("POST", "/appium/settings", {"settings": values})

    def find(self, using: str, value: str) -> list[str]:
        """The ids of the views a search of the device's own finds, in the
        order it gives them. ``using`` names the kind of search: ``xpath``."""
        found = self._call("POST", "/elements", {"using": using, "value": value})
        return [
            str(item.get(_ELEMENT) or next(iter(item.values())))
            for item in (found if isinstance(found, list) else [])
            if isinstance(item, dict) and item
        ]

    def attribute(self, element: str, name: str) -> str:
        """What a view says of itself under a name, such as its ``value``."""
        said = self._call("GET", f"/element/{element}/attribute/{name}")
        return "" if said is None else str(said)

    def active(self) -> str:
        """The id of the field that has the keyboard."""
        found = self._call("GET", "/element/active")
        if not isinstance(found, dict) or not found:
            raise AppiumError("no field has the keyboard")
        return str(found.get(_ELEMENT) or next(iter(found.values())))

    def write(self, element: str, text: str, clear: bool = False) -> None:
        """Give a view a text, emptying it first if asked. A field has it
        typed; a wheel is turned to the row that reads so."""
        if clear:
            self._call("POST", f"/element/{element}/clear", {})
        if text:
            self._call("POST", f"/element/{element}/value", {"text": text})

    def type_text(self, text: str, clear: bool = False) -> None:
        """Type into the field that has the keyboard, emptying it first if asked."""
        self.write(self.active(), text, clear)

    def press_key(self, code: int) -> None:
        """Press a key of the device by its Android key code."""
        self._call("POST", "/appium/device/press_keycode", {"keycode": code})

    def close(self) -> None:
        """End the session; a session that is already gone is no problem."""
        try:
            self._call("DELETE", "")
        except AppiumError:
            pass
