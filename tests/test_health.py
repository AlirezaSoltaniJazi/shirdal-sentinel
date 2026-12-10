"""The platform health check: what each platform needs, and what is missing."""

import json
import os
import plistlib
from dataclasses import replace
from pathlib import Path

import pytest

from sentinel import health
from sentinel.cli import main
from sentinel.config import Settings, load_settings
from sentinel.devices import NO_ANDROID_SDK
from sentinel.health import (
    ANDROID,
    ATTENTION,
    EXTRAS,
    IOS,
    MISSING,
    OFF,
    READY,
    WEB,
    Computer,
    Item,
    Section,
)
from sentinel.ui.components.health_check import item_look, opens, section_look

BUILDS = {
    "chromium": "Chrome for Testing 159.0.8154.6",
    "chromium-headless-shell": "Chrome Headless Shell 159.0.8154.6",
    "firefox": "Firefox 159.0",
    "webkit": "WebKit 27.2",
    "ffmpeg": "FFmpeg",
}
DRIVERS = {
    "uiautomator2": {
        "version": "6.9.3",
        "installed": True,
        "appiumVersion": "^3.0.0-rc.2",
        "installPath": "/drivers/uiautomator2",
    },
    "xcuitest": {
        "version": "10.43.1",
        "installed": True,
        "appiumVersion": "^3.0.0",
        "installPath": "/drivers/xcuitest",
    },
}
RUNTIMES = [
    {"name": "iOS 17.5", "version": "17.5", "isAvailable": True},
    {"name": "iOS 26.5", "version": "26.5", "isAvailable": True},
    {"name": "watchOS 26.0", "version": "26.0", "isAvailable": True},
    {"name": "iOS 16.0", "version": "16.0", "isAvailable": False},
]
SIMULATORS = {
    "com.apple.CoreSimulator.SimRuntime.iOS-26-5": [
        {"udid": "SIM-1", "name": "iPhone 17", "state": "Booted"},
        {"udid": "SIM-2", "name": "iPhone 17 Pro", "state": "Shutdown"},
    ]
}


def _file(path: Path, text: str = "") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


class Mac:
    """A Mac with everything in place. A test takes away what it wants gone."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.home = root / "home"
        self.sdk = self.home / "Library" / "Android" / "sdk"
        self.jdk = root / "jdk"
        self.browsers = root / "browsers"
        self.up = False  # does Appium answer at its address
        self.may_use_kvm = True
        self.asked: list[str] = []
        for name in BUILDS:
            _file(self.browsers / name / "INSTALLATION_COMPLETE")
        _file(self.sdk / "platform-tools" / "adb")
        _file(self.sdk / "emulator" / "emulator")
        (self.sdk / "build-tools" / "36.1.0").mkdir(parents=True)
        (self.sdk / "build-tools" / "9.0.0").mkdir()
        _file(self.jdk / "bin" / "java")
        avd = self.home / ".android" / "avd"
        _file(avd / "Pixel_9.ini", f"path={avd / 'Pixel_9.avd'}\ntarget=android-36\n")
        _file(avd / "Pixel_9.avd" / "config.ini", "avd.ini.displayname=Pixel 9\n")
        self.app("Google Chrome", "158.0.1")
        self.env = {"ANDROID_HOME": str(self.sdk), "JAVA_HOME": str(self.jdk)}
        self.programs = {
            name: f"/bin/{name}"
            for name in (
                "node",
                "appium",
                "xcrun",
                "xcode-select",
                "xcodebuild",
                "mitmdump",
                "idevicesyslog",
            )
        }
        self.said: dict[str, tuple[int, str]] = {
            "python -m playwright install --dry-run": (0, self.dry_run()),
            "adb version": (
                0,
                "Android Debug Bridge version 1.0.41\nVersion 37.0.3-1\n",
            ),
            "emulator -version": (0, "Android emulator version 37.3.10.0 (build 1)\n"),
            "java -XshowSettings:properties -version": (
                0,
                f"    java.home = {self.jdk}\n    java.version = 21.0.1\n",
            ),
            "node --version": (0, "v24.13.0\n"),
            "appium --version": (0, "3.7.0\n"),
            "appium driver list --installed --json": (0, json.dumps(DRIVERS)),
            "xcode-select -p": (0, "/Applications/Xcode.app/Contents/Developer\n"),
            "xcodebuild -version": (0, "Xcode 27.2\nBuild version 27B52\n"),
            "xcodebuild -checkFirstLaunchStatus": (0, ""),
            "xcrun simctl list runtimes --json": (
                0,
                json.dumps({"runtimes": RUNTIMES}),
            ),
            "xcrun simctl list devices --json": (
                0,
                json.dumps({"devices": SIMULATORS}),
            ),
            "mitmdump --version": (0, "Mitmproxy: 12.3.1 binary\nPython: 3.14.0\n"),
            "idevicesyslog --version": (0, "idevicesyslog 1.4.0\n"),
        }

    def dry_run(self) -> str:
        """What Playwright says about where it keeps its browsers."""
        blocks = [
            f"{title} (playwright {name} v1255)\n"
            f"  Install location:    {self.browsers / name}\n"
            f"  Download url:        https://example.com/{name}.zip\n"
            for name, title in BUILDS.items()
        ]
        return "\n".join(blocks)

    def app(self, name: str, version: str) -> None:
        """Put an app into the Applications folder."""
        folder = self.root / "Applications" / f"{name}.app" / "Contents"
        folder.mkdir(parents=True, exist_ok=True)
        with (folder / "Info.plist").open("wb") as handle:
            plistlib.dump({"CFBundleShortVersionString": version}, handle)

    def run(self, command: list[str], _timeout_s: float) -> tuple[int, str]:
        """Answer as the program would have."""
        key = " ".join([Path(command[0]).name, *command[1:]])
        self.asked.append(key)
        return self.said.get(key, (1, ""))

    def computer(self, system: str = "darwin", machine: str = "x86_64") -> Computer:
        """The computer the checks ask: this one, as a Mac or as another system."""
        apps = {"darwin": "Applications", "win32": "Program Files"}.get(system, "opt")
        return Computer(
            run=self.run,
            which=self.programs.get,
            env=self.env,
            home=self.home,
            system=system,
            python=str(self.root / "venv" / "bin" / "python"),
            apps=(self.root / apps,),
            answers=lambda _url: self.up,
            machine=machine,
            kvm=self.root / "dev" / "kvm",
            usable=lambda _path: self.may_use_kvm,
        )


@pytest.fixture(name="mac")
def _mac(tmp_path: Path) -> Mac:
    return Mac(tmp_path)


@pytest.fixture(name="settings")
def _settings(tmp_path: Path) -> Settings:
    return load_settings(tmp_path)


def _named(section: Section, name: str) -> Item:
    return next(item for item in section.items if item.name == name)


class TestSection:
    def test_everything_in_place_is_ready(self) -> None:
        section = Section("web", "Web", "public", "", (Item("A"), Item("B")))
        assert (section.state, section.summary) == (READY, "Ready")

    def test_the_worst_needed_item_decides(self) -> None:
        items = (Item("A", ATTENTION), Item("B", MISSING), Item("C"))
        section = Section("web", "Web", "public", "", items)
        assert (section.state, section.summary) == (MISSING, "2 things to put right")
        one = Section("web", "Web", "public", "", (Item("A", ATTENTION),))
        assert (one.state, one.summary) == (ATTENTION, "1 thing to put right")

    def test_an_extra_that_is_missing_is_no_fault(self) -> None:
        items = (Item("A"), Item("B", MISSING, optional=True))
        section = Section("web", "Web", "public", "", items)
        assert (section.state, section.summary) == (READY, "Ready, without 1 extra")
        assert not items[1].wrong

    def test_a_section_of_extras_only(self) -> None:
        items = (Item("A", MISSING, optional=True), Item("B", MISSING, optional=True))
        section = Section("extras", "Extras", "extension", "", items)
        assert (section.state, section.summary) == (READY, "2 extras not installed")

    def test_without_its_base_a_platform_is_not_set_up(self) -> None:
        items = (Item("Xcode", MISSING), Item("Appium", MISSING))
        section = Section("ios", "iOS", "phone_iphone", "", items, "Xcode")
        assert (section.state, section.summary) == (OFF, "Not set up")

    def test_a_base_that_needs_attention_is_set_up(self) -> None:
        items = (Item("Xcode", ATTENTION), Item("Appium"))
        section = Section("ios", "iOS", "phone_iphone", "", items, "Xcode")
        assert section.state == ATTENTION


class TestComputer:
    def test_the_same_question_is_asked_once(self, mac: Mac) -> None:
        computer = mac.computer()
        assert computer.ask("/bin/node", "--version") == (0, "v24.13.0\n")
        assert computer.ask("/bin/node", "--version") == (0, "v24.13.0\n")
        assert mac.asked == ["node --version"]

    def test_the_home_folder_is_written_short(self, mac: Mac) -> None:
        computer = mac.computer()
        assert computer.short(mac.home / "Library") == f"~{os.sep}Library"
        assert computer.short("/opt/tools") == "/opt/tools"
        assert computer.short(f"{mac.home}-other") == f"{mac.home}-other"


class TestWeb:
    def test_playwright_builds_are_read(self, mac: Mac) -> None:
        builds = health.playwright_builds(mac.dry_run())
        assert builds["chromium"] == ("159.0.8154.6", mac.browsers / "chromium")
        assert builds["ffmpeg"] == ("", mac.browsers / "ffmpeg")
        assert set(builds) == set(BUILDS)
        assert not health.playwright_builds("error: unknown option")

    def test_all_browsers_in_place(self, mac: Mac, settings: Settings) -> None:
        section = health.web(settings, mac.computer())
        assert section.state == READY
        chrome = section.items[0]
        assert (chrome.name, chrome.version, chrome.optional) == (
            "Google Chrome",
            "158.0.1",
            False,
        )
        assert chrome.about.startswith("The browser the runs use.")
        assert _named(section, "Firefox").version == "159.0"
        assert _named(section, "Firefox").optional
        # Edge is not installed on this Mac, and no run asked for it.
        assert _named(section, "Microsoft Edge").state == MISSING
        assert section.summary == "Ready, without 1 extra"

    def test_beta_builds_are_left_out(self, mac: Mac, settings: Settings) -> None:
        names = [item.name for item in health.web(settings, mac.computer()).items]
        assert not [name for name in names if "Beta" in name or "Canary" in name]

    def test_the_chosen_browser_must_be_there(
        self, mac: Mac, settings: Settings
    ) -> None:
        (mac.browsers / "firefox" / "INSTALLATION_COMPLETE").unlink()
        chosen = replace(settings, browser=replace(settings.browser, name="firefox"))
        section = health.web(chosen, mac.computer())
        firefox = section.items[0]
        assert (firefox.name, firefox.state, firefox.found) == (
            "Firefox",
            MISSING,
            "Not downloaded",
        )
        assert "python" in firefox.command
        assert firefox.command.endswith(" -m playwright install firefox")
        assert section.state == MISSING
        assert _named(section, "Google Chrome").optional

    def test_chromium_needs_its_headless_part(
        self, mac: Mac, settings: Settings
    ) -> None:
        (mac.browsers / "chromium-headless-shell" / "INSTALLATION_COMPLETE").unlink()
        section = health.web(settings, mac.computer())
        assert _named(section, "Chromium").state == MISSING

    def test_playwright_that_says_nothing(self, mac: Mac, settings: Settings) -> None:
        mac.said["python -m playwright install --dry-run"] = (1, "no such option")
        section = health.web(settings, mac.computer())
        assert _named(section, "Chromium").state == ATTENTION
        assert section.state == READY  # the runs use Chrome, which is installed

    def test_a_browser_program_of_your_own(self, mac: Mac, settings: Settings) -> None:
        program = _file(mac.root / "own" / "chrome")
        own = replace(settings.browser, executable_path=str(program))
        section = health.web(replace(settings, browser=own), mac.computer())
        assert (section.items[0].name, section.items[0].state) == (
            "Your own browser program",
            READY,
        )
        assert all(item.optional for item in section.items[1:])
        program.unlink()
        section = health.web(replace(settings, browser=own), mac.computer())
        assert section.state == MISSING
        assert section.items[0].found.endswith("chrome is not there")

    def test_video_is_needed_when_runs_record(
        self, mac: Mac, settings: Settings
    ) -> None:
        (mac.browsers / "ffmpeg" / "INSTALLATION_COMPLETE").unlink()
        name = "Video recorder (FFmpeg)"
        assert health.web(settings, mac.computer()).state == READY
        recording = replace(settings, capture=replace(settings.capture, video=True))
        section = health.web(recording, mac.computer())
        assert (section.state, _named(section, name).optional) == (MISSING, False)

    def test_chrome_on_another_system(self, mac: Mac, settings: Settings) -> None:
        mac.programs["google-chrome-stable"] = "/usr/bin/google-chrome-stable"
        mac.said["google-chrome-stable --version"] = (0, "Google Chrome 158.0.2 \n")
        section = health.web(settings, mac.computer("linux"))
        chrome = section.items[0]
        assert (chrome.state, chrome.version) == (READY, "158.0.2")
        assert _named(section, "Microsoft Edge").state == MISSING

    def test_chrome_has_no_build_for_linux_on_arm(
        self, mac: Mac, settings: Settings
    ) -> None:
        section = health.web(settings, mac.computer("linux", "aarch64"))
        chrome = section.items[0]
        assert (chrome.state, chrome.found) == (
            MISSING,
            "It has no build for Linux on ARM",
        )
        # Nothing installs it there, so nothing is said to.
        assert not chrome.fix and not chrome.command
        assert _named(section, "Chromium").state == READY
        assert health.web(settings, mac.computer("darwin", "arm64")).state == READY

    def test_chrome_on_windows(self, mac: Mac, settings: Settings) -> None:
        section = health.web(settings, mac.computer("win32"))
        assert section.items[0].state == MISSING
        assert section.items[0].found == "Not installed"
        # Asked for its version, Chrome on Windows opens a window: the folder
        # beside the program names it.
        folder = mac.root / "Program Files" / "Google" / "Chrome" / "Application"
        program = _file(folder / "chrome.exe")
        (folder / "158.0.7000.9").mkdir()
        (folder / "158.0.7000.86").mkdir()
        (folder / "SetupMetrics").mkdir()
        chrome = health.web(settings, mac.computer("win32")).items[0]
        assert (chrome.state, chrome.version) == (READY, "158.0.7000.86")
        assert chrome.found == str(program)
        assert not [key for key in mac.asked if "chrome" in key]

    def test_the_command_is_quoted_for_the_system(
        self, mac: Mac, settings: Settings
    ) -> None:
        (mac.browsers / "firefox" / "INSTALLATION_COMPLETE").unlink()
        spaced = replace(mac.computer("win32"), python=r"C:\My Tools\python.exe")
        firefox = _named(health.web(settings, spaced), "Firefox")
        assert firefox.command == (
            r'''"C:\My Tools\python.exe" -m playwright install firefox'''
        )
        plain = replace(mac.computer("win32"), python=r"C:\venv\python.exe")
        firefox = _named(health.web(settings, plain), "Firefox")
        assert firefox.command == r"C:\venv\python.exe -m playwright install firefox"
        unix = replace(mac.computer("linux"), python="/my tools/python")
        firefox = _named(health.web(settings, unix), "Firefox")
        assert firefox.command == "'/my tools/python' -m playwright install firefox"


class TestAndroid:
    def test_everything_in_place(self, mac: Mac, settings: Settings) -> None:
        section = health.android(settings, mac.computer())
        assert (section.state, section.summary) == (READY, "Ready")
        found = {item.name: (item.version, item.found) for item in section.items}
        assert found["Android SDK"] == ("", str(Path("~/Library/Android/sdk")))
        assert found["adb"][0] == "37.0.3"
        assert found["SDK build tools"][0] == "36.1.0"  # the newest, by its number
        assert found["Emulator program"][0] == "37.3.10.0"
        assert found["A device to run on"] == ("", "1 emulator")
        assert found["Java"] == ("21.0.1", str(mac.jdk))
        assert found["Node.js"][0] == "24.13.0"
        assert found["Appium"] == ("3.7.0", "/bin/appium")
        assert found["Appium driver uiautomator2"] == ("6.9.3", "/drivers/uiautomator2")
        assert all(not item.fix and not item.command for item in section.items)

    def test_no_sdk_at_all_is_not_set_up(self, mac: Mac, settings: Settings) -> None:
        mac.env.pop("ANDROID_HOME")
        (mac.home / "Library").rename(mac.home / "Elsewhere")
        section = health.android(settings, mac.computer())
        assert (section.state, section.summary) == (OFF, "Not set up")
        assert _named(section, "Android SDK").fix == NO_ANDROID_SDK
        assert _named(section, "adb").state == MISSING
        assert _named(section, "SDK build tools").state == MISSING

    def test_an_sdk_appium_would_not_find(self, mac: Mac, settings: Settings) -> None:
        mac.env.pop("ANDROID_HOME")
        section = health.android(settings, mac.computer())
        sdk = _named(section, "Android SDK")
        assert sdk.state == ATTENTION
        usual = Path("~/Library/Android/sdk")
        assert sdk.found == f"{usual}, and ANDROID_HOME is not set"
        assert sdk.command == f'export ANDROID_HOME="{mac.sdk}"'
        assert section.summary == "1 thing to put right"
        # Sentinel itself finds the tools in the usual place.
        assert _named(section, "adb").state == READY

    def test_a_variable_is_set_as_the_system_sets_it(
        self, mac: Mac, settings: Settings
    ) -> None:
        mac.env.pop("ANDROID_HOME")
        linux = _named(health.android(settings, mac.computer("linux")), "Android SDK")
        assert linux.command == f'export ANDROID_HOME="{mac.sdk}"'
        assert "~/.bashrc" in linux.fix and "zshrc" not in linux.fix
        windows = _named(health.android(settings, mac.computer("win32")), "Android SDK")
        assert windows.command == f'setx ANDROID_HOME "{mac.sdk}"'
        assert windows.fix.endswith(
            "Run it once, then start Sentinel from a new terminal."
        )
        on_a_mac = _named(health.android(settings, mac.computer()), "Android SDK")
        assert "~/.zshrc" in on_a_mac.fix

    def test_the_sdk_where_windows_keeps_it(self, mac: Mac, settings: Settings) -> None:
        mac.env.pop("ANDROID_HOME")
        on_windows = mac.home / "AppData" / "Local" / "Android"
        on_windows.parent.mkdir(parents=True)
        (mac.home / "Library" / "Android").rename(on_windows)
        (on_windows / "sdk").rename(on_windows / "Sdk")
        sdk = on_windows / "Sdk"
        (sdk / "platform-tools" / "adb").rename(sdk / "platform-tools" / "adb.exe")
        mac.said["adb.exe version"] = mac.said["adb version"]
        section = health.android(settings, mac.computer("win32"))
        found = _named(section, "Android SDK")
        assert found.command == f'setx ANDROID_HOME "{sdk}"'
        assert _named(section, "adb").state == READY

    def test_android_home_that_names_nothing(
        self, mac: Mac, settings: Settings
    ) -> None:
        mac.env["ANDROID_HOME"] = "/gone/sdk"
        sdk = _named(health.android(settings, mac.computer()), "Android SDK")
        assert sdk.state == ATTENTION
        assert sdk.found == "ANDROID_HOME names /gone/sdk, which is not there"

    def test_an_sdk_without_build_tools(self, mac: Mac, settings: Settings) -> None:
        for folder in sorted((mac.sdk / "build-tools").iterdir()):
            folder.rmdir()
        tools = _named(health.android(settings, mac.computer()), "SDK build tools")
        assert tools.state == MISSING
        (mac.sdk / "build-tools").rmdir()
        tools = _named(health.android(settings, mac.computer()), "SDK build tools")
        assert (tools.state, "Build-Tools" in tools.fix) == (MISSING, True)

    def test_sdk_root_counts_as_well(self, mac: Mac, settings: Settings) -> None:
        mac.env = {"ANDROID_SDK_ROOT": str(mac.sdk), "JAVA_HOME": str(mac.jdk)}
        section = health.android(settings, mac.computer())
        assert _named(section, "Android SDK").state == READY

    def test_no_device(self, mac: Mac, settings: Settings) -> None:
        (mac.home / ".android" / "avd" / "Pixel_9.ini").unlink()
        device = _named(health.android(settings, mac.computer()), "A device to run on")
        assert device.state == MISSING
        assert "Device Manager" in device.fix

    def test_emulators_that_cannot_start(self, mac: Mac, settings: Settings) -> None:
        (mac.sdk / "emulator" / "emulator").unlink()
        section = health.android(settings, mac.computer())
        program = _named(section, "Emulator program")
        assert (program.state, program.optional) == (MISSING, True)
        device = _named(section, "A device to run on")
        assert device.state == ATTENTION
        assert device.fix.startswith("They cannot be started")

    def test_a_phone_needs_no_emulator(self, mac: Mac, settings: Settings) -> None:
        (mac.sdk / "emulator" / "emulator").unlink()
        mac.said["adb devices -l"] = (
            0,
            "List of devices attached\nR58N device usb:1 model:SM_A546B\n",
        )
        mac.said["adb -s R58N shell getprop sys.boot_completed"] = (0, "1\n")
        section = health.android(settings, mac.computer())
        device = _named(section, "A device to run on")
        assert (device.state, device.found) == (
            READY,
            "1 emulator, 1 phone (1 running)",
        )
        assert section.state == READY

    def test_java_on_the_path_only(self, mac: Mac, settings: Settings) -> None:
        mac.env.pop("JAVA_HOME")
        mac.programs["java"] = "/usr/bin/java"
        java = _named(health.android(settings, mac.computer()), "Java")
        assert (java.state, java.version) == (READY, "21.0.1")
        assert "JAVA_HOME is not set" in java.found

    def test_java_home_that_holds_no_java(self, mac: Mac, settings: Settings) -> None:
        mac.env["JAVA_HOME"] = "/gone/jdk"
        mac.programs["java"] = "/usr/bin/java"
        java = _named(health.android(settings, mac.computer()), "Java")
        assert java.state == ATTENTION
        assert java.found == "JAVA_HOME names /gone/jdk, which holds no Java"
        assert java.command == f'export JAVA_HOME="{mac.jdk}"'

    def test_no_java(self, mac: Mac, settings: Settings) -> None:
        mac.env.pop("JAVA_HOME")
        java = _named(health.android(settings, mac.computer()), "Java")
        assert java.state == MISSING
        assert java.command.startswith("brew install openjdk@17\nexport JAVA_HOME=")

    def test_a_java_that_is_only_a_stub(self, mac: Mac, settings: Settings) -> None:
        # A Mac has /usr/bin/java even with no Java behind it: it fails when run.
        mac.env["JAVA_HOME"] = "/gone/jdk"
        mac.programs["java"] = "/usr/bin/java"
        mac.said["java -XshowSettings:properties -version"] = (1, "Unable to locate")
        java = _named(health.android(settings, mac.computer()), "Java")
        assert java.state == MISSING
        assert java.found == "None under JAVA_HOME (/gone/jdk), and none on the PATH"

    def test_the_java_of_android_studio(self, mac: Mac, settings: Settings) -> None:
        mac.env.pop("JAVA_HOME")
        studio = mac.root / "Applications" / "Android Studio.app" / "Contents"
        _file(studio / "jbr" / "Contents" / "Home" / "bin" / "java")
        java = _named(health.android(settings, mac.computer()), "Java")
        assert java.state == MISSING
        assert java.fix.startswith("Android Studio brings a Java")
        home = studio / "jbr" / "Contents" / "Home"
        assert java.command == f'export JAVA_HOME="{home}"'

    def test_java_on_windows(self, mac: Mac, settings: Settings) -> None:
        # Its program is java.exe there: the one under JAVA_HOME is found.
        (mac.jdk / "bin" / "java").rename(mac.jdk / "bin" / "java.exe")
        mac.said["java.exe -XshowSettings:properties -version"] = mac.said[
            "java -XshowSettings:properties -version"
        ]
        java = _named(health.android(settings, mac.computer("win32")), "Java")
        assert (java.state, java.version) == (READY, "21.0.1")
        assert _named(health.android(settings, mac.computer()), "Java").state == MISSING

    def test_no_java_on_another_system(self, mac: Mac, settings: Settings) -> None:
        mac.env.pop("JAVA_HOME")
        linux = _named(health.android(settings, mac.computer("linux")), "Java")
        # No one command installs a Java on every Linux: none is given.
        assert (linux.state, linux.command) == (MISSING, "")
        assert linux.fix.startswith("Install a Java development kit")
        windows = _named(health.android(settings, mac.computer("win32")), "Java")
        assert windows.command == "winget install EclipseAdoptium.Temurin.17.JDK"

    def test_the_java_of_android_studio_on_another_system(
        self, mac: Mac, settings: Settings
    ) -> None:
        mac.env.pop("JAVA_HOME")
        on_linux = mac.root / "opt" / "android-studio" / "jbr"
        _file(on_linux / "bin" / "java")
        java = _named(health.android(settings, mac.computer("linux")), "Java")
        assert java.fix.startswith("Android Studio brings a Java")
        assert java.command == f'export JAVA_HOME="{on_linux}"'
        on_windows = mac.root / "Program Files" / "Android" / "Android Studio" / "jbr"
        _file(on_windows / "bin" / "java.exe")
        java = _named(health.android(settings, mac.computer("win32")), "Java")
        assert java.command == f'setx JAVA_HOME "{on_windows}"'

    def test_kvm_is_looked_for_on_linux_only(
        self, mac: Mac, settings: Settings
    ) -> None:
        names = [item.name for item in health.android(settings, mac.computer()).items]
        assert "KVM" not in names
        names = [
            item.name for item in health.android(settings, mac.computer("win32")).items
        ]
        assert "KVM" not in names
        section = health.android(settings, mac.computer("linux"))
        kvm = _named(section, "KVM")
        assert (kvm.state, kvm.found) == (
            MISSING,
            f"{mac.root / 'dev' / 'kvm'} is not there",
        )
        assert kvm.fix.startswith("Switch on virtualisation")
        # A phone runs cards without it, so the platform is ready all the same.
        assert kvm.optional and section.state == READY

    def test_kvm_this_user_may_not_use(self, mac: Mac, settings: Settings) -> None:
        _file(mac.root / "dev" / "kvm")
        kvm = _named(health.android(settings, mac.computer("linux")), "KVM")
        assert (kvm.state, kvm.found) == (READY, str(mac.root / "dev" / "kvm"))
        mac.may_use_kvm = False
        kvm = _named(health.android(settings, mac.computer("linux")), "KVM")
        assert kvm.state == ATTENTION and kvm.found.endswith("you may not use it")
        assert kvm.command == "sudo gpasswd -a $USER kvm"

    def test_no_appium(self, mac: Mac, settings: Settings) -> None:
        del mac.programs["appium"], mac.programs["node"]
        section = health.android(settings, mac.computer())
        assert _named(section, "Node.js").command == "brew install node"
        linux = health.android(settings, mac.computer("linux"))
        assert _named(linux, "Node.js").command == ""
        windows = health.android(settings, mac.computer("win32"))
        assert _named(windows, "Node.js").command == "winget install OpenJS.NodeJS.LTS"
        assert _named(windows, "Appium").command == "npm install -g appium"
        assert _named(section, "Appium").command == "npm install -g appium"
        driver = _named(section, "Appium driver uiautomator2")
        assert (driver.state, driver.found) == (MISSING, "Needs Appium first")
        assert section.summary == "3 things to put right"

    def test_no_driver(self, mac: Mac, settings: Settings) -> None:
        only = {"xcuitest": DRIVERS["xcuitest"]}
        mac.said["appium driver list --installed --json"] = (0, json.dumps(only))
        driver = _named(
            health.android(settings, mac.computer()), "Appium driver uiautomator2"
        )
        assert (driver.state, driver.found) == (MISSING, "Not installed")
        assert driver.command == "appium driver install uiautomator2"

    def test_a_driver_for_another_appium(self, mac: Mac, settings: Settings) -> None:
        old = {"uiautomator2": {**DRIVERS["uiautomator2"], "appiumVersion": "^2.4.1"}}
        said = "✔ Listing installed drivers\n" + json.dumps(old)
        mac.said["appium driver list --installed --json"] = (0, said)
        driver = _named(
            health.android(settings, mac.computer()), "Appium driver uiautomator2"
        )
        assert (driver.state, driver.version) == (ATTENTION, "6.9.3")
        assert driver.found == "Made for Appium ^2.4.1, and Appium 3.7.0 is installed"
        assert driver.command == "appium driver update uiautomator2"

    def test_drivers_that_cannot_be_read(self, mac: Mac, settings: Settings) -> None:
        mac.said["appium driver list --installed --json"] = (1, "\nIt broke\nhere\n")
        driver = _named(
            health.android(settings, mac.computer()), "Appium driver uiautomator2"
        )
        assert (driver.state, driver.found) == (ATTENTION, "It broke")

    def test_appium_that_does_not_start(self, mac: Mac, settings: Settings) -> None:
        mac.said["appium --version"] = (1, "node: bad option\n")
        server = _named(health.android(settings, mac.computer()), "Appium")
        assert (server.state, server.found) == (ATTENTION, "node: bad option")

    def test_appium_that_is_running(self, mac: Mac, settings: Settings) -> None:
        mac.up = True
        server = _named(health.android(settings, mac.computer()), "Appium")
        assert server.found == "/bin/appium, running at http://127.0.0.1:4723"

    def test_appium_that_nobody_starts(self, mac: Mac, settings: Settings) -> None:
        mobile = replace(settings.mobile, start_appium=False)
        section = health.android(replace(settings, mobile=mobile), mac.computer())
        server = _named(section, "Appium")
        assert (server.state, server.command) == (ATTENTION, "appium")
        assert "runs do not start it" in server.found
        mac.up = True
        section = health.android(replace(settings, mobile=mobile), mac.computer())
        assert _named(section, "Appium").state == READY

    def test_appium_on_another_computer(self, mac: Mac, settings: Settings) -> None:
        mobile = replace(settings.mobile, appium_url="http://10.0.0.7:4723")
        far = replace(settings, mobile=mobile)
        del mac.programs["appium"], mac.programs["node"]
        section = health.android(far, mac.computer())
        server = _named(section, "Appium")
        assert (server.state, server.found) == (
            MISSING,
            "Nothing answers at http://10.0.0.7:4723",
        )
        assert "Node.js" not in [item.name for item in section.items]
        mac.up = True
        section = health.android(far, mac.computer())
        assert _named(section, "Appium").state == READY
        assert section.state == READY


class TestIos:
    def test_everything_in_place(self, mac: Mac, settings: Settings) -> None:
        section = health.ios(settings, mac.computer())
        assert (section.state, section.summary) == (READY, "Ready")
        found = {item.name: (item.version, item.found) for item in section.items}
        assert found["Xcode"] == ("27.2", "/Applications/Xcode.app/Contents/Developer")
        assert found["iOS simulator runtime"] == ("26.5", "iOS 17.5, 26.5")
        assert found["A device to run on"] == ("", "2 simulators (1 running)")
        assert found["Appium driver xcuitest"] == ("10.43.1", "/drivers/xcuitest")

    def test_not_a_mac(self, mac: Mac, settings: Settings) -> None:
        section = health.ios(settings, mac.computer("linux"))
        assert (section.state, section.summary) == (OFF, "Not set up")
        assert [item.name for item in section.items] == ["A Mac"]

    def test_no_xcode(self, mac: Mac, settings: Settings) -> None:
        for name in ("xcrun", "xcode-select", "xcodebuild"):
            del mac.programs[name]
        section = health.ios(settings, mac.computer())
        assert section.state == OFF
        xcode = section.items[0]
        assert (xcode.state, xcode.command) == (MISSING, "")
        assert "App Store" in xcode.fix
        # What does not depend on Xcode is still looked at.
        assert _named(section, "Appium").state == READY
        assert "iOS simulator runtime" not in [item.name for item in section.items]

    def test_only_the_command_line_tools(self, mac: Mac, settings: Settings) -> None:
        mac.said["xcode-select -p"] = (0, "/Library/Developer/CommandLineTools\n")
        xcode = health.ios(settings, mac.computer()).items[0]
        assert xcode.state == MISSING
        assert xcode.found == "Only its command line tools are installed"
        assert xcode.command.startswith("sudo xcode-select -s ")

    def test_a_licence_nobody_agreed_to(self, mac: Mac, settings: Settings) -> None:
        mac.said["xcodebuild -version"] = (69, "You have not agreed to the licence\n")
        section = health.ios(settings, mac.computer())
        xcode = section.items[0]
        assert (xcode.state, xcode.command) == (
            ATTENTION,
            "sudo xcodebuild -license accept",
        )
        assert section.state == ATTENTION

    def test_a_first_start_not_finished(self, mac: Mac, settings: Settings) -> None:
        mac.said["xcodebuild -checkFirstLaunchStatus"] = (69, "")
        xcode = health.ios(settings, mac.computer()).items[0]
        assert (xcode.state, xcode.version) == (ATTENTION, "27.2")
        assert xcode.command == "sudo xcodebuild -runFirstLaunch"

    def test_no_runtime(self, mac: Mac, settings: Settings) -> None:
        watch = {"runtimes": [RUNTIMES[2], RUNTIMES[3]]}
        mac.said["xcrun simctl list runtimes --json"] = (0, json.dumps(watch))
        mac.said["xcrun simctl list devices --json"] = (0, json.dumps({"devices": {}}))
        section = health.ios(settings, mac.computer())
        runtime = _named(section, "iOS simulator runtime")
        assert (runtime.state, runtime.found) == (MISSING, "None is installed")
        assert runtime.command == "xcodebuild -downloadPlatform iOS"
        assert _named(section, "A device to run on").state == MISSING
        assert section.summary == "2 things to put right"

    def test_runtimes_that_cannot_be_read(self, mac: Mac, settings: Settings) -> None:
        mac.said["xcrun simctl list runtimes --json"] = (1, "simctl: no such thing\n")
        runtime = _named(health.ios(settings, mac.computer()), "iOS simulator runtime")
        assert (runtime.state, runtime.found) == (ATTENTION, "simctl: no such thing")


class TestExtras:
    def test_both_installed(self, mac: Mac, settings: Settings) -> None:
        section = health.extras(settings, mac.computer())
        assert section.summary == "Ready"
        assert [(item.name, item.version) for item in section.items] == [
            ("mitmproxy", "12.3.1"),
            ("idevicesyslog", "1.4.0"),
        ]

    def test_none_installed_is_no_fault(self, mac: Mac, settings: Settings) -> None:
        del mac.programs["mitmdump"], mac.programs["idevicesyslog"]
        section = health.extras(settings, mac.computer())
        assert (section.state, section.summary) == (READY, "2 extras not installed")
        assert section.items[0].command == "brew install mitmproxy"
        assert section.items[1].command == "brew install libimobiledevice"

    def test_the_proxy_beside_python_comes_first(
        self, mac: Mac, settings: Settings
    ) -> None:
        beside = _file(mac.root / "venv" / "bin" / "mitmdump")
        section = health.extras(settings, mac.computer())
        assert section.items[0].found == str(beside)

    def test_the_proxy_beside_python_on_windows(
        self, mac: Mac, settings: Settings
    ) -> None:
        del mac.programs["mitmdump"]
        beside = _file(mac.root / "venv" / "bin" / "mitmdump.exe")
        mac.said["mitmdump.exe --version"] = mac.said["mitmdump --version"]
        proxy = health.extras(settings, mac.computer("win32")).items[0]
        assert (proxy.state, proxy.found) == (READY, str(beside))

    def test_no_iphone_log_off_a_mac(self, mac: Mac, settings: Settings) -> None:
        section = health.extras(settings, mac.computer("linux"))
        assert [item.name for item in section.items] == ["mitmproxy"]

    def test_the_proxy_is_installed_without_brew_off_a_mac(
        self, mac: Mac, settings: Settings
    ) -> None:
        del mac.programs["mitmdump"]
        for system in ("linux", "win32"):
            proxy = health.extras(settings, mac.computer(system)).items[0]
            assert proxy.command == 'pip install "shirdal-sentinel[network]"'


class TestAllOfIt:
    def test_every_platform_in_order(self, mac: Mac, settings: Settings) -> None:
        found = health.check(settings, mac.computer())
        assert [section.key for section in found] == [WEB, ANDROID, IOS, EXTRAS]
        assert health.healthy(found)
        assert health.healthy(found, asked_by_name=True)

    def test_only_the_ones_named(self, mac: Mac, settings: Settings) -> None:
        found = health.check(settings, mac.computer(), only=[IOS, WEB])
        assert [section.key for section in found] == [WEB, IOS]
        assert not [key for key in mac.asked if key.startswith(("adb", "java"))]

    def test_a_platform_never_set_up(self, mac: Mac, settings: Settings) -> None:
        found = health.check(settings, mac.computer("linux"), only=[IOS])
        assert health.healthy(found)
        assert not health.healthy(found, asked_by_name=True)

    def test_something_to_put_right(self, mac: Mac, settings: Settings) -> None:
        del mac.programs["appium"]
        assert not health.healthy(health.check(settings, mac.computer()))

    def test_as_lines(self, mac: Mac, settings: Settings) -> None:
        del mac.programs["mitmdump"]
        mac.env.pop("ANDROID_HOME")
        text = health.format_sections(health.check(settings, mac.computer()))
        lines = text.splitlines()
        assert "Android: 1 thing to put right" in lines
        assert any(line.startswith("  ✓ adb ") and "37.0.3" in line for line in lines)
        assert any(line.startswith("  ! Android SDK ") for line in lines)
        assert f'      $ export ANDROID_HOME="{mac.sdk}"' in lines
        assert any(line.startswith("  – mitmproxy (optional)") for line in lines)
        assert "      $ brew install mitmproxy" in lines
        assert "iOS: Ready" in lines

    def test_as_data(self, mac: Mac, settings: Settings) -> None:
        found = health.as_dicts(health.check(settings, mac.computer(), only=[IOS]))
        assert json.loads(json.dumps(found)) == found
        assert (found[0]["key"], found[0]["state"]) == (IOS, READY)
        assert found[0]["items"][0]["name"] == "Xcode"
        assert set(found[0]["items"][0]) == {
            "name",
            "state",
            "version",
            "found",
            "about",
            "fix",
            "command",
            "optional",
        }

    def test_this_computer_can_be_asked(self, settings: Settings) -> None:
        # The real thing: whatever is here, the check comes back with an answer.
        found = health.check(settings, only=[WEB, EXTRAS])
        assert [section.key for section in found] == [WEB, EXTRAS]
        assert all(section.items for section in found)


class TestCommand:
    @pytest.fixture(autouse=True)
    def _project(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)

    def _answer(self, monkeypatch: pytest.MonkeyPatch, found: list[Section]) -> list:
        asked: list = []

        def check(_settings: Settings, only: list[str]) -> list[Section]:
            asked.append(list(only))
            return found

        monkeypatch.setattr(health, "check", check)
        return asked

    def test_all_fine(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        web = Section(WEB, "Web", "public", "", (Item("Google Chrome", version="1.2"),))
        asked = self._answer(monkeypatch, [web])
        assert main(["health"]) == 0
        assert asked == [[]]
        assert "Web: Ready" in capsys.readouterr().out

    def test_a_platform_asked_for_must_be_ready(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        off = Section(ANDROID, "Android", "android", "", (Item("SDK", MISSING),), "SDK")
        asked = self._answer(monkeypatch, [off])
        assert main(["health"]) == 0
        assert main(["health", "android"]) == 1
        assert asked == [[], ["android"]]
        assert "Android: Not set up" in capsys.readouterr().out

    def test_something_missing(self, monkeypatch: pytest.MonkeyPatch) -> None:
        items = (
            Item("Xcode"),
            Item("Appium", MISSING, command="npm install -g appium"),
        )
        self._answer(monkeypatch, [Section(IOS, "iOS", "phone_iphone", "", items)])
        assert main(["health"]) == 1

    def test_as_json(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        web = Section(WEB, "Web", "public", "", (Item("Google Chrome", version="1.2"),))
        self._answer(monkeypatch, [web])
        assert main(["health", "web", "--json"]) == 0
        printed = json.loads(capsys.readouterr().out)
        assert printed[0]["summary"] == "Ready"
        assert printed[0]["items"][0]["version"] == "1.2"

    def test_an_unknown_platform_is_refused(self) -> None:
        with pytest.raises(SystemExit):
            main(["health", "windows"])


class TestOnThePage:
    def test_the_look_of_an_item(self) -> None:
        assert item_look(Item("A")) == ("check_circle", "var(--s-good)")
        assert item_look(Item("A", ATTENTION))[0] == "warning"
        assert item_look(Item("A", MISSING))[0] == "cancel"
        # An extra that is not there is grey, and no alarm.
        assert item_look(Item("A", MISSING, optional=True))[0] == (
            "remove_circle_outline"
        )
        assert item_look(Item("A", optional=True))[0] == "check_circle"

    def test_a_platform_opens_when_there_is_something_to_do(self) -> None:
        ready = Section(WEB, "Web", "public", "", (Item("A"),))
        wrong = Section(WEB, "Web", "public", "", (Item("A", MISSING),))
        off = Section(IOS, "iOS", "phone_iphone", "", (Item("A", MISSING),), "A")
        assert [opens(section) for section in (ready, wrong, off)] == [
            False,
            True,
            False,
        ]

    def test_the_look_of_a_platform(self) -> None:
        ready = Section(WEB, "Web", "public", "", (Item("A"),))
        off = Section(IOS, "iOS", "phone_iphone", "", (Item("A", MISSING),), "A")
        spare = (Item("A", MISSING, optional=True), Item("B", optional=True))
        extras = Section(EXTRAS, "Extras", "extension", "", spare)
        assert section_look(ready)[0] == "check_circle"
        assert section_look(off)[0] == "remove_circle_outline"
        # Extras that nobody installed are no success and no alarm.
        assert section_look(extras)[0] == "remove_circle_outline"
        there = Section(EXTRAS, "Extras", "extension", "", (Item("B", optional=True),))
        assert section_look(there)[0] == "check_circle"


class TestTheComputerAtTheEdges:
    def test_where_programs_are_looked_for_on_each_system(self, tmp_path: Path) -> None:
        env = {
            "PROGRAMFILES": r"C:\Program Files",
            "PROGRAMFILES(X86)": r"C:\Program Files (x86)",
        }
        windows = Computer(env=env, home=tmp_path, system="win32")
        assert windows.apps == (
            Path(env["PROGRAMFILES"]),
            Path(env["PROGRAMFILES(X86)"]),
        )
        # A Windows that names none of them has nowhere to look, and says so.
        assert Computer(env={}, home=tmp_path, system="win32").apps == ()
        linux = Computer(env={}, home=tmp_path, system="linux")
        assert linux.apps is not None and linux.apps[0] == tmp_path
        assert Path("/opt") in linux.apps
        assert Computer(env={}, home=tmp_path, system="darwin").apps == (
            Path("/Applications"),
        )
        own = (tmp_path / "apps",)
        assert Computer(env=env, system="win32", apps=own).apps == own

    def test_a_system_it_has_no_name_for_is_read_as_linux(self, tmp_path: Path) -> None:
        other = Computer(env={}, home=tmp_path, system="freebsd14")
        assert not other.windows and not other.linux
        assert other.by_system("mac", "linux", "windows") == "linux"
        assert other.program("java") == "java"
        assert other.set_variable("JAVA_HOME", "/jdk") == 'export JAVA_HOME="/jdk"'
        assert "bashrc" in other.new_terminal()
        windows = Computer(env={}, home=tmp_path, system="win32")
        assert windows.by_system("mac", "linux") == ""
        assert windows.quoted(r"C:\a b\python.exe") == r'"C:\a b\python.exe"'
        assert windows.quoted(r"C:\ab\python.exe") == r"C:\ab\python.exe"

    def test_windows_with_nowhere_to_look(self, mac: Mac, settings: Settings) -> None:
        nowhere = replace(mac.computer("win32"), apps=())
        section = health.web(settings, nowhere)
        assert section.items[0].state == MISSING
        mac.env.pop("JAVA_HOME")
        java = _named(health.android(settings, nowhere), "Java")
        assert java.command == "winget install EclipseAdoptium.Temurin.17.JDK"

    def test_a_browser_on_windows_whose_version_cannot_be_told(
        self, mac: Mac, settings: Settings
    ) -> None:
        folder = mac.root / "Program Files" / "Microsoft" / "Edge" / "Application"
        _file(folder / "msedge.exe")
        (folder / "not-a-version").mkdir()
        edge = _named(health.web(settings, mac.computer("win32")), "Microsoft Edge")
        assert (edge.state, edge.version) == (READY, "")
        # The newest by its numbers, not by how its name sorts.
        (folder / "99.0.1").mkdir()
        (folder / "158.0.4370.45").mkdir()
        edge = _named(health.web(settings, mac.computer("win32")), "Microsoft Edge")
        assert edge.version == "158.0.4370.45"

    def test_arm_by_any_of_its_names(self, mac: Mac, settings: Settings) -> None:
        for machine in ("AARCH64", "arm64", "armv7l"):
            chrome = health.web(settings, mac.computer("linux", machine)).items[0]
            assert chrome.found == "It has no build for Linux on ARM", machine
        for machine in ("x86_64", "AMD64", ""):
            chrome = health.web(settings, mac.computer("linux", machine)).items[0]
            assert chrome.found != "It has no build for Linux on ARM", machine
        # On Windows and on a Mac, ARM has its Chrome.
        windows = health.web(settings, mac.computer("win32", "ARM64")).items[0]
        assert windows.found == "Not installed"
