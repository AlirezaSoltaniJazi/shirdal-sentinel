"""How a device is made to use the proxy, and to trust its certificate.

Two things are changed on a device, and both are taken away again here:

* its proxy setting, so that what it asks of the internet goes through the
  proxy on this computer;
* one certificate it trusts, so that secure requests can be read too.

An Android device takes both over ``adb``. An iOS simulator takes the
certificate over ``xcrun simctl``; it has no network of its own, so it is
this Mac's proxy setting that decides where its requests go. A real iPhone
takes both by hand, on its own screen.
"""

import hashlib
import sqlite3
import tempfile
import time
from contextlib import closing
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from sentinel import network
from sentinel.devices import EMULATOR, PHONE, Device, Run, Tools, run_program
from sentinel.network import AUTHORITY_NAME, Authority, Proxy
from sentinel.platforms import Platform

EMULATOR_HOST = "10.0.2.2"  # how an Android emulator names the computer it runs on
ROOT_TRIES = 12  # half a second each
NO_PROXY = ":0"  # the value that takes an Android device's proxy away at once
TRUSTED, NOT_TRUSTED, NOT_KNOWN = "trusted", "not trusted", "not known"
ON_DEVICE = "/data/local/tmp/sentinel-ca.pem"
SCRIPT_ON_DEVICE = "/data/local/tmp/sentinel-trust.sh"
IN_DOWNLOADS = "/sdcard/Download/sentinel-network-log.crt"
_SYSTEM = "/system/etc/security/cacerts"
_APEX = "/apex/com.android.conscrypt/cacerts"  # where Android 14 and later look
# Puts the certificate among the ones the system trusts, until the device
# restarts: the trusted certificates are copied to memory, ours is added, and
# that copy is laid over the system's folder. Nothing on the disk is changed.
# From Android 14 on every app reads another folder, so the copy is laid over
# that one too, for the processes apps are started from and the ones running.
_TRUST = f"""set -e
CERTS={_SYSTEM}
APEX={_APEX}
COPY=/data/local/tmp/sentinel-cacerts
NAME=$1
if mount | grep -q " on $CERTS type tmpfs"; then
  # The copy in memory is there from an earlier time: only ours is put in it.
  cp {ON_DEVICE} $CERTS/$NAME; chmod 644 $CERTS/$NAME
  chcon u:object_r:system_file:s0 $CERTS/$NAME
  echo trusted; exit 0
fi
rm -rf $COPY; mkdir -m 700 $COPY
if [ -d $APEX ]; then cp $APEX/* $COPY/; else cp $CERTS/* $COPY/; fi
cp {ON_DEVICE} $COPY/$NAME
mount -t tmpfs tmpfs $CERTS
if ! {{ cp $COPY/* $CERTS/ && chown root:root $CERTS/* && chmod 644 $CERTS/* \\
    && chcon u:object_r:system_file:s0 $CERTS/*; }}; then
  umount $CERTS; rm -rf $COPY; echo failed; exit 1
fi
rm -rf $COPY
if [ -d $APEX ]; then
  for Z in $(pidof zygote zygote64); do
    nsenter --mount=/proc/$Z/ns/mnt -- /bin/mount --bind $CERTS $APEX
    for P in $(ps -o PID -P $Z | grep -v PID); do
      nsenter --mount=/proc/$P/ns/mnt -- /bin/mount --bind $CERTS $APEX &
    done
  done
  wait
fi
echo trusted
"""
_UNTRUST = f"""CERTS={_SYSTEM}
APEX={_APEX}
if [ -d $APEX ]; then
  for Z in $(pidof zygote zygote64); do
    for P in $Z $(ps -o PID -P $Z | grep -v PID); do
      nsenter --mount=/proc/$P/ns/mnt -- /bin/umount $APEX 2>/dev/null &
    done
  done
  wait
fi
umount $CERTS && echo removed
"""
USER_STORE = (
    "An app reads a certificate that was installed by hand only when it was "
    "built to: debug builds usually are, and so is Chrome."
)
# Chrome brings its own list of authorities, and adds to it only what a person
# installed by hand: a certificate among the system's own it does not read.
CHROME = (
    "Chrome reads only a certificate that was installed by hand: for Chrome, "
    "choose 'Install it by hand' as well."
)
ANDROID_BY_HAND = (
    "The certificate is in the device's Downloads, and its Settings are open "
    "at Security.",
    "Go to 'Encryption & credentials'. On newer versions it is under 'More "
    "security settings'.",
    "Tap 'Install a certificate', then 'CA certificate', then 'Install anyway'.",
    "Choose 'sentinel-network-log.crt' from Downloads: the menu at the top "
    "left of the file chooser leads there.",
    USER_STORE,
)
ANDROID_REMOVE_BY_HAND = (
    "The device shows the certificates that were installed by hand.",
    f"Tap '{AUTHORITY_NAME}', then 'Remove'.",
)


@dataclass(frozen=True)
class Outcome:
    """What a change to a device came to."""

    success: bool = True
    message: str = ""
    # What a person still has to do on the device's own screen, in order.
    steps: tuple[str, ...] = ()


def can_point(device: Device) -> bool:
    """True when the device's proxy can be set from this computer."""
    return device.platform is Platform.ANDROID and device.running


def by_hand(device: Device, address: str, port: int) -> tuple[str, ...]:
    """How a person points a device at the proxy that cannot be pointed from here."""
    if device.platform is Platform.IOS and device.kind != PHONE:
        return (
            "An iOS simulator has no network of its own: it uses this Mac's.",
            "On the Mac open System Settings, Network, the connection in use, "
            "Details, Proxies.",
            f"Switch on 'Web proxy (HTTP)' and 'Secure web proxy (HTTPS)', both "
            f"with server 127.0.0.1 and port {port}.",
            "Everything this Mac asks of the internet then goes through the "
            "proxy, and the Mac's own browsers refuse secure pages, as the Mac "
            "does not trust the certificate. Switch both off again when you "
            "are done.",
        )
    return (
        "Switch on 'Other devices on this network' here, and have the device "
        "on the same Wi-Fi as this computer.",
        "On the device open Settings, Wi-Fi, the network in use, and set its "
        f"proxy to Manual: server {address}, port {port}.",
        "For secure requests: open http://mitm.it in the device's browser and "
        "install the certificate for its system.",
        "On an iPhone then switch it on under Settings, General, About, "
        "Certificate Trust Settings.",
        "Set the proxy back to Off when you are done.",
    )


def _adb(tools: Tools, run: Run, device: Device, *command: str) -> tuple[int, str]:
    code, said = run([tools.adb or "adb", "-s", device.serial, *command], 30.0)
    return code, said.strip()


def proxy_of(device: Device, tools: Tools, run: Run = run_program) -> str:
    """The proxy an Android device uses now, as ``host:port``; empty for none."""
    if not can_point(device) or tools.adb is None:
        return ""
    code, said = _adb(
        tools, run, device, "shell", "settings", "get", "global", "http_proxy"
    )
    value = said.splitlines()[-1].strip() if said else ""
    return "" if code or value in ("", "null", NO_PROXY) else value


def address_for(device: Device, port: int) -> str:
    """The address a device reaches this computer's proxy at."""
    host = EMULATOR_HOST if device.kind == EMULATOR else "127.0.0.1"
    return f"{host}:{port}"


def points_here(
    device: Device, tools: Tools, port: int, run: Run = run_program
) -> bool:
    """True when the device sends its network through this computer's proxy."""
    return proxy_of(device, tools, run) == address_for(device, port)


def point(device: Device, tools: Tools, port: int, run: Run = run_program) -> Outcome:
    """Make an Android device send its network through the proxy at ``port``.

    An emulator reaches this computer by an address of its own. A phone is
    given a way back over ``adb``, by cable or over the network, so the proxy
    need not be open to the whole network.
    """
    if not can_point(device) or tools.adb is None:
        return Outcome(False, f"{device.name} cannot be pointed at the proxy from here")
    if device.kind != EMULATOR:
        way = f"tcp:{port}"
        code, said = _adb(tools, run, device, "reverse", way, way)
        if code:
            return Outcome(False, f"The phone found no way back to the proxy: {said}")
    address = address_for(device, port)
    code, said = _adb(
        tools, run, device, "shell", "settings", "put", "global", "http_proxy", address
    )
    if code:
        return Outcome(False, f"The proxy could not be set on {device.name}: {said}")
    return Outcome(True, f"{device.name} sends its network through the proxy")


def unpoint(device: Device, tools: Tools, port: int, run: Run = run_program) -> Outcome:
    """Take the proxy away from an Android device again."""
    if not can_point(device) or tools.adb is None:
        return Outcome(False, f"{device.name} has no proxy that was set from here")
    code, said = _adb(
        tools, run, device, "shell", "settings", "put", "global", "http_proxy", NO_PROXY
    )
    if device.kind != EMULATOR:
        _adb(tools, run, device, "reverse", "--remove", f"tcp:{port}")
    if code:
        return Outcome(False, f"The proxy could not be taken away: {said}")
    return Outcome(True, f"{device.name} reaches the internet directly again")


def trust_store(device: Device, home: Path | None = None) -> Path | None:
    """The file an iOS simulator keeps the certificates it trusts in."""
    data = (home or Path.home()) / "Library" / "Developer" / "CoreSimulator"
    data = data / "Devices" / device.id / "data"
    places = ("private/var/protected/trustd/private", "Library/Keychains")
    for place in places:
        store = data / place / "TrustStore.sqlite3"
        if store.is_file():
            return store
    return None


def _in_store(store: Path, fingerprint: bytes, remove: bool = False) -> bool:
    """Whether a simulator trusts a certificate; or take that trust away."""
    address = str(store) if remove else f"file:{store}?mode=ro"
    try:
        with closing(sqlite3.connect(address, uri=not remove, timeout=5)) as book:
            if remove:
                book.execute("DELETE FROM tsettings WHERE sha256 = ?", (fingerprint,))
                book.commit()
                return True
            asked = "SELECT count(*) FROM tsettings WHERE sha256 = ?"
            return bool(book.execute(asked, (fingerprint,)).fetchone()[0])
    except sqlite3.Error:
        return False


def trust_of(
    device: Device,
    tools: Tools,
    authority: Authority,
    run: Run = run_program,
    home: Path | None = None,
) -> str:
    """Whether a device trusts the proxy's certificate, as far as can be seen.

    On Android only the system's own store can be read from outside: a
    certificate a person installed by hand is not seen here.
    """
    if not device.running or not authority.certificate.is_file():
        return NOT_KNOWN
    if device.platform is Platform.IOS:
        if device.kind == PHONE:
            return NOT_KNOWN
        store = trust_store(device, home)
        if store is None:
            return NOT_TRUSTED
        return TRUSTED if _in_store(store, authority.fingerprint()) else NOT_TRUSTED
    if tools.adb is None:
        return NOT_KNOWN
    # The file's name says only who the certificate is for: another one of
    # the same name may lie there, so it is the content that is compared.
    place = f"{_SYSTEM}/{authority.android_name()}"
    code, said = _adb(tools, run, device, "shell", "sha256sum", place)
    ours = hashlib.sha256(authority.certificate.read_bytes()).hexdigest()
    return TRUSTED if not code and said.split()[:1] == [ours] else NOT_KNOWN


def _is_root(tools: Tools, run: Run, device: Device) -> bool:
    code, said = _adb(tools, run, device, "shell", "id", "-u")
    return not code and said.strip() == "0"


def _as_root(tools: Tools, run: Run, device: Device) -> tuple[bool, bool]:
    """Ask for root on a device; returns whether it has it, and whether it had."""
    if _is_root(tools, run, device):
        return True, True
    _, said = _adb(tools, run, device, "root")
    if "cannot" in said.lower():  # a phone, or an emulator with the Play Store
        return False, False
    # The part of the device that answers adb restarts when it changes sides.
    for _ in range(ROOT_TRIES):
        time.sleep(0.5)
        if _is_root(tools, run, device):
            return True, False
    return False, False


def _run_script(
    tools: Tools, run: Run, device: Device, script: str, *given: str
) -> str:
    """Run a script on a device as root; returns what it printed last."""
    with tempfile.TemporaryDirectory() as folder:
        written = Path(folder) / "script.sh"
        # With the line ends of the device, not the ones Windows would write:
        # its shell takes the return at the end of each line for a letter.
        written.write_text(script, encoding="utf-8", newline="\n")
        _adb(tools, run, device, "push", str(written), SCRIPT_ON_DEVICE)
    _, said = _adb(tools, run, device, "shell", "sh", SCRIPT_ON_DEVICE, *given)
    _adb(tools, run, device, "shell", "rm", "-f", SCRIPT_ON_DEVICE, ON_DEVICE)
    return said.splitlines()[-1].strip() if said else ""


def _leave_root(tools: Tools, run: Run, device: Device, had: bool) -> None:
    if not had:
        _adb(tools, run, device, "unroot")
        _adb(tools, run, device, "wait-for-device")


def _trust_android(
    device: Device, tools: Tools, authority: Authority, run: Run, manual: bool
) -> Outcome:
    if tools.adb is None:
        return Outcome(False, "adb was not found")
    root, had = (False, False) if manual else _as_root(tools, run, device)
    if root:
        _adb(tools, run, device, "push", str(authority.certificate), ON_DEVICE)
        said = _run_script(tools, run, device, _TRUST, authority.android_name())
        _leave_root(tools, run, device, had)
        if said == "trusted":
            return Outcome(
                True,
                f"{device.name} trusts the certificate, for every app, until "
                f"it restarts. Start an app again that was already open. {CHROME}",
            )
        return Outcome(False, f"The certificate could not be added: {said or '?'}")
    # No root: a phone, or an emulator with the Play Store. A person installs
    # it, and the device asks them to confirm: that cannot be done from here.
    code, said = _adb(
        tools, run, device, "push", str(authority.certificate), IN_DOWNLOADS
    )
    if code:
        return Outcome(False, f"The certificate could not be copied over: {said}")
    _adb(
        tools,
        run,
        device,
        "shell",
        "am",
        "start",
        "-a",
        "android.settings.SECURITY_SETTINGS",
    )
    return Outcome(
        True, f"Finish on the screen of {device.name}", steps=ANDROID_BY_HAND
    )


def _untrust_android(device: Device, tools: Tools, run: Run, manual: bool) -> Outcome:
    if tools.adb is None:
        return Outcome(False, "adb was not found")
    root, had = (False, False) if manual else _as_root(tools, run, device)
    if root:
        said = _run_script(tools, run, device, _UNTRUST)
        _leave_root(tools, run, device, had)
        if said == "removed":
            return Outcome(True, f"{device.name} no longer trusts the certificate")
        return Outcome(
            False, "It was not among the system's certificates. A restart clears it."
        )
    _adb(tools, run, device, "shell", "rm", "-f", IN_DOWNLOADS)
    _adb(
        tools,
        run,
        device,
        "shell",
        "am",
        "start",
        "-a",
        "com.android.settings.TRUSTED_CREDENTIALS_USER",
    )
    return Outcome(
        True, f"Finish on the screen of {device.name}", steps=ANDROID_REMOVE_BY_HAND
    )


def trust(
    device: Device,
    tools: Tools,
    authority: Authority,
    run: Run = run_program,
    manual: bool = False,
) -> Outcome:
    """Make a device trust the proxy's certificate.

    An iOS simulator and an Android device with root take it at once. Any
    other Android device gets the file and the screen to install it on, and
    the steps come back for a person to follow. ``manual`` asks for that on
    a device with root too: it is the only certificate Chrome reads.
    """
    problem = authority.ensure()
    if problem:
        return Outcome(False, problem)
    if not device.running:
        return Outcome(False, f"{device.name} is not running")
    if device.platform is Platform.ANDROID:
        return _trust_android(device, tools, authority, run, manual)
    if device.kind == PHONE:
        return Outcome(False, "An iPhone installs the certificate by hand")
    command = [tools.xcrun or "xcrun", "simctl", "keychain", device.id]
    code, said = run([*command, "add-root-cert", str(authority.certificate)], 30.0)
    if code:
        return Outcome(False, f"The simulator did not take it: {said.strip()}")
    return Outcome(True, f"{device.name} trusts the certificate")


def untrust(
    device: Device,
    tools: Tools,
    authority: Authority,
    run: Run = run_program,
    home: Path | None = None,
    manual: bool = False,
) -> Outcome:
    """Take the trust in the proxy's certificate away from a device again.

    ``manual`` opens the place on an Android device where a certificate
    that was installed by hand is removed, whether or not it gives root.
    """
    if not device.running or not authority.certificate.is_file():
        return Outcome(False, f"{device.name} is not running")
    if device.platform is Platform.ANDROID:
        return _untrust_android(device, tools, run, manual)
    if device.kind == PHONE:
        return Outcome(False, "An iPhone removes the certificate by hand")
    store = trust_store(device, home)
    if store is None or not _in_store(store, authority.fingerprint(), remove=True):
        return Outcome(False, "The simulator's list of certificates was not found")
    return Outcome(True, f"{device.name} no longer trusts the certificate")


@dataclass
class RunNetwork:
    """The network of a device for the time one card runs on it."""

    proxy: Proxy
    device: Device
    tools: Tools
    started: bool = False
    run: Run = run_program

    def begin(self) -> str:
        """Start the proxy and point the device at it; returns why it could not.

        A device that already uses a proxy is left as it is: someone is
        reading it, on the Network log page or with a tool of their own.
        """
        if proxy_of(self.device, self.tools, self.run):
            return f"{self.device.name} already uses a proxy"
        problem = self.proxy.start()
        if problem:
            return problem
        done = point(self.device, self.tools, self.proxy.port, self.run)
        if not done.success:
            self.proxy.stop()
            return done.message
        self.started = True
        return ""

    def finish(
        self, path: Path | None, clean: Callable[[str], str] | None = None
    ) -> int:
        """Let the device go, stop, and write what was read; returns how many.

        Without a path nothing is written.
        """
        if not self.started:
            return 0
        self.started = False
        time.sleep(0.5)  # the last answers are still on their way
        unpoint(self.device, self.tools, self.proxy.port, self.run)
        self.proxy.stop()
        kept = self.proxy.exchanges_after(0)
        # Kept with the run, where others read it: without its tokens.
        return network.save(kept, path, clean, tokens=False) if kept and path else 0
