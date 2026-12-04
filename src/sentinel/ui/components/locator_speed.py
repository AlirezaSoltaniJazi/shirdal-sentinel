"""How long steps took to find their elements in past runs, on the Locators page."""

from collections.abc import Callable

from sentinel.inspector import ms_text
from sentinel.locator_times import LOOKED_AT, StepTimes, narrowed, step_times
from sentinel.platforms import PLATFORMS, Platform
from sentinel.runs import RunRecord

EVERY = ""
_PLATFORMS = (Platform.WEB, Platform.ANDROID, Platform.IOS)
_GRID = "minmax(0, 3fr) minmax(0, 3fr) 76px 76px 52px"
ABOUT = (
    "How long each step took until its element was there, in the latest "
    f"{LOOKED_AT} runs, the slowest step first. The time counts from when the "
    "step began to look, so the wait for a page that is still loading is part "
    "of it."
)


def summary(entries: list[StepTimes]) -> str:
    """How many steps are listed, and from how many of their runs."""
    if not entries:
        return ""
    runs = sum(entry.runs for entry in entries)
    steps = f"{len(entries)} step{'s' if len(entries) != 1 else ''}"
    return f"{steps}, timed {runs} time{'s' if runs != 1 else ''}"


def _row(entry: StepTimes) -> None:
    from nicegui import ui

    with ui.grid(columns=_GRID).classes("w-full items-start gap-x-3 px-4 py-2 viz-row"):
        with ui.column().classes("gap-0 min-w-0"):
            ui.label(entry.text or "(a step with no text)").classes("text-sm s-wrap")
            with ui.row().classes("items-center gap-2"):
                ui.link(entry.card_name, f"/card/{entry.card_id}").classes("text-xs")
                label = PLATFORMS[Platform(entry.platform)].label
                ui.label(label).classes("text-xs s-muted")
        with ui.column().classes("gap-0 min-w-0"):
            ui.label(entry.locator).classes("s-mono s-wrap")
            if entry.element:
                ui.label(f"saved element {entry.element}").classes("text-xs s-muted")
        ui.label(ms_text(entry.usual)).classes("text-sm viz-num text-right")
        ui.label(ms_text(entry.slowest)).classes("text-sm viz-num text-right s-muted")
        ui.label(str(entry.runs)).classes("text-sm viz-num text-right s-muted")


def locator_speed(records: Callable[[], list[RunRecord]]) -> None:
    """Every step with its usual time, those of one platform, and a search."""
    from nicegui import ui

    chosen = {"platform": EVERY, "words": ""}

    def pick(name: str, value: str) -> None:
        chosen[name] = value
        listing.refresh()

    @ui.refreshable
    def listing() -> None:
        every = step_times(records())
        found = narrowed(every, chosen["platform"], chosen["words"])
        if not found:
            with ui.card().classes("w-full p-8 items-center gap-2"):
                ui.icon("timer", size="36px").classes("s-muted")
                ui.label("No step matches." if every else "No times yet").classes(
                    "font-medium"
                )
                ui.label(
                    "A run writes down how long each step took to find its "
                    "element. Run a card, and its steps show here."
                ).classes("text-sm s-muted text-center")
            return
        ui.label(summary(found)).classes("text-sm s-muted")
        with ui.card().classes("w-full p-0 gap-0"):
            with ui.grid(columns=_GRID).classes("w-full gap-x-3 px-4 py-2"):
                for title, side in (
                    ("Step", ""),
                    ("Found by", ""),
                    ("Usual", " text-right"),
                    ("Slowest", " text-right"),
                    ("Runs", " text-right"),
                ):
                    ui.label(title).classes("viz-head" + side)
            for entry in found:
                _row(entry)

    with ui.row().classes("w-full items-center gap-3"):
        search = ui.input(placeholder="Search by card, step, locator or element")
        search.props("outlined dense clearable debounce=250").style("width: 320px")
        search.props('aria-label="Search the times"')
        search.on_value_change(lambda event: pick("words", event.value or ""))
        ui.toggle(
            {EVERY: "All"} | {p.value: PLATFORMS[p].label for p in _PLATFORMS},
            value=EVERY,
            on_change=lambda event: pick("platform", event.value or EVERY),
        ).props('no-caps unelevated toggle-color=primary padding="4px 12px"')
    listing()
