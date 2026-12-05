"""Where a card is kept and filed: its group, and permanent or personal."""

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from sentinel.i18n import later, t

if TYPE_CHECKING:
    from nicegui import ui

PERMANENT_HINT = later(
    "On: the card is saved in the cards folder that is committed, so everyone "
    "on the project gets it. Off: it stays on this computer only."
)


def group_input(
    value: str, groups: list[str], on_change: Callable[[str], None]
) -> "ui.input":
    """A text box for the card's group; existing groups are suggested."""
    from nicegui import ui

    box = ui.input(t("Group (optional)"), value=value, autocomplete=groups)
    box.props("outlined dense")
    box.on_value_change(lambda event: on_change((event.value or "").strip()))
    box.tooltip(t("Cards of one group get their own tab on the board"))
    return box


def permanent_switch(
    value: bool, on_change: Callable[[bool], bool] | None = None
) -> "ui.switch":
    """The switch between a permanent and a personal card.

    ``on_change`` does the move and returns False when it could not, in which
    case the switch goes back to where it was.
    """
    from nicegui import ui

    switch = ui.switch(t("Permanent card"), value=value)
    switch.tooltip(t(PERMANENT_HINT))

    def changed(event: Any) -> None:
        if on_change is not None and not on_change(bool(event.value)):
            switch.set_value(not event.value)

    switch.on_value_change(changed)
    return switch
