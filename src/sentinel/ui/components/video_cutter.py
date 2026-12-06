"""The video cutter: a recording from the library with its ends trimmed and
parts cut out, saved beside it as a new capture (``capture_edits.save_cut``).

The video plays as it will be saved: ``assets/capture_cutter.js`` skips the
parts cut out. Each time is typed in seconds, or taken from where the video
stands with the button beside it.
"""

import asyncio
import json
from collections.abc import Callable
from typing import Any
from urllib.parse import quote

from nicegui import ui

from sentinel.capture_edits import SHORTEST, Cuts, kept_parts, save_cut
from sentinel.captures import VideoFacts
from sentinel.i18n import t
from sentinel.ui.layout import named, named_group
from sentinel.ui.services import get_settings

VIDEO_ID = "s-cut-video"
SCRIPT = '<script src="/assets/capture_cutter.js"></script>'
CSS = """
.s-cut-bar { position: relative; width: 100%; height: 14px; border-radius: 7px;
    background: var(--s-tint); overflow: hidden;
    box-shadow: inset 0 0 0 1px rgb(127 127 127 / 0.45); }
.s-cut-kept { position: absolute; top: 0; bottom: 0; background: var(--q-primary); }
"""


def back_and_save(save: Callable[[], Any]) -> ui.button:
    """The buttons under an editor: back to the library, and Save, which is
    returned."""
    ui.button(
        t("Back to the library"),
        icon="arrow_back",
        on_click=lambda: ui.navigate.to("/captures"),
    ).props("flat no-caps")
    return ui.button(t("Save"), icon="save", on_click=save).props("unelevated no-caps")


def clock(seconds: float) -> str:
    """A time in a video, to the tenth of a second, such as ``1:02.3``."""
    tenths = round(max(seconds, 0.0) * 10)
    minutes, tenths = divmod(tenths, 600)
    hours, minutes = divmod(minutes, 60)
    whole, tenth = divmod(tenths, 10)
    if hours:
        return f"{hours}:{minutes:02d}:{whole:02d}.{tenth}"
    return f"{minutes}:{whole:02d}.{tenth}"


def span(part: tuple[float, float]) -> str:
    """A part of a video, such as ``0:02.0 – 0:04.5``."""
    return f"{clock(part[0])} – {clock(part[1])}"


class VideoCutter:
    """Trim a video and cut parts out of it, then keep the result."""

    def __init__(
        self,
        opened: tuple[str, str, int],
        facts: VideoFacts,
        cuts: Cuts,
    ) -> None:
        # The capture opened, the original it was made from, and its version.
        self.name, self.source, self.version = opened
        self.facts = facts
        self.start = min(max(cuts.start, 0.0), facts.seconds)
        self.end = min(cuts.end, facts.seconds)
        self.removed: list[tuple[float, float]] = list(cuts.removed)
        self.sound = cuts.sound and facts.sound
        self.cut_from = 0.0
        self.cut_to = 0.0
        self.root: ui.column | None = None
        self.title: ui.label | None = None
        self.save_button: ui.button | None = None
        self.empty: ui.label | None = None

    def cuts(self) -> Cuts:
        """The cuts as chosen now."""
        return Cuts(self.start, self.end, tuple(self.removed), self.sound)

    def parts(self) -> list[tuple[float, float]]:
        """The parts of the video that are kept, in order."""
        return kept_parts(self.cuts(), self.facts.seconds)

    def tell_player(self) -> None:
        """Let the video skip the parts cut out while it plays."""
        parts = [list(part) for part in self.parts()]
        assert self.root is not None
        with self.root:
            ui.run_javascript(
                f"window.sentinelCutter && sentinelCutter.keep({json.dumps(parts)})"
            )

    def _changed(self) -> None:
        self.tell_player()
        left = bool(self.parts())
        if self.save_button is not None and self.empty is not None:
            self.save_button.set_enabled(left)
            self.empty.set_visibility(not left)
        self.timeline.refresh()

    async def _now(self) -> float:
        assert self.root is not None
        with self.root:
            where: Any = await ui.run_javascript(
                "return window.sentinelCutter ? sentinelCutter.now() : 0"
            )
        return round(float(where or 0), 1)

    def cut_out(self) -> None:
        """Take the part chosen out of the video."""
        first, last = sorted((self.cut_from, self.cut_to))
        if last - first < SHORTEST:
            assert self.root is not None
            with self.root:
                ui.notify(t("Choose where the part to cut out starts and ends."))
            return
        self.removed.append((first, last))
        self._changed()

    def put_back(self, part: tuple[float, float]) -> None:
        """Put a part cut out back into the video."""
        if part in self.removed:
            self.removed.remove(part)
        self._changed()

    async def save(self) -> None:
        """Keep the video as cut, beside the original."""
        assert self.save_button is not None and self.root is not None
        settings = get_settings()
        self.save_button.props("loading")
        try:
            saved = await asyncio.to_thread(
                save_cut,
                settings.screen_captures,
                settings.captures_dir,
                self.name,
                self.cuts(),
            )
        finally:
            self.save_button.props(remove="loading")
        with self.root:
            if saved.path is None:
                ui.notify(
                    t("The video was not saved: {problem}", problem=saved.error),
                    type="negative",
                    multi_line=True,
                    close_button=t("Close"),
                    timeout=0,
                )
                return
            self.name = saved.path.name
            if self.title is not None:
                self.title.set_text(self.name)
            address = json.dumps(f"/captures/edit/{quote(self.name)}")
            ui.run_javascript(f"window.history.replaceState(null, '', {address})")
            ui.notify(t("Saved {name}", name=self.name), type="positive")

    @ui.refreshable_method
    def timeline(self) -> None:
        """The kept parts drawn along the video's length, and the parts cut out."""
        total = self.facts.seconds or 1.0
        parts = self.parts()
        kept = ", ".join(span(part) for part in parts) or "–"
        strip = ui.element("div").classes("s-cut-bar").props('role="img"')
        named(strip, t("Kept: {parts}", parts=kept))
        with strip:
            for first, last in parts:
                left, wide = first / total * 100, (last - first) / total * 100
                ui.element("div").classes("s-cut-kept").style(
                    f"left: {left:.3f}%; width: {wide:.3f}%"
                )
        length = sum(last - first for first, last in parts)
        ui.label(
            t(
                "{kept} kept of {total}",
                kept=clock(length),
                total=clock(self.facts.seconds),
            )
        ).classes("text-sm s-muted").props('aria-live="polite"')
        for part in sorted(self.removed):
            with ui.row().classes("items-center gap-2"):
                ui.icon("content_cut", size="18px").classes("s-muted")
                ui.label(t("Cut out: {part}", part=span(part))).classes("text-sm")
                back = ui.button(icon="undo", on_click=lambda p=part: self.put_back(p))
                label = t("Put back {part}", part=span(part))
                named(back.props("flat round dense"), label).tooltip(label)

    def _time(
        self,
        label: str,
        value: float,
        keep: Callable[[float], None],
        take: tuple[str, str],
    ) -> None:
        """A time typed in seconds, with a button that takes where the video
        stands. ``take`` is the button's icon and words."""
        field = (
            ui.number(
                label,
                value=round(value, 1),
                min=0,
                max=round(self.facts.seconds, 1),
                step=0.1,
                format="%.1f",
                on_change=lambda event: keep(float(event.value or 0)),
            )
            .props("outlined dense")
            .style("width: 150px")
        )

        async def here() -> None:
            field.set_value(await self._now())

        button = ui.button(icon=take[0], on_click=here).props("flat round dense")
        named(button, take[1]).tooltip(take[1])

    def _keep_start(self, value: float) -> None:
        self.start = value
        self._changed()

    def _keep_end(self, value: float) -> None:
        self.end = value
        self._changed()

    def _keep_sound(self, value: bool) -> None:
        self.sound = value

    def build(self) -> None:
        """The video, its timeline and the cuts."""
        self.root = ui.column().classes("w-full gap-3")
        with self.root:
            self.title = ui.label(self.name).classes("text-sm s-muted s-wrap -mt-3")
            ui.label(
                t(
                    "Pause the video where a part starts or ends: the button "
                    "beside each time takes that moment. While it plays, the "
                    "parts cut out are skipped. Saving keeps a new video with "
                    "-edited in its name, and the original stays as it was."
                )
            ).classes("text-sm s-muted s-wrap")
            address = f"/captures/file/{quote(self.source)}?v={self.version}"
            ui.video(address).props(f'id="{VIDEO_ID}"').classes("w-full").style(
                "max-height: 60vh; background: #000; border-radius: 8px"
            )
            with ui.column().classes("w-full gap-2"):
                self.timeline()
            with ui.row().classes("w-full items-center gap-x-8 gap-y-3"):
                with named_group(t("Keep"), "gap-2"):
                    self._time(
                        t("Start (seconds)"),
                        self.start,
                        self._keep_start,
                        ("first_page", t("Start here")),
                    )
                    self._time(
                        t("End (seconds)"),
                        self.end,
                        self._keep_end,
                        ("last_page", t("End here")),
                    )
                with named_group(t("Cut out a part"), "gap-2"):
                    self._time(
                        t("From (seconds)"),
                        0.0,
                        lambda value: setattr(self, "cut_from", value),
                        ("start", t("From here")),
                    )
                    self._time(
                        t("To (seconds)"),
                        0.0,
                        lambda value: setattr(self, "cut_to", value),
                        ("keyboard_tab", t("To here")),
                    )
                    ui.button(
                        t("Cut out"), icon="content_cut", on_click=self.cut_out
                    ).props("outline no-caps")
            sound = ui.switch(
                t("Keep the sound"),
                value=self.sound,
                on_change=lambda event: self._keep_sound(bool(event.value)),
            )
            if not self.facts.sound:
                sound.disable()
                ui.label(t("This video has no sound.")).classes("text-sm s-muted -mt-2")
            with ui.row().classes("w-full justify-end items-center gap-2"):
                self.empty = ui.label(t("Nothing would be left of the video."))
                self.empty.classes("text-sm text-negative")
                self.empty.set_visibility(not self.parts())
                self.save_button = back_and_save(self.save)
                self.save_button.set_enabled(bool(self.parts()))
