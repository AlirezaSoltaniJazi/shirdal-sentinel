"""The devices of this computer: Android emulators, iOS simulators and phones.

One place knows which devices there are, which of them are running, and how
one is started and stopped. The Devices page, the command line and the runs
all ask here. It talks to the tools the systems bring themselves: ``adb`` and
``emulator`` of the Android SDK, and ``xcrun simctl`` of Xcode.
"""

import json
import os
import re
import shutil
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from sentinel.platforms import Platform

RUNNING, STARTING, OFF = "running", "starting", "off"
EMULATOR, SIMULATOR, PHONE = "emulator", "simulator", "phone"
BOOT_WAIT_S = 240.0
NO_ANDROID_SDK = (
    "The Android SDK was not found. Install Android Studio, or set ANDROID_HOME "
    "to the folder of the SDK."
)
NO_XCODE = (
    "Xcode was not found. Install Xcode from the App Store, open it once, and "
    "install an iOS simulator under Settings, Components."
)
# The Android version of each API level, for the levels still in use.
_ANDROID: dict[int, str] = {
    36: "16",
    35: "15",
    34: "14",
    33: "13",
    32: "12L",
    31: "12",
    30: "11",
    29: "10",
    28: "9",
    27: "8.1",
    26: "8.0",
    25: "7.1",
    24: "7.0",
    23: "6.0",
}
_API = re.compile(r"android-(\d+)")
_RUNTIME = re.compile(r"SimRuntime\.iOS-([\d-]+)$")

# Runs a program and gives back its exit code and what it printed.
Run = Callable[[list[str], float], tuple[int, str]]


@dataclass(frozen=True)
class Device:
    """One device a card can run on."""

    platform: Platform
    kind: str  # an emulator, a simulator or a phone
    # What starts it and what a setting names it by: the name of an Android
    # emulator, the id of an iOS simulator, the serial number of a phone.
    id: str
    name: str
    system: str = ""  # "Android 16", "iOS 26.5"
    state: str = OFF
    # What the system's tools call it while it runs: ``emulator-5554``.
    serial: str = ""
    model: str = ""

    @property
    def running(self) -> bool:
        """True when a card could run on it right now."""
        return self.state == RUNNING


@dataclass
class Listing:
    """The devices of one platform, or why they cannot be listed."""

    devices: list[Device] = field(default_factory=list)
    problem: str = ""


@dataclass
class Done:
    """What starting or stopping a device came to."""

    success: bool = True
    message: str = ""
    serial: str = ""  # of the device that is now running
    fresh: bool = False  # it was started just now, for this


@dataclass(frozen=True)
class Tools:
    """Where the programs are that know about devices; None for one not found."""

    adb: str | None = None
    emulator: str | None = None
    xcrun: str | None = None
    avd_home: Path | None = None


def run_program(command: list[str], timeout_s: float = 20.0) -> tuple[int, str]:
    """Run a program with a fixed list of arguments, and no shell."""
    try:
        done = subprocess.run(
            command, capture_output=True, text=True, timeout=timeout_s, check=False
        )
    except (OSError, subprocess.SubprocessError) as error:
        return 1, str(error)
    return done.returncode, (done.stdout or "") + (done.stderr or "")


def _sdk_folders(env: dict[str, str], home: Path) -> list[Path]:
    named = [env.get("ANDROID_HOME"), env.get("ANDROID_SDK_ROOT")]
    usual = [home / "Library" / "Android" / "sdk", home / "Android" / "Sdk"]
    return [Path(folder) for folder in named if folder] + usual


def find_tools(env: dict[str, str] | None = None, home: Path | None = None) -> Tools:
    """Find the tools of the Android SDK and of Xcode on this computer."""
    env = dict(os.environ) if env is None else env
    home = home or Path.home()
    adb, emulator = shutil.which("adb"), shutil.which("emulator")
    for sdk in _sdk_folders(env, home):
        places = (sdk / "platform-tools" / "adb", sdk / "emulator" / "emulator")
        adb = adb or (str(places[0]) if places[0].is_file() else None)
        emulator = emulator or (str(places[1]) if places[1].is_file() else None)
    named = env.get("ANDROID_AVD_HOME")
    user = Path(env["ANDROID_USER_HOME"]) if env.get("ANDROID_USER_HOME") else None
    avd_home = Path(named) if named else (user or home / ".android") / "avd"
    return Tools(adb, emulator, shutil.which("xcrun"), avd_home)


def android_version(target: str) -> str:
    """``Android 16`` for the target ``android-36.1`` of an emulator."""
    found = _API.search(target)
    if not found:
        return "Android"
    version = _ANDROID.get(int(found.group(1)))
    return f"Android {version}" if version else f"Android (API {found.group(1)})"


def _settings_of(path: Path) -> dict[str, str]:
    """The ``name=value`` lines of one of the emulator's own files."""
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return {}
    pairs = (line.partition("=") for line in lines if "=" in line)
    return {name.strip(): value.strip() for name, _, value in pairs}


def emulators(avd_home: Path | None) -> list[Device]:
    """The Android emulators that were made on this computer, running or not."""
    if avd_home is None or not avd_home.is_dir():
        return []
    found = []
    for entry in sorted(avd_home.glob("*.ini")):
        folder = _settings_of(entry).get("path") or str(entry.with_suffix(".avd"))
        about = _settings_of(Path(folder) / "config.ini")
        target = about.get("target") or _settings_of(entry).get("target", "")
        found.append(
            Device(
                platform=Platform.ANDROID,
                kind=EMULATOR,
                id=entry.stem,
                name=about.get("avd.ini.displayname") or entry.stem,
                system=android_version(target or about.get("image.sysdir.1", "")),
                model=about.get("hw.device.name", ""),
            )
        )
    return found


def _connected(tools: Tools, run: Run) -> list[tuple[str, str, str]]:
    """What ``adb`` sees: each serial number with its state and its model."""
    if tools.adb is None:
        return []
    code, output = run([tools.adb, "devices", "-l"], 15)
    seen = []
    for line in output.splitlines()[1:] if code == 0 else []:
        parts = line.split()
        if len(parts) < 2 or parts[0].startswith("*"):
            continue
        model = next((p[6:] for p in parts if p.startswith("model:")), "")
        seen.append((parts[0], parts[1], model.replace("_", " ")))
    return seen


def _answer(tools: Tools, run: Run, serial: str, *command: str) -> str:
    """What one command on a running Android device prints, on one line."""
    code, output = run([str(tools.adb), "-s", serial, *command], 10)
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    return lines[0] if code == 0 and lines else ""


def android_devices(tools: Tools, run: Run = run_program) -> Listing:
    """Every Android emulator of this computer, and every device ``adb`` sees."""
    if tools.adb is None and tools.emulator is None:
        return Listing(problem=NO_ANDROID_SDK)
    known = {device.id: device for device in emulators(tools.avd_home)}
    listed: dict[str, Device] = dict(known)
    for serial, state, model in _connected(tools, run):
        ready = state == "device"
        booted = (
            ready
            and _answer(tools, run, serial, "shell", "getprop", "sys.boot_completed")
            == "1"
        )
        now = RUNNING if booted else (STARTING if state != "unauthorized" else state)
        if serial.startswith("emulator-"):
            name = _answer(tools, run, serial, "emu", "avd", "name") or serial
            base = known.get(name) or Device(Platform.ANDROID, EMULATOR, name, name)
            listed[name] = Device(
                base.platform, EMULATOR, base.id, base.name, base.system, now, serial
            )
            continue
        release = _answer(
            tools, run, serial, "shell", "getprop", "ro.build.version.release"
        )
        listed[serial] = Device(
            platform=Platform.ANDROID,
            kind=PHONE,
            id=serial,
            name=model or serial,
            system=f"Android {release}" if release else "Android",
            state=now,
            serial=serial,
            model=model,
        )
    return Listing(devices=_ordered(list(listed.values())))


def ios_devices(tools: Tools, run: Run = run_program) -> Listing:
    """Every iOS simulator of this computer."""
    if tools.xcrun is None:
        return Listing(problem=NO_XCODE)
    code, output = run([tools.xcrun, "simctl", "list", "devices", "--json"], 30)
    try:
        listed = json.loads(output if code == 0 else "{}").get("devices", {})
    except ValueError:
        listed = {}
    if code != 0 or not isinstance(listed, dict):
        return Listing(problem=f"{NO_XCODE} ({output.strip()[:200]})")
    states = {"Booted": RUNNING, "Booting": STARTING}
    found = []
    for runtime, devices in listed.items():
        version = _RUNTIME.search(runtime)
        if version is None:
            continue  # a watch or a television: no iPhone, no iPad
        for item in devices:
            if not item.get("isAvailable", True):
                continue
            found.append(
                Device(
                    platform=Platform.IOS,
                    kind=SIMULATOR,
                    id=str(item.get("udid", "")),
                    name=str(item.get("name", "")),
                    system=f"iOS {version.group(1).replace('-', '.')}",
                    state=states.get(str(item.get("state")), OFF),
                    serial=str(item.get("udid", "")),
                    model=str(item.get("name", "")),
                )
            )
    return Listing(devices=_ordered(found))


def _number(system: str) -> tuple[int, ...]:
    return tuple(int(part) for part in re.findall(r"\d+", system))


def _ordered(devices: list[Device]) -> list[Device]:
    """Running devices first, then the newest system, then by name."""
    # Phones before tablets, then by name.
    newest = sorted(devices, key=lambda device: ("iPad" in device.name, device.name))
    newest.sort(key=lambda device: _number(device.system), reverse=True)
    rank = {RUNNING: 0, STARTING: 1, OFF: 3}
    return sorted(newest, key=lambda device: rank.get(device.state, 2))


def list_devices(
    tools: Tools | None = None, run: Run = run_program
) -> dict[Platform, Listing]:
    """The devices of every platform that runs in an app."""
    tools = tools or find_tools()
    return {
        Platform.ANDROID: android_devices(tools, run),
        Platform.IOS: ios_devices(tools, run),
    }


def format_listing(found: dict[Platform, Listing]) -> str:
    """The devices as lines for a terminal: state, name, system and id."""
    titles = {Platform.ANDROID: "Android", Platform.IOS: "iOS"}
    lines: list[str] = []
    for platform, listing in found.items():
        lines.append(f"{titles[platform]}:")
        if listing.problem:
            lines.append(f"  {listing.problem}")
        elif not listing.devices:
            lines.append("  none")
        for device in listing.devices:
            mark = {RUNNING: "●", STARTING: "◐"}.get(device.state, "○")
            parts = [f"{device.state:<8}", device.name, device.system, device.kind]
            where = device.serial if device.platform is Platform.ANDROID else ""
            shown = device.id if device.kind == SIMULATOR else where
            lines.append(
                f"  {mark} " + "  ".join(parts) + (f"  [{shown}]" if shown else "")
            )
    return "\n".join(lines)


def find(devices: list[Device], wanted: str) -> Device | None:
    """The device a person means: by its id, its serial number or its name."""
    asked = wanted.strip()
    for device in devices:
        if asked in (device.id, device.serial):
            return device
    named = [device for device in devices if device.name.lower() == asked.lower()]
    # A name that several simulators share means the one that is running,
    # else the one with the newest system: the first of the list.
    return named[0] if named else None


def _launch(command: list[str], log: Path | None) -> str:
    """Start a program that goes on by itself; returns why it did not start."""
    try:
        output = subprocess.DEVNULL if log is None else log.open("ab")
        # A fixed program with a fixed list of arguments, and no shell. It is
        # left running on purpose: a device outlives the page that started it.
        subprocess.Popen(  # pylint: disable=consider-using-with
            command,
            stdout=output,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError as error:
        return str(error)
    return ""


def start(
    device: Device,
    tools: Tools,
    window: bool = True,
    log_dir: Path | None = None,
    run: Run = run_program,
) -> Done:
    """Start a device that is off. It is started, not waited for."""
    if device.state != OFF:
        return Done(message=f"{device.name} is already {device.state}")
    if device.kind == SIMULATOR and tools.xcrun:
        code, output = run([tools.xcrun, "simctl", "boot", device.id], 120)
        if code != 0 and "current state: Booted" not in output:
            return Done(False, f"{device.name} did not start: {output.strip()}")
        if window:
            # The window is a program of its own, and optional: a simulator
            # runs, and takes cards, without it.
            run(["/usr/bin/open", "-a", "Simulator"], 20)
        return Done(message=f"{device.name} is starting", serial=device.id)
    if device.kind == EMULATOR and tools.emulator:
        if log_dir is not None:
            log_dir.mkdir(parents=True, exist_ok=True)
        log = log_dir / f"emulator-{device.id}.log" if log_dir else None
        command = [tools.emulator, "-avd", device.id]
        problem = _launch(command + ([] if window else ["-no-window"]), log)
        if problem:
            return Done(False, f"{device.name} did not start: {problem}")
        return Done(message=f"{device.name} is starting")
    return Done(False, f"{device.name} cannot be started from here")


def stop(device: Device, tools: Tools, run: Run = run_program) -> Done:
    """Switch off an emulator or a simulator that is running."""
    if device.state == OFF:
        return Done(message=f"{device.name} is already off")
    if device.kind == SIMULATOR and tools.xcrun:
        code, output = run([tools.xcrun, "simctl", "shutdown", device.id], 60)
    elif device.kind == EMULATOR and tools.adb and device.serial:
        code, output = run([tools.adb, "-s", device.serial, "emu", "kill"], 30)
    else:
        return Done(False, f"{device.name} cannot be switched off from here")
    if code != 0:
        return Done(False, f"{device.name} did not stop: {output.strip()}")
    return Done(message=f"{device.name} is switched off")


def wait_until_running(
    device: Device,
    tools: Tools,
    patience_s: float = BOOT_WAIT_S,
    run: Run = run_program,
    pause: Callable[[float], None] = time.sleep,
) -> Done:
    """Wait until a device that was started takes cards."""
    deadline = time.monotonic() + patience_s
    while True:
        listing = (
            ios_devices(tools, run)
            if device.platform is Platform.IOS
            else android_devices(tools, run)
        )
        now = find(listing.devices, device.id)
        if now is not None and now.running:
            return Done(message=f"{now.name} is running", serial=now.serial)
        if time.monotonic() >= deadline:
            return Done(False, f"{device.name} was not running after {patience_s:g} s")
        pause(2.0)


def ready_for_run(
    platform: Platform,
    wanted: str,
    tools: Tools | None = None,
    run: Run = run_program,
    log_dir: Path | None = None,
) -> Done:
    """The device a run asked for, started if it was off.

    ``wanted`` is what a card or the settings name: an emulator by its name, a
    simulator by its id or its name, a phone by its serial number. Returns the
    serial number to run on, or why there is none. Something that names no
    device known here is passed on as it is: it may be one only Appium knows.
    """
    tools = tools or find_tools()
    listing = (
        ios_devices(tools, run)
        if platform is Platform.IOS
        else android_devices(tools, run)
    )
    device = find(listing.devices, wanted)
    if device is None:
        return Done(serial=wanted.strip())
    if device.running:
        return Done(serial=device.serial)
    if device.state == OFF:
        started = start(device, tools, window=True, log_dir=log_dir, run=run)
        if not started.success:
            return started
    ready = wait_until_running(device, tools, run=run)
    if ready.success and platform is Platform.ANDROID:
        settle(tools, ready.serial, run)
    ready.fresh = True
    return ready


def settle(
    tools: Tools,
    serial: str,
    run: Run = run_program,
    pause: Callable[[float], None] = time.sleep,
    patience_s: float = 90.0,
) -> bool:
    """Wait until an Android device that just started can take an app.

    A device says it has started some seconds before its own services are
    all up. It is usable once it can say where its system package is.
    """
    deadline = time.monotonic() + patience_s
    while time.monotonic() < deadline:
        if _answer(tools, run, serial, "shell", "pm", "path", "android").startswith(
            "package:"
        ):
            pause(12.0)  # the home screen and the last services
            return True
        pause(2.0)
    return False
