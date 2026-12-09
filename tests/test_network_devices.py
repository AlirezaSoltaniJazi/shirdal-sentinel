"""Pointing a device at the proxy, and making it trust the proxy's certificate."""

import hashlib
import json
import shutil
import sqlite3
import subprocess
from pathlib import Path

import pytest
from test_network import _line, _wait_for, fake_proxy

from sentinel import network, network_devices, pytest_plugin
from sentinel.config import CaptureSettings, Settings
from sentinel.devices import EMULATOR, PHONE, RUNNING, SIMULATOR, Device, Tools
from sentinel.engine.device import DeviceOpen
from sentinel.engine.runner import RunOptions
from sentinel.network import AUTHORITY_NAME, RUN_FILE, Authority
from sentinel.network_devices import (
    IN_DOWNLOADS,
    NOT_KNOWN,
    NOT_TRUSTED,
    ON_DEVICE,
    TRUSTED,
    RunNetwork,
    by_hand,
    can_point,
    point,
    points_here,
    proxy_of,
    trust,
    trust_of,
    trust_store,
    unpoint,
    untrust,
)
from sentinel.platforms import Platform
from sentinel.pytest_plugin import _network_log

ADB, XCRUN = "/sdk/platform-tools/adb", "/usr/bin/xcrun"
TOOLS = Tools(adb=ADB, emulator=None, xcrun=XCRUN)
PIXEL = Device(
    Platform.ANDROID,
    EMULATOR,
    "Pixel_9",
    "Pixel 9",
    "Android 16",
    RUNNING,
    "emulator-5554",
)
PHONE_ON_CABLE = Device(
    Platform.ANDROID, PHONE, "R58N", "Galaxy S24", "Android 15", RUNNING, "R58N"
)
IPHONE_17 = Device(
    Platform.IOS, SIMULATOR, "SIM-1", "iPhone 17", "iOS 26.5", RUNNING, "SIM-1"
)
REAL_IPHONE = Device(Platform.IOS, PHONE, "00008130-A", "Ada's iPhone", state=RUNNING)
OFF_PIXEL = Device(Platform.ANDROID, EMULATOR, "Pixel_8", "Pixel 8")


class FakeAdb:
    """Stands in for ``adb`` and ``xcrun``: it remembers what a device was told.

    ``rootable`` is whether the device gives root, as an emulator without the
    Play Store does. ``stored`` is the SHA-256 of the certificate that lies
    in the system's store, when one does.
    """

    def __init__(self, rootable: bool = False, proxy: str = "null") -> None:
        self.rootable = rootable
        self.root = False
        self.proxy = proxy
        self.stored = ""
        self.script_says = "trusted"
        self.asked: list[list[str]] = []
        self.pushed: dict[str, str] = {}
        self.scripts: list[str] = []

    def said(self, *words: str) -> list[list[str]]:
        """The commands that had these words, in this order."""
        return [c for c in self.asked if all(word in c for word in words)]

    def _shell(self, command: list[str]) -> tuple[int, str]:
        if command[:2] == ["id", "-u"]:
            return 0, "0\n" if self.root else "2000\n"
        if command[:3] == ["settings", "get", "global"]:
            return 0, self.proxy + "\n"
        if command[:3] == ["settings", "put", "global"]:
            self.proxy = command[4]
            return 0, ""
        if command[0] == "sha256sum":
            if not self.stored:
                return 1, "sha256sum: No such file or directory"
            return 0, f"{self.stored}  {command[1]}\n"
        if command[0] == "sh":
            return 0, f"some noise\n{self.script_says}\n"
        return 0, ""

    def __call__(self, command: list[str], timeout_s: float = 20) -> tuple[int, str]:
        del timeout_s
        self.asked.append(command)
        if command[0] == XCRUN:
            return 0, ""
        rest = command[3:]
        if rest[0] == "shell":
            return self._shell(rest[1:])
        if rest[0] == "root":
            self.root = self.rootable
            if not self.rootable:
                return 0, "adbd cannot run as root in production builds\n"
            return 0, "restarting adbd as root\n"
        if rest[0] == "unroot":
            self.root = False
        if rest[0] == "push":
            self.pushed[rest[2]] = rest[1]
            if rest[1].endswith("script.sh"):
                self.scripts.append(Path(rest[1]).read_text(encoding="utf-8"))
        return 0, ""


@pytest.fixture(name="authority")
def _authority(tmp_path: Path) -> Authority:
    made = Authority(tmp_path / "proxy")
    assert made.ensure() == ""
    return made


@pytest.fixture(autouse=True)
def _no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(network_devices.time, "sleep", lambda seconds: None)


def _store(home: Path, device: Device, fingerprints: list[bytes]) -> Path:
    """The file a simulator keeps its trusted certificates in, as Apple lays it out."""
    folder = home / "Library/Developer/CoreSimulator/Devices" / device.id
    folder = folder / "data/private/var/protected/trustd/private"
    folder.mkdir(parents=True)
    path = folder / "TrustStore.sqlite3"
    with sqlite3.connect(path) as book:
        book.execute(
            "CREATE TABLE tsettings(sha256 BLOB NOT NULL DEFAULT '', subj BLOB, "
            "tset BLOB, data BLOB, uuid BLOB NOT NULL DEFAULT '')"
        )
        for fingerprint in fingerprints:
            book.execute("INSERT INTO tsettings(sha256) VALUES (?)", (fingerprint,))
    return path


class TestTheProxyOfADevice:
    def test_an_emulator_reaches_this_computer_by_its_own_address(self) -> None:
        adb = FakeAdb()
        done = point(PIXEL, TOOLS, 8899, adb)
        assert done.success and "Pixel 9 sends its network" in done.message
        assert adb.proxy == "10.0.2.2:8899"
        assert adb.said("reverse") == []
        assert adb.asked[-1][:3] == [ADB, "-s", "emulator-5554"]
        assert proxy_of(PIXEL, TOOLS, adb) == "10.0.2.2:8899"
        assert points_here(PIXEL, TOOLS, 8899, adb)
        assert not points_here(PIXEL, TOOLS, 9000, adb)

    def test_a_phone_is_given_a_way_back_over_adb(self) -> None:
        adb = FakeAdb()
        assert point(PHONE_ON_CABLE, TOOLS, 8899, adb).success
        assert adb.said("reverse", "tcp:8899")[0][3:] == [
            "reverse",
            "tcp:8899",
            "tcp:8899",
        ]
        assert adb.proxy == "127.0.0.1:8899"

    def test_it_is_taken_away_again(self) -> None:
        adb = FakeAdb(proxy="127.0.0.1:8899")
        done = unpoint(PHONE_ON_CABLE, TOOLS, 8899, adb)
        assert done.success and "directly again" in done.message
        assert adb.proxy == ":0"
        assert adb.said("reverse", "--remove", "tcp:8899")
        assert proxy_of(PHONE_ON_CABLE, TOOLS, adb) == ""

    @pytest.mark.parametrize("value", ["null", "", ":0"])
    def test_a_device_without_one(self, value: str) -> None:
        assert proxy_of(PIXEL, TOOLS, FakeAdb(proxy=value)) == ""

    def test_only_an_android_device_that_runs_can_be_pointed(self) -> None:
        assert can_point(PIXEL) and can_point(PHONE_ON_CABLE)
        assert not can_point(IPHONE_17)
        assert not can_point(REAL_IPHONE)
        assert not can_point(OFF_PIXEL)
        adb = FakeAdb()
        assert not point(IPHONE_17, TOOLS, 8899, adb).success
        assert not unpoint(IPHONE_17, TOOLS, 8899, adb).success
        assert not point(PIXEL, Tools(), 8899, adb).success
        assert adb.asked == []

    def test_a_setting_the_device_refuses(self) -> None:
        def refuses(command: list[str], timeout_s: float = 20) -> tuple[int, str]:
            del timeout_s
            return (1, "error: closed") if "reverse" in command else (0, "")

        done = point(PHONE_ON_CABLE, TOOLS, 8899, refuses)
        assert not done.success and "error: closed" in done.message

    def test_the_others_are_set_by_hand(self) -> None:
        simulator = " ".join(by_hand(IPHONE_17, "192.168.1.5", 8899))
        assert "uses this Mac's" in simulator
        assert "127.0.0.1 and port 8899" in simulator
        assert "off again" in simulator
        iphone = " ".join(by_hand(REAL_IPHONE, "192.168.1.5", 8899))
        assert "server 192.168.1.5, port 8899" in iphone
        assert "http://mitm.it" in iphone and "Certificate Trust Settings" in iphone


class TestWhetherADeviceTrusts:
    def test_android_is_asked_for_the_certificate_itself(
        self, authority: Authority
    ) -> None:
        adb = FakeAdb()
        assert trust_of(PIXEL, TOOLS, authority, adb) == NOT_KNOWN
        adb.stored = hashlib.sha256(authority.certificate.read_bytes()).hexdigest()
        assert trust_of(PIXEL, TOOLS, authority, adb) == TRUSTED
        asked = adb.said("sha256sum")[-1][-1]
        assert asked == f"/system/etc/security/cacerts/{authority.android_name()}"

    def test_another_certificate_of_the_same_name_is_not_ours(
        self, authority: Authority
    ) -> None:
        adb = FakeAdb()
        adb.stored = hashlib.sha256(b"an older certificate").hexdigest()
        assert trust_of(PIXEL, TOOLS, authority, adb) == NOT_KNOWN

    def test_a_simulator_is_read_from_its_own_list(
        self, authority: Authority, tmp_path: Path
    ) -> None:
        adb = FakeAdb()
        assert trust_of(IPHONE_17, TOOLS, authority, adb, tmp_path) == NOT_TRUSTED
        store = _store(tmp_path, IPHONE_17, [b"another", authority.fingerprint()])
        assert trust_store(IPHONE_17, tmp_path) == store
        assert trust_of(IPHONE_17, TOOLS, authority, adb, tmp_path) == TRUSTED
        assert adb.asked == []

    def test_what_cannot_be_seen_from_here(
        self, authority: Authority, tmp_path: Path
    ) -> None:
        adb = FakeAdb()
        assert trust_of(REAL_IPHONE, TOOLS, authority, adb) == NOT_KNOWN
        assert trust_of(OFF_PIXEL, TOOLS, authority, adb) == NOT_KNOWN
        assert trust_of(PIXEL, Tools(), authority, adb) == NOT_KNOWN
        nothing = Authority(tmp_path / "none")
        assert trust_of(PIXEL, TOOLS, nothing, adb) == NOT_KNOWN


class TestTrusting:
    def test_a_device_with_root_takes_it_until_it_restarts(
        self, authority: Authority
    ) -> None:
        adb = FakeAdb(rootable=True)
        done = trust(PIXEL, TOOLS, authority, adb)
        assert done.success and "until it restarts" in done.message
        assert done.steps == ()
        assert adb.pushed[ON_DEVICE] == str(authority.certificate)
        ran = adb.said("shell", "sh")[0]
        assert ran[-1] == authority.android_name()
        script = adb.scripts[0]
        assert "mount -t tmpfs tmpfs $CERTS" in script
        assert "/apex/com.android.conscrypt/cacerts" in script
        # It is left as it was found: without root.
        assert adb.said("unroot") and not adb.root

    def test_a_device_that_had_root_keeps_it(self, authority: Authority) -> None:
        adb = FakeAdb(rootable=True)
        adb.root = True
        assert trust(PIXEL, TOOLS, authority, adb).success
        assert adb.said("root") == [] and adb.said("unroot") == []
        assert adb.root

    def test_a_script_that_fails_says_so(self, authority: Authority) -> None:
        adb = FakeAdb(rootable=True)
        adb.script_says = "failed"
        done = trust(PIXEL, TOOLS, authority, adb)
        assert not done.success and "could not be added: failed" in done.message

    def test_a_device_without_root_is_finished_by_hand(
        self, authority: Authority
    ) -> None:
        adb = FakeAdb(rootable=False)
        done = trust(PHONE_ON_CABLE, TOOLS, authority, adb)
        assert done.success and "Finish on the screen of Galaxy S24" in done.message
        assert adb.pushed[IN_DOWNLOADS] == str(authority.certificate)
        assert adb.said("am", "start", "android.settings.SECURITY_SETTINGS")
        assert any("CA certificate" in step for step in done.steps)
        assert any("sentinel-network-log.crt" in step for step in done.steps)
        assert adb.scripts == [] and adb.said("unroot") == []

    def test_by_hand_on_a_device_with_root_too_which_chrome_needs(
        self, authority: Authority
    ) -> None:
        adb = FakeAdb(rootable=True)
        done = trust(PIXEL, TOOLS, authority, adb, manual=True)
        assert done.success and done.steps
        assert adb.pushed[IN_DOWNLOADS] == str(authority.certificate)
        assert adb.said("root") == [] and adb.scripts == []
        assert "the menu at the top left" in " ".join(done.steps)
        # The one that goes among the system's says what Chrome needs.
        usual = trust(PIXEL, TOOLS, authority, FakeAdb(rootable=True))
        assert "Chrome reads only a certificate that was installed by hand" in (
            usual.message
        )

    def test_a_simulator_takes_it_at_once(self, authority: Authority) -> None:
        adb = FakeAdb()
        done = trust(IPHONE_17, TOOLS, authority, adb)
        assert done.success and done.message == "iPhone 17 trusts the certificate"
        assert adb.asked == [
            [
                XCRUN,
                "simctl",
                "keychain",
                "SIM-1",
                "add-root-cert",
                str(authority.certificate),
            ]
        ]

    def test_what_cannot_be_done_from_here(self, authority: Authority) -> None:
        adb = FakeAdb()
        assert "by hand" in trust(REAL_IPHONE, TOOLS, authority, adb).message
        assert "not running" in trust(OFF_PIXEL, TOOLS, authority, adb).message
        assert adb.asked == []

    def test_the_certificate_is_made_when_there_is_none(self, tmp_path: Path) -> None:
        fresh = Authority(tmp_path / "fresh")
        assert trust(IPHONE_17, TOOLS, fresh, FakeAdb()).success
        assert fresh.certificate.is_file()


class TestTakingTheTrustAway:
    def test_from_a_simulator(self, authority: Authority, tmp_path: Path) -> None:
        store = _store(tmp_path, IPHONE_17, [b"another", authority.fingerprint()])
        done = untrust(IPHONE_17, TOOLS, authority, FakeAdb(), tmp_path)
        assert done.success and "no longer trusts" in done.message
        with sqlite3.connect(store) as book:
            left = [row[0] for row in book.execute("SELECT sha256 FROM tsettings")]
        assert left == [b"another"]
        assert trust_of(IPHONE_17, TOOLS, authority, FakeAdb(), tmp_path) == NOT_TRUSTED

    def test_from_a_simulator_without_a_list(
        self, authority: Authority, tmp_path: Path
    ) -> None:
        done = untrust(IPHONE_17, TOOLS, authority, FakeAdb(), tmp_path)
        assert not done.success

    def test_from_a_device_with_root(self, authority: Authority) -> None:
        adb = FakeAdb(rootable=True)
        adb.script_says = "removed"
        done = untrust(PIXEL, TOOLS, authority, adb)
        assert done.success and "no longer trusts" in done.message
        assert "umount $CERTS" in adb.scripts[0]
        assert not adb.root

    def test_from_a_device_with_root_that_never_had_it(
        self, authority: Authority
    ) -> None:
        adb = FakeAdb(rootable=True)
        adb.script_says = "umount: Invalid argument"
        assert not untrust(PIXEL, TOOLS, authority, adb).success

    def test_one_installed_by_hand_on_a_device_with_root(
        self, authority: Authority
    ) -> None:
        adb = FakeAdb(rootable=True)
        done = untrust(PIXEL, TOOLS, authority, adb, manual=True)
        assert done.success and done.steps
        assert adb.said("am", "start", "com.android.settings.TRUSTED_CREDENTIALS_USER")
        assert adb.said("root") == [] and adb.scripts == []

    def test_from_a_device_without_root_by_hand(self, authority: Authority) -> None:
        adb = FakeAdb(rootable=False)
        done = untrust(PHONE_ON_CABLE, TOOLS, authority, adb)
        assert done.success
        assert adb.said("am", "start", "com.android.settings.TRUSTED_CREDENTIALS_USER")
        assert adb.said("rm", "-f", IN_DOWNLOADS)
        assert any(AUTHORITY_NAME in step for step in done.steps)


@pytest.mark.skipif(shutil.which("sh") is None, reason="there is no sh")
class TestTheScripts:
    @pytest.mark.parametrize("name", ["_TRUST", "_UNTRUST"])
    def test_a_shell_reads_them_without_complaint(self, name: str) -> None:
        script = getattr(network_devices, name)
        done = subprocess.run(
            ["sh", "-n"], input=script, capture_output=True, text=True, check=False
        )
        assert done.returncode == 0, done.stderr

    def test_a_script_reaches_the_device_with_the_line_ends_of_the_device(
        self,
    ) -> None:
        # Written as Windows writes a text, each line would end in a return,
        # which the shell of the device takes for a letter of the command.
        pushed: list[bytes] = []

        def run(command: list[str], timeout_s: float = 20) -> tuple[int, str]:
            del timeout_s
            if "push" in command:
                pushed.append(Path(command[command.index("push") + 1]).read_bytes())
            return 0, "trusted\n"

        device = Device(
            Platform.ANDROID, EMULATOR, "Pixel_9", "Pixel 9", state=RUNNING, serial="e"
        )
        script = network_devices._TRUST  # pylint: disable=protected-access
        # pylint: disable-next=protected-access
        said = network_devices._run_script(Tools(adb="adb"), run, device, script, "a.0")
        assert said == "trusted" and len(pushed) == 1
        assert b"\r" not in pushed[0] and pushed[0] == script.encode()

    def test_a_copy_that_fails_leaves_the_system_as_it_was(self) -> None:
        script = network_devices._TRUST  # pylint: disable=protected-access
        failed = script[script.index("if ! {") : script.index("rm -rf $COPY\nif")]
        assert "umount $CERTS" in failed and "exit 1" in failed
        # Everything is copied before the folder is laid over the system's.
        assert script.index("cp $APEX/* $COPY/") < script.index("mount -t tmpfs")


class TestARun:
    def test_it_reads_the_device_and_lets_it_go(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        proxy = fake_proxy(monkeypatch, tmp_path / "proxy", _line(), port=8123)
        adb = FakeAdb()
        net = RunNetwork(proxy, PIXEL, TOOLS, run=adb)
        assert net.begin() == ""
        assert adb.proxy == "10.0.2.2:8123" and proxy.running
        _wait_for(proxy, 1)
        written = tmp_path / "run" / RUN_FILE
        count = net.finish(written, lambda text: text.replace("Kind of Blue", "***"))
        assert count == 1
        assert adb.proxy == ":0" and not proxy.running
        text = written.read_text(encoding="utf-8")
        assert "Kind of Blue" not in text
        assert len(json.loads(text)["log"]["entries"]) == 1
        # A second finish does nothing.
        assert net.finish(written) == 0

    def test_without_a_folder_nothing_is_written(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        proxy = fake_proxy(monkeypatch, tmp_path, _line())
        adb = FakeAdb()
        net = RunNetwork(proxy, PIXEL, TOOLS, run=adb)
        assert net.begin() == ""
        _wait_for(proxy, 1)
        assert net.finish(None) == 0
        assert adb.proxy == ":0" and not proxy.running

    def test_a_device_someone_is_reading_is_left_alone(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        proxy = fake_proxy(monkeypatch, tmp_path)
        adb = FakeAdb(proxy="10.0.2.2:8899")
        net = RunNetwork(proxy, PIXEL, TOOLS, run=adb)
        assert "already uses a proxy" in net.begin()
        assert not proxy.running and adb.proxy == "10.0.2.2:8899"
        assert net.finish(tmp_path / RUN_FILE) == 0
        assert adb.proxy == "10.0.2.2:8899"

    def test_a_proxy_that_does_not_start_changes_nothing(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        proxy = fake_proxy(monkeypatch, tmp_path)
        monkeypatch.setattr(proxy, "start", lambda: "mitmproxy is not installed")
        adb = FakeAdb()
        net = RunNetwork(proxy, PIXEL, TOOLS, run=adb)
        assert net.begin() == "mitmproxy is not installed"
        assert adb.proxy == "null" and not net.started

    def test_runs_keep_it_only_when_asked_and_only_on_android(
        self, tmp_path: Path
    ) -> None:
        opened = DeviceOpen(device="Pixel 9", serial="emulator-5554")
        usual = Settings(root=tmp_path, cards_dir=tmp_path, data_dir=tmp_path)
        assert not usual.capture.network_log
        assert _network_log(usual, opened, Platform.ANDROID) is None
        asked = Settings(
            root=tmp_path,
            cards_dir=tmp_path,
            data_dir=tmp_path,
            capture=CaptureSettings(network_log=True),
        )
        assert _network_log(asked, opened, Platform.IOS) is None
        assert _network_log(asked, DeviceOpen(), Platform.ANDROID) is None

    def test_a_log_that_cannot_be_kept_is_said_once_and_the_run_goes_on(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        monkeypatch.setattr(pytest_plugin, "find_tools", Tools)
        monkeypatch.setattr(network, "find_program", lambda: None)
        monkeypatch.setattr(pytest_plugin, "_NOTES", [])
        asked = Settings(
            root=tmp_path,
            cards_dir=tmp_path,
            data_dir=tmp_path,
            capture=CaptureSettings(network_log=True),
        )
        opened = DeviceOpen(device="Pixel 9", serial="emulator-5554")
        assert _network_log(asked, opened, Platform.ANDROID) is None
        assert _network_log(asked, opened, Platform.ANDROID) is None
        notes = pytest_plugin._NOTES  # pylint: disable=protected-access
        assert len(notes) == 1
        assert notes[0].startswith("The network log was not kept: The network log")

    def test_what_a_run_keeps_is_written_whatever_it_came_to(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        proxy = fake_proxy(monkeypatch, tmp_path / "proxy", _line())
        adb = FakeAdb()
        net = RunNetwork(proxy, PIXEL, TOOLS, run=adb)
        assert net.begin() == ""
        _wait_for(proxy, 1)
        options = RunOptions(
            artifacts_dir=tmp_path / "run", secrets={"record": "Kind of Blue"}
        )
        pytest_plugin._keep(None, net, options)  # pylint: disable=protected-access
        text = (tmp_path / "run" / RUN_FILE).read_text(encoding="utf-8")
        assert "Kind of Blue" not in text and "shop.example" in text
        assert adb.proxy == ":0" and not proxy.running
