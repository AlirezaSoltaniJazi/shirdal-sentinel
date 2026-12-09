"""Text to and from other programs, the same on macOS, Linux and Windows.

Windows hands a program its own code page where the other systems hand it
UTF-8. Left alone, a card written in Persian could not be printed there, and
what ``adb`` says about a phone came back as other letters. Everything that
starts a program or prints for one asks here, so the text is UTF-8 on every
system.
"""

import locale
import os
import sys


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
