"""What an app keeps on its device: databases to query, preferences, files."""

import shutil
import tempfile
from pathlib import Path
from typing import Any

from nicegui import run, ui

from sentinel import app_data, devices
from sentinel.app_data import DATABASE, PREFERENCES, Entry, Listing, Reach, Result
from sentinel.devices import Device
from sentinel.ui.components.live import back_to_devices
from sentinel.ui.layout import header, named, page_body, page_title
from sentinel.i18n import later, t, t_n

EVERY_S = 5.0  # how often the page looks again when it is told to keep looking
# The folders that hold the copies of an app's files, one for each open page.
# A page throws its own away when its tab is closed; what is left when the
# web app stops is thrown away then, since the files of an app are nobody
# else's to find in the folder for temporary files.
_WORK: set[Path] = set()


def forget_copies() -> None:
    """Throw away every copy of an app's files that is still kept."""
    while _WORK:
        shutil.rmtree(_WORK.pop(), ignore_errors=True)


CELL_LIMIT = 300  # how many characters of one value a row shows
GROUPS = (
    (DATABASE, later("Databases"), "storage"),
    (PREFERENCES, later("Preferences"), "tune"),
    ("", later("Other files"), "description"),
)


def matching(entries: list[Entry], words: str) -> list[Entry]:
    """The files that have every one of the words in their path."""
    wanted = words.lower().split()
    return [e for e in entries if all(word in e.path.lower() for word in wanted)]


def grouped(entries: list[Entry]) -> list[tuple[str, str, list[Entry]]]:
    """The files under their headings: databases, preferences, the rest."""
    headed = {DATABASE, PREFERENCES}
    found = []
    for kind, title, icon in GROUPS:
        own = [e for e in entries if (e.kind == kind if kind else e.kind not in headed)]
        if own:
            found.append((title, icon, own))
    return found


def as_rows(result: Result) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """An answer as the columns and rows a table on the page takes."""
    columns = [
        {"name": f"c{n}", "label": name, "field": f"c{n}", "align": "left"}
        for n, name in enumerate(result.columns)
    ]
    rows = []
    for number, row in enumerate(result.rows):
        shown: dict[str, Any] = {"_row": number}
        for n, value in enumerate(row):
            text = app_data.cell_text(value)
            shown[f"c{n}"] = (
                text if len(text) <= CELL_LIMIT else text[:CELL_LIMIT] + "…"
            )
        rows.append(shown)
    return columns, rows


def answer_note(result: Result) -> str:
    """One line about an answer: how many rows, and how long it took."""
    count = len(result.rows)
    rows = t_n(count, "{count} row", "{count} rows")
    if result.more:
        rows = t("The first {count} rows; there are more", count=count)
    return f"{rows} · {result.ms} ms"


def files_note(how: str, count: int, cut: bool) -> str:
    """One line about the files of an app: how they are read, and how many."""
    if cut:
        files = t_n(
            count,
            "{count} file, and more that are not listed.",
            "{count} files, and more that are not listed.",
        )
    else:
        files = t_n(count, "{count} file.", "{count} files.")
    return f"{t(how)} {files}"


def table_note(table: app_data.Table) -> str:
    """What a table or a view of a database is, for the tip of its button."""
    columns = ", ".join(table.columns) or t("no columns")
    if table.kind == "view":
        return t_n(
            table.rows,
            "View with {count} row: {columns}",
            "View with {count} rows: {columns}",
            columns=columns,
        )
    return t_n(
        table.rows,
        "Table with {count} row: {columns}",
        "Table with {count} rows: {columns}",
        columns=columns,
    )


class AppDataPage:  # pylint: disable=too-many-instance-attributes
    """The data of one app on one device, on a page."""

    def __init__(self, device: str, app: str) -> None:
        self.tools = devices.find_tools()
        self.chosen = device
        self.app = app
        self.running: list[Device] = []
        self.way: Reach | None = None
        self.found = Listing()
        self.note = t("Looking for the devices that are running…")
        self.words = ""
        self.entry: Entry | None = None
        self.local: Path | None = None
        self.kind = ""
        self.problem = ""
        self.tables: list[app_data.Table] = []
        self.sql = ""
        self.result: Result | None = None
        self.work = Path(tempfile.mkdtemp(prefix="sentinel-app-data-"))
        _WORK.add(self.work)
        self.pickers: dict[str, Any] = {}

    @property
    def device(self) -> Device | None:
        """The device whose app is shown."""
        return devices.find(self.running, self.chosen) if self.chosen else None

    # Finding the app and its files ------------------------------------------

    async def open(self) -> None:
        """Find the devices that are running and show the chosen one's app."""
        found = await run.io_bound(devices.list_devices, self.tools)
        self.running = [d for part in found.values() for d in part.devices if d.running]
        if not self.chosen and len(self.running) == 1:
            self.chosen = self.running[0].id
        picker = self.pickers.get("device")
        if picker is not None:
            picker.set_options({d.id: f"{d.name} · {d.system}" for d in self.running})
            picker.set_value(self.chosen if self.device else None)
        await self.load_apps()

    async def load_apps(self) -> None:
        """Offer the apps of the chosen device, and show the chosen one's files."""
        device = self.device
        apps = (
            await run.io_bound(app_data.installed, device, self.tools) if device else []
        )
        picker = self.pickers.get("app")
        if picker is not None:
            picker.set_options(sorted({*apps, self.app} - {""}))
            picker.set_value(self.app or None)
        await self.load()

    async def load(self) -> None:
        """List the files of the chosen app, and open its first database."""
        device = self.device
        self.way, self.found, self.entry, self.local = None, Listing(), None, None
        if device is None:
            self.note = (
                t("Choose a device that is running.")
                if self.running
                else t("No device is running. Start one on the Devices page.")
            )
        elif not self.app:
            self.note = t("Choose an app, or type the id of one.")
        else:
            self.way, self.note = await run.io_bound(
                app_data.reach, device, self.tools, self.app
            )
        if self.way is not None:
            self.found = await run.io_bound(app_data.listing, self.way, self.tools)
            count = len(self.found.entries)
            self.note = self.found.problem or files_note(
                self.way.how, count, self.found.cut
            )
        self.files.refresh()
        first = [e for e in self.found.entries if e.kind == DATABASE][:1]
        if first:
            await self.show(first[0])
        else:
            self.viewer.refresh()

    async def show(self, entry: Entry) -> None:
        """Copy a file from the device and show what is in it."""
        if self.way is None:
            return
        self.entry, self.result, self.tables = entry, None, []
        self.local, self.problem = await run.io_bound(
            app_data.fetch, self.way, self.tools, entry, self.work, self.found
        )
        self.kind = app_data.kind_of(self.local) if self.local else ""
        if self.local and self.kind == DATABASE:
            self.tables, self.problem = await run.io_bound(app_data.tables, self.local)
            self.sql = self.tables[0].select() if self.tables else ""
            if self.sql:
                self.result = await run.io_bound(app_data.query, self.local, self.sql)
        self.files.refresh()
        self.viewer.refresh()

    async def again(self) -> None:
        """Copy the open file again and ask the same of it: what is there now.

        A database's query box is left as it is, with whatever is being typed
        in it: only the answer is drawn again.
        """
        entry = self.entry
        if entry is None or self.way is None:
            if self.app and self.way is None:
                await self.load()
            return
        was = self.kind
        self.local, self.problem = await run.io_bound(
            app_data.fetch, self.way, self.tools, entry, self.work, self.found
        )
        self.kind = app_data.kind_of(self.local) if self.local else ""
        if self.local is None or self.kind != DATABASE or was != DATABASE:
            self.viewer.refresh()
            return
        self.tables, self.problem = await run.io_bound(app_data.tables, self.local)
        await self.ask()

    async def ask(self) -> None:
        """Run the query that is written."""
        if self.local is None:
            return
        self.result = await run.io_bound(app_data.query, self.local, self.sql)
        self.answer.refresh()

    def of_table(self, name: str) -> None:
        """Write the query that shows a table, and run it."""
        table = next((one for one in self.tables if one.name == name), None)
        box = self.pickers.get("query")
        if table is not None and box is not None:
            box.set_value(table.select())
            ui.timer(0.01, self.ask, once=True)

    def download(self) -> None:
        """Hand the copy of the open file to the person."""
        if self.local is None or self.entry is None:
            return
        ui.download.content(self.local.read_bytes(), self.entry.name)

    def save_rows(self) -> None:
        """Hand the rows of the answer to the person, as CSV."""
        if self.result is None or not self.result.columns or self.entry is None:
            ui.notify(t("There are no rows to save"), type="warning")
            return
        name = f"{Path(self.entry.name).stem}.csv"
        ui.download.content(app_data.to_csv(self.result), name, "text/csv")

    def close(self) -> None:
        """Throw the copies away."""
        shutil.rmtree(self.work, ignore_errors=True)
        _WORK.discard(self.work)

    # The page -----------------------------------------------------------------

    @ui.refreshable
    def files(self) -> None:
        """The files of the app, under their headings."""
        ui.label(self.note).classes("text-sm s-muted s-wrap")
        entries = matching(self.found.entries, self.words)
        if self.found.entries and not entries:
            ui.label(t("No file has these words in its path.")).classes(
                "text-sm s-muted"
            )
        for title, icon, own in grouped(entries):
            folded = ui.expansion(
                f"{t(title)} ({len(own)})", icon=icon, value=len(own) <= 40
            ).classes("w-full")
            with folded:
                for entry in own:
                    self._file(entry)

    def _file(self, entry: Entry) -> None:
        chosen = self.entry is not None and entry.path == self.entry.path
        row = ui.row().classes(
            "w-full items-center gap-2 no-wrap px-2 py-1 cursor-pointer rounded "
            + ("bg-primary text-white" if chosen else "viz-row")
        )
        row.on("click", lambda: self.show(entry))
        row.props('role="button" tabindex="0"')
        named(row, t("Open {path}", path=entry.path))
        row.on("keydown.enter", lambda: self.show(entry))
        with row:
            with ui.column().classes("gap-0 grow min-w-0"):
                ui.label(entry.name).classes("text-sm s-wrap")
                if entry.folder:
                    faint = "opacity-80" if chosen else "s-muted"
                    ui.label(entry.folder).classes(f"text-xs {faint} s-wrap")
            ui.label(app_data.size_text(entry.size)).classes(
                "text-xs whitespace-nowrap"
            )

    @ui.refreshable
    def viewer(self) -> None:
        """The file that is open."""
        entry = self.entry
        if entry is None:
            ui.label(
                t("Choose a file to see what is in it.")
                if self.found.entries
                else t("Nothing to show yet.")
            ).classes("text-sm s-muted")
            return
        with ui.row().classes("w-full items-center justify-between no-wrap gap-3"):
            with ui.column().classes("gap-0 min-w-0"):
                ui.label(entry.path).classes("text-base font-semibold s-wrap")
                ui.label(
                    t(
                        "{size_text} · written {when} · a copy: nothing on the device "
                        "is changed from here",
                        size_text=app_data.size_text(entry.size),
                        when=entry.when,
                    )
                ).classes("text-xs s-muted s-wrap")
            if self.local is not None:
                ui.button(t("Download"), icon="download", on_click=self.download).props(
                    "flat no-caps dense"
                )
        if self.local is None:
            ui.label(self.problem).classes("text-sm text-negative s-wrap")
        elif self.kind == DATABASE:
            self._database()
        elif self.kind == PREFERENCES:
            self._preferences(self.local)
        elif self.kind == app_data.TEXT:
            text, more = app_data.preview(self.local)
            ui.label(text).classes("s-mono text-xs s-code w-full").style(
                "white-space: pre-wrap; word-break: break-all; "
                "max-height: 60vh; overflow: auto"
            )
            if more:
                ui.label(
                    t("Only the beginning is shown. Download it for the rest.")
                ).classes("text-xs s-muted")
        else:
            ui.label(
                t(
                    "This file is not text, so it is not shown. Download it to open "
                    "it with a program that reads it."
                )
            ).classes("text-sm s-muted")

    def _preferences(self, local: Path) -> None:
        found, problem = app_data.preferences(local)
        if problem:
            ui.label(problem).classes("text-sm text-negative")
            return
        columns = [
            {"name": "name", "label": t("Name"), "field": "name", "align": "left"},
            {"name": "kind", "label": t("Is a"), "field": "kind", "align": "left"},
            {"name": "value", "label": t("Value"), "field": "value", "align": "left"},
        ]
        rows = [
            {"name": one.name, "kind": one.kind, "value": one.value[:CELL_LIMIT]}
            for one in found
        ]
        table = ui.table(columns=columns, rows=rows, row_key="name")
        table.props(
            'flat dense wrap-cells :rows-per-page-options="[0]" hide-pagination'
        ).classes("w-full s-mono text-xs")
        table.props["no-data-label"] = t("It holds nothing")

    def _database(self) -> None:
        if self.problem:
            ui.label(self.problem).classes("text-sm text-negative s-wrap")
            return
        with ui.row().classes("w-full items-center gap-2"):
            for table in self.tables:
                chip = ui.button(
                    f"{table.name} · {table.rows}",
                    on_click=lambda name=table.name: self.of_table(name),
                ).props("outline dense no-caps size=sm")
                chip.tooltip(table_note(table))
        box = ui.textarea(
            t("A query, in SQL"),
            value=self.sql,
            on_change=lambda event: setattr(self, "sql", event.value or ""),
        ).props('outlined dense autogrow input-class="s-mono text-sm"')
        box.classes("w-full")
        self.pickers["query"] = box
        box.on("keydown.ctrl.enter", self.ask)
        box.on("keydown.meta.enter", self.ask)
        with ui.row().classes("w-full items-center gap-2"):
            ui.button(t("Run"), icon="play_arrow", on_click=self.ask).props(
                "unelevated no-caps color=primary"
            ).tooltip(t("Ctrl+Enter, or ⌘ Enter, runs it too"))
            ui.button(t("Save rows"), icon="download", on_click=self.save_rows).props(
                "flat no-caps"
            ).tooltip(t("The rows of the answer, as CSV"))
        self.answer()

    @ui.refreshable
    def answer(self) -> None:
        """What the last query gave."""
        result = self.result
        if result is None:
            return
        if result.problem:
            ui.label(result.problem).classes("text-sm text-negative s-wrap")
            return
        ui.label(answer_note(result)).classes("text-xs s-muted")
        if not result.columns:
            return
        columns, rows = as_rows(result)
        table = ui.table(columns=columns, rows=rows, row_key="_row")
        table.props(
            'flat dense virtual-scroll :rows-per-page-options="[0]" hide-pagination'
        )
        table.props["no-data-label"] = t("No rows")
        table.classes("w-full s-mono text-xs").style("max-height: 55vh")

    def _pickers(self) -> None:
        with ui.row().classes("w-full items-center gap-3"):

            def device(event: Any) -> None:
                self.chosen = event.value or ""
                ui.timer(0.01, self.load_apps, once=True)

            def app(event: Any) -> None:
                if (event.value or "") != self.app:
                    self.app = event.value or ""
                    ui.timer(0.01, self.load, once=True)

            self.pickers["device"] = ui.select({}, label=t("Device"), on_change=device)
            self.pickers["device"].props("outlined dense options-dense").style(
                "width: 260px"
            )
            self.pickers["app"] = ui.select(
                [],
                label=t("App"),
                with_input=True,
                new_value_mode="add-unique",
                on_change=app,
            ).props("outlined dense options-dense")
            self.pickers["app"].style("width: 340px").tooltip(
                t(
                    "The apps installed on the device. Type the id of any other: "
                    "its package on Android, its bundle id on iOS."
                )
            )
            words = ui.input(
                t("Files with"),
                on_change=lambda event: (
                    setattr(self, "words", event.value or ""),
                    self.files.refresh(),
                ),
            )
            words.props("outlined dense clearable debounce=300").classes("grow")

    def build(self) -> None:
        """Lay out the page."""
        with page_body("max-w-7xl"):
            back_to_devices()
            with ui.row().classes("w-full items-center justify-between"):
                page_title(t("App data"))
                with ui.row().classes("items-center gap-3"):
                    keep = ui.switch(t("Keep looking")).tooltip(
                        t(
                            "Copy the open file again every {every_s:g} seconds and "
                            "run the same query: what the app keeps, as it changes",
                            every_s=EVERY_S,
                        )
                    )
                    ui.button(
                        t("Look again"), icon="refresh", on_click=self.again
                    ).props("flat no-caps")
            self._pickers()
            with ui.row().classes("w-full items-start gap-4 no-wrap"):
                with (
                    ui.card()
                    .classes("p-3 gap-1")
                    .style("width: 340px; flex: none; max-height: 78vh; overflow: auto")
                ):
                    self.files()
                with ui.card().classes("p-4 gap-3 grow min-w-0"):
                    self.viewer()
        looking = ui.timer(EVERY_S, self.again, active=False)
        keep.on_value_change(
            lambda event: setattr(looking, "active", bool(event.value))
        )
        ui.context.client.on_disconnect(self.close)
        ui.timer(0.1, self.open, once=True)


@ui.page("/app-data")
def page_app_data(device: str = "", app: str = "") -> None:
    """What an app keeps on a device that is running."""
    header("Devices")
    AppDataPage(device, app).build()
