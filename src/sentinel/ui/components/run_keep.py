"""What the next run keeps, chosen where the run is started."""

from collections.abc import Callable
from typing import Any

from sentinel.browser_logs import CONSOLE, KEEPS, LOG, NETWORK, NOTHING, VIDEO
from sentinel.config import CaptureSettings
from sentinel.i18n import later, t

STORED = "run_keep"  # where a person's own choice is remembered
# What each thing is called on the button, where there is little room.
SHORT = {
    VIDEO: later("video"),
    NETWORK: later("network log"),
    CONSOLE: later("console"),
    LOG: later("app log"),
}
AS_SETTINGS = later("As the Settings and the card say")


def from_settings(capture: CaptureSettings) -> list[str]:
    """What a run keeps when it is told nothing: what the settings say."""
    usual = {
        VIDEO: capture.video,
        NETWORK: capture.network_log,
        CONSOLE: capture.console_log,
        LOG: capture.device_log,
    }
    return [name for name in KEEPS if usual[name]]


def offered(browser: bool, device: bool) -> list[str]:
    """What a card can keep: the console is a browser's, the app's log a device's."""
    return [
        name
        for name in KEEPS
        if (name != CONSOLE or browser) and (name != LOG or device)
    ]


def keep_flag(chosen: Any) -> str | None:
    """A person's choice as the run is told it; None leaves it to the settings."""
    if not isinstance(chosen, list):
        return None
    kept = [name for name in KEEPS if name in chosen]
    return ",".join(kept) or NOTHING


def keep_label(chosen: Any, of: list[str] | None = None) -> str:
    """The choice in a few words, for the button that opens it: of the things
    ``of``, those a card can keep."""
    if not isinstance(chosen, list):
        return t("Keep: as set")
    kept = [t(SHORT[name]) for name in of or list(KEEPS) if name in chosen]
    return t("Keep: {kept}", kept=", ".join(kept)) if kept else t("Keep: nothing")


def keep_menu(
    capture: CaptureSettings, browser: bool, device: bool
) -> Callable[[], str | None]:
    """A button that opens the choice of what the next run keeps.

    The choice is a person's own and stays for the runs that follow. Returns
    a function that gives it as a run is told it.
    """
    from nicegui import app, ui

    def stored() -> Any:
        return app.storage.user.get(STORED)

    here = offered(browser, device)

    def choose(value: Any) -> None:
        app.storage.user[STORED] = value
        button.set_text(keep_label(value, here))
        boxes.refresh()

    def tick(name: str, on: bool) -> None:
        now = stored()
        kept = set(now if isinstance(now, list) else from_settings(capture))
        kept = kept | {name} if on else kept - {name}
        choose([item for item in KEEPS if item in kept])

    with ui.button(keep_label(stored(), here), icon="inventory_2") as button:
        button.props("flat dense no-caps").classes("s-muted")
        button.tooltip(t("What the next run keeps: video and logs"))
        with ui.menu().props("auto-close=false"), ui.column().classes("p-3 gap-1"):
            ui.label(t("What the next run keeps")).classes("font-semibold text-sm")

            @ui.refreshable
            def boxes() -> None:
                now = stored()
                own = isinstance(now, list)
                ui.switch(
                    t(AS_SETTINGS),
                    value=not own,
                    on_change=lambda event: choose(
                        None if event.value else from_settings(capture)
                    ),
                )
                shown = now if own else from_settings(capture)
                for name in here:
                    box = ui.checkbox(
                        t(KEEPS[name]),
                        value=name in shown,
                        on_change=lambda event, name=name: tick(name, event.value),
                    )
                    box.set_enabled(own)

            boxes()
    return lambda: keep_flag(stored())
