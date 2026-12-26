"""Project settings, read from and saved to ``[tool.sentinel]`` in pyproject.toml."""

import tomllib
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import tomlkit

from sentinel.i18n import later
from sentinel.models import Strategy

DEFAULT_LOCATOR_ORDER: tuple[Strategy, ...] = (
    Strategy.ROLE,
    Strategy.LABEL,
    Strategy.PLACEHOLDER,
    Strategy.ALT,
    Strategy.TITLE,
    Strategy.TEXT,
    Strategy.TEST_ID,
    Strategy.CSS,
    Strategy.XPATH,
)


@dataclass(frozen=True)
class BrowserInfo:
    """One browser Sentinel can drive."""

    label: str
    engine: str  # Playwright browser type: "chromium" or "firefox"
    channel: str | None  # branded build of the engine, e.g. "chrome"
    install: str  # argument for ``playwright install``
    note: str


# The first entry is the default.
BROWSERS: dict[str, BrowserInfo] = {
    "chrome": BrowserInfo(
        "Google Chrome",
        "chromium",
        "chrome",
        "chrome",
        later("Your installed Google Chrome."),
    ),
    "firefox": BrowserInfo(
        "Firefox", "firefox", None, "firefox", later("Playwright's own Firefox build.")
    ),
    "chromium": BrowserInfo(
        "Chromium",
        "chromium",
        None,
        "chromium",
        later("Playwright's bundled Chromium. Handy on machines without Chrome."),
    ),
    "edge": BrowserInfo(
        "Microsoft Edge",
        "chromium",
        "msedge",
        "msedge",
        later("Your installed Microsoft Edge."),
    ),
    "webkit": BrowserInfo(
        "Safari (WebKit)",
        "webkit",
        None,
        "webkit",
        later(
            "Playwright's WebKit build: the engine of Safari, not the Safari "
            "app itself."
        ),
    ),
    # Other release channels: the version that comes after the stable one.
    "chrome-beta": BrowserInfo(
        "Google Chrome Beta",
        "chromium",
        "chrome-beta",
        "chrome-beta",
        later("The next version of Chrome, if you have Chrome Beta installed."),
    ),
    "chrome-canary": BrowserInfo(
        "Google Chrome Canary",
        "chromium",
        "chrome-canary",
        "chrome-canary",
        later("The nightly build of Chrome, if you have Chrome Canary installed."),
    ),
    "edge-beta": BrowserInfo(
        "Microsoft Edge Beta",
        "chromium",
        "msedge-beta",
        "msedge-beta",
        later("The next version of Edge, if you have Edge Beta installed."),
    ),
    "edge-dev": BrowserInfo(
        "Microsoft Edge Dev",
        "chromium",
        "msedge-dev",
        "msedge-dev",
        later("The weekly build of Edge, if you have Edge Dev installed."),
    ),
}
DEFAULT_BROWSER = next(iter(BROWSERS))


@dataclass(frozen=True)
class DeviceInfo:
    """A screen the browser can pretend to be."""

    label: str
    kind: str  # "desktop", "phone" or "tablet"
    emulates: str | None  # Playwright device name; None means only the size is set
    width: int = 0  # 0: use the custom width/height from the settings
    height: int = 0


# The first entry is the default. Phones and tablets also get the device's user
# agent, pixel density and touch input, like Chrome's responsive mode.
DEVICES: dict[str, DeviceInfo] = {
    "desktop": DeviceInfo(later("Desktop, custom size"), "desktop", None),
    "desktop-small": DeviceInfo(later("Desktop small"), "desktop", None, 1366, 768),
    "laptop": DeviceInfo(later("Desktop medium"), "desktop", None, 1440, 900),
    "desktop-hd": DeviceInfo(later("Desktop large"), "desktop", None, 1920, 1080),
    "iphone-se": DeviceInfo("iPhone SE", "phone", "iPhone SE", 320, 568),
    "iphone-se-3rd-gen": DeviceInfo(
        "iPhone SE (3rd generation)", "phone", "iPhone SE (3rd gen)", 375, 667
    ),
    "iphone-12": DeviceInfo("iPhone 12", "phone", "iPhone 12", 390, 664),
    "iphone-12-mini": DeviceInfo("iPhone 12 Mini", "phone", "iPhone 12 Mini", 375, 629),
    "iphone-13": DeviceInfo("iPhone 13", "phone", "iPhone 13", 390, 664),
    "iphone-13-mini": DeviceInfo("iPhone 13 Mini", "phone", "iPhone 13 Mini", 375, 629),
    "iphone-13-pro-max": DeviceInfo(
        "iPhone 13 Pro Max", "phone", "iPhone 13 Pro Max", 428, 746
    ),
    "iphone-14": DeviceInfo("iPhone 14", "phone", "iPhone 14", 390, 664),
    "iphone-14-plus": DeviceInfo("iPhone 14 Plus", "phone", "iPhone 14 Plus", 428, 746),
    "iphone-14-pro": DeviceInfo("iPhone 14 Pro", "phone", "iPhone 14 Pro", 393, 660),
    "iphone-14-pro-max": DeviceInfo(
        "iPhone 14 Pro Max", "phone", "iPhone 14 Pro Max", 430, 740
    ),
    "iphone-15": DeviceInfo("iPhone 15", "phone", "iPhone 15", 393, 659),
    "iphone-15-plus": DeviceInfo("iPhone 15 Plus", "phone", "iPhone 15 Plus", 430, 739),
    "iphone-15-pro": DeviceInfo("iPhone 15 Pro", "phone", "iPhone 15 Pro", 393, 659),
    "iphone-15-pro-max": DeviceInfo(
        "iPhone 15 Pro Max", "phone", "iPhone 15 Pro Max", 430, 739
    ),
    "iphone-16": DeviceInfo("iPhone 16", "phone", "iPhone 16", 393, 659),
    "iphone-16-plus": DeviceInfo("iPhone 16 Plus", "phone", "iPhone 16 Plus", 430, 739),
    "iphone-16-pro": DeviceInfo("iPhone 16 Pro", "phone", "iPhone 16 Pro", 402, 681),
    "iphone-16-pro-max": DeviceInfo(
        "iPhone 16 Pro Max", "phone", "iPhone 16 Pro Max", 440, 763
    ),
    "iphone-17": DeviceInfo("iPhone 17", "phone", "iPhone 17", 402, 681),
    "iphone-17-pro-max": DeviceInfo(
        "iPhone 17 Pro Max", "phone", "iPhone 17 Pro Max", 440, 763
    ),
    "pixel-5": DeviceInfo("Pixel 5", "phone", "Pixel 5", 393, 727),
    "pixel-6": DeviceInfo("Pixel 6", "phone", "Pixel 6", 412, 839),
    "pixel-7": DeviceInfo("Pixel 7", "phone", "Pixel 7", 412, 839),
    "pixel-7-pro": DeviceInfo("Pixel 7 Pro", "phone", "Pixel 7 Pro", 412, 816),
    "pixel-8": DeviceInfo("Pixel 8", "phone", "Pixel 8", 412, 839),
    "pixel-8-pro": DeviceInfo("Pixel 8 Pro", "phone", "Pixel 8 Pro", 448, 921),
    "pixel-9": DeviceInfo("Pixel 9", "phone", "Pixel 9", 360, 732),
    "pixel-9-pro": DeviceInfo("Pixel 9 Pro", "phone", "Pixel 9 Pro", 427, 876),
    "pixel-9-pro-xl": DeviceInfo("Pixel 9 Pro XL", "phone", "Pixel 9 Pro XL", 448, 921),
    "pixel-10": DeviceInfo("Pixel 10", "phone", "Pixel 10", 360, 732),
    "pixel-10-pro-xl": DeviceInfo(
        "Pixel 10 Pro XL", "phone", "Pixel 10 Pro XL", 448, 921
    ),
    "galaxy-s8": DeviceInfo("Galaxy S8", "phone", "Galaxy S8", 360, 740),
    "galaxy-s9-plus": DeviceInfo("Galaxy S9+", "phone", "Galaxy S9+", 320, 658),
    "galaxy-s24": DeviceInfo("Galaxy S24", "phone", "Galaxy S24", 360, 780),
    "galaxy-a55": DeviceInfo("Galaxy A55", "phone", "Galaxy A55", 480, 1040),
    "galaxy-z-flip-7": DeviceInfo(
        "Galaxy Z Flip 7", "phone", "Galaxy Z Flip 7", 360, 764
    ),
    "galaxy-z-fold-7": DeviceInfo(
        "Galaxy Z Fold 7", "phone", "Galaxy Z Fold 7", 984, 1016
    ),
    "moto-g4": DeviceInfo("Moto G4", "phone", "Moto G4", 360, 640),
    "nexus-5x": DeviceInfo("Nexus 5X", "phone", "Nexus 5X", 412, 732),
    "pixel-4a-5g": DeviceInfo("Pixel 4a (5G)", "phone", "Pixel 4a (5G)", 412, 765),
    "ipad-mini": DeviceInfo("iPad Mini", "tablet", "iPad Mini", 768, 1024),
    "ipad": DeviceInfo("iPad", "tablet", "iPad (gen 7)", 810, 1080),
    "ipad-gen-11": DeviceInfo(
        "iPad (11th generation)", "tablet", "iPad (gen 11)", 656, 944
    ),
    "ipad-pro-11": DeviceInfo("iPad Pro 11", "tablet", "iPad Pro 11", 834, 1194),
    "galaxy-tab-s4": DeviceInfo("Galaxy Tab S4", "tablet", "Galaxy Tab S4", 712, 1138),
    "galaxy-tab-s9": DeviceInfo("Galaxy Tab S9", "tablet", "Galaxy Tab S9", 640, 1024),
}
DEFAULT_DEVICE = next(iter(DEVICES))


@dataclass(frozen=True)
class NetworkInfo:
    """A connection the browser can pretend to have."""

    label: str
    offline: bool = False
    down_kbps: int = 0  # 0: as fast as the real connection
    up_kbps: int = 0
    latency_ms: int = 0


# The first entry is the default. The slow ones are close to what Chrome's
# developer tools call "Fast 3G" and "Slow 3G".
NETWORKS: dict[str, NetworkInfo] = {
    "strong": NetworkInfo(later("Strong (not slowed down)")),
    "medium": NetworkInfo(
        later("Medium (1.6 Mbit/s, 150 ms delay)"), False, 1600, 750, 150
    ),
    "weak": NetworkInfo(later("Weak (500 kbit/s, 400 ms delay)"), False, 500, 500, 400),
    "offline": NetworkInfo(later("Offline (no connection)"), True),
}
DEFAULT_NETWORK = next(iter(NETWORKS))
SCREENSHOT_MODES: dict[str, str] = {
    "failures": later("Only when a step fails"),
    "all": later("After every step"),
}


@dataclass(frozen=True)
class BrowserSettings:
    """Which browser runs the cards, and how patient it is."""

    name: str = DEFAULT_BROWSER
    device: str = DEFAULT_DEVICE  # a key of DEVICES
    landscape: bool = False  # phones and tablets only
    timeout_ms: int = 10000
    viewport_width: int = 1280  # used by the "desktop" device only
    viewport_height: int = 800
    # A browser program of your own, to run one exact version. Empty: the
    # browser Playwright finds for ``name``.
    executable_path: str = ""
    user_agent: str = ""  # what the browser says it is; empty: its own
    network: str = DEFAULT_NETWORK  # a key of NETWORKS
    # Experimental, for testing: the browser answers false where a page asks
    # whether a program controls it (``navigator.webdriver``).
    hide_webdriver: bool = False

    def screen_size(self) -> tuple[int, int]:
        """Width and height of the page area for the chosen device, upright."""
        device = DEVICES.get(self.device)
        if device is None or not device.width:
            return self.viewport_width, self.viewport_height
        return device.width, device.height

    def device_label(self) -> str:
        """The chosen device in words, e.g. ``iPhone 15 (393 × 659)``."""
        device = DEVICES.get(self.device)
        name = device.label if device else self.device
        if device and device.emulates and self.landscape:
            return f"{name}, landscape"
        width, height = self.screen_size()
        return f"{name} ({width} × {height})"


@dataclass(frozen=True)
class CaptureSettings:
    """What evidence a run keeps."""

    screenshots: str = "failures"  # a key of SCREENSHOT_MODES
    video: bool = False  # record the whole session
    # Keep what the device wrote in its log about the app while a card ran.
    device_log: bool = True
    # Keep what was asked of the internet while a card ran: by its browser,
    # and by an Android device, which is pointed at a proxy for the run and
    # away from it after.
    network_log: bool = False
    # Keep what the pages of a card wrote to the browser's console.
    console_log: bool = False
    # How many runs are kept, the newest ones: after a run, the ones before
    # them are removed, with their videos, pictures and logs. 0: every run.
    keep_runs: int = 0
    # True when the run itself said what to keep: a card's own choice about
    # video then gives way to it.
    for_run: bool = False


# The formats a screenshot or a recording of the Captures page is saved in.
IMAGE_FORMATS: dict[str, str] = {
    "png": later("PNG: sharp text, larger files"),
    "jpeg": later("JPEG: smaller files, text a little blurred"),
    "webp": later("WebP: small files, sharp text"),
}
VIDEO_FORMATS: dict[str, str] = {
    "mp4": later("MP4 (H.264): plays everywhere"),
    "webm": later("WebM (VP9): smaller files"),
    "gif": later("GIF: a moving picture without sound, for a bug report"),
}
DEFAULT_CAPTURES_FOLDER = ".sentinel/captures"


DEFAULT_MAX_LOAD_USERS = 500


@dataclass(frozen=True)
class LoadSettings:
    """Limits of load runs, which send many requests at once."""

    # The most virtual users a load run may start at once. A card or a
    # command that asks for more is refused, so a typo cannot flood a server.
    max_users: int = DEFAULT_MAX_LOAD_USERS


@dataclass(frozen=True)
class ScreenCaptureSettings:
    """How the screenshots and recordings of the Captures page are saved."""

    # Where they are kept: relative to the project, or a full path.
    folder: str = DEFAULT_CAPTURES_FOLDER
    image_format: str = "png"  # a key of IMAGE_FORMATS
    image_quality: int = 90  # JPEG and WebP, from 1 to 100
    video_format: str = "mp4"  # a key of VIDEO_FORMATS


DEFAULT_APPIUM_URL = "http://127.0.0.1:4723"


@dataclass(frozen=True)
class MobileSettings:
    """How cards reach an app on a phone, a tablet or an emulator."""

    # Where Appium answers. It drives the device for Sentinel.
    appium_url: str = DEFAULT_APPIUM_URL
    # True: when nothing answers at a local address, Appium is started for
    # the run and stopped after it.
    start_appium: bool = True
    # The Android device to use, by its serial number as ``adb devices``
    # lists it. Empty: the one device that is connected.
    device: str = ""
    # The iOS simulator or iPhone to use, by its id as ``xcrun simctl list``
    # gives it. Empty: the simulator that is running.
    ios_device: str = ""
    # The Apple developer team (its ten-character id) the helper app is signed
    # for on a real iPhone. A simulator needs none.
    ios_team: str = ""
    # Set by a run on several devices at once, never in pyproject.toml: the
    # lane this run is, from 1, which keeps the ports Appium opens on the
    # computer apart, and makes the device above win over a card's own.
    lane: int = 0


DEFAULT_PROXY_PORT = 8899


@dataclass(frozen=True)
class ProxySettings:
    """The proxy that reads the network of a device."""

    port: int = DEFAULT_PROXY_PORT


@dataclass(frozen=True)
class ClaudeSettings:
    """How the Claude CLI is called when a step is compiled."""

    model: str = ""
    effort: str = ""
    timeout_s: int = 180
    max_budget_usd: float = 0.5
    snapshot_max_chars: int = 24000
    explore_max_steps: int = 25  # most steps Claude may generate for a free card


# The environments offered when one is added under Test data, roughly in the
# order a release passes them. Every name is an environment of its own: a
# project can have Staging and Pre-prod, or UAT and Validation, side by side.
# A project sets its own list in [tool.sentinel.variables].
DEFAULT_ENVIRONMENTS: tuple[str, ...] = (
    "Development",
    "Integration",
    "QA",
    "Regression",
    "Staging",
    "UAT",
    "Acceptance",
    "Validation",
    "Pre-prod",
    "Release Candidate",
    "Training",
    "Demo",
    "Sandbox",
    "Performance",
    "Chaos",
    "Security",
    "Beta",
    "Canary",
    "Blue / Green",
    "Mirror / Shadow",
    "Production",
)
LONGEST_ENVIRONMENT = 40  # characters in an environment's name


def clean_environments(names: Any) -> tuple[str, ...]:
    """A list of environment names, tidied: trimmed, and each name only once.

    Two names that differ only in capitals count as the same. Anything that is
    not a text is left out.
    """
    if not isinstance(names, (list, tuple)):
        return ()
    kept: dict[str, str] = {}
    for name in names:
        tidy = " ".join(str(name).split()) if isinstance(name, str) else ""
        if tidy:
            kept.setdefault(tidy.casefold(), tidy)
    return tuple(kept.values())


@dataclass(frozen=True)
class Settings:
    """All settings, with paths resolved against the project root."""

    root: Path
    cards_dir: Path  # permanent cards: the folder that is committed
    data_dir: Path
    # Personal cards: git never sees this folder. None: every card is permanent.
    local_cards_dir: Path | None = None
    browser: BrowserSettings = field(default_factory=BrowserSettings)
    capture: CaptureSettings = field(default_factory=CaptureSettings)
    claude: ClaudeSettings = field(default_factory=ClaudeSettings)
    mobile: MobileSettings = field(default_factory=MobileSettings)
    proxy: ProxySettings = field(default_factory=ProxySettings)
    load: LoadSettings = field(default_factory=LoadSettings)
    screen_captures: ScreenCaptureSettings = field(
        default_factory=ScreenCaptureSettings
    )
    locator_order: tuple[Strategy, ...] = DEFAULT_LOCATOR_ORDER
    # The environments offered under Test data when one is added.
    environments: tuple[str, ...] = DEFAULT_ENVIRONMENTS

    def card_folders(self) -> list[Path]:
        """The folders that hold cards, leaving out one that lies inside another."""
        local = self.local_cards_dir
        if local is None or local.is_relative_to(self.cards_dir):
            return [self.cards_dir]
        return [self.cards_dir, local]

    @property
    def favorites_path(self) -> Path:
        """The cards this person marked as a favourite."""
        return self.data_dir / "favorites.json"

    @property
    def profiles_dir(self) -> Path:
        """Where saved browser profiles live."""
        return self.data_dir / "profiles"

    @property
    def runs_dir(self) -> Path:
        """Where each run keeps its screenshots, video and event log."""
        return self.data_dir / "runs"

    @property
    def captures_dir(self) -> Path:
        """Where the screenshots and recordings of the Captures page are kept."""
        folder = Path(self.screen_captures.folder or DEFAULT_CAPTURES_FOLDER)
        return (self.root / folder.expanduser()).resolve()

    @property
    def load_dir(self) -> Path:
        """Where the report of every load run is kept."""
        return self.data_dir / "load"

    @property
    def db_path(self) -> Path:
        """The run-history database."""
        return self.data_dir / "runs.db"

    @property
    def exports_dir(self) -> Path:
        """Where the latest file of every extract step is kept, per card."""
        return self.data_dir / "exports"

    @property
    def variables_path(self) -> Path:
        """The variables kept per environment; secrets in it are encrypted."""
        return self.data_dir / "variables.json"

    @property
    def permanent_variables_path(self) -> Path:
        """The permanent variables: next to the permanent cards, and committed."""
        return self.cards_dir / "variables.yaml"

    @property
    def locators_path(self) -> Path:
        """The store of learned elements and locator repairs."""
        return self.data_dir / "locators.db"

    @property
    def elements_path(self) -> Path:
        """The saved elements: a file among the cards, committed as they are."""
        return self.cards_dir / "elements.yaml"


@dataclass
class SaveResult:
    """Outcome of writing settings to disk."""

    success: bool = True
    error: str | None = None


def for_card(
    settings: Settings, session: Any, forced: tuple[str, ...] = ()
) -> Settings:
    """The settings one card runs with: the project's, with the card's own choices.

    ``session`` is the card's ``SessionConfig``. ``forced`` names the settings
    given on the command line ("name", "device"): those win over the card.
    """
    own: dict[str, Any] = {}
    if session.browser and "name" not in forced:
        own["name"] = session.browser
    if session.device and "device" not in forced:
        own["device"] = session.device
    if session.user_agent.strip():
        own["user_agent"] = session.user_agent.strip()
    if session.network:
        own["network"] = session.network
    if session.wait:
        own["timeout_ms"] = int(session.wait * 1000)
    if not own:
        return settings
    return replace(settings, browser=replace(settings.browser, **own))


def find_root(start: Path | None = None) -> Path:
    """Walk up from ``start`` to the nearest folder holding a pyproject.toml."""
    current = (start or Path.cwd()).resolve()
    for folder in (current, *current.parents):
        if (folder / "pyproject.toml").is_file():
            return folder
    return current


def _pick(cls: type, raw: dict[str, Any]) -> Any:
    known = {name: raw[name] for name in cls.__dataclass_fields__ if name in raw}
    return cls(**known)


def load_settings(root: Path | None = None) -> Settings:
    """Load settings for the project at ``root`` (default: found from the cwd)."""
    root = (root or find_root()).resolve()
    raw: dict[str, Any] = {}
    pyproject = root / "pyproject.toml"
    if pyproject.is_file():
        with pyproject.open("rb") as handle:
            raw = tomllib.load(handle).get("tool", {}).get("sentinel", {})
    order = tuple(Strategy(name) for name in raw.get("locator_order", []))
    cards_dir = root / raw.get("cards_dir", "cards")
    local = raw.get("local_cards_dir")
    return Settings(
        root=root,
        cards_dir=cards_dir,
        data_dir=root / raw.get("data_dir", ".sentinel"),
        local_cards_dir=root / local if local else cards_dir / "local",
        browser=_pick(BrowserSettings, raw.get("browser", {})),
        capture=_pick(CaptureSettings, raw.get("capture", {})),
        claude=_pick(ClaudeSettings, raw.get("claude", {})),
        mobile=_pick(MobileSettings, raw.get("mobile", {})),
        proxy=_pick(ProxySettings, raw.get("proxy", {})),
        load=_pick(LoadSettings, raw.get("load", {})),
        screen_captures=_pick(ScreenCaptureSettings, raw.get("screen_captures", {})),
        locator_order=order or DEFAULT_LOCATOR_ORDER,
        environments=clean_environments(raw.get("variables", {}).get("environments"))
        or DEFAULT_ENVIRONMENTS,
    )


def validate_values(values: dict[str, dict[str, Any]]) -> str | None:
    """Reason the given settings cannot be saved, or None when they are fine."""
    browser = values.get("browser", {})
    capture = values.get("capture", {})
    if "name" in browser and browser["name"] not in BROWSERS:
        return f"Unknown browser. Choose one of: {', '.join(BROWSERS)}"
    if "device" in browser and browser["device"] not in DEVICES:
        return f"Unknown device. Choose one of: {', '.join(DEVICES)}"
    if browser.get("network", DEFAULT_NETWORK) not in NETWORKS:
        return f"Unknown connection. Choose one of: {', '.join(NETWORKS)}"
    if capture.get("screenshots", "failures") not in SCREENSHOT_MODES:
        return f"Screenshots must be one of: {', '.join(SCREENSHOT_MODES)}"
    limits = (
        ("browser", "timeout_ms", 500, 300000),
        ("browser", "viewport_width", 320, 7680),
        ("browser", "viewport_height", 240, 4320),
        ("capture", "keep_runs", 0, 1_000_000),
        ("claude", "timeout_s", 10, 1800),
        ("claude", "snapshot_max_chars", 1000, 200000),
        ("proxy", "port", 1024, 65535),
        ("load", "max_users", 1, 100_000),
    )
    for section, key, low, high in limits:
        value = values.get(section, {}).get(key)
        if value is not None and not low <= value <= high:
            return f"{key.replace('_', ' ')} must be between {low} and {high}"
    if values.get("claude", {}).get("max_budget_usd", 0) < 0:
        return "The budget cannot be negative"
    address = str(values.get("mobile", {}).get("appium_url", DEFAULT_APPIUM_URL))
    if not address.startswith(("http://", "https://")):
        return "The address of Appium must start with http:// or https://"
    return _captures_problem(values.get("screen_captures", {})) or (
        _environments_problem(values.get("variables", {}))
    )


def _captures_problem(captures: dict[str, Any]) -> str | None:
    """Why the settings of screen captures cannot be saved, or None."""
    if captures.get("image_format", "png") not in IMAGE_FORMATS:
        return f"Pictures must be saved as one of: {', '.join(IMAGE_FORMATS)}"
    if captures.get("video_format", "mp4") not in VIDEO_FORMATS:
        return f"Videos must be saved as one of: {', '.join(VIDEO_FORMATS)}"
    quality = captures.get("image_quality", 90)
    if not isinstance(quality, int) or not 1 <= quality <= 100:
        return "image quality must be between 1 and 100"
    if "folder" in captures and not str(captures["folder"]).strip():
        return "Name a folder for the screen captures"
    return None


def _environments_problem(variables: dict[str, Any]) -> str | None:
    """Why a list of environments cannot be saved, or None when it is fine."""
    if "environments" not in variables:
        return None
    names = variables["environments"]
    if not clean_environments(names) or list(clean_environments(names)) != list(names):
        return "Give at least one environment, each name once"
    long = [name for name in names if len(name) > LONGEST_ENVIRONMENT]
    if long:
        return (
            f"An environment's name can have {LONGEST_ENVIRONMENT} characters: "
            f"'{long[0]}' is longer"
        )
    return None


def save_settings(root: Path, values: dict[str, dict[str, Any]]) -> SaveResult:
    """Write settings into pyproject.toml, keeping the rest of the file as it is.

    ``values`` maps a section (``browser``, ``capture``, ``claude``) to the keys
    to set in it. Keys that are not mentioned keep their current value.
    """
    problem = validate_values(values)
    if problem:
        return SaveResult(success=False, error=problem)
    pyproject = root / "pyproject.toml"
    try:
        text = pyproject.read_text(encoding="utf-8") if pyproject.is_file() else ""
        document = tomlkit.parse(text)
        table = document
        for name in ("tool", "sentinel"):
            if name not in table:
                table[name] = tomlkit.table(is_super_table=True)
            table = table[name]  # type: ignore[assignment]
        for section, pairs in values.items():
            if section not in table:
                table[section] = tomlkit.table()
            for key, value in pairs.items():
                table[section][key] = value  # type: ignore[index]
        pyproject.write_text(tomlkit.dumps(document), encoding="utf-8")
    except (OSError, tomlkit.exceptions.TOMLKitError) as error:
        return SaveResult(success=False, error=f"Could not save settings: {error}")
    return SaveResult()
