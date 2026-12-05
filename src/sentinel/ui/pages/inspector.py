"""The Inspector: press an element on a device's screen, or on a page in a
browser, and get its locators."""

import asyncio
import base64
import threading
from collections.abc import Callable
from typing import Any

from nicegui import run, ui

from sentinel import devices
from sentinel.app_recording import Flow
from sentinel.cards import CardLoad
from sentinel.devices import Device
from sentinel.elements import ElementLibrary
from sentinel.inspector import (
    TAP,
    TEXT,
    TYPE,
    USES,
    VISIBLE,
    Inspector,
    Mark,
    Picked,
    Timing,
    View,
    locator_yaml,
    ms_text,
    step_for,
)
from sentinel.inspector_web import PageInspector
from sentinel.models import AppConfig, Card, SessionConfig, Step, StepType
from sentinel.platforms import Platform
from sentinel.profiles import list_profiles, normalise_url
from sentinel.ui.components.flow_panel import ask_name, flow_panel
from sentinel.ui.components.live import back_to_devices, offer_running
from sentinel.ui.components.saved_elements import save_picked_dialog
from sentinel.ui.layout import header, page_body, page_title, pressable
from sentinel.ui.services import get_cards, get_settings

NEW_CARD = ""  # what the list of cards calls "a new card"
LISTED = 400  # how many elements the list of the screen shows at most
PICK, TOUCH = "pick", "touch"
BROWSER = "browser"  # what the list of devices calls a page in a browser
CLEAN = ""  # the browser session that remembers nothing
# A key the page offers: its icon, and what it does on a device and in a browser.
_KEYS: dict[str, tuple[str, str, str]] = {
    "back": ("arrow_back", "Press Back on the device", "Go back a page"),
    "home": ("home", "Press Home on the device", ""),
    "enter": ("keyboard_return", "Press Enter on the device", "Press Enter"),
    "reload": ("refresh", "", "Load the page again"),
}
_SWIPES = (
    ("up", "keyboard_arrow_up", "Swipe up: shows what is further down"),
    ("down", "keyboard_arrow_down", "Swipe down: shows what is further up"),
    ("left", "keyboard_arrow_left", "Swipe left"),
    ("right", "keyboard_arrow_right", "Swipe right"),
)
_CSS = """
.s-mark { fill: transparent; stroke: transparent; cursor: pointer; }
.s-mark:hover {
    fill: color-mix(in srgb, var(--s-accent) 18%, transparent);
    stroke: var(--s-accent); stroke-width: 2px;
    vector-effect: non-scaling-stroke;
}
.s-picked {
    fill: #f59e0b33; stroke: #f59e0b; stroke-width: 3px;
    vector-effect: non-scaling-stroke;
}
.s-screen {
    border: 1px solid var(--s-border); border-radius: 12px; overflow: hidden;
}
"""

# A screen that stands upright is as high as the window allows, and its
# width follows. One that lies takes the width it gets.
_LEFT = "flex: 0 0 360px; max-width: 100%; min-width: 0"
_LEFT_WIDE = "flex: 3 1 560px; max-width: 100%; min-width: 0"
_PICTURE = "height: calc(100vh - 330px); min-height: 420px; max-width: 100%"
_PICTURE_WIDE = "width: 100%"
_LISTED_ROW = "w-full items-center gap-2 no-wrap py-1 viz-row cursor-pointer"

Held = Inspector | PageInspector
# Every Inspector that holds a device or a browser, so that stopping Sentinel
# lets them go.
_OPEN: set[Held] = set()


def close_all() -> None:
    """Let every device and browser go that an Inspector page still holds."""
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


def new_web_card(name: str, url: str, profile: str) -> Card:
    """A card for the page that is open: it opens that page first, in the
    browser session the page was looked at in."""
    card = Card(name=name.strip(), start_url=url)
    if profile:
        card.session = SessionConfig(mode="profile", profile=profile)
    opens = Step(type=StepType.NAVIGATE, text=f"open {url}", options={"url": url})
    card.steps.append(opens)
    return card


def timing_texts(timing: Timing | None, count: int) -> list[str]:
    """What stands beside each locator once they were timed: how long finding
    took and, when it is not the one element, how many it found. Empty when
    they were not timed, or the times are of other locators."""
    if timing is None or timing.problem or len(timing.found) != count:
        return []
    return [
        ms_text(ms) + ("" if found == 1 else f" · finds {found}")
        for ms, found in timing.found
    ]


def reading_note(timing: Timing | None) -> str:
    """What a device's times leave out: the one reading of the screen."""
    if timing is None or timing.problem or not timing.reading_ms:
        return ""
    return (
        f"Reading the screen took {ms_text(timing.reading_ms)}, once for all of "
        "them. The times are for finding in what was read, which is why they "
        "are alike: on a device no locator is the slow one."
    )


def uses_for(web: bool, recording: bool = False) -> dict[str, str]:
    """What a step can do with an element, in the words of the platform.

    While a flow is recorded only a check is added by hand: a tap or a text
    is done on the device, and written down as it is done.
    """
    if recording:
        return {use: USES[use] for use in (VISIBLE, TEXT)}
    return USES | {TAP: "Click it"} if web else USES


def session_choices(profiles: list[Any]) -> dict[str, str]:
    """The browser sessions a page can be looked at in."""
    found = {CLEAN: "Clean session"}
    return found | {saved.id: f"Profile: {saved.name}" for saved in profiles}


class InspectorPage:  # pylint: disable=too-many-instance-attributes
    """One device or one browser on a page: its screen, and the element that
    was pressed."""

    def __init__(self, chosen: str) -> None:
        self.tools = devices.find_tools()
        self.chosen = chosen
        self.running: list[Device] = []
        self.held: Held | None = None
        self.address = ""
        self.profile = CLEAN
        self.window = False  # the browser shows its own window too
        self.flow: Flow | None = None  # the recording, while one is made
        self.timing: Timing | None = None  # of the picked element's locators
        self.saved: tuple[str, str] | None = None  # the card it was saved as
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
        self.left: Any = None
        self.browser_row: Any = None

    @property
    def web(self) -> bool:
        """True when a page in a browser is looked at, and no device."""
        return self.chosen == BROWSER

    @property
    def device(self) -> Device | None:
        """The device that is looked at."""
        if not self.chosen or self.web:
            return None
        return devices.find(self.running, self.chosen)

    @property
    def platform(self) -> Platform | None:
        """What is looked at: a page, or the platform of the device."""
        if self.web:
            return Platform.WEB
        return self.device.platform if self.device else None

    def _say(self, text: str, working: bool = False) -> None:
        if self.note is not None:
            self.note.set_text(text)
        if self.spinner is not None:
            self.spinner.set_visibility(working)

    # ── the device ────────────────────────────────────────────────────────

    async def open(self) -> None:
        """Find the devices that are running, and reach the chosen one."""
        self.running, self.chosen = await offer_running(
            self.tools, self.picker, self.chosen, {BROWSER: "A browser"}
        )
        if self.platform is None:
            self._say(
                "Choose a browser, or a device that is running."
                if self.running
                else "Choose a browser. No device is running: start one on the "
                "Devices page."
            )

    async def _reach_browser(self) -> Held | None:
        """Open the browser, at the address that was typed."""
        session = SessionConfig()
        if self.profile:
            session = SessionConfig(mode="profile", profile=self.profile)
        self._say("Opening the browser…", working=True)
        held, problem = await run.io_bound(
            PageInspector.open, get_settings(), session, not self.window
        )
        if held is None:
            self._say(problem)
            return None
        self._say(f"Opening {self.address}…", working=True)
        problem = await run.io_bound(held.goto, self.address)
        if problem:
            ui.notify(problem, type="warning")
        return held

    async def _reach_device(self, device: Device) -> Held | None:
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
        return held

    async def reach(self, again: bool = True) -> None:
        """Let go of the device that is held, and reach the chosen one."""
        device = self.device
        async with self.busy:
            self.close()
            self.view, self.picked, self.added = None, None, None
            self.flow = None
            self._draw()
            self.tools_row.refresh()
            self.recording.refresh()
            if self.browser_row is not None:
                self.browser_row.set_visibility(self.web)
            if self.web and not self.address:
                self._say("Type the address of a page and press Open.")
                return
            if self.web:
                held = await self._reach_browser()
            elif device is not None:
                held = await self._reach_device(device)
            else:
                return
            if held is None:
                return
            self.held = held
            _OPEN.add(held)
        await self.look(again)

    async def go(self) -> None:
        """Open the address that was typed, in the browser."""
        self.address = normalise_url(self.address)
        if not self.address:
            return
        if self.held is None:
            await self.reach()
        else:
            address = self.address
            await self._do(lambda held: held.goto(address))

    async def look(self, again: bool = True) -> None:
        """Read the screen again and show it.

        A card that ran on the device took it over, and the device answers
        the Inspector no more: it is reached anew then, once.
        """
        if self.held is None:
            if self.platform is not None and again:
                await self.reach(again=False)
            return
        async with self.busy:
            what = "page" if self.web else "screen"
            self._say(f"Reading the {what}…", working=True)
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
                where = "in the window" if self.web else "on the screen"
                self._say(f"{name}{app} · {count} elements {where}")
        if lost and again:
            await self.reach(again=False)

    def close(self) -> None:
        """Let the device or the browser go; Appium is stopped if it was
        started for this."""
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
                lying = view.width > view.height
                self.screen.style(replace=_PICTURE_WIDE if lying else _PICTURE)
                if self.left is not None:
                    self.left.style(replace=_LEFT_WIDE if lying else _LEFT)
            self.screen.set_visibility(shown)
        self._mark()
        self.details.refresh()
        self.listing.refresh()

    def _mark(self) -> None:
        if self.screen is not None:
            marks = self.view.marks if self.view else []
            self.screen.set_content(overlay(marks, self.picked, self.mode))

    async def _pick(
        self,
        number: int | None = None,
        at: tuple[float, float] = (0, 0),
        pressed: bool = False,
    ) -> None:
        """Pick an element: by its number, or the one at a point. One that
        was ``pressed`` on the picture may stand for the control it is in."""
        if self.held is None or self.busy.locked():
            return
        async with self.busy:
            if number is None:
                self.picked = await run.io_bound(self.held.pick_at, *at)
            elif pressed:
                self.picked = await run.io_bound(self.held.pick_pressed, number)
            else:
                self.picked = await run.io_bound(self.held.pick, number)
        self.added, self.timing = None, None
        self._mark()
        self.details.refresh()

    async def on_mark(self, event: Any) -> None:
        """An element on the picture was pressed."""
        number = pressed_number(str(event.args.get("element_id", "")))
        if number is not None and self.mode == PICK:
            await self._pick(number, pressed=True)

    async def on_picture(self, event: Any) -> None:
        """The picture was pressed where no element is marked, or to tap."""
        across, down = event.image_x, event.image_y
        if self.mode != TOUCH:
            await self._pick(at=(across, down))
            return

        def tap(held: Held) -> str:
            # What is tapped is looked up first: after the tap it may be gone.
            picked = held.pick_at(across, down) if self.flow is not None else None
            return self._kept(held.tap(across, down), lambda flow: flow.tapped(picked))

        await self._do(tap)

    def _kept(self, problem: str, keep: Callable[[Flow], Any]) -> str:
        """Write down what was just done to the device, when a recording is
        made and it was done."""
        if not problem and self.flow is not None:
            keep(self.flow)
        return problem

    async def _do(self, act: Any) -> None:
        """Touch the device, then read its screen again."""
        if self.held is None or self.busy.locked():
            return
        async with self.busy:
            self._say("Touching the device…", working=True)
            problem = await run.io_bound(act, self.held)
        if problem:
            ui.notify(problem, type="warning")
        self.recording.refresh()
        await self.look()

    # ── recording a flow ──────────────────────────────────────────────────

    async def record(self) -> None:
        """Start a recording: the app on the screen is opened afresh, as a
        run opens it, and what is done from here on is written down."""
        device, view = self.device, self.view
        if device is None or view is None or not view.app:
            ui.notify("Open the app to record on the device first", type="warning")
            return
        app = view.app
        await self._do(lambda held: held.restart(app))
        self.flow, self.saved = Flow(device.platform, app), None
        self.mode = TOUCH
        self.tools_row.refresh()
        self.recording.refresh()
        self._mark()

    def _end_recording(self) -> None:
        self.flow = None
        self.tools_row.refresh()
        self.recording.refresh()
        self.details.refresh()

    def _save_flow(self, name: str) -> str:
        """Save the recording as a new card. Returns what is wrong, or nothing."""
        if self.flow is None:
            return "No recording is being made."
        if not name.strip():
            return "Give the new card a name."
        card = self.flow.card(name)
        get_cards().save(card)
        self.saved = (card.id, card.name)
        self._end_recording()
        return ""

    def _unrecord(self, index: int) -> None:
        if self.flow is not None:
            self.flow.remove(index)
            self.recording.refresh()

    @ui.refreshable
    def recording(self) -> None:
        """The recording while it is made, and the card it was saved as."""
        if self.flow is not None:
            flow_panel(
                self.flow,
                self._unrecord,
                lambda: ask_name(self._save_flow),
                self._end_recording,
            )
        elif self.saved is not None:
            card_id, name = self.saved
            with ui.card().classes("w-full p-4"):
                with ui.link(target=f"/card/{card_id}").classes("text-sm"):
                    ui.label(f"The recording was saved as {name}: open the card")

    def set_mode(self, mode: str) -> None:
        """Press to pick an element, or press to tap the device."""
        self.mode = mode
        self._mark()

    # ── what was picked ───────────────────────────────────────────────────

    def _copy(self, text: str) -> None:
        ui.clipboard.write(text)
        ui.notify("Copied", type="positive", timeout=1200)

    async def time_them(self) -> None:
        """Try each locator of the picked element now, and show how long
        finding took."""
        picked = self.picked
        if self.held is None or picked is None or self.busy.locked():
            return
        async with self.busy:
            self.timing = await run.io_bound(self.held.time, picked.locators)
        if self.timing.problem:
            ui.notify(self.timing.problem, type="warning")
        self.details.refresh()

    def _locators(self, picked: Picked) -> None:
        with ui.row().classes("w-full items-center justify-between"):
            ui.label("Locators, in the order a card tries them").classes("viz-head")
            if picked.locators:
                ui.button("Time them", icon="timer", on_click=self.time_them).props(
                    "flat dense no-caps"
                ).tooltip("Try each one now and see how long finding takes")
        if not picked.locators:
            ui.label(picked.problem or "No locator finds this element alone.").classes(
                "text-sm text-warning"
            )
            return
        times = timing_texts(self.timing, len(picked.locators))
        with ui.column().classes("w-full gap-1 s-code"):
            for place, locator in enumerate(picked.locators):
                line = locator_yaml(locator)
                with ui.row().classes("w-full items-start gap-2 no-wrap"):
                    ui.label("first" if place == 0 else "then").classes(
                        "text-xs s-muted shrink-0"
                    ).style("width: 34px; margin-top: 2px")
                    ui.label(line).classes("s-mono grow s-wrap")
                    if times:
                        ui.label(times[place]).classes(
                            "text-xs shrink-0 viz-num"
                        ).style("margin-top: 2px")
                    ui.button(
                        icon="content_copy",
                        on_click=lambda line=line: self._copy(f"locator: {line}"),
                    ).props(
                        'flat dense round size=sm aria-label="Copy this locator"'
                    ).classes(
                        "s-muted"
                    ).tooltip(
                        "Copy it as the option of a step"
                    )

    @ui.refreshable
    def details(self) -> None:
        """What the device says about the picked element, and its locators."""
        picked = self.picked
        if picked is None:
            if self.view is not None and not self.view.problem:
                ui.label(
                    "Press an element on the picture to see what it is, and "
                    "the locators that find it."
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
        if picked.part is not None:
            part = picked.part
            with ui.row().classes("w-full items-center gap-1"):
                ui.label(
                    f"You pressed a part of this {picked.role or picked.kind}."
                ).classes("text-xs s-muted")
                ui.button(
                    "Pick only that part", on_click=lambda: self._pick(part)
                ).props("flat dense no-caps size=sm")
        with ui.grid(columns="80px 1fr").classes("w-full gap-x-3 gap-y-1"):
            for name, value in picked.facts:
                ui.label(name).classes("text-xs s-muted")
                ui.label(value).classes("text-sm s-wrap")
        self._locators(picked)
        note = reading_note(self.timing)
        if note:
            ui.label(note).classes("text-xs s-muted s-wrap")
        with ui.row().classes("w-full items-center gap-2"):
            add = ui.button(
                "Add to the recording" if self.flow else "Add to a card",
                icon="playlist_add",
                on_click=self.add,
            )
            add.props("unelevated no-caps").set_enabled(bool(picked.locators))
            keep = ui.button("Save as an element", icon="bookmark_add")
            keep.props("flat no-caps").set_enabled(bool(picked.locators))
            keep.tooltip("Keep it under a name on the Locators page, for steps to use")
            keep.on_click(
                lambda: save_picked_dialog(
                    ElementLibrary(get_settings().elements_path),
                    self.platform or Platform.WEB,
                    picked.role or picked.kind,
                    picked.name if picked.name != picked.kind else "",
                    picked.locators,
                )
            )
            if self.added is not None:
                card_id, name = self.added
                with ui.link(target=f"/card/{card_id}").classes("text-sm"):
                    ui.label(f"Added to {name}: open the card")
        with (
            ui.expansion(
                "Every attribute it has"
                if self.web
                else "Everything the device says about it"
            )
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
        where = "in the window" if self.web else "on the screen"
        with (
            ui.expansion(f"Every element {where} ({len(marks)})")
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
                    row = pressable(
                        ui.row().classes(_LISTED_ROW),
                        f"Pick {mark.kind} {mark.name}",
                        lambda mark=mark: self._pick(mark.number),
                    )
                    with row:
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
        store, platform = get_cards(), self.platform
        if platform is None:
            return None, "The device is gone."
        if where == NEW_CARD:
            if not name.strip():
                return None, "Give the new card a name."
            # What is on the screen: the app, or the address of the page.
            shown = self.view.app if self.view else ""
            if platform is Platform.WEB:
                card = new_web_card(name, shown, self.profile)
            else:
                card = new_card(name, platform, shown)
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
        """Ask what the step does and which card it goes into: the recording,
        while one is made."""
        picked, platform, flow = self.picked, self.platform, self.flow
        if picked is None or platform is None:
            return
        choices = card_choices(get_cards().list(), platform)
        last = self.last_card if self.last_card in choices else NEW_CARD
        reads = dict(picked.facts).get("Text", "")
        with (
            ui.dialog() as dialog,
            ui.card().classes("p-5 gap-3").style("width: 460px; max-width: 95vw"),
        ):
            ui.label("Add to the recording" if flow else "Add to a card").classes(
                "text-lg font-semibold"
            )
            ui.label(
                "The step finds the element by these locators, so it never "
                "uses Claude."
            ).classes("text-sm s-muted")
            use = ui.select(
                uses_for(self.web, flow is not None),
                value=VISIBLE if flow else TAP,
                label="What the step does",
            )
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
            if flow is not None:
                where.set_visibility(False)
                name.set_visibility(False)

            def save() -> None:
                if flow is not None:
                    try:
                        flow.checked(picked, use.value, value.value or "")
                    except ValueError as error:
                        ui.notify(str(error), type="warning")
                        return
                    dialog.close()
                    self.recording.refresh()
                    return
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
        if self.web:
            # The page was opened for a browser, from the cards.
            with ui.link(target="/").classes(
                "no-underline s-muted flex items-center gap-1"
            ):
                ui.icon("arrow_back", size="16px")
                ui.label("All cards").classes("text-sm")
        else:
            back_to_devices()
        with ui.row().classes("w-full items-center justify-between"):
            with ui.column().classes("gap-0"):
                page_title("Inspector")
                ui.label(
                    "Press an element on a page in a browser, or on the screen "
                    "of a device, to get its locators and add it to a card."
                ).classes("text-sm s-muted")
            with ui.row().classes("items-center gap-2"):

                def choose(event: Any) -> None:
                    self.chosen = event.value or ""
                    ui.timer(0.01, self.reach, once=True)

                self.picker = ui.select({}, label="Browser or device", on_change=choose)
                self.picker.props("outlined dense options-dense").style("width: 260px")
                ui.button("Look again", icon="refresh", on_click=self.look).props(
                    "flat no-caps"
                ).tooltip("Read the screen again, after it changed")

    def _browser(self) -> None:
        """Where the browser goes, and which session and window it has."""

        def changed(name: str, value: Any) -> None:
            setattr(self, name, value)
            if self.held is not None:
                # Another session or window is another browser.
                ui.timer(0.01, self.reach, once=True)

        with ui.row().classes("w-full items-center gap-2") as self.browser_row:
            address = ui.input("Address", placeholder="https://example.com")
            address.props("outlined dense").classes("grow").style("min-width: 220px")
            address.bind_value(self, "address")
            address.on("keydown.enter", self.go)
            ui.button("Open", icon="open_in_browser", on_click=self.go).props(
                "unelevated no-caps"
            )
            session = ui.select(
                session_choices(list_profiles(get_settings())),
                value=self.profile,
                label="Browser session",
                on_change=lambda event: changed("profile", event.value or CLEAN),
            )
            session.props("outlined dense options-dense").style("width: 220px")
            ui.switch(
                "Show its window",
                value=self.window,
                on_change=lambda event: changed("window", bool(event.value)),
            ).tooltip(
                "The browser opens with a window of its own, to use the page "
                "there as well. Press Look again after."
            )
        self.browser_row.set_visibility(self.web)

    async def _swipe(self, direction: str) -> None:
        await self._do(
            lambda held: self._kept(
                held.swipe(direction), lambda flow: flow.swiped(direction)
            )
        )

    async def _key(self, name: str) -> None:
        await self._do(
            lambda held: self._kept(held.key(name), lambda flow: flow.key(name))
        )

    async def _type(self, text: str) -> None:
        def typing(held: Held) -> str:
            # Where no field was tapped first, the device says which has the cursor.
            recorded = self.flow is not None and isinstance(held, Inspector)
            focused = held.focused() if recorded else None
            return self._kept(
                held.type_text(text), lambda flow: flow.typed(text, focused)
            )

        await self._do(typing)

    @ui.refreshable
    def tools_row(self) -> None:
        """Picking or touching, the swipes, the keys and the typing."""
        web = self.web
        modes = {PICK: "Pick an element"}
        modes[TOUCH] = "Click the page" if web else "Tap the screen"
        ui.toggle(
            modes, value=self.mode, on_change=lambda e: self.set_mode(e.value)
        ).props("no-caps unelevated spread toggle-color=primary").classes(
            "w-full s-screen"
        )
        with ui.row().classes("w-full items-center justify-between gap-0"):
            for direction, icon, tip in _SWIPES:
                ui.button(icon=icon, on_click=lambda d=direction: self._swipe(d)).props(
                    f'flat round dense aria-label="{tip}"'
                ).tooltip(tip)
            for key in PageInspector.keys if web else Inspector.keys:
                icon, on_device, on_page = _KEYS[key]
                tip = on_page if web else on_device
                ui.button(icon=icon, on_click=lambda k=key: self._key(k)).props(
                    f'flat round dense aria-label="{tip}"'
                ).tooltip(tip)
        with ui.row().classes("w-full items-center gap-1 no-wrap"):
            typed = ui.input(
                "Type into the field that has the " + ("cursor" if web else "keyboard")
            )
            typed.props("outlined dense").classes("grow")

            async def send() -> None:
                text = typed.value or ""
                if text:
                    await self._type(text)
                    typed.set_value("")

            typed.on("keydown.enter", send)
            ui.button(icon="send", on_click=send).props(
                'flat round dense aria-label="Type it"'
            ).tooltip("Type it there")
        if not web and self.flow is None:
            start = ui.button(
                "Record a flow", icon="fiber_manual_record", on_click=self.record
            )
            start.props("outline no-caps").classes("w-full")
            start.tooltip(
                "The app on the screen is opened afresh, as a run opens it. "
                "Every tap, typed text, swipe and key from this page then "
                "becomes a step of a new card. No AI is used."
            )

    def build(self) -> None:
        """Lay out the page."""
        ui.add_css(_CSS)
        with page_body("max-w-7xl"):
            self._head()
            self._browser()
            with ui.row().classes("items-center gap-2"):
                self.spinner = ui.spinner(size="xs")
                self.note = ui.label("Looking for the devices that are running…")
                self.note.classes("text-sm s-muted")
            with ui.row().classes("w-full items-start gap-6"):
                with ui.column().classes("gap-2 items-center").style(_LEFT) as left:
                    self.left = left
                    self.tools_row()
                    self.screen = ui.interactive_image(
                        on_mouse=self.on_picture, events=["click"], sanitize=False
                    )
                    # As high as the window allows: its width follows.
                    self.screen.classes("s-screen").style(_PICTURE)
                    self.screen.on("svg:pointerdown", self.on_mark)
                    self.screen.set_visibility(False)
                with (
                    ui.column().classes("gap-3").style("flex: 2 1 380px; min-width: 0")
                ):
                    self.recording()
                    with ui.card().classes("w-full p-4 gap-3"):
                        self.details()
                    self.listing()
        ui.context.client.on_disconnect(self.close)
        # Choosing the device, which opening does when one is named or is the
        # only one running, reaches it.
        ui.timer(0.1, self.open, once=True)


@ui.page("/inspector")
def page_inspector(device: str = "") -> None:
    """A page in a browser or the screen of a device that is running, and the
    locators of what is on it."""
    header("Cards" if device == BROWSER else "Devices")
    InspectorPage(device).build()
