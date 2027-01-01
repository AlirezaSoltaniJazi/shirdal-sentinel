"""Opening the browser: which one, visible or hidden, clean or a saved profile."""

import json
import os
import plistlib
import re
import shutil
import sys
import tempfile
import textwrap
from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from xml.parsers.expat import ExpatError

from playwright.sync_api import BrowserContext
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright

from sentinel.browser_logs import Clean, Console, console_file, network_file, tidy_har
from sentinel.config import (
    BROWSERS,
    DEVICES,
    NETWORKS,
    BrowserInfo,
    Settings,
)
from sentinel.devices import has_display
from sentinel.engine.driver import PlaywrightDriver
from sentinel.models import Card, Language, Localization, SessionConfig
from sentinel.profiles import profile_dir

VIDEO_NAME = "video.webm"
SESSION_COOKIES = "sentinel-session-cookies.json"


@dataclass
class SessionOpen:
    """A ready browser, or the reason it could not be opened.

    ``video`` is filled in when the session closes, if it was recorded.
    ``saved_folder`` is the profile folder of a saved-profile session.
    """

    driver: PlaywrightDriver | None = None
    error: str | None = None
    video: str | None = None
    saved_folder: Path | None = None


def resolve_headless(card_headless: bool, forced: bool | None = None) -> bool:
    """Decide whether the browser window is hidden.

    A command-line choice wins. Otherwise the card decides, except on a machine
    with no screen (CI), where the browser is always hidden.
    """
    if forced is not None:
        return forced
    if not has_display():
        return True
    return card_headless


def resolve_video(card_video: bool | None, default: bool) -> bool:
    """Decide whether a run is recorded.

    A card that says yes or no decides for itself. A card that says nothing
    follows the project setting.
    """
    return default if card_video is None else card_video


def _playwright_reason(text: str) -> str:
    """Playwright's own explanation on one line, without its box and its log.

    What the browser itself printed stays in. The steps of the launch go: the
    command line alone is thousands of characters.
    """
    kept = []
    for line in re.sub(r"^BrowserType\.\w+: ", "", text).splitlines():
        said = re.sub(r"^( +- )?(\[pid=\d+\])?(\[(err|out)\])?[\s║]*", "", line)
        said = said.rstrip(" ║")
        if not re.match(
            r"$|[╔╚=]|<(?!process did exit)|(Browser logs|Call log):$"
            r"|(starting|finished) temporary directories cleanup",
            said,
        ):
            kept.append(said)
    # The browser's output is in both of Playwright's logs: each line once.
    return textwrap.shorten(" ".join(dict.fromkeys(kept)), 600, placeholder=" …")


def _launch_error(error: Exception, name: str, info: BrowserInfo) -> str:
    text = str(error)
    lowered = text.lower()
    if "docker image" in lowered:
        # The image is older than Playwright: installing one program into it
        # is not the fix, and Playwright names the image to use.
        return _playwright_reason(text)
    # Only a program named in the settings is reported with "because".
    own = re.search(r"because executable doesn't exist at (.+)", text)
    if own:
        return (
            f"The browser program {own[1].strip()} is not there. Name one that "
            "exists under Settings › Browser, or empty the field."
        )
    # The file itself must be FFmpeg: a folder on the way may be called anything.
    if re.search(r"Executable doesn't exist at .*[\\/]ffmpeg[^\\/\n]*(\n|$)", text):
        return (
            "Recording a video needs Playwright's FFmpeg, which is not installed. "
            "Run: uv run playwright install ffmpeg (or turn the video off)"
        )
    if "playwright install-deps" in lowered:
        return (
            f"System libraries that {info.label} needs are missing. "
            f"Run: uv run playwright install-deps {info.install}"
        )
    if "executable doesn't exist" in lowered or "is not found at" in lowered:
        return (
            f"{info.label} is not installed. Run: uv run playwright install "
            f"{info.install} (or choose another browser in Settings)"
        )
    if "processsingleton" in lowered or "already in use" in lowered:
        return "This profile is already open in another browser window. Close it first."
    if "headed" in lowered and "xserver" in lowered.replace(" ", ""):
        return f"{name}: no screen is available here. Run headless instead."
    return _playwright_reason(text)


def device_options(
    descriptors: dict[str, Any], settings: Settings, engine: str
) -> dict[str, Any]:
    """Browser-context options for the device chosen in the settings.

    Desktop devices only set the page size. Phones and tablets also take the
    device's user agent, pixel density and touch input from Playwright's device
    list. Firefox cannot switch to a mobile page layout, so there it gets the
    size, user agent and touch only.
    """
    width, height = settings.browser.screen_size()
    options: dict[str, Any] = {"viewport": {"width": width, "height": height}}
    device = DEVICES[settings.browser.device]
    if device.emulates is None:
        return options
    name = device.emulates + (" landscape" if settings.browser.landscape else "")
    descriptor = descriptors.get(name) or descriptors.get(device.emulates)
    if descriptor is None:
        return options
    for key in ("viewport", "screen", "user_agent", "device_scale_factor", "has_touch"):
        if key in descriptor:
            options[key] = descriptor[key]
    if engine != "firefox":
        options["is_mobile"] = descriptor.get("is_mobile", False)
    return options


def _problem(settings: Settings) -> str:
    """What is wrong with the browser settings, or an empty text."""
    browser = settings.browser
    if browser.name not in BROWSERS:
        return f"Unknown browser '{browser.name}'. Use one of: {', '.join(BROWSERS)}"
    if browser.device not in DEVICES:
        return f"Unknown device '{browser.device}'. Use one of: {', '.join(DEVICES)}"
    if browser.network not in NETWORKS:
        return (
            f"Unknown connection '{browser.network}'. "
            f"Use one of: {', '.join(NETWORKS)}"
        )
    return ""


def _launch_options(
    settings: Settings, info: BrowserInfo, headless: bool
) -> dict[str, Any]:
    """How the browser program is started: which one, and shown or hidden."""
    launch: dict[str, Any] = {"headless": headless}
    if settings.browser.executable_path.strip():
        # One exact version: the program the settings point at.
        launch["executable_path"] = settings.browser.executable_path.strip()
    elif info.channel:
        launch["channel"] = info.channel
    return launch


def _context_options(
    descriptors: dict[str, Any],
    settings: Settings,
    engine: str,
    locale: str | None,
    video_dir: Path | None,
    har_path: Path | None = None,
) -> dict[str, Any]:
    """What the pages of the session look like to a site: device, language, agent."""
    options = device_options(descriptors, settings, engine)
    if har_path is not None:
        har_path.parent.mkdir(parents=True, exist_ok=True)
        # Every request with what was sent and answered, in the file itself.
        options["record_har_path"] = str(har_path)
        options["record_har_content"] = "embed"
    if locale:
        options["locale"] = locale
    if settings.browser.user_agent.strip():
        options["user_agent"] = settings.browser.user_agent.strip()
    if video_dir is not None:
        video_dir.mkdir(parents=True, exist_ok=True)
        options["record_video_dir"] = str(video_dir)
        options["record_video_size"] = options["viewport"]
    return options


@contextmanager
def open_session(
    settings: Settings,
    session: SessionConfig,
    headless: bool,
    video_dir: Path | None = None,
    locale: str | None = None,
    video_name: str = VIDEO_NAME,
    har_path: Path | None = None,
    console: Console | None = None,
) -> Iterator[SessionOpen]:
    """Open a browser for one card and close it afterwards.

    ``clean`` starts from an empty, throwaway profile. ``profile`` reuses a named
    folder on disk, so logins done there by hand are still present. With
    ``video_dir`` the whole session is recorded to ``video_name`` in that folder.
    ``locale`` is the language the browser says it prefers, such as ``de-DE``.
    With ``har_path`` every request of the session is written to that file
    when the browser closes, and ``console`` takes what its pages write to
    the console.
    """
    name = settings.browser.name
    opened = SessionOpen(error=_problem(settings) or None)
    if opened.error:
        yield opened
        return
    info = BROWSERS[name]
    with (
        sync_playwright() as playwright,
        session_folder(settings, session, name) as folder,
    ):
        engine = getattr(playwright, info.engine)
        try:
            context = engine.launch_persistent_context(
                str(folder),
                **_launch_options(settings, info, headless),
                **_context_options(
                    playwright.devices,
                    settings,
                    info.engine,
                    locale,
                    video_dir,
                    har_path,
                ),
            )
            page = context.pages[0] if context.pages else context.new_page()
            if console is not None:
                console.watch(context)
        except PlaywrightError as error:
            opened.error = _launch_error(error, name, info)
            yield opened
            return
        if session.mode == "profile":
            opened.saved_folder = folder
            restore_session_cookies(context, folder)
        recording = page.video if video_dir is not None else None
        opened.driver = PlaywrightDriver(page, settings.browser.timeout_ms)
        connection = opened.driver.set_network(NETWORKS[settings.browser.network])
        if not connection.success:
            opened.driver = None
            opened.error = f"The connection could not be set: {connection.error}"
        try:
            yield opened
        finally:
            if opened.saved_folder is not None:
                save_session_cookies(context, opened.saved_folder)
            try:
                context.close()
            except PlaywrightError:
                pass
            if recording is not None and video_dir is not None:
                opened.video = _keep_video(recording, video_dir, video_name)


@contextmanager
def session_folder(
    settings: Settings, session: SessionConfig, browser: str
) -> Iterator[Path]:
    """The profile folder a session runs on.

    ``profile`` uses the saved folder. ``clean`` gets an empty throwaway folder
    that is deleted afterwards. A clean session is deliberately not opened with
    ``launch()`` plus a new context: a company-managed Chrome installs its
    forced web apps a few seconds after starting, and from then on crashes on
    close when it was opened that way.
    """
    if session.mode == "profile":
        folder = profile_dir(settings, session.profile or "default", browser)
        folder.mkdir(parents=True, exist_ok=True)
        yield folder
        return
    with tempfile.TemporaryDirectory(
        prefix="sentinel-clean-", ignore_cleanup_errors=True
    ) as temporary:
        folder = Path(temporary).resolve()
        try:
            yield folder
        finally:
            if browser == "chrome":
                remove_app_shortcuts(folder)


def save_session_cookies(context: BrowserContext, folder: Path) -> None:
    """Keep the context's session cookies in the profile folder.

    A browser forgets session cookies (the ones with no expiry date) when it
    quits, and many sign-ins live only in those, so a saved profile would come
    back signed out. They are written here and put back on the next start by
    ``restore_session_cookies``. When the browser is already gone, the file from
    the last successful save is left as it is.
    """
    try:
        cookies = [
            cookie for cookie in context.cookies() if cookie.get("expires", -1) < 0
        ]
    except PlaywrightError:
        return
    target = folder / SESSION_COOKIES
    draft = target.with_suffix(".tmp")
    try:
        draft.touch(mode=0o600, exist_ok=True)
        draft.write_text(json.dumps(cookies), encoding="utf-8")
        draft.replace(target)
    except OSError:
        return


def restore_session_cookies(context: BrowserContext, folder: Path) -> int:
    """Put back the session cookies saved for this profile; returns how many."""
    try:
        cookies = json.loads((folder / SESSION_COOKIES).read_text(encoding="utf-8"))
    except OSError, ValueError:
        return 0
    restored = 0
    for cookie in cookies if isinstance(cookies, list) else []:
        if not isinstance(cookie, dict):
            continue
        try:
            context.add_cookies([cookie])
        except PlaywrightError:
            continue
        restored += 1
    return restored


def _names(written: bytes, folder: Path) -> bool:
    """True when what a shortcut's file holds names this folder itself, and
    not one whose name only starts the same."""
    for encoding, width in (("utf-8", 1), ("utf-16-le", 2)):
        wanted = str(folder).encode(encoding)
        start = written.find(wanted)
        while start >= 0:
            end = start + len(wanted)
            after = written[end : end + width].decode(encoding, "replace")
            if not after or not (after.isalnum() or after in "-_."):
                return True
            start = written.find(wanted, start + 1)
    return False


def _shortcut_files(system: str, apps_dir: Path | None) -> list[Path]:
    """The files Chrome writes its web-app shortcuts into, on Linux and on
    Windows: there a shortcut is one file that names the profile it opens."""
    if system == "win32":
        roaming = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        menu = Path(roaming) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
        apps = apps_dir or menu
        return [*apps.glob("*.lnk"), *apps.glob("*/*.lnk")]
    shared = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return list((apps_dir or Path(shared) / "applications").glob("chrome-*.desktop"))


def remove_app_shortcuts(
    profile: Path, apps_dir: Path | None = None, system: str = sys.platform
) -> int:
    """Delete the web-app shortcuts Chrome made for one profile folder.

    A company-managed Chrome installs its forced web apps into every new
    profile and puts a shortcut for each one among the user's programs: the
    Applications folder of a Mac, the Start menu of Windows, the applications
    of a Linux desktop. With a throwaway profile these would pile up, one per
    run. Only shortcuts that point into ``profile`` are removed; the number
    removed is returned.
    """
    removed = 0
    if system != "darwin":
        for file in _shortcut_files(system, apps_dir):
            try:
                if _names(file.read_bytes(), profile):
                    file.unlink()
                    removed += 1
            except OSError:
                continue
        return removed
    apps = apps_dir or Path.home() / "Applications" / "Chrome Apps.localized"
    for plist in apps.glob("*.app/Contents/Info.plist"):
        try:
            with plist.open("rb") as handle:
                info = plistlib.load(handle)
        except OSError, ValueError, ExpatError:
            continue
        owner = info.get("CrAppModeUserDataDir") if isinstance(info, dict) else None
        if isinstance(owner, str) and Path(owner).is_relative_to(profile):
            shutil.rmtree(plist.parents[1], ignore_errors=True)
            removed += 1
    return removed


def _keep_video(recording: Any, video_dir: Path, name: str) -> str | None:
    """Give the finished recording its name; None if there is none."""
    try:
        source = Path(recording.path())
        if not source.is_file():
            return None
        source.replace(video_dir / name)
    except PlaywrightError, OSError:
        return None
    return name


def video_file(language: Language | None) -> str:
    """The file a session's recording is kept as: one per language of a card."""
    return f"video-{language.code}.webm" if language else VIDEO_NAME


def watch_until_closed(context: BrowserContext, folder: Path | None) -> None:
    """Wait until every tab is closed or the browser is quit.

    The session cookies are saved once a second while waiting, because after
    the browser has been quit they can no longer be read.
    """
    while context.pages:
        if folder is not None:
            save_session_cookies(context, folder)
        try:
            context.wait_for_event("close", timeout=1000)
        except PlaywrightTimeout:
            continue
        except PlaywrightError:
            pass
        break


def open_profile_for_login(
    settings: Settings, reference: str, url: str = ""
) -> str | None:
    """Open a visible browser on a saved profile and wait until it is closed.

    Used to sign in by hand once; later runs with that profile stay signed in.
    Returns an error message, or None when the window was closed normally.
    """
    session = SessionConfig(mode="profile", profile=reference)
    with open_session(settings, session, headless=False) as opened:
        if opened.driver is None:
            return opened.error
        if url:
            opened.driver.goto(url)
        watch_until_closed(opened.driver.page.context, opened.saved_folder)
    return None


def stored_value(config: Localization, language: Language) -> str:
    """What is written into browser storage for a language."""
    return json.dumps(language.name) if config.quoted else language.name


def apply_language(
    context: BrowserContext, config: Localization, language: Language
) -> None:
    """Tell the app under test which language to show, for an app that keeps it
    in browser storage.

    The value is put in place before any script of a page runs. The browser's
    own language is set when the session opens. A cookie and a query parameter
    belong to an address, so the runner sets those when a Navigate step opens it.
    """
    if config.switch != "storage":
        return
    name, value = json.dumps(config.name), json.dumps(stored_value(config, language))
    context.add_init_script(
        f"try {{ localStorage.setItem({name}, {value}); }} catch (error) {{}}"
    )


@dataclass(frozen=True)
class BrowserLogs:
    """Which logs of its browser a run keeps, and where."""

    folder: Path | None = None  # where the run keeps what it found; None: nowhere
    network: bool = False
    console: bool = False
    clean: Clean | None = None  # writes the values of the card's secrets as dots


class Sessions:
    """Opens the browser for a card, and again for each language it is checked in.

    One browser is open at a time. Opening for another language closes the one
    before, so every language starts clean, as a first visit would.
    """

    def __init__(
        self,
        settings: Settings,
        card: Card,
        headless: bool,
        video_dir: Path | None = None,
        logs: "BrowserLogs | None" = None,
    ) -> None:
        self._settings = settings
        self._card = card
        self._headless = headless
        self._video_dir = video_dir
        self._logs = logs or BrowserLogs()
        self._console: Console | None = None
        self._stack = ExitStack()
        self._language: Language | None = None
        self.opened = SessionOpen()
        # The recording of every browser that was opened: its language (empty
        # for a card that runs in one) and its file.
        self.videos: list[dict[str, str]] = []

    def open(self, language: Language | None = None) -> SessionOpen:
        """The browser for a language; the one already open if it is for that one."""
        if self.opened.driver is not None and language == self._language:
            return self.opened
        self.close()
        self._language = language
        code = language.code if language else ""
        logs = self._logs
        self._console = Console() if logs.folder and logs.console else None
        self.opened = self._stack.enter_context(
            open_session(
                self._settings,
                self._card.session,
                self._headless,
                self._video_dir,
                code or None,
                video_file(language),
                (
                    logs.folder / network_file(code)
                    if logs.folder and logs.network
                    else None
                ),
                self._console,
            )
        )
        config = self._card.localization
        if self.opened.driver is not None and config and language:
            apply_language(self.opened.driver.page.context, config, language)
        return self.opened

    def open_language(self, language: Language) -> tuple[PlaywrightDriver | None, str]:
        """The driver for a language, or None and why the browser did not open."""
        opened = self.open(language)
        return opened.driver, opened.error or ""

    def close(self) -> None:
        """Close the browser that is open, keeping the name of its video and
        what it asked and said."""
        was_open = self.opened.driver is not None
        self._stack.close()
        code = self._language.code if self._language else ""
        if self.opened.video:
            self.videos.append({"language": code, "file": self.opened.video})
        folder = self._logs.folder
        if was_open and folder is not None:
            # The browser writes its network log as it closes.
            if self._logs.network:
                tidy_har(folder / network_file(code), self._logs.clean)
            if self._console is not None:
                self._console.save(folder / console_file(code), self._logs.clean)
        self._console = None
        self.opened = SessionOpen(error=self.opened.error)
