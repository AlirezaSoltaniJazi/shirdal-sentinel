"""Test data, the system page, the search and the page filters (no browser)."""

import io
import os
import random
import re
import subprocess
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from faker import Faker

import sentinel
from sentinel import devices, programs, system_info
from sentinel.cards import CardLoad
from sentinel.cli import build_parser
from sentinel.compiler import claude_cli
from sentinel.compiler.claude_cli import ClaudeCli, claude_program
from sentinel.config import BROWSERS, DEVICES, NETWORKS, ClaudeSettings
from sentinel.locator_store import ElementRow
from sentinel.models import Card, Step, StepType
from sentinel.profiles import Profile
from sentinel.runs import RunRecord
from sentinel.testdata import (
    COUNTRIES,
    FIELDS,
    generate,
    national_number,
    random_number,
)
from sentinel.ui.components.card_settings import (
    device_choices,
    own_or_settings,
    parse_wait,
)
from sentinel.ui.components.step_options import (
    READY_ACTIONS,
    ready_action_of,
    use_ready_action,
)
from sentinel.ui.guide import Section, guide_sections
from sentinel.ui.layout import NAV_ITEMS
from sentinel.ui.list_filters import (
    RunsView,
    cards_matching,
    filter_elements,
    filter_profiles,
    filter_runs,
    run_counts,
    run_marks,
    runs_view_from,
)
from sentinel.ui.search import PAGES, search, snippet


class TestTestData:
    def test_every_field_for_every_country(self) -> None:
        for country, info in COUNTRIES.items():
            data = generate(country, digits=7, seed=11)
            assert set(FIELDS) <= set(data), country
            assert data["phone"] == f"+{info.calling_code} {data['phone_local']}"
            assert data["phone_local"].isdigit() and 6 <= len(data["phone_local"]) <= 12
            assert data["first_name"] and data["city"] and data["postcode"], country
            assert re.fullmatch(r"[A-Za-z0-9_]+@example\.com", data["email"]), data[
                "email"
            ]
            assert len(data["number"]) == 7 and data["number"][0] != "0"
            assert re.fullmatch(r"[0-9a-f-]{36}", data["uuid"])

    def test_only_countries_with_local_addresses_and_phones_are_offered(self) -> None:
        for country in COUNTRIES:
            modules = {
                type(provider).__module__ for provider in Faker(country).providers
            }
            for kind in ("address", "phone_number"):
                assert f"faker.providers.{kind}.{country}" in modules, (country, kind)

    def test_the_same_seed_gives_the_same_person(self) -> None:
        assert generate("de_DE", seed=4) == generate("de_DE", seed=4)
        assert generate("de_DE", seed=4) != generate("de_DE", seed=5)
        assert generate("de_DE")["uuid"] != generate("de_DE")["uuid"]

    def test_dates_are_written_the_countrys_way(self) -> None:
        patterns = {
            "en_GB": r"\d{2}/\d{2}/\d{4}",
            "de_DE": r"\d{2}\.\d{2}\.\d{4}",
            "nl_NL": r"\d{2}-\d{2}-\d{4}",
            "sv_SE": r"\d{4}-\d{2}-\d{2}",
            "ja_JP": r"\d{4}-\d{2}-\d{2}",  # not known here: the international form
        }
        for country, pattern in patterns.items():
            assert re.fullmatch(
                pattern, generate(country, seed=2)["birth_date"]
            ), country
        american = generate("en_US", seed=2)["birth_date"]
        british = generate("en_GB", seed=2)["birth_date"]
        assert american != british  # month first in one, day first in the other

    @pytest.mark.parametrize(
        ("raw", "code", "national"),
        [
            ("+44(0)114 4960008", "44", "1144960008"),
            ("(07700)900531", "44", "7700900531"),
            ("(+30) 6997919074", "30", "6997919074"),
            ("0049 (0)4177 763170", "49", "4177763170"),
            ("351 91 234 5678", "351", "912345678"),
            ("030 123 456 x99", "49", "30123456"),
        ],
    )
    def test_a_phone_number_without_its_country_code(
        self, raw: str, code: str, national: str
    ) -> None:
        assert national_number(raw, code) == national

    def test_a_random_number_has_the_length_asked_for(self) -> None:
        source = random.Random(1)
        assert [len(random_number(length, source)) for length in (1, 5, 30, 99, 0)] == [
            1,
            5,
            30,
            30,
            1,
        ]

    def test_an_own_domain_and_an_unknown_country(self) -> None:
        assert generate("de_DE", domain=" mail.example.org ", seed=1)["email"].endswith(
            "@mail.example.org"
        )
        assert generate("xx_XX", seed=1) == generate("en_GB", seed=1)
        # A name in another alphabet cannot stand in an address: a made-up one does.
        assert re.fullmatch(
            r"user\d{6}@example\.com", generate("el_GR", seed=1)["email"]
        )


class TestVersions:
    def test_one_version_everywhere(self, capsys: pytest.CaptureFixture[str]) -> None:
        version = system_info.sentinel_version()
        assert re.fullmatch(r"\d+\.\d+\.\d+", version)
        assert sentinel.__version__ == version
        with pytest.raises(SystemExit):
            build_parser().parse_args(["--version"])
        assert capsys.readouterr().out.strip() == f"sentinel {version}"

    def test_the_changelog_and_the_version_go_together(self) -> None:
        path = system_info.changelog_path()
        assert path is not None
        listed = system_info.releases(path.read_text(encoding="utf-8"))
        # What is not released yet is written under [Unreleased], at the top:
        # the release workflow turns that section into the new version.
        assert listed[0][0] == system_info.UNRELEASED
        released = [version for version, _, _ in listed[1:]]
        numbers = [tuple(map(int, version.split("."))) for version in released]
        assert numbers == sorted(numbers, reverse=True)
        assert all(
            re.fullmatch(r"\d{4}-\d{2}-\d{2}", date) for _, date, _ in listed[1:]
        )
        if released:
            # The workflow raises both at once, so they can never differ.
            assert released[0] == system_info.sentinel_version()

    def test_releases_are_read_from_a_changelog(self) -> None:
        text = (
            "# Changelog\n\nintro\n\n## [Unreleased]\n\n- soon\n\n"
            "## [1.2.0] - 2026-12-01\n\n- new\n\n## [1.1.9] - 2026-11-30\n\n- fix\n"
        )
        assert system_info.releases(text) == [
            ("Unreleased", "", "- soon"),
            ("1.2.0", "2026-12-01", "- new"),
            ("1.1.9", "2026-11-30", "- fix"),
        ]
        assert system_info.releases("# Changelog\n\n## [Unreleased]\n") == [
            ("Unreleased", "", "")
        ]

    def test_the_release_workflow_is_the_one_that_raises_the_version(self) -> None:
        workflow = (
            Path(__file__).parents[1] / ".github" / "workflows" / "bump-version.yml"
        )
        text = workflow.read_text(encoding="utf-8")
        for needed in ("release:patch", "release:minor", "release:major"):
            assert needed in text
        # It changes the three files that carry the version, then tags.
        assert "git add pyproject.toml uv.lock CHANGELOG.md" in text
        assert 'git tag "v${VERSION}"' in text and "gh release create" in text

    def test_what_is_installed(self) -> None:
        names = {part.name: part.version for part in system_info.libraries()}
        assert set(names) == set(system_info.LIBRARIES)
        assert all(re.match(r"\d+\.", version) for version in names.values()), names
        assert re.match(r"\d+\.\d+", system_info.axe_version())
        assert [part.name for part in system_info.environment()][:2] == [
            "Python",
            "Operating system",
        ]

    def test_which_version_is_newer(self) -> None:
        assert system_info.is_newer("1.66.0", "1.65.2")
        assert system_info.is_newer("2.0", "1.99.9")
        assert not system_info.is_newer("1.65.2", "1.65.2")
        assert not system_info.is_newer("1.65.1", "1.65.2")
        assert not system_info.is_newer("2.0.0rc1", "1.0.0")  # a preview
        assert not system_info.is_newer("", "1.0.0")

    def test_the_upgrade_command(self) -> None:
        assert system_info.upgrade_command("pytest") == (
            "uv lock --upgrade-package pytest && uv sync"
        )
        assert system_info.upgrade_command("playwright").endswith(
            "&& uv run playwright install"
        )

    def test_a_failed_check_is_empty_not_an_error(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def offline(*args: Any, **kwargs: Any) -> Any:
            raise OSError("no network")

        monkeypatch.setattr(system_info.urllib.request, "urlopen", offline)
        assert system_info.latest_version("pytest") == ""


def _load(card_id: str, name: str, **fields: Any) -> CardLoad:
    card = Card(name=name, **fields)
    card.id = card_id
    return CardLoad(card=card)


class TestSearch:
    LOADS = [
        _load("login", "Sign in", tags=["smoke"], group="Portal"),
        _load(
            "report",
            "Monthly report",
            description="Open the report and wait until the spinner is gone.",
        ),
        _load(
            "order",
            "Order a record",
            steps=[
                Step(type=StepType.NAVIGATE, text="open the shop"),
                Step(type=StepType.ACTION, text="wait 5 seconds"),
            ],
        ),
    ]
    SECTIONS = (
        Section("Steps", "steps", "An action clicks, types or **waits**."),
        Section("Waiting", "waiting", "Implicit and explicit."),
    )
    PROFILES = [Profile("work", "Work account", "https://portal.test/login")]

    def find(self, query: str) -> list[tuple[str, str, str]]:
        hits = search(query, self.LOADS, self.SECTIONS, self.PROFILES)
        return [(hit.kind, hit.title, hit.link) for hit in hits]

    def test_a_word_is_found_in_every_part_of_the_app(self) -> None:
        assert self.find("wait") == [
            ("Page", "Settings", "/settings"),
            ("Guide", "Steps", "/guide#steps"),
            ("Guide", "Waiting", "/guide#waiting"),
            ("Card", "Monthly report", "/card/report"),
            ("Card", "Order a record", "/card/order"),
        ]

    def test_what_a_hit_says_about_itself(self) -> None:
        hits = {
            hit.title: hit.detail
            for hit in search("wait", self.LOADS, self.SECTIONS, [])
        }
        assert hits["Waiting"] == "Guide section"
        assert "waits" in hits["Steps"]
        assert hits["Order a record"] == "Step 2: wait 5 seconds"
        assert "wait until the spinner" in hits["Monthly report"]

    def test_cards_by_name_tag_and_group_and_profiles(self) -> None:
        assert self.find("smoke") == [("Card", "Sign in", "/card/login")]
        assert self.find("portal") == [
            ("Card", "Sign in", "/card/login"),
            ("Profile", "Work account", "/profiles"),
        ]
        assert self.find("SIGN in portal") == [("Card", "Sign in", "/card/login")]

    def test_too_little_finds_nothing(self) -> None:
        assert self.find("") == [] and self.find("w") == [] and self.find("zzzz") == []

    def test_every_page_of_the_bar_can_be_found(self) -> None:
        assert {name for name, _, _ in PAGES} == {label for label, _, _ in NAV_ITEMS}
        for name, link, _ in PAGES:
            assert (("Page", name, link)) in self.find(name), name
        assert ("Guide", "Localization", "/guide#localization") in [
            (hit.kind, hit.title, hit.link)
            for hit in search("localization", [], guide_sections(), [])
        ]

    def test_a_snippet_shows_the_text_around_the_word(self) -> None:
        text = "A long text. " * 20 + "Here the **needle** is. " + "More text. " * 20
        found = snippet(text, "needle")
        assert "needle" in found and found.startswith("…") and found.endswith("…")
        assert "**" not in found and len(found) < 100


def _run(run_id: str, status: str, when: datetime, **more: Any) -> RunRecord:
    stamp = when.astimezone(UTC).isoformat(timespec="seconds")
    values = {"duration_ms": 1000, "cost_usd": 0.0, "input_tokens": 0, "healed": False}
    values |= more
    return RunRecord(
        run_id,
        values.pop("card_id", "login"),
        values.pop("card_name", "Sign in"),
        status,
        stamp,
        values.pop("duration_ms"),
        values.pop("input_tokens"),
        0,
        values.pop("cost_usd"),
        values.pop("healed"),
        None,
        **values,
    )


class TestRunFilters:
    NOW = datetime(2026, 11, 28, 15, 0).astimezone()
    RUNS = [
        _run("a", "passed", NOW - timedelta(hours=1), duration_ms=9000),
        _run("b", "failed", NOW - timedelta(days=2), healed=True, card_name="Orders"),
        _run("c", "stopped", NOW - timedelta(days=10), cost_usd=0.4, input_tokens=900),
        _run("d", "odd", NOW - timedelta(days=40), video="video.webm"),
    ]

    def ids(self, **view: Any) -> list[str]:
        return [run.id for run in filter_runs(self.RUNS, RunsView(**view), self.NOW)]

    def test_newest_first_unless_asked_otherwise(self) -> None:
        assert self.ids() == ["a", "b", "c", "d"]
        assert self.ids(sort="oldest") == ["d", "c", "b", "a"]
        assert self.ids(sort="longest")[0] == "a"
        assert self.ids(sort="cost")[0] == "c"

    def test_result_chips_widen_and_marks_narrow(self) -> None:
        assert self.ids(statuses=["failed", "stopped"]) == ["b", "c"]
        assert self.ids(statuses=["error"]) == ["d"]  # an unknown result
        assert self.ids(marks=["repaired"]) == ["b"]
        assert self.ids(marks=["claude"]) == ["c"]
        assert self.ids(marks=["video"]) == ["d"]
        assert self.ids(marks=["video", "claude"]) == []

    def test_by_card_and_by_period(self) -> None:
        assert self.ids(text="orders") == ["b"]
        assert self.ids(days=1) == ["a"]
        assert self.ids(days=7) == ["a", "b"]
        assert self.ids(days=30) == ["a", "b", "c"]

    def test_counts_and_marks(self) -> None:
        statuses, marks = run_counts(self.RUNS)
        assert statuses == {"passed": 1, "failed": 1, "stopped": 1, "error": 1}
        assert marks == {"repaired": 1, "claude": 1, "video": 1}
        several = _run("e", "passed", self.NOW)
        several.steps = [{"language": "en-GB"}, {"language": "de-DE"}]
        several.videos = [{"language": "en-GB", "file": "video-en-GB.webm"}]
        assert run_marks(several) == {"languages", "video"}
        assert several.video_of("en-GB") == "video-en-GB.webm"
        assert several.video_of("de-DE") is None
        assert self.RUNS[3].video_of("") == "video.webm"

    def test_a_kept_view_drops_what_is_unknown(self) -> None:
        view = RunsView(
            text="x", statuses=["failed"], marks=["video"], days=7, sort="cost"
        )
        assert runs_view_from(view.to_dict()) == view and view.filtering
        odd = {"statuses": ["purple", "passed"], "days": 3, "sort": "colour"}
        assert runs_view_from(odd) == RunsView(statuses=["passed"])
        assert not runs_view_from(None).filtering


class TestOtherFilters:
    def test_locator_versions_by_text_and_status(self) -> None:
        def row(
            row_id: int, status: str, card: str, step: str, locator: str
        ) -> ElementRow:
            doc = {
                "card_name": card,
                "step_text": step,
                "url": "https://shop.test/orders",
                "locators": [{"strategy": "css", "value": locator}],
            }
            return ElementRow(row_id, "card", "step", 1, status, "", None, doc)

        rows = [
            row(1, "active", "Orders", "click Save", "#save"),
            row(2, "superseded", "Orders", "click Save", "#old-save"),
            row(3, "active", "Sign in", "type the email", "input[name=email]"),
        ]
        assert [item.id for item in filter_elements(rows, "", [])] == [1, 2, 3]
        assert [
            item.id for item in filter_elements(rows, "orders save", ["active"])
        ] == [1]
        assert [item.id for item in filter_elements(rows, "old-save", [])] == [2]
        assert [
            item.id for item in filter_elements(rows, "email", ["superseded"])
        ] == []

    def test_profiles_by_name_card_and_use(self) -> None:
        work = Profile("work", "Work", "https://portal.test")
        spare = Profile("spare", "Spare", "")
        every = [(work, ["Sign in"]), (spare, [])]
        assert filter_profiles(every, "", []) == every
        assert filter_profiles(every, "sign", []) == [(work, ["Sign in"])]
        assert filter_profiles(every, "", ["unused"]) == [(spare, [])]
        assert filter_profiles(every, "portal", ["unused"]) == []

    def test_a_report_narrowed_to_some_cards(self) -> None:
        loads = [
            _load("a", "Sign in", group="Portal", tags=["smoke"]),
            _load("b", "Orders", group="Portal", tags=["slow"]),
            _load("c", "Search", tags=["smoke"]),
            CardLoad(error="broken"),
        ]
        assert cards_matching(loads, "", [], " ") is None  # nothing chosen
        assert cards_matching(loads, "Portal", [], "") == {"a", "b"}
        assert cards_matching(loads, "", ["smoke", "slow"], "") == {"a", "b", "c"}
        assert cards_matching(loads, "Portal", ["smoke"], "") == {"a"}
        assert cards_matching(loads, "", [], "ord") == {"b"}
        assert cards_matching(loads, "Nowhere", [], "") == set()


class TestBrowserChoices:
    def test_browsers_devices_and_connections_on_offer(self) -> None:
        assert {"chrome", "edge", "firefox", "webkit", "chromium"} <= set(BROWSERS)
        assert (
            BROWSERS["edge"].channel == "msedge"
            and BROWSERS["webkit"].engine == "webkit"
        )
        assert BROWSERS["chrome-beta"].channel == "chrome-beta"
        kinds = [device.kind for device in DEVICES.values()]
        assert kinds.count("phone") >= 40 and kinds.count("tablet") >= 6
        assert [key for key, device in DEVICES.items() if device.kind == "desktop"] == [
            "desktop",
            "desktop-small",
            "laptop",
            "desktop-hd",
        ]
        assert list(NETWORKS) == ["strong", "medium", "weak", "offline"]
        assert NETWORKS["offline"].offline and not NETWORKS["weak"].offline
        assert NETWORKS["weak"].down_kbps < NETWORKS["medium"].down_kbps

    def test_a_cards_own_choice_is_offered_beside_the_projects(self) -> None:
        choices = own_or_settings({"chrome": "Google Chrome", "edge": "Edge"}, "chrome")
        assert (
            list(choices)[0] == "" and choices[""] == "As in Settings (Google Chrome)"
        )
        assert device_choices()["iphone-15"] == "Phone · iPhone 15 (393 × 659)"
        assert device_choices()["desktop"] == "Desktop · Desktop, custom size"
        assert parse_wait("30") == 30 and parse_wait(2.5) == 2.5
        assert parse_wait("") is None and parse_wait(None) is None
        assert parse_wait(0) is None and parse_wait(99999) is None


class TestReadyMadeActions:
    def test_choosing_one_writes_the_step(self) -> None:
        step = Step(type=StepType.ACTION)
        use_ready_action(step, "hard_reload")
        assert step.options == {"verb": "hard_reload"}
        assert step.text == "refresh without the cache (hard refresh)"
        assert ready_action_of(step) == "hard_reload" and not step.needs_ai()
        # Another choice replaces a text the list wrote, but not one typed by hand.
        use_ready_action(step, "offline")
        assert step.text == "connection: offline"
        assert step.options == {"verb": "network", "value": "offline"}
        step.text = "cut the connection"
        use_ready_action(step, "strong")
        assert step.text == "cut the connection"

    def test_none_of_them_needs_claude(self) -> None:
        for key in READY_ACTIONS:
            step = Step(type=StepType.ACTION)
            use_ready_action(step, key)
            assert not step.needs_ai(), key
        typed = Step(type=StepType.ACTION, text="click Save")
        assert ready_action_of(typed) is None and typed.needs_ai()


# The script npm writes on Windows for a command whose program is a Node.js file.
NPM_SCRIPT = r'''@ECHO off
GOTO start
:find_dp0
SET dp0=%~dp0
EXIT /b
:start
SETLOCAL
CALL :find_dp0

IF EXIST "%dp0%\node.exe" (
  SET "_prog=%dp0%\node.exe"
) ELSE (
  SET "_prog=node"
  SET PATHEXT=%PATHEXT:;.JS;=;%
)

endLocal & goto #_undefined_# 2>NUL || title %COMSPEC% & "%_prog%"  "%dp0%\node_modules\@acme\claude\cli.js" %*
'''


class TestTheClaudeCommand:
    def test_a_program_is_started_as_it_is(self) -> None:
        found = {"claude": "/usr/local/bin/claude"}
        assert claude_program(found.get, windows=False) == (
            ["/usr/local/bin/claude"],
            "",
        )
        native = {"claude": r"C:\Users\me\.local\bin\claude.EXE"}
        assert claude_program(native.get, windows=True) == (
            [r"C:\Users\me\.local\bin\claude.EXE"],
            "",
        )
        assert claude_program({}.get) == ([], claude_cli.NOT_FOUND)

    def test_on_windows_the_script_of_npm_is_looked_behind(
        self, tmp_path: Path
    ) -> None:
        # Windows starts no script by its bare name, and a script cannot be
        # handed a prompt of several lines: Node.js is started with the file
        # the script names.
        script = tmp_path / "claude.CMD"
        script.write_text(NPM_SCRIPT, encoding="utf-8")
        found = {"claude": str(script), "node": r"C:\node\node.exe"}
        entry = tmp_path / "node_modules" / "@acme" / "claude" / "cli.js"
        assert claude_program(found.get, windows=True) == (
            [r"C:\node\node.exe", str(entry)],
            "",
        )
        # A Node.js beside the script comes first, as it does for the script.
        (tmp_path / "node.exe").write_text("", encoding="utf-8")
        assert claude_program(found.get, windows=True)[0][0] == str(
            tmp_path / "node.exe"
        )
        # On another system the same file is a program like any other.
        assert claude_program(found.get, windows=False) == ([str(script)], "")

    def test_a_script_that_starts_a_program(self, tmp_path: Path) -> None:
        script = tmp_path / "claude.cmd"
        script.write_text(
            '@ECHO off\r\n"%dp0%\\node_modules\\claude\\bin\\claude.exe"   %*\r\n',
            encoding="utf-8",
        )
        program, problem = claude_program({"claude": str(script)}.get, windows=True)
        assert not problem
        assert program == [
            str(tmp_path / "node_modules" / "claude" / "bin" / "claude.exe")
        ]

    def test_a_script_nothing_is_known_about(self, tmp_path: Path) -> None:
        script = tmp_path / "claude.cmd"
        script.write_text("@ECHO off\r\nECHO hello\r\n", encoding="utf-8")
        program, problem = claude_program({"claude": str(script)}.get, windows=True)
        assert program == [] and "is a script" in problem and str(script) in problem
        # With no Node.js to run its file, the script of npm cannot be used either.
        script.write_text(NPM_SCRIPT, encoding="utf-8")
        program, problem = claude_program({"claude": str(script)}.get, windows=True)
        assert program == [] and "Node.js" in problem

    def test_the_command_starts_with_what_was_found(self, tmp_path: Path) -> None:
        cli = ClaudeCli(ClaudeSettings(), tmp_path)
        # pylint: disable-next=protected-access
        command = cli._command("system", {"type": "object"}, ["node", "cli.js"])
        assert command[:3] == ["node", "cli.js", "-p"]
        # pylint: disable-next=protected-access
        assert cli._command("system", {})[0] == "claude"


class TestTextOfOtherPrograms:
    def test_what_a_program_wrote_is_read_as_utf8(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        assert programs.decoded("پیکسل ✓".encode()) == "پیکسل ✓"
        assert programs.decoded(None) == ""
        # The line ends of Windows, and a bare return, are those of Python.
        assert programs.decoded(b"one\r\ntwo\rthree\n") == "one\ntwo\nthree\n"
        # A program that wrote in the code page of Windows is read in that,
        # and what fits neither is shown as a mark: nothing is refused.
        monkeypatch.setattr(programs.locale, "getencoding", lambda: "cp1252")
        assert programs.decoded("Zugriff verweigert für José".encode("cp1252")) == (
            "Zugriff verweigert für José"
        )
        assert programs.decoded(b"caf\xe9 \x81") == "café \ufffd"

    def test_a_program_is_read_in_utf8_whatever_the_system(self) -> None:
        wrote = "import sys; sys.stdout.buffer.write('Pixel پیکسل ✓\\r\\n'.encode())"
        code, said = devices.run_program([sys.executable, "-c", wrote])
        assert (code, said) == (0, "Pixel پیکسل ✓\n")
        code, said = devices.run_program([sys.executable, "-c", "print(b'\\xff')"])
        assert code == 0 and said.strip() == "b'\\xff'"
        # Bytes that are no text at all end no listing of devices.
        raw = "import sys; sys.stdout.buffer.write(b'\\xff\\xfe ok')"
        assert devices.run_program([sys.executable, "-c", raw])[1].endswith(" ok")

    def test_a_python_started_here_writes_utf8(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("SENTINEL_TEST", "kept")
        made = programs.python_environment(PYTHONUNBUFFERED="1")
        assert (made["PYTHONUTF8"], made["PYTHONUNBUFFERED"]) == ("1", "1")
        assert made["SENTINEL_TEST"] == "kept"

    def test_a_tick_is_printed_where_the_system_has_none(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Output that goes to a file is written in the code page of Windows,
        # which has no tick: printing one ended the command.
        monkeypatch.delenv("PYTHONIOENCODING", raising=False)
        raw = io.BytesIO()
        monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(raw, encoding="cp1252"))
        with pytest.raises(UnicodeEncodeError):
            sys.stdout.write("✓ adb")
        programs.utf8_output()
        sys.stdout.write("✓ adb")
        sys.stdout.flush()
        assert raw.getvalue() == "✓ adb".encode()

    def test_an_encoding_that_was_asked_for_is_left(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("PYTHONIOENCODING", "latin-1")
        monkeypatch.setattr(
            sys, "stdout", io.TextIOWrapper(io.BytesIO(), encoding="latin-1")
        )
        programs.utf8_output()
        assert sys.stdout.encoding == "latin-1"


class TestStoppingOtherPrograms:
    def test_how_a_program_is_started_on_each_system(self) -> None:
        assert programs.with_its_own(windows=False) == {"start_new_session": True}
        assert programs.left_running(windows=False) == {"start_new_session": True}
        # Windows has no sessions: a group of its own, and for a program that
        # goes on by itself no tie to the terminal either.
        assert programs.with_its_own(windows=True) == {"creationflags": 0x200}
        assert programs.left_running(windows=True) == {"creationflags": 0x208}

    @pytest.mark.skipif(os.name == "nt", reason="the way of the other systems")
    def test_a_program_ends_with_everything_it_started(self, tmp_path: Path) -> None:
        # A program that starts another and writes the number of that one.
        note = tmp_path / "child"
        starts = (
            "import subprocess, sys, time\n"
            "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
            f"open({str(note)!r}, 'w').write(str(child.pid))\n"
            "time.sleep(60)\n"
        )
        # pylint: disable-next=consider-using-with
        parent = subprocess.Popen(
            [sys.executable, "-c", starts], **programs.with_its_own()
        )
        for _ in range(200):
            if note.is_file() and note.read_text(encoding="utf-8").strip():
                break
            time.sleep(0.05)
        child = int(note.read_text(encoding="utf-8"))
        programs.stop_all(parent.pid)
        assert parent.wait(timeout=10) != 0
        for _ in range(200):
            try:
                os.kill(child, 0)
            except ProcessLookupError:
                break
            time.sleep(0.05)
        else:
            pytest.fail("what the program started is still running")
        programs.stop_all(parent.pid)  # one that is gone is left alone

    def test_on_windows_its_own_tool_ends_them(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        asked: list[list[str]] = []
        monkeypatch.setenv("SystemRoot", "W:")
        monkeypatch.setattr(
            programs.subprocess, "run", lambda command, **how: asked.append(command)
        )
        programs.stop_all(4321, windows=True)
        assert asked[0][1:] == ["/PID", "4321", "/T", "/F"]
        assert asked[0][0].startswith("W:") and asked[0][0].endswith("taskkill.exe")

        def fails(command: list[str], **how: Any) -> None:
            raise OSError("no such tool")

        monkeypatch.setattr(programs.subprocess, "run", fails)
        programs.stop_all(4321, windows=True)  # says nothing, as elsewhere


class TestOtherProgramsAtTheEdges:
    def test_output_that_cannot_be_changed_is_left(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("PYTHONIOENCODING", raising=False)
        # A program started with no terminal at all has no output to print to.
        monkeypatch.setattr(sys, "stdout", None)
        monkeypatch.setattr(sys, "stderr", io.StringIO())  # says no encoding
        programs.utf8_output()
        assert sys.stdout is None

    @pytest.mark.parametrize("written", ["utf-8", "UTF-8", "utf8", "UTF_8"])
    def test_output_that_is_utf8_already_is_not_touched(
        self, monkeypatch: pytest.MonkeyPatch, written: str
    ) -> None:
        monkeypatch.delenv("PYTHONIOENCODING", raising=False)
        stream = io.TextIOWrapper(io.BytesIO(), encoding=written, errors="strict")
        monkeypatch.setattr(sys, "stdout", stream)
        programs.utf8_output()
        assert sys.stdout.errors == "strict"

    def test_both_outputs_are_changed(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("PYTHONIOENCODING", raising=False)
        out, err = io.BytesIO(), io.BytesIO()
        monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(out, encoding="cp1252"))
        monkeypatch.setattr(sys, "stderr", io.TextIOWrapper(err, encoding="ascii"))
        programs.utf8_output()
        sys.stdout.write("○ Pixel 9")
        sys.stderr.write("پیکسل")
        sys.stdout.flush()
        sys.stderr.flush()
        assert out.getvalue() == "○ Pixel 9".encode()
        assert err.getvalue() == "پیکسل".encode()

    def test_text_in_two_encodings_at_once_is_still_read(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(programs.locale, "getencoding", lambda: "cp1252")
        mixed = "ok ✓ ".encode() + "José".encode("cp1252")
        # No one encoding fits: read in the system's, nothing is refused.
        assert programs.decoded(mixed).endswith("José")
        assert programs.decoded(b"") == "" and programs.decoded(b"\r") == "\n"

    def test_a_program_of_another_person_is_left_alone(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Long gone, and its number is another person's program by now.
        def not_ours(pid: int, signal_number: int) -> None:
            raise PermissionError(pid, signal_number)

        monkeypatch.setattr(programs.os, "killpg", not_ours, raising=False)
        programs.stop_all(1, windows=False)

    def test_what_is_asked_for_by_name_wins(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("PYTHONUTF8", "0")
        assert programs.python_environment()["PYTHONUTF8"] == "1"
        assert programs.python_environment(PYTHONUTF8="0")["PYTHONUTF8"] == "0"


class TestTheClaudeCommandAtTheEdges:
    # The script pnpm, yarn and an older npm write: the folder is named another way.
    OLDER = (
        '@IF EXIST "%~dp0\\node.exe" (\r\n'
        '  "%~dp0\\node.exe"  "%~dp0\\node_modules\\@acme\\claude\\cli.mjs" %*\r\n'
        ") ELSE (\r\n"
        "  @SETLOCAL\r\n"
        "  @SET PATHEXT=%PATHEXT:;.JS;=;%\r\n"
        '  node  "%~dp0\\node_modules\\@acme\\claude\\cli.mjs" %*\r\n'
        ")\r\n"
    )

    def test_the_script_of_another_installer(self, tmp_path: Path) -> None:
        script = tmp_path / "claude.bat"
        script.write_text(self.OLDER, encoding="utf-8")
        found = {"claude": str(script), "node": "node.exe"}
        entry = tmp_path / "node_modules" / "@acme" / "claude" / "cli.mjs"
        assert claude_program(found.get, windows=True) == (["node.exe", str(entry)], "")

    def test_a_script_in_a_folder_above_and_with_spaces(self, tmp_path: Path) -> None:
        script = tmp_path / "bin dir" / "claude.cmd"
        script.parent.mkdir()
        script.write_text(
            '@"%~dp0..\\lib\\claude code\\claude.exe"   %*\r\n', encoding="utf-8"
        )
        program, problem = claude_program({"claude": str(script)}.get, windows=True)
        assert not problem
        assert (
            Path(program[0])
            == script.parent / ".." / "lib" / "claude code" / "claude.exe"
        )

    def test_a_script_that_cannot_be_read(self, tmp_path: Path) -> None:
        missing = tmp_path / "gone" / "claude.cmd"
        program, problem = claude_program({"claude": str(missing)}.get, windows=True)
        assert program == [] and "is a script" in problem

    def test_the_last_thing_a_script_starts_is_what_it_is_for(
        self, tmp_path: Path
    ) -> None:
        script = tmp_path / "claude.cmd"
        script.write_text(
            '"%dp0%\\setup.exe" %*\r\n"%dp0%\\real\\claude.exe" %*\r\n',
            encoding="utf-8",
        )
        program, _ = claude_program({"claude": str(script)}.get, windows=True)
        assert program == [str(tmp_path / "real" / "claude.exe")]

    def test_with_no_claude_nothing_is_started(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        started: list[Any] = []
        monkeypatch.setattr(
            claude_cli, "claude_program", lambda: ([], claude_cli.NOT_FOUND)
        )
        monkeypatch.setattr(
            claude_cli.subprocess, "run", lambda *a, **k: started.append(a)
        )
        answer = ClaudeCli(ClaudeSettings(), tmp_path / "work").ask("s", "p", {})
        assert answer.error == claude_cli.NOT_FOUND and not answer.success
        assert not started and not (tmp_path / "work").exists()

    def test_the_prompt_is_sent_as_utf8_to_what_was_found(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        asked: dict[str, Any] = {}

        def stands_in(command: list[str], **how: Any) -> Any:
            asked.update(how, command=command)
            return subprocess.CompletedProcess(command, 0, stdout="", stderr="no key")

        monkeypatch.setattr(
            claude_cli, "claude_program", lambda: (["node", "cli.js"], "")
        )
        monkeypatch.setattr(claude_cli.subprocess, "run", stands_in)
        cli = ClaudeCli(ClaudeSettings(), tmp_path / "work")
        answer = cli.ask("system", "روی دکمه بزن ✓", {"type": "object"})
        # A step in Persian goes to Claude as it is, on every system.
        assert asked["command"][:3] == ["node", "cli.js", "-p"]
        assert (asked["encoding"], asked["input"]) == ("utf-8", "روی دکمه بزن ✓")
        assert asked["cwd"] == tmp_path / "work" and (tmp_path / "work").is_dir()
        assert answer.error == "Claude CLI produced no output: no key"

        def too_slow(command: list[str], **how: Any) -> Any:
            raise subprocess.TimeoutExpired(command, how["timeout"])

        monkeypatch.setattr(claude_cli.subprocess, "run", too_slow)
        assert "timed out" in (cli.ask("s", "p", {}).error or "")

        def not_there(command: list[str], **how: Any) -> Any:
            raise FileNotFoundError(command[0])

        monkeypatch.setattr(claude_cli.subprocess, "run", not_there)
        assert "Could not start the Claude CLI" in (cli.ask("s", "p", {}).error or "")


class TestTheCommandLineAtTheEdges:
    def test_names_the_web_app_also_answers_to(self) -> None:
        parser = build_parser()
        plain = parser.parse_args(["ui"])
        assert plain.allow_host is None and plain.host == "127.0.0.1"
        named = parser.parse_args(
            ["ui", "--allow-host", "tests.example", "--allow-host", "proxy.lan"]
        )
        assert named.allow_host == ["tests.example", "proxy.lan"]
