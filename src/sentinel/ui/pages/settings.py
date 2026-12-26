"""Settings page: a tab for each section, so none is scrolled to.

How Sentinel looks is kept for the browser and used at once, and so is the
shortcut for a screenshot, under Screen captures. The rest is saved to
pyproject.toml, all of it together.
"""

from collections.abc import Callable
from typing import Any

from nicegui import ui

from sentinel.config import (
    BROWSERS,
    DEFAULT_DEVICE,
    DEFAULT_ENVIRONMENTS,
    DEFAULT_NETWORK,
    DEFAULT_CAPTURES_FOLDER,
    DEVICES,
    IMAGE_FORMATS,
    NETWORKS,
    VIDEO_FORMATS,
    SCREENSHOT_MODES,
    Settings,
    clean_environments,
    save_settings,
)
from sentinel.ui.capture_shortcut import shortcut_part
from sentinel.ui.components.appearance import appearance_card
from sentinel.ui.layout import header, page_body, page_title
from sentinel.ui.services import get_settings
from sentinel.i18n import later, t

# Reads one card's fields; None means a field was left empty.
Reader = Callable[[], dict[str, Any] | None]
_MODELS: dict[str, str] = {
    "": later("Claude CLI default"),
    "haiku": later("Haiku (cheapest)"),
    "sonnet": "Sonnet",
    "opus": "Opus",
}
_EFFORTS: dict[str, str] = {
    "": later("Claude CLI default"),
    "low": later("Low"),
    "medium": later("Medium"),
    "high": later("High"),
}
_KINDS: dict[str, str] = {
    "desktop": later("Desktop"),
    "phone": later("Phone"),
    "tablet": later("Tablet"),
}
# A tab for each section: its name in the address, what it is called, its icon.
TABS: tuple[tuple[str, str, str], ...] = (
    ("appearance", later("Appearance"), "palette"),
    ("browser", later("Browser"), "public"),
    ("device", later("Device"), "devices"),
    ("evidence", later("Evidence"), "fact_check"),
    ("captures", later("Screen captures"), "photo_library"),
    ("claude", later("Claude"), "smart_toy"),
    ("mobile", later("Phones, tablets and emulators"), "smartphone"),
    ("environments", later("Environments"), "dns"),
)
# Kept for the browser and used at once: there is nothing to save.
OWN_TABS = ("appearance",)
# The tabs stand down the side, each name at the start of its line and on as
# many lines as it needs; in a narrow window they stand above the section.
_CSS = """
.s-settings { display: flex; flex-direction: column; gap: 24px; width: 100%; }
@media (min-width: 768px) { .s-settings { flex-direction: row; align-items: flex-start; } }
.s-settings-tabs { flex: none; }
@media (min-width: 768px) { .s-settings-tabs { width: 230px; } }
.s-settings-tabs .q-tab { justify-content: flex-start; min-height: 40px; padding: 4px 12px; }
.s-settings-tabs .q-tab__label { white-space: normal; text-align: start; }
.s-settings-tabs .q-tab { border-radius: 8px; }
.s-settings-tabs .q-tab--active { background: var(--s-tint); color: var(--s-accent); }
.s-settings-tabs .q-tab__indicator { display: none; }
"""


def _translated(choices: dict[str, str]) -> dict[str, str]:
    """Choices with what each is called in the language of the page."""
    return {key: t(label) for key, label in choices.items()}


def _device_options() -> dict[str, str]:
    """Device choices, labelled with their kind and screen size."""
    options = {}
    for key, device in DEVICES.items():
        size = f" ({device.width} × {device.height})" if device.width else ""
        kind = t(_KINDS.get(device.kind, device.kind.capitalize()))
        options[key] = f"{kind} · {t(device.label)}{size}"
    return options


def _section(title: str, note: str) -> None:
    ui.label(title).classes("font-semibold")
    ui.label(note).classes("text-sm s-muted -mt-2")


def _number(label: str, value: float, suffix: str = "", step: float = 1) -> ui.number:
    field = ui.number(label, value=value, step=step, suffix=suffix)
    return field.props("outlined dense")


def _whole(*fields: ui.number) -> bool:
    """True when every number field has a value."""
    return all(field.value is not None for field in fields)


def _browser_card(settings: Settings) -> Reader:
    with ui.card().classes("w-full p-5 gap-4"):
        _section(
            t("Browser"), t("Which browser runs the cards, and which version of it.")
        )
        known = settings.browser.name in BROWSERS
        browser = ui.select(
            {name: info.label for name, info in BROWSERS.items()},
            value=settings.browser.name if known else None,
            label=t("Browser"),
        ).props("outlined dense options-dense")
        browser.style("max-width: 360px")
        note = ui.label().classes("text-xs s-muted -mt-2")

        def show_note() -> None:
            info = BROWSERS.get(browser.value)
            install = f"uv run playwright install {info.install}" if info else ""
            note.text = (
                t(
                    "{note} If it is missing: {install}",
                    note=t(info.note),
                    install=install,
                )
                if info
                else ""
            )

        browser.on_value_change(show_note)
        show_note()
        program = ui.input(
            t("Browser program, for one exact version (optional)"),
            value=settings.browser.executable_path,
            placeholder=t("/path/to/the/browser/program"),
        ).props("outlined dense clearable")
        program.classes("w-full")
        ui.label(
            t(
                "A browser's version is the one that is installed: Chrome and Edge "
                "run as they are on this computer, and their Beta, Dev and Canary "
                "versions can be chosen above when installed. Chromium, Firefox and "
                "WebKit come with Playwright, one fixed version each. To run any "
                "other version, give the path of that browser's program here; it "
                "must be of the same family as the browser chosen above."
            )
        ).classes("text-xs s-muted -mt-2")
        with ui.grid().classes("w-full gap-4 grid-cols-1 md:grid-cols-2"):
            timeout = _number(
                t("Implicit wait: every step waits for its element up to"),
                settings.browser.timeout_ms,
                "ms",
                500,
            )
            network = ui.select(
                {key: t(info.label) for key, info in NETWORKS.items()},
                value=(
                    settings.browser.network
                    if settings.browser.network in NETWORKS
                    else DEFAULT_NETWORK
                ),
                label=t("Internet connection"),
            ).props("outlined dense options-dense")
        agent = ui.input(
            t("User agent (optional)"),
            value=settings.browser.user_agent,
            placeholder=t("The browser's own"),
        ).props("outlined dense clearable")
        agent.classes("w-full")
        with ui.row().classes("items-center gap-2"):
            hidden = ui.switch(
                t("Hide the automation flag"), value=settings.browser.hide_webdriver
            )
            ui.badge(t("Experimental"), color="warning").props("rounded")
            ui.badge(t("For testing only"), color="warning").props("rounded")
        ui.label(
            t(
                "A browser that a program controls says so in navigator.webdriver, "
                "and any site can read it. With this on, the browser says false "
                "there. Use it on a site you run that checks this flag; bot "
                "protection that looks at more than the flag still sees an "
                "automated browser."
            )
        ).classes("text-xs s-muted -mt-2")
        ui.label(
            t(
                "Visible or hidden (headed or headless) is chosen per card. A card "
                "can also take over the browser, device, connection, wait and user "
                "agent for itself, in its card settings. Saved profiles are kept "
                "separately for each browser. Slowing the connection down works in "
                "Chrome, Edge and Chromium only."
            )
        ).classes("text-xs s-muted")

    def read() -> dict[str, Any] | None:
        if not browser.value or not _whole(timeout):
            return None
        return {
            "name": browser.value,
            "timeout_ms": int(timeout.value),
            "executable_path": (program.value or "").strip(),
            "user_agent": (agent.value or "").strip(),
            "network": network.value,
            "hide_webdriver": bool(hidden.value),
        }

    return read


def _device_card(settings: Settings) -> Reader:
    with ui.card().classes("w-full p-5 gap-4"):
        _section(
            t("Device"),
            t("The screen the browser pretends to be, like Chrome's responsive mode."),
        )
        known = settings.browser.device in DEVICES
        device = ui.select(
            _device_options(),
            value=settings.browser.device if known else DEFAULT_DEVICE,
            label=t("Device"),
        ).props("outlined dense options-dense")
        device.style("max-width: 360px")
        landscape = ui.switch(
            t("Landscape (rotated)"), value=settings.browser.landscape
        )
        landscape.bind_visibility_from(
            device, "value", lambda key: DEVICES[key].emulates is not None
        )
        with ui.grid().classes("w-full gap-4 grid-cols-1 md:grid-cols-3") as size:
            width = _number(
                t("Window width"), settings.browser.viewport_width, "px", 10
            )
            height = _number(
                t("Window height"), settings.browser.viewport_height, "px", 10
            )
        size.bind_visibility_from(device, "value", lambda key: key == DEFAULT_DEVICE)
        ui.label(
            t(
                "Phones and tablets also use the device's user agent, pixel density "
                "and touch input. Firefox takes the size, user agent and touch, but "
                "cannot switch a page to its mobile layout the way Chrome does."
            )
        ).classes("text-xs s-muted")

    def read() -> dict[str, Any] | None:
        if not _whole(width, height):
            return None
        return {
            "device": device.value,
            "landscape": bool(landscape.value),
            "viewport_width": int(width.value),
            "viewport_height": int(height.value),
        }

    return read


def _evidence_card(settings: Settings) -> Reader:
    with ui.card().classes("w-full p-5 gap-4"):
        _section(t("Evidence"), t("What each run keeps, shown on the run's page."))
        screenshots = ui.radio(
            _translated(SCREENSHOT_MODES), value=settings.capture.screenshots
        )
        screenshots.props("inline")
        video = ui.switch(
            t("Record a video of every run"), value=settings.capture.video
        )
        video.tooltip(
            t(
                "Of the browser a card runs in, and of the screen of the Android "
                "device or the iOS simulator it runs on."
            )
        )
        device_log = ui.switch(
            t("Keep the device's log of the app for every run on a device"),
            value=settings.capture.device_log,
        )
        network_log = ui.switch(
            t(
                "Keep the network log for every run in a browser or on an "
                "Android device"
            ),
            value=settings.capture.network_log,
        )
        network_log.tooltip(
            t(
                "A browser writes down its own requests. An Android device sends "
                "its network through a proxy on this computer for the run, and "
                "reaches the internet directly again after it: that needs "
                "mitmproxy, and secure requests are read when the device trusts "
                "the proxy's certificate, which the Network log page sets up."
            )
        )
        console_log = ui.switch(
            t("Keep the browser's console for every run in a browser"),
            value=settings.capture.console_log,
        )
        console_log.tooltip(
            t(
                "What the pages write to the console, and the errors of their "
                "scripts that nobody caught."
            )
        )
        ui.label(
            t(
                "Video and per-step screenshots take disk space under .sentinel/runs "
                "and slow runs down slightly. A card can turn video on or off for "
                "itself in its card settings."
            )
        ).classes("text-xs s-muted -mt-2")
        keep_runs = _number(t("Runs to keep"), settings.capture.keep_runs, step=50)
        keep_runs.props("min=0").style("width: 220px")
        keep_runs.tooltip(
            t(
                "After each run, all but this many of the newest runs are "
                "deleted, with their videos, pictures and logs. 0 keeps every "
                "run."
            )
        )
    return lambda: {
        "screenshots": screenshots.value,
        "video": bool(video.value),
        "device_log": bool(device_log.value),
        "network_log": bool(network_log.value),
        "console_log": bool(console_log.value),
        "keep_runs": int(keep_runs.value or 0),
    }


def _captures_card(settings: Settings) -> Reader:
    own = settings.screen_captures
    with ui.card().classes("w-full p-5 gap-4"):
        _section(
            t("Screen captures"),
            t("How the screenshots and recordings of the Captures page are saved."),
        )
        folder = (
            ui.input(t("Folder"), value=own.folder, placeholder=DEFAULT_CAPTURES_FOLDER)
            .props("outlined dense")
            .classes("w-full")
        )
        folder.props["hint"] = t(
            "Inside the project, such as .sentinel/captures, or a full path."
        )
        with ui.row().classes("w-full items-start gap-4"):
            image_format = (
                ui.select(
                    _translated(IMAGE_FORMATS),
                    value=own.image_format,
                    label=t("Pictures"),
                )
                .props("outlined dense")
                .classes("grow")
            )
            quality = _number(t("Quality of JPEG and WebP"), own.image_quality, "%")
            quality.props("min=1 max=100").style("width: 200px")
        with ui.row().classes("w-full items-start gap-4"):
            video_format = (
                ui.select(
                    _translated(VIDEO_FORMATS),
                    value=own.video_format,
                    label=t("Videos"),
                )
                .props("outlined dense")
                .classes("grow")
            )
            ui.element("div").style("width: 200px")  # lines it up with Pictures
        # Kept for the browser and used at once, where the rest is saved.
        ui.separator()
        shortcut_part()

    def read() -> dict[str, Any] | None:
        if not _whole(quality):
            return None
        return {
            "folder": (folder.value or "").strip() or DEFAULT_CAPTURES_FOLDER,
            "image_format": image_format.value,
            "image_quality": int(quality.value),
            "video_format": video_format.value,
        }

    return read


def _claude_card(settings: Settings) -> Reader:
    with ui.card().classes("w-full p-5 gap-4"):
        _section(t("Claude"), t("Used only when a step is compiled or repaired."))
        with ui.grid().classes("w-full gap-4 grid-cols-1 md:grid-cols-2"):
            model = ui.select(
                _translated(_MODELS), value=settings.claude.model, label=t("Model")
            )
            effort = ui.select(
                _translated(_EFFORTS), value=settings.claude.effort, label=t("Effort")
            )
            for control in (model, effort):
                control.props("outlined dense options-dense")
            budget = _number(
                t("Budget cap per call"), settings.claude.max_budget_usd, "USD", 0.1
            )
            outline = _number(
                t("Page outline limit"),
                settings.claude.snapshot_max_chars,
                "chars",
                1000,
            )
        ui.label(
            t(
                "A smaller outline limit costs fewer tokens per step, but Claude sees "
                "less of a long page."
            )
        ).classes("text-xs s-muted -mt-2")

    def read() -> dict[str, Any] | None:
        if not _whole(budget, outline):
            return None
        return {
            "model": model.value or "",
            "effort": effort.value or "",
            "max_budget_usd": float(budget.value),
            "snapshot_max_chars": int(outline.value),
        }

    return read


def _mobile_card(settings: Settings) -> Reader:
    with ui.card().classes("w-full p-5 gap-4"):
        _section(
            t("Phones, tablets and emulators"),
            t(
                "Android and iOS cards run in an app on a device. Appium drives the "
                "device: install it with 'npm install -g appium', then 'appium "
                "driver install uiautomator2' for Android and 'appium driver "
                "install xcuitest' for iOS. Start an emulator or a simulator, or "
                "plug in a phone, before a run."
            ),
        )
        address = ui.input(t("Address of Appium"), value=settings.mobile.appium_url)
        address.props("outlined dense").classes("w-full")
        start = ui.switch(
            t("Start Appium for a run when it is not running, and stop it after"),
            value=settings.mobile.start_appium,
        )
        device = ui.input(
            t("Android device (optional)"),
            value=settings.mobile.device,
            placeholder=t("The one that is connected"),
        ).props("outlined dense clearable")
        device.classes("w-full").tooltip(
            t(
                "The serial number 'adb devices' lists, such as emulator-5554. "
                "Needed only when more than one device is connected."
            )
        )
        ios_device = ui.input(
            t("iOS simulator or iPhone (optional)"),
            value=settings.mobile.ios_device,
            placeholder=t("The simulator that is running"),
        ).props("outlined dense clearable")
        ios_device.classes("w-full").tooltip(
            t(
                "The id 'xcrun simctl list devices' gives. Needed only when more "
                "than one simulator is running."
            )
        )
        team = ui.input(
            t("Apple developer team, for a real iPhone (optional)"),
            value=settings.mobile.ios_team,
            placeholder="ABCDE12345",
        ).props("outlined dense clearable")
        team.classes("w-full").tooltip(
            t(
                "The ten-character id of your team at Apple, from the Membership "
                "page of your developer account. The helper app that drives a real "
                "iPhone is signed for it. Simulators need none."
            )
        )

    def read() -> dict[str, Any] | None:
        return {
            "appium_url": (address.value or "").strip(),
            "start_appium": bool(start.value),
            "device": (device.value or "").strip(),
            "ios_device": (ios_device.value or "").strip(),
            "ios_team": (team.value or "").strip(),
        }

    return read


def _environments_card(settings: Settings) -> Reader:
    with ui.card().classes("w-full p-5 gap-4"):
        _section(
            t("Environments"),
            t(
                "The environments offered under Test data › Variables when one is "
                "added there. One name per line, in the order they are shown."
            ),
        )
        names = ui.textarea(value="\n".join(settings.environments))
        names.props("outlined dense autogrow").classes("w-full")
        names.props('aria-label="Environments, one per line"')
        with ui.row().classes("w-full items-center gap-3"):
            ui.button(
                t("Use the default list"),
                icon="restart_alt",
                on_click=lambda: names.set_value("\n".join(DEFAULT_ENVIRONMENTS)),
            ).props("flat no-caps dense")
            ui.label(
                t(
                    "Environments that were already added, and their variables, are "
                    "not changed by this list."
                )
            ).classes("text-xs s-muted")

    def read() -> dict[str, Any] | None:
        listed = clean_environments((names.value or "").splitlines())
        return {"environments": list(listed)} if listed else None

    return read


def first_tab(wanted: str) -> str:
    """The tab to open: the one the address names, or the first."""
    return wanted if wanted in [key for key, _, _ in TABS] else TABS[0][0]


@ui.page("/settings")
def page_settings(tab: str = "") -> None:
    """Edit the project's Sentinel settings."""
    header("Settings")
    ui.add_css(_CSS)
    settings = get_settings()
    first = first_tab(tab)
    with page_body():
        page_title(t("Settings"))
        with ui.element("div").classes("s-settings"):
            with ui.tabs(value=first).props("vertical no-caps inline-label") as tabs:
                tabs.classes("s-settings-tabs")
                for key, label, icon in TABS:
                    ui.tab(key, t(label), icon=icon)
            with ui.column().classes("grow min-w-0 gap-4"):
                with (
                    ui.tab_panels(tabs, value=first)
                    .classes("w-full bg-transparent")
                    .props("animated=false")
                ):
                    with ui.tab_panel("appearance").classes("p-0"):
                        appearance_card()
                    with ui.tab_panel("browser").classes("p-0"):
                        browser = _browser_card(settings)
                    with ui.tab_panel("device").classes("p-0"):
                        device = _device_card(settings)
                    with ui.tab_panel("evidence").classes("p-0"):
                        capture = _evidence_card(settings)
                    with ui.tab_panel("captures").classes("p-0"):
                        captures = _captures_card(settings)
                    with ui.tab_panel("claude").classes("p-0"):
                        claude = _claude_card(settings)
                    with ui.tab_panel("mobile").classes("p-0"):
                        mobile = _mobile_card(settings)
                    with ui.tab_panel("environments").classes("p-0"):
                        environments = _environments_card(settings)

                def save() -> None:
                    parts = (
                        browser(),
                        device(),
                        capture(),
                        claude(),
                        environments(),
                        mobile(),
                        captures(),
                    )
                    if any(part is None for part in parts):
                        ui.notify(t("Fill in every field first"), type="warning")
                        return
                    values = {
                        "browser": {**(parts[0] or {}), **(parts[1] or {})},
                        "capture": parts[2] or {},
                        "claude": parts[3] or {},
                        "variables": parts[4] or {},
                        "mobile": parts[5] or {},
                        "screen_captures": parts[6] or {},
                    }
                    result = save_settings(settings.root, values)
                    if not result.success:
                        ui.notify(result.error or t("Could not save"), type="negative")
                        return
                    get_settings.cache_clear()
                    ui.notify(
                        t("Saved. The next run uses these settings."), type="positive"
                    )

                # One button saves every tab of the project together.
                with ui.row().classes("w-full items-center gap-4 no-wrap") as foot:
                    ui.label(
                        t(
                            "Saved in pyproject.toml, so the web app, pytest and "
                            "CI all use them."
                        )
                    ).classes("text-sm s-muted grow")
                    ui.button(t("Save settings"), icon="save", on_click=save).props(
                        "unelevated"
                    ).classes("shrink-0")
        foot.set_visibility(first not in OWN_TABS)
        tabs.on_value_change(
            lambda event: foot.set_visibility(event.value not in OWN_TABS)
        )
