"""The Inspector: press an element on a device's screen and get its locators."""

import asyncio
import base64
import threading
from typing import Any

from nicegui import run, ui

from sentinel import devices
from sentinel.cards import CardLoad
from sentinel.devices import Device
from sentinel.inspector import (
    KEYS,
    TAP,
    TEXT,
    TYPE,
    USES,
    Inspector,
    Mark,
    Picked,
    View,
    locator_yaml,
    step_for,
)
from sentinel.models import AppConfig, Card
from sentinel.platforms import Platform
from sentinel.ui.components.live import back_to_devices, offer_running
from sentinel.ui.layout import PRIMARY, header, page_body
from sentinel.ui.services import get_cards, get_settings

NEW_CARD = ""  # what the list of cards calls "a new card"
LISTED = 400  # how many elements the list of the screen shows at most
PICK, TOUCH = "pick", "touch"
MODES = {PICK: "Pick an element", TOUCH: "Tap the screen"}
_SWIPES = (
    ("up", "keyboard_arrow_up", "Swipe up: shows what is further down"),
    ("down", "keyboard_arrow_down", "Swipe down: shows what is further up"),
    ("left", "keyboard_arrow_left", "Swipe left"),
    ("right", "keyboard_arrow_right", "Swipe right"),
)
_KEY_ICONS = {"back": "arrow_back", "home": "home", "enter": "keyboard_return"}
_CSS = f"""
.s-mark {{ fill: transparent; stroke: transparent; cursor: pointer; }}
.s-mark:hover {{
    fill: {PRIMARY}2e; stroke: {PRIMARY}; stroke-width: 2px;
    vector-effect: non-scaling-stroke;
}}
.s-picked {{
    fill: #f59e0b33; stroke: #f59e0b; stroke-width: 3px;
    vector-effect: non-scaling-stroke;
}}
.s-screen {{
    border: 1px solid var(--s-border); border-radius: 12px; overflow: hidden;
}}
"""

_LEFT = "flex: 0 0 360px; max-width: 100%; min-width: 0"
_LISTED_ROW = "w-full items-center gap-2 no-wrap py-1 viz-row cursor-pointer"
_PICTURE = "height: calc(100vh - 330px); min-height: 420px; max-width: 100%"

# Every Inspector that holds a device, so that stopping Sentinel lets them go.
_OPEN: set[Inspector] = set()


def close_all() -> None:
    """Let every device go that an Inspector page still holds."""
    for held in list(_OPEN):
        _OPEN.discard(held)
        held.close()


def _rect(box: tuple[int, int, int, int], more: str) -> str:
    left, top, right, bottom = box
    size = f'x="{left}" y="{top}" width="{right - left}" height="{bottom - top}"'
    return f"<rect {size} {more}/>"


def overlay(marks: list[Mark], picked: Picked | None, mode: str) -> str:
    """What is drawn over the picture: every element to press, and the one
    that was picked. Only numbers go into it."""
    parts = []
    if mode == PICK:
        parts = [
            _rect(mark.box, f'id="m{mark.number}" class="s-mark" pointer-events="all"')
            for mark in marks
        ]
    if picked is not None:
        parts.append(_rect(picked.box, 'class="s-picked" pointer-events="none"'))
    return "".join(parts)


def pressed_number(element_id: str) -> int | None:
    """The element a press on the picture means, from the id of its mark."""
    if element_id.startswith("m") and element_id[1:].isdigit():
        return int(element_id[1:])
    return None


def in_reading_order(marks: list[Mark], words: str = "") -> list[Mark]:
    """The elements from the top of the screen down, those with every word."""
    wanted = words.lower().split()
    kept = [
        mark
        for mark in marks
        if all(word in f"{mark.kind} {mark.name}".lower() for word in wanted)
    ]
    return sorted(kept, key=lambda mark: (mark.box[1], mark.box[0], mark.number))


def card_choices(loads: list[CardLoad], platform: Platform) -> dict[str, str]:
    """The cards a step can be added to: a new one, and those of the platform."""
    found = {NEW_CARD: "A new card"}
    for load in loads:
        card = load.card
        if card is not None and card.platform is platform:
            found[card.id] = card.name
    return found


def new_card(name: str, platform: Platform, app: str) -> Card:
    """A card for the app that is on the screen, with no steps yet."""
    return Card(name=name.strip(), platform=platform, app=AppConfig(id=app))


class InspectorPage:  # pylint: disable=too-many-instance-attributes
    """One device on a page: its screen, and the element that was pressed."""

    def __init__(self, chosen: str) -> None:
        self.tools = devices.find_tools()
        self.chosen = chosen
        self.running: list[Device] = []
        self.held: Inspector | None = None
        self.view: View | None = None
        self.picked: Picked | None = None
        self.mode = PICK
        self.words = ""
        self.last_card = NEW_CARD
        self.added: tuple[str, str] | None = None  # the card a step went into
        self.busy = asyncio.Lock()
        self.picker: Any = None
        self.note: ui.label | None = None
        self.spinner: Any = None
        self.screen: ui.interactive_image | None = None

    @property
    def device(self) -> Device | None:
        """The device that is looked at."""
        return devices.find(self.running, self.chosen) if self.chosen else None

    def _say(self, text: str, working: bool = False) -> None:
        if self.note is not None:
            self.note.set_text(text)
        if self.spinner is not None:
            self.spinner.set_visibility(working)

    # ── the device ────────────────────────────────────────────────────────

    async def open(self) -> None:
        """Find the devices that are running, and reach the chosen one."""
        self.running, self.chosen = await offer_running(
            self.tools, self.picker, self.chosen
        )
        if self.device is None:
            self._say(
                "Choose a device that is running."
                if self.running
                else "No device is running. Start one on the Devices page."
            )

    async def reach(self, again: bool = True) -> None:
        """Let go of the device that is held, and reach the chosen one."""
        device = self.device
        async with self.busy:
            self.close()
            self.view, self.picked, self.added = None, None, None
            self._draw()
            if device is None:
                return
            first = " The first time on an iOS simulator takes a few minutes."
            self._say(
                f"Reaching {device.name}…"
                + (first if device.platform is Platform.IOS else ""),
                working=True,
            )
            held, problem = await run.io_bound(
                Inspector.open, get_settings(), device.platform, device.id
            )
            if held is None:
                self._say(problem)
                return
            self.held = held
            _OPEN.add(held)
        await self.look(again)

    async def look(self, again: bool = True) -> None:
        """Read the screen again and show it.

        A card that ran on the device took it over, and the device answers
        the Inspector no more: it is reached anew then, once.
        """
        if self.held is None:
            if self.device is not None and again:
                await self.reach(again=False)
            return
        async with self.busy:
            self._say("Reading the screen…", working=True)
            self.view = await run.io_bound(self.held.look)
            self.picked = None
            self._draw()
            lost = bool(self.view.problem)
            if lost:
                self._say(self.view.problem)
            else:
                count = len(self.view.marks)
                app = f" · {self.view.app}" if self.view.app else ""
                name = self.device.name if self.device else self.held.device
                self._say(f"{name}{app} · {count} elements on the screen")
        if lost and again:
            await self.reach(again=False)

    def close(self) -> None:
        """Let the device go; Appium is stopped if it was started for this."""
        held, self.held = self.held, None
        if held is not None:
            _OPEN.discard(held)
            # Ending a session takes a moment: the page does not wait for it.
            # Sentinel does when it is stopped, so no Appium is left running.
            threading.Thread(target=held.close).start()

    # ── the picture ───────────────────────────────────────────────────────

    def _draw(self) -> None:
        if self.screen is not None:
            view = self.view
            shown = view is not None and bool(view.picture)
            if view is not None and shown:
                encoded = base64.b64encode(view.picture).decode("ascii")
                self.screen.set_source(f"data:image/png;base64,{encoded}")
            self.screen.set_visibility(shown)
        self._mark()
        self.details.refresh()
        self.listing.refresh()

    def _mark(self) -> None:
        if self.screen is not None:
            marks = self.view.marks if self.view else []
            self.screen.set_content(overlay(marks, self.picked, self.mode))

    async def _pick(
        self, number: int | None = None, at: tuple[float, float] = (0, 0)
    ) -> None:
        if self.held is None or self.busy.locked():
            return
        async with self.busy:
            if number is None:
                self.picked = await run.io_bound(self.held.pick_at, *at)
            else:
                self.picked = await run.io_bound(self.held.pick, number)
        self.added = None
        self._mark()
        self.details.refresh()

    async def on_mark(self, event: Any) -> None:
        """An element on the picture was pressed."""
        number = pressed_number(str(event.args.get("element_id", "")))
        if number is not None and self.mode == PICK:
            await self._pick(number)

    async def on_picture(self, event: Any) -> None:
        """The picture was pressed where no element is marked, or to tap."""
        if self.mode == TOUCH:
            await self._do(lambda held: held.tap(event.image_x, event.image_y))
        else:
            await self._pick(at=(event.image_x, event.image_y))

    async def _do(self, act: Any) -> None:
        """Touch the device, then read its screen again."""
        if self.held is None or self.busy.locked():
            return
        async with self.busy:
            self._say("Touching the device…", working=True)
            problem = await run.io_bound(act, self.held)
        if problem:
            ui.notify(problem, type="warning")
        await self.look()

    def set_mode(self, mode: str) -> None:
        """Press to pick an element, or press to tap the device."""
        self.mode = mode
        self._mark()

    # ── what was picked ───────────────────────────────────────────────────

    def _copy(self, text: str) -> None:
        ui.clipboard.write(text)
        ui.notify("Copied", type="positive", timeout=1200)

    def _locators(self, picked: Picked) -> None:
        ui.label("Locators, in the order a card tries them").classes("viz-head")
        if not picked.locators:
            ui.label(picked.problem or "No locator finds this element alone.").classes(
                "text-sm text-warning"
            )
            return
        with ui.column().classes("w-full gap-1 s-code"):
            for place, locator in enumerate(picked.locators):
                line = locator_yaml(locator)
                with ui.row().classes("w-full items-start gap-2 no-wrap"):
                    ui.label("first" if place == 0 else "then").classes(
                        "text-xs s-muted shrink-0"
                    ).style("width: 34px; margin-top: 2px")
                    ui.label(line).classes("s-mono grow s-wrap")
                    ui.button(
                        icon="content_copy",
                        on_click=lambda line=line: self._copy(f"locator: {line}"),
                    ).props("flat dense round size=sm").classes("s-muted").tooltip(
                        "Copy it as the option of a step"
                    )

    @ui.refreshable
    def details(self) -> None:
        """What the device says about the picked element, and its locators."""
        picked = self.picked
        if picked is None:
            if self.view is not None and not self.view.problem:
                ui.label(
                    "Press an element on the picture to see what the device "
                    "says about it, and the locators that find it."
                ).classes("text-sm s-muted")
            return
        with ui.row().classes("w-full items-center gap-2 no-wrap"):
            ui.label(picked.role or picked.kind).classes("s-pill")
            # A view with no words and no id has only its kind to go by.
            named = picked.name if picked.name != picked.kind else ""
            ui.label(named).classes("font-semibold grow s-wrap")
            if picked.parent is not None:
                above = picked.parent
                ui.button(
                    "What holds it",
                    icon="north_west",
                    on_click=lambda: self._pick(above),
                ).props("flat dense no-caps").tooltip(
                    "Pick the element this one sits in"
                )
        with ui.grid(columns="80px 1fr").classes("w-full gap-x-3 gap-y-1"):
            for name, value in picked.facts:
                ui.label(name).classes("text-xs s-muted")
                ui.label(value).classes("text-sm s-wrap")
        self._locators(picked)
        with ui.row().classes("w-full items-center gap-2"):
            add = ui.button("Add to a card", icon="playlist_add", on_click=self.add)
            add.props("unelevated no-caps").set_enabled(bool(picked.locators))
            if self.added is not None:
                card_id, name = self.added
                with ui.link(target=f"/card/{card_id}").classes("text-sm"):
                    ui.label(f"Added to {name}: open the card")
        with (
            ui.expansion("Everything the device says about it")
            .classes("w-full viz-row")
            .props("dense")
        ):
            with ui.grid(columns="140px 1fr").classes("w-full gap-x-3 gap-y-1 pt-1"):
                for name, value in picked.attributes.items():
                    ui.label(name).classes("text-xs s-muted s-wrap")
                    ui.label(value).classes("s-mono s-wrap")

    @ui.refreshable
    def listing(self) -> None:
        """Every element of the screen as a list, for one that is hard to press."""
        marks = self.view.marks if self.view else []
        if not marks:
            return
        with (
            ui.expansion(f"Every element on the screen ({len(marks)})")
            .classes("w-full s-screen")
            .props("dense")
        ):

            def typed(event: Any) -> None:
                self.words = event.value or ""
                rows.refresh()

            ui.input("Words", value=self.words, on_change=typed).props(
                "outlined dense clearable debounce=250"
            ).classes("w-full")

            @ui.refreshable
            def rows() -> None:
                found = in_reading_order(marks, self.words)
                for mark in found[:LISTED]:
                    with (
                        ui.row()
                        .classes(_LISTED_ROW)
                        .on("click", lambda mark=mark: self._pick(mark.number))
                    ):
                        ui.label(mark.kind).classes("text-xs s-muted shrink-0").style(
                            "width: 130px"
                        )
                        ui.label(mark.name).classes("text-sm s-wrap")
                if len(found) > LISTED:
                    ui.label(f"The first {LISTED} of {len(found)}.").classes(
                        "text-xs s-muted"
                    )

            rows()

    # ── into a card ───────────────────────────────────────────────────────

    def _save_step(
        self, picked: Picked, use: str, value: str, where: str, name: str
    ) -> tuple[tuple[str, str] | None, str]:
        """Put a step for the picked element into a card. Returns the card's
        id and name, or why it could not be done."""
        store, device = get_cards(), self.device
        if device is None:
            return None, "The device is gone."
        if where == NEW_CARD:
            if not name.strip():
                return None, "Give the new card a name."
            app = self.view.app if self.view else ""
            card = new_card(name, device.platform, app)
        else:
            loaded = store.get(where)
            if loaded.card is None:
                return None, loaded.error or "That card is gone."
            card = loaded.card
        try:
            card.steps.append(step_for(picked, use, value))
        except ValueError as error:
            return None, str(error)
        store.save(card)
        return (card.id, card.name), ""

    def add(self) -> None:
        """Ask what the step does and which card it goes into."""
        picked, device = self.picked, self.device
        if picked is None or device is None:
            return
        choices = card_choices(get_cards().list(), device.platform)
        last = self.last_card if self.last_card in choices else NEW_CARD
        reads = dict(picked.facts).get("Text", "")
        with (
            ui.dialog() as dialog,
            ui.card().classes("p-5 gap-3").style("width: 460px; max-width: 95vw"),
        ):
            ui.label("Add to a card").classes("text-lg font-semibold")
            ui.label(
                "The step finds the element by these locators, so it never "
                "uses Claude."
            ).classes("text-sm s-muted")
            use = ui.select(USES, value=TAP, label="What the step does")
            use.props("outlined dense options-dense").classes("w-full")
            value = ui.input("Text", value=reads).props("outlined dense")
            value.classes("w-full").bind_visibility_from(
                use, "value", backward=lambda chosen: chosen in (TYPE, TEXT)
            )
            if "password" in dict(picked.facts).get("Is", ""):
                ui.label(
                    "For a password, write {{password}} and give the card a "
                    "secret of that name: a text typed here is saved as it is."
                ).classes("text-xs text-warning")
            where = ui.select(choices, value=last, label="Card")
            where.props("outlined dense options-dense").classes("w-full")
            name = ui.input("Name of the new card").props("outlined dense")
            name.classes("w-full").bind_visibility_from(
                where, "value", backward=lambda chosen: chosen == NEW_CARD
            )

            def save() -> None:
                done, problem = self._save_step(
                    picked, use.value, value.value or "", where.value, name.value or ""
                )
                if done is None:
                    ui.notify(problem, type="warning")
                    return
                self.added, self.last_card = done, done[0]
                dialog.close()
                ui.notify(f"Added to {done[1]}", type="positive")
                self.details.refresh()

            with ui.row().classes("w-full justify-end gap-2"):
                ui.button("Cancel", on_click=dialog.close).props("flat no-caps")
                ui.button("Add", on_click=save).props("unelevated no-caps")
        dialog.open()

    # ── the page ──────────────────────────────────────────────────────────

    def _head(self) -> None:
        back_to_devices()
        with ui.row().classes("w-full items-center justify-between"):
            with ui.column().classes("gap-0"):
                ui.label("Inspector").classes("text-2xl font-bold")
                ui.label(
                    "Press an element on the screen of a device to get its "
                    "locators, and add it to a card as a step."
                ).classes("text-sm s-muted")
            with ui.row().classes("items-center gap-2"):

                def choose(event: Any) -> None:
                    self.chosen = event.value or ""
                    ui.timer(0.01, self.reach, once=True)

                self.picker = ui.select({}, label="Device", on_change=choose)
                self.picker.props("outlined dense options-dense").style("width: 260px")
                ui.button("Look again", icon="refresh", on_click=self.look).props(
                    "flat no-caps"
                ).tooltip("Read the screen again, after it changed on the device")

    def _tools(self) -> None:
        ui.toggle(
            MODES, value=self.mode, on_change=lambda e: self.set_mode(e.value)
        ).props("no-caps unelevated spread toggle-color=primary").classes(
            "w-full s-screen"
        )
        with ui.row().classes("w-full items-center justify-between gap-0"):
            for direction, icon, tip in _SWIPES:
                ui.button(
                    icon=icon,
                    on_click=lambda d=direction: self._do(lambda held: held.swipe(d)),
                ).props(f'flat round dense aria-label="{tip}"').tooltip(tip)
            for key in KEYS:
                tip = f"Press {key.capitalize()} on the device"
                ui.button(
                    icon=_KEY_ICONS[key],
                    on_click=lambda k=key: self._do(lambda held: held.key(k)),
                ).props(f'flat round dense aria-label="{tip}"').tooltip(tip)
        with ui.row().classes("w-full items-center gap-1 no-wrap"):
            typed = ui.input("Type into the field that has the keyboard")
            typed.props("outlined dense").classes("grow")

            async def send() -> None:
                text = typed.value or ""
                if text:
                    await self._do(lambda held: held.type_text(text))
                    typed.set_value("")

            typed.on("keydown.enter", send)
            ui.button(icon="send", on_click=send).props(
                'flat round dense aria-label="Type it"'
            ).tooltip("Type it on the device")

    def build(self) -> None:
        """Lay out the page."""
        ui.add_css(_CSS)
        with page_body("max-w-7xl"):
            self._head()
            with ui.row().classes("items-center gap-2"):
                self.spinner = ui.spinner(size="xs")
                self.note = ui.label("Looking for the devices that are running…")
                self.note.classes("text-sm s-muted")
            with ui.row().classes("w-full items-start gap-6"):
                with ui.column().classes("gap-2 items-center").style(_LEFT):
                    self._tools()
                    self.screen = ui.interactive_image(
                        on_mouse=self.on_picture, events=["click"], sanitize=False
                    )
                    # As high as the window allows: its width follows.
                    self.screen.classes("s-screen").style(_PICTURE)
                    self.screen.on("svg:pointerdown", self.on_mark)
                    self.screen.set_visibility(False)
                with (
                    ui.column().classes("gap-3").style("flex: 1 1 420px; min-width: 0")
                ):
                    with ui.card().classes("w-full p-4 gap-3"):
                        self.details()
                    self.listing()
        ui.context.client.on_disconnect(self.close)
        # Choosing the device, which opening does when one is named or is the
        # only one running, reaches it.
        ui.timer(0.1, self.open, once=True)


@ui.page("/inspector")
def page_inspector(device: str = "") -> None:
    """The screen of one device that is running, and the locators of what is on it."""
    header("Devices")
    InspectorPage(device).build()
