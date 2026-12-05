"""The board's search box, sort order and filter chips."""

from collections import Counter
from collections.abc import Callable
from typing import Any

from sentinel.i18n import t
from sentinel.ui.board_view import MARKS, SORTS, STATUSES, BoardView, ChipCounts
from sentinel.ui.layout import named


def _toggle(chosen: list[str], key: str, selected: bool) -> None:
    """Put a chip's key into the chosen ones, or take it out."""
    if selected and key not in chosen:
        chosen.append(key)
    elif not selected and key in chosen:
        chosen.remove(key)


def chips_to_show(
    labels: dict[str, str], counts: Counter[str], chosen: list[str]
) -> list[tuple[str, str]]:
    """The chips of one row: key and text, for what the tab holds or is chosen.

    A chip nothing stands behind is left out, unless it is switched on: then
    it stays, so it can be switched off again.
    """
    return [
        (key, f"{label} {counts[key]}")
        for key, label in labels.items()
        if counts[key] or key in chosen
    ]


def chip_row(
    title: str,
    chips: list[tuple[str, str]],
    chosen: list[str],
    on_change: Callable[[], None],
) -> None:
    """One row of chips that can be switched on and off, under a short title.

    ``chosen`` holds the keys that are on and is changed in place.
    """
    from nicegui import ui

    if not chips:
        return

    def flip(key: str, event: Any) -> None:
        _toggle(chosen, key, bool(event.value))
        on_change()

    with ui.row().classes("w-full items-center gap-1"):
        ui.label(title).classes("viz-head mr-2").style("width: 52px")
        for key, text in chips:
            ui.chip(
                text,
                selectable=True,
                selected=key in chosen,
                color="primary",
                on_selection_change=lambda event, key=key: flip(key, event),
            ).props("outline dense").classes("s-chip")


def board_filters(
    view: BoardView,
    counts: ChipCounts,
    on_change: Callable[[], None],
    on_clear: Callable[[], None],
) -> None:
    """Search, sort order and chips above the cards.

    ``view`` is changed in place and ``on_change`` is called after every
    change. ``on_clear`` is called when the person asks for every filter to be
    switched off; the bar is then drawn again by the caller.
    """
    from nicegui import ui

    def changed() -> None:
        """Pass a change on; clearing is only offered while a filter is on."""
        clear.set_enabled(view.filtering)
        on_change()

    def set_text(event: Any) -> None:
        view.text = event.value or ""
        changed()

    def show_order() -> None:
        """Say on the button which way the cards run right now."""
        arrow = "arrow_downward" if view.largest_first else "arrow_upward"
        order.set_text(t(view.order))
        order.props(f"icon={arrow}")
        named(order, t("Order: {order}. Click to turn", order=t(view.order)))

    def set_sort(event: Any) -> None:
        view.sort, view.reverse = event.value, False
        show_order()
        changed()

    def turn() -> None:
        view.reverse = not view.reverse
        show_order()
        changed()

    with ui.column().classes("w-full gap-2"):
        with ui.row().classes("w-full items-center gap-3"):
            search = ui.input(placeholder=t("Search cards"), value=view.text)
            search.props("outlined dense clearable debounce=250").style("width: 280px")
            named(search, t("Search cards")).on_value_change(set_text)
            with search.add_slot("prepend"):
                ui.icon("search", size="18px")
            ui.select(
                {key: t(sort.label) for key, sort in SORTS.items()},
                value=view.sort,
                label=t("Sort by"),
                on_change=set_sort,
            ).props("outlined dense options-dense").style("width: 210px")
            order = ui.button(on_click=turn).props("outline no-caps")
            order.tooltip(t("Click to turn the order round"))
            show_order()
            ui.space()
            clear = ui.button(
                t("Clear filters"), icon="filter_alt_off", on_click=on_clear
            )
            clear.props("flat dense no-caps").classes("s-muted")
            clear.set_enabled(view.filtering)
        statuses = {key: t(label) for key, label in STATUSES.items()}
        marks = {key: t(label) for key, label in MARKS.items()}
        rows = (
            (
                t("Result"),
                chips_to_show(statuses, counts.statuses, view.statuses),
                view.statuses,
            ),
            (t("Show"), chips_to_show(marks, counts.marks, view.marks), view.marks),
        )
        for title, chips, chosen in rows:
            chip_row(title, chips, chosen, changed)
        names = sorted({*counts.tags, *view.tags}, key=str.casefold)
        tags = chips_to_show({name: name for name in names}, counts.tags, view.tags)
        chip_row(t("Tags"), tags, view.tags, changed)
