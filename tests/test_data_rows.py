"""Data rows: one card that runs once for every row of a table."""

import json
from pathlib import Path
from typing import Any

from conftest import FakeLlm, action_answer, assert_answer, ref_of
from test_free_cards import explore, free_card, script, step

from sentinel.cards import dump_card, load_card, save_card
from sentinel.check import check_card
from sentinel.compiler.compiler import Compiler
from sentinel.config import Settings
from sentinel.data_rows import (
    anchors,
    clean_rows,
    fit_rows,
    format_table,
    parse_table,
    placeholders,
    render,
    render_text,
    row_label,
    shape_rows,
    templatize,
)
from sentinel.engine.driver import PlaywrightDriver
from sentinel.engine.locators import build_target
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.ui.components.data_rows import import_rows
from sentinel.models import (
    Card,
    CompiledAction,
    CompiledAssert,
    Locator,
    Step,
    StepType,
    Strategy,
)
from sentinel.results import Status

ROWS = [{"code": "R-1001"}, {"code": "R-1003"}, {"code": "R-1006"}]
ADD = (
    "Click New window item. Type {{code}} into the Product field. "
    "Select the record that shows the same code. Click Save. "
    "Check that the message says Saved {{code}}."
)
ITEMS = Locator(strategy=Strategy.CSS, value="#window-items tbody td:first-child")


class TestTexts:
    def test_placeholders_are_found_and_filled(self) -> None:
        text = "Type {{ code }} then {{name}} and {{code}} again"
        assert placeholders(text) == ["code", "name"]
        row = {"code": "R-1", "name": "Box"}
        assert render_text(text, row) == "Type R-1 then Box and R-1 again"
        assert render_text("keep {{other}}", row) == "keep {{other}}"
        assert render({"a": ["{{code}}", 3], "b": {"c": "x {{name}}"}}, row) == {
            "a": ["R-1", 3],
            "b": {"c": "x Box"},
        }

    def test_values_are_swapped_back_for_placeholders(self) -> None:
        row = {"code": "R-1001", "title": "Box of Rain", "n": "1"}
        raw = {"value": "R-1001", "name": "Box of Rain (R-1001)", "level": 1, "x": "h1"}
        assert templatize(raw, row) == {
            "value": "{{code}}",
            "name": "{{title}} ({{code}})",
            "level": 1,
            "x": "h1",  # a one-character value is too short to swap safely
        }
        assert anchors(row) == ["Box of Rain", "R-1001"]
        assert row_label(row) == "code=R-1001, title=Box of Rain, n=1"

    def test_table_text_round_trip(self) -> None:
        text = 'code, title\nR-1001, Box of Rain\nR-1005, "The Box, Volume 2"\n\n'
        rows, problem = parse_table(text)
        assert not problem
        assert rows == [
            {"code": "R-1001", "title": "Box of Rain"},
            {"code": "R-1005", "title": "The Box, Volume 2"},
        ]
        assert parse_table(format_table(rows)) == (rows, "")
        assert parse_table("code\ttitle\nR-1\tBox, large") == (
            [{"code": "R-1", "title": "Box, large"}],
            "",
        )
        assert parse_table("") == ([], "") and format_table([]) == ""

    def test_bad_tables_are_explained(self) -> None:
        assert "has 1 values, but the first line names 2 columns" in (
            parse_table("a, b\nonly")[1]
        )
        assert "must name the columns" in parse_table("2842671\n2842681")[1]
        assert "must name the columns" in parse_table("a, a\n1, 2")[1]


SHOP_COLUMNS = ["name", "music_genre", "format"]


class TestFillingTheTable:
    def test_file_columns_are_matched_loosely_by_name(self) -> None:
        text = "Name;Music Genre;Country;Format\nRecord A;Jazz;Germany;LP\nRecord B;Jazz/Blues;Germany;CD/LP\n"
        rows, problem, note = import_rows(text, SHOP_COLUMNS)
        assert not problem and note == "left out: Country"
        assert rows == [
            {"name": "Record A", "music_genre": "Jazz", "format": "LP"},
            {"name": "Record B", "music_genre": "Jazz/Blues", "format": "CD/LP"},
        ]

    def test_file_exported_by_excel_with_a_byte_order_mark(self) -> None:
        rows, problem, _ = import_rows("\ufeffname,format\nRecord A,LP\n", SHOP_COLUMNS)
        assert not problem and rows == [
            {"name": "Record A", "music_genre": "", "format": "LP"}
        ]

    def test_import_says_what_is_missing_or_wrong(self) -> None:
        _, problem, note = import_rows("name\nRecord A\n", SHOP_COLUMNS)
        assert not problem and note == "nothing for: music_genre, format"
        assert (
            "No column in the file matches"
            in import_rows("x,y\n1,2\n", SHOP_COLUMNS)[1]
        )
        assert import_rows("name,format\n", SHOP_COLUMNS)[1] == (
            "The file has column names but no rows."
        )
        assert "first line names 2 columns" in import_rows("a,b\n1\n", SHOP_COLUMNS)[1]

    def test_rows_follow_the_cards_columns(self) -> None:
        rows = [{"format": "LP", "old": "x", "name": "Record A"}]
        assert shape_rows(rows, SHOP_COLUMNS) == [
            {"name": "Record A", "music_genre": "", "format": "LP", "old": "x"}
        ]
        fitted, missing, ignored = fit_rows(rows, ["name"])
        assert (fitted, missing, ignored) == (
            [{"name": "Record A"}],
            [],
            ["format", "old"],
        )

    def test_empty_rows_are_dropped_and_values_trimmed(self) -> None:
        rows = [{"name": " Record A ", "format": ""}, {"name": "  ", "format": ""}]
        assert clean_rows(rows) == [{"name": "Record A", "format": ""}]

    def test_check_allows_gaps_but_not_a_column_with_no_value_at_all(
        self, tmp_path: Path
    ) -> None:
        card = Card(
            name="Rows",
            kind="free",
            description="Enter {{name}}, {{format}} and {{colour}}",
            data=[
                {"name": "Record A", "format": "LP", "colour": ""},
                {"name": "Record B", "format": "", "colour": ""},
            ],
        )
        save_card(card, tmp_path / "gap.card.yaml")
        found = check_card(tmp_path / "gap.card.yaml")
        about_data = [text for text in found.warnings if "data" in text]
        assert about_data == ["no data row has a value for 'colour'"]
        assert card.texts()[0] == "Enter {{name}}, {{format}} and {{colour}}"


class TestCardFile:
    def test_rows_are_saved_one_per_line(self, tmp_path: Path) -> None:
        card = Card(name="Rows", kind="free", description=ADD, data=ROWS)
        assert "- {code: R-1001}\n- {code: R-1003}" in dump_card(card)
        save_card(card, tmp_path / "rows.card.yaml")
        loaded = load_card(tmp_path / "rows.card.yaml").card
        assert loaded is not None and loaded.data == ROWS

    def test_check_names_a_placeholder_with_no_column(self, tmp_path: Path) -> None:
        wrong = Card(name="Rows", kind="free", description="Type {{sku}}", data=ROWS)
        save_card(wrong, tmp_path / "wrong.card.yaml")
        found = check_card(tmp_path / "wrong.card.yaml")
        assert any("{{sku}}" in text and "no column" in text for text in found.errors)
        assert "data column 'code' is never used" in found.warnings
        fine = Card(name="Rows", kind="free", description=ADD, data=ROWS)
        save_card(fine, tmp_path / "fine.card.yaml")
        checked = check_card(tmp_path / "fine.card.yaml")
        assert not checked.errors
        assert not any("column" in text for text in checked.warnings)


def _answers() -> list[Any]:
    """What Claude would answer for the first row of the description."""

    def new_item(prompt: str) -> dict[str, Any]:
        ref = ref_of(prompt, 'button "New window item"')
        return step("action", "click New window item", verb="click", ref=ref)

    def type_code(prompt: str) -> dict[str, Any]:
        ref = ref_of(prompt, 'placeholder="Look for a record"')
        return step(
            "action",
            "type R-1001 into the Product field",
            verb="fill",
            ref=ref,
            value="R-1001",
        )

    def pick(prompt: str) -> dict[str, Any]:
        ref = ref_of(prompt, "li[role=option]")
        return step(
            "action", "select the record with code R-1001", verb="click", ref=ref
        )

    def save(prompt: str) -> dict[str, Any]:
        ref = ref_of(prompt, 'button "Save"')
        return step("action", "click Save", verb="click", ref=ref)

    def saved(prompt: str) -> dict[str, Any]:
        ref = ref_of(prompt, "p[role=status]")
        return step(
            "assert",
            "the message says Saved R-1001",
            check="text",
            ref=ref,
            expected="Saved R-1001",
        )

    return [new_item, type_code, pick, save, saved]


def _listed(driver: PlaywrightDriver) -> list[str]:
    return driver.read(ITEMS, "text")


class TestRunningRows:
    def test_first_row_is_compiled_and_the_rest_replay_without_claude(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = free_card(f"{site_url}/listing.html", ADD)
        card.data = [dict(row) for row in ROWS]
        llm = script(*_answers())
        runner, result = explore(card, llm, driver, settings)
        assert result.passed, [(item.row, item.message) for item in result.steps]
        assert len(llm.prompts) == 6  # five instructions and "done", for row one only
        assert "Type R-1001 into" in llm.prompts[0] and "{{code}}" not in llm.prompts[0]
        assert _listed(driver) == ["R-1001", "R-1003", "R-1006"]

        # Every row has its own results, labelled with its values.
        assert [item.row for item in result.steps] == [0] * 6 + [1] * 6 + [2] * 6
        assert result.steps[7].row_label == "code=R-1003"
        assert result.steps[8].text == "type R-1003 into the Product field"

        # The saved steps hold placeholders, not the first row's values.
        fill, pick, check = (card.steps[index].compiled for index in (2, 3, 5))
        assert card.steps[2].text == "type {{code}} into the Product field"
        assert isinstance(fill, CompiledAction) and fill.value == "{{code}}"
        assert isinstance(pick, CompiledAction) and pick.target is not None
        assert pick.target.primary == Locator(
            strategy=Strategy.ROLE, value="option", name="{{code}}", exact=False
        )
        assert isinstance(check, CompiledAssert) and check.expected == "Saved {{code}}"
        assert not card.plan_stale() and not any(item.is_stale() for item in card.steps)
        assert runner.card_changed

    def test_new_steps_are_saved_before_the_other_rows_run(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = free_card(f"{site_url}/listing.html", ADD)
        card.data = [dict(row) for row in ROWS]
        log: list[Any] = []

        def keep(kept: Card) -> None:
            log.append(("saved", len(kept.steps), kept.plan_stale()))

        options = RunOptions(allow_ai=True, timeout_ms=2000, keep_card=keep)

        def sink(event: dict[str, Any]) -> None:
            log.append((event["event"], event.get("row")))

        runner = CardRunner(
            driver, Compiler(settings, script(*_answers())), options, sink
        )
        assert runner.run(card).passed
        # Saved once, complete, after the row Claude worked on and before row 2.
        saves = [index for index, item in enumerate(log) if item[0] == "saved"]
        assert len(saves) == 1 and log[saves[0]] == ("saved", 6, False)
        assert log[saves[0] + 1] == ("card_saved", None)
        assert log[saves[0] + 2] == ("step_started", 1)
        assert ("step_started", 1) not in log[: saves[0]]

    def test_saved_card_replays_all_rows_for_free(
        self,
        driver: PlaywrightDriver,
        site_url: str,
        settings: Settings,
        tmp_path: Path,
    ) -> None:
        card = free_card(f"{site_url}/listing.html", ADD)
        card.data = [dict(row) for row in ROWS[:1]]
        explore(card, script(*_answers()), driver, settings)
        save_card(card, tmp_path / "rows.card.yaml")
        loaded = load_card(tmp_path / "rows.card.yaml").card
        assert loaded is not None
        loaded.id = "rows"
        loaded.data = [{"code": "R-1008"}, {"code": "R-1002"}]
        silent = FakeLlm(lambda prompt: {})
        options = RunOptions(
            timeout_ms=2000, artifacts_dir=tmp_path / "run", screenshots="all"
        )
        result = CardRunner(driver, Compiler(settings, silent), options).run(loaded)
        assert result.passed and silent.prompts == []
        assert _listed(driver) == ["R-1001", "R-1008", "R-1002"]
        shots = sorted(path.name for path in (tmp_path / "run").glob("row-2-*.png"))
        assert shots[0] == "row-2-step-1.png" and len(shots) == 6

    def test_a_failed_row_does_not_stop_the_rows_after_it(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = free_card(f"{site_url}/listing.html", ADD)
        card.data = [{"code": "R-1001"}, {"code": "R-1001"}, {"code": "R-1004"}]
        _, result = explore(card, script(*_answers()), driver, settings)
        by_row = {
            row: [item.status for item in result.steps if item.row == row]
            for row in (0, 1, 2)
        }
        assert set(by_row[0]) == {Status.PASSED}
        assert by_row[1][-1] is Status.FAILED  # the shop refuses a duplicate
        assert set(by_row[2]) == {Status.PASSED}
        assert result.status is Status.FAILED
        duplicate = [item for item in result.steps if item.row == 1][-1]
        assert duplicate.actual == "Duplicate record: R-1001 is already in the window."
        # The message has an id of its own, so its locator does not depend on the row.
        check = card.steps[5].compiled
        assert isinstance(check, CompiledAssert) and check.target is not None
        assert check.target.primary == Locator(strategy=Strategy.CSS, value="#message")
        assert _listed(driver) == ["R-1001", "R-1004"]

    def test_step_card_with_placeholders(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        def answer(prompt: str) -> dict[str, Any]:
            if "Step (assert)" in prompt:
                ref = ref_of(prompt, 'span "Box of Rain (R-1001)"')
                return assert_answer(check="text", ref=ref, expected="R-1001")
            if "Step (action): type R-1001" in prompt:
                ref = ref_of(prompt, 'placeholder="Look for a record"')
                return action_answer(verb="fill", ref=ref, value="R-1001")
            if "Step (action): pick" in prompt:
                return action_answer(ref=ref_of(prompt, "li[role=option]"))
            return action_answer(ref=ref_of(prompt, 'button "New window item"'))

        card = Card(
            id="steps",
            name="Step card with rows",
            start_url=f"{site_url}/listing.html",
            data=[{"code": "R-1001"}, {"code": "R-1007"}],
            steps=[
                Step(type=StepType.NAVIGATE, text="open the shop window"),
                Step(type=StepType.ACTION, text="click New window item"),
                Step(type=StepType.ACTION, text="type {{code}} into the product field"),
                Step(type=StepType.ACTION, text="pick the record with code {{code}}"),
                Step(type=StepType.ASSERT, text="the selected record shows {{code}}"),
            ],
        )
        llm = FakeLlm(answer)
        options = RunOptions(allow_ai=True, timeout_ms=2000)
        result = CardRunner(driver, Compiler(settings, llm), options).run(card)
        assert result.passed, [(item.row, item.message) for item in result.steps]
        assert len(llm.prompts) == 4  # compiled for the first row only
        fill = card.steps[2].compiled
        assert isinstance(fill, CompiledAction) and fill.value == "{{code}}"
        assert card.steps[2].text == "type {{code}} into the product field"
        assert not any(item.is_stale() for item in card.steps)
        last = result.steps[-1]
        assert (last.row, last.actual) == (1, "Black Box Recorder (R-1007)")


class TestHandWrittenStepsWithRows:
    def test_a_value_that_also_appears_elsewhere_is_not_swapped_there(
        self,
        driver: PlaywrightDriver,
        site_url: str,
        settings: Settings,
        tmp_path: Path,
    ) -> None:
        """The value "stock" is also part of the address and of a selector."""
        card = Card(
            id="written",
            name="Hand-written steps with rows",
            data=[
                {"page": "stock", "words": "Box of Rain"},
                {"page": "index", "words": "Record"},
            ],
            steps=[
                Step(
                    type=StepType.NAVIGATE,
                    text="open the {{page}} page",
                    options={
                        "url": f"{site_url}/{{{{page}}}}.html?stock=yes&from={{{{page}}}}"
                    },
                ),
                Step(
                    type=StepType.ASSERT,
                    text="the page shows {{words}}",
                    options={
                        "check": "text",
                        "locator": {"strategy": "css", "value": "body:not(.stock)"},
                        "expected": "{{words}}",
                    },
                ),
                Step(
                    type=StepType.EXTRACT,
                    text="save what the page lists to {{page}}.json",
                    options={
                        "what": "records",
                        "locator": {"strategy": "css", "value": "body"},
                        "row": "h1",
                        "cells": {"Page": "={{page}}", "Heading": ""},
                        "file": "{{page}}.json",
                    },
                ),
            ],
        )
        run = RunOptions(timeout_ms=2000, artifacts_dir=tmp_path)
        result = CardRunner(driver, Compiler(settings, None), run).run(card)
        assert result.passed, [(item.row, item.message) for item in result.steps]
        opened = card.steps[0].compiled
        assert opened is not None
        assert opened.url == f"{site_url}/{{{{page}}}}.html?stock=yes&from={{{{page}}}}"
        checked = card.steps[1].compiled
        assert isinstance(checked, CompiledAssert)
        assert checked.target is not None
        assert checked.target.primary.value == "body:not(.stock)"
        # The file name loses its braces when it is cleaned, so that step still
        # goes the long way round and gets its placeholder back.
        saved = card.steps[2].compiled
        assert saved is not None and saved.file == "{{page}}.json"
        assert json.loads((tmp_path / "index.json").read_text())[0]["Page"] == "index"
        assert json.loads((tmp_path / "stock.json").read_text())[0]["Page"] == "stock"


class TestAnchoredLocators:
    def test_element_holding_a_row_value_is_found_by_that_value(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        driver.goto(f"{site_url}/listing.html")
        driver.page.click("#new-item")
        driver.page.fill("#product", "box")
        ref = ref_of(driver.snapshot(20000).text, '"Boxer (R-1006)"')
        plain = build_target(driver, ref, settings.locator_order).target
        assert plain is not None
        assert plain.primary.name == "Boxer (R-1006)" and plain.primary.exact
        anchored = build_target(
            driver, ref, settings.locator_order, anchors=("R-1006",)
        ).target
        assert anchored is not None
        assert anchored.primary == Locator(
            strategy=Strategy.ROLE, value="option", name="R-1006", exact=False
        )
        # Nothing based on position or on the rest of the text: for another row
        # that would be a different record.
        assert [item.value for item in anchored.fallbacks] == ['li:has-text("R-1006")']

    def test_lookup_with_no_match_fails_instead_of_picking_another_entry(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = free_card(f"{site_url}/listing.html", ADD)
        card.data = [{"code": "R-1001"}, {"code": "R-9999"}, {"code": "box"}]
        _, result = explore(card, script(*_answers()), driver, settings)
        unknown = [item for item in result.steps if item.row == 1]
        assert (
            unknown[3].status is Status.FAILED
            and "Could not find" in unknown[3].message
        )
        # "box" matches several records: none of them is picked by guesswork.
        vague = [item for item in result.steps if item.row == 2]
        assert vague[3].status is Status.FAILED
        assert _listed(driver) == ["R-1001"]
