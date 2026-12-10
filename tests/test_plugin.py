"""The pytest plugin, run for real in a throwaway project."""

import json
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from playwright.sync_api import Browser

import yaml

from android_fake import PACKAGE, FakeShop, fake_appium

from sentinel.cards import load_card
from sentinel.models import Card
from sentinel.runs import RunStore
from sentinel.variables import KEY_VARIABLE, VariableStore

_PASSING = """\
name: Search by hand
start_url: {url}
steps:
  - type: navigate
    text: open the shop
  - type: action
    text: search for train
    options:
      verb: fill
      value: train
      submit: true
      locator: {{strategy: placeholder, value: Search records}}
  - type: assert
    text: one record is listed
    options:
      check: count
      expected: "1"
      locator: {{strategy: css, value: .record}}
"""
_FAILING = """\
name: Wrong expectation
start_url: {url}
steps:
  - type: navigate
    text: open the shop
  - type: assert
    text: the title is wrong
    options: {{check: title, expected: Bakery}}
  - type: accessibility
    text: never reached
"""
_NEEDS_AI = """\
name: Not compiled yet
start_url: {url}
steps:
  - type: navigate
    text: open the shop
  - type: action
    text: click the Search button
"""
_ROWS = """\
name: Titles by row
start_url: {url}
data:
  - {{word: Record}}
  - {{word: Shop}}
  - {{word: Bakery}}
steps:
  - type: navigate
    text: open the shop
  - type: assert
    text: the title has {{{{word}}}}
    options: {{check: title, expected: "{{{{word}}}}"}}
"""


_WATCHED = """\
name: Sign up page
accessibility:
  standard: wcag21aa
  fail_on: serious
steps:
  - type: navigate
    text: open the sign-up page
    options: {{url: "{url}/a11y-bad.html"}}
  - type: assert
    text: the title is right
    options: {{check: title, expected: Inaccessible}}
"""


_LANGUAGES = """\
name: Order page
session:
  video: true
localization:
  languages:
    - code: en-GB
    - code: de-DE
    - code: fr-FR
  ignore: [Record Shop]
steps:
  - type: navigate
    text: open the order
    options: {{url: "{url}/l10n.html"}}
"""


_SECRET = """\
name: Search with a secret
start_url: {url}
secrets:
  word: SHOP_WORD
steps:
  - type: navigate
    text: open the shop
  - type: action
    text: search for {{{{word}}}}
    options:
      verb: fill
      value: "{{{{word}}}}"
      submit: true
      locator: {{strategy: placeholder, value: Search records}}
  - type: assert
    text: the title has {{{{word}}}}
    options: {{check: title, expected: "{{{{word}}}}"}}
"""


def load_card_text(text: str) -> Card:
    """Parse card YAML given as a string."""
    return Card.model_validate(yaml.safe_load(text))


@pytest.fixture
def project(
    pytester: pytest.Pytester,
    site_url: str,
    browser: Browser,
    monkeypatch: pytest.MonkeyPatch,
) -> pytest.Pytester:
    """A project with three cards and a short browser timeout."""
    # pytester points HOME at a temp folder, which hides the installed browsers.
    executable = Path(browser.browser_type.executable_path)
    cache = next(
        parent for parent in executable.parents if parent.name == "ms-playwright"
    )
    monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", str(cache))
    # What a run prints is read here as UTF-8. Windows would have it print in
    # its code page; the web app and the lanes of a run ask for UTF-8 as well.
    monkeypatch.setenv("PYTHONUTF8", "1")
    # Bundled Chromium and no window: the suite must not depend on an installed
    # Chrome or pop browser windows up.
    pytester.makepyprojecttoml(
        '[tool.sentinel.browser]\nname = "chromium"\ntimeout_ms = 1500\n\n'
        '[tool.pytest.ini_options]\naddopts = "--sentinel-headless"\n'
    )
    cards = pytester.mkdir("cards")
    for name, body in (
        ("passing", _PASSING),
        ("failing", _FAILING),
        ("needs-ai", _NEEDS_AI),
    ):
        (cards / f"{name}.card.yaml").write_text(
            body.format(url=site_url), encoding="utf-8"
        )
    return pytester


class TestPlugin:
    def test_cards_are_collected_and_run(self, project: pytest.Pytester) -> None:
        events = project.path / "events.jsonl"
        result = project.runpytest_subprocess("cards", "--sentinel-events", str(events))
        result.assert_outcomes(passed=1, failed=2)
        result.stdout.fnmatch_lines(
            [
                "*Card 'Wrong expectation': failed*",
                "*2. ?FAIL? assert: the title is wrong*",
                "*Expected title contains 'Bakery', but got: Record Shop*",
                "*3. ?skip? accessibility: never reached*",
                "*Card 'Not compiled yet': error*",
                "*needs compiling*",
                "*3 card(s) run. Claude tokens used: 0 in / 0 out*",
            ]
        )
        lines = [json.loads(line) for line in events.read_text().splitlines()]
        kinds = [line["event"] for line in lines]
        assert kinds.count("card_started") == 3 and kinds.count("card_finished") == 3
        assert all(line["run_id"] for line in lines)

    def test_run_can_start_at_a_later_row(
        self, project: pytest.Pytester, site_url: str
    ) -> None:
        card = project.path / "cards" / "rows.card.yaml"
        card.write_text(_ROWS.format(url=site_url), encoding="utf-8")
        project.runpytest_subprocess(
            str(card), "--sentinel-run-id", "later", "--sentinel-from-row", "2"
        )
        record = RunStore(project.path / ".sentinel" / "runs.db").get("later")
        assert record is not None and record.status == "failed"  # Bakery is wrong
        assert [(step["row"], step["status"]) for step in record.steps] == [
            (1, "passed"),
            (1, "passed"),
            (2, "passed"),
            (2, "failed"),
        ]

    def test_compiled_steps_are_saved_after_the_first_row(
        self, project: pytest.Pytester, site_url: str
    ) -> None:
        card = project.path / "cards" / "rows.card.yaml"
        card.write_text(_ROWS.format(url=site_url), encoding="utf-8")
        events = project.path / "rows-events.jsonl"
        project.runpytest_subprocess(
            str(card), "--sentinel-compile", "--sentinel-events", str(events)
        )
        lines = [json.loads(line) for line in events.read_text().splitlines()]
        kinds = [(line["event"], line.get("row")) for line in lines]
        # Written once, when row 1 is done, long before the run ends.
        assert kinds.count(("card_saved", None)) == 1
        saved = kinds.index(("card_saved", None))
        assert kinds[saved - 1] == ("step_finished", 0)
        assert kinds[saved + 1] == ("step_started", 1)
        kept = load_card(card).card
        assert kept is not None and all(step.compiled for step in kept.steps)
        assert kept.steps[1].options["expected"] == "{{word}}"  # still a template

    def test_run_can_be_limited_to_chosen_rows(
        self, project: pytest.Pytester, site_url: str
    ) -> None:
        card = project.path / "cards" / "rows.card.yaml"
        card.write_text(_ROWS.format(url=site_url), encoding="utf-8")
        result = project.runpytest_subprocess(
            str(card), "--sentinel-run-id", "some", "--sentinel-rows", "1, 2"
        )
        result.assert_outcomes(passed=1)  # the failing row 3 is left out
        record = RunStore(project.path / ".sentinel" / "runs.db").get("some")
        assert record is not None
        assert [step["row"] for step in record.steps] == [0, 0, 1, 1]

    def test_stop_request_ends_the_run_and_still_stores_it(
        self, project: pytest.Pytester, site_url: str
    ) -> None:
        card = project.path / "cards" / "rows.card.yaml"
        card.write_text(_ROWS.format(url=site_url), encoding="utf-8")
        control = project.path / "control"
        control.write_text("stop")
        result = project.runpytest_subprocess(
            str(card), "--sentinel-run-id", "halted", "--sentinel-control", str(control)
        )
        result.assert_outcomes(failed=1)
        result.stdout.fnmatch_lines(["*Card 'Titles by row': stopped*"])
        record = RunStore(project.path / ".sentinel" / "runs.db").get("halted")
        assert record is not None and record.status == "stopped"
        assert record.steps == [] and "row 1 of 3" in (record.error or "")

    def test_runs_are_stored_with_screenshots(self, project: pytest.Pytester) -> None:
        project.runpytest_subprocess(
            "cards/failing.card.yaml", "--sentinel-run-id", "r1"
        )
        record = RunStore(project.path / ".sentinel" / "runs.db").get("r1")
        assert record is not None and record.status == "failed"
        assert [step["status"] for step in record.steps] == [
            "passed",
            "failed",
            "skipped",
        ]
        assert record.steps[1]["screenshot"] == "step-2.png"
        assert (project.path / ".sentinel" / "runs" / "r1" / "step-2.png").is_file()

    def test_plain_run_does_not_rewrite_cards(self, project: pytest.Pytester) -> None:
        path = Path(project.path / "cards" / "passing.card.yaml")
        before = path.read_text(encoding="utf-8")
        project.runpytest_subprocess("cards/passing.card.yaml").assert_outcomes(
            passed=1
        )
        assert path.read_text(encoding="utf-8") == before
        loaded = load_card(path)
        assert loaded.card is not None and loaded.card.steps[1].compiled is None

    def test_invalid_card_fails_with_a_clear_message(
        self, project: pytest.Pytester
    ) -> None:
        (project.path / "cards" / "broken.card.yaml").write_text("name: X\nsteps: 5\n")
        result = project.runpytest_subprocess("cards/broken.card.yaml")
        result.assert_outcomes(failed=1)
        result.stdout.fnmatch_lines(["*broken.card.yaml is invalid*"])

    def test_tags_become_markers(self, project: pytest.Pytester) -> None:
        path = project.path / "cards" / "passing.card.yaml"
        path.write_text(
            path.read_text() + "tags: [smoke, needs-vpn]\n", encoding="utf-8"
        )
        result = project.runpytest_subprocess("cards", "-m", "smoke and not needs_vpn")
        result.assert_outcomes()  # everything deselected
        result = project.runpytest_subprocess(
            "cards", "-m", "needs_vpn", "--strict-markers"
        )
        result.assert_outcomes(passed=1)

    def test_video_and_step_screenshots_are_kept(
        self, project: pytest.Pytester
    ) -> None:
        pyproject = project.path / "pyproject.toml"
        pyproject.write_text(
            pyproject.read_text()
            + '\n[tool.sentinel.capture]\nscreenshots = "all"\nvideo = true\n'
        )
        result = project.runpytest_subprocess(
            "cards/passing.card.yaml", "--sentinel-run-id", "rec"
        )
        result.assert_outcomes(passed=1)
        folder = project.path / ".sentinel" / "runs" / "rec"
        record = RunStore(project.path / ".sentinel" / "runs.db").get("rec")
        assert record is not None and record.video == "video.webm"
        assert (record.browser, record.headless) == ("chromium", True)
        assert (folder / "video.webm").stat().st_size > 1000
        assert [step["screenshot"] for step in record.steps] == [
            "step-1.png",
            "step-2.png",
            "step-3.png",
        ]
        assert all((folder / f"step-{number}.png").is_file() for number in (1, 2, 3))

    def test_a_card_can_ask_for_a_video_on_its_own(
        self, project: pytest.Pytester
    ) -> None:
        path = project.path / "cards" / "passing.card.yaml"
        path.write_text(path.read_text() + "session: {video: true}\n", encoding="utf-8")
        result = project.runpytest_subprocess(
            "cards/passing.card.yaml", "--sentinel-run-id", "own"
        )
        result.assert_outcomes(passed=1)
        record = RunStore(project.path / ".sentinel" / "runs.db").get("own")
        assert record is not None and record.video == "video.webm"
        folder = project.path / ".sentinel" / "runs" / "own"
        assert (folder / "video.webm").stat().st_size > 1000

    def test_a_card_can_refuse_the_video_of_the_settings(
        self, project: pytest.Pytester
    ) -> None:
        pyproject = project.path / "pyproject.toml"
        pyproject.write_text(
            pyproject.read_text() + "\n[tool.sentinel.capture]\nvideo = true\n"
        )
        path = project.path / "cards" / "passing.card.yaml"
        path.write_text(
            path.read_text() + "session: {video: false}\n", encoding="utf-8"
        )
        result = project.runpytest_subprocess(
            "cards/passing.card.yaml", "--sentinel-run-id", "quiet"
        )
        result.assert_outcomes(passed=1)
        record = RunStore(project.path / ".sentinel" / "runs.db").get("quiet")
        assert record is not None and record.video is None
        assert not (
            project.path / ".sentinel" / "runs" / "quiet" / "video.webm"
        ).exists()

    def test_browser_can_be_chosen_per_session(self, project: pytest.Pytester) -> None:
        result = project.runpytest_subprocess(
            "cards/passing.card.yaml",
            "--sentinel-browser",
            "firefox",
            "--sentinel-run-id",
            "ff",
        )
        result.assert_outcomes(passed=1)
        record = RunStore(project.path / ".sentinel" / "runs.db").get("ff")
        assert record is not None and record.browser == "firefox"
        assert record.video is None

    def test_device_can_be_chosen_per_session(
        self, project: pytest.Pytester, site_url: str
    ) -> None:
        card = (
            f"name: Phone\nstart_url: {site_url}\nsteps:\n"
            "  - type: navigate\n    text: open the shop\n"
            "  - type: assert\n    text: the page is as wide as an iPhone 15\n"
            "    options:\n      check: css\n      name: width\n      expected: 393px\n"
            "      match: equals\n      locator: {strategy: css, value: html}\n"
        )
        (project.path / "cards" / "phone.card.yaml").write_text(card, encoding="utf-8")
        args = ("cards/phone.card.yaml", "--sentinel-run-id")
        project.runpytest_subprocess(*args, "wide").assert_outcomes(failed=1)
        phone = project.runpytest_subprocess(
            *args, "narrow", "--sentinel-device", "iphone-15"
        )
        phone.assert_outcomes(passed=1)
        record = RunStore(project.path / ".sentinel" / "runs.db").get("narrow")
        assert record is not None and record.device == "iPhone 15 (393 × 659)"


class TestCardSession:
    def test_cards_show_the_browser_by_default(self) -> None:
        assert load_card_text("name: X\n").session.headless is False
        assert load_card_text("name: X\nsession: {headless: true}\n").session.headless

    def test_old_headed_key_is_still_read(self) -> None:
        assert load_card_text("name: X\nsession: {headed: false}\n").session.headless
        assert not load_card_text("name: X\nsession: {headed: true}\n").session.headless


class TestAccessibilityWhileRunning:
    def test_a_card_that_checks_accessibility_fails_on_a_bad_page(
        self, project: pytest.Pytester, site_url: str
    ) -> None:
        card = project.path / "cards" / "watched.card.yaml"
        card.write_text(_WATCHED.format(url=site_url), encoding="utf-8")
        result = project.runpytest_subprocess(str(card), "--sentinel-run-id", "watched")
        result.assert_outcomes(failed=1)
        result.stdout.fnmatch_lines(
            [
                "*1. ?PASS? navigate: open the sign-up page*",
                "*+ ?FAIL? accessibility: Accessibility of Inaccessible page (WCAG 2.1 AA)*",
                "*- critical: image-alt*",
                "*2. ?PASS? assert: the title is right*",
            ]
        )
        record = RunStore(project.path / ".sentinel" / "runs.db").get("watched")
        assert record is not None and record.status == "failed"
        scans = [step for step in record.steps if step.get("auto")]
        assert len(scans) == 1 and scans[0]["screenshot"] == "step-1-accessibility.png"

    def test_the_command_line_switches_scanning_on_for_a_plain_card(
        self, project: pytest.Pytester, site_url: str
    ) -> None:
        card = project.path / "cards" / "passing.card.yaml"
        plain = project.runpytest_subprocess(str(card))
        plain.assert_outcomes(passed=1)
        assert "Accessibility of" not in plain.stdout.str()
        watched = project.runpytest_subprocess(
            str(card),
            "--sentinel-accessibility",
            "wcag22aaa",
            "--sentinel-run-id",
            "aaa",
        )
        record = RunStore(project.path / ".sentinel" / "runs.db").get("aaa")
        assert record is not None
        scans = [step for step in record.steps if step.get("auto")]
        assert scans and all("(WCAG 2.2 AAA)" in scan["text"] for scan in scans)
        # The card's own three steps ran whatever the scans found.
        own = [step for step in record.steps if not step.get("auto")]
        assert [step["status"] for step in own] == ["passed"] * 3


class TestLocalizationWhileRunning:
    def test_the_card_runs_in_a_fresh_browser_per_language(
        self, project: pytest.Pytester, site_url: str
    ) -> None:
        # No setting of the page is touched: each browser session says which
        # language it prefers, and the page follows that.
        card = project.path / "cards" / "languages.card.yaml"
        card.write_text(_LANGUAGES.format(url=site_url), encoding="utf-8")
        result = project.runpytest_subprocess(str(card), "--sentinel-run-id", "langs")
        result.assert_outcomes(failed=1)
        result.stdout.fnmatch_lines(
            [
                "*Language en-GB:*",
                "*Language de-DE:*",
                "*+ ?FAIL? localization: Localization of Bestellübersicht (de-DE)*",
                "*- untranslated: This text reads the same as in the first language: *",
                '*- format: A number is not written this language*"1,234.50" (expected like 1.234,50)*',
                "*Language fr-FR:*",
                "*+ ?PASS? localization: Localization of Récapitulatif de commande (fr-FR)*",
            ]
        )
        record = RunStore(project.path / ".sentinel" / "runs.db").get("langs")
        assert record is not None and record.status == "failed"
        own = [step for step in record.steps if not step.get("auto")]
        assert [step["language"] for step in own] == ["en-GB", "de-DE", "fr-FR"]
        german = [
            step
            for step in record.steps
            if step.get("auto") and step["language"] == "de-DE"
        ]
        assert len(german) == 1 and len(german[0]["details"]) == 9
        assert german[0]["screenshot"] == "de-DE-step-1-localization.png"
        # One browser, and so one video, per language.
        assert record.videos == [
            {"language": code, "file": f"video-{code}.webm"}
            for code in ("en-GB", "de-DE", "fr-FR")
        ]
        folder = project.path / ".sentinel" / "runs" / "langs"
        assert all(
            (folder / video["file"]).stat().st_size > 0 for video in record.videos
        )
        assert record.video == "video-en-GB.webm"
        assert record.video_of("de-DE") == "video-de-DE.webm"


class TestSecrets:
    def _card(self, project: pytest.Pytester, site_url: str) -> Path:
        card = project.path / "cards" / "secret.card.yaml"
        card.write_text(_SECRET.format(url=site_url), encoding="utf-8")
        return card

    def test_a_card_does_not_run_without_its_secrets(
        self, project: pytest.Pytester, site_url: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("SHOP_WORD", raising=False)
        card = self._card(project, site_url)
        result = project.runpytest_subprocess(str(card), "--sentinel-run-id", "unset")
        result.assert_outcomes(failed=1)
        result.stdout.fnmatch_lines(["*not set on this computer: word (SHOP_WORD)*"])
        record = RunStore(project.path / ".sentinel" / "runs.db").get("unset")
        assert record is not None and record.status == "error" and not record.steps

    def test_the_value_comes_from_the_env_file_and_is_not_kept(
        self, project: pytest.Pytester, site_url: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("SHOP_WORD", raising=False)
        (project.path / ".env").write_text("SHOP_WORD=Train9\n", encoding="utf-8")
        card = self._card(project, site_url)
        events = project.path / "events.jsonl"
        result = project.runpytest_subprocess(
            str(card), "--sentinel-run-id", "kept", "--sentinel-events", str(events)
        )
        # The title check fails, and its message would quote the value.
        result.assert_outcomes(failed=1)
        result.stdout.fnmatch_lines(["*2. ?PASS? action: search for ••••••*"])
        assert "Train9" not in result.stdout.str() + result.stderr.str()
        assert "Train9" not in events.read_text(encoding="utf-8")
        database = (project.path / ".sentinel" / "runs.db").read_bytes()
        assert b"Train9" not in database
        assert "Train9" not in card.read_text(encoding="utf-8")

    def test_the_shell_wins_over_the_env_file(
        self, project: pytest.Pytester, site_url: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        (project.path / ".env").write_text("SHOP_WORD=Bakery\n", encoding="utf-8")
        monkeypatch.setenv("SHOP_WORD", "Record")
        card = self._card(project, site_url)
        project.runpytest_subprocess(str(card)).assert_outcomes(passed=1)

    def test_values_come_from_an_environment_under_test_data(
        self, project: pytest.Pytester, site_url: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("SHOP_WORD", raising=False)
        monkeypatch.delenv("SENTINEL_ENV", raising=False)
        monkeypatch.setenv(KEY_VARIABLE, Fernet.generate_key().decode())
        store = VariableStore(project.path / ".sentinel" / "variables.json")
        store.add_environment("Staging")
        store.set("Staging", "SHOP_WORD", "Bakery7", True)
        store.add_environment("UAT")
        store.set("UAT", "SHOP_WORD", "Record", False)
        card = self._card(project, site_url)

        default = project.runpytest_subprocess(str(card))
        default.assert_outcomes(failed=1)  # the title has no "Bakery7"
        default.stdout.fnmatch_lines(["*2. ?PASS? action: search for ••••••*"])
        assert "Bakery7" not in default.stdout.str()

        asked = project.runpytest_subprocess(str(card), "--sentinel-env", "uat")
        asked.assert_outcomes(passed=1)

        unknown = project.runpytest_subprocess(str(card), "--sentinel-env", "Moon")
        unknown.assert_outcomes(failed=1)
        unknown.stdout.fnmatch_lines(["*no environment called 'Moon'*"])

    def test_one_card_runs_in_two_environments(
        self, project: pytest.Pytester, site_url: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        for name in ("SHOP_WORD", "SENTINEL_ENV", "UAT__SHOP_WORD"):
            monkeypatch.delenv(name, raising=False)
        monkeypatch.setenv(KEY_VARIABLE, Fernet.generate_key().decode())
        store = VariableStore(project.path / ".sentinel" / "variables.json")
        store.add_environment("Staging")
        store.set("Staging", "SHOP_WORD", "Record", False)
        # UAT has no variables of its own: its value stands in the .env file.
        (project.path / ".env").write_text(
            "SHOP_WORD=Bakery\nUAT__SHOP_WORD=Shop\n", encoding="utf-8"
        )
        text = _SECRET.format(url=site_url).replace("secrets:", "variables:")
        card = project.path / "cards" / "word.card.yaml"
        card.write_text(text, encoding="utf-8")
        runs = RunStore(project.path / ".sentinel" / "runs.db")

        staging = project.runpytest_subprocess(str(card), "--sentinel-run-id", "one")
        staging.assert_outcomes(passed=1)
        record = runs.get("one")
        assert record is not None and record.environment == "Staging"
        # The card calls it a variable, so the report shows it.
        assert record.steps[1]["text"] == "search for Record"

        project.makepyprojecttoml(
            '[tool.sentinel.browser]\nname = "chromium"\ntimeout_ms = 1500\n\n'
            '[tool.sentinel.variables]\nenvironments = ["Staging", "UAT"]\n\n'
            '[tool.pytest.ini_options]\naddopts = "--sentinel-headless"\n'
        )
        uat = project.runpytest_subprocess(
            str(card), "--sentinel-run-id", "two", "--sentinel-env", "UAT", "-rA"
        )
        uat.assert_outcomes(passed=1)
        record = runs.get("two")
        assert record is not None and record.environment == "UAT"
        assert record.steps[1]["text"] == "search for Shop"


class TestPlatforms:
    def test_an_api_card_opens_no_browser(
        self,
        project: pytest.Pytester,
        site_url: str,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        cards = project.path / "cards"
        (cards / "orders.card.yaml").write_text(
            f"name: Orders\nplatform: api\nstart_url: {site_url}\n"
            "steps:\n"
            "  - type: request\n    text: GET /api/records?genre=Jazz\n"
            "  - type: assert\n    text: three of them\n"
            "    options: {check: body, name: count, expected: 3}\n"
            "  - type: request\n    text: GET /api/me\n",
            encoding="utf-8",
        )
        # No browser is installed where this run looks: it must not ask for one.
        monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", str(tmp_path / "none"))
        run = project.runpytest_subprocess(
            str(cards / "orders.card.yaml"), "--sentinel-run-id", "orders", "-m", "api"
        )
        run.assert_outcomes(failed=1)
        run.stdout.fnmatch_lines(
            [
                "*1. [[]PASS[]] request: GET /api/records[?]genre=Jazz",
                "*2. [[]PASS[]] assert: three of them",
                "*3. [[]FAIL[]] request: GET /api/me",
                "*answered 401 Unauthorized*but the step expects status below 400",
                "*> GET */api/me",
                "*< 401 Unauthorized",
                '*< {"error": "Sign in first"}',
            ]
        )
        record = RunStore(project.path / ".sentinel" / "runs.db").get("orders")
        assert record is not None and record.platform == "api"
        assert (record.browser, record.video) == ("", None)
        assert record.steps[0]["exchange"]["status"] == 200

    def test_an_android_card_runs_in_its_app(
        self, project: pytest.Pytester, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        cards = project.path / "cards"
        (cards / "app.card.yaml").write_text(
            "name: Shop app\nplatform: android\n"
            f"app: {{id: {PACKAGE}, file: 'sentinel:record-shop.apk', clear: true}}\n"
            "steps:\n"
            "  - type: action\n    text: search for blue\n"
            "    options: {verb: fill, value: blue, submit: true,\n"
            "              locator: {strategy: test_id, value: search}}\n"
            "  - type: assert\n    text: three records\n"
            "    options: {check: text, expected: 3 records,\n"
            "              locator: {strategy: test_id, value: status}}\n"
            "  - type: assert\n    text: nine records\n"
            "    options: {check: count, expected: '9',\n"
            "              locator: {strategy: test_id, value: record_title}}\n",
            encoding="utf-8",
        )
        # No browser is installed where this run looks: an app needs none.
        monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", str(tmp_path / "none"))
        shop = FakeShop()
        with fake_appium(shop) as server:
            with (project.path / "pyproject.toml").open("a", encoding="utf-8") as file:
                file.write(f'\n[tool.sentinel.mobile]\nappium_url = "{server.url}"\n')
            run = project.runpytest_subprocess(
                str(cards / "app.card.yaml"),
                "--sentinel-run-id",
                "app",
                "-m",
                "android",
            )
        run.assert_outcomes(failed=1)
        run.stdout.fnmatch_lines(
            [
                "*1. [[]PASS[]] action: search for blue",
                "*2. [[]PASS[]] assert: three records",
                "*3. [[]FAIL[]] assert: nine records",
                "*Expected count *'9', but got: 3",
                "*screenshot: step-3.png",
            ]
        )
        record = RunStore(project.path / ".sentinel" / "runs.db").get("app")
        assert record is not None and record.platform == "android"
        assert (record.browser, record.device) == ("", "emulator-5554 · Android 16")
        assert shop.query == "blue" and shop.calls[-1] == ("close",)

    def test_an_ios_card_runs_in_its_app(self, project: pytest.Pytester) -> None:
        cards = project.path / "cards"
        (cards / "app.card.yaml").write_text(
            "name: Shop app\nplatform: ios\n"
            f"app: {{id: {PACKAGE}, file: 'sentinel:record-shop-ios.zip'}}\n"
            "steps:\n"
            "  - type: action\n    text: search for blue\n"
            "    options: {verb: fill, value: blue, submit: true,\n"
            "              locator: {strategy: test_id, value: search}}\n"
            "  - type: assert\n    text: three records\n"
            "    options: {check: text, expected: 3 records,\n"
            "              locator: {strategy: test_id, value: status}}\n",
            encoding="utf-8",
        )
        shop = FakeShop(ios=True)
        with fake_appium(shop) as server:
            with (project.path / "pyproject.toml").open("a", encoding="utf-8") as file:
                file.write(
                    f'\n[tool.sentinel.mobile]\nappium_url = "{server.url}"\n'
                    'ios_device = "SIM-1"\n'
                    # No device is behind this run, so there is no log to keep.
                    "\n[tool.sentinel.capture]\ndevice_log = false\n"
                )
            run = project.runpytest_subprocess(
                str(cards / "app.card.yaml"), "--sentinel-run-id", "app", "-m", "ios"
            )
        run.assert_outcomes(passed=1)
        record = RunStore(project.path / ".sentinel" / "runs.db").get("app")
        assert record is not None and record.platform == "ios"
        assert (record.browser, record.device) == ("", "iOS device · iOS 26.5")
        assert shop.query == "blue" and shop.calls[-1] == ("close",)

    def test_the_platform_is_a_marker(self, project: pytest.Pytester) -> None:
        (project.path / "cards" / "orders.card.yaml").write_text(
            "name: Orders\nplatform: api\n", encoding="utf-8"
        )
        web = project.runpytest_subprocess("cards", "-m", "web", "--collect-only", "-q")
        assert "orders" not in web.stdout.str() and "passing" in web.stdout.str()
        api = project.runpytest_subprocess("cards", "-m", "api", "--collect-only", "-q")
        assert "orders" in api.stdout.str() and "passing" not in api.stdout.str()


class TestKeepingOnlyTheNewestRuns:
    def test_the_oldest_run_makes_room_with_its_folder(
        self, project: pytest.Pytester
    ) -> None:
        """A real run after each of which the limit of the settings is kept."""
        with (project.path / "pyproject.toml").open("a", encoding="utf-8") as file:
            file.write("\n[tool.sentinel.capture]\nkeep_runs = 2\n")
        folders = project.path / ".sentinel" / "runs"
        for number in (1, 2, 3):
            # A card that fails keeps a picture, so every run has a folder.
            run = project.runpytest_subprocess(
                "cards/failing.card.yaml", "--sentinel-run-id", f"run-{number}"
            )
            run.assert_outcomes(failed=1)
            assert (folders / f"run-{number}").is_dir()
        history = RunStore(project.path / ".sentinel" / "runs.db")
        assert [record.id for record in history.recent()] == ["run-3", "run-2"]
        assert sorted(path.name for path in folders.iterdir()) == ["run-2", "run-3"]

    def test_with_no_limit_every_run_is_kept(self, project: pytest.Pytester) -> None:
        for number in (1, 2, 3):
            project.runpytest_subprocess(
                "cards/passing.card.yaml", "--sentinel-run-id", f"run-{number}"
            ).assert_outcomes(passed=1)
        history = RunStore(project.path / ".sentinel" / "runs.db")
        assert len(history.recent()) == 3
