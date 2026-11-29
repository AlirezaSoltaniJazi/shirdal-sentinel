"""Everything that works without a browser or Claude: parsing and comparing."""

import json

import pytest

from sentinel.compiler.claude_cli import parse_cli_output
from sentinel.accessibility import (
    LEVELS,
    STANDARDS,
    VERSIONS,
    standard_choices,
    standard_id,
    standard_label,
)
from sentinel.compiler.compiler import parse_accessibility, parse_url
from sentinel.engine.driver import ElementFacts
from sentinel.engine.executor import compare
from sentinel.engine.locators import implicit_role, raw_candidates
from sentinel.models import Impact, Match, Strategy


class TestParseUrl:
    @pytest.mark.parametrize(
        ('text', 'expected'),
        [
            ("open https://example.com/a?b=1.", "https://example.com/a?b=1"),
            ("open google.com", "https://google.com"),
            ("go to shop.example.co.uk/cart", "https://shop.example.co.uk/cart"),
            ("open localhost:8000/login", "http://localhost:8000/login"),
        ],
    )
    def test_finds_urls(self, text: str, expected: str) -> None:
        assert parse_url(text) == expected

    def test_relative_path_uses_start_url(self) -> None:
        assert (
            parse_url("open /cart", "https://shop.test/home")
            == "https://shop.test/cart"
        )

    def test_no_url_falls_back_to_start_url(self) -> None:
        assert (
            parse_url("open google chrome", "https://google.com")
            == "https://google.com"
        )
        assert parse_url("open the browser") is None


class TestParseAccessibility:
    @pytest.mark.parametrize(
        ('text', 'standard', 'impact'),
        [
            ("page is accessible", "wcag21aa", Impact.MINOR),
            ("meets WCAG 2.2 AA", "wcag22aa", Impact.MINOR),
            ("meets WCAG AAA", "wcag21aaa", Impact.MINOR),
            ("meets WCAG 2.2 AAA", "wcag22aaa", Impact.MINOR),
            ("meets WCAG 2.0 AA", "wcag2aa", Impact.MINOR),
            ("reaches level A", "wcag21a", Impact.MINOR),
            ("meets WCAG 2.2 A, serious or worse", "wcag22a", Impact.SERIOUS),
            ("no serious accessibility problems", "wcag21aa", Impact.SERIOUS),
            ("follows best practice, critical only", "best-practice", Impact.CRITICAL),
        ],
    )
    def test_reads_level_and_threshold(
        self, text: str, standard: str, impact: Impact
    ) -> None:
        assert parse_accessibility(text) == (standard, impact)


class TestStandards:
    def test_every_version_has_the_three_levels(self) -> None:
        wcag = [found for found in STANDARDS.values() if found.version]
        assert {(found.version, found.level) for found in wcag} == {
            (version, level) for version in VERSIONS for level in LEVELS
        }
        assert STANDARDS["best-practice"].tags == ("best-practice",)

    def test_a_level_includes_the_levels_and_versions_below_it(self) -> None:
        assert STANDARDS["wcag2a"].tags == ("wcag2a",)
        assert STANDARDS["wcag21aa"].tags == (
            "wcag2a",
            "wcag2aa",
            "wcag21a",
            "wcag21aa",
        )
        strictest = set(STANDARDS["wcag22aaa"].tags)
        for found in STANDARDS.values():
            if found.version:
                assert set(found.tags) <= strictest, found.id
        assert "wcag2aaa" in STANDARDS["wcag21aaa"].tags
        assert "wcag2aaa" not in STANDARDS["wcag22aa"].tags

    def test_names_for_people(self) -> None:
        assert standard_id("2.0", "AA") == "wcag2aa"
        assert standard_id("2.2", "AAA") == "wcag22aaa"
        assert standard_label("wcag21aaa") == "WCAG 2.1 AAA"
        assert standard_label("made-up") == "made-up"
        choices = standard_choices()
        assert list(choices) == list(STANDARDS)
        assert choices["wcag21a"] == "WCAG 2.1, level A"
        assert choices["wcag22aaa"] == "WCAG 2.2, level AAA (includes A and AA)"


class TestCompare:
    @pytest.mark.parametrize(
        ('actual', 'expected', 'mode', 'ignore_case', 'result'),
        [
            ("The Black Box", "box", Match.CONTAINS, True, True),
            ("The Black Box", "box", Match.CONTAINS, False, False),
            (" Box ", "box", Match.EQUALS, True, True),
            ("Box of Rain", "Box", Match.STARTS_WITH, False, True),
            ("Jukebox", "box", Match.ENDS_WITH, True, True),
            ("7 records", r"^\d+ records$", Match.REGEX, True, True),
            ("7", "5", Match.AT_LEAST, False, True),
            ("7", "5", Match.AT_MOST, False, False),
            ("many", "5", Match.AT_LEAST, False, False),
            ("abc", "(", Match.REGEX, True, False),
        ],
    )
    def test_modes(
        self, actual: str, expected: str, mode: Match, ignore_case: bool, result: bool
    ) -> None:
        assert compare(actual, expected, mode, ignore_case) is result


class TestLocatorGuesses:
    def test_implicit_roles(self) -> None:
        assert implicit_role(ElementFacts(tag="a", href=True)) == "link"
        assert implicit_role(ElementFacts(tag="a")) == ""
        assert implicit_role(ElementFacts(tag="input", type="search")) == "searchbox"
        assert (
            implicit_role(ElementFacts(tag="textarea", role="combobox")) == "combobox"
        )
        assert implicit_role(ElementFacts(tag="select")) == "combobox"
        assert implicit_role(ElementFacts(tag="div")) == ""

    def test_role_candidates_use_every_known_name(self) -> None:
        facts = ElementFacts(tag="button", aria_label="Close", text="X", title="Close")
        found = raw_candidates(facts, Strategy.ROLE)
        assert [(item.value, item.name) for item in found] == [
            ("button", "Close"),
            ("button", "X"),
        ]

    def test_heading_keeps_its_level(self) -> None:
        facts = ElementFacts(tag="h3", text="Box of Rain", level=3)
        assert raw_candidates(facts, Strategy.ROLE)[0].level == 3

    def test_text_locator_needs_short_own_text(self) -> None:
        long_text = "word " * 30
        assert raw_candidates(
            ElementFacts(tag="p", text="Hi", own_text="Hi"), Strategy.TEXT
        )
        for facts in (
            ElementFacts(tag="p", text=long_text, own_text=long_text),
            ElementFacts(tag="header", text="Shop Find a record", own_text=""),
        ):
            assert raw_candidates(facts, Strategy.TEXT) == []

    def test_css_prefers_id_then_name_then_path(self) -> None:
        facts = ElementFacts(tag="input", id="q", name_attr="q", css_path="#q")
        values = [item.value for item in raw_candidates(facts, Strategy.CSS)]
        assert values == ["#q", 'input[name="q"]']


class TestParseCliOutput:
    def test_reads_structured_output_and_usage(self) -> None:
        raw = json.dumps(
            {
                "is_error": False,
                "structured_output": {"verb": "click"},
                "total_cost_usd": 0.002,
                "usage": {
                    "input_tokens": 5,
                    "cache_creation_input_tokens": 1000,
                    "cache_read_input_tokens": 200,
                    "output_tokens": 40,
                },
                "modelUsage": {
                    "claude-haiku-5-5": {"costUSD": 0.0001},
                    "claude-sonnet-5-5": {"costUSD": 0.0019},
                },
                "duration_ms": 900,
            }
        )
        result = parse_cli_output(raw)
        assert result.success and result.data == {"verb": "click"}
        assert (result.input_tokens, result.output_tokens) == (1205, 40)
        assert result.model == "claude-sonnet-5-5" and result.cost_usd == 0.002

    def test_falls_back_to_result_text(self) -> None:
        result = parse_cli_output(json.dumps({"result": '{"a": 1}'}))
        assert result.success and result.data == {"a": 1}

    def test_reports_cli_errors(self) -> None:
        result = parse_cli_output(
            json.dumps({"is_error": True, "result": "Not logged in"})
        )
        assert not result.success and result.error == "Not logged in"

    def test_reports_garbage(self) -> None:
        assert not parse_cli_output("Segmentation fault").success
        assert not parse_cli_output(json.dumps({"result": "plain words"})).success
