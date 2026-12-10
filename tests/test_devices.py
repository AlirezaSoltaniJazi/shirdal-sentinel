"""Devices: which there are, which are running, and starting and stopping them."""

import json
from pathlib import Path
from typing import Any

import pytest
from android_fake import PACKAGE, FakeShop, fake_appium

from sentinel import devices
from sentinel.cli import main
from sentinel.config import MobileSettings, load_settings
from sentinel.devices import (
    ALLOW_ON_PHONE,
    AWAY,
    DEVELOPER_MODE,
    EMULATOR,
    IPHONE_AWAY,
    LOCKED,
    NETWORK,
    NO_ANDROID_SDK,
    NOT_ANSWERING,
    PAIR_IPHONE,
    USB,
    NEEDS_A_MAC,
    NO_XCODE,
    OFF,
    PHONE,
    RUNNING,
    SIMULATOR,
    STARTING,
    STOPPING,
    Device,
    Done,
    Listing,
    Tools,
)
from sentinel.engine import device as opener
from sentinel.engine.android import AndroidDriver
from sentinel.engine.device import DeviceSessions
from sentinel.models import AppConfig, Card, Locator, Strategy
from sentinel.platforms import Platform
from sentinel.engine.device import NO_TEAM, ios_capabilities
from sentinel.ui.components.device_connect import STEPS, nearby_note
from sentinel.ui.devices_view import (
    DISCONNECT,
    PAIR,
    RUNNING_GROUP,
    START,
    STOP,
    TO_WIFI,
    about,
    action_of,
    as_starting,
    as_stopping,
    groups,
    is_chosen,
    matching,
    setting_of,
    still_going,
    summary,
)

ADB, EMU, XCRUN = "/sdk/platform-tools/adb", "/sdk/emulator/emulator", "/usr/bin/xcrun"
SIMULATORS = {
    "devices": {
        "com.apple.CoreSimulator.SimRuntime.iOS-18-6": [
            {"udid": "OLD-1", "name": "iPhone 16", "state": "Shutdown"},
        ],
        "com.apple.CoreSimulator.SimRuntime.iOS-26-5": [
            {"udid": "PAD-1", "name": "iPad Air", "state": "Shutdown"},
            {"udid": "SIM-1", "name": "iPhone 17", "state": "Booted"},
            {"udid": "SIM-2", "name": "iPhone 17 Pro", "state": "Shutdown"},
            {"udid": "GONE", "name": "iPhone 9", "isAvailable": False},
        ],
        "com.apple.CoreSimulator.SimRuntime.watchOS-11-0": [
            {"udid": "WATCH", "name": "Apple Watch", "state": "Shutdown"},
        ],
    }
}


def _avds(home: Path) -> Path:
    """A folder of two emulators, as Android Studio leaves it."""
    folder = home / ".android" / "avd"
    for name, target, shown, model in (
        ("Pixel_9", "android-36.1", "Pixel 9", "pixel_9"),
        ("Old_phone", "android-29", "", "pixel_2"),
    ):
        own = folder / f"{name}.avd"
        own.mkdir(parents=True)
        (folder / f"{name}.ini").write_text(
            f"avd.ini.encoding=UTF-8\npath={own}\ntarget={target}\n", encoding="utf-8"
        )
        lines = [f"hw.device.name={model}", f"target={target}"]
        lines += [f"avd.ini.displayname={shown}"] if shown else []
        (own / "config.ini").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return folder


class FakeTools:
    """Stands in for adb and simctl: answers from what a test set up."""

    def __init__(self) -> None:
        self.connected: dict[str, tuple[str, str]] = {}  # serial: (state, model)
        self.avd_of: dict[str, str] = {}
        self.booted: set[str] = set()
        self.release = "16"
        self.simulators = json.loads(json.dumps(SIMULATORS))
        self.asked: list[list[str]] = []
        self.usable_after = 0  # how often "pm path" fails first
        self.iphones: list[dict[str, Any]] = []  # what Xcode knows of real ones
        self.mdns = ""  # what adb found on the network
        self.wifi_address = "192.168.1.23"  # of a phone that is plugged in
        self.pairing_code = "123456"

    def run(self, command: list[str], timeout_s: float = 20) -> tuple[int, str]:
        """Answer one command line."""
        del timeout_s
        self.asked.append(command)
        if command[:3] == [XCRUN, "simctl", "list"]:
            return 0, json.dumps(self.simulators)
        if command[:4] == [XCRUN, "devicectl", "list", "devices"]:
            Path(command[-1]).write_text(
                json.dumps({"result": {"devices": self.iphones}}), encoding="utf-8"
            )
            return 0, ""
        if command[:4] == [XCRUN, "devicectl", "manage", "pair"]:
            known = [
                p
                for p in self.iphones
                if p["hardwareProperties"]["udid"] == command[-1]
            ]
            for phone in known:
                phone["connectionProperties"]["pairingState"] = "paired"
            return (0, "") if known else (1, "ERROR: no such device")
        if command[:2] == [ADB, "mdns"]:
            return 0, "List of discovered mdns services\n" + self.mdns
        if command[:2] == [ADB, "connect"]:
            address = command[2]
            if address.endswith(":99"):
                return 0, f"failed to connect to '{address}': Connection refused\n"
            self.connected[address] = ("device", "Pixel_8")
            self.booted.add(address)
            return 0, f"connected to {address}\n"
        if command[:2] == [ADB, "disconnect"]:
            if self.connected.pop(command[2], None) is None:
                return 1, f"error: no such device '{command[2]}'\n"
            return 0, f"disconnected {command[2]}\n"
        if command[:2] == [ADB, "pair"]:
            if command[3] != self.pairing_code:
                return 1, "Failed: Wrong password or connection was dropped.\n"
            return 0, f"Successfully paired to {command[2]} [guid=adb-R58-x]\n"
        if command[:3] in ([XCRUN, "simctl", "boot"], [XCRUN, "simctl", "shutdown"]):
            state = "Booted" if command[2] == "boot" else "Shutdown"
            for listed in self.simulators["devices"].values():
                for item in listed:
                    if item["udid"] == command[3]:
                        item["state"] = state
                        return 0, ""
            return 1, "Invalid device"
        if command[:2] == [ADB, "devices"]:
            lines = ["List of devices attached"] + [
                f"{serial}  {state} product:x model:{model} device:y"
                for serial, (state, model) in self.connected.items()
            ]
            return 0, "\n".join(lines) + "\n"
        if command[:2] == [ADB, "-s"]:
            serial, rest = command[2], command[3:]
            if rest == ["emu", "avd", "name"]:
                return 0, f"{self.avd_of.get(serial, '')}\nOK\n"
            if rest == ["emu", "kill"]:
                self.connected.pop(serial, None)
                return 0, "OK: killing emulator, bye bye\n"
            if rest[-1] == "sys.boot_completed":
                return 0, "1\n" if serial in self.booted else "\n"
            if rest[-1] == "ro.build.version.release":
                return 0, f"{self.release}\n"
            if rest == ["shell", "ip", "route"]:
                if not self.wifi_address:
                    return 0, ""
                return 0, (
                    f"192.168.1.0/24 dev wlan0 proto kernel scope link src "
                    f"{self.wifi_address}\n"
                )
            if rest[:1] == ["tcpip"]:
                return 0, f"restarting in TCP mode port: {rest[1]}\n"
            if rest[:3] == ["shell", "pm", "path"]:
                self.usable_after -= 1
                return 0, (
                    "package:/system/framework/framework-res.apk\n"
                    if self.usable_after < 0
                    else ""
                )
        return 0, ""


@pytest.fixture
def fake() -> FakeTools:
    """The system's tools, as a test wants them to answer."""
    return FakeTools()


@pytest.fixture
def tools(tmp_path: Path) -> Tools:
    """Where the tools are, with two emulators made."""
    return Tools(ADB, EMU, XCRUN, _avds(tmp_path))


def _ids(listing: Listing) -> list[tuple[str, str]]:
    return [(device.id, device.state) for device in listing.devices]


class TestFindingTheTools:
    def test_the_sdk_is_found_by_its_setting_or_in_its_usual_place(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(devices.shutil, "which", lambda name: None)
        assert devices.find_tools({}, tmp_path) == Tools(
            None, None, None, tmp_path / ".android" / "avd"
        )
        sdk = tmp_path / "Library" / "Android" / "sdk"
        for tool in ("platform-tools/adb", "emulator/emulator"):
            (sdk / tool).parent.mkdir(parents=True)
            (sdk / tool).write_text("", encoding="utf-8")
        usual = devices.find_tools({}, tmp_path)
        assert usual.adb == str(sdk / "platform-tools" / "adb")
        assert usual.emulator == str(sdk / "emulator" / "emulator")
        named = devices.find_tools(
            {"ANDROID_HOME": "/nowhere", "ANDROID_AVD_HOME": "/my/avds"}, tmp_path
        )
        assert named.adb == usual.adb and named.avd_home == Path("/my/avds")

    def test_the_sdk_of_windows(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(devices.shutil, "which", lambda name: None)
        # Windows keeps the SDK in the user's own data, and its programs end
        # in .exe.
        sdk = tmp_path / "AppData" / "Local" / "Android" / "Sdk"
        for tool in ("platform-tools/adb.exe", "emulator/emulator.exe"):
            (sdk / tool).parent.mkdir(parents=True)
            (sdk / tool).write_text("", encoding="utf-8")
        found = devices.find_tools({}, tmp_path)
        assert found.adb == str(sdk / "platform-tools" / "adb.exe")
        assert found.emulator == str(sdk / "emulator" / "emulator.exe")
        # The folder LOCALAPPDATA names, when that data was moved elsewhere.
        moved = tmp_path / "elsewhere"
        (sdk.parent.parent).rename(moved)
        assert devices.find_tools({}, tmp_path).adb is None
        there = devices.find_tools({"LOCALAPPDATA": str(moved)}, tmp_path)
        assert there.adb == str(
            moved / "Android" / "Sdk" / "platform-tools" / "adb.exe"
        )

    def test_a_program_by_its_name_on_any_system(self, tmp_path: Path) -> None:
        assert devices.program_in(tmp_path, "mitmdump") is None
        (tmp_path / "mitmdump.exe").write_text("", encoding="utf-8")
        assert devices.program_in(tmp_path, "mitmdump") == tmp_path / "mitmdump.exe"
        (tmp_path / "mitmdump").write_text("", encoding="utf-8")
        assert devices.program_in(tmp_path, "mitmdump") == tmp_path / "mitmdump"

    def test_a_system_version_in_words(self) -> None:
        assert devices.android_version("android-36.1") == "Android 16"
        assert devices.android_version("android-29") == "Android 10"
        assert devices.android_version("android-99") == "Android (API 99)"
        assert devices.android_version("") == "Android"


class TestAndroid:
    def test_every_emulator_is_listed_running_or_not(
        self, tools: Tools, fake: FakeTools
    ) -> None:
        listing = devices.android_devices(tools, fake.run)
        assert [
            (d.id, d.name, d.system, d.model, d.state) for d in listing.devices
        ] == [
            ("Pixel_9", "Pixel 9", "Android 16", "pixel_9", OFF),
            ("Old_phone", "Old_phone", "Android 10", "pixel_2", OFF),
        ]
        fake.connected["emulator-5554"] = ("device", "sdk_gphone64")
        fake.avd_of["emulator-5554"] = "Old_phone"
        # It is seen by adb, and has not said yet that it started.
        assert _ids(devices.android_devices(tools, fake.run)) == [
            ("Old_phone", STARTING),
            ("Pixel_9", OFF),
        ]
        fake.booted.add("emulator-5554")
        running = devices.android_devices(tools, fake.run).devices[0]
        assert (running.id, running.state, running.serial, running.kind) == (
            "Old_phone",
            RUNNING,
            "emulator-5554",
            EMULATOR,
        )
        assert running.running and running.system == "Android 10"

    def test_a_phone_that_is_plugged_in_is_listed_too(
        self, tools: Tools, fake: FakeTools
    ) -> None:
        fake.connected["R58M123"] = ("device", "Pixel_8")
        fake.connected["LOCKED9"] = ("unauthorized", "")
        fake.booted.add("R58M123")
        fake.release = "15"
        phones = [
            d
            for d in devices.android_devices(tools, fake.run).devices
            if d.kind == PHONE
        ]
        fake.connected["192.168.1.9:5555"] = ("offline", "Pixel_7")
        phones = [
            d
            for d in devices.android_devices(tools, fake.run).devices
            if d.kind == PHONE
        ]
        assert [(d.id, d.name, d.system, d.state, d.link) for d in phones] == [
            ("R58M123", "Pixel 8", "Android 15", RUNNING, USB),
            # What is not ready says nothing of its system yet.
            ("LOCKED9", "LOCKED9", "Android", LOCKED, USB),
            ("192.168.1.9:5555", "Pixel 7", "Android", AWAY, NETWORK),
        ]
        assert [d.note for d in phones] == ["", ALLOW_ON_PHONE, NOT_ANSWERING]
        # A real device comes before the emulators, when it is ready.
        assert devices.android_devices(tools, fake.run).devices[0].id == "R58M123"

    def test_without_the_sdk_it_says_what_to_install(self, fake: FakeTools) -> None:
        nothing = devices.android_devices(Tools(), fake.run)
        assert nothing.devices == [] and nothing.problem == NO_ANDROID_SDK
        # With adb alone, what is connected is still listed.
        fake.connected["emulator-5554"] = ("device", "x")
        fake.avd_of["emulator-5554"] = "Made_elsewhere"
        only_adb = devices.android_devices(Tools(adb=ADB), fake.run)
        assert _ids(only_adb) == [("Made_elsewhere", STARTING)]


class TestIos:
    def test_every_simulator_is_listed_running_first(
        self, tools: Tools, fake: FakeTools
    ) -> None:
        listing = devices.ios_devices(tools, fake.run)
        assert [(d.id, d.name, d.system, d.state) for d in listing.devices] == [
            ("SIM-1", "iPhone 17", "iOS 26.5", RUNNING),
            ("SIM-2", "iPhone 17 Pro", "iOS 26.5", OFF),
            ("PAD-1", "iPad Air", "iOS 26.5", OFF),  # phones before tablets
            ("OLD-1", "iPhone 16", "iOS 18.6", OFF),
        ]
        assert all(d.kind == SIMULATOR and d.serial == d.id for d in listing.devices)

    def test_a_simulator_shutting_down_is_stopping(self, tools: Tools) -> None:
        listed = {
            "devices": {
                "com.apple.CoreSimulator.SimRuntime.iOS-26-5": [
                    {"udid": "SIM-1", "name": "iPhone 17", "state": "Shutting Down"},
                ]
            }
        }
        listing = devices.ios_devices(tools, lambda c, t: (0, json.dumps(listed)))
        assert [d.state for d in listing.devices] == [STOPPING]

    def test_without_xcode_it_says_what_to_install(self, fake: FakeTools) -> None:
        assert devices.ios_devices(Tools(), fake.run).problem == NO_XCODE
        broken = devices.ios_devices(Tools(xcrun=XCRUN), lambda command, t: (1, "boom"))
        assert broken.devices == [] and broken.problem.endswith("(boom)")

    @pytest.mark.usefixtures("off_a_mac")
    def test_off_a_mac_it_says_that_ios_needs_one(self, fake: FakeTools) -> None:
        # Nothing to install puts it right there, so nothing is named to install.
        listing = devices.ios_devices(Tools(), fake.run)
        assert listing.problem == NEEDS_A_MAC and "App Store" not in listing.problem
        phone = Device(Platform.IOS, PHONE, "PHONE-1", "iPhone")
        assert devices.pair_iphone(phone, Tools(), fake.run).message == NEEDS_A_MAC

    def test_both_platforms_at_once(self, tools: Tools, fake: FakeTools) -> None:
        found = devices.list_devices(tools, fake.run)
        assert list(found) == [Platform.ANDROID, Platform.IOS]
        text = devices.format_listing(found)
        assert text.splitlines()[:3] == [
            "Android:",
            "  ○ off       Pixel 9  Android 16  emulator",
            "  ○ off       Old_phone  Android 10  emulator",
        ]
        assert "  ● running   iPhone 17  iOS 26.5  simulator  [SIM-1]" in text
        empty = devices.format_listing({Platform.IOS: Listing(problem=NO_XCODE)})
        assert empty == f"iOS:\n  {NO_XCODE}"


def _iphone(name: str, udid: str, **changes: Any) -> dict[str, Any]:
    """A real iPhone as Xcode describes it."""
    phone: dict[str, Any] = {
        "identifier": f"core-{udid}",
        "connectionProperties": {
            "pairingState": "paired",
            "transportType": "wired",
            "tunnelState": "disconnected",
        },
        "deviceProperties": {
            "name": name,
            "osVersionNumber": "26.1",
            "developerModeStatus": "enabled",
        },
        "hardwareProperties": {
            "deviceType": "iPhone",
            "marketingName": "iPhone 16",
            "platform": "iOS",
            "reality": "physical",
            "udid": udid,
        },
    }
    for path, value in changes.items():
        group, _, key = path.partition("__")
        phone[group][key] = value
    return phone


class TestRealIphones:
    def test_a_real_iphone_is_listed_with_the_simulators_and_first(
        self, tools: Tools, fake: FakeTools
    ) -> None:
        fake.iphones = [
            _iphone("Ada's iPhone", "00008130-A"),
            # A simulator is in Xcode's list too: it is no real device.
            _iphone("iPhone 17", "SIM-1", hardwareProperties__reality="simulated"),
            _iphone("A watch", "W", hardwareProperties__platform="watchOS"),
        ]
        listed = devices.ios_devices(tools, fake.run).devices
        first = listed[0]
        assert (first.id, first.name, first.system, first.kind) == (
            "00008130-A",
            "Ada's iPhone",
            "iOS 26.1",
            PHONE,
        )
        assert (first.state, first.link, first.model, first.note) == (
            RUNNING,
            USB,
            "iPhone 16",
            "",
        )
        assert [d.kind for d in listed].count(PHONE) == 1 and len(listed) == 5

    def test_what_a_real_iphone_still_needs(
        self, tools: Tools, fake: FakeTools
    ) -> None:
        fake.iphones = [
            _iphone("New", "A", connectionProperties__pairingState="unpaired"),
            _iphone(
                "Locked down", "B", deviceProperties__developerModeStatus="disabled"
            ),
            _iphone(
                "At home",
                "C",
                connectionProperties__tunnelState="unavailable",
                connectionProperties__transportType="localNetwork",
            ),
        ]
        found = {d.name: d for d in devices.iphones(tools, fake.run)}
        assert (found["New"].state, found["New"].note) == (LOCKED, PAIR_IPHONE)
        assert found["Locked down"].note == DEVELOPER_MODE
        away = found["At home"]
        assert (away.state, away.note, away.link) == (AWAY, IPHONE_AWAY, NETWORK)
        # The facts are read under their new names as well.
        moved = _iphone("Moved", "D")
        moved["properties"] = {
            "hardware": moved.pop("hardwareProperties"),
            "device": moved.pop("deviceProperties"),
            "connection": moved.pop("connectionProperties"),
        }
        fake.iphones = [moved]
        assert [d.id for d in devices.iphones(tools, fake.run)] == ["D"]
        assert devices.iphones(Tools(), fake.run) == []

    def test_pairing_an_iphone(self, tools: Tools, fake: FakeTools) -> None:
        fake.iphones = [
            _iphone("New", "A", connectionProperties__pairingState="unpaired")
        ]
        phone = devices.iphones(tools, fake.run)[0]
        assert devices.pair_iphone(phone, tools, fake.run).message == "Paired with New"
        assert devices.iphones(tools, fake.run)[0].state == RUNNING
        gone = Device(Platform.IOS, PHONE, "Z", "Gone")
        assert not devices.pair_iphone(gone, tools, fake.run).success
        assert devices.pair_iphone(phone, Tools(), fake.run).message == NO_XCODE

    def test_a_run_on_a_real_iphone_is_signed_for_a_team(
        self, tools: Tools, fake: FakeTools
    ) -> None:
        fake.iphones = [
            _iphone("Ada's iPhone", "A"),
            _iphone("New", "B", connectionProperties__pairingState="unpaired"),
        ]
        ready = devices.ready_for_run(Platform.IOS, "Ada's iPhone", tools, fake.run)
        assert (ready.serial, ready.kind, ready.fresh) == ("A", PHONE, False)
        # A real device is not switched on from here: it says what it needs.
        waiting = devices.ready_for_run(Platform.IOS, "New", tools, fake.run)
        assert waiting == Done(False, f"New is not ready. {PAIR_IPHONE}")
        signed = ios_capabilities("A", "ABCDE12345")
        assert signed["appium:xcodeOrgId"] == "ABCDE12345"
        assert signed["appium:xcodeSigningId"] == "Apple Development"
        assert "appium:isHeadless" not in signed
        assert "appium:xcodeOrgId" not in ios_capabilities("SIM-1")

    def test_without_a_team_a_run_on_a_real_iphone_says_what_is_missing(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(
            opener,
            "ready_for_run",
            lambda platform, wanted, **more: Done(serial="A", kind=PHONE),
        )
        monkeypatch.setattr(opener, "running_simulators", lambda: [])
        card = Card(name="Shop", platform=Platform.IOS, app=AppConfig(id=PACKAGE))
        with fake_appium(FakeShop(ios=True)) as server:
            lines = f'[tool.sentinel.mobile]\nappium_url = "{server.url}"\nios_device = "A"\n'
            (tmp_path / "pyproject.toml").write_text(lines, encoding="utf-8")
            sessions = DeviceSessions(load_settings(tmp_path), card, Platform.IOS)
            assert sessions.open().error == NO_TEAM
            (tmp_path / "pyproject.toml").write_text(
                lines + 'ios_team = "ABCDE12345"\n', encoding="utf-8"
            )
            sessions = DeviceSessions(load_settings(tmp_path), card, Platform.IOS)
            assert sessions.open().driver is not None
            assert server.capabilities["appium:xcodeOrgId"] == "ABCDE12345"
            sessions.close()
            # With no device named and no simulator running, a real one is used.
            monkeypatch.setattr(
                opener,
                "connected_iphones",
                lambda: [{"udid": "B", "name": "Ada's iPhone"}],
            )
            (tmp_path / "pyproject.toml").write_text(
                lines.replace('ios_device = "A"\n', "") + 'ios_team = "ABCDE12345"\n',
                encoding="utf-8",
            )
            sessions = DeviceSessions(load_settings(tmp_path), card, Platform.IOS)
            opened = sessions.open()
            assert (
                opened.driver is not None and opened.device == "Ada's iPhone · iOS 26.5"
            )
            assert server.capabilities["appium:udid"] == "B"
            sessions.close()


class TestOverTheNetwork:
    def test_an_address_is_an_ip_address_and_a_port(self) -> None:
        for good in (
            "192.168.1.23:37199",
            "localhost:5555",
            "[fe80::1]:5555",
            "pixel.local:41851",
        ):
            assert devices.address_problem(good) == "", good
        for bad in ("192.168.1.23", "my phone", "", "host:1"):
            assert devices.address_problem(bad).startswith("An address is"), bad

    def test_connecting_and_letting_go(self, tools: Tools, fake: FakeTools) -> None:
        done = devices.connect(tools, " 192.168.1.23:41851 ", fake.run)
        assert done == Done(
            True, "Connected to 192.168.1.23:41851", "192.168.1.23:41851"
        )
        phone = devices.android_devices(tools, fake.run).devices[0]
        assert (phone.id, phone.link, phone.state) == (
            "192.168.1.23:41851",
            NETWORK,
            RUNNING,
        )
        refused = devices.connect(tools, "192.168.1.23:99", fake.run)
        assert not refused.success and "Connection refused" in refused.message
        assert devices.connect(tools, "my phone", fake.run).message.startswith(
            "An address"
        )
        assert devices.disconnect(tools, "192.168.1.23:41851", fake.run).success
        assert not devices.disconnect(tools, "192.168.1.23:41851", fake.run).success
        assert devices.connect(
            Tools(), "192.168.1.23:41851", fake.run
        ).message.endswith(NO_ANDROID_SDK)

    def test_pairing_with_the_code_the_phone_shows(
        self, tools: Tools, fake: FakeTools
    ) -> None:
        paired = devices.pair(tools, "192.168.1.23:37199", "123456", fake.run)
        assert paired.success and paired.message.startswith(
            "Paired with 192.168.1.23:37199"
        )
        wrong = devices.pair(tools, "192.168.1.23:37199", "000000", fake.run)
        assert wrong.message == (
            "Pairing did not work: Failed: Wrong password or connection was dropped."
        )
        assert devices.pair(tools, "192.168.1.23:37199", "abc", fake.run).message == (
            "The pairing code is the six digits the phone shows."
        )

    def test_phones_that_offer_themselves_on_the_network(
        self, tools: Tools, fake: FakeTools
    ) -> None:
        fake.mdns = (
            "adb-R58M123-abc\t_adb-tls-pairing._tcp\t192.168.1.23:37199\n"
            "adb-R58M123-abc\t_adb-tls-connect._tcp\t192.168.1.23:41851\n"
            "adb-NEW9-xyz\t_adb-tls-pairing._tcp\t192.168.1.40:40001\n"
            "something else\n"
        )
        found = devices.nearby(tools, fake.run)
        assert [(p.name, p.address, p.pairing) for p in found] == [
            ("adb-R58M123-abc", "192.168.1.23:41851", False),
            ("adb-NEW9-xyz", "192.168.1.40:40001", True),
        ]
        assert nearby_note(found[0]) == "192.168.1.23:41851 · found on the network"
        assert nearby_note(found[1]).endswith("waits to be paired")
        assert devices.nearby(Tools(), fake.run) == [] and len(STEPS) == 3

    def test_a_phone_on_a_cable_goes_on_over_wifi(
        self, tools: Tools, fake: FakeTools
    ) -> None:
        fake.connected["R58M123"] = ("device", "Pixel_8")
        fake.booted.add("R58M123")
        phone = devices.android_devices(tools, fake.run).devices[0]
        waits: list[float] = []
        done = devices.to_network(phone, tools, fake.run, waits.append)
        assert done == Done(True, "Connected to 192.168.1.23:5555", "192.168.1.23:5555")
        assert [ADB, "-s", "R58M123", "tcpip", "5555"] in fake.asked and waits == [2.0]
        fake.wifi_address = ""
        assert devices.to_network(phone, tools, fake.run, waits.append).message == (
            "Pixel 8 is not on a Wi-Fi network"
        )
        emulator = devices.android_devices(tools, fake.run).devices[-1]
        assert (
            "must be plugged in"
            in devices.to_network(emulator, tools, fake.run).message
        )


class TestStartingAndStopping:
    def test_a_device_is_meant_by_its_id_its_serial_or_its_name(
        self, tools: Tools, fake: FakeTools
    ) -> None:
        listed = devices.ios_devices(tools, fake.run).devices
        assert devices.find(listed, "SIM-2") is listed[1]
        assert devices.find(listed, " iphone 17 pro ") is listed[1]
        assert devices.find(listed, "iPhone 12") is None
        twice = listed + [Device(Platform.IOS, SIMULATOR, "X", "iPhone 17", "iOS 18.6")]
        assert devices.find(twice, "iPhone 17") is listed[0]  # the one running

    def test_a_simulator(self, tools: Tools, fake: FakeTools) -> None:
        off = devices.find(devices.ios_devices(tools, fake.run).devices, "SIM-2")
        assert off is not None
        started = devices.start(off, tools, window=False, run=fake.run)
        assert started.success and started.message == "iPhone 17 Pro is starting"
        assert fake.asked[-1] == [XCRUN, "simctl", "boot", "SIM-2"]
        now = devices.find(devices.ios_devices(tools, fake.run).devices, "SIM-2")
        assert now is not None and now.running
        assert devices.start(now, tools, run=fake.run).message == (
            "iPhone 17 Pro is already running"
        )
        stopped = devices.stop(now, tools, fake.run)
        assert stopped.message == "iPhone 17 Pro is switched off"
        assert fake.asked[-1] == [XCRUN, "simctl", "shutdown", "SIM-2"]
        assert devices.stop(off, tools, fake.run).message == (
            "iPhone 17 Pro is already off"
        )

    def test_a_simulator_with_its_window(self, tools: Tools, fake: FakeTools) -> None:
        off = devices.find(devices.ios_devices(tools, fake.run).devices, "SIM-2")
        assert off is not None and devices.start(off, tools, run=fake.run).success
        assert fake.asked[-1] == ["/usr/bin/open", "-a", "Simulator"]

    def test_an_emulator(
        self,
        tools: Tools,
        fake: FakeTools,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        launched: list[tuple[list[str], Path | None]] = []
        monkeypatch.setattr(
            devices,
            "_launch",
            lambda command, log: launched.append((command, log)) or "",
        )
        off = devices.android_devices(tools, fake.run).devices[0]
        logs = tmp_path / "logs"
        assert devices.start(off, tools, True, logs, fake.run).success
        assert devices.start(off, tools, False, None, fake.run).success
        assert launched == [
            ([EMU, "-avd", "Pixel_9"], logs / "emulator-Pixel_9.log"),
            ([EMU, "-avd", "Pixel_9", "-no-window"], None),
        ]
        assert logs.is_dir()
        # With no screen there is no window to open: one is not asked for.
        launched.clear()
        monkeypatch.setattr(devices, "has_display", lambda: False)
        assert devices.start(off, tools, True, None, fake.run).success
        assert launched == [([EMU, "-avd", "Pixel_9", "-no-window"], None)]
        monkeypatch.setattr(devices, "_launch", lambda command, log: "no such file")
        assert devices.start(off, tools, run=fake.run) == Done(
            False, "Pixel 9 did not start: no such file"
        )
        fake.connected["emulator-5556"] = ("device", "x")
        fake.avd_of["emulator-5556"] = "Pixel_9"
        fake.booted.add("emulator-5556")
        on = devices.android_devices(tools, fake.run).devices[0]
        assert devices.stop(on, tools, fake.run).success
        assert fake.asked[-1] == [ADB, "-s", "emulator-5556", "emu", "kill"]
        phone = Device(
            Platform.ANDROID, PHONE, "R58", "Pixel 8", state=RUNNING, serial="R58"
        )
        assert devices.stop(phone, tools, fake.run).message == (
            "Pixel 8 cannot be switched off from here"
        )

    def test_the_log_of_a_started_device_is_not_kept_open_here(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        handed: list[Any] = []
        monkeypatch.setattr(
            devices.subprocess, "Popen", lambda command, **how: handed.append(how)
        )
        log = tmp_path / "emulator.log"
        # pylint: disable-next=protected-access
        assert devices._launch(["emulator", "-avd", "Pixel_9"], log) == ""
        # The program was handed the file, and it is closed on this side.
        assert handed[0]["stdout"].name == str(log) and handed[0]["stdout"].closed
        # pylint: disable-next=protected-access
        assert devices._launch(["emulator"], None) == ""
        assert handed[1]["stdout"] == devices.subprocess.DEVNULL

        def refuses(command: list[str], **how: Any) -> None:
            handed.append(how)
            raise OSError("no such file")

        monkeypatch.setattr(devices.subprocess, "Popen", refuses)
        # pylint: disable-next=protected-access
        assert devices._launch(["emulator"], log) == "no such file"
        assert handed[2]["stdout"].closed

    def test_waiting_until_it_is_running(self, tools: Tools, fake: FakeTools) -> None:
        off = devices.android_devices(tools, fake.run).devices[0]
        waits: list[float] = []

        def pause(seconds: float) -> None:
            waits.append(seconds)
            if len(waits) == 1:
                fake.connected["emulator-5554"] = ("device", "x")
                fake.avd_of["emulator-5554"] = "Pixel_9"
            if len(waits) == 2:
                fake.booted.add("emulator-5554")

        done = devices.wait_until_running(off, tools, 60, fake.run, pause)
        assert done == Done(True, "Pixel 9 is running", "emulator-5554")
        assert waits == [2.0, 2.0]
        late = devices.wait_until_running(
            Device(Platform.IOS, SIMULATOR, "SIM-2", "iPhone 17 Pro"),
            tools,
            0,
            fake.run,
            pause,
        )
        assert late == Done(False, "iPhone 17 Pro was not running after 0 s")

    def test_a_device_that_just_started_is_given_time(
        self, tools: Tools, fake: FakeTools
    ) -> None:
        waits: list[float] = []
        fake.usable_after = 2
        assert devices.settle(tools, "emulator-5554", fake.run, waits.append)
        assert waits == [2.0, 2.0, 12.0]
        fake.usable_after = 99
        assert not devices.settle(tools, "emulator-5554", fake.run, waits.append, 0)


class TestForARun:
    def test_what_names_no_device_known_here_is_passed_on(
        self, tools: Tools, fake: FakeTools
    ) -> None:
        asked = devices.ready_for_run(Platform.ANDROID, " R58M123 ", tools, fake.run)
        assert asked == Done(serial="R58M123")

    def test_a_running_device_is_used_as_it_is(
        self, tools: Tools, fake: FakeTools
    ) -> None:
        by_name = devices.ready_for_run(Platform.IOS, "iPhone 17", tools, fake.run)
        assert by_name == Done(serial="SIM-1", kind=SIMULATOR) and not by_name.fresh

    def test_a_device_that_is_off_is_started(
        self, tools: Tools, fake: FakeTools, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(devices.time, "sleep", lambda seconds: None)
        ready = devices.ready_for_run(Platform.IOS, "SIM-2", tools, fake.run)
        assert ready.success and ready.serial == "SIM-2" and ready.fresh
        assert [XCRUN, "simctl", "boot", "SIM-2"] in fake.asked
        broken = devices.ready_for_run(
            Platform.ANDROID,
            "Pixel_9",
            Tools(ADB, None, None, tools.avd_home),
            fake.run,
        )
        assert broken == Done(False, "Pixel 9 cannot be started from here")

    def test_a_run_uses_the_serial_it_was_given_and_tries_twice_on_a_new_device(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        asked: list[tuple[Platform, str]] = []

        def ready(platform: Platform, wanted: str, **more: Any) -> Done:
            asked.append((platform, wanted))
            return Done(serial="emulator-5560", fresh=True)

        monkeypatch.setattr(opener, "ready_for_run", ready)
        monkeypatch.setattr(opener.time, "sleep", lambda seconds: None)
        shop = FakeShop()
        card = Card(name="Shop", platform=Platform.ANDROID, app=AppConfig(id=PACKAGE))
        with fake_appium(shop) as server:
            (tmp_path / "pyproject.toml").write_text(
                f'[tool.sentinel.mobile]\nappium_url = "{server.url}"\n'
                'device = "Pixel_9"\n',
                encoding="utf-8",
            )
            server.refuse_sessions = 1  # the first session on a new device
            sessions = DeviceSessions(load_settings(tmp_path), card)
            opened = sessions.open()
            assert opened.driver is not None and asked == [
                (Platform.ANDROID, "Pixel_9")
            ]
            assert server.capabilities["appium:udid"] == "emulator-5560"
            sessions.close()
            # A device that cannot be made ready ends the run with the reason.
            monkeypatch.setattr(
                opener, "ready_for_run", lambda *a, **k: Done(False, "It did not start")
            )
            assert DeviceSessions(load_settings(tmp_path), card).open().error == (
                "It did not start"
            )


class TestTheSystemsOwnBox:
    def test_android_saying_its_interface_is_slow_is_answered_with_wait(self) -> None:
        shop = FakeShop()
        shop.not_responding = "System UI"
        driver = AndroidDriver(shop, PACKAGE, pace=0)  # type: ignore[arg-type]
        title = Locator(strategy=Strategy.TEST_ID, value="title")
        assert driver.count(title) == 1 and shop.not_responding == ""

    def test_the_tested_app_not_answering_is_left_to_be_seen(self) -> None:
        shop = FakeShop()
        shop.not_responding = "Record Shop"
        driver = AndroidDriver(shop, PACKAGE, pace=0)  # type: ignore[arg-type]
        title = Locator(strategy=Strategy.TEST_ID, value="title")
        assert driver.count(title) == 0 and shop.not_responding == "Record Shop"
        wait = Locator(strategy=Strategy.TEXT, value="Wait")
        assert driver.count(wait) == 1


class TestThePage:
    PIXEL = Device(Platform.ANDROID, EMULATOR, "Pixel_9", "Pixel 9", "Android 16")
    OLD = Device(Platform.ANDROID, EMULATOR, "Old", "Old phone", "Android 10")
    PHONE_17 = Device(
        Platform.IOS, SIMULATOR, "SIM-1", "iPhone 17", "iOS 26.5", RUNNING, "SIM-1"
    )

    def test_what_a_row_offers_for_its_device(self) -> None:
        cable = Device(
            Platform.ANDROID,
            PHONE,
            "R58",
            "Pixel 8",
            "Android 15",
            RUNNING,
            "R58",
            link=USB,
        )
        wifi = Device(
            Platform.ANDROID,
            PHONE,
            "10.0.0.5:5555",
            "Pixel 8",
            state=RUNNING,
            link=NETWORK,
        )
        locked = Device(Platform.ANDROID, PHONE, "X", "X", state=LOCKED, link=USB)
        new = Device(Platform.IOS, PHONE, "A", "New", state=LOCKED, note=PAIR_IPHONE)
        ready = Device(
            Platform.IOS, PHONE, "B", "Ada's iPhone", "iOS 26.1", RUNNING, link=USB
        )
        assert [action_of(d) for d in (self.PIXEL, self.PHONE_17)] == [START, STOP]
        assert [action_of(d) for d in (cable, wifi, locked, new, ready)] == [
            TO_WIFI,
            DISCONNECT,
            "",
            PAIR,
            "",
        ]
        assert about(cable) == "Real device · Android 15 · by cable · R58"
        assert about(ready) == "Real device · iOS 26.1 · by cable"
        assert about(self.PIXEL) == "Emulator · Android 16"

    def test_the_device_runs_use_is_a_setting(self) -> None:
        assert setting_of(self.PIXEL) == ("device", "Pixel_9")
        assert setting_of(self.PHONE_17) == ("ios_device", "SIM-1")
        mobile = MobileSettings(device="Pixel_9", ios_device="iPhone 17")
        assert is_chosen(self.PIXEL, mobile) and is_chosen(self.PHONE_17, mobile)
        assert not is_chosen(self.OLD, mobile)
        assert not is_chosen(self.PIXEL, MobileSettings())

    def test_searching(self) -> None:
        listed = [self.PIXEL, self.OLD, self.PHONE_17]
        assert matching(listed, "pixel 16") == [self.PIXEL]
        assert matching(listed, "PHONE") == [self.OLD, self.PHONE_17]
        assert matching(listed, "  ") == listed and matching(listed, "tablet") == []

    def test_what_was_just_started_shows_as_starting(self) -> None:
        shown = as_starting([self.PIXEL, self.PHONE_17], {"Pixel_9", "SIM-1"})
        assert [device.state for device in shown] == [STARTING, RUNNING]
        assert shown[0].id == "Pixel_9" and as_starting([self.OLD], set()) == [self.OLD]

    def test_what_was_just_stopped_shows_as_stopping_with_no_button(self) -> None:
        # adb and simctl still list a device for a few seconds after it is told
        # to go: the page must not show it running with a Stop button.
        pixel = Device(
            Platform.ANDROID,
            EMULATOR,
            "Pixel_9",
            "Pixel 9",
            "",
            RUNNING,
            "emulator-5554",
        )
        stopped = {"Pixel_9": "emulator-5554", "Old": ""}
        shown = as_stopping([pixel, self.PHONE_17, self.OLD], stopped)
        assert [device.state for device in shown] == [STOPPING, RUNNING, OFF]
        assert [action_of(device) for device in shown] == ["", STOP, START]
        assert as_stopping([self.PHONE_17], {}) == [self.PHONE_17]

    def test_an_emulator_that_lost_its_name_while_stopping_is_still_stopping(
        self,
    ) -> None:
        # What a real emulator listed a second after 'adb emu kill': adb still
        # had its serial, but no longer said which emulator it was.
        nameless = Device(
            Platform.ANDROID,
            EMULATOR,
            "emulator-5554",
            "emulator-5554",
            "",
            STARTING,
            "emulator-5554",
        )
        listed = [nameless, self.PIXEL, self.OLD]
        stopped = {"Pixel_9": "emulator-5554"}
        shown = as_stopping(listed, stopped)
        assert [(d.id, d.state) for d in shown] == [
            ("Pixel_9", STOPPING),
            ("Old", OFF),
        ]
        assert action_of(shown[0]) == ""
        assert still_going(stopped, listed) == {"Pixel_9"}
        # Gone from adb too: it is off, and offers Start again.
        assert as_stopping([self.PIXEL], stopped) == [self.PIXEL]
        assert still_going(stopped, [self.PIXEL, self.OLD]) == set()
        # Without its own row, the nameless one still shows as stopping.
        assert [d.state for d in as_stopping([nameless], stopped)] == [STOPPING]

    def test_running_and_chosen_come_first_then_each_system(self) -> None:
        running = Device(
            Platform.ANDROID,
            EMULATOR,
            "Tab",
            "Tablet",
            "Android 16",
            RUNNING,
            "emulator-5554",
        )
        listed = [running, self.PIXEL, self.OLD]
        assert groups(listed, MobileSettings(device="Old")) == [
            (RUNNING_GROUP, [running, self.OLD]),
            ("Android 16", [self.PIXEL]),
        ]
        assert groups([self.PIXEL, self.OLD], MobileSettings()) == [
            ("Android 16", [self.PIXEL]),
            ("Android 10", [self.OLD]),
        ]
        assert summary(listed) == "3 devices, 1 running"
        assert summary([self.OLD]) == "1 device" and summary([]) == "0 devices"


class TestTheCommand:
    def test_listing_starting_and_stopping(
        self,
        tools: Tools,
        fake: FakeTools,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(devices, "find_tools", lambda: tools)
        monkeypatch.setattr(devices, "run_program", fake.run)
        monkeypatch.setattr(devices.time, "sleep", lambda seconds: None)
        for function in ("list_devices", "start", "stop", "wait_until_running"):
            original = getattr(devices, function)
            monkeypatch.setattr(
                devices,
                function,
                lambda *a, _o=original, **k: _o(*a, run=fake.run, **k),
            )
        assert main(["devices"]) == 0
        assert "● running   iPhone 17  iOS 26.5" in capsys.readouterr().out
        assert main(["devices", "start", "iPhone 17 Pro", "--no-window"]) == 0
        said = capsys.readouterr().out
        assert "iPhone 17 Pro is starting. Waiting until it is running" in said
        assert said.strip().endswith("iPhone 17 Pro is running")
        assert main(["devices", "stop", "SIM-2"]) == 0
        assert capsys.readouterr().out.strip() == "iPhone 17 Pro is switched off"
        assert main(["devices", "start", "iPhone 3"]) == 2
        assert "No device called 'iPhone 3'" in capsys.readouterr().err
        for function in ("connect", "disconnect", "pair"):
            original = getattr(devices, function)
            monkeypatch.setattr(
                devices,
                function,
                lambda *a, _o=original, **k: _o(*a, run=fake.run, **k),
            )
        assert main(["devices", "pair", "192.168.1.23:37199", "--code", "123456"]) == 0
        assert main(["devices", "connect", "192.168.1.23:41851"]) == 0
        said = capsys.readouterr().out
        assert "Paired with 192.168.1.23:37199" in said
        assert said.strip().endswith("Connected to 192.168.1.23:41851")
        assert main(["devices"]) == 0
        assert "running   Pixel 8  Android 16  phone  [192.168.1.23:41851]" in (
            capsys.readouterr().out
        )
        assert main(["devices", "disconnect", "192.168.1.23:41851"]) == 0
        assert main(["devices", "connect", "nowhere"]) == 1
        assert capsys.readouterr().err.startswith("An address is")


class TestFindingProgramsAtTheEdges:
    def test_a_folder_of_that_name_is_no_program(self, tmp_path: Path) -> None:
        (tmp_path / "adb").mkdir()
        assert devices.program_in(tmp_path, "adb") is None
        assert devices.program_in(tmp_path / "missing", "adb") is None
        (tmp_path / "adb.exe").write_text("", encoding="utf-8")
        assert devices.program_in(tmp_path, "adb") == tmp_path / "adb.exe"

    def test_a_program_on_the_path_comes_before_the_one_in_the_sdk(
        self, tmp_path: Path
    ) -> None:
        sdk = tmp_path / "sdk"
        for tool in ("platform-tools/adb", "emulator/emulator"):
            (sdk / tool).parent.mkdir(parents=True)
            (sdk / tool).write_text("", encoding="utf-8")
        on_path = {"adb": "/usr/local/bin/adb"}
        found = devices.find_tools({"ANDROID_HOME": str(sdk)}, tmp_path, on_path.get)
        assert found.adb == "/usr/local/bin/adb"
        assert found.emulator == str(sdk / "emulator" / "emulator")
        assert found.xcrun is None

    def test_the_folders_the_sdk_is_looked_for_in(self, tmp_path: Path) -> None:
        env = {"ANDROID_HOME": "/a", "ANDROID_SDK_ROOT": "/b", "LOCALAPPDATA": "/c"}
        folders = devices.sdk_folders(env, tmp_path)
        # What was named comes first, then the usual place of each system.
        assert folders[:2] == [Path("/a"), Path("/b")]
        assert Path("/c") / "Android" / "Sdk" in folders
        assert tmp_path / "AppData" / "Local" / "Android" / "Sdk" in folders
        assert tmp_path / "Library" / "Android" / "sdk" in folders
        assert tmp_path / "Android" / "Sdk" in folders
        bare = devices.sdk_folders({"ANDROID_HOME": "", "LOCALAPPDATA": ""}, tmp_path)
        assert len(bare) == 3 and all(tmp_path in path.parents for path in bare)

    def test_whether_a_window_can_be_opened(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Undo what every test is given, to ask the computer itself.
        monkeypatch.undo()
        monkeypatch.delenv("DISPLAY", raising=False)
        monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
        for system in ("darwin", "win32"):
            monkeypatch.setattr(devices.sys, "platform", system)
            assert devices.has_display()
        monkeypatch.setattr(devices.sys, "platform", "linux")
        assert not devices.has_display()
        monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
        assert devices.has_display()
        monkeypatch.delenv("WAYLAND_DISPLAY")
        monkeypatch.setenv("DISPLAY", "")
        assert not devices.has_display()
        monkeypatch.setenv("DISPLAY", ":0")
        assert devices.has_display()
