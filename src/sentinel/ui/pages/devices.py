"""Devices: the Android emulators, iOS simulators and phones of this computer,
a tab for each platform."""

import time
from collections.abc import Callable
from urllib.parse import quote
from typing import Any

from nicegui import app, run, ui

from sentinel import devices
from sentinel.config import save_settings
from sentinel.devices import OFF, STARTING, STOPPING, Device, Done, Listing
from sentinel.platforms import PLATFORMS, Platform
from sentinel.ui.colour_vision import tint
from sentinel.ui.components.device_connect import connect_panel, nearby_rows
from sentinel.ui.devices_view import (
    DISCONNECT,
    PAIR,
    START,
    STATE_LABELS,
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
from sentinel.ui.layout import header, named, page_body, page_title
from sentinel.ui.services import get_settings
from sentinel.i18n import later, t

REAL_IPHONE = later(
    "A real iPhone or iPad is listed here once it is plugged in and trusts "
    "this computer. To run a card on one it also needs Developer Mode switched "
    "on, and your Apple developer team on the Settings page, for signing the "
    "helper app that drives it."
)
# The tabs of the page, and where the browser keeps the one open last.
_TABS = (Platform.ANDROID.value, Platform.IOS.value)
_TAB_KEPT = "devices_tab"
# How long a device that was started is shown as starting before the page
# believes what the system's tools say.
_STARTING_FOR_S = 180.0
# How long a device that was stopped is shown as stopping, the same way.
_STOPPING_FOR_S = 90.0


def _state_pill(state: str) -> None:
    label, colour, icon = STATE_LABELS.get(state, STATE_LABELS[OFF])
    with (
        ui.element("span")
        .classes("s-pill")
        .style(f"color: {colour}; background: {tint(colour)}")
    ):
        if state in (STARTING, STOPPING):
            ui.spinner(size="12px").style(f"color: {colour}")
        else:
            ui.icon(icon, size="14px")
        ui.label(t(label))


class DevicesPage:
    """The list of devices, and what its buttons do."""

    def __init__(self) -> None:
        self.tools = devices.find_tools()
        self.found: dict[Platform, Listing] | None = None
        self.nearby: list[devices.Nearby] = []  # phones offering themselves
        self.started: dict[str, float] = {}  # device id: when it was started
        # device id: when it was stopped, and its serial (emulator-5554)
        self.stopped: dict[str, tuple[float, str]] = {}
        self.words = ""

    async def load(self) -> None:
        """Ask the system's tools which devices there are, and redraw."""
        self.found = await run.io_bound(devices.list_devices, self.tools)
        self.nearby = await run.io_bound(devices.nearby, self.tools)
        self.found_nearby.refresh()
        now = time.monotonic()
        listed = [item for listing in self.found.values() for item in listing.devices]
        running = {item.id for item in listed if item.state != OFF}
        self.started = {
            key: since
            for key, since in self.started.items()
            if key not in running and now - since < _STARTING_FOR_S
        }
        going = still_going(self._serials(), listed)
        self.stopped = {
            key: (since, serial)
            for key, (since, serial) in self.stopped.items()
            if key in going and now - since < _STOPPING_FOR_S
        }
        self.shown.refresh()

    def _serials(self) -> dict[str, str]:
        """The devices just stopped, and the serial each one had."""
        return {key: serial for key, (_, serial) in self.stopped.items()}

    def _shown(self, listing: Listing) -> list[Device]:
        """The devices as the page shows them: the ones just started or
        stopped as on their way up or down."""
        listed = as_starting(listing.devices, set(self.started))
        return as_stopping(listed, self._serials())

    async def follow(self) -> None:
        """Look again while a device is on its way up or down."""
        listed = [d for found in (self.found or {}).values() for d in found.devices]
        moving = (STARTING, STOPPING)
        if (
            self.started
            or self.stopped
            or any(device.state in moving for device in listed)
        ):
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
        """Switch a device off, and show it as stopping until it is off."""
        done = await run.io_bound(devices.stop, device, self.tools)
        ui.notify(done.message, type="positive" if done.success else "negative")
        self.started.pop(device.id, None)
        if done.success:
            self.stopped[device.id] = (time.monotonic(), device.serial)
        await self.load()

    async def act(self, step: Callable[[], Done]) -> None:
        """Do something to a real device, say how it went, and look again."""
        done = await run.io_bound(step)
        ui.notify(done.message, type="positive" if done.success else "negative")
        await self.load()

    def choose(self, device: Device) -> None:
        """Make runs use a device, or no longer use it when it was the one."""
        settings = get_settings()
        key, value = setting_of(device)
        value = "" if is_chosen(device, settings.mobile) else value
        saved = save_settings(settings.root, {"mobile": {key: value}})
        if not saved.success:
            ui.notify(saved.error or t("Could not save"), type="negative")
            return
        get_settings.cache_clear()
        label = PLATFORMS[device.platform].label
        ui.notify(
            (
                t("{label} cards now run on {name}", label=label, name=device.name)
                if value
                else t("{label} cards run on the device that is running", label=label)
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
                ui.label(about(device)).classes("text-xs s-muted")
                if device.note:
                    ui.label(device.note).classes("text-xs text-warning s-wrap")
            _state_pill(device.state)
            if device.running:
                log = ui.button(
                    icon="subject",
                    on_click=lambda: ui.navigate.to(f"/logs?device={quote(device.id)}"),
                ).props("flat round dense color=grey-7")
                log.tooltip(t("The log of this device, live"))
                named(log, t("Log of {name}", name=device.name))
                net = ui.button(
                    icon="sensors", on_click=lambda: ui.navigate.to("/network")
                ).props("flat round dense color=grey-7")
                net.tooltip(t("The network log: what devices ask of the internet"))
                named(net, t("Network log, from {name}", name=device.name))
                data = ui.button(
                    icon="storage",
                    on_click=lambda: ui.navigate.to(
                        f"/app-data?device={quote(device.id)}"
                    ),
                ).props("flat round dense color=grey-7")
                data.tooltip(t("What an app keeps on this device: databases, files"))
                named(data, t("App data on {name}", name=device.name))
                look = ui.button(
                    icon="ads_click",
                    on_click=lambda: ui.navigate.to(
                        f"/inspector?device={quote(device.id)}"
                    ),
                ).props("flat round dense color=grey-7")
                look.tooltip(t("The Inspector: press an element, get its locators"))
                named(look, t("Inspector on {name}", name=device.name))
            use = ui.button(
                t("For runs") if chosen else t("Use for runs"),
                icon="radio_button_checked" if chosen else "radio_button_unchecked",
                on_click=lambda: self.choose(device),
            ).props(
                f"flat dense no-caps {'color=primary' if chosen else 'color=grey-7'}"
            )
            use.tooltip(
                t(
                    "Runs use this device, and start it when it is off. Press again "
                    "to let runs use whichever device is running."
                )
                if chosen
                else t(
                    "Make the runs of this platform use this device. A run "
                    "starts it when it is off."
                )
            )
            self._action(device)

    def _action(self, device: Device) -> None:
        """The one thing a row can do to its device, besides choosing it."""
        doing = action_of(device)
        if doing == START:
            self._start_button(device)
            return
        tools = self.tools
        offered = {
            STOP: (t("Stop"), "stop", lambda: self.stop(device)),
            TO_WIFI: (
                t("Use over Wi-Fi"),
                "wifi",
                lambda: self.act(lambda: devices.to_network(device, tools)),
            ),
            DISCONNECT: (
                t("Disconnect"),
                "link_off",
                lambda: self.act(lambda: devices.disconnect(tools, device.serial)),
            ),
            PAIR: (
                t("Pair"),
                "key",
                lambda: self.act(lambda: devices.pair_iphone(device, tools)),
            ),
        }.get(doing)
        if offered is None:
            ui.element("span").style("width: 92px")
            return
        label, icon, press = offered
        button = ui.button(label, icon=icon, on_click=press)
        button.props("outline dense no-caps color=grey-8").classes("px-3")

    def _start_button(self, device: Device) -> None:
        with ui.dropdown_button(
            t("Start"),
            icon="play_arrow",
            split=True,
            on_click=lambda: self.start(device, True),
        ).props("outline dense no-caps") as button:
            named(button, t("Start {name}", name=device.name))
            ui.item(
                t("Start without its window"),
                on_click=lambda: self.start(device, False),
            )

    def _platform(self, platform: Platform, listing: Listing) -> None:
        info = PLATFORMS[platform]
        with ui.card().classes("w-full p-4 gap-1"):
            with ui.row().classes("w-full items-center gap-2"):
                ui.icon(info.icon, size="20px").classes("s-muted")
                ui.label(info.label).classes("font-semibold")
                ui.label(summary(self._shown(listing))).classes("text-sm s-muted")
            if listing.problem:
                ui.label(listing.problem).classes("text-sm text-warning")
                return
            self._devices(platform, listing)
            if platform is Platform.IOS:
                ui.label(t(REAL_IPHONE)).classes("text-xs s-muted pt-2")

    def _devices(self, platform: Platform, listing: Listing) -> None:
        """The devices of one platform, in their groups."""
        listed = matching(self._shown(listing), self.words)
        if not listed:
            ui.label(
                t("No device has these words.")
                if self.words
                else (
                    t(
                        "There is none yet. Make one in Android Studio, Device "
                        "Manager."
                    )
                    if platform is Platform.ANDROID
                    else t(
                        "There is none yet. Install a simulator in Xcode, "
                        "Settings, Components."
                    )
                )
            ).classes("text-sm s-muted")
            return
        mobile = get_settings().mobile
        parts = groups(listed, mobile)
        for position, (title, members) in enumerate(parts):
            # The first group is open: what is running, or the newest system.
            # A group named by a system keeps that name in every language.
            with (
                ui.expansion(f"{t(title)} ({len(members)})", value=position == 0)
                .classes("w-full")
                .props("dense header-class='text-sm font-medium'")
            ):
                for device in members:
                    self._row(device)

    @ui.refreshable
    def found_nearby(self) -> None:
        """The phones that offer themselves on the network."""
        nearby_rows(self.tools, self.nearby, self.act)

    @ui.refreshable
    def shown(self, platform: Platform) -> None:
        """One platform with its devices."""
        if self.found is None:
            with ui.row().classes("items-center gap-3 s-muted"):
                ui.spinner(size="20px")
                ui.label(t("Looking for the devices of this computer…"))
            return
        listing = self.found.get(platform)
        if listing is not None:
            self._platform(platform, listing)

    def build(self) -> None:
        """Lay out the page."""
        with page_body("max-w-4xl"):
            with ui.row().classes("w-full items-center justify-between"):
                with ui.column().classes("gap-0"):
                    page_title(t("Devices"))
                    ui.label(
                        t(
                            "The Android emulators and iOS simulators of this "
                            "computer, and the phones that are plugged in."
                        )
                    ).classes("text-sm s-muted")
                with ui.row().classes("items-center gap-2"):
                    ui.button(
                        t("Test distribution"),
                        icon="hub",
                        on_click=lambda: ui.navigate.to("/distribution"),
                    ).props("flat no-caps").tooltip(
                        t("Run cards on several devices or browsers")
                    )
                    ui.button(
                        t("Network log"),
                        icon="sensors",
                        on_click=lambda: ui.navigate.to("/network"),
                    ).props("flat no-caps").tooltip(
                        t("What the devices ask of the internet, and the answers")
                    )
                    ui.button(
                        t("Look again"), icon="refresh", on_click=self.load
                    ).props("flat no-caps")

            def search(event: Any) -> None:
                self.words = event.value or ""
                self.shown.refresh()

            box = ui.input(placeholder=t("Search devices"), on_change=search)
            named(box.props("outlined dense clearable"), t("Search devices"))
            box.classes("w-full")
            with box.add_slot("prepend"):
                ui.icon("search")
            ui.label(
                t(
                    "Android and iOS cards run on a device that is running. Choose "
                    "one for runs and a run starts it by itself when it is off; "
                    "with none chosen, a run uses the device that is running."
                )
            ).classes("text-sm s-muted")
            self._tabs()
        ui.timer(0.1, self.load, once=True)
        ui.timer(3.0, self.follow)

    def _tabs(self) -> None:
        """A tab for Android and one for iOS; the one open last opens again."""
        shown = app.storage.user.get(_TAB_KEPT)
        if shown not in _TABS:
            shown = Platform.ANDROID.value
        with ui.tabs(
            value=shown,
            on_change=lambda event: app.storage.user.update({_TAB_KEPT: event.value}),
        ) as tabs:
            for platform in _TABS:
                info = PLATFORMS[Platform(platform)]
                ui.tab(platform, label=info.label, icon=info.icon)
        tabs.props("dense no-caps align=left inline-label").classes("w-full")
        with ui.tab_panels(tabs, value=shown).classes("w-full bg-transparent"):
            with ui.tab_panel(Platform.ANDROID.value).classes("p-0 gap-4"):
                self.shown(Platform.ANDROID)
                # Outside what is drawn again when the page looks: what a
                # person types here stays, and the card stays open.
                with ui.card().classes("w-full p-4 gap-1"):
                    connect_panel(self.tools, self.found_nearby, self.act)
            with ui.tab_panel(Platform.IOS.value).classes("p-0 gap-4"):
                self.shown(Platform.IOS)


@ui.page("/devices")
def page_devices() -> None:
    """The devices of this computer: see them, start and stop them."""
    header("Devices")
    DevicesPage().build()
