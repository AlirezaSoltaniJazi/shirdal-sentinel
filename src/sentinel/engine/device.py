"""Opens the app a card tests on a device, and closes everything again."""

import base64
import json
import shutil
import subprocess
import time
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sentinel.config import Settings
from sentinel.devices import (
    NEEDS_A_MAC,
    PHONE,
    find_tools,
    iphones,
    on_a_mac,
    ready_for_run,
)
from sentinel.engine.android import AndroidDriver
from sentinel.engine.app import AppDriver
from sentinel.engine.appium import (
    Appium,
    AppiumError,
    DeviceSession,
    on_this_computer,
    start_server,
    stop_server,
)
from sentinel.engine.ios import IosDriver
from sentinel.models import AppConfig, Card
from sentinel.platforms import Platform

NO_DEVICE = (
    "No Android device is connected. Start an emulator on the Devices page, or "
    "plug in a phone with USB debugging switched on, and check that 'adb "
    "devices' lists it."
)
NO_SIMULATOR = (
    "No iOS simulator is running. Start one on the Devices page, or name a "
    "device under Card settings or on the Settings page: a run starts the "
    "device it names."
)
NO_TEAM = (
    "A real iPhone needs your Apple developer team: the helper app that drives "
    "the phone is signed for it. Put the team's ten-character id on the "
    "Settings page, under Phones, tablets and emulators."
)
NO_APP = (
    "This card names no app. Give it one under Card settings: the package name "
    "of the app on Android, or its bundle id on iOS, such as com.example.shop."
)


# The folders an iOS app is given when it is installed, and counts on.
IOS_FOLDERS = ("Documents", "Library/Caches", "Library/Preferences", "tmp")
# What is written into a folder, and deleted again, to have it made.
_MARKER = ".sentinel"

# What iOS answers when it is asked to open an app it has not listed yet,
# which takes it a moment after an app was installed for the first time.
_NOT_LISTED = "Unknown application"
_LISTED_IN_S = 5  # how long an app that was just installed gets to be listed

# An app file written this way is one that comes with Sentinel: the demo app.
BUNDLED = "sentinel:"
DEMO_APPS = Path(__file__).resolve().parents[1] / "demo_app"


def app_file(name: str, root: Path) -> Path:
    """Where an app file is: in the project, or among Sentinel's own demo apps."""
    if name.startswith(BUNDLED):
        return DEMO_APPS / Path(name.removeprefix(BUNDLED)).name
    path = Path(name)
    return path if path.is_absolute() else root / path


@dataclass
class DeviceOpen:
    """An app that is open on a device, or why it could not be opened."""

    driver: AppDriver | None = None
    error: str | None = None
    device: str = ""  # the device the run uses, in words
    serial: str = ""  # what the system's tools call that device
    real: bool = False  # a phone, and no emulator or simulator


def running_simulators() -> list[dict[str, str]]:
    """The iOS simulators that are running: each with its ``udid`` and ``name``.

    Empty where there is no Xcode, and when none is running.
    """
    program = shutil.which("xcrun")
    if program is None:
        return []
    try:
        # A fixed program with a fixed list of arguments, and no shell.
        listed = subprocess.run(
            [program, "simctl", "list", "devices", "booted", "--json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            check=False,
        )
        devices = json.loads(listed.stdout or "{}").get("devices", {})
    except OSError, ValueError, subprocess.SubprocessError:
        return []
    return [
        {"udid": str(item.get("udid", "")), "name": str(item.get("name", ""))}
        for found in devices.values()
        for item in found
        if item.get("state") == "Booted"
    ]


def ios_capabilities(device: str, team: str = "") -> dict[str, Any]:
    """What Appium is asked for: a simulator or an iPhone, left as it is.

    With ``team``, the device is a real iPhone: the helper app that drives it
    is signed for that Apple developer team, which a simulator does not ask.
    """
    wanted: dict[str, Any] = {
        "platformName": "iOS",
        "appium:automationName": "XCUITest",
        "appium:udid": device,
        "appium:noReset": True,
        "appium:newCommandTimeout": 600,
        # The first session on a device builds the helper app that drives it,
        # which takes a few minutes.
        "appium:wdaLaunchTimeout": 480000,
        # A screen that keeps moving is read after a second, not after ten.
        "appium:waitForIdleTimeout": 1,
    }
    if team:
        wanted["appium:xcodeOrgId"] = team
        wanted["appium:xcodeSigningId"] = "Apple Development"
    else:
        # The simulator runs without its window; open Simulator to watch it.
        wanted["appium:isHeadless"] = True
    return wanted


def connected_iphones() -> list[dict[str, str]]:
    """The real iPhones that are ready: each with its ``udid`` and ``name``."""
    return [
        {"udid": phone.id, "name": phone.name}
        for phone in iphones(find_tools())
        if phone.running
    ]


def capabilities(app: AppConfig, device: str) -> dict[str, Any]:
    """What Appium is asked for: an Android device, left as it is."""
    wanted: dict[str, Any] = {
        "platformName": "Android",
        "appium:automationName": "UiAutomator2",
        # The app is opened by its name once the session is there, so a
        # session needs no app of its own and resets nothing by itself.
        "appium:noReset": True,
        "appium:newCommandTimeout": 600,
        "appium:disableWindowAnimation": True,
        # A screen that keeps moving is read after a second, not after ten.
        "appium:waitForIdleTimeout": 1000,
    }
    serial = (app.device or device).strip()
    if serial:
        wanted["appium:udid"] = serial
    return wanted


def lane_ports(lane: int, ios: bool) -> dict[str, Any]:
    """The ports of one lane of a run on several devices; none outside one.

    Two sessions open at once on one computer each need ports of their own
    for the helper that drives the device, or the second one takes the
    first one's (Appium's advice for parallel tests).
    """
    if lane <= 0:
        return {}
    if ios:
        return {
            "appium:wdaLocalPort": 8100 + lane,
            "appium:mjpegServerPort": 9100 + lane,
        }
    return {
        "appium:systemPort": 8200 + lane,
        "appium:mjpegServerPort": 9200 + lane,
        "appium:chromedriverPort": 9500 + lane,
    }


def why_not(error: AppiumError) -> str:
    """An Appium refusal, with a plain reason in front when it is a known one."""
    text = str(error)
    lowered = text.lower()
    if "could not find a connected android device" in lowered:
        return NO_DEVICE
    if "was not in the list of connected devices" in lowered:
        return f"{NO_DEVICE} ({text})"
    if "could not find a driver" in lowered or "driver to support" in lowered:
        name = "xcuitest" if "xcuitest" in lowered else "uiautomator2"
        system = "iOS" if name == "xcuitest" else "Android"
        return (
            f"Appium has no driver for {system}. Install it with "
            f"'appium driver install {name}'. ({text})"
        )
    return text


def _device_label(session: DeviceSession, system: str, name: str = "") -> str:
    """The device a session runs on: ``Pixel 9 · Android 16``."""
    seen = session.capabilities
    name = name or seen.get("deviceModel") or seen.get("deviceName") or ""
    name = name or f"{system} device"
    version = seen.get("platformVersion")
    return f"{name} · {system} {version}" if version else str(name)


class DeviceSessions:
    """Opens the app of a card on a device and closes it after the run.

    Appium is started when nothing answers at its address and the settings
    allow it; what this run started, this run stops.
    """

    def __init__(
        self, settings: Settings, card: Card, platform: Platform = Platform.ANDROID
    ) -> None:
        self._settings = settings
        self._card = card
        self._ios = platform is Platform.IOS
        self._stack = ExitStack()

    def _prepare(self, session: DeviceSession, app: AppConfig) -> str:
        """Install, empty and open the card's app. Returns what went wrong."""
        path: Path | None = None
        if app.file.strip():
            path = app_file(app.file.strip(), self._settings.root)
            if not path.exists():
                return f"The app file {app.file} is not there"
        # iOS has one sure way to make an app as it is after it was installed:
        # to install it. So with its file at hand, an app that is to start
        # empty is removed first, on a simulator and on an iPhone alike.
        anew = self._ios and app.clear and path is not None
        name = app.id.strip()
        try:
            if anew:
                self._remove(session, name)
            if path is not None:
                try:
                    self._install(session, app, path)
                except AppiumError as error:
                    if not anew:
                        raise
                    # The run cannot go on, and what it found on the device
                    # is gone as well: that is said.
                    raise AppiumError(
                        f"{error}. The app was removed first, to start empty, "
                        "and is no longer on the device"
                    ) from error
            if app.clear and not anew:
                self._empty(session, name)
        except AppiumError as error:
            return f"The app could not be made ready: {error}"
        return ""

    @staticmethod
    def _remove(session: DeviceSession, name: str) -> None:
        """Remove an iOS app with what it kept. An app that was not there is
        no problem; one that stays is, for installed over itself it would
        start with all it has. Appium only answers no to that, and raises
        nothing."""
        if session.mobile("removeApp", bundleId=name) is not False:
            return
        if session.mobile("isAppInstalled", bundleId=name):
            raise AppiumError(
                "the app could not be removed from the device, and installed "
                "over itself it would keep what it has"
            )

    def _empty(self, session: DeviceSession, name: str) -> None:
        """Delete what an app that is installed has kept."""
        if not self._ios:
            session.mobile("clearApp", appId=name)
            return
        # On a simulator this deletes the folders the app was given when it
        # was installed along with what is in them, and iOS makes only
        # Library anew: an app that keeps a file under Documents then stops
        # as it starts. A file written into a folder makes the folder.
        session.mobile("clearApp", bundleId=name)
        nothing = base64.b64encode(b"\n").decode()
        for folder in IOS_FOLDERS:
            marker = f"@{name}:data/{folder}/{_MARKER}"
            session.mobile("pushFile", remotePath=marker, payload=nothing)
            session.mobile("deleteFile", remotePath=marker)

    def _install(self, session: DeviceSession, app: AppConfig, path: Path) -> None:
        """Install an app file. A device refuses a build signed with another
        key than the one it has: that one is removed first, then."""
        if self._ios:
            session.mobile("installApp", app=str(path))
            return
        try:
            session.mobile("installApp", appPath=str(path))
        except AppiumError as error:
            if "INSTALL_FAILED_UPDATE_INCOMPATIBLE" not in str(error):
                raise
            session.mobile("removeApp", appId=app.id)
            session.mobile("installApp", appPath=str(path))

    def open(self) -> DeviceOpen:
        """Open the card's app; the driver, or the reason there is none."""
        app = self._card.app or AppConfig()
        if not app.id.strip():
            return DeviceOpen(error=NO_APP)
        session, found = self._reach(app)
        if session is None:
            return found
        problem = self._prepare(session, app)
        if problem:
            return DeviceOpen(error=problem, device=found.device)
        kind = IosDriver if self._ios else AndroidDriver
        driver: AppDriver = kind(session, app.id.strip())
        opened = driver.goto("")
        waited = 0
        while (
            not opened.success
            and app.file.strip()
            and _NOT_LISTED in (opened.error or "")
            and waited < _LISTED_IN_S
        ):
            time.sleep(1)
            waited += 1
            opened = driver.goto("")
        if not opened.success:
            return DeviceOpen(
                error=f"The app {app.id} did not open: {opened.error}",
                device=found.device,
            )
        found.driver = driver
        return found

    def attach(self, device: str = "") -> DeviceOpen:
        """Reach a device as it is: nothing is installed, emptied or opened.

        ``device`` names the device; empty: the one the settings name, or the
        one that is running.
        """
        session, found = self._reach(AppConfig(device=device))
        if session is not None:
            kind = IosDriver if self._ios else AndroidDriver
            found.driver = kind(session, "")
        return found

    def _reach(self, app: AppConfig) -> tuple[DeviceSession | None, DeviceOpen]:
        """A session on the device a card's app names, or the settings do.

        Returns the session with which device it is on; with no session, why.
        """
        mobile = self._settings.mobile
        server = Appium(mobile.appium_url)
        if not server.ready():
            if self._ios and not on_a_mac() and on_this_computer(mobile.appium_url):
                # No Appium started here could reach an iOS device: said in
                # place of how to install one. An Appium that answers, such
                # as one on a Mac, is used from any computer.
                return None, DeviceOpen(error=NEEDS_A_MAC)
            if not mobile.start_appium:
                return None, DeviceOpen(
                    error=f"Appium is not answering at {mobile.appium_url}. Start "
                    "it with 'appium', or let Sentinel start it (Settings)."
                )
            running, problem = start_server(mobile.appium_url)
            if running is None:
                return None, DeviceOpen(error=problem)
            self._stack.callback(stop_server, running)
        asked, name = capabilities(app, mobile.device), ""
        usual = (mobile.ios_device if self._ios else mobile.device).strip()
        # In a run on several devices, the lane's device wins over the card's.
        device = (usual if mobile.lane and usual else app.device or usual).strip()
        fresh, real = False, False
        if device:
            # A device that is named is started when it is off, and found by
            # its name as well as by what the system's tools call it.
            ready = ready_for_run(
                Platform.IOS if self._ios else Platform.ANDROID,
                device,
                log_dir=self._settings.data_dir / "devices",
            )
            if not ready.success:
                return None, DeviceOpen(error=ready.message)
            device, fresh = ready.serial, ready.fresh
            real = ready.kind == PHONE
            asked["appium:udid"] = device
        if self._ios:
            running = running_simulators()
            phones = [] if device or running else connected_iphones()
            if not device and not running and not phones:
                error = NO_SIMULATOR if on_a_mac() else NEEDS_A_MAC
                return None, DeviceOpen(error=error)
            # With no device named: the simulator that is running, and with
            # none running an iPhone that is plugged in.
            real = real or bool(phones)
            device = device or (running or phones)[0]["udid"]
            known = [*running, *phones]
            name = next((s["name"] for s in known if s["udid"] == device), "")
            if real and not mobile.ios_team.strip():
                return None, DeviceOpen(error=NO_TEAM, device=name)
            asked = ios_capabilities(device, mobile.ios_team.strip() if real else "")
        asked.update(lane_ports(mobile.lane, self._ios))
        try:
            session = self._session(server, asked, fresh)
        except AppiumError as error:
            return None, DeviceOpen(error=why_not(error))
        self._stack.callback(session.close)
        label = _device_label(session, "iOS" if self._ios else "Android", name)
        serial = str(asked.get("appium:udid") or session.capabilities.get("udid") or "")
        serial = serial or str(session.capabilities.get("deviceUDID") or "")
        return session, DeviceOpen(device=label, serial=serial, real=real)

    @staticmethod
    def _session(server: Appium, asked: dict[str, Any], fresh: bool) -> DeviceSession:
        """Open a session; on a device that just started, try a second time.

        A device that was switched on a moment ago can refuse its first
        session while its last services come up.
        """
        try:
            return DeviceSession.open(server, asked)
        except AppiumError:
            if not fresh:
                raise
            time.sleep(10)
            return DeviceSession.open(server, asked)

    def close(self) -> None:
        """End the session, and stop Appium if this run started it."""
        self._stack.close()
