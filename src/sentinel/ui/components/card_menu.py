"""The three-dot menu of a card on the board: group, tags and delete."""

from collections.abc import Callable

from sentinel.models import Card
from sentinel.ui.board_tabs import clean_tags
from sentinel.ui.components.card_place import group_input
from sentinel.ui.components.confirm import confirm
from sentinel.ui.run_control import ACTIVE
from sentinel.ui.services import get_cards, get_favorites


async def _ask_group(card: Card, groups: list[str]) -> str | None:
    """Ask which group the card goes into; None when the dialog is cancelled."""
    from nicegui import ui

    with ui.dialog() as dialog, ui.card().classes("p-6 gap-4").style("width: 420px"):
        ui.label(f"Group of '{card.name}'").classes("text-lg font-semibold s-wrap")
        box = group_input(card.group, groups, lambda value: None).classes("w-full")
        box.props("autofocus")
        if groups:
            ui.label("Pick one, or type a new name above.").classes("text-xs s-muted")
            with ui.row().classes("gap-2"):
                for name in groups:
                    ui.chip(
                        name,
                        icon="folder",
                        on_click=lambda name=name: box.set_value(name),
                    ).props("outline clickable")

        def done() -> None:
            dialog.submit((box.value or "").strip())

        box.on("keydown.enter", done)
        with ui.row().classes("w-full justify-end gap-2"):
            ui.button("Cancel", on_click=lambda: dialog.submit(None)).props("flat")
            ui.button("Save", on_click=done).props("unelevated")
    return await dialog


async def _ask_tags(card: Card, known: list[str]) -> list[str] | None:
    """Ask for the card's tags; None when the dialog is cancelled."""
    from nicegui import ui

    with ui.dialog() as dialog, ui.card().classes("p-6 gap-4").style("width: 460px"):
        ui.label(f"Tags of '{card.name}'").classes("text-lg font-semibold s-wrap")
        picker = ui.select(
            sorted({*known, *card.tags}, key=lambda tag: (tag.casefold(), tag)),
            value=list(card.tags),
            label="Tags",
            multiple=True,
            with_input=True,
            new_value_mode="add-unique",
        )
        picker.props("outlined use-chips autofocus").classes("w-full")
        ui.label(
            "Pick tags from the list. For a new one, type it and press Enter. "
            "Click the x on a tag to remove it."
        ).classes("text-xs s-muted")
        with ui.row().classes("w-full justify-end gap-2"):
            ui.button("Cancel", on_click=lambda: dialog.submit(None)).props("flat")
            ui.button(
                "Save", on_click=lambda: dialog.submit(clean_tags(picker.value or []))
            ).props("unelevated")
    return await dialog


def card_menu(
    card: Card, groups: list[str], tags: list[str], on_change: Callable[[], None]
) -> None:
    """The three-dot button of a card tile, with what can be done to the card.

    ``on_change`` is called after the card was changed or deleted, so the board
    can be drawn again.
    """
    from nicegui import ui

    def change(edit: Callable[[Card], None], done: str) -> None:
        """Apply one change to the card as it is on disk now, and save it."""
        running = ACTIVE.get(card.id)
        if running is not None and not running.finished:
            ui.notify("Wait until the run of this card has finished", type="warning")
            return
        loaded = get_cards().get(card.id)
        if loaded.card is None:
            ui.notify(loaded.error or "The card is gone", type="negative")
        else:
            edit(loaded.card)
            get_cards().save(loaded.card)
            ui.notify(done, type="positive", timeout=1500)
        on_change()

    async def set_group() -> None:
        name = await _ask_group(card, groups)
        if name is not None and name != card.group:
            note = f"Added to {name}" if name else "Removed from its group"
            change(lambda found: setattr(found, "group", name), note)

    def leave_group() -> None:
        change(lambda found: setattr(found, "group", ""), f"Removed from {card.group}")

    async def set_tags() -> None:
        chosen = await _ask_tags(card, tags)
        if chosen is not None and chosen != card.tags:
            change(lambda found: setattr(found, "tags", chosen), "Tags saved")

    async def delete() -> None:
        running = ACTIVE.get(card.id)
        if running is not None and not running.finished:
            ui.notify("Wait until the run of this card has finished", type="warning")
            return
        if await confirm(
            f"Delete '{card.name}'?",
            "The card file is removed. Past runs stay in the history.",
        ):
            get_cards().delete(card.id)
            get_favorites().discard(card.id)
            on_change()

    more = ui.button(icon="more_vert").props("flat round dense size=sm color=grey")
    # The click opens the menu and goes no further, so the card stays closed.
    more.props('aria-label="Card actions"').on("click.stop", lambda: None)
    with more, ui.menu():
        ui.menu_item(
            "Move to another group…" if card.group else "Add to group…",
            on_click=set_group,
        )
        if card.group:
            ui.menu_item("Remove from group", on_click=leave_group)
        ui.menu_item("Add or remove tags…", on_click=set_tags)
        ui.separator()
        ui.menu_item("Delete card", on_click=delete).classes("text-negative")
