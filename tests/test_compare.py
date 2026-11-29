"""Reading a record's form fields, and comparing two systems' exports."""

import json
from pathlib import Path
from typing import Any

import pytest
from conftest import FakeLlm, ref_of
from test_free_cards import explore, free_card, script, step

from sentinel.cli import main
from sentinel.compare import compare_folders, split_name, summary, write_report
from sentinel.compiler.compiler import Compiler
from sentinel.config import Settings
from sentinel.describe import describe_compiled
from sentinel.engine.driver import PlaywrightDriver
from sentinel.engine.executor import execute
from sentinel.engine.extract import read_fields
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.models import CompiledExtract, Locator, Strategy, Target
from sentinel.results import Status

FORM = Locator(strategy=Strategy.CSS, value="#record")

# The way a model-driven Power Apps form marks its fields: a label whose id ends
# in "-<name>-field-label" and a control block tagged "<name>.fieldControl".
_POWER_APPS = """
<div id="form">
  <label id="id-1-3-shop_productid-field-label">Product</label><span>*</span>
  <div data-lp-id="X.Lookup|shop_productid.fieldControl|shop_item">
    <div data-id="shop_productid.fieldControl-LookupResultsDropdown_selected_tag_text">Blue Train</div>
    <button aria-label="Delete Blue Train">x</button></div>
  <label id="id-1-4-shop_default_warehouse-field-label">Default Warehouse</label>
  <div data-lp-id="X.Lookup|shop_default_warehouse.fieldControl|shop_item">
    <input role="combobox" aria-label="Default Warehouse, Lookup" value="" title="---"></div>
  <label id="id-1-6-shop_unitsofmeasurecode-field-label">Units of Measure</label>
  <div data-lp-id="X.OptionSet|shop_unitsofmeasurecode.fieldControl|shop_item">
    <button role="combobox" aria-label="Units of Measure" title="Box">Box</button></div>
  <label id="id-1-7-shop_pickuppointcode-field-label">Pickup Point</label>
  <div data-lp-id="X.OptionSet|shop_pickuppointcode.fieldControl|shop_item">
    <button role="combobox" aria-label="Pickup Point" title="---">---</button></div>
  <label id="id-1-8-shop_sortorder-field-label">Sort Order</label>
  <div data-lp-id="X.Number|shop_sortorder.fieldControl|shop_item">
    <input aria-label="Sort Order" value="12" title="Select to enter data"></div>
  <label id="id-1-11-shop_enabled-field-label">Open for Orders</label>
  <div data-lp-id="X.Toggle|shop_enabled.fieldControl|shop_item">
    <input id="switch-1" role="switch" type="checkbox" checked aria-label="Open for Orders">
    <label for="switch-1">Yes</label></div>
  <label id="id-1-12-shop_free-field-label">Sample Copy</label>
  <div data-lp-id="X.Toggle|shop_free.fieldControl|shop_item"><div>---</div></div>
</div>
"""


def fields_of(table: Any) -> dict[str, str]:
    return {row["p1"]: row["p2"] for row in table.rows}


class TestReadingForms:
    def test_plain_form(self, driver: PlaywrightDriver, site_url: str) -> None:
        driver.goto(f"{site_url}/record.html?code=R-1002")
        assert fields_of(read_fields(driver, FORM)) == {
            "Code": "R-1002",
            "Title": "Blue Train",
            "Genre": "Jazz",
            "Price": "18",
            "Units of Measure": "Box",
            "Weight (kg)": "0.300",
            "In stock": "Yes",
            "Notes": "Reissue",
        }

    def test_power_apps_form_with_lookups_option_sets_and_toggles(
        self, driver: PlaywrightDriver
    ) -> None:
        driver.page.set_content(_POWER_APPS)
        table = read_fields(driver, Locator(strategy=Strategy.CSS, value="#form"))
        assert fields_of(table) == {
            "Product": "Blue Train",
            "Default Warehouse": "",
            "Units of Measure": "Box",
            "Pickup Point": "",
            "Sort Order": "12",
            "Open for Orders": "Yes",
            "Sample Copy": "",
        }


def _fields(**extra: Any) -> CompiledExtract:
    target = Target(primary=FORM, description="Record details")
    return CompiledExtract(target=target, what="fields", **extra)


class TestSavingForms:
    def test_fields_are_saved_as_label_and_value(
        self, driver: PlaywrightDriver, site_url: str, tmp_path: Path
    ) -> None:
        driver.goto(f"{site_url}/record.html?code=R-1001&shop=b")
        compiled = _fields(file="R-1001.record.json")
        outcome = execute(driver, compiled, 2000, save_dirs=(tmp_path,))
        assert outcome.status is Status.PASSED and outcome.actual == "8 fields"
        saved = json.loads(
            (tmp_path / "R-1001.record.json").read_text(encoding="utf-8")
        )
        assert saved[0] == {"Field": "Code", "Value": "R-1001"}
        assert {"Field": "Units of Measure", "Value": "Piece"} in saved
        assert describe_compiled(compiled) == (
            "Save every field of Record details to R-1001.record.json"
        )

    def test_only_the_named_fields_and_a_clear_error_for_a_wrong_name(
        self, driver: PlaywrightDriver, site_url: str, tmp_path: Path
    ) -> None:
        driver.goto(f"{site_url}/record.html?code=R-1003")
        some = _fields(columns=["Units of Measure", "weight"], file="some.csv")
        assert (
            execute(driver, some, 2000, save_dirs=(tmp_path,)).status is Status.PASSED
        )
        assert (tmp_path / "some.csv").read_text(encoding="utf-8") == (
            "Field,Value\nUnits of Measure,Piece\nWeight (kg),\n"
        )
        wrong = execute(
            driver, _fields(columns=["Colour"]), 2000, save_dirs=(tmp_path,)
        )
        assert wrong.status is Status.FAILED
        assert "no field called Colour. Fields here: Code, Title" in wrong.message

    def test_free_card_saves_one_file_per_data_row(
        self,
        driver: PlaywrightDriver,
        site_url: str,
        settings: Settings,
        tmp_path: Path,
    ) -> None:
        card = free_card(
            f"{site_url}/record.html?code={{{{code}}}}",
            "Save every field of the record as {{code}}.record.json",
        )
        card.data = [{"code": "R-1001"}, {"code": "R-1003"}, {"code": "R-9999"}]

        def save(prompt: str) -> dict[str, Any]:
            return step(
                "extract",
                "save every field of the record as R-1001.record.json",
                ref=ref_of(prompt, "#record"),
                what="fields",
                columns=[],
                file="R-1001.record.json",
                next_ref=None,
                description="Record details",
            )

        llm = script(save)
        options = RunOptions(allow_ai=True, timeout_ms=1500, artifacts_dir=tmp_path)
        runner = CardRunner(driver, Compiler(settings, llm), options)
        result = runner.run(card)
        assert len(card.steps) == 2, [(i.type, i.message) for i in result.steps]
        compiled = card.steps[1].compiled
        assert isinstance(compiled, CompiledExtract)
        assert (compiled.what, compiled.file) == ("fields", "{{code}}.record.json")
        assert sorted(path.name for path in tmp_path.glob("*.json")) == [
            "R-1001.record.json",
            "R-1003.record.json",
        ]
        # The record that does not exist fails its row; the others are saved.
        statuses = [item.status for item in result.steps if item.type == "extract"]
        assert statuses == [Status.PASSED, Status.PASSED, Status.FAILED]
        assert result.status is Status.FAILED and len(llm.prompts) == 2
        missing = [item for item in result.steps if item.row == 2][-1]
        assert "it is not shown on the page" in missing.message

    def test_pointing_at_something_with_no_fields_is_rejected(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = free_card(f"{site_url}/stock.html", "Save the fields.")

        def heading(prompt: str) -> dict[str, Any]:
            ref = ref_of(prompt, 'h1 "Stock list"')
            return step(
                "extract", "save the fields", ref=ref, what="fields", columns=[]
            )

        _, result = explore(card, script(heading, heading), driver, settings)
        assert "holds no labelled form fields" in (result.steps[-1].message or "")


def _export(folder: Path, name: str, **fields: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    rows = [{"Field": label, "Value": value} for label, value in fields.items()]
    (folder / name).write_text(json.dumps(rows), encoding="utf-8")


@pytest.fixture
def two_systems(tmp_path: Path) -> tuple[Path, Path]:
    reference, candidate = tmp_path / "reference", tmp_path / "candidate"
    _export(reference, "LP1.country.json", Unit="Box", Warehouse="", Sort="5")
    _export(candidate, "LP1.country.json", Unit="Piece", Warehouse="", Sort="5")
    _export(reference, "LP1.product.json", Name="Record", Weight="")
    _export(candidate, "LP1.product.json", Name="Record", Weight="0.250")
    _export(reference, "LP2.country.json", Unit="Box", Warehouse="W01")
    _export(candidate, "LP2.country.json", Unit="Box", Warehouse="W01", Extra="x")
    _export(reference, "LP3.country.json", Unit="Box")
    (candidate / "notes.md").write_text("ignored", encoding="utf-8")
    return reference, candidate


class TestComparing:
    def test_file_names_give_the_record_and_the_form(self) -> None:
        assert split_name("LP0932.country.json") == ("LP0932", "country")
        assert split_name("R-1001.csv") == ("R-1001", "")

    def test_differences_per_field(self, two_systems: tuple[Path, Path]) -> None:
        result = compare_folders(*two_systems)
        found = [
            (item.record, item.form, item.field, item.source, item.target)
            for item in result.differences
        ]
        assert found == [
            ("LP1", "country", "Unit", "Box", "Piece"),
            ("LP1", "product", "Weight", "", "0.250"),  # empty in the trusted system
        ]
        # "Extra" was read on one side only: unknown on the other, so not compared.
        assert result.one_sided == 1
        assert result.compared == 3 and result.only_in_source == ["LP3.country.json"]
        assert result.by_field == {"Unit": 1, "Weight": 1}
        text = summary(result, "reference", "candidate")
        assert "3 record files compared" in text and "2 differ" in text
        assert "1 fields were read on one side only" in text
        assert "Missing in candidate (1): LP3.country.json" in text

    def test_ignored_fields_and_bad_folders(
        self, two_systems: tuple[Path, Path]
    ) -> None:
        reference, candidate = two_systems
        result = compare_folders(reference, candidate, ignore=("WEIGHT",))
        assert [item.field for item in result.differences] == ["Unit"]
        assert "is not a folder" in compare_folders(reference, candidate / "none").error

    def test_report_has_one_table_per_field(
        self, two_systems: tuple[Path, Path], tmp_path: Path
    ) -> None:
        result = compare_folders(*two_systems)
        written = write_report(result, tmp_path / "out", "reference", "candidate")
        lines = written[0].read_text(encoding="utf-8").splitlines()
        assert lines[0] == "product,form,field,reference,candidate"
        assert lines[1] == "LP1,country,Unit,Box,Piece"
        unit = (tmp_path / "out" / "by-field" / "country-unit.csv").read_text("utf-8")
        assert unit == "product,value,current\nLP1,Box,Piece\n"
        weight = (tmp_path / "out" / "by-field" / "product-weight.csv").read_text(
            "utf-8"
        )
        assert weight == "product,value,current\nLP1,,0.250\n"

    def test_command_line(
        self,
        two_systems: tuple[Path, Path],
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        (tmp_path / "pyproject.toml").write_text(
            "[project]\nname='x'\n", encoding="utf-8"
        )
        exports = tmp_path / ".sentinel" / "exports"
        exports.mkdir(parents=True)
        for folder in two_systems:
            folder.rename(exports / folder.name)
        monkeypatch.chdir(tmp_path)
        assert main(["compare", "reference", "candidate", "--ignore", "Extra"]) == 1
        out = capsys.readouterr().out
        assert "2 field differences" in out and "by-field" in out
        assert (
            exports / "compare-reference-vs-candidate" / "differences.csv"
        ).is_file()
        assert main(["compare", "reference", "missing"]) == 2


def test_fake_llm_is_not_needed_for_reading(driver: PlaywrightDriver) -> None:
    """Reading a form is plain code: nothing here ever asks Claude."""
    silent = FakeLlm(lambda prompt: {})
    driver.page.set_content(
        '<form id="record"><label>Name <input value="A"></label></form>'
    )
    assert fields_of(read_fields(driver, FORM)) == {"Name": "A"}
    assert silent.prompts == []
