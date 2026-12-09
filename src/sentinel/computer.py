"""This computer, as the health check asks it: its programs, its folders and
its system.

The check never looks at the computer itself. It asks here, so a test gives
its own answers and stands in for a Mac, a Linux machine or Windows. What
differs from system to system is said here too: what a program's file is
called, how a path is quoted, and how a variable is set for good.
"""

import os
import platform
import shlex
import shutil
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from sentinel.devices import Run, run_program
from sentinel.engine import appium
from sentinel.i18n import later

# How a line that sets a variable is kept, on a Mac, on Linux and on Windows.
_NEW_TERMINAL = later(
    "Add the line to ~/.zshrc, then start Sentinel from a new terminal."
)
_NEW_TERMINAL_LINUX = later(
    "Add the line to the start file of your shell, such as ~/.bashrc, then "
    "start Sentinel from a new terminal."
)
_NEW_TERMINAL_WINDOWS = later("Run it once, then start Sentinel from a new terminal.")


def _answers(url: str) -> bool:
    return appium.Appium(url).ready()


def _usable(path: Path) -> bool:
    return os.access(path, os.R_OK | os.W_OK)


@dataclass
class Computer:  # pylint: disable=too-many-instance-attributes
    """What the checks ask of this computer. A test gives its own answers."""

    run: Run = run_program
    which: Callable[[str], str | None] = shutil.which
    env: dict[str, str] = field(default_factory=lambda: dict(os.environ))
    home: Path = field(default_factory=Path.home)
    system: str = sys.platform
    python: str = sys.executable
    # The folders programs are installed into; None: the usual ones of the
    # system.
    apps: tuple[Path, ...] | None = None
    answers: Callable[[str], bool] = _answers  # does Appium answer at an address
    machine: str = field(default_factory=platform.machine)  # the processor
    # What the Android emulator runs its devices with on Linux, and whether
    # this user may use it.
    kvm: Path = Path("/dev/kvm")
    usable: Callable[[Path], bool] = _usable
    _said: dict[tuple[str, ...], tuple[int, str]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.apps is not None:
            return
        if self.system == "darwin":
            self.apps = (Path("/Applications"),)
        elif self.windows:
            named = ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")
            self.apps = tuple(
                Path(self.env[name]) for name in named if self.env.get(name)
            )
        else:
            self.apps = (self.home, Path("/opt"), Path("/usr/local"), Path("/snap"))

    @property
    def windows(self) -> bool:
        """True on Windows."""
        return self.system == "win32"

    @property
    def linux(self) -> bool:
        """True on Linux."""
        return self.system.startswith("linux")

    def program(self, name: str) -> str:
        """The file of a program on this system: ``java.exe`` on Windows."""
        return f"{name}.exe" if self.windows else name

    def quoted(self, path: str | Path) -> str:
        """A path as a command line of this system takes it."""
        if self.windows:
            return subprocess.list2cmdline([str(path)])
        return shlex.quote(str(path))

    def set_variable(self, name: str, value: str | Path) -> str:
        """The line that sets a variable of the environment on this system."""
        if self.windows:
            return f'setx {name} "{value}"'
        return f'export {name}="{value}"'

    def new_terminal(self) -> str:
        """What to do with such a line so that Sentinel sees the variable."""
        if self.windows:
            return _NEW_TERMINAL_WINDOWS
        return _NEW_TERMINAL if self.system == "darwin" else _NEW_TERMINAL_LINUX

    def by_system(self, mac: str, linux: str = "", windows: str = "") -> str:
        """The one of these that is for this system."""
        if self.windows:
            return windows
        return mac if self.system == "darwin" else linux

    def ask(self, *command: str, timeout_s: float = 20.0) -> tuple[int, str]:
        """Run a program once: who asks the same again gets the first answer."""
        if command not in self._said:
            self._said[command] = self.run(list(command), timeout_s)
        return self._said[command]

    def short(self, path: str | Path) -> str:
        """A path with the home folder written as ``~``."""
        text, home = str(path), str(self.home)
        if text == home or text.startswith(home + os.sep):
            return "~" + text[len(home) :]
        return text
