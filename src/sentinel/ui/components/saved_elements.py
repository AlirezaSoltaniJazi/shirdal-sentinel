"""The saved elements as the Locators page shows them, and saving one from
an element picked on the Inspector."""

import re
from collections import Counter
from collections.abc import Callable
from typing import Any

from sentinel.cards import CardLoad
from sentinel.elements import (
    COMMON,
    PLACE_LABELS,
    PLACES,
    Element,
    ElementLibrary,
    locator_line,
    parse_locators,
)
from sentinel.i18n import later, t, t_n
from sentinel.models import Locator, Strategy
from sentinel.platforms import Platform

EVERY = "all"
# What finds an element the same way on every platform: an id, a label, a
# role, a text. A path through one platform's tree is of that platform only.
_SHARED = (
    Strategy.TEST_ID,
    Strategy.LABEL,
    Strategy.ROLE,
    Strategy.TEXT,
    Strategy.PLACEHOLDER,
)
# Shown with ``sample``: a locator as a line of the form has it.
HOW = later(
    "One locator a line, as {sample}. The first is tried first, the others "
    "when it finds nothing."
)
_SAMPLE = "{strategy: test_id, value: search}"


def shown(
    elements: list[Element], place: str = EVERY, words: str = ""
) -> list[Element]:
    """The elements that have a locator in a place, and every word somewhere:
    in their name, what they are, or a locator."""
    wanted = words.lower().split()
    kept = []
    for element in elements:
        if place != EVERY and place not in element.places:
            continue
        lines = [
            locator_line(item) for held in element.locators.values() for item in held
        ]
        text = " ".join([element.name, element.about, *lines]).lower()
        if all(word in text for word in wanted):
            kept.append(element)
    return kept


def used_by(loads: list[CardLoad]) -> Counter[str]:
    """How many steps of the cards use each element, by its name."""
    counted: Counter[str] = Counter()
    for load in loads:
        for step in load.card.steps if load.card else []:
            if step.uses_element():
                counted[str(step.options["element"])] += 1
    return counted


def usage(count: int) -> str:
    """How much an element is used, in words."""
    if not count:
        return t("No step uses it yet")
    return t_n(count, "Used by {count} step", "Used by {count} steps")


def shared(locators: list[Locator]) -> list[Locator]:
    """The locators that mean the same on every platform."""
    return [item for item in locators if item.strategy in _SHARED and not item.frame]


def suggested_name(kind: str, name: str) -> str:
    """A name for an element picked on the Inspector: ``search_button``."""
    words = re.findall(r"[A-Za-z0-9]+", f"{name} {kind}".lower())
    joined = "_".join(dict.fromkeys(words))[:40].strip("_")
    return joined if joined[:1].isalpha() else f"element_{joined}".strip("_")


def picked_element(
    library: ElementLibrary,
    name: str,
    about: str,
    place: str,
    locators: list[Locator],
) -> tuple[Element | None, str]:
    """An element with the locators of a picked one put in a place: a new
    element, or the saved one of that name with that place set.

    Returns the element and the name it has in the library now, or None and
    why it cannot be made.
    """
    kept = shared(locators) if place == COMMON else list(locators)
    if not kept:
        return None, (
            t(
                "Its locators are of this platform only, such as a path through "
                "the screen. Save it for the platform."
            )
            if locators
            else t("No locator finds this element alone.")
        )
    saved = library.get(name.strip())
    base = saved or Element(name.strip(), about.strip())
    return base.with_locators(place, kept), saved.name if saved else ""


def save_picked_dialog(
    library: ElementLibrary,
    platform: Platform,
    kind: str,
    name: str,
    locators: list[Locator],
) -> None:
    """Ask under which name and for which platforms a picked element is saved."""
    from nicegui import ui

    own = platform.value
    with (
        ui.dialog() as dialog,
        ui.card().classes("p-5 gap-3").style("width: 460px; max-width: 95vw"),
    ):
        ui.label(t("Save as an element")).classes("text-lg font-semibold")
        ui.label(
            t(
                "A step then uses it by its name, and every card that names it "
                "follows when it changes."
            )
        ).classes("text-sm s-muted")
        named = ui.input(t("Name"), value=suggested_name(kind, name))
        named.props("outlined dense").classes("w-full")
        about = ui.input(t("What it is (optional)"), value=f"{kind} {name}".strip())
        about.props("outlined dense").classes("w-full")
        place = ui.toggle(
            {
                own: t("{platform} only", platform=t(PLACE_LABELS[own])),
                COMMON: t("Common: every platform"),
            },
            value=own,
        ).props("no-caps unelevated spread toggle-color=primary")
        place.classes("w-full")
        ui.label(
            t(
                "Common keeps the locators that mean the same everywhere: an id, "
                "a label, a role, a text. A platform's own locator goes before it."
            )
        ).classes("text-xs s-muted")

        def save() -> None:
            element, was = picked_element(
                library, named.value or "", about.value or "", place.value, locators
            )
            problem = was if element is None else library.save(element, was)
            if element is None or problem:
                ui.notify(problem, type="warning")
                return
            dialog.close()
            ui.notify(
                t("Saved. A step uses it with element: {name}", name=element.name),
                type="positive",
            )

        with ui.row().classes("w-full justify-end gap-2"):
            ui.button(t("Cancel"), on_click=dialog.close).props("flat no-caps")
            ui.button(t("Save"), on_click=save).props("unelevated no-caps")
    dialog.open()


def read_form(name: str, about: str, written: dict[str, str]) -> Element:
    """The element a filled-in form describes.

    Raises:
        ValueError: With the place and the line that is no locator.
    """
    found: dict[str, list[Locator]] = {}
    for place in PLACES:
        try:
            locators = parse_locators(written.get(place, ""))
        except ValueError as error:
            raise ValueError(f"{PLACE_LABELS[place]}: {error}") from error
        if locators:
            found[place] = locators
    return Element(name.strip(), about.strip(), found)


def _edit_dialog(
    library: ElementLibrary,
    element: Element | None,
    in_use: int,
    done: Callable[[], None],
) -> None:
    from nicegui import ui

    was = element.name if element else ""
    with (
        ui.dialog() as dialog,
        ui.card().classes("p-5 gap-3").style("width: 620px; max-width: 95vw"),
    ):
        ui.label(t("Change the element") if element else t("Add an element")).classes(
            "text-lg font-semibold"
        )
        named = ui.input(t("Name"), value=was, placeholder="search_button")
        named.props("outlined dense").classes("w-full")
        if in_use:
            named.set_enabled(False)
            named.tooltip(
                t_n(
                    in_use,
                    "Used by {count} step: they name it, so the name stays.",
                    "Used by {count} steps: they name it, so the name stays.",
                )
            )
        about = ui.input(
            t("What it is (optional)"), value=element.about if element else ""
        )
        about.props("outlined dense").classes("w-full")
        ui.label(t(HOW, sample=_SAMPLE)).classes("text-xs s-muted")
        boxes: dict[str, Any] = {}
        for place in PLACES:
            held = element.locators.get(place, []) if element else []
            box = ui.textarea(
                t(PLACE_LABELS[place]),
                value="\n".join(locator_line(item) for item in held),
            ).props("outlined dense autogrow input-class=s-mono")
            boxes[place] = box.classes("w-full")
        boxes[COMMON].tooltip(
            t("Used on a platform that has no locator of its own below.")
        )

        def save() -> None:
            written = {place: box.value or "" for place, box in boxes.items()}
            try:
                made = read_form(named.value or "", about.value or "", written)
            except ValueError as error:
                ui.notify(str(error), type="warning")
                return
            problem = library.save(made, was)
            if problem:
                ui.notify(problem, type="warning")
                return
            dialog.close()
            done()

        with ui.row().classes("w-full justify-end gap-2"):
            ui.button(t("Cancel"), on_click=dialog.close).props("flat no-caps")
            ui.button(t("Save"), on_click=save).props("unelevated no-caps")
    dialog.open()


def _row(
    library: ElementLibrary, element: Element, in_use: int, done: Callable[[], None]
) -> None:
    from nicegui import ui

    from sentinel.ui.components.confirm import confirm
    from sentinel.ui.layout import named

    async def remove() -> None:
        note = (
            t_n(
                in_use,
                "Used by {count} step: those steps will fail until they name another.",
                "Used by {count} steps: those steps will fail until they name "
                "another.",
            )
            if in_use
            else t("No step uses it.")
        )
        if await confirm(t("Remove {name}?", name=element.name), note, t("Remove")):
            library.remove(element.name)
            done()

    def copy() -> None:
        ui.clipboard.write(f"element: {element.name}")
        ui.notify(t("Copied, for the options of a step"), type="positive", timeout=1500)

    with ui.column().classes("w-full gap-1 py-3 px-4 viz-row"):
        with ui.row().classes("w-full items-center gap-2 no-wrap"):
            ui.label(element.name).classes("s-mono font-semibold")
            ui.label(element.about).classes("text-sm s-muted grow s-wrap")
            ui.label(usage(in_use)).classes("text-xs s-muted shrink-0")
            for icon, tip, action in (
                ("content_copy", t("Copy it as the option of a step"), copy),
                (
                    "edit",
                    t("Change it"),
                    lambda: _edit_dialog(library, element, in_use, done),
                ),
                ("delete_outline", t("Remove it"), remove),
            ):
                button = ui.button(icon=icon, on_click=action)
                button.props("flat dense round size=sm").classes("s-muted")
                named(button, tip).tooltip(tip)
        with ui.grid(columns="90px 1fr").classes("w-full gap-x-3 gap-y-1"):
            for place in element.places:
                ui.label(t(PLACE_LABELS[place])).classes("text-xs font-medium")
                with ui.column().classes("gap-0"):
                    for locator in element.locators[place]:
                        ui.label(locator_line(locator)).classes("s-mono s-wrap")


def saved_elements(
    library: ElementLibrary, cards: Callable[[], list[CardLoad]]
) -> None:
    """The library on a page: every element, those of one place, a search,
    and adding, changing and removing."""
    from nicegui import ui

    from sentinel.ui.layout import named

    chosen: dict[str, str] = {"place": EVERY, "words": ""}

    def narrowed(name: str, value: str) -> None:
        chosen[name] = value
        listing.refresh()

    @ui.refreshable
    def listing() -> None:
        every = library.all()
        counted = used_by(cards())
        if library.problem:
            ui.label(library.problem).classes("text-sm text-warning")
        found = shown(every, chosen["place"], chosen["words"])
        if not found:
            with ui.card().classes("w-full p-8 items-center gap-2"):
                ui.icon("bookmarks", size="36px").classes("s-muted")
                ui.label(
                    t("Nothing saved matches.")
                    if every
                    else t("No element is saved yet")
                ).classes("font-medium")
                ui.label(
                    t(
                        "Save an element under a name, with how each platform finds "
                        "it, here or from an element picked on the Inspector. A "
                        "step then uses it with element: its_name."
                    )
                ).classes("text-sm s-muted text-center max-w-xl")
            return
        with ui.card().classes("w-full p-0 gap-0"):
            for element in found:
                _row(library, element, counted[element.name], listing.refresh)

    with ui.row().classes("w-full items-center gap-3"):
        search = ui.input(placeholder=t("Search by name, what it is or locator"))
        search.props("outlined dense clearable debounce=250").style("width: 320px")
        named(search, t("Search saved elements"))
        search.on_value_change(lambda event: narrowed("words", event.value or ""))
        ui.toggle(
            {EVERY: t("All")}
            | {place: t(label) for place, label in PLACE_LABELS.items()},
            value=EVERY,
            on_change=lambda event: narrowed("place", event.value),
        ).props('no-caps unelevated toggle-color=primary padding="4px 12px"')
        ui.space()
        ui.button(
            t("Add an element"),
            icon="add",
            on_click=lambda: _edit_dialog(library, None, 0, listing.refresh),
        ).props("unelevated no-caps")
    listing()
