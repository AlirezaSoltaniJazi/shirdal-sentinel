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
import sys
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sentinel.i18n import later
from sentinel.platforms import Platform
from sentinel.programs import decoded, left_running

RUNNING, STARTING, OFF = "running", "starting", "off"
# A device asked to switch off that the system's tools still list.
STOPPING = "stopping"
# A real device that is there but not ready: it waits for a yes on its own
# screen, or the computer knows it and cannot reach it now.
LOCKED, AWAY = "unauthorized", "away"
EMULATOR, SIMULATOR, PHONE = "emulator", "simulator", "phone"
USB, NETWORK = "usb", "network"
ALLOW_ON_PHONE = (
    "Allow USB debugging on the phone: the question is on its screen. Tick "
    "'Always allow from this computer'."
)
NOT_ANSWERING = "It does not answer. Unplug it and plug it in again."
PAIR_IPHONE = (
    "Unlock the iPhone and tap Trust when it asks about this computer, then "
    "press Pair."
)
DEVELOPER_MODE = (
    "Switch on Developer Mode on the iPhone: Settings, Privacy & Security, "
    "Developer Mode. It restarts once."
)
IPHONE_AWAY = (
    "This computer knows it, and cannot reach it now. Plug it in and unlock it."
)
WIFI_PORT = 5555
BOOT_WAIT_S = 240.0
NO_ANDROID_SDK = later(
    "The Android SDK was not found. Install Android Studio, or set ANDROID_HOME "
    "to the folder of the SDK."
)
NO_XCODE = (
    "Xcode was not found. Install Xcode from the App Store, open it once, and "
    "install an iOS simulator under Settings, Components."
)
# Said in place of NO_XCODE on Linux and Windows, where no Xcode can be installed.
NEEDS_A_MAC = (
    "iOS devices need a Mac: Xcode, which runs them, runs nowhere else. Cards "
    "for iOS can be written here, and run on a Mac or in CI on a macOS runner."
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
    link: str = ""  # how a real device is reached: by cable or over the network
    note: str = ""  # what a real device still needs before it takes a card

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
    kind: str = ""  # an emulator, a simulator or a phone, when that is known


@dataclass(frozen=True)
class Tools:
    """Where the programs are that know about devices; None for one not found."""

    adb: str | None = None
    emulator: str | None = None
    xcrun: str | None = None
    avd_home: Path | None = None


def on_a_mac() -> bool:
    """True on macOS, the only system Xcode and so iOS devices run on."""
    return sys.platform == "darwin"


def has_display() -> bool:
    """False on a Linux machine with no screen, where a window cannot open."""
    if not sys.platform.startswith("linux"):
        return True
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def no_xcode() -> str:
    """Why there is no Xcode: what to install on a Mac, and elsewhere that
    there is none to install."""
    return NO_XCODE if on_a_mac() else NEEDS_A_MAC


def run_program(command: list[str], timeout_s: float = 20.0) -> tuple[int, str]:
    """Run a program with a fixed list of arguments, and no shell."""
    try:
        done = subprocess.run(
            command, capture_output=True, timeout=timeout_s, check=False
        )
    except (OSError, subprocess.SubprocessError) as error:
        return 1, str(error)
    # Read as UTF-8 on every system: the name of an app or of a phone is
    # written in it, whatever the code page of this computer.
    return done.returncode, decoded(done.stdout) + decoded(done.stderr)


def start_reading(
    command: list[str],
    opener: Callable[..., Any] = subprocess.Popen,
    errors_too: bool = False,
    env: dict[str, str] | None = None,
) -> Any:
    """Start a program whose output is read line by line as it comes.

    ``errors_too`` puts what it writes about its own trouble among the lines.

    Raises:
        OSError: When the program cannot be started.
    """
    # A fixed program with a fixed list of arguments, and no shell.
    return opener(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT if errors_too else subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        env=env,
    )


def size_text(size: int) -> str:
    """``87 B``, ``2.4 kB`` or ``1.2 MB``."""
    if size < 1000:
        return f"{size} B"
    if size < 1_000_000:
        return f"{size / 1000:.1f} kB"
    return f"{size / 1_000_000:.1f} MB"


def stop_program(process: Any, wait_s: float = 5.0) -> None:
    """Stop a program that was started; one that has ended is left alone."""
    if process is None or process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=wait_s)
    except subprocess.TimeoutExpired:
        process.kill()


def follow_items(
    after: Callable[[int], list[Any]],
    running: Callable[[], bool],
    write: Callable[[Any], bool],
    seconds: float = 0,
    pause: Callable[[float], None] = time.sleep,
) -> list[Any]:
    """Hand what a reader takes in to ``write``, item by item, as it comes.

    ``after`` gives the items that came after the one with a number, and
    ``write`` says whether it wanted the item. It ends when the reader does,
    after ``seconds`` when given, or when a person presses Ctrl-C. Returns
    the items that were wanted.
    """
    seen, kept = 0, []
    deadline = time.monotonic() + seconds if seconds > 0 else None
    try:
        while True:
            for item in after(seen):
                seen = item.number
                if write(item):
                    kept.append(item)
            if not running() or (deadline and time.monotonic() >= deadline):
                break
            pause(0.25)
    except KeyboardInterrupt:
        pass
    return kept


def program_in(folder: Path, name: str) -> Path | None:
    """A program in a folder, by its name on any system: on Windows its file
    is ``adb.exe``. None when the folder has no such program."""
    for file in (name, f"{name}.exe"):
        if (folder / file).is_file():
            return folder / file
    return None


def sdk_folders(env: dict[str, str], home: Path) -> list[Path]:
    """Where the Android SDK can be: the folders the environment names, then
    the usual ones of macOS, Linux and Windows."""
    named = [env.get("ANDROID_HOME"), env.get("ANDROID_SDK_ROOT")]
    usual = [
        home / "Library" / "Android" / "sdk",
        home / "Android" / "Sdk",
        # Windows keeps it in the user's own data. LOCALAPPDATA names that
        # folder when it was moved away from its usual place.
        *(
            [Path(env["LOCALAPPDATA"]) / "Android" / "Sdk"]
            if env.get("LOCALAPPDATA")
            else []
        ),
        home / "AppData" / "Local" / "Android" / "Sdk",
    ]
    return [Path(folder) for folder in named if folder] + usual


def find_tools(
    env: dict[str, str] | None = None,
    home: Path | None = None,
    which: Callable[[str], str | None] | None = None,
) -> Tools:
    """Find the tools of the Android SDK and of Xcode on this computer."""
    env = dict(os.environ) if env is None else env
    home = home or Path.home()
    which = which or shutil.which
    adb, emulator = which("adb"), which("emulator")
    for sdk in sdk_folders(env, home):
        there = program_in(sdk / "platform-tools", "adb")
        adb = adb or (str(there) if there else None)
        there = program_in(sdk / "emulator", "emulator")
        emulator = emulator or (str(there) if there else None)
    named = env.get("ANDROID_AVD_HOME")
    user = Path(env["ANDROID_USER_HOME"]) if env.get("ANDROID_USER_HOME") else None
    avd_home = Path(named) if named else (user or home / ".android") / "avd"
    return Tools(adb, emulator, which("xcrun"), avd_home)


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


def over_network(serial: str) -> bool:
    """True for a device ``adb`` reaches over the network, by how it names it."""
    return ":" in serial or "._adb-tls-connect" in serial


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
        release = ready and _answer(
            tools, run, serial, "shell", "getprop", "ro.build.version.release"
        )
        waiting = {"unauthorized": (LOCKED, ALLOW_ON_PHONE)}
        now, note = waiting.get(state, (now, "" if ready else NOT_ANSWERING))
        listed[serial] = Device(
            platform=Platform.ANDROID,
            kind=PHONE,
            id=serial,
            name=model or serial,
            system=f"Android {release}" if release else "Android",
            state=now if ready or state == "unauthorized" else AWAY,
            serial=serial,
            model=model,
            link=NETWORK if over_network(serial) else USB,
            note=note,
        )
    return Listing(devices=_ordered(list(listed.values())))


def ios_devices(tools: Tools, run: Run = run_program) -> Listing:
    """Every iOS simulator of this computer."""
    if tools.xcrun is None:
        return Listing(problem=no_xcode())
    code, output = run([tools.xcrun, "simctl", "list", "devices", "--json"], 30)
    try:
        listed = json.loads(output if code == 0 else "{}").get("devices", {})
    except ValueError:
        listed = {}
    if code != 0 or not isinstance(listed, dict):
        return Listing(problem=f"{NO_XCODE} ({output.strip()[:200]})")
    states = {"Booted": RUNNING, "Booting": STARTING, "Shutting Down": STOPPING}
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
    return Listing(devices=_ordered(iphones(tools, run) + found))


def _part(device: dict[str, object], old: str, new: str) -> dict[str, object]:
    """One group of facts about a device, under its old name or its new one."""
    properties = device.get("properties")
    found = device.get(old) or (
        properties.get(new) if isinstance(properties, dict) else None
    )
    return found if isinstance(found, dict) else {}


def _iphone(device: dict[str, object]) -> Device | None:
    """A real iPhone or iPad as Xcode describes it; None for a simulator."""
    hardware = _part(device, "hardwareProperties", "hardware")
    about = _part(device, "deviceProperties", "device")
    reached = _part(device, "connectionProperties", "connection")
    if hardware.get("reality") != "physical" or hardware.get("platform") != "iOS":
        return None
    state, note = RUNNING, ""
    if reached.get("tunnelState") == "unavailable":
        state, note = AWAY, IPHONE_AWAY
    elif reached.get("pairingState") != "paired":
        state, note = LOCKED, PAIR_IPHONE
    elif about.get("developerModeStatus") == "disabled":
        state, note = LOCKED, DEVELOPER_MODE
    udid = str(hardware.get("udid") or device.get("identifier") or "")
    version = str(about.get("osVersionNumber") or "")
    wired = reached.get("transportType") == "wired"
    return Device(
        platform=Platform.IOS,
        kind=PHONE,
        id=udid,
        name=str(about.get("name") or hardware.get("marketingName") or udid),
        system=f"iOS {version}".strip(),
        state=state,
        serial=udid,
        model=str(hardware.get("marketingName") or hardware.get("deviceType") or ""),
        link=USB if wired else NETWORK,
        note=note,
    )


def iphones(tools: Tools, run: Run = run_program) -> list[Device]:
    """The real iPhones and iPads this computer knows, plugged in or not.

    Xcode writes what it knows to a file, so it is given one to write.
    """
    if tools.xcrun is None:
        return []
    with tempfile.TemporaryDirectory() as folder:
        written = Path(folder) / "devices.json"
        command = [tools.xcrun, "devicectl", "list", "devices"]
        code, _ = run([*command, "--json-output", str(written)], 30)
        try:
            listed = json.loads(written.read_text(encoding="utf-8"))
        except OSError, ValueError:
            return []
    found = listed.get("result", {}).get("devices", []) if code == 0 else []
    return [phone for phone in map(_iphone, found) if phone is not None]


def _number(system: str) -> tuple[int, ...]:
    return tuple(int(part) for part in re.findall(r"\d+", system))


def _ordered(devices: list[Device]) -> list[Device]:
    """Running devices first, then the newest system, then by name."""
    # Phones before tablets, then by name.
    newest = sorted(devices, key=lambda device: ("iPad" in device.name, device.name))
    newest.sort(key=lambda device: _number(device.system), reverse=True)
    rank = {RUNNING: 0, STARTING: 1, STOPPING: 1, OFF: 4}
    # A real device comes before the ones that are only on this computer.
    return sorted(
        newest,
        key=lambda device: (rank.get(device.state, 2), device.kind != PHONE),
    )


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
            mark = {RUNNING: "●", STARTING: "◐", STOPPING: "◐"}.get(device.state, "○")
            parts = [f"{device.state:<8}", device.name, device.system, device.kind]
            where = device.serial if device.platform is Platform.ANDROID else ""
            shown = device.id if device.kind == SIMULATOR else where
            lines.append(
                f"  {mark} " + "  ".join(parts) + (f"  [{shown}]" if shown else "")
            )
            if device.note:
                lines.append(f"      {device.note}")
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
    written = None
    try:
        written = None if log is None else log.open("ab")
        # A fixed program with a fixed list of arguments, and no shell. It is
        # left running on purpose: a device outlives the page that started it.
        subprocess.Popen(  # pylint: disable=consider-using-with
            command,
            stdout=subprocess.DEVNULL if written is None else written,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            **left_running(),
        )
    except OSError as error:
        return str(error)
    finally:
        # The program holds the file itself now: kept open here too, one
        # more would stay open with every device that is started.
        if written is not None:
            written.close()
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
        # With no screen to open a window on, an emulator asked for one ends
        # at once: it is started without.
        window = window and has_display()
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


@dataclass(frozen=True)
class Nearby:
    """A phone that offers itself on the network for debugging."""

    name: str
    address: str
    pairing: bool  # True: it waits to be paired with a code first


_ADDRESS = re.compile(r"^[\w.\-\[\]:]+:\d{2,5}$")
_OWN_ADDRESS = re.compile(r"\bsrc (\d+\.\d+\.\d+\.\d+)")


def address_problem(address: str) -> str:
    """Why a text is not the address of a phone; empty when it is one."""
    if _ADDRESS.match(address.strip()):
        return ""
    return (
        "An address is the phone's IP address and a port, such as "
        "192.168.1.23:37199. The phone shows it under Wireless debugging."
    )


def _said(tools: Tools, run: Run, *command: str) -> tuple[bool, str]:
    """Run an adb command that reports in words, and whether it failed."""
    if tools.adb is None:
        return False, NO_ANDROID_SDK
    code, output = run([tools.adb, *command], 30)
    text = " ".join(output.split())
    bad = ("failed", "cannot", "error", "unable", "refused", "no such")
    return code == 0 and not any(word in text.lower() for word in bad), text


def nearby(tools: Tools, run: Run = run_program) -> list[Nearby]:
    """The phones on the network that have wireless debugging switched on."""
    if tools.adb is None:
        return []
    code, output = run([tools.adb, "mdns", "services"], 15)
    found: dict[str, Nearby] = {}
    for line in output.splitlines() if code == 0 else []:
        parts = line.split()
        if len(parts) != 3 or "_adb-tls-" not in parts[1]:
            continue
        pairing = "pairing" in parts[1]
        # A phone that can be connected to needs no pairing any more.
        if parts[0] not in found or not pairing:
            found[parts[0]] = Nearby(parts[0], parts[2], pairing)
    return list(found.values())


def pair(tools: Tools, address: str, code: str, run: Run = run_program) -> Done:
    """Pair with a phone that shows a pairing code under Wireless debugging."""
    problem = address_problem(address)
    if problem or not code.strip().isdigit():
        return Done(
            False, problem or "The pairing code is the six digits the phone shows."
        )
    worked, said = _said(tools, run, "pair", address.strip(), code.strip())
    if worked and "paired" in said.lower():
        return Done(
            message=f"Paired with {address.strip()}. Now connect to the "
            "address the phone shows under Wireless debugging."
        )
    return Done(False, f"Pairing did not work: {said or 'no answer'}")


def connect(tools: Tools, address: str, run: Run = run_program) -> Done:
    """Connect to a phone over the network, by the address it shows."""
    problem = address_problem(address)
    if problem:
        return Done(False, problem)
    worked, said = _said(tools, run, "connect", address.strip())
    if worked and "connected to" in said.lower():
        return Done(message=f"Connected to {address.strip()}", serial=address.strip())
    return Done(False, f"Could not connect to {address.strip()}: {said or 'no answer'}")


def disconnect(tools: Tools, address: str, run: Run = run_program) -> Done:
    """Let go of a phone that was connected over the network."""
    worked, said = _said(tools, run, "disconnect", address.strip())
    if worked:
        return Done(message=f"Disconnected {address.strip()}")
    return Done(False, f"Could not disconnect {address.strip()}: {said}")


def to_network(
    device: Device,
    tools: Tools,
    run: Run = run_program,
    pause: Callable[[float], None] = time.sleep,
) -> Done:
    """Go on with a phone that is plugged in over Wi-Fi, so the cable can go.

    The phone is asked for its address on the network and told to listen
    there; then it is connected to like any phone on the network.
    """
    if device.kind != PHONE or device.link != USB or not device.running:
        return Done(False, f"{device.name} must be plugged in and running for this")
    route = _answer(tools, run, device.serial, "shell", "ip", "route")
    found = _OWN_ADDRESS.search(route)
    if found is None:
        return Done(False, f"{device.name} is not on a Wi-Fi network")
    worked, said = _said(tools, run, "-s", device.serial, "tcpip", str(WIFI_PORT))
    if not worked:
        return Done(False, f"{device.name} did not switch to the network: {said}")
    pause(2.0)  # the phone restarts the part that listens
    return connect(tools, f"{found.group(1)}:{WIFI_PORT}", run)


def pair_iphone(device: Device, tools: Tools, run: Run = run_program) -> Done:
    """Pair this computer with an iPhone that asked whether to trust it."""
    if tools.xcrun is None:
        return Done(False, no_xcode())
    command = [tools.xcrun, "devicectl", "manage", "pair", "--device", device.id]
    code, output = run(command, 60)
    if code == 0:
        return Done(message=f"Paired with {device.name}")
    return Done(False, f"Pairing did not work: {' '.join(output.split())[-300:]}")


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
        return Done(serial=device.serial, kind=device.kind)
    if device.kind == PHONE:
        # A real device is not switched on from here: it says what it needs.
        return Done(False, f"{device.name} is not ready. {device.note}".strip())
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
