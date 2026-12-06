"""Editing a capture from the library: a picture drawn on, with arrows, boxes,
notes, markers and icons, or a video trimmed and cut (``video_cutter``).

The drawing happens in the browser (``assets/capture_editor.js``, built on
Fabric.js). This page lays out its tools and tells it what was chosen; saving
goes through ``/captures/edits/<name>`` (``sentinel.capture_edits``).
"""

import asyncio
import json
from typing import Any

from nicegui import ui

from sentinel.capture_edits import Cuts, kind_of, read_edit
from sentinel.captures import IMAGE, VIDEO, video_facts
from sentinel.i18n import later, t
from sentinel.ui.components import video_cutter
from sentinel.ui.layout import header, named, named_group, page_body, page_title
from sentinel.ui.services import get_settings

STAGE_ID = "s-editor-stage"
SCRIPTS = (
    '<script src="/assets/vendor/fabric-7.4.0.min.js"></script>'
    '<script src="/assets/capture_editor.js"></script>'
)
TOOLS: list[tuple[str, str, str]] = [
    ("select", "near_me", later("Choose and move")),
    ("arrow", "north_east", later("Arrow")),
    ("box", "crop_square", later("Box")),
    ("circle", "radio_button_unchecked", later("Circle")),
    ("pen", "draw", later("Pen")),
    ("highlight", "border_color", later("Marker")),
    ("text", "title", later("Note")),
    ("hide", "visibility_off", later("Hide a private detail")),
]
ICONS: list[tuple[str, str, str]] = [
    ("number", "looks_one", later("Numbered step")),
    ("tick", "check_circle", later("Tick")),
    ("cross", "cancel", later("Cross")),
    ("warning", "error", later("Exclamation mark")),
    ("question", "help", later("Question mark")),
]
COLOURS: list[tuple[str, str]] = [
    ("#e53935", later("Red")),
    ("#fdd835", later("Yellow")),
    ("#43a047", later("Green")),
    ("#1e88e5", later("Blue")),
    ("#212121", later("Black")),
    ("#ffffff", later("White")),
]
WIDTHS: dict[str, str] = {
    "thin": later("Thin"),
    "medium": later("Medium"),
    "thick": later("Thick"),
}
_CSS = """
.s-editor-tools .q-btn[aria-pressed="true"] { background: var(--s-tint);
    color: var(--q-primary); box-shadow: inset 0 0 0 2px var(--q-primary); }
.s-swatch { width: 28px; height: 28px; min-width: 28px !important;
    min-height: 28px !important; padding: 0; border: 1px solid rgb(0 0 0 / 0.35); }
.s-swatch[aria-pressed="true"] { box-shadow: 0 0 0 2px var(--s-surface, #fff),
    0 0 0 4px var(--q-primary); }
#s-editor-stage { width: 100%; display: flex; justify-content: center;
    background: var(--s-tint); border-radius: 8px; padding: 8px; }
#s-editor-stage .canvas-container { box-shadow: 0 1px 4px rgb(0 0 0 / 0.25); }
"""


def _in_browser(method: str, value: str | None = None) -> str:
    """The call that tells the drawing in the browser what was chosen."""
    argument = "" if value is None else json.dumps(value)
    return f"window.sentinelEditor && sentinelEditor.{method}({argument})"


def _pressed(button: ui.button, method: str, value: str | None = None) -> None:
    """Let a press reach the drawing at once, in the browser, and the page
    after: a shape drawn straight after choosing a tool is drawn with it."""
    button.on("click", js_handler=f"() => {_in_browser(method, value)}")


class Editor:
    """The tools around the drawing, and saving it."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.tool = "select"
        self.colour = COLOURS[0][0]
        self.tools: dict[str, ui.button] = {}
        self.swatches: dict[str, ui.button] = {}
        self.title: ui.label | None = None
        self.save_button: ui.button | None = None

    def choose(self, tool: str) -> None:
        """Show ``tool`` as the one drawn with: the browser already uses it."""
        self.tool = tool
        self._sync()

    def paint(self, colour: str) -> None:
        """Show ``colour`` as the one drawn in: the browser already uses it."""
        self.colour = colour
        self._sync()

    def _sync(self) -> None:
        for key, button in self.tools.items():
            button.props(f'aria-pressed="{str(key == self.tool).lower()}"')
        for key, swatch in self.swatches.items():
            swatch.props(f'aria-pressed="{str(key == self.colour).lower()}"')

    async def save(self) -> None:
        """Keep the picture as drawn, beside the original."""
        assert self.save_button is not None
        self.save_button.props("loading")
        try:
            answer: Any = await ui.run_javascript(
                "return await sentinelEditor.save()", timeout=180
            )
        except TimeoutError:
            answer = {"name": "", "error": t("Saving took too long.")}
        finally:
            self.save_button.props(remove="loading")
        answer = answer if isinstance(answer, dict) else {}
        kept = str(answer.get("name") or "")
        if kept:
            self.name = kept
            if self.title is not None:
                self.title.set_text(kept)
            ui.notify(t("Saved {name}", name=kept), type="positive")
            return
        ui.notify(
            t(
                "The picture was not saved: {problem}",
                problem=str(answer.get("error") or t("no reason was given")),
            ),
            type="negative",
            multi_line=True,
            close_button=t("Close"),
            timeout=0,
        )

    def _tool_button(self, key: str, icon: str, label: str) -> None:
        button = ui.button(icon=icon, on_click=lambda: self.choose(key))
        named(button.props("flat round dense"), t(label)).tooltip(t(label))
        _pressed(button, "tool", key)
        self.tools[key] = button

    def build(self) -> None:
        """The tools, the picture and the buttons."""
        self.title = ui.label(self.name).classes("text-sm s-muted s-wrap -mt-3")
        ui.label(
            t(
                "Choose a tool, then draw on the picture. Choose and move picks "
                "a shape to move, resize or recolour; the Delete key removes it "
                "and Ctrl+Z undoes. Saving keeps a new picture with -edited in "
                "its name, and the original stays as it was."
            )
        ).classes("text-sm s-muted s-wrap")
        with ui.row().classes("w-full items-center gap-x-4 gap-y-2 s-editor-tools"):
            with named_group(t("Drawing tools"), "gap-1"):
                for key, icon, label in TOOLS:
                    self._tool_button(key, icon, label)
            with named_group(t("Icons"), "gap-1"):
                for key, icon, label in ICONS:
                    self._tool_button(key, icon, label)
            with named_group(t("Colour"), "gap-2"):
                for colour, label in COLOURS:
                    swatch = ui.button(on_click=lambda c=colour: self.paint(c))
                    swatch.props("round unelevated").classes("s-swatch")
                    swatch.style(f"background: {colour} !important")
                    named(swatch, t(label)).tooltip(t(label))
                    _pressed(swatch, "colour", colour)
                    self.swatches[colour] = swatch
            width = ui.select(
                {key: t(label) for key, label in WIDTHS.items()},
                value="medium",
                label=t("Line width"),
                on_change=lambda event: ui.run_javascript(
                    _in_browser("width", str(event.value))
                ),
            )
            width.props("outlined dense options-dense").style("width: 140px")
            with named_group(t("Changes"), "gap-1"):
                for icon, label, method in (
                    ("undo", later("Undo"), "undo"),
                    ("redo", later("Redo"), "redo"),
                    ("delete", later("Delete the chosen shapes"), "remove"),
                ):
                    button = ui.button(icon=icon).props("flat round dense")
                    named(button, t(label)).tooltip(t(label))
                    button.on("click", js_handler=f"() => {_in_browser(method)}")
        ui.element("div").props(
            f'id="{STAGE_ID}" role="group" aria-label="{t("The picture to draw on")}"'
        )
        with ui.row().classes("w-full justify-end gap-2"):
            self.save_button = video_cutter.back_and_save(self.save)
        self._sync()


async def _cut(name: str) -> None:
    """Cut the video ``name``: the original it was made from, with the cuts
    made before when it is an edit."""
    folder = get_settings().captures_dir
    earlier = read_edit(folder, name)
    source = earlier.source if earlier else name
    facts = await asyncio.to_thread(video_facts, folder / source)
    if facts is None:
        ui.label(t("This video could not be read.")).classes("s-muted")
        return
    cuts = Cuts.from_json(earlier.shapes) if earlier else Cuts(end=facts.seconds)
    version = int((folder / source).stat().st_mtime)
    cutter = video_cutter.VideoCutter((name, source, version), facts, cuts)
    cutter.build()
    await ui.context.client.connected()
    cutter.tell_player()


async def _draw(name: str) -> None:
    """Draw on the picture ``name``."""
    Editor(name).build()
    await ui.context.client.connected()
    problem = await ui.run_javascript(
        f"return await sentinelEditor.open({json.dumps(name)}, {json.dumps(STAGE_ID)})",
        timeout=60,
    )
    if problem:
        ui.notify(t("The picture could not be opened."), type="negative")


@ui.page("/captures/edit/{name}")
async def page_capture_editor(name: str) -> None:
    """Draw on a picture, or cut a video, from the library."""
    header("Captures")
    kind = kind_of(get_settings().captures_dir, name)
    ui.add_css(_CSS + video_cutter.CSS)
    ui.add_body_html(video_cutter.SCRIPT if kind == VIDEO else SCRIPTS)
    with page_body("max-w-7xl"):
        page_title(t("Cut the video") if kind == VIDEO else t("Edit the picture"))
        if kind == IMAGE:
            await _draw(name)
        elif kind == VIDEO:
            await _cut(name)
        else:
            ui.label(t("This capture is no longer in the folder.")).classes("s-muted")
            ui.link(t("Back to the library"), "/captures")
