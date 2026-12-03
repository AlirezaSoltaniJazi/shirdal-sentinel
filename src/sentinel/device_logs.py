"""The log of a device, as it is written: logcat on Android, the system log on iOS.

A device writes down what it and its apps do. This reads that log live, puts
every line into the same shape whatever the device, and filters it: by app,
by how serious a line is, and by words. The Devices page, the command line
and the runs all read through here.
"""

import json
import plistlib
import re
import shutil
import subprocess
import threading
import time
from collections import deque
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sentinel.devices import PHONE, Device, Run, Tools, run_program
from sentinel.platforms import Platform

# How serious a line is, from chatter to a crash, as logcat names it.
LEVELS: dict[str, str] = {
    "V": "Verbose",
    "D": "Debug",
    "I": "Info",
    "W": "Warning",
    "E": "Error",
    "F": "Fatal",
}
_ORDER = list(LEVELS)
# How many lines one stream remembers. A simulator writes hundreds of lines a
# second, so a page that shows a log needs minutes of them, not seconds.
KEPT_LINES = 30000
RUN_LOG = "device.log"  # the file a run keeps its device's log in
APPLE_PARTS = "com.apple."  # how the system's own parts name their lines on iOS
RECENT_LINES = 200  # how many lines from before it started a stream shows
NO_IPHONE_LOG = (
    "The log of a real iPhone is read with idevicesyslog, which was not found. "
    "Install it with 'brew install libimobiledevice'."
)
_LOGCAT = re.compile(
    r"^(?P<time>\d\d-\d\d \d\d:\d\d:\d\d\.\d+)\s+(?P<pid>\d+)\s+\d+\s+"
    r"(?P<level>[VDIWEFA])\s+(?P<tag>.*?)\s*: (?P<message>.*)$"
)
_SYSLOG = re.compile(
    r"^(?P<time>\w{3}\s+\d+ \d\d:\d\d:\d\d)\S*\s+\S+\s+"
    r"(?P<process>[^\[(]+)(?:\((?P<tag>[^)]*)\))?\[(?P<pid>\d+)\]\s+"
    r"<(?P<level>\w+)>: (?P<message>.*)$"
)
# What Apple calls how serious a line is, in logcat's letters.
_APPLE_LEVELS = {
    "debug": "D",
    "info": "I",
    "default": "I",
    "notice": "I",
    "warning": "W",
    "error": "E",
    "fault": "F",
    "critical": "F",
}


@dataclass(frozen=True)
class LogLine:
    """One line of a device's log, in the same shape on every device."""

    time: str
    level: str  # one of ``LEVELS``
    process: str  # the app or system part that wrote it
    pid: int
    tag: str  # what the writer calls the line: a tag, a subsystem
    message: str
    number: int = 0  # its place in the stream that read it

    def text(self) -> str:
        """The line as a terminal and a file show it."""
        who = self.process or str(self.pid)
        tag = f" {self.tag}:" if self.tag and self.tag != who else ""
        return f"{self.time} {self.level} {who}{tag} {self.message}"


@dataclass(frozen=True)
class Filter:
    """Which lines of a log a person wants to see."""

    app: str = ""  # a package, a bundle id or a process name, or part of one
    level: str = "V"  # this serious, or more
    words: str = ""  # every word must be in the line

    def takes(self, line: LogLine) -> bool:
        """True for a line this filter lets through."""
        if _ORDER.index(line.level) < _ORDER.index(self.level):
            return False
        app = self.app.strip().lower()
        if app and app not in f"{line.process} {line.tag}".lower():
            return False
        said = line.text().lower()
        return all(word in said for word in self.words.lower().split())


def level_of(name: str) -> str:
    """A level by its letter or its name, in any case; Verbose for none."""
    asked = name.strip().lower()
    for letter, word in LEVELS.items():
        if asked in (letter.lower(), word.lower(), word.lower()[:4]):
            return letter
    return "V"


def parse_logcat(text: str, processes: dict[int, str] | None = None) -> LogLine | None:
    """One line of ``adb logcat -v threadtime``; None for a line that is no entry."""
    found = _LOGCAT.match(text.rstrip("\r\n"))
    if found is None:
        return None
    pid = int(found["pid"])
    level = "F" if found["level"] == "A" else found["level"]
    return LogLine(
        time=found["time"],
        level=level,
        process=(processes or {}).get(pid, ""),
        pid=pid,
        tag=found["tag"],
        message=found["message"],
    )


def parse_simulator(text: str) -> LogLine | None:
    """One line of a simulator's log, which it writes as JSON."""
    if not text.lstrip().startswith("{"):
        return None
    try:
        entry = json.loads(text)
    except ValueError:
        return None
    if not isinstance(entry, dict) or "eventMessage" not in entry:
        return None
    path = str(entry.get("processImagePath") or "")
    level = _APPLE_LEVELS.get(str(entry.get("messageType", "")).lower(), "I")
    return LogLine(
        time=str(entry.get("timestamp", ""))[5:23],
        level=level,
        process=path.rpartition("/")[2],
        pid=int(entry.get("processID") or 0),
        tag=str(entry.get("subsystem") or entry.get("category") or ""),
        message=str(entry.get("eventMessage", "")),
    )


def parse_syslog(text: str) -> LogLine | None:
    """One line of a real iPhone's log, as ``idevicesyslog`` prints it."""
    found = _SYSLOG.match(text.rstrip("\r\n"))
    if found is None:
        return None
    return LogLine(
        time=found["time"],
        level=_APPLE_LEVELS.get(found["level"].lower(), "I"),
        process=found["process"].strip(),
        pid=int(found["pid"]),
        tag=found["tag"] or "",
        message=found["message"],
    )


def command_for(device: Device, tools: Tools) -> tuple[list[str], str]:
    """The program that follows a device's log, or why there is none."""
    if device.platform is Platform.ANDROID:
        if tools.adb is None:
            return (
                [],
                "adb was not found: the log of an Android device is read with it.",
            )
        recent = ["-T", str(RECENT_LINES)]
        return [
            tools.adb,
            "-s",
            device.serial,
            "logcat",
            "-v",
            "threadtime",
            *recent,
        ], ""
    if device.kind == PHONE:
        program = shutil.which("idevicesyslog")
        if program is None:
            return [], NO_IPHONE_LOG
        return [program, "-u", device.id], ""
    if tools.xcrun is None:
        return [], "Xcode was not found: the log of a simulator is read with it."
    stream = ["log", "stream", "--style", "ndjson", "--level", "debug"]
    return [tools.xcrun, "simctl", "spawn", device.id, *stream], ""


def processes_of(
    device: Device, tools: Tools, run: Run = run_program
) -> dict[int, str]:
    """The processes of an Android device: each number with its app's name.

    logcat names a line by the number of its process only; this says which
    app that is.
    """
    if device.platform is not Platform.ANDROID or tools.adb is None:
        return {}
    command = [tools.adb, "-s", device.serial, "shell", "ps", "-A", "-o", "PID,NAME"]
    code, output = run(command, 10)
    found: dict[int, str] = {}
    for line in output.splitlines() if code == 0 else []:
        parts = line.split(None, 1)
        if len(parts) == 2 and parts[0].isdigit():
            found[int(parts[0])] = parts[1].strip()
    return found


def apps_of(device: Device, tools: Tools, run: Run = run_program) -> list[str]:
    """The apps a person installed on a device, to choose one to filter by."""
    if device.platform is Platform.ANDROID and tools.adb:
        command = [
            tools.adb,
            "-s",
            device.serial,
            "shell",
            "pm",
            "list",
            "packages",
            "-3",
        ]
        code, output = run(command, 15)
        names = [line.partition(":")[2].strip() for line in output.splitlines()]
        return sorted(name for name in names if name) if code == 0 else []
    if device.platform is Platform.IOS and device.kind != PHONE and tools.xcrun:
        code, output = run([tools.xcrun, "simctl", "listapps", device.id], 20)
        found = re.findall(r'CFBundleExecutable = "?([^";\n]+)"?;', output)
        system = re.findall(r"ApplicationType = (\w+);", output)
        own = [name for name, kind in zip(found, system) if kind == "User"]
        return sorted(set(own)) if code == 0 else []
    return []


def names_of(
    device: Device, tools: Tools, app: str, run: Run = run_program
) -> list[str]:
    """What the lines of an app's own are named by in a device's log.

    On Android a line carries the app's package. On iOS it carries the name
    of the app's program, which is not its bundle id: for an app on a
    simulator that name is read from the app itself, and for one on a real
    iPhone the last word of the bundle id is tried, which is the usual name.
    """
    names = [app.strip()]
    if device.platform is not Platform.IOS or not names[0]:
        return [name for name in names if name]
    names.append(names[0].rpartition(".")[2])
    if device.kind != PHONE and tools.xcrun:
        command = [
            tools.xcrun,
            "simctl",
            "get_app_container",
            device.id,
            names[0],
            "app",
        ]
        _, output = run(command, 20)
        try:
            with (Path(output.strip()) / "Info.plist").open("rb") as about:
                names.append(str(plistlib.load(about).get("CFBundleExecutable") or ""))
        except OSError, ValueError, plistlib.InvalidFileException:
            pass
    return list(dict.fromkeys(name for name in names if name))


def every_line(line: LogLine) -> bool:
    """Yes to every line: what a stream remembers unless it is told otherwise."""
    del line
    return True


class LogStream:
    """Follows the log of one device and remembers its last lines.

    The log is read by a thread of its own, so the page that shows it and the
    run that keeps it only ever ask for the lines they have not seen.
    """

    def __init__(
        self,
        device: Device,
        tools: Tools,
        keep: int = KEPT_LINES,
        opener: Callable[..., Any] = subprocess.Popen,
        run: Run = run_program,
    ) -> None:
        self.device = device
        self.problem = ""
        # Only the lines this says yes to are remembered. A run sets it, to
        # take an app's own lines out of everything a device writes.
        self.only: Callable[[LogLine], bool] = every_line
        self._tools = tools
        self._opener = opener
        self._run = run
        self._lines: deque[LogLine] = deque(maxlen=keep)
        self._lock = threading.Lock()
        self._count = 0
        self._process: Any = None
        self._names: dict[int, str] = {}
        self._asked_names = 0.0

    @property
    def running(self) -> bool:
        """True while the log is being followed."""
        return self._process is not None and self._process.poll() is None

    def start(self) -> str:
        """Begin to follow the log; returns why it could not, or nothing."""
        command, self.problem = command_for(self.device, self._tools)
        if self.problem:
            return self.problem
        try:
            # A fixed program with a fixed list of arguments, and no shell.
            self._process = self._opener(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                stdin=subprocess.DEVNULL,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
            )
        except OSError as error:
            self.problem = f"The log could not be read: {error}"
            return self.problem
        threading.Thread(target=self._read, daemon=True).start()
        return ""

    def _name(self, pid: int) -> str:
        """The app a process number of an Android device belongs to."""
        known = self._names.get(pid)
        if known is None and time.monotonic() - self._asked_names > 1.5:
            # A number nobody has seen is an app that has just started.
            self._asked_names = time.monotonic()
            self._names = processes_of(self.device, self._tools, self._run)
            known = self._names.get(pid)
        return known or ""

    def _parse(self, text: str) -> LogLine | None:
        if self.device.platform is Platform.ANDROID:
            line = parse_logcat(text)
            if line is None:
                return None
            return LogLine(
                line.time,
                line.level,
                self._name(line.pid),
                line.pid,
                line.tag,
                line.message,
            )
        if self.device.kind == PHONE:
            return parse_syslog(text)
        return parse_simulator(text)

    def _read(self) -> None:
        process = self._process
        for text in process.stdout:
            self.add(self._parse(text))
        process.wait()

    def add(self, line: LogLine | None) -> None:
        """Take in one line that was read."""
        if line is None or not self.only(line):
            return
        with self._lock:
            self._count += 1
            numbered = LogLine(
                line.time,
                line.level,
                line.process,
                line.pid,
                line.tag,
                line.message,
                self._count,
            )
            self._lines.append(numbered)

    def lines_after(self, number: int = 0) -> list[LogLine]:
        """The lines that were read after the one with this number."""
        with self._lock:
            return [line for line in self._lines if line.number > number]

    def stop(self) -> None:
        """Stop following the log. What was read stays."""
        process, self._process = self._process, None
        if process is None or process.poll() is not None:
            return
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()


def follow(
    stream: LogStream,
    wanted: Filter,
    write: Callable[[str], Any],
    seconds: float = 0,
    pause: Callable[[float], None] = time.sleep,
) -> list[LogLine]:
    """Hand every wanted line of a stream to ``write`` as it comes.

    It ends when the log does, after ``seconds`` when given, or when a person
    presses Ctrl-C. Returns the lines that were written.
    """
    seen, kept = 0, []
    deadline = time.monotonic() + seconds if seconds > 0 else None
    try:
        while True:
            for line in stream.lines_after(seen):
                seen = line.number
                if wanted.takes(line):
                    write(line.text() + "\n")
                    kept.append(line)
            if not stream.running or (deadline and time.monotonic() >= deadline):
                break
            pause(0.25)
    except KeyboardInterrupt:
        pass
    finally:
        stream.stop()
    return kept


def save(
    lines: Iterable[LogLine], path: Path, clean: Callable[[str], str] | None = None
) -> int:
    """Write lines to a file, one each; returns how many were written.

    ``clean`` changes a line before it is written, for a run that must keep
    the values of its secrets out of the file.
    """
    written = [line.text() for line in lines]
    if clean is not None:
        written = [clean(text) for text in written]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(written) + ("\n" if written else ""), encoding="utf-8")
    return len(written)


@dataclass
class RunLog:
    """The log of a device for the time one card runs on it."""

    stream: LogStream
    app: str = ""
    started: bool = field(default=False)
    # What the app's lines are named by in the log; the app's id when empty.
    names: list[str] = field(default_factory=list)

    def begin(self) -> None:
        """Start to follow the log; a device whose log cannot be read is left.

        Only the app's own lines are taken in, and the errors that name it:
        when an app dies, the system says so in a line of its own.
        """
        own = [Filter(app=name) for name in self.names or [self.app]]
        app = self.app

        def wanted(line: LogLine) -> bool:
            serious = line.level in ("W", "E", "F")
            if any(one.takes(line) for one in own):
                # Inside an iOS app, Apple's own parts write thousands of
                # lines a minute. What the app wrote itself is kept, and of
                # the rest only what went wrong.
                return serious or not line.tag.startswith(APPLE_PARTS)
            return bool(app) and serious and app in line.message

        self.stream.only = wanted
        self.started = not self.stream.start()

    def finish(self, path: Path, clean: Callable[[str], str] | None = None) -> int:
        """Stop, and write what was taken in; returns how many lines."""
        if not self.started:
            return 0
        time.sleep(0.5)  # the last lines the app wrote are still on their way
        self.stream.stop()
        kept = self.stream.lines_after(0)
        return save(kept, path, clean) if kept else 0
