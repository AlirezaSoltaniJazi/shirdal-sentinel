"""What the Inspector page is made of besides its buttons: the words of its
keys, what is drawn over the picture, and the cards a step can go into."""

from typing import Any

from sentinel.cards import CardLoad
from sentinel.i18n import later, t, t_n
from sentinel.inspector import (
    TAP,
    TEXT,
    USES,
    VISIBLE,
    Mark,
    Picked,
    Timing,
    ms_text,
)
from sentinel.models import AppConfig, Card, SessionConfig, Step, StepType
from sentinel.platforms import Platform

NEW_CARD = ""  # what the list of cards calls "a new card"
LISTED = 400  # how many elements the list of the screen shows at most
PICK, TOUCH = "pick", "touch"
BROWSER = "browser"  # what the list of devices calls a page in a browser
CLEAN = ""  # the browser session that remembers nothing
# A key the page offers: its icon, and what it does on a device and in a browser.
KEYS: dict[str, tuple[str, str, str]] = {
    "back": (
        "arrow_back",
        later("Press Back on the device"),
        later("Go back a page"),
    ),
    "home": ("home", later("Press Home on the device"), ""),
    "enter": (
        "keyboard_return",
        later("Press Enter on the device"),
        later("Press Enter"),
    ),
    "reload": ("refresh", "", later("Load the page again")),
}
SWIPES = (
    ("up", "keyboard_arrow_up", later("Swipe up: shows what is further down")),
    ("down", "keyboard_arrow_down", later("Swipe down: shows what is further up")),
    ("left", "keyboard_arrow_left", later("Swipe left")),
    ("right", "keyboard_arrow_right", later("Swipe right")),
)
CSS = """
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
LEFT = "flex: 0 0 360px; max-width: 100%; min-width: 0"
LEFT_WIDE = "flex: 3 1 560px; max-width: 100%; min-width: 0"
PICTURE = "height: calc(100vh - 330px); min-height: 420px; max-width: 100%"
PICTURE_WIDE = "width: 100%"
LISTED_ROW = "w-full items-center gap-2 no-wrap py-1 viz-row cursor-pointer"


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
    found = {NEW_CARD: t("A new card")}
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
        (
            ms_text(ms)
            if found == 1
            else t("{time} · finds {count}", time=ms_text(ms), count=found)
        )
        for ms, found in timing.found
    ]


def reading_note(timing: Timing | None) -> str:
    """What a device's times leave out: the one reading of the screen."""
    if timing is None or timing.problem or not timing.reading_ms:
        return ""
    return t(
        "Reading the screen took {time}, once for all of them. The times are "
        "for finding in what was read, which is why they are alike: on a device "
        "no locator is the slow one.",
        time=ms_text(timing.reading_ms),
    )


def uses_for(web: bool, recording: bool = False) -> dict[str, str]:
    """What a step can do with an element, in the words of the platform and
    in English: the page translates them where it shows them.

    While a flow is recorded only a check is added by hand: a tap or a text
    is done on the device, and written down as it is done.
    """
    if recording:
        return {use: USES[use] for use in (VISIBLE, TEXT)}
    return USES | {TAP: later("Click it")} if web else USES


def session_choices(profiles: list[Any]) -> dict[str, str]:
    """The browser sessions a page can be looked at in."""
    found = {CLEAN: t("Clean session")}
    return found | {
        saved.id: t("Profile: {name}", name=saved.name) for saved in profiles
    }


def reaching_text(name: str, ios: bool) -> str:
    """What the page says while it reaches a device."""
    if ios:
        return t(
            "Reaching {name}… The first time on an iOS simulator takes a few "
            "minutes.",
            name=name,
        )
    return t("Reaching {name}…", name=name)


def seen_text(name: str, app: str, count: int, web: bool) -> str:
    """What the page says once it read a screen or a page: whose it is, the
    app or the address on it, and how many elements there are."""
    if web:
        elements = t_n(
            count,
            "{count} element in the window",
            "{count} elements in the window",
        )
    else:
        elements = t_n(
            count,
            "{count} element on the screen",
            "{count} elements on the screen",
        )
    return " · ".join(part for part in (name, app, elements) if part)
