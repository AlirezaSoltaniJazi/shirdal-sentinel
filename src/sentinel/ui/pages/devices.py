"""Devices: the Android emulators, iOS simulators and phones of this computer."""

import time
from typing import Any

from nicegui import run, ui

from sentinel import devices
from sentinel.config import save_settings
from sentinel.devices import OFF, STARTING, Device, Listing
from sentinel.platforms import PLATFORMS, Platform
from sentinel.ui.devices_view import (
    KIND_LABELS,
    STATE_LABELS,
    as_starting,
    groups,
    is_chosen,
    matching,
    setting_of,
    summary,
)
from sentinel.ui.layout import header, page_body
from sentinel.ui.services import get_settings

# How long a device that was started is shown as starting before the page
# believes what the system's tools say.
_STARTING_FOR_S = 180.0


def _state_pill(state: str) -> None:
    label, colour, icon = STATE_LABELS.get(state, STATE_LABELS[OFF])
    with (
        ui.element("span")
        .classes("s-pill")
        .style(f"color: {colour}; background: {colour}1a")
    ):
        if state == STARTING:
            ui.spinner(size="12px").style(f"color: {colour}")
        else:
            ui.icon(icon, size="14px")
        ui.label(label)


class DevicesPage:
    """The list of devices, and what its buttons do."""

    def __init__(self) -> None:
        self.tools = devices.find_tools()
        self.found: dict[Platform, Listing] | None = None
        self.started: dict[str, float] = {}  # device id: when it was started
        self.words = ""

    async def load(self) -> None:
        """Ask the system's tools which devices there are, and redraw."""
        self.found = await run.io_bound(devices.list_devices, self.tools)
        now = time.monotonic()
        running = {
            item.id
            for listing in self.found.values()
            for item in listing.devices
            if item.state != OFF
        }
        self.started = {
            key: since
            for key, since in self.started.items()
            if key not in running and now - since < _STARTING_FOR_S
        }
        self.shown.refresh()

    async def follow(self) -> None:
        """Look again while a device is on its way up."""
        listed = [d for found in (self.found or {}).values() for d in found.devices]
        if self.started or any(device.state == STARTING for device in listed):
            await self.load()

    async def start(self, device: Device, window: bool) -> None:
        """Start a device and show it as starting until it is running."""
        logs = get_settings().data_dir / "devices"
        done = await run.io_bound(devices.start, device, self.tools, window, logs)
        ui.notify(done.message, type="positive" if done.success else "negative")
        if done.success:
            self.started[device.id] = time.monotonic()
        await self.load()

    async def stop(self, device: Device) -> None:
        """Switch a device off."""
        done = await run.io_bound(devices.stop, device, self.tools)
        ui.notify(done.message, type="positive" if done.success else "negative")
        self.started.pop(device.id, None)
        await self.load()

    def choose(self, device: Device) -> None:
        """Make runs use a device, or no longer use it when it was the one."""
        settings = get_settings()
        key, value = setting_of(device)
        value = "" if is_chosen(device, settings.mobile) else value
        saved = save_settings(settings.root, {"mobile": {key: value}})
        if not saved.success:
            ui.notify(saved.error or "Could not save", type="negative")
            return
        get_settings.cache_clear()
        label = PLATFORMS[device.platform].label
        ui.notify(
            (
                f"{label} cards now run on {device.name}"
                if value
                else f"{label} cards run on the device that is running"
            ),
            type="positive",
        )
        self.shown.refresh()

    def _row(self, device: Device) -> None:
        chosen = is_chosen(device, get_settings().mobile)
        tablet = "iPad" in device.name or "tablet" in device.model.lower()
        icon = "tablet_mac" if tablet else PLATFORMS[device.platform].icon
        with ui.row().classes("w-full items-center gap-3 no-wrap py-2 viz-row"):
            ui.icon(icon, size="22px").classes("s-muted")
            with ui.column().classes("gap-0 grow min-w-0"):
                ui.label(device.name).classes("text-sm font-medium s-wrap")
                about = [KIND_LABELS.get(device.kind, device.kind), device.system]
                about += [device.serial] if device.platform is Platform.ANDROID else []
                ui.label(" · ".join(part for part in about if part)).classes(
                    "text-xs s-muted"
                )
            _state_pill(device.state)
            use = ui.button(
                "For runs" if chosen else "Use for runs",
                icon="radio_button_checked" if chosen else "radio_button_unchecked",
                on_click=lambda: self.choose(device),
            ).props(
                f"flat dense no-caps {'color=primary' if chosen else 'color=grey-7'}"
            )
            use.tooltip(
                "Runs use this device, and start it when it is off. Press again "
                "to let runs use whichever device is running."
                if chosen
                else "Make the runs of this platform use this device. A run "
                "starts it when it is off."
            )
            if device.state == OFF:
                self._start_button(device)
            elif device.kind != devices.PHONE:
                stop = ui.button(
                    "Stop", icon="stop", on_click=lambda: self.stop(device)
                )
                stop.props("outline dense no-caps color=grey-8").classes("px-3")
            else:
                ui.element("span").style("width: 92px")

    def _start_button(self, device: Device) -> None:
        with ui.dropdown_button(
            "Start",
            icon="play_arrow",
            split=True,
            on_click=lambda: self.start(device, True),
        ).props("outline dense no-caps") as button:
            button.props(f'aria-label="Start {device.name}"')
            ui.item(
                "Start without its window",
                on_click=lambda: self.start(device, False),
            )

    def _platform(self, platform: Platform, listing: Listing) -> None:
        info = PLATFORMS[platform]
        with ui.card().classes("w-full p-4 gap-1"):
            with ui.row().classes("w-full items-center gap-2"):
                ui.icon(info.icon, size="20px").classes("s-muted")
                ui.label(info.label).classes("font-semibold")
                ui.label(summary(listing.devices)).classes("text-sm s-muted")
            if listing.problem:
                ui.label(listing.problem).classes("text-sm text-warning")
                return
            listed = as_starting(listing.devices, set(self.started))
            listed = matching(listed, self.words)
            if not listed:
                ui.label(
                    "No device has these words."
                    if self.words
                    else (
                        "There is none yet. Make one in Android Studio, Device "
                        "Manager."
                        if platform is Platform.ANDROID
                        else "There is none yet. Install a simulator in Xcode, "
                        "Settings, Components."
                    )
                ).classes("text-sm s-muted")
                return
            mobile = get_settings().mobile
            parts = groups(listed, mobile)
            for position, (title, members) in enumerate(parts):
                # The first group is open: what is running, or the newest system.
                with (
                    ui.expansion(f"{title} ({len(members)})", value=position == 0)
                    .classes("w-full")
                    .props("dense header-class='text-sm font-medium'")
                ):
                    for device in members:
                        self._row(device)

    @ui.refreshable
    def shown(self) -> None:
        """Every platform with its devices."""
        if self.found is None:
            with ui.row().classes("items-center gap-3 s-muted"):
                ui.spinner(size="20px")
                ui.label("Looking for the devices of this computer…")
            return
        for platform, listing in self.found.items():
            self._platform(platform, listing)

    def build(self) -> None:
        """Lay out the page."""
        with page_body("max-w-4xl"):
            with ui.row().classes("w-full items-center justify-between"):
                with ui.column().classes("gap-0"):
                    ui.label("Devices").classes("text-2xl font-bold")
                    ui.label(
                        "The Android emulators and iOS simulators of this "
                        "computer, and the phones that are plugged in."
                    ).classes("text-sm s-muted")
                ui.button("Look again", icon="refresh", on_click=self.load).props(
                    "flat no-caps"
                )

            def search(event: Any) -> None:
                self.words = event.value or ""
                self.shown.refresh()

            box = ui.input(placeholder="Search devices", on_change=search)
            box.props('outlined dense clearable aria-label="Search devices"')
            box.classes("w-full")
            with box.add_slot("prepend"):
                ui.icon("search")
            ui.label(
                "Android and iOS cards run on a device that is running. Choose "
                "one for runs and a run starts it by itself when it is off; "
                "with none chosen, a run uses the device that is running."
            ).classes("text-sm s-muted")
            self.shown()
        ui.timer(0.1, self.load, once=True)
        ui.timer(3.0, self.follow)


@ui.page("/devices")
def page_devices() -> None:
    """The devices of this computer: see them, start and stop them."""
    header("Devices")
    DevicesPage().build()
