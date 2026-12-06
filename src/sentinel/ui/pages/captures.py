"""Captures: screenshots and screen recordings, taken here and kept in a library.

The panel at the top takes a new one (``capture_taker``). Below it, every
capture in the folder Settings › Screen captures names, the newest first: a
picture of each, to open, download or delete.
"""

from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

from nicegui import ui

from sentinel.captures import IMAGE, VIDEO, Capture, delete_capture, list_captures
from sentinel.devices import size_text
from sentinel.i18n import later, t, t_n
from sentinel.ui.components.board_filters import chip_row, chips_to_show
from sentinel.ui.components.capture_taker import CaptureTaker
from sentinel.ui.components.confirm import confirm
from sentinel.ui.layout import header, named, page_body, page_title, pressable
from sentinel.ui.services import get_settings

KINDS_SHOWN: dict[str, str] = {IMAGE: later("Pictures"), VIDEO: later("Videos")}
_CSS = """
.s-captures { display: grid; gap: 12px;
    grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); }
.s-capture-thumb { position: relative; aspect-ratio: 16 / 10; overflow: hidden;
    border-radius: 8px; background: var(--s-tint); cursor: pointer; }
.s-capture-thumb img { width: 100%; height: 100%; object-fit: contain; display: block; }
.s-capture-play { position: absolute; inset: 0; margin: auto; width: 48px; height: 48px;
    color: #fff; filter: drop-shadow(0 1px 3px rgb(0 0 0 / 0.6)); }
"""


def file_address(name: str, download: bool = False) -> str:
    """Where the web app serves a capture."""
    address = f"/captures/file/{quote(name)}"
    return f"{address}?download=true" if download else address


def thumb_address(capture: Capture) -> str:
    """The small picture shown for a capture in the library. The time it was
    written is part of it, so a picture saved again is not shown as it was."""
    if capture.kind == IMAGE:
        return f"{file_address(capture.name)}?v={int(capture.taken)}"
    return f"/captures/thumb/{quote(capture.name)}?v={int(capture.taken)}"


def matching(captures: list[Capture], kinds: list[str], text: str) -> list[Capture]:
    """The captures of the chosen kinds whose names hold ``text``."""
    words = text.strip().lower()
    return [
        capture
        for capture in captures
        if (not kinds or capture.kind in kinds) and words in capture.name.lower()
    ]


class Library:
    """Every capture in the folder, to open, download or delete."""

    def __init__(self) -> None:
        self.kinds: list[str] = []
        self.text = ""
        self.seen: tuple[tuple[str, float], ...] = ()

    def _signature(self) -> tuple[tuple[str, float], ...]:
        folder = get_settings().captures_dir
        return tuple((capture.name, capture.taken) for capture in list_captures(folder))

    def refresh_if_changed(self) -> None:
        """Show the folder again when a file came or went."""
        if self._signature() != self.seen:
            self.show.refresh()

    async def delete(self, capture: Capture, dialog: ui.dialog | None = None) -> None:
        """Delete a capture, after asking."""
        sure = await confirm(
            t("Delete {name}?", name=capture.name),
            t("The file is deleted from the folder. This cannot be undone."),
        )
        if not sure:
            return
        if dialog is not None:
            dialog.close()
        if delete_capture(get_settings().captures_dir, capture.name):
            ui.notify(t("Deleted {name}", name=capture.name), type="positive")
        self.show.refresh()

    def open(self, capture: Capture) -> None:
        """Show a capture large, with what can be done to it."""
        with ui.dialog() as dialog, ui.card().classes("w-full max-w-5xl gap-3"):
            named(dialog, capture.name)
            ui.label(capture.name).classes("font-semibold s-wrap").props(
                'role="heading" aria-level="2"'
            )
            if capture.kind == IMAGE:
                picture = ui.image(thumb_address(capture)).classes("w-full")
                picture.props(f'alt="{capture.name}" fit=contain').style(
                    "max-height: 70vh"
                )
            else:
                ui.video(file_address(capture.name)).classes("w-full").style(
                    "max-height: 70vh"
                )
            ui.label(_facts(capture)).classes("text-sm s-muted")
            with ui.row().classes("w-full justify-end gap-2"):
                ui.button(
                    t("Edit") if capture.kind == IMAGE else t("Cut"),
                    icon="edit" if capture.kind == IMAGE else "content_cut",
                    on_click=lambda: ui.navigate.to(
                        f"/captures/edit/{quote(capture.name)}"
                    ),
                ).props("flat no-caps")
                ui.button(
                    t("Download"),
                    icon="download",
                    on_click=lambda: ui.download.from_url(
                        file_address(capture.name, True)
                    ),
                ).props("flat no-caps")
                ui.button(
                    t("Delete"),
                    icon="delete",
                    on_click=lambda: self.delete(capture, dialog),
                ).props("flat no-caps color=negative")
                ui.button(t("Close"), on_click=dialog.close).props("unelevated no-caps")
        dialog.on("hide", dialog.delete)
        dialog.open()

    def _tile(self, capture: Capture) -> None:
        with ui.column().classes("gap-1 min-w-0"):
            with ui.element("div").classes("s-capture-thumb") as thumb:
                ui.element("img").props(
                    f'src="{thumb_address(capture)}" alt="" loading="lazy"'
                )
                if capture.kind == VIDEO:
                    ui.icon("play_circle", size="48px").classes("s-capture-play")
            pressable(
                thumb, t("Open {name}", name=capture.name), lambda: self.open(capture)
            )
            ui.label(capture.name).classes("text-xs s-wrap")
            ui.label(_facts(capture)).classes("text-xs s-muted")

    @ui.refreshable_method
    def show(self) -> None:
        """The chips, the search and the captures that match them."""
        folder = get_settings().captures_dir
        every = list_captures(folder)
        self.seen = tuple((capture.name, capture.taken) for capture in every)
        counts = Counter(capture.kind for capture in every)
        labels = {key: t(label) for key, label in KINDS_SHOWN.items()}
        with ui.row().classes("w-full items-center gap-4"):
            search = ui.input(placeholder=t("Search by name"), value=self.text)
            search.props("outlined dense clearable debounce=250").style("width: 300px")
            named(search, t("Search captures")).on_value_change(self._typed)
            with search.add_slot("prepend"):
                ui.icon("search", size="18px")
            chip_row(
                t("Show"),
                chips_to_show(labels, counts, self.kinds),
                self.kinds,
                self.show.refresh,
            )
        shown = matching(every, self.kinds, self.text)
        if not every:
            ui.label(
                t("No captures yet. Take a screenshot or a recording above.")
            ).classes("s-muted")
            return
        ui.label(t_n(len(shown), "{count} capture", "{count} captures")).classes(
            "text-sm s-muted"
        ).props('aria-live="polite"')
        with ui.element("div").classes("s-captures w-full"):
            for capture in shown:
                self._tile(capture)

    def _typed(self, event: object) -> None:
        self.text = str(getattr(event, "value", "") or "")
        self.show.refresh()


def _facts(capture: Capture) -> str:
    taken = datetime.fromtimestamp(capture.taken).strftime("%Y-%m-%d %H:%M:%S")
    return f"{size_text(capture.size)} · {taken}"


@ui.page("/captures")
def page_captures() -> None:
    """Take screenshots and recordings, and see the ones kept."""
    header("Captures")
    ui.add_css(_CSS)
    ui.add_body_html('<script src="/assets/capture.js"></script>')
    settings = get_settings()
    library = Library()

    def saved(_name: str) -> None:
        library.show.refresh()

    with page_body():
        page_title(t("Captures"))
        ui.label(
            t(
                "Screenshots and screen recordings of the screen, a web page, an "
                "Android device or an iOS simulator. They are kept in {folder}; "
                "Settings › Screen captures changes the folder and the formats.",
                folder=_shown_folder(settings.captures_dir, settings.root),
            )
        ).classes("text-sm s-muted -mt-2 s-wrap")
        CaptureTaker(settings, saved).build()
        ui.label(t("Library")).classes("text-lg font-semibold mt-2").props(
            'role="heading" aria-level="2"'
        )
        library.show()
    ui.timer(3.0, library.refresh_if_changed)


def _shown_folder(folder: Path, root: Path) -> str:
    """The folder as the project names it, when it lies inside the project."""
    return str(folder.relative_to(root)) if folder.is_relative_to(root) else str(folder)
