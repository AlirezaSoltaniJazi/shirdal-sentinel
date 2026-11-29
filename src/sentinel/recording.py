"""Turning a flow recorded in the browser into the steps of a card.

The recording is the file Playwright's recorder writes: one JSON object per
line, one per thing the person did. Every action becomes a hand-written step
with its own locator, so the card replays without Claude.
"""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sentinel.models import Card, SessionConfig, Step, StepType
from sentinel.secrets import variable_for

_ENTER_FRAME = " >> internal:control=enter-frame >> "
# How the recorder names a way of finding an element, and Sentinel's name for it.
_STRATEGIES: dict[str, str] = {
    "role": "role",
    "label": "label",
    "placeholder": "placeholder",
    "alt": "alt",
    "title": "title",
    "text": "text",
    "test-id": "test_id",
}
_PICKS: dict[str, int] = {"first": 0, "last": -1}
_ENGINE = re.compile(r"^(?:[a-z_:-]+=|//|\.\.)")  # a selector part that is not CSS
_SECRET = re.compile(r"passw|kennwort|secret", re.IGNORECASE)
_MODIFIERS: tuple[tuple[int, str], ...] = (
    (1, "Alt"),
    (2, "Control"),
    (4, "Meta"),
    (8, "Shift"),
)
PASSWORD_COLUMN = "password"


@dataclass
class Recording:
    """The steps made from a recorded flow, and what the person should know."""

    steps: list[Step] = field(default_factory=list)
    start_url: str = ""
    notes: list[str] = field(default_factory=list)
    # Names the steps use for something typed that must not be saved.
    secrets: list[str] = field(default_factory=list)


def read_actions(path: Path) -> list[dict[str, Any]]:
    """The recorded actions in a recorder file, in the order they were done.

    Lines that are not an action, such as the first one with the browser's
    settings, are left out, and so is a last line that was cut off.
    """
    actions = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    for line in lines:
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict) and isinstance(entry.get("name"), str):
            actions.append(entry)
    return actions


def _parts(locator: dict[str, Any] | None) -> list[dict[str, Any]]:
    """A recorded locator as a list: the element last, what it is inside first."""
    found = []
    while isinstance(locator, dict):
        found.append(locator)
        locator = locator.get("next")
    return found


def _is_frame_hop(part: dict[str, Any]) -> bool:
    return part.get("kind") in ("frame", "frame-locator")


def _without_frames(parts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The parts that find the element itself, after the frames it sits in."""
    last_hop = max(
        (index for index, part in enumerate(parts) if _is_frame_hop(part)), default=-1
    )
    return parts[last_hop + 1 :]


def _native(part: dict[str, Any]) -> dict[str, Any] | None:
    """One recorded part as a Sentinel locator, or None when it has no equal."""
    kind, body = part.get("kind"), part.get("body")
    options = part.get("options") or {}
    if not isinstance(body, str) or not body:
        return None
    if kind == "default":
        if options:  # a filter, such as "has text"
            return None
        if body.startswith(("xpath=", "//", "..")):
            return {"strategy": "xpath", "value": body.removeprefix("xpath=")}
        return {"strategy": "css", "value": body.removeprefix("css=")}
    if kind not in _STRATEGIES:
        return None
    found: dict[str, Any] = {"strategy": _STRATEGIES[kind], "value": body}
    if kind == "role":
        extra = {
            item.get("name"): item.get("value") for item in options.get("attrs", [])
        }
        level = extra.pop("level", None)
        if extra:  # a state such as "checked", which a Sentinel locator cannot say
            return None
        if isinstance(options.get("name"), str):
            found["name"] = options["name"]
            found["exact"] = bool(options.get("exact"))
        elif "name" in options:
            return None  # a name given as a pattern
        if level is not None:
            found["level"] = int(level)
    elif kind != "test-id":
        found["exact"] = bool(options.get("exact"))
    return found


def _locator(action: dict[str, Any]) -> dict[str, Any] | None:
    """The hand-written locator for a recorded action; None when it has none.

    One recorded part, with frames around it and a pick such as "the second"
    after it, becomes a plain Sentinel locator. Anything longer, such as "the
    button in the row Beta", is kept as the selector the recorder used.
    """
    selector = action.get("selector")
    if not isinstance(selector, str) or not selector:
        return None
    *frames, rest = selector.split(_ENTER_FRAME)
    if any(_ENGINE.match(frame) for frame in frames):
        return None  # a frame found by something other than CSS
    core = _without_frames(_parts(action.get("locator")))
    pick: int | None = None
    if len(core) == 2 and core[1].get("kind") in ("nth", *_PICKS):
        kind = core[1]["kind"]
        try:
            pick = _PICKS[kind] if kind in _PICKS else int(core[1].get("body", ""))
        except ValueError:
            pick = None
        core = core[:1] if pick is not None else core
    found = _native(core[0]) if len(core) == 1 else None
    if found is None:
        chain = f"html >> {rest}" if _ENGINE.match(rest) else rest
        found = {"strategy": "css", "value": chain}
    elif pick is not None:
        found["nth"] = pick
    if frames:
        found["frame"] = frames
    return found


def _part_words(part: dict[str, Any]) -> str:
    kind, body = part.get("kind"), part.get("body")
    options = part.get("options") or {}
    name = options.get("name")
    if kind == "role":
        return (
            f'the "{name}" {body}' if isinstance(name, str) and name else f"the {body}"
        )
    words = {
        "label": f'the field labelled "{body}"',
        "placeholder": f'the field with the placeholder "{body}"',
        "text": f'the text "{body}"',
        "alt": f'the image "{body}"',
        "title": f'the element titled "{body}"',
        "test-id": f'the element with the test id "{body}"',
    }.get(str(kind), f"the element {body}")
    has_text = options.get("hasText")
    return f'{words} containing "{has_text}"' if isinstance(has_text, str) else words


def _words(action: dict[str, Any]) -> str:
    """What a recorded locator points at, in words, for the step's text."""
    phrases: list[str] = []
    for part in _without_frames(_parts(action.get("locator"))):
        kind = part.get("kind")
        if kind == "nth" and str(part.get("body", "")).isdigit():
            note = f" (number {int(part['body']) + 1})"
        elif kind in _PICKS:
            note = f" (the {kind} one)"
        elif kind in ("has-text", "has-not-text"):
            without = "not " if kind == "has-not-text" else ""
            note = f' {without}containing "{part.get("body")}"'
        else:
            phrases.append(_part_words(part))
            continue
        if phrases:
            phrases[-1] += note
    # The element itself comes first, then what it is inside.
    return " in ".join(reversed(phrases)) or "the element"


def _key(action: dict[str, Any]) -> str:
    """The key of a recorded key press, with the modifier keys held down."""
    held = [name for bit, name in _MODIFIERS if int(action.get("modifiers") or 0) & bit]
    return "+".join([*held, str(action.get("key") or "Enter")])


def _same_element(first: dict[str, Any], second: dict[str, Any]) -> bool:
    return (
        first.get("selector") == second.get("selector")
        and first.get("pageGuid") == second.get("pageGuid")
        and first.get("selector") is not None
    )


def _step(kind: StepType, text: str, options: dict[str, Any]) -> Step:
    return Step(type=kind, text=text, options=options)


class _Converter:
    """Walks the recorded actions and builds the steps."""

    def __init__(self, actions: list[dict[str, Any]]) -> None:
        self._actions = actions
        self.result = Recording()
        self._page = next(
            (action.get("pageGuid") for action in actions if action.get("pageGuid")),
            None,
        )
        self._left_out: dict[str, int] = {}

    def convert(self) -> Recording:
        """Every action in turn; the notes say what could not be kept."""
        index = 0
        while index < len(self._actions):
            index += self._take(index)
        for reason, count in self._left_out.items():
            times = f"{count} action{'s' if count != 1 else ''}"
            self.result.notes.append(f"{times} left out: {reason}.")
        return self.result

    def _skip(self, reason: str) -> int:
        self._left_out[reason] = self._left_out.get(reason, 0) + 1
        return 1

    def _next(self, index: int) -> dict[str, Any]:
        return self._actions[index + 1] if index + 1 < len(self._actions) else {}

    def _take(self, index: int) -> int:
        """Turn the action at ``index`` into a step; returns how many it used up."""
        action = self._actions[index]
        name = action["name"]
        if name in ("openPage", "closePage"):
            return self._open(action) if name == "openPage" else 1
        if action.get("pageGuid") != self._page:
            return self._skip(
                "done in another tab or window, which a card cannot follow"
            )
        if name == "navigate":
            return self._open(action)
        locator = _locator(action)
        if locator is None:
            return self._skip("the recorder gave no way to find the element again")
        if name.startswith("assert"):
            return self._check(action, locator)
        return self._act(index, action, locator)

    def _open(self, action: dict[str, Any]) -> int:
        url = str(action.get("url") or "")
        if not url or url in ("about:blank", "chrome://newtab/"):
            return 1
        if action.get("pageGuid") != self._page:
            return self._skip(
                "done in another tab or window, which a card cannot follow"
            )
        if not self.result.start_url:
            self.result.start_url = url
        self.result.steps.append(_step(StepType.NAVIGATE, f"open {url}", {"url": url}))
        return 1

    def _act(self, index: int, action: dict[str, Any], locator: dict[str, Any]) -> int:
        name, what = action["name"], _words(action)
        following = self._next(index)
        options: dict[str, Any] = {"verb": name, "locator": locator}
        used = 1
        if name == "click":
            if following.get("name") in ("fill", "select") and _same_element(
                action, following
            ):
                return 1  # only the click that put the cursor in the field
            double = action.get("clickCount") == 2
            options["verb"] = "double_click" if double else "click"
            text = f"{'double-click' if double else 'click'} {what}"
        elif name == "fill":
            value = self._typed(action, what)
            options["value"] = value
            text = f'type "{value}" into {what}'
            if following.get("name") == "press" and _key(following) == "Enter":
                if _same_element(action, following):
                    options["submit"] = True
                    text += ", then press Enter"
                    used = 2
        elif name == "press":
            options["value"] = _key(action)
            text = f"press {options['value']} on {what}"
        elif name == "select":
            chosen = [str(item) for item in action.get("options") or []]
            if len(chosen) != 1:
                return self._skip("a list where several options were chosen at once")
            options["value"] = chosen[0]
            text = f'choose "{chosen[0]}" in {what}'
        elif name in ("check", "uncheck", "hover"):
            verb = {"check": "tick", "uncheck": "untick", "hover": "hover over"}[name]
            text = f"{verb} {what}"
        else:
            return self._skip(f"'{name}' is something a card cannot do yet")
        self.result.steps.append(_step(StepType.ACTION, text, options))
        return used

    def _typed(self, action: dict[str, Any], what: str) -> str:
        """The text typed into a field; a password is swapped for a placeholder."""
        value = str(action.get("text") or "")
        if not value or not _SECRET.search(f"{what} {action.get('selector')}"):
            return value
        if PASSWORD_COLUMN not in self.result.secrets:
            self.result.secrets.append(PASSWORD_COLUMN)
        return f"{{{{{PASSWORD_COLUMN}}}}}"

    def _check(self, action: dict[str, Any], locator: dict[str, Any]) -> int:
        name, what = action["name"], _words(action)
        options: dict[str, Any] = {"locator": locator}
        if name == "assertVisible":
            options["check"] = "visible"
            text = f"{what} is visible"
        elif name == "assertText":
            whole = not action.get("substring")
            options |= {"check": "text", "expected": str(action.get("text") or "")}
            options["match"] = "equals" if whole else "contains"
            text = f'{what} {"says" if whole else "contains"} "{options["expected"]}"'
        elif name == "assertValue":
            options |= {"check": "value", "expected": str(action.get("value") or "")}
            options["match"] = "equals"
            text = f'{what} has the value "{options["expected"]}"'
        elif name == "assertChecked":
            ticked = bool(action.get("checked"))
            options["check"] = "checked" if ticked else "unchecked"
            text = f"{what} is {'ticked' if ticked else 'not ticked'}"
        else:
            return self._skip("a snapshot check, which a card cannot make yet")
        self.result.steps.append(_step(StepType.ASSERT, text, options))
        return 1


def to_recording(actions: list[dict[str, Any]]) -> Recording:
    """The steps for a list of recorded actions.

    A click that only put the cursor in a field is dropped, and Enter pressed
    in a field that was just filled becomes part of that step.
    """
    return _Converter(actions).convert()


def recorded_card(
    name: str, recording: Recording, session: SessionConfig, group: str = ""
) -> Card:
    """A step card holding a recording, set to run in the session it was made in.

    A password that was typed becomes a secret of the card, named after the
    card; the note about it is added to the recording's notes.
    """
    card = Card(name=name, start_url=recording.start_url, group=group)
    card.session = session.model_copy()
    card.steps = recording.steps
    card.description = "Recorded in the browser."
    for secret in recording.secrets:
        variable = variable_for(name, secret)
        card.secrets[secret] = variable
        recording.notes.append(
            f"The {secret} you typed was not saved. The step uses "
            f"{{{{{secret}}}}}, a secret read from the environment variable "
            f"{variable}: set it before you run the card. Card settings shows "
            "the card's secrets."
        )
    if recording.notes:
        card.description += "\n" + "\n".join(recording.notes)
    return card
