"""The screenshot and recording buttons of the Inspector.

They capture what the Inspector holds, the page in its browser or the screen
of its device, and keep it in the Captures library, named the way the
Captures page names its captures. An Android device and an iOS simulator are
recorded as the Captures page records them. A real iPhone, which only Appium
reaches, is recorded by Appium.
"""

import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from nicegui import run, ui

from sentinel.capture_sources import DeviceRecording, about_device, is_real_iphone
from sentinel.captures import Saved, save_image, save_video
from sentinel.devices import Device, Tools
from sentinel.i18n import t
from sentinel.inspector import Inspector
from sentinel.inspector_web import PageInspector
from sentinel.ui.components.capture_taker import elapsed, web_about
from sentinel.ui.services import get_settings

Held = Inspector | PageInspector


class InspectorCapture:  # pylint: disable=too-many-instance-attributes
    """Takes a screenshot of what the Inspector holds, or records it."""

    def __init__(
        self,
        tools: Tools,
        held: Callable[[], Held | None],
        device: Callable[[], Device | None],
    ) -> None:
        self.tools = tools
        self._held = held
        self._device = device
        self.filming: Held | None = None  # what is being recorded
        self.about = ""  # what the recording shows, for its name
        self.recording: DeviceRecording | None = None
        self.work: tempfile.TemporaryDirectory[str] | None = None
        self.film: Path | None = None  # where the browser or Appium writes it
        self.since = 0.0
        self.busy = False
        self.controls: dict[str, Any] = {}

    # ── what the page says ────────────────────────────────────────────────

    def sync(self) -> None:
        """Show the buttons that fit, and switch off the ones that cannot work now."""
        if not self.controls:
            return
        held, filming = self._held() is not None, self.filming is not None
        self.controls["shot"].set_enabled(held and not self.busy)
        self.controls["start"].set_visibility(not filming)
        self.controls["start"].set_enabled(held and not self.busy)
        self.controls["stop"].set_visibility(filming)
        self.controls["stop"].set_enabled(not self.busy)
        self.controls["clock"].set_visibility(filming)

    def _working(self, busy: bool) -> None:
        self.busy = busy
        self.sync()

    def _done(self, saved: Saved) -> None:
        if saved.path is None:
            ui.notify(
                t("The capture was not saved: {problem}", problem=saved.error),
                type="negative",
                multi_line=True,
            )
        else:
            ui.notify(t("Saved {name}", name=saved.path.name), type="positive")

    def tick(self) -> None:
        """Show how long the recording has run."""
        if self.filming is not None:
            seconds = time.monotonic() - self.since
            self.controls["clock"].set_text(
                t("Recording {time}", time=elapsed(seconds))
            )

    async def _about(self, held: Held) -> str:
        """What a capture shows, for its name: the browser, or the device."""
        if isinstance(held, PageInspector):
            return web_about(get_settings(), await run.io_bound(held.browser_name))
        device = self._device()
        return about_device(device) if device is not None else held.device

    # ── taking ────────────────────────────────────────────────────────────

    async def picture(self) -> None:
        """Take a screenshot and keep it in the library."""
        held = self._held()
        if held is None or self.busy:
            return
        self._working(True)
        try:
            picture, problem = await run.io_bound(held.picture)
            saved = Saved(error=problem)
            if not problem:
                settings = get_settings()
                about = await self._about(held)
                saved = await run.io_bound(
                    save_image,
                    settings.screen_captures,
                    settings.captures_dir,
                    picture,
                    about,
                )
            self._done(saved)
        finally:
            self._working(False)

    async def start(self) -> None:
        """Start to record."""
        held = self._held()
        if held is None or self.busy or self.filming is not None:
            return
        self._working(True)
        try:
            self.about = await self._about(held)
            problem = await self._start(held)
        finally:
            self.busy = False
        if problem:
            self._let_go()
            ui.notify(problem, type="warning", multi_line=True)
        else:
            self.filming, self.since = held, time.monotonic()
            self.tick()
        self.sync()

    async def _start(self, held: Held) -> str:
        device = self._device()
        if isinstance(held, Inspector) and device and not is_real_iphone(device):
            # The way the Captures page records it, which needs no Appium.
            self.recording = DeviceRecording(device, self.tools)
            return await run.io_bound(self.recording.begin)
        # pylint: disable-next=consider-using-with
        self.work = tempfile.TemporaryDirectory()
        ending = "webm" if isinstance(held, PageInspector) else "mp4"
        self.film = Path(self.work.name) / f"screen.{ending}"
        return await run.io_bound(held.film, self.film)

    async def stop(self) -> None:
        """Stop recording, and keep the video in the library."""
        held, self.filming = self.filming, None
        if held is None:
            return
        self._working(True)
        try:
            self._done(await self._stop(held))
        finally:
            self._let_go()
            self._working(False)

    async def _stop(self, held: Held) -> Saved:
        problem, lasted = "", time.monotonic() - self.since
        if self.recording is not None:
            parts = await run.io_bound(self.recording.finish)
        else:
            problem = await run.io_bound(held.stop_film)
            parts = [self.film] if self.film is not None else []
        settings = get_settings()
        choices, folder = settings.screen_captures, settings.captures_dir
        # Appium's clock for an iPhone's recording can run fast or slow; the
        # page's is right.
        appium = isinstance(held, Inspector) and self.recording is None
        saved = await run.io_bound(
            save_video,
            choices,
            folder,
            parts,
            self.about,
            lasted=lasted if appium else 0.0,
        )
        return saved if saved.path or not problem else Saved(error=problem)

    def _let_go(self) -> None:
        """Let the recorder and the recorded files go."""
        recording, self.recording = self.recording, None
        if recording is not None:
            recording.close()
        work, self.work, self.film = self.work, None, None
        if work is not None:
            work.cleanup()

    def close(self) -> None:
        """The page is gone: a recording that was being made is let go."""
        self.filming = None
        self._let_go()

    # ── the buttons ───────────────────────────────────────────────────────

    def build(self) -> None:
        """The buttons, and how long a recording has run."""
        self.controls["shot"] = (
            ui.button(
                t("Take a screenshot"), icon="photo_camera", on_click=self.picture
            )
            .props("flat no-caps")
            .tooltip(t("Keep a picture of the screen in the Captures library"))
        )
        self.controls["start"] = ui.button(
            t("Start recording"), icon="fiber_manual_record", on_click=self.start
        ).props("flat no-caps")
        self.controls["stop"] = ui.button(
            t("Stop recording"), icon="stop", on_click=self.stop
        ).props("unelevated no-caps color=negative")
        self.controls["clock"] = ui.label("").classes("text-sm")
        self.sync()
        ui.timer(1.0, self.tick)
