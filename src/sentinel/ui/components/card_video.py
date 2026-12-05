"""The card's own choice about recording a video of its runs."""

from collections.abc import Callable
from typing import TYPE_CHECKING

from sentinel.models import SessionConfig
from sentinel.i18n import t

if TYPE_CHECKING:
    from nicegui import ui

_FOLLOW, _ALWAYS, _NEVER = "settings", "always", "never"
_CHOICES: dict[str, bool | None] = {_FOLLOW: None, _ALWAYS: True, _NEVER: False}


def video_choices(default: bool) -> dict[str, str]:
    """The three choices in words; ``default`` is the project setting."""
    return {
        _FOLLOW: t("As in Settings (on)") if default else t("As in Settings (off)"),
        _ALWAYS: t("Always record"),
        _NEVER: t("Never record"),
    }


def video_key(value: bool | None) -> str:
    """The choice that stands for a card's ``session.video`` value."""
    return next(key for key, kept in _CHOICES.items() if kept is value)


def video_select(session: Callable[[], SessionConfig], default: bool) -> "ui.select":
    """A select for the card's video recording.

    ``session`` returns the session settings of the card as it is right now: a
    run replaces the card object, and the choice must land on the new one.
    """
    from nicegui import ui

    select = ui.select(
        video_choices(default),
        value=video_key(session().video),
        label=t("Video recording"),
    ).props("outlined dense")
    select.on_value_change(
        lambda event: setattr(session(), "video", _CHOICES[event.value])
    )
    select.tooltip(
        t(
            "A video of the whole run, shown on the run's page. This card can "
            "follow the Settings page or decide for itself."
        )
    )
    return select
