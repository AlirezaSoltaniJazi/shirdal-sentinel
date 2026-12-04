"""Recording a flow in an app: what a person does through the Inspector, as
the steps of a card.

Every tap, typed text, swipe and key that goes to the device is written down
with the locators of the element it touched, so the card replays without
Claude. The rules that tidy a recording are the ones a recording in a browser
has: the tap that only put the cursor in a field is dropped, Enter after
typing becomes part of that step, and a password is not kept.
"""

from dataclasses import dataclass, field
from typing import Any

from sentinel.inspector import TAP, TYPE, Picked, step_for
from sentinel.models import AppConfig, Card, Step, StepType, Verb
from sentinel.platforms import Platform
from sentinel.recording import PASSWORD_COLUMN
from sentinel.secrets import variable_for

NO_ELEMENT = "A tap where no element was could not be kept."
NO_FIELD = "A text was typed while no field was known to hold the cursor."
_TAPPED, _TYPED = "tapped", "typed"


def _same(first: Picked | None, second: Picked | None) -> bool:
    """True for one element seen twice: its first locator finds it both times."""
    if first is None or second is None:
        return False
    if not first.locators or not second.locators:
        return False
    return first.locators[0] == second.locators[0]


def is_secret(picked: Picked) -> bool:
    """True for a field whose text is not shown, such as a password."""
    return "password" in dict(picked.facts).get("Is", "")


@dataclass
class Flow:
    """A recording as it grows: the steps so far, and what could not be kept."""

    platform: Platform
    app: str = ""  # the app that was on the screen when the recording began
    steps: list[Step] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    # Names the steps use for something typed that must not be saved.
    secrets: list[str] = field(default_factory=list)
    # What the last step did, and to which element: a text that is typed
    # next goes to that element.
    _last: tuple[str, Picked] | None = None

    def _note(self, text: str) -> None:
        if text not in self.notes:
            self.notes.append(text)

    def tapped(self, picked: Picked | None) -> bool:
        """A tap on an element. False when no step could be made of it."""
        self._last = None
        if picked is None or not picked.locators:
            self._note(NO_ELEMENT)
            return False
        self.steps.append(step_for(picked, TAP))
        self._last = (_TAPPED, picked)
        return True

    def typed(self, text: str, focused: Picked | None = None) -> bool:
        """A text typed into the field that was just tapped or typed into;
        with neither, into ``focused``, the field the device says has the
        cursor. False when no step could be made of it."""
        how, field_ = self._last or ("", focused)
        if field_ is None or not field_.locators:
            self._note(NO_FIELD)
            return False
        if is_secret(field_):
            if PASSWORD_COLUMN not in self.secrets:
                self.secrets.append(PASSWORD_COLUMN)
            text = f"{{{{{PASSWORD_COLUMN}}}}}"
        if how == _TYPED and self.steps:
            # More typed into the same field is more of the same step.
            step = self.steps[-1]
            if not is_secret(field_):
                text = str(step.options.get("value", "")) + text
            self.steps[-1] = step_for(field_, TYPE, text)
        else:
            if how == _TAPPED and self.steps:
                self.steps.pop()  # the tap that only put the cursor in the field
            self.steps.append(step_for(field_, TYPE, text))
        self._last = (_TYPED, field_)
        return True

    def key(self, name: str) -> None:
        """A key of the device. Enter after typing sends what was typed."""
        if name == "enter" and self._last is not None and self._last[0] == _TYPED:
            step = self.steps[-1]
            step.options["submit"] = True
            step.text += ", then press Enter"
        else:
            options: dict[str, Any] = {"verb": Verb.PRESS.value, "value": name}
            self.steps.append(
                Step(type=StepType.ACTION, text=f"press {name}", options=options)
            )
        self._last = None

    def swiped(self, direction: str) -> None:
        """A finger dragged over the screen."""
        options: dict[str, Any] = {"verb": Verb.SWIPE.value, "value": direction}
        self.steps.append(
            Step(type=StepType.ACTION, text=f"swipe {direction}", options=options)
        )
        self._last = None

    def checked(self, picked: Picked, use: str, value: str = "") -> None:
        """A check on an element, or another step made by hand while recording.

        Raises:
            ValueError: When no locator finds the element.
        """
        self.steps.append(step_for(picked, use, value))
        self._last = None

    def remove(self, index: int) -> None:
        """Take one step out again."""
        if 0 <= index < len(self.steps):
            del self.steps[index]
            self._last = None

    def card(self, name: str) -> Card:
        """A card holding the recording, for the app it was made in.

        A password that was typed becomes a secret of the card, named after
        the card.
        """
        card = Card(
            name=name.strip(), platform=self.platform, app=AppConfig(id=self.app)
        )
        card.steps = list(self.steps)
        card.description = "Recorded on a device."
        notes = list(self.notes)
        for secret in self.secrets:
            variable = variable_for(card.name, secret)
            card.secrets[secret] = variable
            notes.append(
                f"The {secret} you typed was not saved. The step uses "
                f"{{{{{secret}}}}}, a secret read from the environment variable "
                f"{variable}: set it before you run the card. Card settings shows "
                "the card's secrets."
            )
        if notes:
            card.description += "\n" + "\n".join(notes)
        return card
