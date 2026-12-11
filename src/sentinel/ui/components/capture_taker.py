"""The panel of the Captures page that takes a new screenshot or recording.

It captures one of four things: the screen, a window or a tab, which the
browser the web app is open in captures itself; a web page, in a browser
window Sentinel opens and the person uses; or a running Android device or
iOS simulator, through the system's own tools.

Its buttons are made once and only shown, hidden or switched off, so the
keyboard stays on the button it pressed.
"""

import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from nicegui import app, run, ui

from sentinel.capture_sources import DeviceRecording, about_device, device_picture
from sentinel.captures import Saved, save_image, save_video
from sentinel.config import DEVICES, Settings
from sentinel.devices import Device, Tools, find_tools, list_devices
from sentinel.i18n import later, t
from sentinel.inspector_web import PageInspector
from sentinel.models import SessionConfig
from sentinel.page_check import address_of
from sentinel.platforms import Platform
from sentinel.profiles import list_profiles
from sentinel.ui.components.inspector_parts import CLEAN, session_choices
from sentinel.ui.layout import named

SCREEN, WEB, ANDROID, IOS = "screen", "web", "android", "ios"
SOURCES: dict[str, str] = {
    SCREEN: later("Screen"),
    WEB: later("Web page"),
    ANDROID: later("Android"),
    IOS: later("iOS simulator"),
}
_KEPT = "captures.source"  # the source chosen last, kept for the browser
_PLATFORMS = {ANDROID: Platform.ANDROID, IOS: Platform.IOS}
CANCELLED = "cancelled"  # the person closed the browser's dialog
UNSUPPORTED = "unsupported"  # the browser cannot capture the screen


def elapsed(seconds: float) -> str:
    """``0:07``, ``12:30``: how long a recording has run."""
    whole = int(seconds)
    return f"{whole // 60}:{whole % 60:02d}"


def web_about(settings: Settings, browser: str) -> str:
    """What a capture of a web page shows: the phone or tablet the browser
    acts as, when it acts as one, then the browser and its version."""
    device = DEVICES.get(settings.browser.device)
    if device is None or device.kind == "desktop":
        return browser
    return f"{device.label} {browser}"


class CaptureTaker:  # pylint: disable=too-many-instance-attributes
    """Takes captures and hands the name of each one saved to ``saved``."""

    def __init__(self, settings: Settings, saved: Callable[[str], None]) -> None:
        self.settings = settings
        self.saved = saved
        self.source = str(app.storage.user.get(_KEPT, SCREEN))
        if self.source not in SOURCES:
            self.source = SCREEN
        self.address = ""
        self.profile = CLEAN
        self.sound = False
        self.window: PageInspector | None = None
        self.devices: list[Device] = []
        self.device_id = ""
        self.tools: Tools | None = None
        self.recording: DeviceRecording | None = None
        self.web_video: tempfile.TemporaryDirectory[str] | None = None
        self.filming = ""  # the source being recorded; empty when none is
        self.since = 0.0
        self.busy = False
        self.card: Any = None
        self.status: Any = None
        self.controls: dict[str, Any] = {}

    # ── what the page says ────────────────────────────────────────────────

    def _say(self, text: str) -> None:
        if self.status is not None:
            self.status.set_text(text)

    def _done(self, saved: Saved) -> None:
        if saved.path is None:
            self._say("")
            with self.card:
                ui.notify(
                    t("The capture was not saved: {problem}", problem=saved.error),
                    type="negative",
                    multi_line=True,
                )
            return
        self._say(t("Saved {name}", name=saved.path.name))
        self.saved(saved.path.name)

    def _warn(self, text: str) -> None:
        with self.card:
            ui.notify(text, type="warning", multi_line=True)

    def _sync(self) -> None:
        """Show the buttons that fit, and switch off the ones that cannot work now."""
        if not self.controls:
            return
        web, filming, busy = self.source == WEB, bool(self.filming), self.busy
        ready = self._ready()
        shown = {
            "open": web and self.window is None,
            "close": web and self.window is not None,
            "start": not filming,
            "stop": filming,
        }
        for key, visible in shown.items():
            self.controls[key].set_visibility(visible)
        self.controls["open"].set_enabled(not busy)
        self.controls["start"].set_enabled(ready and not busy)
        # A web page can be photographed while it is being recorded.
        self.controls["shot"].set_enabled(
            ready and not busy and (not filming or self.filming == WEB)
        )
        self.controls["source"].set_enabled(not filming and not busy)

    def _ready(self) -> bool:
        if self.source == WEB:
            return self.window is not None
        if self.source in _PLATFORMS:
            return self._device() is not None
        return True

    async def _choose(self, source: str) -> None:
        self.source = source
        app.storage.user[_KEPT] = source
        self.devices = []
        self.fields.refresh()
        self._sync()
        if source in _PLATFORMS:
            await self.find_devices()

    # ── devices ───────────────────────────────────────────────────────────

    async def find_devices(self) -> None:
        """Look for the running devices of the chosen platform."""
        platform = _PLATFORMS.get(self.source)
        if platform is None:
            return
        self.tools = self.tools or await run.io_bound(find_tools)
        found = await run.io_bound(list_devices, self.tools)
        self.devices = [device for device in found[platform].devices if device.running]
        ids = [device.id for device in self.devices]
        if self.device_id not in ids:
            self.device_id = ids[0] if ids else ""
        self.fields.refresh()
        self._sync()

    def _device(self) -> Device | None:
        return next((d for d in self.devices if d.id == self.device_id), None)

    # ── a web page in a window of its own ─────────────────────────────────

    async def open_page(self) -> None:
        """Open the address in a browser window the person can use."""
        url = address_of(self.address)
        if url is None:
            self._warn(
                t("Type the address of a web page, such as https://example.com.")
            )
            return
        await self.close_page()
        session = SessionConfig()
        if self.profile != CLEAN:
            session = SessionConfig(mode="profile", profile=self.profile)
        self.busy = True
        self._sync()
        self._say(t("Opening the browser…"))
        held, problem = await run.io_bound(
            PageInspector.open, self.settings, session, False
        )
        if held is not None:
            problem = await run.io_bound(held.goto, url)
        self.window = held
        self.busy = False
        self._say(problem)
        self._sync()

    async def close_page(self) -> None:
        """Close the browser window, ending a recording of it first."""
        if self.filming == WEB:
            await self.stop()
        held, self.window = self.window, None
        if held is not None:
            await run.io_bound(held.close)
            self._sync()

    # ── taking ────────────────────────────────────────────────────────────

    async def picture(self) -> None:
        """Take a screenshot of the chosen source."""
        self.busy = True
        self._sync()
        try:
            await self._picture()
        finally:
            self.busy = False
            self._sync()

    async def _picture(self) -> None:
        folder = self.settings.captures_dir
        choices = self.settings.screen_captures
        if self.source == SCREEN:
            self._say(t("Choose what to capture in the browser's dialog."))
            with self.card:
                answer = await ui.run_javascript(
                    "return sentinelCapture.picture()", timeout=600
                )
            self._from_browser(answer or {})
            return
        if self.source == WEB:
            if self.window is None:
                return
            picture, problem = await run.io_bound(self.window.picture)
            about = web_about(
                self.settings, await run.io_bound(self.window.browser_name)
            )
        else:
            device = self._device()
            if device is None or self.tools is None:
                return
            picture, problem = await run.io_bound(device_picture, device, self.tools)
            about = about_device(device)
        if problem:
            self._done(Saved(error=problem))
            return
        self._say(t("Saving…"))
        self._done(await run.io_bound(save_image, choices, folder, picture, about))

    def _from_browser(self, answer: dict[str, Any]) -> None:
        """What the browser said about a picture of the screen it sent."""
        error = str(answer.get("error", ""))
        if not self._refused(error):
            name = str(answer.get("name", ""))
            self._done(Saved(Path(name) if name else None, error))

    def _refused(self, error: str) -> bool:
        """True when the browser took nothing: it was not let, or cannot."""
        if error == CANCELLED:
            self._say(t("Nothing was captured."))
            return True
        if error == UNSUPPORTED:
            self._say("")
            self._warn(
                t(
                    "This browser cannot capture the screen. Open Sentinel at "
                    "http://127.0.0.1 or http://localhost, in a recent Chrome, "
                    "Edge, Firefox or Safari."
                )
            )
            return True
        return False

    async def start(self) -> None:
        """Start to record the chosen source."""
        self.busy = True
        self._sync()
        try:
            problem = await self._start()
        finally:
            self.busy = False
        if not problem:
            self.filming = self.source
            self.since = time.monotonic()
            self._say(t("Recording {time}", time=elapsed(0)))
        elif not self._refused(problem):
            self._say("")
            self._warn(problem)
        self._sync()

    async def _start(self) -> str:
        if self.source == SCREEN:
            self._say(t("Choose what to record in the browser's dialog."))
            sound = "true" if self.sound else "false"
            with self.card:
                answer = await ui.run_javascript(
                    f"return sentinelCapture.start({sound})", timeout=600
                )
            return str(answer or "")
        if self.source == WEB:
            if self.window is None:
                return t("Open the page first.")
            # pylint: disable-next=consider-using-with
            self.web_video = tempfile.TemporaryDirectory()
            return await run.io_bound(
                self.window.film, Path(self.web_video.name) / "page.webm"
            )
        device = self._device()
        if device is None or self.tools is None:
            return t("Choose a running device first.")
        self.recording = DeviceRecording(device, self.tools)
        return await run.io_bound(self.recording.begin)

    async def stop(self) -> None:
        """Stop recording, and save what was recorded."""
        filming, self.filming = self.filming, ""
        self._sync()
        if filming == SCREEN:
            # The browser sends the video, and says when it is saved.
            with self.card:
                ui.run_javascript("sentinelCapture.stop()")
            return
        self._say(t("Saving…"))
        self.busy = True
        self._sync()
        try:
            await self._save_recording(filming)
        finally:
            self.busy = False
            self._sync()

    async def _save_recording(self, filming: str) -> None:
        choices = self.settings.screen_captures
        folder = self.settings.captures_dir
        if filming == WEB and self.window is not None and self.web_video is not None:
            work, self.web_video = self.web_video, None
            problem = await run.io_bound(self.window.stop_film)
            about = web_about(
                self.settings, await run.io_bound(self.window.browser_name)
            )
            parts = [Path(work.name) / "page.webm"]
            saved = await run.io_bound(save_video, choices, folder, parts, about)
            work.cleanup()
            self._done(saved if saved.path or not problem else Saved(error=problem))
        elif self.recording is not None:
            recording, self.recording = self.recording, None
            parts = await run.io_bound(recording.finish)
            if recording.problem:
                self._warn(recording.problem)
            about = about_device(recording.device)
            self._done(await run.io_bound(save_video, choices, folder, parts, about))
            await run.io_bound(recording.close)

    def heard(self, state: str, name: str, error: str) -> None:
        """The browser's word on a recording of the screen: saving, or saved."""
        if state == "saving":
            self.filming = ""
            self._say(t("Saving…"))
            self._sync()
        elif not self._refused(error):
            self._done(Saved(Path(name) if name else None, error))

    def tick(self) -> None:
        """Show how long the recording has run."""
        if self.filming:
            seconds = time.monotonic() - self.since
            self._say(t("Recording {time}", time=elapsed(seconds)))

    def close(self) -> None:
        """Let the browser window and a device's recorder go."""
        held, self.window = self.window, None
        if held is not None:
            held.close()
        recording, self.recording = self.recording, None
        if recording is not None:
            recording.close()
        if self.web_video is not None:
            self.web_video.cleanup()

    # ── the panel ─────────────────────────────────────────────────────────

    @ui.refreshable_method
    def fields(self) -> None:
        """What the chosen source needs to know."""
        if self.source == SCREEN:
            ui.label(
                t(
                    "The browser asks which screen, window or tab to capture. "
                    "A recording ends with Stop recording, or when the sharing ends."
                )
            ).classes("text-sm s-muted")
            sound = ui.switch(t("Record the sound too"), value=self.sound)
            sound.bind_value(self, "sound").props("dense")
        elif self.source == WEB:
            self._web_fields()
        else:
            self._device_fields()

    def _web_fields(self) -> None:
        with ui.row().classes("w-full items-start gap-3"):
            address = (
                ui.input(
                    t("Address"), value=self.address, placeholder="https://example.com"
                )
                .props("outlined dense")
                .classes("grow")
            )
            address.bind_value(self, "address")
            address.on("keydown.enter", self.open_page)
            choices = session_choices(list_profiles(self.settings))
            if self.profile not in choices:
                self.profile = CLEAN
            session = ui.select(choices, value=self.profile, label=t("Browser session"))
            session.props("outlined dense").style("min-width: 200px")
            session.bind_value(self, "profile")
        ui.label(
            t(
                "The page opens in a browser window of its own, the browser a "
                "card runs in. Use the page there; the screenshot and the "
                "recording are of that window."
            )
        ).classes("text-sm s-muted")

    def _device_fields(self) -> None:
        with ui.row().classes("w-full items-center gap-3"):
            if self.devices:
                options = {
                    device.id: f"{device.name} · {device.system}".strip(" ·")
                    for device in self.devices
                }
                chosen = ui.select(options, value=self.device_id, label=t("Device"))
                chosen.props("outlined dense").style("min-width: 280px")
                chosen.bind_value(self, "device_id").on_value_change(self._sync)
            else:
                ui.label(
                    t("No Android device is running. Start one on the Devices page.")
                    if self.source == ANDROID
                    else t(
                        "No iOS simulator is running. Start one on the Devices page."
                    )
                ).classes("text-sm s-muted")
            ui.button(
                t("Look again"), icon="refresh", on_click=self.find_devices
            ).props("flat no-caps dense")

    def _buttons(self) -> None:
        with ui.row().classes("items-center gap-2"):
            self.controls["open"] = ui.button(
                t("Open the page"), icon="open_in_new", on_click=self.open_page
            ).props("unelevated no-caps")
            self.controls["shot"] = ui.button(
                t("Take a screenshot"), icon="photo_camera", on_click=self.picture
            ).props("unelevated no-caps")
            self.controls["start"] = ui.button(
                t("Start recording"), icon="fiber_manual_record", on_click=self.start
            ).props("outline no-caps")
            self.controls["stop"] = ui.button(
                t("Stop recording"), icon="stop", on_click=self.stop
            ).props("unelevated no-caps color=negative")
            self.controls["close"] = ui.button(
                t("Close the browser"), icon="close", on_click=self.close_page
            ).props("flat no-caps")

    def build(self) -> None:
        """The panel: the source, what it needs, and the buttons."""
        with ui.card().classes("w-full p-5 gap-3") as self.card:
            ui.label(t("New capture")).classes("text-lg font-semibold").props(
                'role="heading" aria-level="2"'
            )
            source = ui.toggle(
                {key: t(label) for key, label in SOURCES.items()},
                value=self.source,
                on_change=lambda event: self._choose(event.value),
            ).props("no-caps unelevated toggle-color=primary")
            self.controls["source"] = named(source, t("What to capture"))
            self.fields()
            self._buttons()
            self.status = ui.label("").classes("text-sm").props('aria-live="polite"')
        self._sync()
        ui.on(
            "sentinel-capture",
            lambda event: self.heard(
                str(event.args.get("state", "")),
                str(event.args.get("name", "")),
                str(event.args.get("error", "")),
            ),
        )
        ui.timer(1.0, self.tick)
        ui.context.client.on_delete(self.close)
        if self.source in _PLATFORMS:
            ui.timer(0.1, self.find_devices, once=True)
