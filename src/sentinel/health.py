"""The health check: is everything in place that each platform needs?

A web card needs a browser. An Android card needs the Android SDK, a device,
Java, and Appium with its Android driver. An iOS card needs Xcode, a
simulator, and Appium with its iOS driver. Every item says whether it is in
place, which version it is, and how to put it right.

Nothing is installed or changed here: the check only reads. How to put a
thing right is said for the system the check runs on: macOS, Linux or
Windows.
"""

import json
import plistlib
import re
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any, Self

from sentinel import devices
from sentinel.computer import Computer
from sentinel.config import BROWSERS, BrowserInfo, Settings
from sentinel.devices import Device, Tools
from sentinel.engine import appium
from sentinel.i18n import later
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
    EXTRAS: later("Extras"),
}
_SDK_TOOLS = later(
    "In Android Studio: Settings, Languages & Frameworks, Android SDK, SDK "
    "Tools. Tick {what}."
)
_MOBILE_SETTINGS = later("Settings › Phones, tablets and emulators")
_NOT_FOUND = later("Not installed, or not on the PATH")
# What a branded browser is called on Linux, where it is a program on the PATH.
_BRANDED = {
    "chrome": ("google-chrome", "google-chrome-stable"),
    "chrome-beta": ("google-chrome-beta",),
    "chrome-canary": ("google-chrome-canary", "google-chrome-unstable"),
    "msedge": ("microsoft-edge", "microsoft-edge-stable"),
    "msedge-beta": ("microsoft-edge-beta",),
    "msedge-dev": ("microsoft-edge-dev",),
}
# Where one is on Windows, under a folder that holds programs: its maker, its
# own folder and its program.
_WINDOWS_APPS = {
    "chrome": ("Google", "Chrome", "chrome.exe"),
    "chrome-beta": ("Google", "Chrome Beta", "chrome.exe"),
    "chrome-canary": ("Google", "Chrome SxS", "chrome.exe"),
    "msedge": ("Microsoft", "Edge", "msedge.exe"),
    "msedge-beta": ("Microsoft", "Edge Beta", "msedge.exe"),
    "msedge-dev": ("Microsoft", "Edge Dev", "msedge.exe"),
}
# What a processor of the ARM family calls itself. Chrome and Edge have no
# build for Linux on one.
_ARM = ("aarch64", "arm64", "armv7l", "armv8l")
_BUILD = re.compile(r"^(?P<title>\S.*?) \(playwright (?P<name>[\w-]+) v\d+\)\s*$")
_PLACE = re.compile(r"^\s+Install location:\s+(?P<path>.+?)\s*$")
_NUMBER = re.compile(r"\d+(?:\.\d+)+")


class Text(str):
    """A text with values in it, such as a path, a version or an address.

    It reads as the English text with its values put in, which is what the
    command line prints. It keeps the text and the values apart as well, so
    that a page can say the same in its own language.
    """

    text: str
    values: dict[str, Any]

    def __new__(cls, text: str, **values: Any) -> Self:
        whole = super().__new__(cls, text.format(**values) if values else text)
        whole.text, whole.values = text, values
        return whole


def _count(count: int, one: str, other: str) -> Text:
    """A text that counts: ``one`` for a single thing, ``other`` for any other
    number. Both name ``{count}``."""
    return Text(one if count == 1 else other, count=count)


def _both(first: str, second: str) -> Text:
    """Two sentences one after the other, each still a text of its own."""
    return Text("{first} {second}", first=first, second=second)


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
            return later("Not set up")
        wrong = sum(item.wrong for item in self.items)
        if wrong:
            return _count(
                wrong,
                later("{count} thing to put right"),
                later("{count} things to put right"),
            )
        spare = sum(item.optional and item.state != READY for item in self.items)
        if not spare:
            return later("Ready")
        if all(item.optional for item in self.items):
            return _count(
                spare,
                later("{count} extra not installed"),
                later("{count} extras not installed"),
            )
        return _count(
            spare,
            later("Ready, without {count} extra"),
            later("Ready, without {count} extras"),
        )


def _first_line(text: str) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return lines[0][:200] if lines else later("It gave no answer")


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
    return f"{computer.quoted(computer.python)} -m playwright install {name}"


def _bundled(
    label: str, name: str, builds: dict[str, tuple[str, Path]], computer: Computer
) -> Item:
    """A browser Playwright downloads itself: is its folder there, and whole?"""
    item = Item(
        label,
        fix=later("Playwright downloads its own build of it."),
        command=_install(computer, name),
    )
    if name not in builds:
        found = later("Playwright did not say where it keeps it")
        return replace(item, state=ATTENTION, found=found)
    version, folder = builds[name]
    parts = [key for key in builds if key == name or key.startswith(f"{name}-")]
    whole = all((builds[key][1] / "INSTALLATION_COMPLETE").is_file() for key in parts)
    if not whole:
        found = later("Not downloaded")
        return replace(item, state=MISSING, version=version, found=found)
    return Item(label, READY, version, computer.short(folder))


def _app_version(folder: Path) -> str | None:
    """The version of a Mac app; None when the app is not there."""
    try:
        with (folder / "Contents" / "Info.plist").open("rb") as handle:
            return str(plistlib.load(handle).get("CFBundleShortVersionString", ""))
    except OSError, ValueError:
        return None


def _on_windows(info: BrowserInfo, computer: Computer) -> Item | None:
    """Chrome or Edge as Windows has it; None when it is not installed.

    Its version is the name of the folder beside the program: asked for its
    version, a browser on Windows opens a window and says nothing.
    """
    parts = _WINDOWS_APPS.get(info.install)
    for apps in computer.apps or () if parts else ():
        folder = apps / parts[0] / parts[1] / "Application"
        if not (folder / parts[2]).is_file():
            continue
        versions = sorted(
            (entry.name for entry in folder.iterdir() if _NUMBER.fullmatch(entry.name)),
            key=lambda name: [int(part) for part in name.split(".")],
        )
        where = computer.short(folder / parts[2])
        return Item(info.label, READY, versions[-1] if versions else "", where)
    return None


def _branded(info: BrowserInfo, computer: Computer) -> Item:
    """Chrome or Edge as installed on this computer."""
    item = Item(
        info.label,
        fix=Text(
            later("Install {browser}, or let Playwright fetch it."), browser=info.label
        ),
        command=_install(computer, info.install),
    )
    if computer.linux and computer.machine.lower() in _ARM:
        found = later("It has no build for Linux on ARM")
        return replace(item, state=MISSING, found=found, fix="", command="")
    if computer.windows:
        there = _on_windows(info, computer)
        return there or replace(item, state=MISSING, found=later("Not installed"))
    if computer.system != "darwin":
        names = _BRANDED.get(info.install, ())
        program = next(filter(None, map(computer.which, names)), None)
        return _program(computer, item, program, "--version")
    for apps in computer.apps or ():
        version = _app_version(apps / f"{info.label}.app")
        if version is not None:
            where = computer.short(apps / f"{info.label}.app")
            return Item(info.label, READY, version, where)
    return replace(item, state=MISSING, found=later("Not installed"))


def _own_browser(path: str, computer: Computer) -> Item:
    item = Item(
        later("Your own browser program"),
        found=computer.short(path),
        about=later("The browser the runs use, as Settings › Browser names it."),
    )
    if Path(path).is_file():
        return item
    return replace(
        item,
        state=MISSING,
        found=Text(later("{path} is not there"), path=computer.short(path)),
        fix=later(
            "Name a program that exists under Settings › Browser, or empty the "
            "field to use the browser chosen there."
        ),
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
        about = info.note
        if key == chosen:
            about = _both(later("The browser the runs use."), info.note)
        items.append(replace(item, about=about, optional=key != chosen))
    video = _bundled(later("Video recorder (FFmpeg)"), "ffmpeg", builds, computer)
    about = later("Records the video of a run, when Settings › Evidence asks for one.")
    items.append(replace(video, about=about, optional=not settings.capture.video))
    info = PLATFORMS[Platform.WEB]
    about = later(
        "Web cards run in a browser. API cards need nothing more than Sentinel."
    )
    return Section(WEB, TITLES[WEB], info.icon, about, tuple(items))


# --- Appium, for Android and iOS -------------------------------------------


def _node(computer: Computer) -> Item:
    item = Item(
        "Node.js",
        about=later("Appium runs on it."),
        fix=later("Install Node.js. It brings npm, which installs Appium."),
        command=computer.by_system(
            "brew install node", windows="winget install OpenJS.NodeJS.LTS"
        ),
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
        Text(later("Appium driver {name}"), name=name),
        about=Text(later("Appium drives {platform} devices with it."), platform=label),
        fix=later("Install it with Appium."),
        command=f"appium driver install {name}",
    )
    code, said = computer.ask(program, "driver", "list", "--installed", "--json")
    if code != 0:
        return replace(item, state=ATTENTION, found=_first_line(said), fix="")
    entry = _parsed(said).get(name)
    if not isinstance(entry, dict) or entry.get("installed") is False:
        return replace(item, state=MISSING, found=later("Not installed"))
    own = str(entry.get("version") or "")
    wanted = str(entry.get("appiumVersion") or "")
    if not _made_for(version, wanted):
        return replace(
            item,
            state=ATTENTION,
            version=own,
            found=Text(
                later("Made for Appium {wanted}, and Appium {version} is installed"),
                wanted=wanted,
                version=version,
            ),
            fix=later("Bring the driver up to date."),
            command=f"appium driver update {name}",
        )
    where = computer.short(str(entry.get("installPath") or ""))
    return replace(item, version=own, found=where, fix="", command="")


def _server(settings: Settings, computer: Computer, program: str) -> Item:
    """Appium on this computer: installed, and running where a run expects it."""
    url = settings.mobile.appium_url
    item = Item("Appium", about=later("Drives the device for Sentinel."))
    code, said = computer.ask(program, "--version")
    if code != 0:
        return replace(
            item,
            state=ATTENTION,
            found=_first_line(said),
            fix=later("Appium is there and does not start. Install it again."),
            command="npm install -g appium",
        )
    item = replace(item, version=_number(said), found=computer.short(program))
    if computer.answers(url):
        found = Text(later("{where}, running at {url}"), where=item.found, url=url)
        return replace(item, found=found)
    if settings.mobile.start_appium:
        return item
    return replace(
        item,
        state=ATTENTION,
        found=Text(
            later("Nothing answers at {url}, and runs do not start it"), url=url
        ),
        fix=Text(
            later("Start it yourself, or let the runs start it: {where}."),
            where=_MOBILE_SETTINGS,
        ),
        command="appium",
    )


def _appium(settings: Settings, computer: Computer, driver: str) -> list[Item]:
    """Appium and one of its drivers, or the Appium of another computer."""
    url = settings.mobile.appium_url
    if not appium.on_this_computer(url):
        there = Item("Appium", about=later("Drives the device for Sentinel."))
        if computer.answers(url):
            found = Text(
                later("Answers at {url}. Its drivers cannot be read from here."),
                url=url,
            )
            return [replace(there, found=found)]
        fix = Text(
            later("Start Appium there, or change its address: {where}."),
            where=_MOBILE_SETTINGS,
        )
        found = Text(later("Nothing answers at {url}"), url=url)
        return [replace(there, state=MISSING, found=found, fix=fix)]
    program = computer.which("appium")
    if program is None:
        missing = Item(
            "Appium",
            MISSING,
            found=_NOT_FOUND,
            about=later("Drives the device for Sentinel."),
            fix=later("Install it with npm."),
            command="npm install -g appium",
        )
        wanted = Item(
            Text(later("Appium driver {name}"), name=driver),
            MISSING,
            found=later("Needs Appium first"),
            command=f"appium driver install {driver}",
        )
        return [_node(computer), missing, wanted]
    server = _server(settings, computer, program)
    return [
        _node(computer),
        server,
        _driver(computer, program, driver, server.version),
    ]


def _counted(listed: list[Device], kinds: dict[str, tuple[str, str]]) -> str:
    """``4 emulators (1 running), 1 phone``.

    ``kinds`` gives the words that count each kind: for one, and for more.
    """
    whole: str = ""
    for kind, (one, other) in kinds.items():
        those = [device for device in listed if device.kind == kind]
        if not those:
            continue
        ready = sum(device.running for device in those)
        text = _count(len(those), one, other)
        if ready:
            text = Text(later("{devices} ({count} running)"), devices=text, count=ready)
        if whole:
            text = Text(later("{first}, {second}"), first=whole, second=text)
        whole = text
    return whole


# --- Android ---------------------------------------------------------------


def _sdk(computer: Computer) -> tuple[Item, Path | None]:
    """The Android SDK, and whether Appium will find it too."""
    item = Item(
        "Android SDK", about=later("Brings adb, the emulator and the build tools.")
    )
    named = computer.env.get("ANDROID_HOME") or computer.env.get("ANDROID_SDK_ROOT")
    if named and Path(named).is_dir():
        return replace(item, found=computer.short(named)), Path(named)
    # The usual folders only: one the environment names was looked at above.
    own = {"LOCALAPPDATA": computer.env.get("LOCALAPPDATA", "")}
    folders = devices.sdk_folders(own, computer.home)
    usual = next((folder for folder in folders if folder.is_dir()), None)
    if usual is None:
        return replace(item, state=MISSING, fix=devices.NO_ANDROID_SDK), None
    found = Text(
        later("{folder}, and ANDROID_HOME is not set"), folder=computer.short(usual)
    )
    if named:
        found = Text(
            later("ANDROID_HOME names {folder}, which is not there"), folder=named
        )
    fix = _both(
        later("Appium looks for the SDK under ANDROID_HOME."), computer.new_terminal()
    )
    command = computer.set_variable("ANDROID_HOME", usual)
    item = replace(item, state=ATTENTION, found=found, fix=fix, command=command)
    return item, usual


def _build_tools(computer: Computer, sdk: Path | None) -> Item:
    item = Item(
        later("SDK build tools"),
        about=later("Appium reads and signs an app with them."),
        fix=Text(_SDK_TOOLS, what="Android SDK Build-Tools"),
    )
    folder = sdk / "build-tools" if sdk else None
    there = folder is not None and folder.is_dir()
    found = [entry.name for entry in folder.iterdir()] if folder and there else []
    versions = sorted(
        (name for name in found if name[:1].isdigit()),
        key=lambda name: [int(part) for part in re.findall(r"\d+", name)],
    )
    if not versions or folder is None:
        return replace(item, state=MISSING, found=later("None is installed"))
    return replace(item, version=versions[-1], found=computer.short(folder), fix="")


def _android_device(computer: Computer, tools: Tools) -> Item:
    item = Item(
        later("A device to run on"),
        about=later("An emulator, or a phone that is plugged in."),
    )
    listed = devices.android_devices(tools, computer.run).devices
    kinds = {
        devices.EMULATOR: (later("{count} emulator"), later("{count} emulators")),
        devices.PHONE: (later("{count} phone"), later("{count} phones")),
    }
    if not listed:
        return replace(
            item,
            state=MISSING,
            fix=later(
                "Make an emulator in Android Studio's Device Manager, or plug in "
                "a phone with USB debugging switched on."
            ),
        )
    item = replace(item, found=_counted(listed, kinds))
    phones = any(device.kind == devices.PHONE for device in listed)
    if tools.emulator is None and not phones:
        fix = _both(
            later("They cannot be started: the emulator program is missing."),
            Text(_SDK_TOOLS, what="Android Emulator"),
        )
        return replace(item, state=ATTENTION, fix=fix)
    return item


def _studio_java(computer: Computer) -> Path | None:
    """The Java that Android Studio brings, where Android Studio is installed."""
    homes: list[Path] = []
    for apps in computer.apps or ():
        if computer.system == "darwin":
            inside = apps / "Android Studio.app" / "Contents" / "jbr" / "Contents"
            homes.append(inside / "Home")
        elif computer.windows:
            homes.append(apps / "Android" / "Android Studio" / "jbr")
        else:
            studio = apps / "android-studio"
            homes += [studio / "jbr", studio / "current" / "jbr"]
    program = computer.program("java")
    return next((home for home in homes if (home / "bin" / program).is_file()), None)


def _java_fix(computer: Computer) -> tuple[str, str]:
    """How to get a Java: the one Android Studio brings, or a new one."""
    inside = _studio_java(computer)
    if inside is not None:
        fix = _both(
            later("Android Studio brings a Java: point JAVA_HOME at it."),
            computer.new_terminal(),
        )
        return fix, computer.set_variable("JAVA_HOME", inside)
    fix = _both(
        later("Install a Java development kit and point JAVA_HOME at it."),
        computer.new_terminal(),
    )
    home = "$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
    return fix, computer.by_system(
        f'brew install openjdk@17\nexport JAVA_HOME="{home}"',
        windows="winget install EclipseAdoptium.Temurin.17.JDK",
    )


def _java(computer: Computer) -> Item:
    """Java, where Appium looks for it: under JAVA_HOME, then on the PATH."""
    item = Item(
        "Java", about=later("Appium's Android driver signs its helper app with it.")
    )
    named = computer.env.get("JAVA_HOME", "")
    inside = Path(named) / "bin" / computer.program("java") if named else None
    held = inside is not None and inside.is_file()
    program = str(inside) if held else computer.which("java")
    asked = (program or "", "-XshowSettings:properties", "-version")
    code, said = computer.ask(*asked) if program else (1, "")
    if code != 0:
        fix, command = _java_fix(computer)
        found = _NOT_FOUND
        if named and not held:
            found = Text(
                later("None under JAVA_HOME ({folder}), and none on the PATH"),
                folder=named,
            )
        return replace(item, state=MISSING, found=found, fix=fix, command=command)
    home = _number(said, r"java\.home = (.+)").strip()
    item = replace(item, version=_number(said, r"java\.version = (\S+)"))
    if held:
        return replace(item, found=computer.short(home or named))
    if not named:
        found = Text(
            later("{folder}. JAVA_HOME is not set, so the one on the PATH is used"),
            folder=computer.short(home),
        )
        return replace(item, found=found)
    return replace(
        item,
        state=ATTENTION,
        found=Text(
            later("JAVA_HOME names {folder}, which holds no Java"), folder=named
        ),
        fix=_both(
            later("Point JAVA_HOME at the Java that is installed."),
            computer.new_terminal(),
        ),
        command=computer.set_variable("JAVA_HOME", home),
    )


def _kvm(computer: Computer) -> Item:
    """On Linux: what the emulator runs its devices with, and whether this
    user may use it. A phone runs cards without it."""
    item = Item(
        "KVM",
        about=later("On Linux the Android emulator runs its devices with it."),
        optional=True,
    )
    if not computer.kvm.exists():
        return replace(
            item,
            state=MISSING,
            found=Text(later("{path} is not there"), path=str(computer.kvm)),
            fix=later(
                "Switch on virtualisation in the firmware of the computer. In a "
                "virtual machine or a container, the computer that runs it has "
                "to pass it in."
            ),
        )
    if not computer.usable(computer.kvm):
        return replace(
            item,
            state=ATTENTION,
            found=Text(
                later("{path} is there, and you may not use it"), path=str(computer.kvm)
            ),
            fix=later("Add yourself to the kvm group, then sign in again."),
            command="sudo gpasswd -a $USER kvm",
        )
    return replace(item, found=str(computer.kvm))


def android(settings: Settings, computer: Computer) -> Section:
    """What an Android card needs."""
    tools = devices.find_tools(computer.env, computer.home, computer.which)
    base, sdk = _sdk(computer)
    adb = Item(
        "adb",
        found=later("Not in the SDK, and not on the PATH"),
        about=later("Talks to an emulator or a phone."),
        fix=Text(_SDK_TOOLS, what="Android SDK Platform-Tools"),
    )
    emulator = Item(
        later("Emulator program"),
        found=later("Not in the SDK, and not on the PATH"),
        about=later("Starts the emulators. A phone runs cards without it."),
        fix=Text(_SDK_TOOLS, what="Android Emulator"),
        optional=True,
    )
    items = [
        base,
        _program(computer, adb, tools.adb, "version", r"Version (\d+(?:\.\d+)+)"),
        _build_tools(computer, sdk),
        _program(computer, emulator, tools.emulator, "-version"),
        *([_kvm(computer)] if computer.linux else []),
        _android_device(computer, tools),
        _java(computer),
        *_appium(settings, computer, "uiautomator2"),
    ]
    info = PLATFORMS[Platform.ANDROID]
    about = later(
        "Android cards run in an app on an emulator or a phone. Appium drives it."
    )
    return Section(ANDROID, info.label, info.icon, about, tuple(items), base.name)


# --- iOS -------------------------------------------------------------------


def _xcode(computer: Computer) -> Item:
    """Xcode itself: the whole of it, and done with its first start."""
    item = Item(
        "Xcode", about=later("Brings the simulators and what drives an iOS app.")
    )
    select, build = computer.which("xcode-select"), computer.which("xcodebuild")
    code, said = computer.ask(select, "-p") if select else (1, "")
    folder = said.strip() if code == 0 else ""
    command = "sudo xcode-select -s /Applications/Xcode.app/Contents/Developer"
    if not folder or build is None or "CommandLineTools" in folder:
        found = later("Only its command line tools are installed") if folder else ""
        fix = later("Install Xcode from the App Store and open it once.")
        if folder:
            fix = _both(fix, later("Then point the tools at it."))
        return replace(
            item, state=MISSING, found=found, fix=fix, command=command if folder else ""
        )
    code, said = computer.ask(build, "-version")
    if code != 0:
        return replace(
            item,
            state=ATTENTION,
            found=_first_line(said),
            fix=later("Open Xcode once and agree to its licence."),
            command="sudo xcodebuild -license accept",
        )
    item = replace(item, version=_number(said), found=computer.short(folder))
    if computer.ask(build, "-checkFirstLaunchStatus")[0] != 0:
        return replace(
            item,
            state=ATTENTION,
            found=later("It has not finished its first start"),
            fix=later("Open Xcode once, or let it finish from a terminal."),
            command="sudo xcodebuild -runFirstLaunch",
        )
    return item


def _runtimes(computer: Computer, xcrun: str) -> Item:
    """The iOS versions a simulator can run."""
    item = Item(
        later("iOS simulator runtime"),
        about=later("The iOS a simulator runs."),
        fix=later("Get one in Xcode: Settings, Components."),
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
        return replace(item, state=MISSING, found=later("None is installed"))
    found = "iOS " + ", ".join(versions)
    return replace(item, version=versions[-1], found=found, fix="", command="")


def _ios_device(computer: Computer, tools: Tools) -> Item:
    item = Item(later("A device to run on"), about=later("A simulator, or an iPhone."))
    listed = devices.ios_devices(tools, computer.run).devices
    if listed:
        kinds = {
            devices.SIMULATOR: (
                later("{count} simulator"),
                later("{count} simulators"),
            ),
            devices.PHONE: (later("{count} iPhone"), later("{count} iPhones")),
        }
        return replace(item, found=_counted(listed, kinds))
    return replace(
        item,
        state=MISSING,
        fix=later(
            "Add a simulator in Xcode: Window, Devices and Simulators, Simulators."
        ),
    )


def ios(settings: Settings, computer: Computer) -> Section:
    """What an iOS card needs."""
    info = PLATFORMS[Platform.IOS]
    about = later(
        "iOS cards run in an app on a simulator or an iPhone. Appium drives it."
    )
    if computer.system != "darwin":
        mac = Item(
            later("A Mac"),
            MISSING,
            found=later("This computer is not a Mac"),
            fix=later("iOS apps are tested on a Mac: Xcode runs nowhere else."),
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
    beside = devices.program_in(Path(computer.python).parent, PROXY_PROGRAM)
    proxy = Item(
        "mitmproxy",
        about=later("The network log reads a device's traffic through it."),
        fix=later(
            "Install it, or add the extra 'shirdal-sentinel[network]' to the project."
        ),
        command=computer.by_system(
            "brew install mitmproxy",
            *(2 * ['pip install "shirdal-sentinel[network]"']),
        ),
        optional=True,
    )
    found = str(beside) if beside else computer.which(PROXY_PROGRAM)
    items = [_program(computer, proxy, found, "--version")]
    if computer.system == "darwin":
        log = Item(
            "idevicesyslog",
            about=later("The device log reads a real iPhone with it."),
            fix=later("It is part of libimobiledevice."),
            command="brew install libimobiledevice",
            optional=True,
        )
        program = computer.which("idevicesyslog")
        items.append(_program(computer, log, program, "--version"))
    about = later(
        "For the network log and the log of a real iPhone. Cards run without them."
    )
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
