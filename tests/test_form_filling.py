"""Filling in forms from data rows: dropdowns, switches, blank and empty cells."""

import json
from typing import Any

from sentinel.compiler.compiler import Compiler
from sentinel.config import Settings
from sentinel.data_rows import EMPTY, blank, for_compiling, templatize, values_of
from sentinel.describe import describe_compiled
from sentinel.engine.driver import PlaywrightDriver, says_no
from sentinel.engine.executor import execute
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.models import (
    Card,
    CompiledAction,
    Locator,
    Step,
    StepType,
    Strategy,
    Target,
    Verb,
)
from sentinel.results import Status

# A form built the way many web apps build theirs: the dropdown is a button
# that opens a list, the switch is a checkbox with a role, and Save records
# what the form holds at that moment.
FORM = """
<label>Name <input id="name" aria-label="Name" value="Old name"></label>
<label>Pieces per Box <input aria-label="Pieces per Box" value="9"></label>
<label>Note <textarea aria-label="Note">old note</textarea></label>
<button role="combobox" aria-label="Unit" aria-expanded="false" id="unit">Piece</button>
<div id="list" role="listbox" hidden>
  <div role="option">--Select--</div><div role="option">Piece</div>
  <div role="option">Box</div><div role="option">Boxes of ten</div>
</div>
<input type="checkbox" role="switch" aria-label="Serial Number Required" checked>
<button id="save">Save</button>
<script>
  const unit = document.getElementById('unit'), list = document.getElementById('list');
  window.saved = [];
  unit.addEventListener('click', () => {
    list.hidden = !list.hidden;
    unit.setAttribute('aria-expanded', String(!list.hidden));
  });
  unit.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') { list.hidden = true; unit.setAttribute('aria-expanded', 'false'); }
  });
  list.querySelectorAll('[role=option]').forEach((option) => option.addEventListener('click', () => {
    unit.textContent = option.textContent; list.hidden = true;
    unit.setAttribute('aria-expanded', 'false');
  }));
  document.getElementById('save').addEventListener('click', () => window.saved.push([
    document.getElementById('name').value,
    document.querySelector('[aria-label="Pieces per Box"]').value,
    document.querySelector('textarea').value, unit.textContent,
    document.querySelector('[role=switch]').checked,
  ]));
</script>
"""


SLOW_SWITCH = """
<input type="checkbox" role="switch" aria-label="Open for Orders" checked>
<script>
  const box = document.querySelector('[role=switch]');
  let state = true;
  box.addEventListener('click', (event) => {
    event.preventDefault();
    if (window.stuck) return;
    state = !state;
    setTimeout(() => { box.checked = state; }, 400);
  });
</script>
"""


def by_role(role: str, name: str) -> dict[str, str]:
    return {"strategy": "role", "value": role, "name": name}


def target(role: str, name: str) -> Target:
    return Target(primary=Locator(strategy=Strategy.ROLE, value=role, name=name))


class TestControls:
    def test_dropdown_that_opens_a_list_is_set_in_one_step(
        self, driver: PlaywrightDriver
    ) -> None:
        driver.page.set_content(FORM)
        unit = target("combobox", "Unit")
        choose = CompiledAction(verb=Verb.SELECT, target=unit, value="Box")
        assert execute(driver, choose, 1500).status is Status.PASSED
        assert driver.page.inner_text("#unit") == "Box"  # not "Boxes of ten"
        assert not driver.page.is_visible("#list")
        # An option that is not offered fails, and the list is closed again.
        wrong = CompiledAction(verb=Verb.SELECT, target=unit, value="Pallet")
        assert execute(driver, wrong, 800).status is not Status.PASSED
        assert driver.page.inner_text("#unit") == "Box"
        assert not driver.page.is_visible("#list")

    def test_switch_is_set_to_the_value_whatever_it_was(
        self, driver: PlaywrightDriver
    ) -> None:
        driver.page.set_content(FORM)
        switch = target("switch", "Serial Number Required")
        box = driver.page.locator("[role=switch]")
        for value, expected in (
            ("No", False),
            ("No", False),
            ("Yes", True),
            ("Yes", True),
        ):
            step = CompiledAction(verb=Verb.CHECK, target=switch, value=value)
            assert execute(driver, step, 1500).status is Status.PASSED
            assert box.is_checked() is expected
        assert says_no(" no ") and says_no("False") and not says_no("Yes")
        assert not says_no(None)  # a plain "check" still ticks
        assert "Yes ticks it" in describe_compiled(step)

    def test_switch_that_changes_a_moment_after_the_click(
        self, driver: PlaywrightDriver
    ) -> None:
        # The app, not the browser, flips this switch, and only after a pause.
        driver.page.set_content(SLOW_SWITCH)
        switch = target("switch", "Open for Orders")
        box = driver.page.locator("[role=switch]")
        for value, expected in (("No", False), ("No", False), ("Yes", True)):
            step = CompiledAction(verb=Verb.CHECK, target=switch, value=value)
            assert execute(driver, step, 3000).status is Status.PASSED
            assert box.is_checked() is expected
        off = CompiledAction(verb=Verb.UNCHECK, target=switch)
        assert execute(driver, off, 3000).status is Status.PASSED
        assert box.is_checked() is False
        # A switch that never changes fails, and says which way it should go.
        driver.page.evaluate("window.stuck = true")
        on = CompiledAction(verb=Verb.CHECK, target=switch, value="Yes")
        outcome = execute(driver, on, 800)
        assert outcome.status is not Status.PASSED
        assert "did not turn it on" in outcome.message


CODE_BOXES = """
<form>
  <input class="digit" maxlength="1" aria-label="Digit 1">
  <input class="digit" maxlength="1" aria-label="Digit 2">
  <input class="digit" maxlength="1" aria-label="Digit 3">
  <input class="digit" maxlength="1" aria-label="Digit 4">
  <button id="verify" disabled>Verify</button>
</form>
<script>
  {
    const boxes = Array.from(document.querySelectorAll('.digit'));
    boxes.forEach((box, index) => box.addEventListener('input', () => {
      if (box.value && boxes[index + 1]) boxes[index + 1].focus();
      document.getElementById('verify').disabled = boxes.some((one) => !one.value);
    }));
  }
</script>
"""


class TestTypingKeyByKey:
    def test_a_code_split_over_boxes_is_typed_from_the_first_box(
        self, driver: PlaywrightDriver
    ) -> None:
        driver.page.set_content(CODE_BOXES)
        first = Target(
            primary=Locator(strategy=Strategy.CSS, value=".digit >> nth=0"),
            description="first code box",
        )
        # Filling the first box puts only one character in it.
        filled = CompiledAction(verb=Verb.FILL, target=first, value="4821")
        execute(driver, filled, 2000)
        boxes = driver.page.locator(".digit")
        assert [box.input_value() for box in boxes.all()][1:] == ["", "", ""]
        assert driver.page.locator("#verify").is_disabled()
        driver.page.set_content(CODE_BOXES)
        typed = CompiledAction(verb=Verb.TYPE, target=first, value="4821")
        assert execute(driver, typed, 2000).status is Status.PASSED
        assert [box.input_value() for box in boxes.all()] == ["4", "8", "2", "1"]
        assert driver.page.locator("#verify").is_enabled()
        assert describe_compiled(typed) == (
            'Type "4821" key by key, starting in first code box'
        )


class TestRowValues:
    def test_blank_and_empty_cells_mean_different_things(self) -> None:
        row = {"name": "Record", "note": EMPTY, "unit": "", "pieces": "2"}
        assert blank(row, ["name", "note", "unit", "other"]) == ["unit"]
        assert values_of(row)["note"] == "" and values_of(row)["name"] == "Record"
        assert for_compiling(row, ["note", "pieces"]) == {
            "note": "note sample",
            "pieces": "2",
        }

    def test_short_value_is_swapped_only_as_a_whole(self) -> None:
        step = {"value": "No", "target": {"name": "Note for No one"}}
        assert templatize(step, {"flag": "No"}) == step  # too short to swap
        swapped = templatize(step, {"flag": "No"}, whole=True)
        assert swapped == {"value": "{{flag}}", "target": {"name": "Note for No one"}}


def form_card() -> Card:
    """Hand-written steps, so no Claude is needed: one field per step."""

    def action(text: str, **options: Any) -> Step:
        return Step(type=StepType.ACTION, text=text, options=options)

    return Card(
        id="form",
        name="Fill the form",
        data=[
            # Every value differs from the form; "Box" is also part of a field name.
            {
                "name": "Record A",
                "pieces": "2",
                "note": "new",
                "unit": "Box",
                "serial": "No",
            },
            # Only the name: the other fields are left alone.
            {"name": "Record B", "pieces": "", "note": "", "unit": "", "serial": ""},
            # The note is cleared, the switch goes back on.
            {"name": "", "pieces": "", "note": EMPTY, "unit": "Piece", "serial": "Yes"},
        ],
        steps=[
            action(
                "type {{name}} into Name",
                verb="fill",
                value="{{name}}",
                locator=by_role("textbox", "Name"),
            ),
            action(
                "type {{pieces}} into Pieces per Box",
                verb="fill",
                value="{{pieces}}",
                locator=by_role("textbox", "Pieces per Box"),
            ),
            action(
                "type {{note}} into Note",
                verb="fill",
                value="{{note}}",
                locator=by_role("textbox", "Note"),
            ),
            action(
                "choose {{unit}} in Unit",
                verb="select",
                value="{{unit}}",
                locator=by_role("combobox", "Unit"),
            ),
            action(
                "set Serial Number Required to {{serial}}",
                verb="check",
                value="{{serial}}",
                locator=by_role("switch", "Serial Number Required"),
            ),
            action("click Save", locator={"strategy": "css", "value": "#save"}),
        ],
    )


class TestRowsOnAForm:
    def test_each_row_changes_only_the_fields_it_names(
        self, driver: PlaywrightDriver, settings: Settings
    ) -> None:
        driver.page.set_content(FORM)
        card = form_card()
        runner = CardRunner(
            driver, Compiler(settings, None), RunOptions(timeout_ms=1500)
        )
        result = runner.run(card)
        assert result.passed, [(item.row, item.message) for item in result.steps]
        saved = json.loads(driver.page.evaluate("() => JSON.stringify(window.saved)"))
        assert saved == [
            ["Record A", "2", "new", "Box", False],
            ["Record B", "2", "new", "Box", False],
            ["Record B", "2", "", "Piece", True],
        ]
        left_out = [
            (item.row, item.index)
            for item in result.steps
            if "Left out" in item.message
        ]
        assert left_out == [(1, 1), (1, 2), (1, 3), (1, 4), (2, 0), (2, 1)]
        note = next(item for item in result.steps if (item.row, item.index) == (1, 2))
        assert note.message == "Left out: this row has no value for note."

        # A step that names a column only in its wording is left out too: that
        # is how a group of steps is tied to one cell.
        card.steps.insert(
            5,
            Step(
                type=StepType.ACTION,
                text="scroll to the Unit part, for {{unit}}",
                options={"verb": "scroll_to", "locator": by_role("combobox", "Unit")},
            ),
        )
        again = runner.run(card)
        scrolls = [item for item in again.steps if item.index == 5]
        assert [("Left out" in item.message) for item in scrolls] == [
            False,
            True,
            False,
        ]

        # The saved steps are templates: short values and all, and a value of
        # another column inside a field's name is left alone.
        pieces, unit, serial = (card.steps[index].compiled for index in (1, 3, 4))
        assert isinstance(pieces, CompiledAction) and pieces.value == "{{pieces}}"
        assert (
            pieces.target is not None and pieces.target.primary.name == "Pieces per Box"
        )
        assert isinstance(unit, CompiledAction) and unit.value == "{{unit}}"
        assert isinstance(serial, CompiledAction) and serial.value == "{{serial}}"
