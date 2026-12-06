"""What the Devices page shows: which devices, in which groups, and which one
the runs use."""

from dataclasses import replace

from sentinel.config import MobileSettings
from sentinel.devices import (
    AWAY,
    EMULATOR,
    LOCKED,
    NETWORK,
    OFF,
    PAIR_IPHONE,
    PHONE,
    RUNNING,
    SIMULATOR,
    STARTING,
    STOPPING,
    USB,
    Device,
)
from sentinel.i18n import later, t, t_n
from sentinel.platforms import Platform
from sentinel.ui.colour_vision import GOOD, IDLE, WARN

KIND_LABELS: dict[str, str] = {
    EMULATOR: later("Emulator"),
    SIMULATOR: later("Simulator"),
    PHONE: later("Real device"),
}
LINK_LABELS: dict[str, str] = {
    USB: later("by cable"),
    NETWORK: later("over the network"),
}
# What a row of the page offers for its device, besides choosing it for runs.
START, STOP, TO_WIFI, DISCONNECT, PAIR = "start", "stop", "wifi", "disconnect", "pair"
STATE_LABELS: dict[str, tuple[str, str, str]] = {
    # state: (label, colour, icon)
    RUNNING: (later("Running"), GOOD, "check_circle"),
    STARTING: (later("Starting"), WARN, "sync"),
    STOPPING: (later("Stopping"), WARN, "sync"),
    OFF: (later("Off"), IDLE, "radio_button_unchecked"),
    LOCKED: (later("Needs a yes on the device"), WARN, "lock"),
    AWAY: (later("Not reachable"), IDLE, "link_off"),
}
# The names of two groups of the page; the other groups are named by a system.
RUNNING_GROUP = later("Running now")
OTHER_GROUP = later("Other")


def setting_of(device: Device) -> tuple[str, str]:
    """The setting that makes runs use a device, and the value it gets.

    An emulator is named by its name and a simulator by its id: both stay the
    same from one start to the next, which a serial number does not.
    """
    key = "ios_device" if device.platform is Platform.IOS else "device"
    return key, device.id


def about(device: Device) -> str:
    """The small line under a device's name: what it is and how it is reached."""
    parts = [t(KIND_LABELS.get(device.kind, device.kind)), device.system]
    parts.append(t(LINK_LABELS.get(device.link, "")))
    if device.platform is Platform.ANDROID:
        parts.append(device.serial)
    return " · ".join(part for part in parts if part)


def action_of(device: Device) -> str:
    """What can be done to a device from its row; empty for nothing.

    An emulator or a simulator is started and stopped. A real device is not:
    an Android phone on a cable can go on over Wi-Fi, one on the network can
    be let go, and an iPhone that asked whether to trust this computer can be
    paired.
    """
    if device.state == STOPPING:
        return ""  # on its way down: nothing to do but wait
    if device.kind != PHONE:
        return START if device.state == OFF else STOP
    if device.platform is Platform.IOS:
        return PAIR if device.note == PAIR_IPHONE else ""
    if device.link == NETWORK:
        return DISCONNECT
    return TO_WIFI if device.running else ""


def is_chosen(device: Device, mobile: MobileSettings) -> bool:
    """True for the device the runs of its platform use."""
    key, _ = setting_of(device)
    chosen = str(getattr(mobile, key)).strip()
    return bool(chosen) and chosen in (device.id, device.serial, device.name)


def matching(devices: list[Device], words: str) -> list[Device]:
    """The devices whose name, system or model has every word that was typed."""
    asked = words.lower().split()
    return [
        device
        for device in devices
        if all(
            word in f"{device.name} {device.system} {device.model}".lower()
            for word in asked
        )
    ]


def as_starting(devices: list[Device], started: set[str]) -> list[Device]:
    """The devices with those just started shown as starting.

    An emulator takes a few seconds before the system's tools see it at all:
    until then the page says what was asked of it.
    """
    return [
        (
            replace(device, state=STARTING)
            if device.id in started and device.state == OFF
            else device
        )
        for device in devices
    ]


def as_stopping(devices: list[Device], stopped: dict[str, str]) -> list[Device]:
    """The devices just asked to switch off shown as stopping.

    ``stopped`` holds the id of each one and the serial it had, such as
    ``emulator-5554`` (empty when it had none). An emulator or a simulator
    takes a few seconds to go once it is told to: until the system's tools
    stop listing it, the page says it is stopping, not running, and offers no
    Stop button.

    While an emulator shuts down, adb can still list its serial but no longer
    say which emulator it is, so the listing has it as a device of its own,
    named by its serial. That row is the stopped emulator on its way down: it
    is left out, and the emulator's own row shows as stopping.
    """
    named = {serial: key for key, serial in stopped.items() if serial and serial != key}
    ids = {device.id for device in devices}
    going = {named[d.id] for d in devices if d.id in named and d.state != OFF}
    shown = []
    for device in devices:
        if device.id in named and named[device.id] in ids:
            continue  # the emulator's own row stands for it
        if (device.id in stopped or device.id in named) and (
            device.state != OFF or device.id in going
        ):
            device = replace(device, state=STOPPING)
        shown.append(device)
    return shown


def still_going(stopped: dict[str, str], devices: list[Device]) -> set[str]:
    """The ids of the stopped devices the system's tools still list: by their
    id, or by their serial for an emulator that no longer says its name."""
    listed = {device.id for device in devices if device.state != OFF}
    return {key for key, serial in stopped.items() if key in listed or serial in listed}


def groups(
    devices: list[Device], mobile: MobileSettings
) -> list[tuple[str, list[Device]]]:
    """The devices in the groups the page shows them in.

    What is running, starting or chosen for runs comes first, in one group.
    The rest follows by system, newest first, as the devices are ordered.
    """
    first = [d for d in devices if d.state != OFF or is_chosen(d, mobile)]
    found: dict[str, list[Device]] = {RUNNING_GROUP: first} if first else {}
    for device in devices:
        if device not in first:
            found.setdefault(device.system or OTHER_GROUP, []).append(device)
    return list(found.items())


def summary(devices: list[Device]) -> str:
    """``6 devices, 1 running``."""
    running = sum(1 for device in devices if device.state == RUNNING)
    if running:
        return t_n(
            len(devices),
            "{count} device, {running} running",
            "{count} devices, {running} running",
            running=running,
        )
    return t_n(len(devices), "{count} device", "{count} devices")
