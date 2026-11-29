"""What this installation is made of: the versions of Sentinel and what it runs on."""

import json
import platform
import plistlib
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path

PACKAGE = "shirdal-sentinel"
# The libraries a run depends on most, in the order they are shown: the name
# on the package index, and what it does here.
LIBRARIES: dict[str, str] = {
    "playwright": "Drives the browsers",
    "pytest": "Runs the cards",
    "nicegui": "This web app",
    "axe-playwright-python": "Carries axe-core, the accessibility scanner",
    "pydantic": "Reads and checks card files",
    "faker": "Makes up test data",
}
_BUNDLED = ("chromium", "firefox", "webkit")
_INDEX = "https://pypi.org/pypi/{name}/json"
_MAC_APPS = {
    "Google Chrome": "/Applications/Google Chrome.app",
    "Microsoft Edge": "/Applications/Microsoft Edge.app",
}


@dataclass(frozen=True)
class Part:
    """One thing with a version: a library, a browser, a program."""

    name: str
    version: str
    note: str = ""


def sentinel_version() -> str:
    """The version of Sentinel that is installed, as set in pyproject.toml."""
    try:
        return metadata.version(PACKAGE)
    except metadata.PackageNotFoundError:
        return "0+unknown"


def _installed(name: str) -> str:
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return ""


def libraries() -> list[Part]:
    """The libraries Sentinel is built on, with the version that is installed."""
    return [
        Part(name, _installed(name) or "not installed", note)
        for name, note in LIBRARIES.items()
    ]


def axe_version() -> str:
    """The version of axe-core that the accessibility scans run."""
    try:
        import axe_playwright_python

        script = Path(axe_playwright_python.__file__).parent / "axe.min.js"
        found = re.search(r"axe v([\d.]+)", script.read_text(encoding="utf-8")[:400])
    except ImportError, OSError:
        return ""
    return found.group(1) if found else ""


def bundled_browsers() -> list[Part]:
    """The browsers that come with Playwright: one fixed version each."""
    try:
        import playwright

        listing = (
            Path(playwright.__file__).parent / "driver" / "package" / "browsers.json"
        )
        known = json.loads(listing.read_text(encoding="utf-8")).get("browsers", [])
    except ImportError, OSError, ValueError:
        return []
    names = {"chromium": "Chromium", "firefox": "Firefox", "webkit": "WebKit (Safari)"}
    return [
        Part(
            names[item["name"]],
            str(item.get("browserVersion") or ""),
            "Comes with Playwright",
        )
        for item in known
        if item.get("name") in _BUNDLED
    ]


def installed_browsers() -> list[Part]:
    """Chrome and Edge as installed on this computer, where that can be read."""
    found = []
    if sys.platform != "darwin":
        return found
    for name, folder in _MAC_APPS.items():
        try:
            with (Path(folder) / "Contents" / "Info.plist").open("rb") as handle:
                version = plistlib.load(handle).get("CFBundleShortVersionString", "")
        except OSError, ValueError:
            continue
        found.append(Part(name, str(version), "Installed on this computer"))
    return found


def claude_version() -> str:
    """The version of the Claude command that compiles steps; empty if it is missing."""
    program = shutil.which("claude")
    if program is None:
        return ""
    try:
        done = subprocess.run(  # nosec B603: a fixed program with a fixed argument
            [program, "--version"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except OSError, subprocess.SubprocessError:
        return ""
    found = re.search(r"\d+(?:\.\d+)+", done.stdout)
    return found.group(0) if found else done.stdout.strip()[:40]


def environment() -> list[Part]:
    """Python, the operating system and the Claude command."""
    claude = claude_version()
    return [
        Part("Python", platform.python_version()),
        Part(
            "Operating system",
            f"{platform.system()} {platform.release()}",
            platform.machine(),
        ),
        Part(
            "Claude command",
            claude or "not found",
            "Compiles new steps" if claude else "Needed only to compile steps with AI",
        ),
        Part("axe-core", axe_version() or "unknown", "The accessibility rules"),
    ]


def _numbers(version: str) -> tuple[int, ...]:
    """The numbers of a version, for telling which of two is newer."""
    return tuple(int(part) for part in re.findall(r"\d+", version.split("+")[0])[:4])


def is_newer(latest: str, installed: str) -> bool:
    """True when ``latest`` is a later release than ``installed``."""
    if not latest or not installed:
        return False
    if re.search(r"(a|b|rc|dev)\d*$", latest):
        return False  # a preview, not a release
    return _numbers(latest) > _numbers(installed)


def latest_version(name: str, timeout: float = 8.0) -> str:
    """The newest release of a library on the Python package index; empty if unknown.

    Only the library's name is sent. Nothing about this project goes out.
    """
    request = urllib.request.Request(  # the address is fixed, only the name varies
        _INDEX.format(name=name), headers={"Accept": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as reply:  # nosec B310
            return str(json.load(reply)["info"]["version"])
    except urllib.error.URLError, OSError, ValueError, KeyError:
        return ""


def upgrade_command(name: str) -> str:
    """What to run to take the newest release of a library, or of Sentinel."""
    command = f"uv lock --upgrade-package {name} && uv sync"
    if name == "playwright":
        # A new Playwright comes with new browser builds, which are downloaded apart.
        command += " && uv run playwright install"
    return command


def changelog_path() -> Path | None:
    """The changelog: the one an installed copy carries, or a checkout's own."""
    here = Path(__file__).resolve()
    for path in (here.parent / "CHANGELOG.md", here.parents[2] / "CHANGELOG.md"):
        if path.is_file():
            return path
    return None


UNRELEASED = "Unreleased"


def releases(text: str) -> list[tuple[str, str, str]]:
    """The sections of a changelog, newest first: version, date and notes.

    The changelog follows "Keep a Changelog": what is not released yet stands
    under ``## [Unreleased]`` (its version here is ``UNRELEASED``), and every
    release under ``## [1.2.0] - 2026-12-01``.
    """
    heading = r"^## \[(Unreleased|\d+\.\d+\.\d+)\](?: - (\d{4}-\d{2}-\d{2}))?[ \t]*$"
    parts = re.split(heading, text, flags=re.M)
    found = []
    for index in range(1, len(parts) - 2, 3):
        found.append((parts[index], parts[index + 1] or "", parts[index + 2].strip()))
    return found
