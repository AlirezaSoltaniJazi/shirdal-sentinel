"""What the Devices page shows: which devices, in which groups, and which one
the runs use."""

from sentinel.config import MobileSettings
from sentinel.devices import EMULATOR, OFF, PHONE, RUNNING, SIMULATOR, STARTING, Device
from sentinel.platforms import Platform

KIND_LABELS: dict[str, str] = {
    EMULATOR: "Emulator",
    SIMULATOR: "Simulator",
    PHONE: "Phone",
}
STATE_LABELS: dict[str, tuple[str, str, str]] = {
    # state: (label, colour, icon)
    RUNNING: ("Running", "#16a34a", "check_circle"),
    STARTING: ("Starting", "#d97706", "sync"),
    OFF: ("Off", "#8b93a7", "radio_button_unchecked"),
    "unauthorized": ("Allow it on the phone", "#d97706", "lock"),
}
RUNNING_GROUP = "Running now"


def setting_of(device: Device) -> tuple[str, str]:
    """The setting that makes runs use a device, and the value it gets.

    An emulator is named by its name and a simulator by its id: both stay the
    same from one start to the next, which a serial number does not.
    """
    key = "ios_device" if device.platform is Platform.IOS else "device"
    return key, device.id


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
            Device(
                device.platform,
                device.kind,
                device.id,
                device.name,
                device.system,
                STARTING,
                device.serial,
                device.model,
            )
            if device.id in started and device.state == OFF
            else device
        )
        for device in devices
    ]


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
            found.setdefault(device.system or "Other", []).append(device)
    return list(found.items())


def summary(devices: list[Device]) -> str:
    """``6 devices, 1 running``."""
    running = sum(1 for device in devices if device.state == RUNNING)
    count = f"{len(devices)} device{'s' if len(devices) != 1 else ''}"
    return f"{count}, {running} running" if running else count
