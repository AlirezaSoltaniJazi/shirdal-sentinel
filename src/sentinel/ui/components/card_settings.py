"""The settings of one card: where it starts, its browser, what it checks."""

from collections.abc import Callable
from typing import Any

from sentinel.config import BROWSERS, DEVICES, NETWORKS, Settings
from sentinel.models import AppConfig, Card
from sentinel.platforms import Platform
from sentinel.profiles import find_profile, list_profiles
from sentinel.secrets import read_source
from sentinel.ui.board_tabs import group_names
from sentinel.ui.components.accessibility_form import accessibility_watch
from sentinel.ui.components.card_place import group_input, permanent_switch
from sentinel.ui.components.card_video import video_select
from sentinel.ui.components.localization_form import localization_form
from sentinel.ui.components.secrets_form import secrets_form
from sentinel.ui.services import get_cards, get_settings
from sentinel.variables import open_store
from sentinel.i18n import later, t

_HEADED, _HEADLESS = "headed", "headless"
_AS_SETTINGS = ""  # the choice that leaves a setting to the Settings page


def device_choices() -> dict[str, str]:
    """Every device with its kind and size, for a select."""
    kinds = {"desktop": t("Desktop"), "phone": t("Phone"), "tablet": t("Tablet")}
    return {
        key: f"{kinds[device.kind]} · {t(device.label)}"
        + (f" ({device.width} × {device.height})" if device.width else "")
        for key, device in DEVICES.items()
    }


def own_or_settings(choices: dict[str, str], default: str) -> dict[str, str]:
    """The choices of a setting a card may take over, led by "as in Settings"."""
    used = choices.get(default, default)
    return {_AS_SETTINGS: t("As in Settings ({used})", used=used)} | choices


def parse_wait(text: Any) -> float | None:
    """Seconds typed into the waiting time; None for nothing or nonsense."""
    try:
        seconds = float(text)
    except TypeError, ValueError:
        return None
    return seconds if 0 < seconds <= 3600 else None


def _browser_fields(card: Callable[[], Card], settings: Settings) -> None:
    """What the card's browser is and pretends to be; each can follow Settings."""
    from nicegui import ui

    session = card().session
    project = settings.browser

    def own(name: str) -> Callable[[Any], None]:
        return lambda event: setattr(card().session, name, event.value or None)

    browsers = {key: info.label for key, info in BROWSERS.items()}
    ui.select(
        own_or_settings(browsers, project.name),
        value=session.browser or _AS_SETTINGS,
        label=t("Browser"),
        on_change=own("browser"),
    ).props("outlined dense options-dense").tooltip(
        t(
            "Chrome, Edge and their Beta versions must be installed on this computer. "
            "Safari stands for WebKit, the engine of Safari."
        )
    )
    ui.select(
        own_or_settings(device_choices(), project.device),
        value=session.device or _AS_SETTINGS,
        label=t("Device (responsive mode)"),
        with_input=True,
        on_change=own("device"),
    ).props("outlined dense options-dense").tooltip(
        t("A phone or tablet also gets its user agent, pixel density and touch input.")
    )
    networks = {key: t(info.label) for key, info in NETWORKS.items()}
    ui.select(
        own_or_settings(networks, project.network),
        value=session.network or _AS_SETTINGS,
        label=t("Internet connection"),
        on_change=own("network"),
    ).props("outlined dense options-dense").tooltip(
        t(
            "Offline works in every browser. Weak and medium slow the connection "
            "down, which only Chrome, Edge and Chromium can do."
        )
    )
    _wait_field(
        card,
        settings,
        t("Implicit wait: every step waits for its element up to"),
        t(
            "How long a step looks for its element, or waits for a check to hold, "
            "before it fails. A single step can have a time of its own under Details."
        ),
    )
    agent = ui.input(
        t("User agent"),
        value=session.user_agent,
        placeholder=t("The browser's own"),
        on_change=lambda event: setattr(
            card().session, "user_agent", (event.value or "").strip()
        ),
    ).props("outlined dense clearable")
    agent.tooltip(
        t(
            "What the browser tells a site it is. Leave empty unless a site must "
            "see a particular browser."
        )
    )


def _wait_field(
    card: Callable[[], Card], settings: Settings, label: str, tooltip: str
) -> None:
    """How long the steps of this card wait; empty for the project's time."""
    from nicegui import ui

    wait = ui.number(
        label,
        value=card().session.wait,
        min=0.5,
        max=3600,
        suffix="s",
        placeholder=t(
            "As in Settings ({value} s)",
            value=f"{settings.browser.timeout_ms / 1000:g}",
        ),
        on_change=lambda event: setattr(
            card().session, "wait", parse_wait(event.value)
        ),
    ).props("outlined dense clearable")
    wait.tooltip(tooltip)


# What the fields of a card's app are called on each kind of device.
APP_WORDS: dict[Platform, dict[str, str]] = {
    Platform.ANDROID: {
        "id": later("App: its package name"),
        "id_tip": later(
            "The name Android knows the app by, such as com.example.shop. "
            "The run opens this app on the device before the first step."
        ),
        "file": "builds/shop.apk",
        "file_tip": later(
            "An .apk file, as a path from the project's folder. Leave "
            "empty when the app is on the device already."
        ),
        "device": later("The one that is connected"),
        "device_tip": later(
            "The serial number 'adb devices' lists, such as "
            "emulator-5554. Empty: as the Settings page says, or the one device "
            "that is connected."
        ),
    },
    Platform.IOS: {
        "id": later("App: its bundle id"),
        "id_tip": later(
            "The name iOS knows the app by, such as com.example.shop. The "
            "run opens this app on the simulator before the first step."
        ),
        "file": "builds/Shop.app",
        "file_tip": later(
            "An .app folder built for the simulator, or a .zip or .ipa "
            "of one, as a path from the project's folder. Leave empty when the app "
            "is on the device already."
        ),
        "device": later("The simulator that is running"),
        "device_tip": later(
            "The id 'xcrun simctl list devices' gives, a long row of "
            "letters and digits. Empty: as the Settings page says, or the "
            "simulator that is running."
        ),
    },
}


def set_app(card: Card, name: str, value: Any) -> None:
    """Change one thing about the app a card tests, making the entry if needed."""
    app = card.app or AppConfig()
    setattr(app, name, value.strip() if isinstance(value, str) else bool(value))
    card.app = app


def _app_fields(
    card: Callable[[], Card], settings: Settings, with_video: bool = False
) -> None:
    """The app a card tests on a device, and the device.

    ``with_video`` adds the card's choice about a video of its runs, for a
    card that has no browser fields to carry it.
    """
    from nicegui import ui

    app = card().app or AppConfig()
    ios = Platform.IOS in card().device_platforms()
    words = APP_WORDS[Platform.IOS if ios else Platform.ANDROID]
    usual = settings.mobile.ios_device if ios else settings.mobile.device

    def own(name: str) -> Callable[[Any], None]:
        return lambda event: set_app(card(), name, event.value or "")

    ui.input(t(words["id"]), value=app.id, on_change=own("id")).props(
        "outlined dense"
    ).tooltip(t(words["id_tip"]))
    ui.input(
        t("App file to install first (optional)"),
        value=app.file,
        placeholder=words["file"],
        on_change=own("file"),
    ).props("outlined dense clearable").tooltip(t(words["file_tip"]))
    ui.input(
        t("Device (optional)"),
        value=app.device,
        placeholder=usual or t(words["device"]),
        on_change=own("device"),
    ).props("outlined dense clearable").tooltip(t(words["device_tip"]))
    ui.switch(
        t("Clear the app's data before every run"),
        value=app.clear,
        on_change=lambda event: set_app(card(), "clear", bool(event.value)),
    ).tooltip(
        t(
            "The app then starts as it does after it was installed: signed out, "
            "with nothing remembered."
        )
    )
    if with_video:
        video_select(lambda: card().session, settings.capture.video)


def _session_fields(card: Callable[[], Card], settings: Settings) -> None:
    """The window, and whether the browser remembers anything between runs."""
    from nicegui import ui

    session = card().session
    profiles = {saved.id: saved.name for saved in list_profiles(settings)}
    current = session.profile
    found = find_profile(settings, current) if current else None
    if current and found is None:
        profiles[current] = t("{name} (not found)", name=current)
    window = ui.select(
        {
            _HEADED: t("Visible window (headed)"),
            _HEADLESS: t("Hidden (headless)"),
        },
        value=_HEADLESS if session.headless else _HEADED,
        label=t("Browser window"),
        on_change=lambda event: setattr(
            card().session, "headless", event.value == _HEADLESS
        ),
    ).props("outlined dense")
    window.tooltip(
        t(
            "Headed shows the browser while the card runs. Headless is "
            "faster, but some sites refuse it."
        )
    )
    video_select(lambda: card().session, settings.capture.video)
    mode = ui.select(
        {
            "clean": t("Clean session (nothing remembered)"),
            "profile": t("Saved profile"),
        },
        value=session.mode,
        label=t("Browser session"),
        on_change=lambda event: setattr(card().session, "mode", event.value),
    ).props("outlined dense")
    profile = ui.select(
        profiles,
        value=found.id if found else current,
        label=t("Profile"),
        on_change=lambda event: setattr(card().session, "profile", event.value or None),
    ).props("outlined dense")
    profile.bind_visibility_from(mode, "value", lambda value: value == "profile")
    profile.tooltip(t("Create and sign in to profiles on the Profiles page"))


def card_settings(
    card: Callable[[], Card],
    free: bool,
    set_permanent: Callable[[bool], bool],
    secrets_changed: Callable[[], None],
) -> None:
    """Start URL, tags, group, browser, session, secrets, and what the card checks.

    ``card`` returns the card as it is at that moment: a run replaces the card
    object when it reloads the card, and a control still holding the old one
    would change a card nobody saves or runs. ``secrets_changed`` is called
    when a secret is added or removed.

    A card that only calls an API has no browser, so everything that is about
    one is left out: the window, the session, the device, and the scans of
    pages for accessibility and localization.
    """
    from nicegui import ui

    start = card()
    settings = get_settings()
    browser = start.uses_browser()
    device = start.uses_device()
    api = not browser and not device

    def set_tags(event: Any) -> None:
        typed = (event.value or "").split(",")
        card().tags = [tag.strip() for tag in typed if tag.strip()]

    with ui.expansion(t("Card settings"), icon="tune").classes("w-full").props("dense"):
        with ui.grid().classes("w-full gap-4 grid-cols-1 md:grid-cols-2 pt-2"):
            if device:
                _app_fields(card, settings, with_video=not browser)
            url = ui.input(
                t("Start URL") if browser else t("Address of the API"),
                value=start.start_url,
                on_change=lambda event: setattr(
                    card(), "start_url", (event.value or "").strip()
                ),
            ).props("outlined dense")
            url.tooltip(
                t("A request whose address is a path, such as /orders, is added to it")
                if api
                else t(
                    "Used when a Navigate step in the browser names no address, "
                    "and for a request whose address is a path"
                )
            )
            ui.input(
                t("Tags (comma separated)"),
                value=", ".join(start.tags),
                on_change=set_tags,
            ).props("outlined dense")
            group_input(
                start.group,
                group_names(get_cards().list()),
                lambda value: setattr(card(), "group", value),
            )
            permanent_switch(get_cards().is_permanent(start.id), set_permanent)
            if browser:
                _session_fields(card, settings)
            elif device:
                _wait_field(
                    card,
                    settings,
                    t("Every step waits for its element up to"),
                    t(
                        "How long a step looks for its element on the screen before "
                        "it fails. A single step can have a time of its own under "
                        "Details."
                    ),
                )
            else:
                _wait_field(
                    card,
                    settings,
                    t("Every request waits for its answer up to"),
                    t(
                        "How long a request waits before it fails. A single step "
                        "can have a time of its own under Details."
                    ),
                )
        if browser:
            ui.label(t("Browser for this card")).classes("text-sm font-medium pt-4")
            with ui.grid().classes("w-full gap-4 grid-cols-1 md:grid-cols-2"):
                _browser_fields(card, settings)
        secrets_form(
            card,
            lambda: read_source(
                settings.root, open_store(settings), offered=settings.environments
            ),
            secrets_changed,
        )
        if browser:
            accessibility_watch(card)
            localization_form(card)
        if not free:
            description = ui.textarea(
                t("Description"),
                value=start.description,
                on_change=lambda event: setattr(
                    card(), "description", event.value or ""
                ),
            )
            description.props("outlined dense autogrow").classes("w-full pt-4")
