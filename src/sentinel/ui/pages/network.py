"""The network log, live: what the devices ask of the internet, and the answers."""

import json
from dataclasses import replace
from typing import Any

from nicegui import run, ui

from sentinel import devices, network
from sentinel import network_devices as on_device
from sentinel.devices import Device
from sentinel.network import ANSWERS, METHODS, Exchange, Filter, Proxy
from sentinel.network_devices import Outcome
from sentinel.platforms import PLATFORMS, Platform
from sentinel.ui.components.exchange import exchange_view
from sentinel.ui.components.live import live_head, toggle_pause
from sentinel.ui.layout import header, named, page_body
from sentinel.ui.services import get_settings
from sentinel.i18n import later, t, t_n

SHOWN = 300  # how many exchanges the page holds at once
COLUMNS: list[dict[str, Any]] = [
    {"name": "time", "label": later("Sent"), "field": "time", "align": "left"},
    {"name": "method", "label": later("Method"), "field": "method", "align": "left"},
    {"name": "outcome", "label": later("Answer"), "field": "outcome", "align": "left"},
    {"name": "host", "label": later("Server"), "field": "host", "align": "left"},
    {"name": "path", "label": later("Path"), "field": "path", "align": "left"},
    {"name": "kind", "label": later("Holds"), "field": "kind", "align": "left"},
    {"name": "size", "label": later("Size"), "field": "size", "align": "right"},
    {"name": "took", "label": later("Took"), "field": "took", "align": "right"},
]
# How a cell reads that tells what an exchange came to.
_OUTCOME_CELL = """
<q-td :props="props">
  <span :class="props.row.bad ? 'text-negative font-medium' : ''">
    {{ props.value }}
  </span>
</q-td>
"""
_PATH_CELL = """
<q-td :props="props" style="max-width: 420px">
  <button type="button" class="s-row-open ellipsis" :title="props.value"
          @click.stop="() => $parent.$emit('open', props.row.number)">
    {{ props.value }}
  </button>
</q-td>
"""


class Shared:
    """The one proxy of this Sentinel, and the devices it pointed at it.

    Every page that is open shows the same proxy: it goes on reading when a
    page is closed, and is stopped by its button or when Sentinel stops.
    """

    proxy: Proxy | None = None
    pointed: dict[str, Device] = {}

    @classmethod
    def get(cls) -> Proxy:
        """The proxy, made on first use with the project's settings."""
        if cls.proxy is None:
            cls.proxy = Proxy(port=get_settings().proxy.port)
        return cls.proxy

    @classmethod
    def release(cls) -> None:
        """Let every device go, and stop the proxy."""
        proxy, tools = cls.proxy, devices.find_tools()
        for device in list(cls.pointed.values()):
            on_device.unpoint(device, tools, proxy.port if proxy else 0)
        cls.pointed.clear()
        if proxy is not None:
            proxy.stop()


def row_of(exchange: Exchange) -> dict[str, Any]:
    """An exchange as one row of the table."""
    return {
        "number": exchange.number,
        "time": exchange.time,
        "method": exchange.method or "–",
        # A status is a number; what stands in place of one is a word.
        "outcome": t(exchange.outcome),
        "host": exchange.host,
        "path": exchange.path,
        "kind": exchange.kind,
        "size": network.size_text(exchange.size) if exchange.status else "",
        "took": f"{exchange.ms} ms" if exchange.status else "",
        "bad": exchange.failed,
    }


def shown(
    exchanges: list[Exchange], wanted: Filter, most: int = SHOWN
) -> list[Exchange]:
    """The exchanges a filter lets through, the newest ``most``, newest first."""
    return [one for one in exchanges if wanted.takes(one)][-most:][::-1]


def summary(exchanges: list[Exchange], total: int) -> str:
    """One line about what is shown: how many, and how many went wrong."""
    if not total:
        return t("Nothing was read yet.")
    bad = sum(1 for one in exchanges if one.failed)
    if len(exchanges) != total:
        return _some_of(len(exchanges), total, bad)
    if bad:
        return t_n(
            total,
            "{count} exchange, {bad} went wrong",
            "{count} exchanges, {bad} went wrong",
            bad=bad,
        )
    return t_n(total, "{count} exchange", "{count} exchanges")


def _some_of(passing: int, total: int, bad: int) -> str:
    """The line for a filter that lets only some of the exchanges through."""
    if bad:
        return t_n(
            total,
            "{shown} of {count} exchange, {bad} went wrong",
            "{shown} of {count} exchanges, {bad} went wrong",
            shown=passing,
            bad=bad,
        )
    return t_n(
        total,
        "{shown} of {count} exchange",
        "{shown} of {count} exchanges",
        shown=passing,
    )


def body_note(exchange: Exchange) -> str:
    """What is to be said about bodies that are not shown whole."""
    notes = []
    if "request_binary" in exchange.marks:
        notes.append(t("The request's body is not text, so it is not shown."))
    if "binary" in exchange.marks:
        notes.append(t("The answer's body is not text, so it is not shown."))
    if "request_cut" in exchange.marks:
        notes.append(t("Only the beginning of the request's long body was kept."))
    return " ".join(notes)


class NetworkPage:  # pylint: disable=too-many-instance-attributes
    """The network log on a page: the proxy, the devices, and what was read."""

    def __init__(self) -> None:
        self.tools = devices.find_tools()
        self.proxy = Shared.get()
        self.running: list[Device] = []
        # What is known of each device: the proxy it uses, and its trust.
        self.known: dict[str, tuple[str, str]] = {}
        self.wanted = Filter()
        self.seen = 0
        self.paused = False
        self.table: ui.table | None = None
        self.count: ui.label | None = None
        self.dialogs: ui.element | None = None

    # What the proxy read ----------------------------------------------------

    def redraw(self) -> None:
        """Show again what the proxy holds, through the filter as it is now."""
        if self.table is None:
            return
        held = self.proxy.exchanges_after(0)
        self.seen = held[-1].number if held else self.seen
        passing = shown(held, self.wanted)
        self.table.rows = [row_of(one) for one in passing]
        self.table.update()
        if self.count is not None:
            self.count.set_text(summary(passing, len(held)))

    def tick(self) -> None:
        """Show what came since the last look."""
        if not self.paused and self.proxy.exchanges_after(self.seen):
            self.redraw()

    def filter(self, **changed: str) -> None:
        """Change one thing about which exchanges are shown."""
        self.wanted = replace(self.wanted, **changed)
        self.redraw()

    def pause(self, button: ui.button) -> None:
        """Hold the page still, or let it move again. The proxy reads on."""
        self.paused = toggle_pause(button, self.paused, self.redraw)

    def clear(self) -> None:
        """Forget what was read."""
        self.proxy.clear()
        self.redraw()

    def save(self) -> None:
        """Hand the exchanges that pass the filter to the person, as a HAR file."""
        kept = shown(self.proxy.exchanges_after(0), self.wanted, 10**9)[::-1]
        if not kept:
            ui.notify(t("There is nothing to save"), type="warning")
            return
        text = json.dumps(network.to_har(kept), indent=1, ensure_ascii=False)
        ui.download.content(text, "network-log.har", "application/json")

    def open_exchange(self, number: int) -> None:
        """Show one exchange in full."""
        found = [
            o for o in self.proxy.exchanges_after(number - 1) if o.number == number
        ]
        if not found:
            return
        exchange = found[0]
        with (
            self._dialog() as dialog,
            ui.card().classes("p-5 gap-3").style("width: 960px; max-width: 95vw"),
        ):
            with ui.row().classes("w-full items-center justify-between no-wrap"):
                ui.label(f"{exchange.method} {exchange.host}").classes(
                    "text-base font-semibold s-wrap"
                )
                close = ui.button(icon="close", on_click=dialog.close)
                named(close.props("flat round dense"), t("Close"))
            ui.label(exchange.url).classes("s-mono text-xs s-muted").style(
                "word-break: break-all"
            )
            if exchange.error:
                ui.label(exchange.error).classes("text-sm text-negative")
            if "untrusted" not in exchange.marks:
                exchange_view(exchange.as_dict(), opened=True)
            note = body_note(exchange)
            if note:
                ui.label(note).classes("text-xs s-muted")
        dialog.open()

    # The proxy and the devices ------------------------------------------------

    async def look(self) -> None:
        """Ask which devices run, what proxy each uses and whether it trusts ours."""
        found = await run.io_bound(devices.list_devices, self.tools)
        self.running = [d for part in found.values() for d in part.devices if d.running]

        def ask() -> dict[str, tuple[str, str]]:
            authority = self.proxy.authority
            return {
                device.id: (
                    on_device.proxy_of(device, self.tools),
                    on_device.trust_of(device, self.tools, authority),
                )
                for device in self.running
            }

        self.known = await run.io_bound(ask)
        if self.proxy.running:
            # A device that points here is let go when the proxy stops,
            # whoever pointed it: an earlier Sentinel, or the command line.
            for device in self.running:
                address = on_device.address_for(device, self.proxy.port)
                if self.known[device.id][0] == address:
                    Shared.pointed[device.id] = device
        self.top.refresh()

    async def switch(self, on: bool) -> None:
        """Start the proxy, or stop it and let every device go."""
        if on:
            problem = await run.io_bound(self.proxy.start)
            if problem:
                ui.notify(problem, type="negative", multi_line=True, timeout=12000)
        else:
            await run.io_bound(Shared.release)
        await self.look()

    async def open_up(self, value: bool) -> None:
        """Let other devices on the network use the proxy, or this computer only."""
        if value == self.proxy.open_to_network:
            return
        was_running = self.proxy.running
        self.proxy.stop()
        self.proxy.open_to_network = value
        if was_running:
            await self.switch(True)
        else:
            self.top.refresh()

    async def read(self, device: Device) -> None:
        """Send a device's network through the proxy, starting it when it is off."""
        problem = await run.io_bound(self.proxy.start)
        if problem:
            ui.notify(problem, type="negative", multi_line=True, timeout=12000)
            return
        port = self.proxy.port
        done = await run.io_bound(on_device.point, device, self.tools, port)
        if done.success:
            Shared.pointed[device.id] = device
        self._tell(done)
        await self.look()

    async def leave(self, device: Device) -> None:
        """Let a device reach the internet directly again."""
        port = self.proxy.port
        done = await run.io_bound(on_device.unpoint, device, self.tools, port)
        Shared.pointed.pop(device.id, None)
        self._tell(done)
        await self.look()

    async def trust(self, device: Device, wanted: bool, by_hand: bool = False) -> None:
        """Make a device trust the proxy's certificate, or take that away."""
        change = on_device.trust if wanted else on_device.untrust
        authority = self.proxy.authority
        done = await run.io_bound(
            lambda: change(device, self.tools, authority, manual=by_hand)
        )
        self._tell(done)
        await self.look()

    def _tell(self, done: Outcome) -> None:
        if done.steps:
            self.steps(done.message, done.steps)
            return
        kind = "positive" if done.success else "negative"
        ui.notify(done.message, type=kind, multi_line=True, timeout=8000)

    def _dialog(self) -> ui.dialog:
        """A dialog that stays open while the page around it is drawn again.

        A dialog belongs to the part of the page it is made in. Made by a
        button of a device's row, it would go when the rows are redrawn, a
        few seconds after it opened. So every dialog is made in a place of
        its own, and the one before it is taken away.
        """
        if self.dialogs is None:
            return ui.dialog()
        self.dialogs.clear()
        with self.dialogs:
            return ui.dialog()

    def steps(self, title: str, steps: tuple[str, ...]) -> None:
        """Show what a person does by hand, one step after the other."""
        with (
            self._dialog() as dialog,
            ui.card().classes("p-5 gap-3").style("width: 560px; max-width: 95vw"),
        ):
            ui.label(title).classes("text-base font-semibold")
            for number, step in enumerate(steps, start=1):
                with ui.row().classes("w-full items-start gap-3 no-wrap"):
                    ui.label(f"{number}.").classes("text-sm s-muted")
                    ui.label(step).classes("text-sm s-wrap")
            with ui.row().classes("w-full justify-end"):
                ui.button(t("Close"), on_click=dialog.close).props("flat no-caps")
        dialog.open()

    def _device(self, device: Device) -> None:
        proxy, trusted = self.known.get(device.id, ("", on_device.NOT_KNOWN))
        ours = proxy == on_device.address_for(device, self.proxy.port)
        here = self.proxy.running and ours
        with ui.row().classes("w-full items-center gap-3 no-wrap py-2 viz-row"):
            ui.icon(PLATFORMS[device.platform].icon, size="22px").classes("s-muted")
            with ui.column().classes("gap-0 grow min-w-0"):
                ui.label(device.name).classes("text-sm font-medium s-wrap")
                ui.label(self._about(device, proxy, here, trusted)).classes(
                    "text-xs s-muted s-wrap"
                )
                if proxy and not here:
                    ui.label(
                        t(
                            "It still points at this proxy, which is off, so it "
                            "cannot reach the internet. Switch the proxy on, or "
                            "take it away."
                        )
                        if ours
                        else t(
                            "It uses a proxy at {proxy} that is not this one. If "
                            "it cannot reach the internet, take the proxy away.",
                            proxy=proxy,
                        )
                    ).classes("text-xs text-warning s-wrap")
            self._buttons(device, bool(proxy), here, trusted)

    def _about(self, device: Device, proxy: str, here: bool, trusted: str) -> str:
        if on_device.can_point(device):
            route = t("Read through the proxy") if here else t("Not read")
            route = route if here or not proxy else t("Points at a proxy")
        elif device.platform is Platform.IOS and device.kind != devices.PHONE:
            route = t("Uses this Mac's network")
        else:
            route = t("Set up by hand")
        certificate = {
            on_device.TRUSTED: t("trusts the certificate"),
            on_device.NOT_TRUSTED: t("does not trust the certificate"),
        }.get(trusted, t("certificate not seen from here"))
        return f"{device.system} · {route} · {certificate}"

    def _buttons(self, device: Device, proxied: bool, here: bool, trusted: str) -> None:
        flat = "flat dense no-caps"
        if on_device.can_point(device):
            if proxied:
                ui.button(
                    t("Stop reading") if here else t("Take the proxy away"),
                    icon="link_off",
                    on_click=lambda: self.leave(device),
                ).props(f"{flat} color=grey-8")
            else:
                ui.button(
                    t("Read its network"),
                    icon="sensors",
                    on_click=lambda: self.read(device),
                ).props(f"{flat} color=primary")
        else:
            address = network.own_address()
            steps = on_device.by_hand(device, address, self.proxy.port)
            ui.button(
                t("How to read it"),
                icon="help_outline",
                on_click=lambda: self.steps(
                    t("Reading {name}", name=device.name), steps
                ),
            ).props(f"{flat} color=grey-8")
        if device.platform is Platform.IOS and device.kind == devices.PHONE:
            return
        if trusted == on_device.TRUSTED:
            ui.button(
                t("Remove the certificate"),
                icon="remove_moderator",
                on_click=lambda: self.trust(device, False),
            ).props(f"{flat} color=grey-8")
        else:
            add = ui.button(
                t("Trust the certificate"),
                icon="verified_user",
                on_click=lambda: self.trust(device, True),
            ).props(f"{flat} color=primary")
            add.tooltip(
                t(
                    "Secure requests (HTTPS) can only be read when the device "
                    "trusts the certificate of Sentinel's proxy. It opens the "
                    "device to the proxy on this computer, and to nothing else."
                )
            )
        if device.platform is Platform.ANDROID:
            more = ui.button(icon="more_vert").props("flat round dense color=grey-7")
            named(more, t("More about the certificate on {name}", name=device.name))
            with more, ui.menu():
                ui.menu_item(
                    t("Install it by hand (Chrome reads only this)"),
                    on_click=lambda: self.trust(device, True, by_hand=True),
                )
                ui.menu_item(
                    t("Remove one installed by hand"),
                    on_click=lambda: self.trust(device, False, by_hand=True),
                )

    @ui.refreshable
    def top(self) -> None:
        """The proxy's switch, and the devices that are running."""
        proxy = self.proxy
        with ui.card().classes("w-full p-4 gap-2"):
            with ui.row().classes("w-full items-center gap-4"):
                switch = ui.switch(
                    t("Proxy"),
                    value=proxy.running,
                    on_change=lambda event: self.switch(bool(event.value)),
                )
                named(switch, t("The proxy"))
                where = f"{network.own_address()}:{proxy.port}"
                where = where if proxy.open_to_network else f"127.0.0.1:{proxy.port}"
                ui.label(
                    t("Reading at {where}", where=where)
                    if proxy.running
                    else t("Off. Nothing is read.")
                ).classes("text-sm s-muted grow")
                ui.checkbox(
                    t("Other devices on this network"),
                    value=proxy.open_to_network,
                    on_change=lambda event: self.open_up(bool(event.value)),
                ).tooltip(
                    t(
                        "Off: only this computer, its emulators and simulators, "
                        "and Android phones connected to it can use the proxy. "
                        "On: any device on the network can, which an iPhone needs."
                    )
                )
            if proxy.problem and not proxy.running:
                ui.label(proxy.problem).classes("text-sm text-negative s-wrap")
            if not self.running:
                ui.label(
                    t(
                        "No device is running. Start one on the Devices page, or "
                        "point any device at the proxy by hand."
                    )
                ).classes("text-sm s-muted")
            for device in self.running:
                self._device(device)

    def _filters(self) -> None:
        with ui.row().classes("w-full items-center gap-3"):
            host = ui.input(
                t("Server"), on_change=lambda event: self.filter(host=event.value or "")
            )
            host.props("outlined dense clearable debounce=300").style("width: 220px")
            host.tooltip(t("Only requests to servers with this in their name"))
            ui.select(
                {"": t("Every method")} | {name: name for name in METHODS},
                value="",
                label=t("Method"),
                on_change=lambda event: self.filter(method=event.value or ""),
            ).props("outlined dense options-dense").style("width: 150px")
            ui.select(
                {key: t(label) for key, label in ANSWERS.items()},
                value="",
                label=t("Answer"),
                on_change=lambda event: self.filter(answer=event.value or ""),
            ).props("outlined dense options-dense").style("width: 240px")
            words = ui.input(
                t("Words"), on_change=lambda event: self.filter(words=event.value or "")
            )
            words.props("outlined dense clearable debounce=300").classes("grow")
            words.tooltip(
                t(
                    "Only exchanges that have every one of these words, in the "
                    "address or in what was sent or answered"
                )
            )

    def build(self) -> None:
        """Lay out the page."""
        with page_body("max-w-7xl"):
            live_head(
                t("Network log"),
                self.pause,
                self.clear,
                self.save,
                t("A HAR file: browsers and API tools open it"),
            )
            # Outside what is drawn again when the page looks at the devices.
            self.dialogs = ui.element("div")
            self.top()
            self._filters()
            self.count = ui.label("").classes("text-sm s-muted")
            columns = [column | {"label": t(column["label"])} for column in COLUMNS]
            self.table = ui.table(columns=columns, rows=[], row_key="number")
            self.table.props(
                'flat dense virtual-scroll :rows-per-page-options="[0]" '
                "hide-pagination"
            )
            self.table.props["no-data-label"] = t("No exchange to show")
            self.table.classes("w-full s-mono text-xs cursor-pointer").style(
                "height: calc(100vh - 430px); min-height: 320px"
            )
            self.table.add_slot("body-cell-outcome", _OUTCOME_CELL)
            self.table.add_slot("body-cell-path", _PATH_CELL)
            self.table.on(
                "rowClick", lambda event: self.open_exchange(event.args[1]["number"])
            )
            # The path is a button, so the keyboard opens a row as well.
            self.table.on("open", lambda event: self.open_exchange(event.args))
        self.redraw()
        ui.timer(0.1, self.look, once=True)
        ui.timer(0.7, self.tick)


@ui.page("/network")
def page_network() -> None:
    """What the devices ask of the internet, read by a proxy on this computer."""
    header("Devices")
    NetworkPage().build()
