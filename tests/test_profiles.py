"""Saved profiles: a fixed id on disk, a name and start page that can change."""

import asyncio
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from sentinel import profiles
from sentinel.config import Settings
from sentinel.profiles import (
    Profile,
    META_NAME,
    create_profile,
    delete_profile,
    find_profile,
    list_profiles,
    normalise_url,
    profile_dir,
    update_profile,
)
from sentinel.cards import CardLoad, CardStore
from sentinel.models import Card, SessionConfig
from sentinel.ui.pages import profiles as page
from sentinel.ui.pages.profiles import launch_problem, start_browser


class TestCreate:
    def test_new_profile_gets_its_own_id_and_keeps_the_start_page(
        self, settings: Settings
    ) -> None:
        saved = create_profile(settings, "  Portal sandbox ", "example.com/login")
        profile = saved.profile
        assert profile is not None and saved.error is None
        assert (profile.name, profile.url) == (
            "Portal sandbox",
            "https://example.com/login",
        )
        assert profile.id != profile.name and len(profile.id) == 12
        folder = settings.profiles_dir / profile.id
        assert json.loads((folder / META_NAME).read_text(encoding="utf-8")) == {
            "name": "Portal sandbox",
            "url": "https://example.com/login",
        }
        assert list_profiles(settings) == [profile]

    def test_name_is_needed_and_must_be_free(self, settings: Settings) -> None:
        assert create_profile(settings, "   ").error == "Give the profile a name"
        first = create_profile(settings, "Work").profile
        assert first is not None
        taken = create_profile(settings, "work")
        assert not taken.success and "already called 'Work'" in (taken.error or "")
        # A name equal to another profile's id would make references ambiguous.
        assert not create_profile(settings, first.id).success
        assert len(list_profiles(settings)) == 1

    def test_start_page_gets_a_scheme(self) -> None:
        assert normalise_url("  ") == ""
        assert normalise_url("example.com") == "https://example.com"
        assert normalise_url("localhost:3000/x") == "http://localhost:3000/x"
        assert normalise_url("http://a.test/") == "http://a.test/"


class TestChange:
    def test_rename_keeps_the_id_the_folder_and_the_logins(
        self, settings: Settings
    ) -> None:
        profile = create_profile(settings, "Old name", "https://a.test").profile
        assert profile is not None
        cookies = profile_dir(settings, profile.id, "chrome") / "Cookies"
        cookies.parent.mkdir(parents=True)
        cookies.write_text("signed in", encoding="utf-8")
        changed = update_profile(settings, profile.id, "New name", "b.test/start")
        assert changed.profile is not None
        assert changed.profile.id == profile.id
        assert changed.profile.url == "https://b.test/start"
        assert [saved.name for saved in list_profiles(settings)] == ["New name"]
        assert cookies.read_text(encoding="utf-8") == "signed in"
        # A card that stored the id still lands in the same folder.
        assert profile_dir(settings, profile.id, "chrome") == cookies.parent

    def test_rename_cannot_take_another_profiles_name(self, settings: Settings) -> None:
        one = create_profile(settings, "One").profile
        two = create_profile(settings, "Two").profile
        assert one is not None and two is not None
        assert not update_profile(settings, two.id, "ONE", "").success
        assert update_profile(settings, two.id, "Two", "x.test").success  # own name
        assert not update_profile(settings, "missing", "Three", "").success
        assert not update_profile(settings, "../outside", "Three", "").success

    def test_start_page_can_be_cleared(self, settings: Settings) -> None:
        profile = create_profile(settings, "Work", "https://a.test").profile
        assert profile is not None
        assert update_profile(settings, profile.id, "Work", "").profile == (
            find_profile(settings, profile.id)
        )
        assert find_profile(settings, "Work").url == ""  # type: ignore[union-attr]


class TestOlderProfiles:
    """Profiles made before ids existed are folders named after the profile."""

    def test_folder_without_details_is_listed_under_its_own_name(
        self, settings: Settings
    ) -> None:
        (settings.profiles_dir / "Portal" / "chrome").mkdir(parents=True)
        (profile,) = list_profiles(settings)
        assert (profile.id, profile.name, profile.url) == ("Portal", "Portal", "")

    def test_it_can_be_renamed_in_place(self, settings: Settings) -> None:
        folder = settings.profiles_dir / "Portal"
        (folder / "chrome").mkdir(parents=True)
        changed = update_profile(settings, "Portal", "Customer portal", "a.test")
        assert changed.profile is not None and changed.profile.id == "Portal"
        assert (folder / "chrome").is_dir()
        # Cards written with the old name or the new one both still find it.
        for reference in ("Portal", "Customer portal", "customer PORTAL"):
            assert profile_dir(settings, reference) == folder

    def test_unreadable_details_fall_back_to_the_folder_name(
        self, settings: Settings
    ) -> None:
        folder = settings.profiles_dir / "abc"
        folder.mkdir(parents=True)
        (folder / META_NAME).write_text("[not, an, object", encoding="utf-8")
        assert list_profiles(settings)[0].name == "abc"


class TestLookup:
    def test_id_wins_over_name(self, settings: Settings) -> None:
        (settings.profiles_dir / "work").mkdir(parents=True)
        update_profile(settings, "work", "Old laptop", "")
        assert find_profile(settings, "work").name == "Old laptop"  # type: ignore[union-attr]
        assert find_profile(settings, "nobody") is None

    def test_unknown_reference_gets_a_folder_named_after_it(
        self, settings: Settings
    ) -> None:
        assert profile_dir(settings, "Team A!") == settings.profiles_dir / "Team-A"
        assert not (settings.profiles_dir / "Team-A").exists()


class TestDelete:
    def test_delete_removes_only_a_real_profile_folder(
        self, settings: Settings, tmp_path: Path
    ) -> None:
        profile = create_profile(settings, "Gone").profile
        assert profile is not None
        outside = tmp_path / "keep.txt"
        outside.write_text("keep", encoding="utf-8")
        assert not delete_profile(settings, "..")
        assert not delete_profile(settings, "")
        assert not delete_profile(settings, "missing")
        assert delete_profile(settings, profile.id)
        assert list_profiles(settings) == [] and outside.is_file()

    def test_a_profile_whose_files_are_in_use_says_so(
        self, settings: Settings, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Windows removes no file that a browser still has open.
        profile = create_profile(settings, "Open").profile
        assert profile is not None

        def in_use(folder: Path) -> None:
            raise PermissionError(f"{folder} is in use")

        monkeypatch.setattr(profiles.shutil, "rmtree", in_use)
        with pytest.raises(OSError, match="is in use"):
            delete_profile(settings, profile.id)
        assert [found.id for found in list_profiles(settings)] == [profile.id]


def _started(script: str, within: float) -> tuple[int | None, str | None]:
    """How a browser that runs ``script`` is reported after ``within`` seconds."""

    async def start() -> tuple[int | None, str | None]:
        command = [sys.executable, "-c", script]
        process, problem = await start_browser(command, Path.cwd(), within)
        code = process.returncode
        if code is None:
            process.kill()
            await process.wait()
        return code, problem

    # A thread of its own: the session's browser holds an event loop on this one.
    with ThreadPoolExecutor(1) as worker:
        return worker.submit(asyncio.run, start()).result()


class TestOpeningABrowser:
    def test_a_browser_that_is_not_installed_says_why(self) -> None:
        script = (
            "import sys; print('starting', file=sys.stderr); "
            "print('Google Chrome is not installed. Run: uv run playwright "
            "install chrome', file=sys.stderr); sys.exit(1)"
        )
        code, problem = _started(script, 10.0)
        assert code == 1
        assert problem == (
            "Google Chrome is not installed. Run: uv run playwright install chrome"
        )

    def test_a_browser_still_open_is_not_a_problem(self) -> None:
        code, problem = _started("import time; time.sleep(30)", 0.5)
        assert code is None and problem is None

    def test_a_window_closed_at_once_is_not_a_problem(self) -> None:
        assert _started("pass", 10.0) == (0, None)

    def test_a_failure_without_a_message_is_still_a_failure(self) -> None:
        assert launch_problem(2, ["", "  "]) == ""
        assert launch_problem(1, ["first", "last  "]) == "last"
        assert launch_problem(0, ["noise"]) is None
        assert launch_problem(None, []) is None


class TestTheProfilesPage:
    def test_the_cards_are_read_once_and_the_timer_reads_none(
        self, settings: Settings, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        work = create_profile(settings, "Work").profile
        home = create_profile(settings, "Home").profile
        assert work is not None and home is not None
        store = CardStore(settings.cards_dir)
        by_id = SessionConfig(mode="profile", profile=work.id)
        by_name = SessionConfig(mode="profile", profile=" home ")
        store.save(Card(name="By id", session=by_id), permanent=True)
        store.save(Card(name="By name", session=by_name), permanent=True)
        store.save(Card(name="Clean"), permanent=True)
        asked: list[int] = []

        class Counting(CardStore):
            def list(self) -> list[CardLoad]:
                asked.append(1)
                return super().list()

        monkeypatch.setattr(page, "get_cards", lambda: Counting(settings.cards_dir))
        monkeypatch.setattr(page, "get_settings", lambda: settings)
        # However many profiles there are, every card is read once for them all.
        rows = page._rows()  # pylint: disable=protected-access
        assert len(asked) == 1 and len(rows) == 2
        users = page._users([work, home])  # pylint: disable=protected-access
        assert users == {work.id: ["By id"], home.id: ["By name"]}
        # What the page looks at every two seconds reads no card at all.
        asked.clear()
        looked = page._look()  # pylint: disable=protected-access
        assert asked == []
        assert sorted(look[1] for look in looked) == ["Home", "Work"]
        assert not any(look[3] for look in looked)  # no browser window is open


class TestTheProfilesPageAtTheEdges:
    def test_whose_cards_are_whose(
        self, settings: Settings, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        first = create_profile(settings, "Work").profile
        assert first is not None
        # A second profile whose name is the id of the first: the id wins.
        named_like_an_id = Profile("p2", first.id, "")
        twin = Profile("p3", "work", "")
        store = CardStore(settings.cards_dir)
        for name, wanted in (
            ("By id", first.id),
            ("By name, in capitals", "WORK"),
            ("Of nobody", "retired"),
            ("With no profile named", ""),
        ):
            session_of = SessionConfig(mode="profile", profile=wanted or None)
            store.save(Card(name=name, session=session_of), permanent=True)
        store.save(Card(name="Clean"), permanent=True)
        (settings.cards_dir / "broken.card.yaml").write_text("- no card\n", "utf-8")
        monkeypatch.setattr(page, "get_cards", lambda: CardStore(settings.cards_dir))
        users = page._users(
            [first, named_like_an_id, twin]
        )  # pylint: disable=protected-access
        # Of two profiles with one name, the first has the cards.
        assert users == {
            first.id: ["By id", "By name, in capitals"],
            "p2": [],
            "p3": [],
        }
        assert page._users([]) == {}  # pylint: disable=protected-access
