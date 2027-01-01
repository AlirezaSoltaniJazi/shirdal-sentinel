"""Settings on disk, browser/window choices, run history and report numbers."""

import json
import os
import plistlib
import sqlite3
from contextlib import closing
from typing import Any
from datetime import UTC, datetime
from pathlib import Path

import pytest
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Playwright
from playwright.sync_api import TimeoutError as PlaywrightTimeout

from sentinel.config import (
    BROWSERS,
    DEFAULT_ENVIRONMENTS,
    DEVICES,
    clean_environments,
    load_settings,
    save_settings,
)
from sentinel.engine import session
from sentinel.engine.session import (
    device_options,
    SESSION_COOKIES,
    remove_app_shortcuts,
    resolve_headless,
    resolve_video,
    restore_session_cookies,
    save_session_cookies,
    session_folder,
    watch_until_closed,
)
from sentinel.profiles import profile_dir
from sentinel.reports import build_report, sort_cards
from sentinel.results import CardResult, Status, StepResult
from sentinel import runs
from sentinel.runs import RunRecord, RunStore
from sentinel.ui.components.card_video import video_choices, video_key
from sentinel.ui.components.charts import axis_ticks, day_summary, labelled_days

NOW = datetime(2026, 11, 18, 12, 0, tzinfo=UTC)


class TestSettings:
    def test_defaults(self, tmp_path: Path) -> None:
        settings = load_settings(tmp_path)
        assert settings.browser.name == "chrome" == next(iter(BROWSERS))
        assert list(BROWSERS)[:2] == ["chrome", "firefox"]
        assert (settings.capture.screenshots, settings.capture.video) == (
            "failures",
            False,
        )

    def test_personal_cards_have_their_own_folder(self, tmp_path: Path) -> None:
        settings = load_settings(tmp_path)
        assert settings.local_cards_dir == tmp_path / "cards" / "local"
        # It lies inside the cards folder, so that one is searched once.
        assert settings.card_folders() == [tmp_path / "cards"]
        (tmp_path / "pyproject.toml").write_text(
            '[tool.sentinel]\ncards_dir = "shared"\nlocal_cards_dir = "mine"\n'
        )
        settings = load_settings(tmp_path)
        assert settings.card_folders() == [tmp_path / "shared", tmp_path / "mine"]
        (tmp_path / "pyproject.toml").write_text('[tool.sentinel]\ncards_dir = "t"\n')
        assert load_settings(tmp_path).local_cards_dir == tmp_path / "t" / "local"

    def test_save_keeps_the_rest_of_the_file(self, tmp_path: Path) -> None:
        pyproject = tmp_path / "pyproject.toml"
        pyproject.write_text(
            '[project]\nname = "demo"  # keep me\n\n'
            '[tool.sentinel.browser]\nname = "chrome"  # the browser\ntimeout_ms = 9000\n'
        )
        values = {"browser": {"name": "firefox"}, "capture": {"video": True}}
        assert save_settings(tmp_path, values).success
        text = pyproject.read_text()
        assert 'name = "demo"  # keep me' in text and "# the browser" in text
        settings = load_settings(tmp_path)
        assert (
            settings.browser.name == "firefox" and settings.browser.timeout_ms == 9000
        )
        assert settings.capture.video is True

    def test_save_creates_the_sections(self, tmp_path: Path) -> None:
        assert save_settings(tmp_path, {"claude": {"model": "haiku"}}).success
        assert load_settings(tmp_path).claude.model == "haiku"

    @pytest.mark.parametrize(
        "values",
        [
            {"browser": {"name": "netscape"}},
            {"capture": {"screenshots": "sometimes"}},
            {"browser": {"timeout_ms": 5}},
            {"claude": {"max_budget_usd": -1}},
        ],
    )
    def test_bad_values_are_refused(self, tmp_path: Path, values: dict) -> None:  # type: ignore[type-arg]
        result = save_settings(tmp_path, values)
        assert not result.success and result.error
        assert not (tmp_path / "pyproject.toml").exists()


class TestEnvironmentsOnOffer:
    def test_the_default_list_is_used_until_a_project_sets_its_own(
        self, tmp_path: Path
    ) -> None:
        assert load_settings(tmp_path).environments == DEFAULT_ENVIRONMENTS
        values = {"variables": {"environments": ["DEV", "UAT", "Validation", "Live"]}}
        assert save_settings(tmp_path, values).success
        text = (tmp_path / "pyproject.toml").read_text(encoding="utf-8")
        assert "[tool.sentinel.variables]" in text
        assert load_settings(tmp_path).environments == (
            "DEV",
            "UAT",
            "Validation",
            "Live",
        )

    def test_a_list_in_the_file_is_tidied(self, tmp_path: Path) -> None:
        (tmp_path / "pyproject.toml").write_text(
            "[tool.sentinel.variables]\n"
            'environments = ["  Staging ", "staging", "Pre   prod", "", 7]\n',
            encoding="utf-8",
        )
        assert load_settings(tmp_path).environments == ("Staging", "Pre prod")

    def test_an_empty_or_broken_list_falls_back_to_the_default(
        self, tmp_path: Path
    ) -> None:
        for written in ("environments = []", 'environments = "Staging"'):
            (tmp_path / "pyproject.toml").write_text(
                f"[tool.sentinel.variables]\n{written}\n", encoding="utf-8"
            )
            assert load_settings(tmp_path).environments == DEFAULT_ENVIRONMENTS

    def test_what_cannot_be_saved(self, tmp_path: Path) -> None:
        for names in ([], ["Staging", "staging"], [" Staging"], ["x" * 41]):
            result = save_settings(tmp_path, {"variables": {"environments": names}})
            assert not result.success and "environment" in (result.error or "")
        assert not (tmp_path / "pyproject.toml").exists()
        assert clean_environments(["A", " a ", "B  c"]) == ("A", "B c")
        assert clean_environments(None) == ()


class TestDevices:
    def test_catalogue_matches_playwright(self, playwright: Playwright) -> None:
        for key, device in DEVICES.items():
            if device.emulates is None:
                continue
            descriptor = playwright.devices.get(device.emulates)
            assert descriptor is not None, f"{key}: unknown device {device.emulates}"
            size = descriptor["viewport"]
            assert (size["width"], size["height"]) == (device.width, device.height), key
            assert f"{device.emulates} landscape" in playwright.devices, key

    def test_default_is_a_plain_desktop_window(self, tmp_path: Path) -> None:
        settings = load_settings(tmp_path)
        assert next(iter(DEVICES)) == settings.browser.device == "desktop"
        assert device_options({}, settings, "chromium") == {
            "viewport": {"width": 1280, "height": 800}
        }
        assert settings.browser.device_label() == "Desktop, custom size (1280 × 800)"

    def test_desktop_preset_only_sets_the_size(self, tmp_path: Path) -> None:
        save_settings(tmp_path, {"browser": {"device": "desktop-hd"}})
        options = device_options({}, load_settings(tmp_path), "chromium")
        assert options == {"viewport": {"width": 1920, "height": 1080}}

    def test_phone_is_emulated(self, tmp_path: Path, playwright: Playwright) -> None:
        save_settings(tmp_path, {"browser": {"device": "iphone-15"}})
        settings = load_settings(tmp_path)
        options = device_options(playwright.devices, settings, "chromium")
        assert options["viewport"] == {"width": 393, "height": 659}
        assert options["is_mobile"] and options["has_touch"]
        assert "iPhone" in options["user_agent"] and options["device_scale_factor"] == 3
        assert settings.browser.device_label() == "iPhone 15 (393 × 659)"

    def test_firefox_gets_no_mobile_layout_switch(
        self, tmp_path: Path, playwright: Playwright
    ) -> None:
        save_settings(tmp_path, {"browser": {"device": "pixel-7"}})
        options = device_options(playwright.devices, load_settings(tmp_path), "firefox")
        assert "is_mobile" not in options and options["has_touch"]
        assert options["viewport"]["width"] == 412

    def test_landscape_uses_the_rotated_device(
        self, tmp_path: Path, playwright: Playwright
    ) -> None:
        save_settings(tmp_path, {"browser": {"device": "ipad-mini", "landscape": True}})
        settings = load_settings(tmp_path)
        size = device_options(playwright.devices, settings, "chromium")["viewport"]
        assert size["width"] > size["height"]
        assert settings.browser.device_label() == "iPad Mini, landscape"

    def test_unknown_device_is_refused(self, tmp_path: Path) -> None:
        result = save_settings(tmp_path, {"browser": {"device": "nokia-3310"}})
        assert not result.success and "Unknown device" in (result.error or "")


class TestWindowAndProfiles:
    def test_card_decides_unless_forced(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(session, "has_display", lambda: True)
        assert resolve_headless(card_headless=False) is False
        assert resolve_headless(card_headless=True) is True
        assert resolve_headless(card_headless=False, forced=True) is True
        assert resolve_headless(card_headless=True, forced=False) is False

    def test_no_screen_means_headless(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(session, "has_display", lambda: False)
        assert resolve_headless(card_headless=False) is True
        assert resolve_headless(card_headless=False, forced=False) is False

    def test_card_decides_about_video_unless_it_says_nothing(self) -> None:
        assert resolve_video(None, default=False) is False
        assert resolve_video(None, default=True) is True
        assert resolve_video(True, default=False) is True
        assert resolve_video(False, default=True) is False

    def test_video_choice_of_a_card_in_words(self) -> None:
        assert [video_key(value) for value in (None, True, False)] == [
            "settings",
            "always",
            "never",
        ]
        assert video_choices(True)["settings"] == "As in Settings (on)"
        assert video_choices(False)["settings"] == "As in Settings (off)"

    def test_each_browser_has_its_own_profile_folder(self, tmp_path: Path) -> None:
        settings = load_settings(tmp_path)
        root = profile_dir(settings, "My Work!")
        assert root == settings.profiles_dir / "My-Work"
        assert profile_dir(settings, "My Work!", "firefox") == root / "firefox"

    def test_clean_session_gets_a_throwaway_folder(self, tmp_path: Path) -> None:
        settings = load_settings(tmp_path)
        with session_folder(settings, settings_session(), "chromium") as folder:
            assert folder.is_dir() and not any(folder.iterdir())
            assert not folder.is_relative_to(settings.profiles_dir)
        assert not folder.exists()

    def test_profile_session_keeps_its_folder(self, tmp_path: Path) -> None:
        settings = load_settings(tmp_path)
        saved = session.SessionConfig(mode="profile", profile="work")
        with session_folder(settings, saved, "firefox") as folder:
            assert folder == profile_dir(settings, "work", "firefox")
            (folder / "cookies").write_text("kept", encoding="utf-8")
        assert (folder / "cookies").read_text(encoding="utf-8") == "kept"

    def test_only_a_profiles_own_shortcuts_are_removed(self, tmp_path: Path) -> None:
        apps, profile = tmp_path / "apps", tmp_path / "throwaway"
        owners = {
            "Mine": profile / "-" / "Web Applications" / "_crx_abc",
            "Real Chrome": tmp_path / "Chrome" / "-" / "Web Applications" / "_crx_abc",
            "Lookalike": tmp_path / "throwaway-2" / "-" / "Web Applications",
        }
        for name, owner in owners.items():
            contents = apps / f"{name}.app" / "Contents"
            contents.mkdir(parents=True)
            with (contents / "Info.plist").open("wb") as handle:
                plistlib.dump({"CrAppModeUserDataDir": str(owner)}, handle)
        broken = apps / "Broken.app" / "Contents"
        broken.mkdir(parents=True)
        (broken / "Info.plist").write_text("not a plist", encoding="utf-8")
        assert remove_app_shortcuts(profile, apps, "darwin") == 1
        assert sorted(path.name for path in apps.iterdir()) == [
            "Broken.app",
            "Lookalike.app",
            "Real Chrome.app",
        ]
        assert remove_app_shortcuts(profile, tmp_path / "missing", "darwin") == 0

    def test_the_shortcuts_of_a_linux_desktop(self, tmp_path: Path) -> None:
        # There a shortcut is one file, which names the profile it opens.
        apps, profile = tmp_path / "applications", tmp_path / "throwaway"
        apps.mkdir()
        starts = "[Desktop Entry]\nExec=/opt/google/chrome/google-chrome "
        owners = {
            "chrome-abc-Default": f'"--user-data-dir={profile}" --app-id=abc',
            "chrome-def-Default": f"--user-data-dir={profile} --app-id=def",
            "chrome-real-Default": "--profile-directory=Default --app-id=abc",
            "chrome-like-Default": f"--user-data-dir={profile}-2 --app-id=abc",
            "firefox": f"--profile {profile}",
        }
        for name, how in owners.items():
            (apps / f"{name}.desktop").write_text(starts + how + "\n", "utf-8")
        assert remove_app_shortcuts(profile, apps, "linux") == 2
        assert sorted(path.stem for path in apps.iterdir()) == [
            "chrome-like-Default",
            "chrome-real-Default",
            "firefox",
        ]
        assert remove_app_shortcuts(profile, tmp_path / "missing", "linux") == 0

    def test_the_shortcuts_of_the_start_menu(self, tmp_path: Path) -> None:
        # Windows writes a shortcut's words two bytes to the letter.
        menu, profile = tmp_path / "Programs", tmp_path / "throwaway"
        (menu / "Chrome Apps").mkdir(parents=True)
        mine = f"--user-data-dir={profile}".encode("utf-16-le")
        like = f"--user-data-dir={profile}-2 --app-id=x".encode("utf-16-le")
        (menu / "Chrome Apps" / "Shop.lnk").write_bytes(b"L\x00\x01" + mine)
        (menu / "Chrome Apps" / "Other.lnk").write_bytes(b"L\x00\x01" + like)
        (menu / "Editor.lnk").write_bytes(
            b"L\x00\x01" + "C:\\editor".encode("utf-16-le")
        )
        assert remove_app_shortcuts(profile, menu, "win32") == 1
        assert sorted(path.name for path in menu.rglob("*.lnk")) == [
            "Editor.lnk",
            "Other.lnk",
        ]

    def test_unknown_browser_is_reported(self, tmp_path: Path) -> None:
        save_settings(tmp_path, {"capture": {"video": False}})
        text = (tmp_path / "pyproject.toml").read_text()
        (tmp_path / "pyproject.toml").write_text(
            text + '\n[tool.sentinel.browser]\nname = "netscape"\n'
        )
        settings = load_settings(tmp_path)
        with session.open_session(
            settings, settings_session(), headless=True
        ) as opened:
            assert opened.driver is None and "Unknown browser" in (opened.error or "")

    @pytest.mark.parametrize(
        ("name", "said", "shown"),
        [
            (
                "chrome",
                "Executable doesn't exist at C:\\pw\\ffmpeg-1013\\ffmpeg-win64.exe\n"
                "║ Video rendering requires ffmpeg binary. ║\n"
                "║     playwright install ffmpeg           ║",
                "Run: uv run playwright install ffmpeg ",
            ),
            (
                "chrome",
                "Executable doesn't exist at /pw/ffmpeg-1013/ffmpeg-linux",
                "Run: uv run playwright install ffmpeg ",
            ),
            (
                "chrome",
                "Failed to launch chromium because executable doesn't exist at "
                "C:\\my apps\\chrome.exe\nCall log:\n  - launching",
                "The browser program C:\\my apps\\chrome.exe is not there.",
            ),
            (
                "chromium",
                "\n║ Host system is missing dependencies to run browsers. ║\n"
                "║     sudo playwright install-deps                     ║",
                "Run: uv run playwright install-deps chromium",
            ),
            (
                "chromium",
                "Executable doesn't exist at /ffmpeg-x/chromium-1/chrome\n"
                "║     playwright install ║",
                "Chromium is not installed. Run: uv run playwright install chromium ",
            ),
            (
                "chrome",
                "Chromium distribution 'chrome' is not found at C:\\chrome.exe\n"
                'Run "playwright install chrome"',
                "Google Chrome is not installed. Run: uv run playwright install chrome ",
            ),
        ],
    )
    def test_a_failed_launch_names_what_is_missing(
        self, name: str, said: str, shown: str
    ) -> None:
        error = PlaywrightError(f"BrowserType.launch_persistent_context: {said}")
        assert shown in session._launch_error(error, name, BROWSERS[name])

    @pytest.mark.parametrize(
        ("said", "shown"),
        [
            (
                "Target page, context or browser has been closed\nBrowser logs:\n\n"
                "<launching> C:\\chrome.exe --headless\n<launched> pid=7\n"
                "[pid=7][err] Blocked by policy\nCall log:\n"
                "  - <launching> C:\\chrome.exe --headless\n  - <launched> pid=7\n"
                "  - [pid=7][err] Blocked by policy\n  - [pid=7] <kill>\n"
                "  - [pid=7] <process did exit: exitCode=2, signal=null>\n"
                "  - [pid=7] starting temporary directories cleanup\n",
                "Target page, context or browser has been closed Blocked by policy "
                "<process did exit: exitCode=2, signal=null>",
            ),
            (
                "Host system is missing dependencies!\n\n"
                "Full list of missing libraries:\n    mf.dll\n    evr.dll\n",
                "Host system is missing dependencies! "
                "Full list of missing libraries: mf.dll evr.dll",
            ),
            (
                "Executable doesn't exist at /ms-playwright/ffmpeg-1013/ffmpeg-linux\n"
                "╔═════════════════════════════════════╗\n"
                "║ Please update docker image as well. ║\n"
                "║ - required: playwright:v1.65.2      ║\n"
                "║                                     ║\n"
                "║ <3 Playwright Team                  ║\n"
                "╚═════════════════════════════════════╝",
                "Executable doesn't exist at /ms-playwright/ffmpeg-1013/ffmpeg-linux "
                "Please update docker image as well. - required: playwright:v1.65.2",
            ),
            ("spawn EFTYPE", "spawn EFTYPE"),
        ],
    )
    def test_any_other_failed_launch_keeps_what_playwright_said(
        self, said: str, shown: str
    ) -> None:
        error = PlaywrightError(f"BrowserType.launch_persistent_context: {said}")
        assert session._launch_error(error, "chrome", BROWSERS["chrome"]) == shown

    def test_a_long_browser_log_is_cut(self) -> None:
        said = "\n".join(f"line {number}" for number in range(500))
        shown = session._launch_error(
            PlaywrightError(said), "chrome", BROWSERS["chrome"]
        )
        assert shown.startswith("line 0 line 1 ") and shown.endswith(" …")
        assert len(shown) <= 600


class FakeContext:
    """Stands in for a browser context: cookies, open tabs and a close event."""

    def __init__(self, cookies: list[dict[str, Any]], waits: list[str]) -> None:
        self.stored = cookies
        self.pages = ["tab"]
        self.added: list[dict[str, Any]] = []
        self.gone = False
        self._waits = waits

    def cookies(self) -> list[dict[str, Any]]:
        if self.gone:
            raise PlaywrightError("Target page, context or browser has been closed")
        return self.stored

    def add_cookies(self, cookies: list[dict[str, Any]]) -> None:
        if cookies[0].get("name") == "bad":
            raise PlaywrightError("Invalid cookie fields")
        self.added += cookies

    def wait_for_event(self, event: str, timeout: float) -> None:
        assert (event, timeout) == ("close", 1000)
        step = self._waits.pop(0)
        if step == "tab closed":
            self.pages = []
        if step == "browser quit":
            self.gone = True
            return
        raise PlaywrightTimeout("still open")


SESSION = {"name": "sid", "value": "s1", "domain": "x.test", "path": "/", "expires": -1}
LASTING = {**SESSION, "name": "keep", "expires": 4102444800}


class TestSessionCookies:
    def test_only_session_cookies_are_saved_and_restored(self, tmp_path: Path) -> None:
        save_session_cookies(FakeContext([SESSION, LASTING], []), tmp_path)  # type: ignore[arg-type]
        saved = tmp_path / SESSION_COOKIES
        assert json.loads(saved.read_text(encoding="utf-8")) == [SESSION]
        if os.name != "nt":  # Windows keeps no such modes
            assert saved.stat().st_mode & 0o077 == 0  # readable by the owner only
        fresh = FakeContext([], [])
        assert restore_session_cookies(fresh, tmp_path) == 1  # type: ignore[arg-type]
        assert fresh.added == [SESSION]

    def test_a_cookie_the_browser_refuses_does_not_block_the_rest(
        self, tmp_path: Path
    ) -> None:
        cookies = [{**SESSION, "name": "bad"}, "junk", SESSION]
        (tmp_path / SESSION_COOKIES).write_text(json.dumps(cookies), encoding="utf-8")
        fresh = FakeContext([], [])
        assert restore_session_cookies(fresh, tmp_path) == 1  # type: ignore[arg-type]
        assert fresh.added == [SESSION]
        (tmp_path / SESSION_COOKIES).write_text("not json", encoding="utf-8")
        assert restore_session_cookies(fresh, tmp_path) == 0  # type: ignore[arg-type]
        assert restore_session_cookies(fresh, tmp_path / "none") == 0  # type: ignore[arg-type]

    def test_logging_out_empties_the_saved_cookies(self, tmp_path: Path) -> None:
        save_session_cookies(FakeContext([SESSION], []), tmp_path)  # type: ignore[arg-type]
        save_session_cookies(FakeContext([LASTING], []), tmp_path)  # type: ignore[arg-type]
        assert json.loads((tmp_path / SESSION_COOKIES).read_text()) == []

    def test_watching_ends_when_the_last_tab_is_closed(self, tmp_path: Path) -> None:
        context = FakeContext([SESSION], ["open", "open", "tab closed"])
        watch_until_closed(context, tmp_path)  # type: ignore[arg-type]
        assert not context.pages
        assert json.loads((tmp_path / SESSION_COOKIES).read_text()) == [SESSION]

    def test_cookies_survive_quitting_the_browser(self, tmp_path: Path) -> None:
        context = FakeContext([SESSION], ["open", "browser quit"])
        watch_until_closed(context, tmp_path)  # type: ignore[arg-type]
        save_session_cookies(context, tmp_path)  # type: ignore[arg-type]
        assert json.loads((tmp_path / SESSION_COOKIES).read_text()) == [SESSION]


def settings_session() -> session.SessionConfig:
    """A default clean session."""
    return session.SessionConfig()


def _result(status: Status = Status.PASSED, **extra: object) -> CardResult:
    step = StepResult(index=0, step_id="a", type="action", text="click", status=status)
    return CardResult(card_id="c", name="Card", started_at=NOW.isoformat(), steps=[step], **extra)  # type: ignore[arg-type]


class TestRunStore:
    def test_round_trip_with_new_fields(self, tmp_path: Path) -> None:
        store = RunStore(tmp_path / "runs.db")
        store.save("r1", _result(browser="firefox", headless=True, video="video.webm"))
        record = store.get("r1")
        assert record is not None
        assert (record.browser, record.headless, record.video) == (
            "firefox",
            True,
            "video.webm",
        )

    def test_the_latest_run_of_every_card(self, tmp_path: Path) -> None:
        store = RunStore(tmp_path / "runs.db")
        long_ago = _result(Status.FAILED)
        long_ago.card_id, long_ago.started_at = "old", "2026-01-01T10:00:00+00:00"
        store.save("first", long_ago)
        # More runs of another card than any list shows, all of them later.
        for number in range(520):
            run = _result()
            run.started_at = f"2026-11-18T12:{number // 60:02}:{number % 60:02}+00:00"
            store.save(f"r{number:03}", run)
        latest = store.last_by_card()
        assert set(latest) == {"old", "c"}
        # A card that last ran long ago still has its result on the board.
        assert (latest["old"].id, latest["old"].status) == ("first", "failed")
        assert latest["c"].id == "r519"
        # The steps are left out: no list of cards shows them.
        assert latest["c"].steps == [] and store.get("r519").steps != []  # type: ignore[union-attr]
        assert RunStore(tmp_path / "none.db").last_by_card() == {}

    def test_only_the_newest_runs_are_kept_when_a_limit_is_set(
        self, tmp_path: Path
    ) -> None:
        store, folders = RunStore(tmp_path / "runs.db"), tmp_path / "runs"
        outside = tmp_path / "keep.txt"
        outside.write_text("keep", encoding="utf-8")
        ids = [f"r{number}" for number in range(6)] + [".."]
        for number, run_id in enumerate(ids):
            run = _result()
            run.started_at = f"2026-11-18T12:00:{number:02}+00:00"
            store.save(run_id, run)
            if run_id != "..":
                (folders / run_id).mkdir(parents=True)
                (folders / run_id / "video.webm").write_bytes(b"film")
        # No limit: every run is kept, as before.
        assert store.prune(0, folders) == [] and len(store.recent()) == 7
        # A run given the id "..", newest of all, is kept; then it is the
        # oldest that go, with their folders.
        assert store.prune(3, folders) == ["r3", "r2", "r1", "r0"]
        assert [record.id for record in store.recent()] == ["..", "r5", "r4"]
        assert sorted(path.name for path in folders.iterdir()) == ["r4", "r5"]
        # An id that is no plain name removes its row and no folder.
        assert store.prune(2, folders) == ["r4"]
        assert store.prune(1, folders) == ["r5"]
        last = _result()
        last.started_at = "2026-11-18T13:00:00+00:00"
        store.save("newest", last)
        assert store.prune(1, folders) == [".."]
        assert outside.read_text(encoding="utf-8") == "keep" and folders.is_dir()
        assert load_settings(tmp_path).capture.keep_runs == 0

    def test_an_id_that_names_no_folder_of_its_own_removes_none(
        self, tmp_path: Path
    ) -> None:
        folders = tmp_path / "runs"
        (folders / "kept").mkdir(parents=True)
        assert runs.run_folder(folders, "20261118-120000-ab12cd") == (
            folders / "20261118-120000-ab12cd"
        )
        # An empty id would be the folder of every run; a path, or a name
        # Windows reads as another, would be some other folder.
        for odd in ("", ".", "..", "a/b", "../x", "a\\b", "C:", "C:x", "run.", " run"):
            assert runs.run_folder(folders, odd) is None, odd
        store = RunStore(tmp_path / "runs.db")
        for number, run_id in enumerate(["", "..", "a/b", "newest"]):
            run = _result()
            run.started_at = f"2026-11-18T12:00:{number:02}+00:00"
            store.save(run_id, run)
        assert store.prune(1, folders) == ["a/b", "..", ""]
        assert (folders / "kept").is_dir() and tmp_path.is_dir()

    def test_the_tables_are_looked_at_once(self, tmp_path: Path) -> None:
        path = tmp_path / "runs.db"
        store = RunStore(path)
        store.save("r1", _result())
        assert path in runs._LOOKED_AT  # pylint: disable=protected-access
        # Closed before the file is removed: Windows removes no file in use.
        with closing(sqlite3.connect(path)) as connection:
            listed = connection.execute("PRAGMA index_list(runs)").fetchall()
        assert {"runs_card", "runs_newest"} <= {row[1] for row in listed}
        # A file that was removed while the web app runs gets its tables again.
        path.unlink()
        assert store.recent() == []
        store.save("r2", _result())
        assert [record.id for record in store.recent()] == ["r2"]

    def test_old_database_is_upgraded(self, tmp_path: Path) -> None:
        path = tmp_path / "runs.db"
        with sqlite3.connect(path) as connection:
            connection.execute(
                "CREATE TABLE runs (id TEXT PRIMARY KEY, card_id TEXT NOT NULL, "
                "card_name TEXT NOT NULL, status TEXT NOT NULL, started_at TEXT NOT NULL, "
                "duration_ms INTEGER NOT NULL, input_tokens INTEGER NOT NULL, "
                "output_tokens INTEGER NOT NULL, cost_usd REAL NOT NULL, "
                "healed INTEGER NOT NULL, error TEXT, steps_json TEXT NOT NULL)"
            )
            connection.execute(
                "INSERT INTO runs VALUES ('old','c','Card','passed','2026-11-01T10:00:00+00:00',"
                "5,0,0,0,0,NULL,'[]')"
            )
        store = RunStore(path)
        old = store.get("old")
        assert old is not None and (old.browser, old.headless, old.video) == (
            "",
            False,
            None,
        )
        store.save("new", _result(browser="chrome"))
        assert [record.id for record in store.since("2026-11-10T00:00:00+00:00")] == [
            "new"
        ]


def _record(
    run_id: str, when: str, status: str = "passed", **extra: object
) -> RunRecord:
    values: dict[str, object] = {
        "id": run_id,
        "card_id": "c1",
        "card_name": "Checkout",
        "status": status,
        "started_at": when,
        "duration_ms": 1000,
        "input_tokens": 0,
        "output_tokens": 0,
        "cost_usd": 0.0,
        "healed": False,
        "error": None,
    }
    return RunRecord(**{**values, **extra})  # type: ignore[arg-type]


class TestReport:
    def test_cards_come_latest_run_first_and_sort_by_any_column(self) -> None:
        records = [
            _record("a1", "2026-11-18T09:00:00+00:00", duration_ms=9000),
            _record("a2", "2026-11-14T09:00:00+00:00", "failed", cost_usd=0.5),
            _record(
                "b1", "2026-11-17T09:00:00+00:00", card_id="c2", card_name="basket"
            ),
            _record("z1", "2026-11-16T09:00:00+00:00", card_id="c3", card_name="Zoom"),
            _record("z2", "2026-11-15T09:00:00+00:00", card_id="c3", card_name="Zoom"),
            _record("z3", "2026-11-13T09:00:00+00:00", card_id="c3", card_name="Zoom"),
        ]
        cards = build_report(records, 7, NOW).cards

        def names(by: str, descending: bool | None = None) -> list[str]:
            return [card.name for card in sort_cards(cards, by, descending)]

        assert [card.name for card in cards] == ["Checkout", "basket", "Zoom"]
        assert names("last_run", False) == ["Zoom", "basket", "Checkout"]
        assert names("name") == ["basket", "Checkout", "Zoom"]
        assert names("name", True) == ["Zoom", "Checkout", "basket"]
        assert names("runs") == ["Zoom", "Checkout", "basket"]
        assert names("avg_time") == ["Checkout", "basket", "Zoom"]
        assert names("cost") == ["Checkout", "basket", "Zoom"]
        # Equal values stay in alphabetical order, whichever way round.
        assert names("pass_rate") == ["Checkout", "basket", "Zoom"]
        assert names("pass_rate", True) == ["basket", "Zoom", "Checkout"]
        assert names("no such column") == ["Checkout", "basket", "Zoom"]

    def test_counts_days_and_previous_period(self) -> None:
        failing_step = {
            "status": "failed",
            "text": "click Pay",
            "message": "Could not find Pay",
            "details": [
                {"id": "label", "help": "Labels", "impact": "critical", "nodes": 2}
            ],
        }
        records = [
            _record("a", "2026-11-18T09:00:00+00:00", cost_usd=0.02, input_tokens=100),
            _record("b", "2026-11-17T09:00:00+00:00", "failed", steps=[failing_step]),
            _record("c", "2026-11-17T10:00:00+00:00", "error", healed=True),
            _record("d", "2026-11-16T09:00:00+00:00", card_id="c2", card_name="Login"),
            _record("p1", "2026-11-08T09:00:00+00:00"),  # previous 7 days
            _record("p2", "2026-11-07T09:00:00+00:00", "failed"),
            _record("old", "2026-10-01T09:00:00+00:00", "failed"),  # ignored
        ]
        report = build_report(records, 7, NOW)
        assert (report.total, report.passed, report.failed, report.error) == (
            4,
            2,
            1,
            1,
        )
        assert (
            report.healed == 1
            and report.cost_usd == 0.02
            and report.input_tokens == 100
        )
        assert report.pass_rate == 0.5 and report.pass_rate_change == 0.0
        assert (report.previous_total, report.previous_passed) == (2, 1)
        assert (
            len(report.daily) == 7 and report.daily[-1].day.isoformat() == "2026-11-18"
        )
        assert [(day.passed, day.error, day.failed) for day in report.daily[-3:]] == [
            (1, 0, 0),
            (0, 1, 1),
            (1, 0, 0),
        ]
        assert [card.name for card in report.cards] == [
            "Checkout",
            "Login",
        ]  # latest run first
        checkout = report.cards[0]
        assert (checkout.runs, checkout.passed, checkout.last_status) == (
            3,
            1,
            "passed",
        )
        assert checkout.recent == ["failed", "error", "passed"]
        failure = report.step_failures[0]
        assert (failure.step_text, failure.count, failure.last_run_id) == (
            "click Pay",
            1,
            "b",
        )
        assert (report.violations[0].rule, report.violations[0].elements) == (
            "label",
            2,
        )

    def test_empty_history(self) -> None:
        report = build_report([], 30, NOW)
        assert report.total == 0 and report.pass_rate is None
        assert report.pass_rate_change is None and len(report.daily) == 30

    def test_flaky_needs_repeated_flips(self) -> None:
        stamps = [f"2026-11-{day:02d}T09:00:00+00:00" for day in (14, 15, 16, 17)]
        steady = [_record(str(i), stamp) for i, stamp in enumerate(stamps)]
        mixed = [
            _record(str(i), stamp, "passed" if i % 2 else "failed")
            for i, stamp in enumerate(stamps)
        ]
        one_blip = [
            _record(str(i), stamp, "failed" if i == 1 else "passed")
            for i, stamp in enumerate(stamps)
        ]
        assert not build_report(steady, 7, NOW).cards[0].flaky
        assert not build_report(one_blip, 7, NOW).cards[0].flaky
        assert build_report(mixed, 7, NOW).cards[0].flaky


class TestChartHelpers:
    @pytest.mark.parametrize(
        ("highest", "ticks"),
        [
            (0, [0, 1]),
            (3, [0, 1, 2, 3]),
            (7, [0, 2, 4, 6, 8]),
            (18, [0, 5, 10, 15, 20]),
            (40, [0, 10, 20, 30, 40]),
            (130, [0, 50, 100, 150]),
        ],
    )
    def test_axis_ticks_are_round(self, highest: int, ticks: list[int]) -> None:
        assert axis_ticks(highest) == ticks

    def test_date_labels_thin_out_but_keep_the_last_day(self) -> None:
        assert labelled_days(7) == set(range(7))
        labels = labelled_days(30)
        assert 29 in labels and len(labels) <= 8

    def test_day_summary(self) -> None:
        report = build_report([_record("a", "2026-11-18T09:00:00+00:00")], 7, NOW)
        assert day_summary(report.daily[-1]) == (
            "Wed 18 Nov: 1 passed, 0 could not run, 0 failed"
        )
        assert day_summary(report.daily[0]).endswith("no runs")


class TestRunsAtTheEdges:
    def test_a_limit_that_removes_nothing(self, tmp_path: Path) -> None:
        store, folders = RunStore(tmp_path / "runs.db"), tmp_path / "runs"
        assert store.prune(5, folders) == []  # no run yet
        for number in range(3):
            run = _result()
            run.started_at = f"2026-11-18T12:00:0{number}+00:00"
            store.save(f"r{number}", run)
            (folders / f"r{number}").mkdir(parents=True)
        for keep in (3, 4, 1000, 0, -1):
            assert store.prune(keep, folders) == [], keep
        assert len(store.recent()) == 3 and len(list(folders.iterdir())) == 3

    def test_without_a_folder_only_the_history_is_shortened(
        self, tmp_path: Path
    ) -> None:
        store, folders = RunStore(tmp_path / "runs.db"), tmp_path / "runs"
        for number in range(3):
            run = _result()
            run.started_at = f"2026-11-18T12:00:0{number}+00:00"
            store.save(f"r{number}", run)
            (folders / f"r{number}").mkdir(parents=True)
        assert store.prune(1) == ["r1", "r0"]
        assert len(list(folders.iterdir())) == 3
        # A run whose folder was never made, or is gone, is removed all the same.
        run = _result()
        run.started_at = "2026-11-18T12:00:09+00:00"
        store.save("no-folder", run)
        assert store.prune(1, folders) == ["r2"] and not (folders / "r2").exists()

    def test_runs_started_in_the_same_moment(self, tmp_path: Path) -> None:
        store = RunStore(tmp_path / "runs.db")
        for run_id in ("b", "c", "a"):
            store.save(run_id, _result())  # all at NOW
        # The same order every time: by id, where the time says nothing.
        assert [record.id for record in store.recent()] == ["c", "b", "a"]
        assert store.last_by_card()["c"].id == "c"
        assert store.prune(1) == ["b", "a"]

    def test_the_latest_run_is_the_one_saved_again(self, tmp_path: Path) -> None:
        store = RunStore(tmp_path / "runs.db")
        store.save("r1", _result(Status.FAILED))
        store.save("r1", _result(Status.PASSED))  # the same run, written again
        latest = store.last_by_card()
        assert len(latest) == 1 and latest["c"].status == "passed"
        assert len(store.recent()) == 1


class TestShortcutsAtTheEdges:
    def test_a_file_names_a_folder_only_when_it_names_all_of_it(
        self, tmp_path: Path
    ) -> None:
        names = session._names  # pylint: disable=protected-access
        profile = tmp_path / "sentinel-clean-ab12"
        text = str(profile)
        assert names(f"--user-data-dir={text}".encode(), profile)  # at the very end
        assert names(f"{text}/Default".encode(), profile)
        assert names(f'"{text}" --app-id=x'.encode(), profile)
        # A look-alike first, the folder itself after it: found.
        assert names(f"{text}-2 and {text} ".encode(), profile)
        for longer in (f"{text}2", f"{text}-2", f"{text}.bak", f"{text}_old"):
            assert not names(longer.encode(), profile), longer
        assert not names(b"", profile) and not names(b"\x00\xff\x00", profile)
        # Two bytes to the letter, as Windows writes a shortcut.
        assert names(f"{text} ".encode("utf-16-le"), profile)
        assert not names(f"{text}-2".encode("utf-16-le"), profile)

    def test_a_shortcut_that_cannot_be_read_is_left(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        apps, profile = tmp_path / "applications", tmp_path / "throwaway"
        apps.mkdir()
        mine = apps / "chrome-abc-Default.desktop"
        mine.write_text(f"Exec=chrome --user-data-dir={profile}\n", encoding="utf-8")
        (apps / "chrome-dir.desktop").mkdir()  # a folder of that name
        assert remove_app_shortcuts(profile, apps, "linux") == 1
        mine.write_text(f"Exec=chrome --user-data-dir={profile}\n", encoding="utf-8")

        def locked(self: Path, missing_ok: bool = False) -> None:
            raise PermissionError(self)

        monkeypatch.setattr(Path, "unlink", locked)
        assert remove_app_shortcuts(profile, apps, "linux") == 0
        assert mine.is_file()

    def test_where_the_shortcuts_of_each_system_are(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        files = session._shortcut_files  # pylint: disable=protected-access
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "share"))
        (tmp_path / "share" / "applications").mkdir(parents=True)
        (tmp_path / "share" / "applications" / "chrome-a-Default.desktop").touch()
        (tmp_path / "share" / "applications" / "firefox.desktop").touch()
        assert [path.name for path in files("linux", None)] == [
            "chrome-a-Default.desktop"
        ]
        menu = (
            tmp_path / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs"
        )
        (menu / "Chrome Apps").mkdir(parents=True)
        (menu / "Chrome Apps" / "Shop.lnk").touch()
        (menu / "Editor.lnk").touch()
        (menu / "Chrome Apps" / "deeper" / "no").mkdir(parents=True)
        monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
        assert sorted(path.name for path in files("win32", None)) == [
            "Editor.lnk",
            "Shop.lnk",
        ]
