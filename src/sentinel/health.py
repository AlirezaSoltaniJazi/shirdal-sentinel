"""The health check: is everything in place that each platform needs?

A web card needs a browser. An Android card needs the Android SDK, a device,
Java, and Appium with its Android driver. An iOS card needs Xcode, a
simulator, and Appium with its iOS driver. Every item says whether it is in
place, which version it is, and how to put it right.

Nothing is installed or changed here: the check only reads. How to put a
thing right is written for a Mac, the first system the check knows; on
another system the same things are looked for.
"""

import json
import os
import plistlib
import re
import shlex
import shutil
import sys
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Any

from sentinel import devices
from sentinel.config import BROWSERS, BrowserInfo, Settings
from sentinel.devices import Device, Run, Tools, run_program
from sentinel.engine import appium
from sentinel.network import PROGRAM as PROXY_PROGRAM
from sentinel.platforms import PLATFORMS, Platform

READY, ATTENTION, MISSING = "ready", "attention", "missing"
# A platform nobody set up on this computer: its base is not there at all.
OFF = "off"
WEB, ANDROID, IOS, EXTRAS = "web", "android", "ios", "extras"
SECTIONS = (WEB, ANDROID, IOS, EXTRAS)
TITLES = {
    WEB: PLATFORMS[Platform.WEB].label,
    ANDROID: PLATFORMS[Platform.ANDROID].label,
    IOS: PLATFORMS[Platform.IOS].label,
    EXTRAS: "Extras",
}
OTHER_SYSTEM = (
    "The health check knows macOS first. On this system it looks for the same "
    "things, and what it says about installing them may not fit."
)
_NEW_TERMINAL = "Add the line to ~/.zshrc, then start Sentinel from a new terminal."
_SDK_TOOLS = (
    "In Android Studio: Settings, Languages & Frameworks, Android SDK, SDK "
    "Tools. Tick {what}."
)
_MOBILE_SETTINGS = "Settings › Phones, tablets and emulators"
_NOT_FOUND = "Not installed, or not on the PATH"
_BRANDED = {
    "chrome": ("google-chrome", "google-chrome-stable"),
    "msedge": ("microsoft-edge", "microsoft-edge-stable"),
}
_BUILD = re.compile(r"^(?P<title>\S.*?) \(playwright (?P<name>[\w-]+) v\d+\)\s*$")
_PLACE = re.compile(r"^\s+Install location:\s+(?P<path>.+?)\s*$")
_NUMBER = re.compile(r"\d+(?:\.\d+)+")


@dataclass(frozen=True)
class Item:  # pylint: disable=too-many-instance-attributes
    """One thing a platform needs, and whether it is in place."""

    name: str
    state: str = READY
    version: str = ""
    found: str = ""  # where it is, or what is wrong with it
    about: str = ""  # what it is for
    fix: str = ""  # how to put it right, in words
    command: str = ""  # what to run for that, where a command does it
    optional: bool = False  # the platform runs without it

    @property
    def wrong(self) -> bool:
        """True when the platform cannot run until this is put right."""
        return self.state != READY and not self.optional


@dataclass(frozen=True)
class Section:
    """What one platform needs, item by item."""

    key: str
    title: str
    icon: str
    about: str
    items: tuple[Item, ...]
    # The item everything else stands on. Without it the platform was never
    # set up here, which is no fault: many people test one platform only.
    base: str = ""

    @property
    def state(self) -> str:
        """The worst of what is needed; ``OFF`` when the base is not there."""
        needed = [item for item in self.items if not item.optional]
        if any(item.name == self.base and item.state == MISSING for item in needed):
            return OFF
        states = {item.state for item in needed}
        return next((state for state in (MISSING, ATTENTION) if state in states), READY)

    @property
    def summary(self) -> str:
        """The state in a few words: ``Ready``, ``2 things to put right``."""
        if self.state == OFF:
            return "Not set up"
        wrong = sum(item.wrong for item in self.items)
        if wrong:
            return f"{wrong} thing{'' if wrong == 1 else 's'} to put right"
        spare = sum(item.optional and item.state != READY for item in self.items)
        if not spare:
            return "Ready"
        spares = f"{spare} extra{'' if spare == 1 else 's'}"
        if all(item.optional for item in self.items):
            return f"{spares} not installed"
        return f"Ready, without {spares}"


def _answers(url: str) -> bool:
    return appium.Appium(url).ready()


@dataclass
class Computer:  # pylint: disable=too-many-instance-attributes
    """What the checks ask of this computer. A test gives its own answers."""

    run: Run = run_program
    which: Callable[[str], str | None] = shutil.which
    env: dict[str, str] = field(default_factory=lambda: dict(os.environ))
    home: Path = field(default_factory=Path.home)
    system: str = sys.platform
    python: str = sys.executable
    apps: tuple[Path, ...] = (Path("/Applications"),)
    answers: Callable[[str], bool] = _answers  # does Appium answer at an address
    _said: dict[tuple[str, ...], tuple[int, str]] = field(default_factory=dict)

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


def _first_line(text: str) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return lines[0][:200] if lines else "It gave no answer"


def _number(text: str, pattern: str = "") -> str:
    """The version in what a program printed; ``pattern`` says where it stands."""
    found = re.search(pattern, text) if pattern else _NUMBER.search(text)
    if found is None:
        return ""
    return found.group(1) if pattern else found.group(0)


def _parsed(text: str) -> dict[str, Any]:
    """The JSON object in what a program printed, which can hold other lines too."""
    start, end = text.find("{"), text.rfind("}")
    try:
        found = json.loads(text[start : end + 1]) if 0 <= start < end else {}
    except ValueError:
        return {}
    return found if isinstance(found, dict) else {}


def _program(
    computer: Computer, item: Item, program: str | None, asked: str, pattern: str = ""
) -> Item:
    """``item`` filled in by asking the program itself for its version."""
    if program is None:
        return replace(item, state=MISSING, found=item.found or _NOT_FOUND)
    code, said = computer.ask(program, asked, timeout_s=30)
    if code != 0:
        return replace(item, state=ATTENTION, found=_first_line(said))
    version, where = _number(said, pattern), computer.short(program)
    return replace(item, version=version, found=where, fix="", command="")


# --- Web -------------------------------------------------------------------


def playwright_builds(output: str) -> dict[str, tuple[str, Path]]:
    """What ``playwright install --dry-run`` lists: each build's version and folder."""
    found: dict[str, tuple[str, Path]] = {}
    name, version = "", ""
    for line in output.splitlines():
        head = _BUILD.match(line)
        if head:
            name = head["name"]
            last = head["title"].rsplit(" ", 1)[-1]
            version = last if last[:1].isdigit() else ""
            continue
        place = _PLACE.match(line)
        if place and name:
            found[name] = (version, Path(place["path"]))
            name = ""
    return found


def _install(computer: Computer, name: str) -> str:
    return f"{shlex.quote(computer.python)} -m playwright install {name}"


def _bundled(
    label: str, name: str, builds: dict[str, tuple[str, Path]], computer: Computer
) -> Item:
    """A browser Playwright downloads itself: is its folder there, and whole?"""
    item = Item(
        label,
        fix="Playwright downloads its own build of it.",
        command=_install(computer, name),
    )
    if name not in builds:
        found = "Playwright did not say where it keeps it"
        return replace(item, state=ATTENTION, found=found)
    version, folder = builds[name]
    parts = [key for key in builds if key == name or key.startswith(f"{name}-")]
    whole = all((builds[key][1] / "INSTALLATION_COMPLETE").is_file() for key in parts)
    if not whole:
        return replace(item, state=MISSING, version=version, found="Not downloaded")
    return Item(label, READY, version, computer.short(folder))


def _app_version(folder: Path) -> str | None:
    """The version of a Mac app; None when the app is not there."""
    try:
        with (folder / "Contents" / "Info.plist").open("rb") as handle:
            return str(plistlib.load(handle).get("CFBundleShortVersionString", ""))
    except OSError, ValueError:
        return None


def _branded(info: BrowserInfo, computer: Computer) -> Item:
    """Chrome or Edge as installed on this computer."""
    item = Item(
        info.label,
        fix=f"Install {info.label}, or let Playwright fetch it.",
        command=_install(computer, info.install),
    )
    if computer.system != "darwin":
        names = _BRANDED.get(info.install, ())
        program = next(filter(None, map(computer.which, names)), None)
        return _program(computer, item, program, "--version")
    for apps in computer.apps:
        version = _app_version(apps / f"{info.label}.app")
        if version is not None:
            where = computer.short(apps / f"{info.label}.app")
            return Item(info.label, READY, version, where)
    return replace(item, state=MISSING, found="Not installed")


def _own_browser(path: str, computer: Computer) -> Item:
    item = Item(
        "Your own browser program",
        found=computer.short(path),
        about="The browser the runs use, as Settings › Browser names it.",
    )
    if Path(path).is_file():
        return item
    return replace(
        item,
        state=MISSING,
        found=f"{computer.short(path)} is not there",
        fix="Name a program that exists under Settings › Browser, or empty the "
        "field to use the browser chosen there.",
    )


def web(settings: Settings, computer: Computer) -> Section:
    """The browsers: the one the runs use, and the others a card can ask for."""
    dry = (computer.python, "-m", "playwright", "install", "--dry-run")
    builds = playwright_builds(computer.ask(*dry, timeout_s=60)[1])
    own = settings.browser.executable_path
    chosen = "" if own else settings.browser.name
    items = [_own_browser(own, computer)] if own else []
    for key in sorted(BROWSERS, key=lambda name: name != chosen):
        info = BROWSERS[key]
        if key != chosen and info.channel not in (None, "chrome", "msedge"):
            continue  # a beta or a nightly build: listed only when the runs use it
        if info.channel:
            item = _branded(info, computer)
        else:
            item = _bundled(info.label, info.install, builds, computer)
        about = "The browser the runs use. " if key == chosen else ""
        items.append(replace(item, about=about + info.note, optional=key != chosen))
    video = _bundled("Video recorder (FFmpeg)", "ffmpeg", builds, computer)
    about = "Records the video of a run, when Settings › Evidence asks for one."
    items.append(replace(video, about=about, optional=not settings.capture.video))
    info = PLATFORMS[Platform.WEB]
    about = "Web cards run in a browser. API cards need nothing more than Sentinel."
    return Section(WEB, TITLES[WEB], info.icon, about, tuple(items))


# --- Appium, for Android and iOS -------------------------------------------


def _node(computer: Computer) -> Item:
    item = Item(
        "Node.js",
        about="Appium runs on it.",
        fix="Install Node.js. It brings npm, which installs Appium.",
        command="brew install node",
    )
    return _program(computer, item, computer.which("node"), "--version")


def _made_for(installed: str, wanted: str) -> bool:
    """False when a driver says it is for another main version of Appium."""
    asked = re.match(r"\s*\^(\d+)", wanted)
    if asked is None or not installed[:1].isdigit():
        return True
    return installed.split(".")[0] == asked.group(1)


def _driver(computer: Computer, program: str, name: str, version: str) -> Item:
    """One of Appium's drivers, as Appium itself lists it."""
    label = "Android" if name == "uiautomator2" else "iOS"
    item = Item(
        f"Appium driver {name}",
        about=f"Appium drives {label} devices with it.",
        fix="Install it with Appium.",
        command=f"appium driver install {name}",
    )
    code, said = computer.ask(program, "driver", "list", "--installed", "--json")
    if code != 0:
        return replace(item, state=ATTENTION, found=_first_line(said), fix="")
    entry = _parsed(said).get(name)
    if not isinstance(entry, dict) or entry.get("installed") is False:
        return replace(item, state=MISSING, found="Not installed")
    own = str(entry.get("version") or "")
    wanted = str(entry.get("appiumVersion") or "")
    if not _made_for(version, wanted):
        return replace(
            item,
            state=ATTENTION,
            version=own,
            found=f"Made for Appium {wanted}, and Appium {version} is installed",
            fix="Bring the driver up to date.",
            command=f"appium driver update {name}",
        )
    where = computer.short(str(entry.get("installPath") or ""))
    return replace(item, version=own, found=where, fix="", command="")


def _server(settings: Settings, computer: Computer, program: str) -> Item:
    """Appium on this computer: installed, and running where a run expects it."""
    url = settings.mobile.appium_url
    item = Item("Appium", about="Drives the device for Sentinel.")
    code, said = computer.ask(program, "--version")
    if code != 0:
        return replace(
            item,
            state=ATTENTION,
            found=_first_line(said),
            fix="Appium is there and does not start. Install it again.",
            command="npm install -g appium",
        )
    item = replace(item, version=_number(said), found=computer.short(program))
    if computer.answers(url):
        return replace(item, found=f"{item.found}, running at {url}")
    if settings.mobile.start_appium:
        return item
    return replace(
        item,
        state=ATTENTION,
        found=f"Nothing answers at {url}, and runs do not start it",
        fix=f"Start it yourself, or let the runs start it: {_MOBILE_SETTINGS}.",
        command="appium",
    )


def _appium(settings: Settings, computer: Computer, driver: str) -> list[Item]:
    """Appium and one of its drivers, or the Appium of another computer."""
    url = settings.mobile.appium_url
    if not appium.on_this_computer(url):
        there = Item("Appium", about="Drives the device for Sentinel.")
        if computer.answers(url):
            found = f"Answers at {url}. Its drivers cannot be read from here."
            return [replace(there, found=found)]
        fix = f"Start Appium there, or change its address: {_MOBILE_SETTINGS}."
        found = f"Nothing answers at {url}"
        return [replace(there, state=MISSING, found=found, fix=fix)]
    program = computer.which("appium")
    if program is None:
        missing = Item(
            "Appium",
            MISSING,
            found=_NOT_FOUND,
            about="Drives the device for Sentinel.",
            fix="Install it with npm.",
            command="npm install -g appium",
        )
        wanted = Item(
            f"Appium driver {driver}",
            MISSING,
            found="Needs Appium first",
            command=f"appium driver install {driver}",
        )
        return [_node(computer), missing, wanted]
    server = _server(settings, computer, program)
    return [
        _node(computer),
        server,
        _driver(computer, program, driver, server.version),
    ]


def _counted(listed: list[Device], kinds: dict[str, str]) -> str:
    """``4 emulators (1 running), 1 phone``."""
    parts = []
    for kind, word in kinds.items():
        those = [device for device in listed if device.kind == kind]
        if not those:
            continue
        ready = sum(device.running for device in those)
        text = f"{len(those)} {word}{'' if len(those) == 1 else 's'}"
        parts.append(text + (f" ({ready} running)" if ready else ""))
    return ", ".join(parts)


# --- Android ---------------------------------------------------------------


def _sdk(computer: Computer) -> tuple[Item, Path | None]:
    """The Android SDK, and whether Appium will find it too."""
    item = Item("Android SDK", about="Brings adb, the emulator and the build tools.")
    named = computer.env.get("ANDROID_HOME") or computer.env.get("ANDROID_SDK_ROOT")
    if named and Path(named).is_dir():
        return replace(item, found=computer.short(named)), Path(named)
    folders = devices.sdk_folders({}, computer.home)
    usual = next((folder for folder in folders if folder.is_dir()), None)
    if usual is None:
        return replace(item, state=MISSING, fix=devices.NO_ANDROID_SDK), None
    wrong = f"ANDROID_HOME names {named}, which is not there" if named else ""
    found = wrong or f"{computer.short(usual)}, and ANDROID_HOME is not set"
    fix = f"Appium looks for the SDK under ANDROID_HOME. {_NEW_TERMINAL}"
    command = f'export ANDROID_HOME="{usual}"'
    item = replace(item, state=ATTENTION, found=found, fix=fix, command=command)
    return item, usual


def _build_tools(computer: Computer, sdk: Path | None) -> Item:
    item = Item(
        "SDK build tools",
        about="Appium reads and signs an app with them.",
        fix=_SDK_TOOLS.format(what="Android SDK Build-Tools"),
    )
    folder = sdk / "build-tools" if sdk else None
    there = folder is not None and folder.is_dir()
    found = [entry.name for entry in folder.iterdir()] if folder and there else []
    versions = sorted(
        (name for name in found if name[:1].isdigit()),
        key=lambda name: [int(part) for part in re.findall(r"\d+", name)],
    )
    if not versions or folder is None:
        return replace(item, state=MISSING, found="None is installed")
    return replace(item, version=versions[-1], found=computer.short(folder), fix="")


def _android_device(computer: Computer, tools: Tools) -> Item:
    item = Item(
        "A device to run on", about="An emulator, or a phone that is plugged in."
    )
    listed = devices.android_devices(tools, computer.run).devices
    kinds = {devices.EMULATOR: "emulator", devices.PHONE: "phone"}
    if not listed:
        return replace(
            item,
            state=MISSING,
            fix="Make an emulator in Android Studio's Device Manager, or plug in "
            "a phone with USB debugging switched on.",
        )
    item = replace(item, found=_counted(listed, kinds))
    phones = any(device.kind == devices.PHONE for device in listed)
    if tools.emulator is None and not phones:
        fix = "They cannot be started: the emulator program is missing. "
        fix += _SDK_TOOLS.format(what="Android Emulator")
        return replace(item, state=ATTENTION, fix=fix)
    return item


def _java_fix(computer: Computer) -> tuple[str, str]:
    """How to get a Java: the one Android Studio brings, or a new one."""
    for apps in computer.apps:
        inside = apps / "Android Studio.app" / "Contents" / "jbr" / "Contents" / "Home"
        if (inside / "bin" / "java").is_file():
            fix = (
                f"Android Studio brings a Java: point JAVA_HOME at it. {_NEW_TERMINAL}"
            )
            return fix, f'export JAVA_HOME="{inside}"'
    fix = f"Install a Java development kit and point JAVA_HOME at it. {_NEW_TERMINAL}"
    home = "$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
    return fix, f'brew install openjdk@17\nexport JAVA_HOME="{home}"'


def _java(computer: Computer) -> Item:
    """Java, where Appium looks for it: under JAVA_HOME, then on the PATH."""
    item = Item("Java", about="Appium's Android driver signs its helper app with it.")
    named = computer.env.get("JAVA_HOME", "")
    inside = Path(named) / "bin" / "java" if named else None
    held = inside is not None and inside.is_file()
    program = str(inside) if held else computer.which("java")
    asked = (program or "", "-XshowSettings:properties", "-version")
    code, said = computer.ask(*asked) if program else (1, "")
    if code != 0:
        fix, command = _java_fix(computer)
        found = _NOT_FOUND
        if named and not held:
            found = f"None under JAVA_HOME ({named}), and none on the PATH"
        return replace(item, state=MISSING, found=found, fix=fix, command=command)
    home = _number(said, r"java\.home = (.+)").strip()
    item = replace(item, version=_number(said, r"java\.version = (\S+)"))
    if held:
        return replace(item, found=computer.short(home or named))
    if not named:
        note = "JAVA_HOME is not set, so the one on the PATH is used"
        return replace(item, found=f"{computer.short(home)}. {note}")
    return replace(
        item,
        state=ATTENTION,
        found=f"JAVA_HOME names {named}, which holds no Java",
        fix=f"Point JAVA_HOME at the Java that is installed. {_NEW_TERMINAL}",
        command=f'export JAVA_HOME="{home}"',
    )


def android(settings: Settings, computer: Computer) -> Section:
    """What an Android card needs."""
    tools = devices.find_tools(computer.env, computer.home, computer.which)
    base, sdk = _sdk(computer)
    adb = Item(
        "adb",
        found="Not in the SDK, and not on the PATH",
        about="Talks to an emulator or a phone.",
        fix=_SDK_TOOLS.format(what="Android SDK Platform-Tools"),
    )
    emulator = Item(
        "Emulator program",
        found="Not in the SDK, and not on the PATH",
        about="Starts the emulators. A phone runs cards without it.",
        fix=_SDK_TOOLS.format(what="Android Emulator"),
        optional=True,
    )
    items = [
        base,
        _program(computer, adb, tools.adb, "version", r"Version (\d+(?:\.\d+)+)"),
        _build_tools(computer, sdk),
        _program(computer, emulator, tools.emulator, "-version"),
        _android_device(computer, tools),
        _java(computer),
        *_appium(settings, computer, "uiautomator2"),
    ]
    info = PLATFORMS[Platform.ANDROID]
    about = "Android cards run in an app on an emulator or a phone. Appium drives it."
    return Section(ANDROID, info.label, info.icon, about, tuple(items), base.name)


# --- iOS -------------------------------------------------------------------


def _xcode(computer: Computer) -> Item:
    """Xcode itself: the whole of it, and done with its first start."""
    item = Item("Xcode", about="Brings the simulators and what drives an iOS app.")
    select, build = computer.which("xcode-select"), computer.which("xcodebuild")
    code, said = computer.ask(select, "-p") if select else (1, "")
    folder = said.strip() if code == 0 else ""
    command = "sudo xcode-select -s /Applications/Xcode.app/Contents/Developer"
    if not folder or build is None or "CommandLineTools" in folder:
        found = "Only its command line tools are installed" if folder else ""
        fix = "Install Xcode from the App Store and open it once."
        if folder:
            fix += " Then point the tools at it."
        return replace(
            item, state=MISSING, found=found, fix=fix, command=command if folder else ""
        )
    code, said = computer.ask(build, "-version")
    if code != 0:
        return replace(
            item,
            state=ATTENTION,
            found=_first_line(said),
            fix="Open Xcode once and agree to its licence.",
            command="sudo xcodebuild -license accept",
        )
    item = replace(item, version=_number(said), found=computer.short(folder))
    if computer.ask(build, "-checkFirstLaunchStatus")[0] != 0:
        return replace(
            item,
            state=ATTENTION,
            found="It has not finished its first start",
            fix="Open Xcode once, or let it finish from a terminal.",
            command="sudo xcodebuild -runFirstLaunch",
        )
    return item


def _runtimes(computer: Computer, xcrun: str) -> Item:
    """The iOS versions a simulator can run."""
    item = Item(
        "iOS simulator runtime",
        about="The iOS a simulator runs.",
        fix="Get one in Xcode: Settings, Components.",
        command="xcodebuild -downloadPlatform iOS",
    )
    asked = (xcrun, "simctl", "list", "runtimes", "--json")
    code, said = computer.ask(*asked, timeout_s=30)
    if code != 0:
        return replace(item, state=ATTENTION, found=_first_line(said))
    listed = _parsed(said).get("runtimes") or []
    versions = sorted(
        (
            str(entry.get("version") or "")
            for entry in listed
            if isinstance(entry, dict)
            and entry.get("isAvailable", True)
            and str(entry.get("name") or "").startswith("iOS")
        ),
        key=lambda version: [int(part) for part in re.findall(r"\d+", version)],
    )
    if not versions:
        return replace(item, state=MISSING, found="None is installed")
    found = "iOS " + ", ".join(versions)
    return replace(item, version=versions[-1], found=found, fix="", command="")


def _ios_device(computer: Computer, tools: Tools) -> Item:
    item = Item("A device to run on", about="A simulator, or an iPhone.")
    listed = devices.ios_devices(tools, computer.run).devices
    if listed:
        kinds = {devices.SIMULATOR: "simulator", devices.PHONE: "iPhone"}
        return replace(item, found=_counted(listed, kinds))
    return replace(
        item,
        state=MISSING,
        fix="Add a simulator in Xcode: Window, Devices and Simulators, Simulators.",
    )


def ios(settings: Settings, computer: Computer) -> Section:
    """What an iOS card needs."""
    info = PLATFORMS[Platform.IOS]
    about = "iOS cards run in an app on a simulator or an iPhone. Appium drives it."
    if computer.system != "darwin":
        mac = Item(
            "A Mac",
            MISSING,
            found="This computer is not a Mac",
            fix="iOS apps are tested on a Mac: Xcode runs nowhere else.",
        )
        return Section(IOS, info.label, info.icon, about, (mac,), mac.name)
    tools = devices.find_tools(computer.env, computer.home, computer.which)
    xcode = _xcode(computer)
    items = [xcode]
    if tools.xcrun is not None and xcode.state != MISSING:
        items += [_runtimes(computer, tools.xcrun), _ios_device(computer, tools)]
    items += _appium(settings, computer, "xcuitest")
    return Section(IOS, info.label, info.icon, about, tuple(items), xcode.name)


# --- Extras ----------------------------------------------------------------


def extras(_settings: Settings, computer: Computer) -> Section:
    """What the pages behind the Devices page use. No card needs any of it."""
    beside = Path(computer.python).parent / PROXY_PROGRAM
    proxy = Item(
        "mitmproxy",
        about="The network log reads a device's traffic through it.",
        fix="Install it, or add the extra 'shirdal-sentinel[network]' to the project.",
        command="brew install mitmproxy",
        optional=True,
    )
    found = str(beside) if beside.is_file() else computer.which(PROXY_PROGRAM)
    items = [_program(computer, proxy, found, "--version")]
    if computer.system == "darwin":
        log = Item(
            "idevicesyslog",
            about="The device log reads a real iPhone with it.",
            fix="It is part of libimobiledevice.",
            command="brew install libimobiledevice",
            optional=True,
        )
        program = computer.which("idevicesyslog")
        items.append(_program(computer, log, program, "--version"))
    about = "For the network log and the log of a real iPhone. Cards run without them."
    return Section(EXTRAS, TITLES[EXTRAS], "extension", about, tuple(items))


# --- All of it -------------------------------------------------------------

_MAKERS: dict[str, Callable[[Settings, Computer], Section]] = {
    WEB: web,
    ANDROID: android,
    IOS: ios,
    EXTRAS: extras,
}
_MARKS = {READY: "✓", ATTENTION: "!", MISSING: "✗"}


def check(
    settings: Settings, computer: Computer | None = None, only: Iterable[str] = ()
) -> list[Section]:
    """Look at every platform, or at the ones named, side by side."""
    asked = computer or Computer()
    named = set(only)
    wanted = [key for key in SECTIONS if not named or key in named]
    with ThreadPoolExecutor(max_workers=len(wanted) or 1) as pool:
        return list(pool.map(lambda key: _MAKERS[key](settings, asked), wanted))


def healthy(sections: Iterable[Section], asked_by_name: bool = False) -> bool:
    """True when nothing needs putting right.

    A platform that was never set up counts only when it was asked for by name.
    """
    fine = (READY,) if asked_by_name else (READY, OFF)
    return all(section.state in fine for section in sections)


def format_sections(sections: Iterable[Section]) -> str:
    """The check as lines for a terminal."""
    lines: list[str] = []
    for section in sections:
        lines.append(f"{section.title}: {section.summary}")
        for item in section.items:
            spare = item.optional and item.state != READY
            name = item.name + (" (optional)" if item.optional else "")
            mark = "–" if spare else _MARKS[item.state]
            lines.append(
                f"  {mark} {name:<36} {item.version:<14} {item.found}".rstrip()
            )
            if item.state == READY:
                continue
            if item.fix:
                lines.append(f"      {item.fix}")
            lines.extend(f"      $ {line}" for line in item.command.splitlines())
        lines.append("")
    return "\n".join(lines).rstrip()


def as_dicts(sections: Iterable[Section]) -> list[dict[str, Any]]:
    """The check as plain data, for ``--json`` and for other programs."""
    return [
        {
            "key": section.key,
            "title": section.title,
            "state": section.state,
            "summary": section.summary,
            "items": [asdict(item) for item in section.items],
        }
        for section in sections
    ]
