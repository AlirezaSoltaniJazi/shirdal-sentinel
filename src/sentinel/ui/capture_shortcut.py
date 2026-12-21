"""A keyboard shortcut that takes a screenshot from any page of the web app.

The person presses the keys they want once, in a box under Settings › Screen
captures, which shows them as they are held. From then on
those keys, on any page of Sentinel, make the browser ask which screen,
window or tab to capture, and show the picture it took: an area is dragged
on it, or the whole picture is kept. The shortcut is kept for this browser
alone, as a theme is: keyboards and systems differ.

A shortcut is written as the keys held, in a fixed order, then the place of
the key on the keyboard as the browser names it: ``Ctrl+Shift+KeyS``. The
place and not the letter, since Option with S types another letter on a Mac.
"""

import json
import re
from typing import Any

from sentinel.i18n import later, t

STORAGE_KEY = "capture_shortcut"
HELD = ("Ctrl", "Alt", "Shift", "Meta")
CANCELLED = "cancelled"  # the person closed the browser's dialog, or chose nothing
UNSUPPORTED = "unsupported"  # the browser cannot capture the screen
NO_SCREEN = later(
    "This browser cannot capture the screen. Open Sentinel at "
    "http://127.0.0.1 or http://localhost, in a recent Chrome, "
    "Edge, Firefox or Safari."
)
ABOUT = later(
    "Press it on any page of Sentinel to take a screenshot. The browser asks "
    "which screen, window or tab to capture; then drag over the area to keep, "
    "or keep the whole picture. It is kept for this browser alone."
)
_KEY = re.compile(r"^[A-Z][A-Za-z0-9]{1,19}$")
_FUNCTION = re.compile(r"^F\d{1,2}$")  # needs no other key held with it
# Keys that are only held with another, and the two the keyboard needs to
# move about a page and to leave a dialog.
_NEVER = frozenset(
    f"{name}{side}"
    for name in ("Shift", "Control", "Alt", "Meta", "OS")
    for side in ("Left", "Right")
) | {"Escape", "Tab", "CapsLock"}
_ON_A_MAC = {"Ctrl": "Control", "Alt": "Option", "Meta": "Command"}
# The box is read-only, so nothing is typed into it, but it is there to be
# used: it has the whole border of a box that is, and not the dashes of one
# that is not.
_BOX_CSS = """
.s-keys.q-field--readonly .q-field__control:before { border-style: solid; }
.s-keys .q-field__native { font-family: ui-monospace, monospace; cursor: pointer; }
"""


def clean(keys: str) -> str:
    """The shortcut as it is kept, or nothing when ``keys`` is none.

    A letter or a digit alone would be taken away from every box one types
    in: a shortcut is Ctrl, Alt or Meta held with another key, or a function
    key, alone or with Shift.
    """
    *held, key = keys.split("+")
    if len(set(held)) != len(held) or not set(held) <= set(HELD):
        return ""
    if not _KEY.match(key) or key in _NEVER:
        return ""
    if not set(held) - {"Shift"} and not _FUNCTION.match(key):
        return ""
    return "+".join([*(name for name in HELD if name in held), key])


def label(keys: str, mac: bool = False) -> str:
    """A shortcut as a person reads it: ``Ctrl+Shift+S``, and on a Mac the
    names its keyboard has, as in ``Command+Shift+S``."""
    *held, key = keys.split("+")
    if re.fullmatch(r"(Key|Digit).", key):
        key = key[-1]
    return "+".join(
        [*(_ON_A_MAC.get(name, name) if mac else name for name in held), key]
    )


def chosen() -> str:
    """The shortcut this browser chose, or nothing."""
    from nicegui import app

    return clean(str(app.storage.user.get(STORAGE_KEY, "")))


def choose(keys: str) -> bool:
    """Keep a shortcut for this browser, or none when ``keys`` is empty.
    Returns whether it was kept."""
    from nicegui import app

    if keys and clean(keys) != keys:
        return False
    app.storage.user[STORAGE_KEY] = keys
    return True


def words() -> dict[str, str]:
    """What the page says while the area is chosen, in its language."""
    return {
        "title": t("Choose the area to keep"),
        "hint": t(
            "Drag over the area to keep, or press Enter to keep the whole "
            "picture. Esc takes no screenshot."
        ),
        "whole": t("Keep the whole picture"),
        "cancel": t("Cancel"),
    }


def _for_a_script(value: Any) -> str:
    """A value as JavaScript reads it, safe inside a ``<script>``."""
    return json.dumps(value).replace("</", "<\\/")


def listen() -> None:
    """Make the page hear the shortcut. The top bar calls this on every page."""
    from nicegui import ui

    ui.add_body_html(
        '<script src="/assets/capture.js"></script>'
        f"<script>sentinelCapture.listen({_for_a_script(chosen())}, "
        f"{_for_a_script(words())});</script>"
    )
    ui.on(
        "sentinel-shot",
        lambda event: _taken(
            str(event.args.get("name", "")), str(event.args.get("error", ""))
        ),
    )


def _taken(name: str, error: str) -> None:
    """Say what became of a screenshot the shortcut took."""
    from nicegui import ui

    if name:
        ui.notify(t("Saved {name}", name=name), type="positive")
    elif error == UNSUPPORTED:
        ui.notify(t(NO_SCREEN), type="warning", multi_line=True)
    elif error != CANCELLED:
        ui.notify(
            t("The capture was not saved: {problem}", problem=error),
            type="negative",
            multi_line=True,
        )


def _on_a_mac() -> bool:
    """True when the browser of the page being drawn runs on a Mac."""
    from nicegui import ui

    request = ui.context.client.request
    agent = request.headers.get("user-agent", "") if request is not None else ""
    return "Macintosh" in agent or "Mac OS X" in agent


def shortcut_part() -> None:
    """The part of Settings › Screen captures where the shortcut is set: a box
    that shows the keys as they are held, and a button that removes it. A
    shortcut is used at once, with nothing to save.
    """
    from nicegui import ui

    mac = _on_a_mac()
    # After a shortcut is pressed, its keys come up one by one: they are not
    # shown as the start of another until every one of them is up.
    waits = {"for the keys to come up": False}

    def show() -> None:
        keys = chosen()
        box.set_value(label(keys, mac) if keys else "")
        remove.set_visibility(bool(keys))

    def use(keys: str) -> None:
        choose(keys)
        show()
        ui.run_javascript(f"sentinelCapture.listen({_for_a_script(keys)})")

    def pressed(keys: str) -> None:
        waits["for the keys to come up"] = "+" in keys  # some key is held
        if not clean(keys):
            status.set_text(
                t(
                    "A shortcut is Ctrl, Alt or Command held with another key, "
                    "or a function key. Nothing was changed."
                )
            )
            show()
            return
        status.set_text("")
        use(clean(keys))

    def held(names: list[str]) -> None:
        if not names:
            waits["for the keys to come up"] = False
            show()
        elif not waits["for the keys to come up"]:
            box.set_value(label("+".join([*names, "…"]), mac))

    def heard(said: dict[str, Any]) -> None:
        state = said.get("state")
        if state == "start":
            status.set_text(t("Press the keys now. Esc leaves the shortcut as it is."))
        elif state == "end":
            waits["for the keys to come up"] = False
            status.set_text("")
            show()
        elif state == "keys":
            pressed(str(said.get("keys", "")))
        elif state == "held":
            names = str(said.get("held", "")).split("+")
            held([name for name in HELD if name in names])

    ui.add_css(_BOX_CSS)
    ui.label(t("Screenshot shortcut")).classes("text-sm font-medium")
    ui.label(t(ABOUT)).classes("text-sm s-muted -mt-2")
    with ui.row().classes("w-full items-center gap-3"):
        # Read-only: the keys are heard, and nothing is typed into it.
        box = ui.input(t("Click here, then press the keys"))
        box.props("outlined dense readonly").classes("s-keys")
        box.style("width: 320px; max-width: 100%")
        box.on("focus", js_handler="() => sentinelCapture.setting(true)")
        box.on("blur", js_handler="() => sentinelCapture.setting(false)")
        box.on("keydown", js_handler="(event) => sentinelCapture.pressed(event)")
        box.on("keyup", js_handler="(event) => sentinelCapture.released(event)")
        remove = ui.button(
            t("Remove the shortcut"), icon="close", on_click=lambda: use("")
        ).props("flat no-caps")
    status = ui.label("").classes("text-sm").props('aria-live="polite"')
    ui.on("sentinel-keys", lambda event: heard(event.args))
    show()
