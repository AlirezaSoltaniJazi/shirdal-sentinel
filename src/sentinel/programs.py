"""Other programs, the same on macOS, Linux and Windows: their text, and
how they are started and stopped.

Windows hands a program its own code page where the other systems hand it
UTF-8. Left alone, a card written in Persian could not be printed there, and
what ``adb`` says about a phone came back as other letters. Everything that
starts a program or prints for one asks here, so the text is UTF-8 on every
system.

Windows also has no signals and no sessions. A program that must be stopped
with all it started, or that must go on when this one ends, is started and
stopped here in the way of the system at hand.
"""

import locale
import os
import signal
import subprocess
import sys
from typing import Any

# What Windows calls starting a program as the head of a group of its own,
# and with no tie to the terminal of the one that started it.
_NEW_GROUP = 0x00000200
_DETACHED = 0x00000008


def decoded(raw: bytes | None) -> str:
    """What a program wrote, as text, with the line ends of this program.

    UTF-8, which the tools of a phone and most others write. A program that
    wrote in the system's own encoding in its place, as some do on Windows,
    is read in that, and what fits neither is shown as a mark, not refused.
    """
    try:
        text = (raw or b"").decode("utf-8")
    except UnicodeDecodeError:
        text = (raw or b"").decode(locale.getencoding(), errors="replace")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def python_environment(**more: str) -> dict[str, str]:
    """The environment of a Python started from here: this one, with its
    text read and written as UTF-8 on every system."""
    return {**os.environ, "PYTHONUTF8": "1", **more}


def utf8_output() -> None:
    """Have this program print UTF-8 where the system would not.

    A terminal takes any letter. Output that goes to a file or to another
    program is written in the system's code page on Windows, where a mark
    such as a tick is no letter at all, and printing it ended the command.
    One who named an encoding for Python is left with it.
    """
    if os.environ.get("PYTHONIOENCODING"):
        return
    for stream in (sys.stdout, sys.stderr):
        encoding = (getattr(stream, "encoding", None) or "").lower()
        change = getattr(stream, "reconfigure", None)
        if change is not None and encoding.replace("-", "").replace("_", "") != "utf8":
            change(encoding="utf-8", errors="backslashreplace")


def _on_windows(windows: bool | None) -> bool:
    return os.name == "nt" if windows is None else windows


def with_its_own(windows: bool | None = None) -> dict[str, Any]:
    """How a program is started so that ``stop_all`` ends it together with
    everything it starts: what to hand to ``Popen`` beside the command."""
    if _on_windows(windows):
        return {"creationflags": _NEW_GROUP}
    return {"start_new_session": True}


def left_running(windows: bool | None = None) -> dict[str, Any]:
    """How a program is started that goes on when this one ends, such as an
    emulator: closing the terminal, or Ctrl-C in it, does not reach it."""
    if _on_windows(windows):
        return {"creationflags": _NEW_GROUP | _DETACHED}
    return {"start_new_session": True}


def _taskkill() -> str:
    root = os.environ.get("SystemRoot") or r"C:\Windows"
    return os.path.join(root, "System32", "taskkill.exe")


def stop_all(pid: int, windows: bool | None = None) -> None:
    """End a program and everything it started; one that is gone is left.

    Elsewhere the program was started with ``with_its_own`` and its whole
    group is asked to end. Windows has no such group to ask: its own tool
    ends the program and what came from it, at once.
    """
    if _on_windows(windows):
        try:
            # A fixed program of the system with a fixed list of arguments.
            subprocess.run(  # nosec B603
                [_taskkill(), "/PID", str(pid), "/T", "/F"],
                capture_output=True,
                timeout=30,
                check=False,
            )
        except OSError, subprocess.SubprocessError:
            pass
        return
    try:
        os.killpg(pid, signal.SIGTERM)
    except ProcessLookupError, PermissionError:
        # Gone; or gone long enough for its number to be another's by now.
        pass
