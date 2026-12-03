"""The log of a device, live: what it and its apps write while they run."""

from typing import Any

from nicegui import run, ui

from sentinel import device_logs, devices
from sentinel.device_logs import LEVELS, Filter, LogLine, LogStream
from sentinel.devices import Device
from sentinel.ui.layout import header, page_body

SHOWN_LINES = 2000  # how many lines the page holds at once
# How each level reads on the page.
LEVEL_CLASSES: dict[str, str] = {
    "V": "s-muted",
    "D": "s-muted",
    "I": "",
    "W": "text-warning",
    "E": "text-negative",
    "F": "text-negative font-bold",
}


def file_name(device: Device, app: str) -> str:
    """A name for the file a log is saved to: the device, the app, and ``.log``."""
    words = "-".join(part for part in (device.name, app) if part)
    safe = "".join(sign if sign.isalnum() or sign in "-._" else "-" for sign in words)
    return f"{safe.strip('-') or 'device'}.log"


def shown(
    lines: list[LogLine], wanted: Filter, most: int = SHOWN_LINES
) -> list[LogLine]:
    """The lines a filter lets through, the newest ``most`` of them."""
    return [line for line in lines if wanted.takes(line)][-most:]


class LogPage:
    """One device's log on a page, with its filters."""

    def __init__(self, chosen: str) -> None:
        self.tools = devices.find_tools()
        self.chosen = chosen
        self.running: list[Device] = []
        self.stream: LogStream | None = None
        self.wanted = Filter()
        self.seen = 0
        self.paused = False
        self.view: ui.log | None = None
        self.note: ui.label | None = None
        self.app: Any = None
        self.picker: Any = None

    @property
    def device(self) -> Device | None:
        """The device whose log is shown."""
        return devices.find(self.running, self.chosen) if self.chosen else None

    def _say(self, text: str) -> None:
        if self.note is not None:
            self.note.set_text(text)

    async def open(self) -> None:
        """Find the devices that are running and follow the chosen one."""
        found = await run.io_bound(devices.list_devices, self.tools)
        self.running = [d for part in found.values() for d in part.devices if d.running]
        if self.picker is not None:
            self.picker.set_options(
                {d.id: f"{d.name} · {d.system}" for d in self.running}
            )
        if not self.chosen and len(self.running) == 1:
            self.chosen = self.running[0].id
        if self.picker is not None:
            self.picker.set_value(self.chosen if self.device else None)
        await self.follow()

    async def follow(self) -> None:
        """Stop the log that is followed, and follow the chosen device's."""
        self.close()
        device = self.device
        if device is None:
            self._say(
                "Choose a device that is running."
                if self.running
                else "No device is running. Start one on the Devices page."
            )
            return
        self.stream = LogStream(device, self.tools)
        problem = await run.io_bound(self.stream.start)
        self._say(problem or f"Following the log of {device.name}.")
        if self.app is not None:
            apps = await run.io_bound(device_logs.apps_of, device, self.tools)
            self.app.set_options(apps)
        self.redraw()

    def redraw(self) -> None:
        """Show again what the stream holds, through the filter as it is now."""
        if self.view is None:
            return
        self.view.clear()
        lines = self.stream.lines_after(0) if self.stream else []
        self.seen = lines[-1].number if lines else 0
        for line in shown(lines, self.wanted):
            self.view.push(line.text(), classes=LEVEL_CLASSES.get(line.level, ""))

    def tick(self) -> None:
        """Add the lines that came since the last look."""
        if self.stream is None or self.view is None or self.paused:
            return
        for line in self.stream.lines_after(self.seen):
            self.seen = line.number
            if self.wanted.takes(line):
                self.view.push(line.text(), classes=LEVEL_CLASSES.get(line.level, ""))

    def filter(self, **changed: str) -> None:
        """Change one thing about which lines are shown."""
        now = {
            "app": self.wanted.app,
            "level": self.wanted.level,
            "words": self.wanted.words,
        } | changed
        self.wanted = Filter(**now)
        self.redraw()

    def pause(self, button: ui.button) -> None:
        """Hold the page still, or let it move again. The log is read all the same."""
        self.paused = not self.paused
        button.set_text("Go on" if self.paused else "Pause")
        button.props(f"icon={'play_arrow' if self.paused else 'pause'}")
        if not self.paused:
            self.redraw()

    def save(self) -> None:
        """Hand the lines that are shown to the person, as a file."""
        device = self.device
        lines = shown(
            self.stream.lines_after(0) if self.stream else [], self.wanted, 10**9
        )
        if device is None or not lines:
            ui.notify("There are no lines to save", type="warning")
            return
        text = "\n".join(line.text() for line in lines) + "\n"
        ui.download.content(text, file_name(device, self.wanted.app), "text/plain")

    def close(self) -> None:
        """Stop following the log."""
        if self.stream is not None:
            self.stream.stop()
            self.stream = None

    def _filters(self) -> None:
        with ui.row().classes("w-full items-center gap-3"):

            def choose(event: Any) -> None:
                self.chosen = event.value or ""
                ui.timer(0.01, self.follow, once=True)

            self.picker = ui.select({}, label="Device", on_change=choose)
            self.picker.props("outlined dense options-dense").style("width: 260px")
            self.app = ui.select(
                [],
                label="App",
                with_input=True,
                new_value_mode="add-unique",
                clearable=True,
                on_change=lambda event: self.filter(app=event.value or ""),
            ).props("outlined dense options-dense")
            self.app.style("width: 280px").tooltip(
                "Only what this app wrote: its package on Android, its name on "
                "iOS. Type part of a name to see every app that has it."
            )
            ui.select(
                LEVELS,
                value="V",
                label="This serious, or more",
                on_change=lambda event: self.filter(level=event.value or "V"),
            ).props("outlined dense options-dense").style("width: 190px")
            words = ui.input(
                "Words", on_change=lambda event: self.filter(words=event.value or "")
            )
            words.props("outlined dense clearable debounce=300").classes("grow")
            words.tooltip("Only lines that have every one of these words")

    def build(self) -> None:
        """Lay out the page."""
        with page_body("max-w-7xl"):
            with ui.link(target="/devices").classes(
                "no-underline s-muted flex items-center gap-1"
            ):
                ui.icon("arrow_back", size="16px")
                ui.label("All devices").classes("text-sm")
            with ui.row().classes("w-full items-center justify-between"):
                ui.label("Device log").classes("text-2xl font-bold")
                with ui.row().classes("items-center gap-2"):
                    pause = ui.button("Pause", icon="pause").props("flat no-caps")
                    pause.on_click(lambda: self.pause(pause))
                    ui.button("Clear", icon="clear_all", on_click=self.clear).props(
                        "flat no-caps"
                    )
                    ui.button("Save", icon="download", on_click=self.save).props(
                        "outline no-caps"
                    )
            self._filters()
            self.note = ui.label("Looking for the devices that are running…")
            self.note.classes("text-sm s-muted")
            self.view = ui.log(max_lines=SHOWN_LINES)
            self.view.classes("w-full s-mono text-xs").style(
                "height: calc(100vh - 330px); min-height: 320px; white-space: pre-wrap"
            )
        ui.context.client.on_disconnect(self.close)
        ui.timer(0.1, self.open, once=True)
        ui.timer(0.5, self.tick)

    def clear(self) -> None:
        """Empty the page. Lines that come from now on are shown."""
        if self.view is not None:
            self.view.clear()
        lines = self.stream.lines_after(0) if self.stream else []
        self.seen = lines[-1].number if lines else self.seen


@ui.page("/logs")
def page_device_log(device: str = "") -> None:
    """The log of one device that is running, live and filtered."""
    header("Devices")
    LogPage(device).build()
