"""The extract step: reading tables, grids and lists and saving them to a file."""

import io
import json
from pathlib import Path
from typing import Any

import pytest
from openpyxl import load_workbook
from pydantic import ValidationError

from conftest import FakeLlm, ref_of
from test_free_cards import explore, free_card, script, step

from sentinel.compiler.compiler import Compiler
from sentinel.config import Settings
from sentinel.describe import describe_compiled
from sentinel.engine.driver import PlaywrightDriver
from sentinel.engine.executor import execute
from sentinel.engine.extract import (
    Table,
    leave_out,
    pick_columns,
    read_back,
    read_table,
    record_rules,
    render,
    safe_file_name,
    to_bytes,
)
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.models import (
    Card,
    Check,
    CompiledAction,
    CompiledAssert,
    CompiledExtract,
    Locator,
    Step,
    StepType,
    Strategy,
    Target,
    Verb,
    parse_cell,
)
from sentinel.results import Status

STOCK = Locator(strategy=Strategy.CSS, value="#stock")
GRID = Locator(strategy=Strategy.CSS, value="#grid")

# Built the way AG Grid draws a grid with a pinned column: header and data cells
# carry aria-colindex, each row exists twice (pinned part and scrolling part)
# under the same row-id, and icon cells hold private-use glyphs.
_ARIA_GRID = """
<div id="grid" role="treegrid" aria-rowcount="3">
  <div role="row" aria-rowindex="1">
    <div role="columnheader" aria-colindex="1"></div>
    <div role="columnheader" aria-colindex="2">Product ID (Product)</div>
    <div role="columnheader" aria-colindex="3">Product</div>
    <div role="columnheader" aria-colindex="4">Music Genre (Product)</div>
  </div>
  <div class="pinned">
    <div role="row" row-id="a" aria-rowindex="2"><div role="gridcell" aria-colindex="1"></div>
      <div role="gridcell" aria-colindex="2">F001</div></div>
    <div role="row" row-id="b" aria-rowindex="3"><div role="gridcell" aria-colindex="1"></div>
      <div role="gridcell" aria-colindex="2">F002</div></div>
  </div>
  <div class="center">
    <div role="row" row-id="a" aria-rowindex="2"><div role="gridcell" aria-colindex="3">Blue  Train</div>
      <div role="gridcell" aria-colindex="4">Jazz</div></div>
    <div role="row" row-id="b" aria-rowindex="3"><div role="gridcell" aria-colindex="3">Abbey Road</div>
      <div role="gridcell" aria-colindex="4">Jazz/Blues</div></div>
  </div>
</div>
"""

# Draws only ten of its sixty rows at a time, like a virtualised grid.
_VIRTUAL = """
<div id="grid" role="grid" aria-rowcount="61" style="height:200px; overflow-y:auto">
  <div role="row"><div role="columnheader">No</div><div role="columnheader">Name</div></div>
  <div id="space" style="height:1200px; position:relative"></div>
</div>
<script>
  const grid = document.getElementById('grid'), space = document.getElementById('space');
  function draw() {
    const first = Math.min(50, Math.floor(grid.scrollTop / 20));
    space.innerHTML = '';
    for (let i = first; i < first + 10; i += 1) {
      const row = document.createElement('div');
      row.setAttribute('role', 'row'); row.setAttribute('aria-rowindex', String(i + 2));
      row.style.cssText = 'position:absolute; height:20px; top:' + i * 20 + 'px';
      row.innerHTML = '<span role="gridcell">' + (i + 1) + '</span> <span role="gridcell">Item ' + (i + 1) + '</span>';
      space.appendChild(row);
    }
  }
  grid.addEventListener('scroll', draw); draw();
</script>
"""

_PAGED = """
<table id="grid"><thead><tr><th>No</th><th>Name</th></tr></thead><tbody></tbody></table>
<button id="next">Next page</button>
<script>
  const body = document.querySelector('tbody'), next = document.getElementById('next');
  let page = 0;
  function draw() {
    body.innerHTML = '';
    for (let i = 1; i <= 5; i += 1) {
      const n = page * 5 + i;
      body.insertAdjacentHTML('beforeend', '<tr><td>' + n + '</td><td>Item ' + n + '</td></tr>');
    }
    if (page === LAST) next.setAttribute(DISABLED, 'true');
  }
  next.addEventListener('click', () => { if (page < 2) { page += 1; draw(); } });
  draw();
</script>
"""


def paged(last: int, disabled: str) -> str:
    return _PAGED.replace("LAST", str(last)).replace("DISABLED", f"'{disabled}'")


class TestReading:
    def test_plain_table(self, driver: PlaywrightDriver, site_url: str) -> None:
        driver.goto(f"{site_url}/stock.html")
        table = read_table(driver, STOCK)
        assert list(table.headers.values()) == [
            "Code",
            "Title (Record)",
            "Genre",
            "Price",
            "In stock",
        ]
        assert len(table.rows) == 8 and not table.problem
        first = [table.rows[0][key] for key in table.headers]
        assert first == ["R-1001", "Box of Rain", "Rock", "12.50", "Yes"]

    def test_aria_grid_with_pinned_columns_and_icon_cells(
        self, driver: PlaywrightDriver
    ) -> None:
        driver.page.set_content(_ARIA_GRID)
        table = read_table(driver, GRID)
        assert table.reported == 3 and len(table.rows) == 2  # header row is not data
        keys, problem = pick_columns(table, ["Product ID", "Product", "Music Genre"])
        assert not problem
        assert [[row[key] for key in keys] for row in table.rows] == [
            ["F001", "Blue Train", "Jazz"],
            ["F002", "Abbey Road", "Jazz/Blues"],
        ]
        assert all("" not in value for row in table.rows for value in row.values())

    def test_rows_that_only_appear_on_scrolling_are_all_read(
        self, driver: PlaywrightDriver
    ) -> None:
        driver.page.set_content(_VIRTUAL)
        table = read_table(driver, GRID)
        names = [row["p2"] for row in table.rows]
        assert names == [f"Item {number}" for number in range(1, 61)]

    def test_next_page_is_followed_until_it_is_disabled(
        self, driver: PlaywrightDriver
    ) -> None:
        driver.page.set_content(paged(last=2, disabled="aria-disabled"))
        button = Locator(strategy=Strategy.CSS, value="#next")
        table = read_table(driver, GRID, button, 2000)
        assert [row["p1"] for row in table.rows] == [str(n) for n in range(1, 16)]
        assert table.pages == 3

    def test_next_page_that_does_nothing_ends_the_reading(
        self, driver: PlaywrightDriver
    ) -> None:
        # The button never turns disabled: reading stops when a click adds no rows.
        driver.page.set_content(paged(last=99, disabled="data-unused"))
        button = Locator(strategy=Strategy.CSS, value="#next")
        table = read_table(driver, GRID, button, 2000)
        assert len(table.rows) == 15 and table.pages == 3

    def test_list_items_become_single_column_rows(
        self, driver: PlaywrightDriver
    ) -> None:
        driver.page.set_content(
            '<ul id="grid"><li>One</li><li>Two <b>bold</b></li></ul>'
        )
        table = read_table(driver, GRID)
        assert table.rows == [{"p1": "One"}, {"p1": "Two bold"}]
        assert pick_columns(table, []) == (["p1"], "")


class TestColumnsAndFiles:
    TABLE = Table(
        headers={
            "1": "",
            "2": "Product ID (Product)",
            "3": "Product",
            "4": "Created On",
        },
        rows=[
            {"1": "", "2": "F1", "3": "Gel, large", "4": "4/8/2025"},
            {"1": "", "2": "F2", "3": 'The "Box"', "4": "4/9/2025"},
        ],
    )

    def test_names_match_exactly_then_by_prefix(self) -> None:
        assert pick_columns(self.TABLE, ["product", "Product ID"]) == (["3", "2"], "")
        assert pick_columns(self.TABLE, ["Created"]) == (["4"], "")
        keys, problem = pick_columns(self.TABLE, ["Product", "Price"])
        assert not keys and problem == (
            "no column called Price. Columns here: Product ID (Product), Product, Created On"
        )

    def test_no_names_means_every_column_that_holds_something(self) -> None:
        assert pick_columns(self.TABLE, []) == (["2", "3", "4"], "")

    def test_formats(self) -> None:
        keys, names = ["2", "3"], ["Product ID", "Product"]
        assert render(self.TABLE, keys, names, ".txt") == (
            'Product ID, Product\nF1, Gel, large\nF2, The "Box"\n'
        )
        assert render(self.TABLE, keys, names, ".csv") == (
            'Product ID,Product\nF1,"Gel, large"\nF2,"The ""Box"""\n'
        )
        assert (
            render(self.TABLE, keys, names, ".tsv").splitlines()[1] == "F1\tGel, large"
        )
        assert json.loads(render(self.TABLE, keys, [], ".json")) == [
            {"Product ID (Product)": "F1", "Product": "Gel, large"},
            {"Product ID (Product)": "F2", "Product": 'The "Box"'},
        ]

    def test_file_names_are_made_safe(self) -> None:
        assert safe_file_name("products.csv") == "products.csv"
        assert safe_file_name("../../etc/passwd") == "passwd.txt"
        assert safe_file_name("my list (final).TXT") == "my-list-final.TXT"
        assert safe_file_name("notes.exe") == "notes.exe.txt"
        assert (
            safe_file_name(None) == "extract.txt"
            and safe_file_name("") == "extract.txt"
        )


def _extract(**fields: Any) -> CompiledExtract:
    return CompiledExtract(
        target=Target(primary=STOCK, description="Stock list"), **fields
    )


class TestExecuting:
    def test_file_is_written_to_every_folder(
        self, driver: PlaywrightDriver, site_url: str, tmp_path: Path
    ) -> None:
        driver.goto(f"{site_url}/stock.html")
        compiled = _extract(columns=["Code", "Title", "Price"], file="stock.txt")
        folders = (tmp_path / "run", tmp_path / "exports" / "card")
        outcome = execute(driver, compiled, 2000, save_dirs=folders)
        assert outcome.status is Status.PASSED, outcome.message
        assert outcome.file == "stock.txt" and outcome.actual == "8 rows"
        assert outcome.message == f"Saved 8 rows to {folders[1] / 'stock.txt'}"
        lines = (folders[0] / "stock.txt").read_text(encoding="utf-8").splitlines()
        assert lines[0] == "Code, Title, Price" and len(lines) == 9
        assert lines[5] == "R-1005, The Box, Volume 2, 30.00"
        assert (folders[1] / "stock.txt").read_text(
            encoding="utf-8"
        ).splitlines() == lines
        assert describe_compiled(compiled) == (
            "Save Code, Title, Price of Stock list to stock.txt"
        )

    def test_missing_column_fails_and_names_the_ones_there(
        self, driver: PlaywrightDriver, site_url: str, tmp_path: Path
    ) -> None:
        driver.goto(f"{site_url}/stock.html")
        outcome = execute(
            driver, _extract(columns=["Weight"]), 2000, save_dirs=(tmp_path,)
        )
        assert outcome.status is Status.FAILED and not list(tmp_path.iterdir())
        assert (
            "no column called Weight. Columns here: Code, Title (Record)"
            in outcome.message
        )

    def test_empty_table_fails_unless_allowed(
        self, driver: PlaywrightDriver, tmp_path: Path
    ) -> None:
        driver.page.set_content(
            '<table id="stock"><thead><tr><th>Code</th></tr></thead><tbody></tbody></table>'
        )
        empty = execute(driver, _extract(), 1000, save_dirs=(tmp_path,))
        assert empty.status is Status.FAILED and "it has no rows" in empty.message
        allowed = execute(
            driver, _extract(allow_empty=True), 1000, save_dirs=(tmp_path,)
        )
        assert allowed.status is Status.PASSED and allowed.actual == "0 rows"

    def test_table_that_is_gone_is_reported_as_missing(
        self, driver: PlaywrightDriver, site_url: str, tmp_path: Path
    ) -> None:
        driver.goto(site_url)
        outcome = execute(driver, _extract(), 600, save_dirs=(tmp_path,))
        assert outcome.status is Status.FAILED and outcome.target_missing


def _answer(prompt: str, columns: list[str]) -> dict[str, Any]:
    return {
        "error": None,
        "ref": ref_of(prompt, "#stock"),
        "columns": columns,
        "file": "stock.csv",
        "next_ref": None,
        "description": "Stock list",
    }


class TestCompiling:
    def test_step_card_compiles_once_and_replays_without_claude(
        self,
        driver: PlaywrightDriver,
        site_url: str,
        settings: Settings,
        tmp_path: Path,
    ) -> None:
        card = Card(
            id="stock",
            name="Stock export",
            start_url=f"{site_url}/stock.html",
            steps=[
                Step(type=StepType.NAVIGATE, text="open the stock list"),
                Step(type=StepType.EXTRACT, text="save code and weight to stock.csv"),
            ],
        )
        answers = [["Code", "Weight"], ["Code", "Title", "Genre"]]
        llm = FakeLlm(lambda prompt: _answer(prompt, answers.pop(0)))
        options = RunOptions(
            allow_ai=True,
            timeout_ms=2000,
            artifacts_dir=tmp_path / "run",
            exports_dir=tmp_path / "exports",
        )
        result = CardRunner(driver, Compiler(settings, llm), options).run(card)
        assert result.passed, [item.message for item in result.steps]
        # The first answer asked for a column that is not there and was sent back.
        assert len(llm.prompts) == 2 and "no column called Weight" in llm.prompts[1]
        compiled = card.steps[1].compiled
        assert isinstance(compiled, CompiledExtract)
        assert (compiled.columns, compiled.file) == (
            ["Code", "Title", "Genre"],
            "stock.csv",
        )
        assert result.steps[1].artifact == "stock.csv"
        saved = (tmp_path / "exports" / "stock" / "stock.csv").read_text(
            encoding="utf-8"
        )
        assert saved.splitlines()[:2] == ["Code,Title,Genre", "R-1001,Box of Rain,Rock"]
        assert (tmp_path / "run" / "stock.csv").read_text(encoding="utf-8") == saved

        silent = FakeLlm(lambda prompt: {})
        again = CardRunner(driver, Compiler(settings, silent), options).run(card)
        assert again.passed and silent.prompts == []

    def test_hand_written_extract_needs_no_claude(
        self,
        driver: PlaywrightDriver,
        site_url: str,
        settings: Settings,
        tmp_path: Path,
    ) -> None:
        options = {
            "locator": {"strategy": "css", "value": "#stock"},
            "columns": ["Title", "Price"],
            "file": "prices.json",
        }
        card = Card(
            id="manual",
            name="Manual export",
            start_url=f"{site_url}/stock.html",
            steps=[
                Step(type=StepType.NAVIGATE, text="open the stock list"),
                Step(type=StepType.EXTRACT, text="save prices", options=options),
            ],
        )
        run = RunOptions(timeout_ms=2000, artifacts_dir=tmp_path)
        result = CardRunner(driver, Compiler(settings, None), run).run(card)
        assert result.passed, [item.message for item in result.steps]
        data = json.loads((tmp_path / "prices.json").read_text(encoding="utf-8"))
        assert data[0] == {"Title": "Box of Rain", "Price": "12.50"} and len(data) == 8

    def test_free_card_can_extract(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = free_card(f"{site_url}/stock.html", "Save every title to titles.txt.")

        def extract(prompt: str) -> dict[str, Any]:
            return step(
                "extract",
                "save every title to titles.txt",
                ref=ref_of(prompt, "#stock"),
                columns=["Title"],
                file="titles.txt",
                next_ref=None,
                description="Stock list",
            )

        _, result = explore(card, script(extract), driver, settings)
        assert result.passed, [item.message for item in result.steps]
        assert [item.type for item in card.steps] == [
            StepType.NAVIGATE,
            StepType.EXTRACT,
        ]
        assert result.steps[1].actual == "8 rows"

    def test_pointing_at_something_that_is_not_a_table_is_rejected(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = free_card(f"{site_url}/stock.html", "Save the heading.")

        def heading(prompt: str) -> dict[str, Any]:
            return step(
                "extract",
                "save the heading",
                ref=ref_of(prompt, 'h1 "Stock list"'),
                columns=[],
            )

        _, result = explore(card, script(heading, heading), driver, settings)
        assert not result.passed
        assert "holds no table rows or list items" in (result.steps[-1].message or "")


RESULTS = Locator(strategy=Strategy.CSS, value="#results")
_RESULTS = """
<main id="results">
  <article class="hit" data-id="a1">
    <a class="title" href="/flat/1">Flat  one</a>
    <p class="price">£1,450 pcm</p>
    <span data-kind="beds">2 beds</span>
  </article>
  <article class="advert">Buy a sofa for £99</article>
  <article class="hit" data-id="a2">
    <a class="title" href="https://other.example/flat/2">Flat two</a>
    <p class="cost">from £1,600.50 each month</p>
  </article>
</main>
"""
# A list that holds 5 results and adds 5 more, a moment later, each time the
# page is scrolled near its end, up to 23.
_ENDLESS = """
<main id="results"></main>
<script>
  const list = document.getElementById('results');
  let made = 0, busy = false;
  function add() {
    for (let i = 0; i < 5 && made < 23; i += 1) {
      made += 1;
      const hit = document.createElement('article');
      hit.className = 'hit';
      hit.style.height = '300px';
      hit.innerHTML = '<a href="/flat/' + made + '">Flat ' + made + '</a>';
      list.append(hit);
    }
    busy = false;
  }
  add();
  window.addEventListener('scroll', () => {
    const left = document.documentElement.scrollHeight - window.scrollY - window.innerHeight;
    if (left < 400 && !busy && made < 23) { busy = true; setTimeout(add, 300); }
  });
</script>
"""
_CELLS = {
    "Site": "=Demo lets",
    "Id": "@data-id",
    "Title": "a.title",
    "Link": "a.title@href",
    "Rent": ".price || .cost | number",
    "Beds": "[data-kind=beds] | number",
    "Agent": ".agent",
}


def _records(**fields: Any) -> CompiledExtract:
    target = Target(primary=RESULTS, description="Search results")
    options = {"row": "article.hit", "cells": _CELLS, **fields}
    return CompiledExtract(target=target, what="records", **options)


class TestRecords:
    def test_each_block_becomes_a_row_with_named_columns(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(site_url)
        driver.page.set_content(_RESULTS)
        table = read_table(driver, RESULTS, records=record_rules("article.hit", _CELLS))
        assert table.rows == [
            {
                "Site": "Demo lets",
                "Id": "a1",
                "Title": "Flat one",
                "Link": f"{site_url}/flat/1",
                "Rent": "1450",
                "Beds": "2",
                "Agent": "",
            },
            {
                "Site": "Demo lets",
                "Id": "a2",
                "Title": "Flat two",
                "Link": "https://other.example/flat/2",
                "Rent": "1600.50",
                "Beds": "",
                "Agent": "",
            },
        ]

    @pytest.mark.parametrize(
        "style", ["", "<style>html{scroll-behavior:smooth}</style>"]
    )
    def test_a_list_that_loads_more_on_scrolling_is_read_to_the_end(
        self, driver: PlaywrightDriver, site_url: str, style: str
    ) -> None:
        driver.goto(site_url)
        driver.page.set_content(style + _ENDLESS)
        rules = record_rules("article.hit", {"Title": "a", "Link": "a@href"})
        table = read_table(driver, RESULTS, records=rules)
        assert [row["Title"] for row in table.rows] == [
            f"Flat {number}" for number in range(1, 24)
        ]

    def test_step_saves_a_spreadsheet(
        self, driver: PlaywrightDriver, site_url: str, tmp_path: Path
    ) -> None:
        driver.goto(site_url)
        driver.page.set_content(_RESULTS)
        compiled = _records(file="flats.xlsx")
        outcome = execute(driver, compiled, 2000, save_dirs=(tmp_path,))
        assert outcome.status is Status.PASSED, outcome.message
        assert outcome.file == "flats.xlsx" and outcome.actual == "2 rows"
        sheet = load_workbook(tmp_path / "flats.xlsx").active
        assert sheet.title == "flats" and sheet.freeze_panes == "A2"
        assert [cell.value for cell in sheet[1]] == list(_CELLS)
        assert sheet["A1"].font.bold
        assert [cell.value for cell in sheet[2]] == [
            "Demo lets",
            "a1",
            "Flat one",
            f"{site_url}/flat/1",
            1450,
            2,
            None,
        ]
        assert sheet["E3"].value == 1600.5
        assert sheet["D2"].hyperlink.target == f"{site_url}/flat/1"
        assert describe_compiled(compiled) == (
            "Save Site, Id, Title, Link, Rent, Beds, Agent of Search results "
            "to flats.xlsx"
        )

    def test_a_bad_selector_is_reported(
        self, driver: PlaywrightDriver, tmp_path: Path
    ) -> None:
        driver.page.set_content(_RESULTS)
        outcome = execute(
            driver, _records(row="article[["), 1000, save_dirs=(tmp_path,)
        )
        assert outcome.status is Status.FAILED
        assert "the records could not be read" in outcome.message
        assert "article[[" in outcome.message

    def test_no_matching_block_means_no_rows(
        self, driver: PlaywrightDriver, tmp_path: Path
    ) -> None:
        driver.page.set_content(_RESULTS)
        outcome = execute(driver, _records(row="li.hit"), 1000, save_dirs=(tmp_path,))
        assert outcome.status is Status.FAILED and "it has no rows" in outcome.message

    def test_hand_written_step_needs_no_claude(
        self,
        driver: PlaywrightDriver,
        site_url: str,
        settings: Settings,
        tmp_path: Path,
    ) -> None:
        options = {
            "locator": {"strategy": "css", "value": "#stock"},
            "what": "records",
            "row": "tbody tr",
            "cells": {"Code": "td", "Price": "td:nth-child(4) | number"},
            "file": "codes.json",
        }
        card = Card(
            id="records",
            name="Records export",
            start_url=f"{site_url}/stock.html",
            steps=[
                Step(type=StepType.NAVIGATE, text="open the stock list"),
                Step(type=StepType.EXTRACT, text="save the codes", options=options),
            ],
        )
        run = RunOptions(timeout_ms=2000, artifacts_dir=tmp_path)
        result = CardRunner(driver, Compiler(settings, None), run).run(card)
        assert result.passed, [item.message for item in result.steps]
        data = json.loads((tmp_path / "codes.json").read_text(encoding="utf-8"))
        assert len(data) == 8 and set(data[0]) == {"Code", "Price"}
        assert data[0]["Price"] == "12.50"


_POPUP = """
<main id="results"><article class="hit"><a href="/flat/1">Flat 1</a></article></main>
<button id="next">Next</button>
<dialog id="offer"><p>Save this search?</p></dialog>
<script>
  let page = 1;
  document.getElementById('next').addEventListener('click', (event) => {
    page += 1;
    document.getElementById('results').innerHTML =
      '<article class="hit"><a href="/flat/' + page + '">Flat ' + page + '</a></article>';
    if (page === 2) document.getElementById('offer').showModal();
    if (page === 3) event.target.disabled = true;
  });
</script>
"""


class TestPopUps:
    def test_a_pop_up_over_the_next_button_is_closed(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(site_url)
        driver.page.set_content(_POPUP)
        rules = record_rules("article.hit", {"Title": "a"})
        button = Locator(strategy=Strategy.CSS, value="#next")
        table = read_table(driver, RESULTS, button, 3000, rules)
        assert [row["Title"] for row in table.rows] == ["Flat 1", "Flat 2", "Flat 3"]
        assert table.pages == 3


class TestCellRules:
    def test_parts_of_a_rule(self) -> None:
        assert parse_cell("a.title@href") == {
            "places": [{"css": "a.title", "attr": "href", "text": None}],
            "number": False,
        }
        assert parse_cell(" .price || .cost | number ")["number"] is True
        assert [place["css"] for place in parse_cell(".price || .cost")["places"]] == [
            ".price",
            ".cost",
        ]
        assert parse_cell("")["places"] == [{"css": "", "attr": "", "text": None}]
        assert parse_cell("@data-id")["places"][0] == {
            "css": "",
            "attr": "data-id",
            "text": None,
        }
        assert parse_cell("=Zoopla")["places"][0]["text"] == "Zoopla"
        # An @ inside a selector is part of the selector.
        assert parse_cell('a[href*="@x"]')["places"][0] == {
            "css": 'a[href*="@x"]',
            "attr": "",
            "text": None,
        }

    def test_records_need_a_row_and_cells(self) -> None:
        target = Target(primary=RESULTS)
        with pytest.raises(ValidationError, match="needs 'row'"):
            CompiledExtract(target=target, what="records")
        with pytest.raises(ValidationError, match="cell 'Price'"):
            CompiledExtract(
                target=target, what="records", row="li", cells={"Price": ".a || "}
            )


class TestSpreadsheet:
    def test_numbers_links_and_text_that_must_stay_text(self) -> None:
        table = Table(
            headers={"1": "Code", "2": "Note", "3": "Link"},
            rows=[
                {"1": "0353", "2": "=SUM(A1:A9)", "3": "https://example.com/a"},
                {"1": "12", "2": "-4.5", "3": "see https://example.com"},
            ],
        )
        book = load_workbook(
            io.BytesIO(to_bytes(table, ["1", "2", "3"], [], "My list.xlsx"))
        )
        sheet = book.active
        assert sheet.title == "My list"
        assert [cell.value for cell in sheet[2]] == [
            "0353",
            "=SUM(A1:A9)",
            "https://example.com/a",
        ]
        assert sheet["B2"].data_type == "s"
        assert [cell.value for cell in sheet[3]] == [
            12,
            -4.5,
            "see https://example.com",
        ]
        assert sheet["C2"].hyperlink is not None and sheet["C3"].hyperlink is None
        assert sheet.auto_filter.ref == "A1:C3"

    def test_text_formats_are_unchanged(self) -> None:
        table = Table(headers={"1": "Code"}, rows=[{"1": "é1"}])
        assert to_bytes(table, ["1"], [], "x.csv") == "Code\né1\n".encode("utf-8")
        assert safe_file_name("flats.xlsx") == "flats.xlsx"


_TWICE = """
<main id="results">
  <article class="hit" data-id="a1"><a href="/flat/1?featured=1">Flat one</a>
    <p class="price">£1,450 pcm</p><p class="note">Bright studio</p></article>
  <article class="hit" data-id="a1"><a href="/flat/1">Flat one</a>
    <p class="price">£1,450 pcm</p><p class="note">Bright studio</p></article>
  <article class="hit" data-id="a2"><a href="/flat/2">Flat two</a>
    <p class="price">£1,700 pcm</p><p class="note">Two beds</p></article>
  <article class="hit" data-id="a3"><a href="/flat/3">Flat three</a>
    <p class="price">£900 pcm</p><p class="note">Room available in a 3 bed flat</p></article>
  <article class="hit" data-id="a4"><a href="/flat/4">Flat four</a>
    <p class="price">Ask the agent</p><p class="note">One bed</p></article>
</main>
"""
_RULE_CELLS = {
    "Id": "@data-id",
    "Title": "a",
    "Link": "a@href",
    "Rent": ".price | number",
    "Note": ".note",
}


def _ruled(**fields: Any) -> CompiledExtract:
    target = Target(primary=RESULTS, description="Search results")
    options = {"row": "article.hit", "cells": _RULE_CELLS, "key": "Id", **fields}
    return CompiledExtract(target=target, what="records", **options)


class TestRecordRules:
    def test_a_record_that_comes_up_twice_is_saved_once(
        self, driver: PlaywrightDriver, site_url: str, tmp_path: Path
    ) -> None:
        driver.goto(site_url)
        driver.page.set_content(_TWICE)
        outcome = execute(driver, _ruled(file="all.json"), 2000, save_dirs=(tmp_path,))
        assert outcome.status is Status.PASSED and outcome.actual == "4 rows"
        saved = json.loads((tmp_path / "all.json").read_text(encoding="utf-8"))
        assert [row["Id"] for row in saved] == ["a1", "a2", "a3", "a4"]
        assert saved[0]["Link"].endswith("/flat/1?featured=1")  # the first one stays

    def test_rules_leave_records_out(
        self, driver: PlaywrightDriver, site_url: str, tmp_path: Path
    ) -> None:
        driver.goto(site_url)
        driver.page.set_content(_TWICE)
        compiled = _ruled(
            file="kept.json",
            at_most={"Rent": 1600},
            drop_if={"Note": r"\broom (available|to rent)\b"},
        )
        outcome = execute(driver, compiled, 2000, save_dirs=(tmp_path,))
        assert outcome.actual == "2 rows"
        assert outcome.message.endswith("Left out by the rules: 2")
        saved = json.loads((tmp_path / "kept.json").read_text(encoding="utf-8"))
        # A rent that is not a number passes the limit.
        assert [row["Id"] for row in saved] == ["a1", "a4"]

    def test_leave_out_counts_what_it_removed(self) -> None:
        table = Table(rows=[{"Rent": "1601"}, {"Rent": "1600"}, {"Rent": ""}])
        assert leave_out(table, {}, {"Rent": 1600}) == 1
        assert [row["Rent"] for row in table.rows] == ["1600", ""]

    @pytest.mark.parametrize("name", ["flats.xlsx", "flats.csv", "flats.json"])
    def test_append_adds_to_what_the_run_saved_before(
        self, driver: PlaywrightDriver, site_url: str, tmp_path: Path, name: str
    ) -> None:
        run, latest = tmp_path / "run", tmp_path / "latest"
        driver.goto(site_url)
        driver.page.set_content(_TWICE)
        first = execute(
            driver, _ruled(file=name, append=True), 2000, save_dirs=(run, latest)
        )
        assert first.actual == "4 rows" and "new in this step" not in first.message
        driver.page.set_content(
            _TWICE.replace('data-id="a2"', 'data-id="b7"').replace("Flat two", "Flat b")
        )
        second = execute(
            driver, _ruled(file=name, append=True), 2000, save_dirs=(run, latest)
        )
        assert second.actual == "5 rows"
        assert (
            "5 rows" in second.message
            and "1 of them new in this step" in second.message
        )
        for folder in (run, latest):
            rows = read_back(folder / name)
            assert [row["Id"] for row in rows] == ["a1", "a2", "a3", "a4", "b7"]
            assert rows[0]["Rent"] == "1450" and rows[3]["Rent"] == ""
        # Without append the file only holds the last search.
        execute(driver, _ruled(file=name), 2000, save_dirs=(run, latest))
        assert len(read_back(run / name)) == 4

    def test_rules_are_checked_when_the_step_is_built(self) -> None:
        with pytest.raises(ValidationError, match="no cell called Price"):
            _ruled(at_most={"Price": 1})
        with pytest.raises(ValidationError, match="drop_if 'Note'"):
            _ruled(drop_if={"Note": "("})
        with pytest.raises(ValidationError, match="append needs a file ending"):
            _ruled(append=True, file="flats.txt")
        with pytest.raises(ValidationError, match="need 'what: records'"):
            CompiledExtract(target=Target(primary=RESULTS), append=True, file="a.csv")

    def test_a_file_that_is_not_there_reads_back_as_nothing(
        self, tmp_path: Path
    ) -> None:
        assert read_back(tmp_path / "none.xlsx") == []
        (tmp_path / "bad.json").write_text("{not json")
        assert read_back(tmp_path / "bad.json") == []


class TestSkipChecks:
    ROW = Target(
        primary=Locator(strategy=Strategy.CSS, value="#found"),
        description="A row for the product",
    )

    def test_a_skip_check_that_holds_skips_what_follows(
        self, driver: PlaywrightDriver
    ) -> None:
        driver.page.set_content('<p id="found">A0000123</p>')
        step = CompiledAssert(check=Check.VISIBLE, target=self.ROW, skip_rest=True)
        outcome = execute(driver, step, 600)
        assert outcome.status is Status.SKIPPED and outcome.skip_rest
        assert outcome.message.startswith("Already done")

    def test_a_skip_check_that_does_not_hold_lets_the_run_go_on(
        self, driver: PlaywrightDriver
    ) -> None:
        driver.page.set_content("<p>Rows: 0</p>")
        step = CompiledAssert(check=Check.VISIBLE, target=self.ROW, skip_rest=True)
        outcome = execute(driver, step, 600)
        assert outcome.status is Status.PASSED and not outcome.skip_rest
        assert not outcome.target_missing  # nothing to repair: it may be absent
        assert outcome.message.startswith("Not done yet")
        plain = CompiledAssert(check=Check.VISIBLE, target=self.ROW)
        assert execute(driver, plain, 600).status is Status.FAILED

    def test_a_skip_check_can_compare_a_value(self, driver: PlaywrightDriver) -> None:
        driver.page.set_content('<p id="found">Rows: 1</p>')
        step = CompiledAssert(
            check=Check.TEXT, target=self.ROW, expected="Rows: 0", skip_rest=True
        )
        assert execute(driver, step, 600).status is Status.PASSED
        step.expected = "Rows: 1"
        assert execute(driver, step, 600).status is Status.SKIPPED


class TestOptionalSteps:
    BANNER = Target(
        primary=Locator(strategy=Strategy.CSS, value="#reject"),
        description="Cookie banner button",
    )

    def test_an_optional_step_is_left_out_when_its_element_is_missing(
        self, driver: PlaywrightDriver
    ) -> None:
        driver.page.set_content("<p>No banner here</p>")
        step = CompiledAction(verb=Verb.CLICK, target=self.BANNER, optional=True)
        outcome = execute(driver, step, 600)
        assert outcome.status is Status.PASSED
        assert outcome.message == "Left out: Cookie banner button is not on the page"
        required = CompiledAction(verb=Verb.CLICK, target=self.BANNER)
        assert execute(driver, required, 600).status is Status.FAILED

    def test_an_optional_step_runs_when_its_element_is_there(
        self, driver: PlaywrightDriver
    ) -> None:
        driver.page.set_content(
            '<button id="reject" onclick="this.remove()">Reject all</button>'
        )
        step = CompiledAction(verb=Verb.CLICK, target=self.BANNER, optional=True)
        outcome = execute(driver, step, 2000)
        assert outcome.status is Status.PASSED and not outcome.message
        assert driver.page.locator("#reject").count() == 0
