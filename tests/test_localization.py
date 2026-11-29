"""Localization checks on plain texts, and the settings form (no browser)."""

import json
import re
from pathlib import Path
from typing import Any

import pytest

from sentinel.cards import dump_card, load_card, save_card
from sentinel.check import check_card
from sentinel.engine.axe import detail
from sentinel.engine.l10n import in_other_language, tally
from sentinel.engine.runner import in_language, with_query
from sentinel.engine.session import stored_value
from sentinel.languages import (
    DEFAULT_KEY_STYLE,
    KEY_STYLES,
    LANGUAGES,
    guess_style,
    language_choices,
    language_name,
    styled_key,
    tidy_code,
)
from sentinel.localization import (
    LEVEL_OF,
    LocaleFacts,
    PageTexts,
    check_page,
    comparable,
    facts_from,
    looks_like_key,
    number_marks,
    source_texts,
    wrong_date,
    wrong_number,
)
from sentinel.models import (
    Card,
    Check,
    CompiledAssert,
    Language,
    Localization,
    LocalizationLevel,
    Match,
    Step,
    StepType,
)
from sentinel.pytest_plugin import format_result
from sentinel.results import CardResult, Status, StepResult
from sentinel.ui.components.findings import (
    elements_of,
    level_counts,
    place_of,
    severity_counts,
    total_elements,
)
from sentinel.ui.components.localization_form import (
    add_language,
    build,
    move_up,
    restyle,
    rows_of,
    style_of,
    values_of,
)
from sentinel.ui.run_control import RunHandle, poll
from sentinel.ui.run_progress import progress_text

# As the browser reports them (see locale_facts.js and the browser tests).
EN_GB = LocaleFacts("en-GB", ".", ",", ("day", "month", "year"), "/", ":", False)
EN_US = LocaleFacts("en-US", ".", ",", ("month", "day", "year"), "/", ":", True)
DE = LocaleFacts("de-DE", ",", ".", ("day", "month", "year"), ".", ":", False)
FR = LocaleFacts("fr-FR", ",", " ", ("day", "month", "year"), "/", ":", False)
SV = LocaleFacts("sv-SE", ",", " ", ("year", "month", "day"), "-", ":", False)
FI = LocaleFacts("fi-FI", ",", " ", ("day", "month", "year"), ".", ".", False)
DE_CH = LocaleFacts("de-CH", ".", "'", ("day", "month", "year"), ".", ":", False)
GERMAN = Language(code="de-DE", key="de")


def texts(*items: str | dict[str, Any]) -> PageTexts:
    """A page showing the given texts."""
    return PageTexts(
        [
            item if isinstance(item, dict) else {"text": item, "where": "p"}
            for item in items
        ]
    )


def found(
    page: PageTexts, facts: LocaleFacts = DE, **more: Any
) -> list[tuple[str, str]]:
    """The rule and text of every problem on a page checked as German."""
    source = more.pop("source", None)
    problems = check_page(page, GERMAN, facts, source, more.pop("ignore", []))
    return [(item["id"], item["text"]) for item in problems]


class TestNumbers:
    @pytest.mark.parametrize(
        ("token", "marks"),
        [
            ("1,234.56", (",", ".", "1234", "56")),
            ("1.234.567,891", (".", ",", "1234567", "891")),
            ("1.234.567", (".", None, "1234567", "")),
            ("12,5", (None, ",", "12", "5")),
            ("1 234", (" ", None, "1234", "")),
            ("1'234.50", ("'", ".", "1234", "50")),
        ],
    )
    def test_how_a_number_is_written(self, token: str, marks: tuple[Any, ...]) -> None:
        assert number_marks(token) == marks

    @pytest.mark.parametrize("token", ["1.234", "1,234", "1234", "1.2.3", "10.0.0.1"])
    def test_what_cannot_be_read_for_certain_is_left_alone(self, token: str) -> None:
        # 1.234 is a thousand in German and a fraction in English.
        assert number_marks(token) is None
        assert wrong_number(token, DE) is None

    def test_the_wrong_marks_are_named_with_the_right_form(self) -> None:
        assert wrong_number("1,234.56", DE) == "1.234,56"
        assert wrong_number("1.234,56", DE) is None
        assert wrong_number("1.234,56", EN_GB) == "1,234.56"
        assert wrong_number("12.5", DE) == "12,5"
        assert wrong_number("12,5", DE) is None
        assert wrong_number("1,234,567", DE) == "1.234.567"
        assert wrong_number("1.234.567,5", FR) == "1 234 567,5"

    def test_spaces_and_apostrophes_that_look_alike_count_as_one(self) -> None:
        assert wrong_number("1 234 567,5", FR) is None  # no-break, not narrow
        assert wrong_number("1’234.50", DE_CH) is None  # typographic apostrophe

    def test_a_day_or_a_time_is_not_a_number(self) -> None:
        assert wrong_number("24.11", DE) is None  # 24 November
        assert wrong_number("14.05", FI) is None  # five past two
        assert wrong_number("14.50", DE) == "14,50"  # no month 50: a price


class TestDates:
    def is_wrong(self, text: str, facts: LocaleFacts) -> bool:
        date = re.search(r"(\d{1,4})([./-])(\d{1,2})\2(\d{2,4})", text)
        assert date is not None
        return wrong_date(date, facts)

    def test_the_separator_of_the_language(self) -> None:
        assert not self.is_wrong("07.03.2026", DE)
        assert self.is_wrong("07/03/2026", DE)
        assert self.is_wrong("07.03.2026", EN_GB)
        assert not self.is_wrong("07/03/2026", FR)

    def test_day_and_month_the_wrong_way_round(self) -> None:
        assert self.is_wrong("03/24/2026", EN_GB)  # no month 24
        assert not self.is_wrong("24/03/2026", EN_GB)
        assert self.is_wrong("24/03/2026", EN_US)
        assert not self.is_wrong("03/07/2026", EN_US)  # could be either: not reported

    def test_the_international_form_is_right_everywhere(self) -> None:
        assert not self.is_wrong("2026-03-07", DE)
        assert not self.is_wrong("2026-03-07", SV)
        assert self.is_wrong("07.03.2026", SV)  # Swedish writes the year first
        assert self.is_wrong("2026/03/07", DE)

    def test_what_is_no_date_is_left_alone(self) -> None:
        assert not self.is_wrong("99/99/2026", DE)


class TestKeys:
    @pytest.mark.parametrize(
        "text", ["login.title", "order.state.label", "LOGIN_TITLE", "sign_in_button"]
    )
    def test_a_key_is_recognised(self, text: str) -> None:
        assert looks_like_key(text)

    @pytest.mark.parametrize(
        "text",
        [
            "example.com",
            "report.pdf",
            "Sign in",
            "v1.2",
            "1.2.3",
            "Login",
            "R-1001",
            "a@b.de",
        ],
    )
    def test_addresses_files_and_words_are_not_keys(self, text: str) -> None:
        assert not looks_like_key(text)


class TestPageChecks:
    def test_a_text_that_reads_the_same_as_in_the_first_language(self) -> None:
        source = source_texts(texts("Your order is on its way.", "Price", "OK", "42"))
        page = texts("Your order is on its way.", "Preis", "OK", "42")
        assert found(page, source=source) == [
            ("same-as-source", "Your order is on its way.")
        ]
        # Without a first language to compare with, nothing can be said.
        assert found(page) == []

    def test_short_words_numbers_and_addresses_are_right_to_stay(self) -> None:
        assert not comparable("OK") and not comparable("42") and not comparable("kg")
        assert not comparable("ada@example.com") and not comparable("https://a.test/x")
        assert comparable("Order") and comparable("Größe")

    def test_names_that_need_no_translation(self) -> None:
        source = source_texts(texts("Acme", "Acme Admin Portal", "Acme Flow XL"))
        page = texts("Acme", "Acme Admin Portal", "Acme Flow XL")
        ignore = ["Acme", "Acme Flow XL"]
        assert found(page, source=source, ignore=ignore) == [
            ("same-as-source", "Acme Admin Portal")
        ]

    def test_a_table_cell_holds_data_not_wording(self) -> None:
        source = source_texts(texts("Kind of Blue", "Record"))
        page = texts({"text": "Kind of Blue", "data": True}, {"text": "Record"})
        assert found(page, source=source) == [("same-as-source", "Record")]

    def test_a_key_shown_instead_of_a_text(self) -> None:
        assert found(texts("order.state.label")) == [
            ("translation-key", "order.state.label")
        ]

    def test_broken_content(self) -> None:
        page = texts(
            "Hallo {{name}}, danke.",
            "Noch %(count)s Tage",
            "GrÃ¶ÃŸe",
            "Fish &amp; Chips",
            "Bitte <b>jetzt</b> bestätigen",
            {"text": "Sendung jetzt verfolgen", "clipped": True},
        )
        assert [rule for rule, _ in found(page)] == [
            "placeholder",
            "placeholder",
            "broken-characters",
            "html-as-text",
            "html-as-text",
            "cut-off",
        ]

    def test_the_language_the_page_names(self) -> None:
        page = PageTexts([], lang="en")
        (problem,) = check_page(page, GERMAN, DE, None, [])
        assert problem["id"] == "page-language" and "expected de-DE" in problem["note"]
        assert check_page(PageTexts([], lang="de"), GERMAN, DE, None, []) == []
        assert check_page(PageTexts([], lang="de_AT"), GERMAN, DE, None, []) == []
        assert check_page(PageTexts([], lang=""), GERMAN, DE, None, []) == []

    def test_formats_inside_a_sentence(self) -> None:
        page = texts("Bestellt am 03/07/2026 um 2:05 PM für 1,234.50 €")
        problems = check_page(page, GERMAN, DE, None, [])
        assert [(item["id"], item["text"], item["note"]) for item in problems] == [
            ("date-format", "03/07/2026", ""),
            ("time-format", "2:05 PM", "expected like 14:05"),
            ("number-format", "1,234.50", "expected like 1.234,50"),
        ]
        right = texts("Bestellt am 07.03.2026 um 14:05 für 1.234,50 €")
        assert found(right) == []

    def test_a_language_the_browser_does_not_know_has_no_format_checks(self) -> None:
        unknown = LocaleFacts("xx", known=False)
        assert found(texts("1,234.50 on 03/07/2026"), unknown) == []
        assert not facts_from("xx", {}).known and not facts_from("xx", None).known

    def test_each_text_is_reported_once_and_every_rule_has_a_level(self) -> None:
        assert found(texts("12.5 kg", "12.5 kg")) == [("number-format", "12.5")]
        assert set(LEVEL_OF.values()) == set(LocalizationLevel)

    def test_facts_lose_the_invisible_marks_of_arabic(self) -> None:
        raw = {
            "known": True,
            "dateSeparator": "‏/",
            "dateOrder": ["day", "month", "year"],
        }
        assert facts_from("ar-SA", raw).date_separator == "/"


class TestSettings:
    def test_a_language_code_is_tidied_and_checked(self) -> None:
        assert Language(code="de_DE").code == "de-DE"
        assert Language(code="de-DE", key="german").name == "german"
        assert (
            Language(code="de-DE").name == "de-DE"
            and Language(code="de-DE").base == "de"
        )
        with pytest.raises(ValueError, match="language code"):
            Language(code="German!")

    def test_a_switch_needs_its_name_and_a_language_comes_once(self) -> None:
        with pytest.raises(ValueError, match="needs a 'name'"):
            Localization(languages=[Language(code="en")], switch="storage")
        with pytest.raises(ValueError, match="only once"):
            Localization(languages=[Language(code="de-DE"), Language(code="de_de")])
        with pytest.raises(ValueError):
            Localization(languages=[])

    def test_the_setting_survives_a_card_file(self, tmp_path: Path) -> None:
        config = Localization(
            languages=[
                Language(code="en-GB", key="en"),
                Language(code="de-DE", key="de"),
            ],
            switch="storage",
            name="i18nextLng",
            check=[LocalizationLevel.UNTRANSLATED],
            ignore=["Acme"],
        )
        card = Card(name="In two languages", localization=config)
        assert "key: de" in dump_card(card)
        path = tmp_path / "two.card.yaml"
        save_card(card, path)
        loaded = load_card(path).card
        assert loaded is not None and loaded.localization == config

    def test_the_form_builds_the_setting_from_its_rows(self) -> None:
        rows = [
            {"code": "en-GB", "key": "en"},
            {"code": "de_DE", "key": " de "},
            {"code": "fr-FR", "key": "fr-FR"},  # only repeats the code
        ]
        config, wrong = build({"languages": rows, "ignore": "Acme\n\nOMG"})
        assert config is not None and not wrong
        assert [(item.code, item.key) for item in config.languages] == [
            ("en-GB", "en"),
            ("de-DE", "de"),
            ("fr-FR", ""),
        ]
        assert config.ignore == ["Acme", "OMG"]
        assert rows_of(config.languages)[1] == {"code": "de-DE", "key": "de"}
        assert build(values_of(config))[0] == config
        assert build(values_of(None))[0] is not None  # the example is usable as it is

    def test_a_language_is_added_with_the_apps_value_in_the_chosen_format(self) -> None:
        rows: list[dict[str, str]] = []
        assert add_language(rows, "en-GB", "underscore") == ""
        assert add_language(rows, "no-NO", "underscore") == ""
        assert add_language(rows, "ar", "underscore") == ""
        assert add_language(rows, "de_lu", "underscore") == ""  # typed, not on the list
        assert rows == [
            {"code": "en-GB", "key": "en_GB"},
            {"code": "no-NO", "key": "no_NO"},
            {"code": "ar", "key": "ar"},
            {"code": "de-LU", "key": "de_LU"},
        ]
        assert "already" in add_language(rows, "EN_gb", "underscore")
        assert "not a language code" in add_language(rows, "German!", "underscore")
        assert len(rows) == 4

    def test_the_first_language_is_the_reference_and_others_can_move_up(self) -> None:
        rows = [{"code": "en-GB", "key": "en"}, {"code": "de-DE", "key": "de"}]
        move_up(rows, 1)
        assert [row["code"] for row in rows] == ["de-DE", "en-GB"]
        move_up(rows, 0)  # the first one has nowhere to go
        assert [row["code"] for row in rows] == ["de-DE", "en-GB"]

    def test_every_value_can_be_rewritten_in_one_format(self) -> None:
        rows = [{"code": "en-GB", "key": "en_GB"}, {"code": "nb-NO", "key": "no_NO"}]
        assert style_of([rows[0]]) == "underscore"
        restyle(rows, "language")
        assert rows == [{"code": "en-GB", "key": "en"}, {"code": "nb-NO", "key": "nb"}]
        assert style_of(rows) == "language"
        restyle(rows, "code")
        assert [row["key"] for row in rows] == ["en-GB", "nb-NO"]

    def test_codes_and_names_of_the_list(self) -> None:
        assert (
            tidy_code("de_de") == "de-DE" and tidy_code(" zh-hans-cn ") == "zh-Hans-CN"
        )
        assert styled_key("no-NO", "underscore") == "no_NO"
        assert styled_key("nb-NO", "language") == "nb"
        assert styled_key("ar", "underscore") == "ar"
        assert language_choices()["de-DE"] == "German (Germany) · de-DE"
        assert language_name("de_DE") == "German (Germany)"
        assert language_name("de-LU") == "Other language"
        assert guess_style([("de-DE", "")]) == DEFAULT_KEY_STYLE
        assert list(KEY_STYLES.values()) == ["de_DE", "de", "de-DE"]
        # Every listed code is one the card model accepts.
        for code in LANGUAGES:
            assert Language(code=code).code == code

    def test_the_value_kept_in_storage_can_be_in_quotes(self) -> None:
        german = Language(code="de-DE", key="de_DE")
        plain = Localization(languages=[german], switch="storage", name="lang")
        assert stored_value(plain, german) == "de_DE"
        quoted = plain.model_copy(update={"quoted": True})
        assert stored_value(quoted, german) == '"de_DE"'
        rows = [{"code": "de-DE", "key": "de_DE"}]
        typed = {"languages": rows, "switch": "storage", "name": "k", "quoted": True}
        config, _ = build(typed)
        assert config is not None and config.quoted
        assert values_of(config)["quoted"] is True
        # Quotes only mean something for browser storage.
        cookie, _ = build(typed | {"switch": "cookie"})
        assert cookie is not None and not cookie.quoted

    def test_the_form_says_what_is_wrong(self) -> None:
        assert build({"languages": []}) == (None, "Add at least one language.")
        english = [{"code": "en", "key": ""}]
        assert "needs a 'name'" in build({"languages": english, "switch": "cookie"})[1]

    def test_the_language_of_a_run_is_not_a_data_column(self, tmp_path: Path) -> None:
        step = Step(
            type=StepType.ACTION,
            text="choose {{language_key}} in the language menu",
            options={
                "verb": "select",
                "value": "{{language_key}}",
                "locator": {"strategy": "css", "value": "#lang"},
            },
        )
        card = Card(name="Menu", steps=[step])
        path = tmp_path / "menu.card.yaml"
        save_card(card, path)
        errors = check_card(path).errors
        assert any("not checked in any language" in error for error in errors)
        card.localization = Localization(
            languages=[Language(code="de-DE", key="Deutsch")]
        )
        save_card(card, path)
        assert check_card(path).errors == []


class TestRunning:
    def test_a_step_can_name_the_language(self) -> None:
        german = Language(code="de-DE", key="Deutsch")
        assert in_language(None, None) is None
        assert in_language({"word": "a"}, None) == {"word": "a"}
        assert in_language(None, german) == {
            "language": "de-DE",
            "language_key": "Deutsch",
        }
        assert in_language({"word": "a"}, german)["word"] == "a"

    def test_a_language_in_the_address(self) -> None:
        assert (
            with_query("https://a.test/x", "lang", "de") == "https://a.test/x?lang=de"
        )
        assert (
            with_query("https://a.test/x?lang=en&page=2#top", "lang", "de")
            == "https://a.test/x?page=2&lang=de#top"
        )

    def test_problems_are_counted_by_level(self) -> None:
        problems = [
            {"level": "format"},
            {"level": "untranslated"},
            {"level": "untranslated"},
        ]
        assert tally(problems) == "2 not translated, 1 format"

    def test_the_page_follows_the_language_that_is_running(
        self, tmp_path: Path
    ) -> None:
        events = tmp_path / "events.jsonl"

        def write(*lines: dict[str, Any]) -> None:
            with events.open("a") as handle:
                handle.writelines(json.dumps(line) + "\n" for line in lines)

        handle = RunHandle("run", "card", events, tmp_path / "log")
        write(
            {"event": "card_started", "languages": ["en-GB", "de-DE"], "rows": 0},
            {"event": "step_started", "index": 0, "language": "en-GB", "row": None},
            {
                "event": "step_finished",
                "index": 0,
                "status": "passed",
                "language": "en-GB",
            },
        )
        poll(handle)
        assert handle.language == "en-GB" and 0 in handle.steps
        assert progress_text(handle, 2).startswith(
            "en-GB (1 of 2): running step 1 of 2"
        )
        scan = {"event": "step_finished", "index": 0, "auto": True, "language": "de-DE"}
        write(
            {"event": "step_started", "index": 0, "language": "de-DE", "row": None},
            scan | {"type": "accessibility", "status": "passed"},
            scan | {"type": "localization", "status": "failed"},
            scan | {"type": "localization", "status": "passed"},
        )
        poll(handle)
        # A new language starts with an empty list; a later check of a kind replaces it.
        assert handle.language == "de-DE" and handle.steps == {}
        assert [(item["type"], item["status"]) for item in handle.scans[0]] == [
            ("accessibility", "passed"),
            ("localization", "passed"),
        ]

    def test_the_text_report_has_a_heading_per_language(self) -> None:
        result = CardResult(card_id="c", name="Card")
        problem = {
            "level": "format",
            "help": "A number is wrong",
            "text": "1,5",
            "note": "x",
        }
        result.steps = [
            StepResult(0, "a", "navigate", "open", Status.PASSED, language="en-GB"),
            StepResult(0, "a", "navigate", "open", Status.PASSED, language="de-DE"),
            StepResult(
                0,
                "",
                "localization",
                "Localization of Shop (de-DE)",
                Status.FAILED,
                language="de-DE",
                auto=True,
                details=[problem],
            ),
        ]
        lines = format_result(result).splitlines()
        assert lines[1] == "  Language en-GB:" and lines[3] == "  Language de-DE:"
        assert '       - format: A number is wrong: "1,5" (x)' in lines


class TestWordingChecksInOtherLanguages:
    GERMAN = Language(code="de-DE", key="de")

    def check(self, **fields: Any) -> CompiledAssert:
        return CompiledAssert(**({"check": Check.TEXT, "match": Match.EQUALS} | fields))

    def test_wording_is_not_compared_without_a_translation(self) -> None:
        check = self.check(expected="Sign in to your account")
        run, skipped = in_other_language(check, check, self.GERMAN)
        assert skipped == "Sign in to your account"
        # What is left to ask: that there is some text at all.
        assert (run.expected, run.match, run.negate) == (r"\S", Match.REGEX, False)
        title = self.check(check=Check.TITLE, expected="Order summary", negate=True)
        assert in_other_language(title, title, self.GERMAN)[1] == "Order summary"

    def test_a_translation_given_for_the_language_is_compared(self) -> None:
        check = self.check(
            expected="Sign in", expected_in={"de": "Anmelden", "fr-FR": "Connexion"}
        )
        run, skipped = in_other_language(check, check, self.GERMAN)
        assert (run.expected, run.match, skipped) == ("Anmelden", Match.EQUALS, "")
        swiss = Language(code="de-CH")
        assert in_other_language(check, check, swiss)[0].expected == "Anmelden"
        exact = self.check(
            expected="Sign in", expected_in={"de": "x", "de_CH": "Login"}
        )
        assert in_other_language(exact, exact, swiss)[0].expected == "Login"
        # French is listed for France only, so Belgian French has no translation.
        belgian = Language(code="fr-BE")
        assert in_other_language(check, check, belgian)[1] == "Sign in"

    def test_what_does_not_change_with_the_language_stays_compared(self) -> None:
        unchanged = [
            self.check(check=Check.VALUE, expected="ada@example.com"),
            self.check(check=Check.COUNT, expected="6"),
            self.check(check=Check.ATTRIBUTE, name="type", expected="password"),
            self.check(check=Check.URL, expected="/records"),
            self.check(expected="R-1001"),  # a code, not wording
            self.check(check=Check.VISIBLE),
        ]
        for check in unchanged:
            assert in_other_language(check, check, self.GERMAN) == (check, "")

    def test_a_text_from_a_data_row_stays_compared(self) -> None:
        template = self.check(expected="{{product}}")
        filled = self.check(expected="Kind of Blue")
        assert in_other_language(filled, template, self.GERMAN) == (filled, "")


class TestFindingsDisplay:
    def test_accessibility_findings_keep_what_the_element_looks_like(self) -> None:
        node = {
            "target": [".mb-4"],
            "html": '<div class="mb-4">\n   Sign in to your account</div>',
            "failureSummary": "Fix any of the following:\n  Some page content is not contained by landmarks",
        }
        item = detail(
            {"id": "region", "impact": "moderate", "help": "Landmarks"}, [node] * 7
        )
        assert item["nodes"] == 7 and len(item["elements"]) == 5
        assert elements_of(item)[0] == {
            "target": ".mb-4",
            "html": '<div class="mb-4"> Sign in to your account</div>',
            "why": "Some page content is not contained by landmarks",
        }
        # A run saved before this was kept still shows its selectors.
        old = {"targets": [".a", ".b"], "nodes": 2}
        assert [element["target"] for element in elements_of(old)] == [".a", ".b"]

    def test_counts_for_the_summary_line(self) -> None:
        details = [
            {"impact": "moderate", "nodes": 3},
            {"impact": "critical", "nodes": 1},
            {"impact": "moderate", "nodes": 2},
        ]
        assert severity_counts(details) == [("critical", 1), ("moderate", 2)]
        assert total_elements(details) == 6
        levels = [{"level": "format"}, {"level": "untranslated"}, {"level": "format"}]
        assert level_counts(levels) == [("untranslated", 1), ("format", 2)]

    def test_where_a_text_is(self) -> None:
        assert place_of({"where": "#search", "kind": "placeholder"}) == (
            "#search · placeholder of a field"
        )
        assert place_of({"where": "#title", "kind": "text"}) == "#title"
