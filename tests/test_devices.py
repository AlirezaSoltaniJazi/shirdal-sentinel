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
    EMULATOR,
    NO_ANDROID_SDK,
    NO_XCODE,
    OFF,
    PHONE,
    RUNNING,
    SIMULATOR,
    STARTING,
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
from sentinel.ui.devices_view import (
    RUNNING_GROUP,
    as_starting,
    groups,
    is_chosen,
    matching,
    setting_of,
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

    def run(self, command: list[str], timeout_s: float = 20) -> tuple[int, str]:
        """Answer one command line."""
        del timeout_s
        self.asked.append(command)
        if command[:3] == [XCRUN, "simctl", "list"]:
            return 0, json.dumps(self.simulators)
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
        assert [(d.id, d.name, d.system, d.state) for d in phones] == [
            ("R58M123", "Pixel 8", "Android 15", RUNNING),
            ("LOCKED9", "LOCKED9", "Android 15", "unauthorized"),
        ]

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

    def test_without_xcode_it_says_what_to_install(self, fake: FakeTools) -> None:
        assert devices.ios_devices(Tools(), fake.run).problem == NO_XCODE
        broken = devices.ios_devices(Tools(xcrun=XCRUN), lambda command, t: (1, "boom"))
        assert broken.devices == [] and broken.problem.endswith("(boom)")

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
        assert by_name == Done(serial="SIM-1") and not by_name.fresh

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
