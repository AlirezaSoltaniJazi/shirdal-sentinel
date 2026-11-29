"""Turning recorded browser actions into the steps of a card (no browser)."""

import json
from pathlib import Path
from typing import Any

from sentinel.cards import dump_card, load_card, save_card
from sentinel.compiler.compiler import Compiler
from sentinel.config import Settings
from sentinel.models import Card, CompiledAction, CompiledAssert, SessionConfig, Step
from sentinel.recording import read_actions, recorded_card, to_recording
from sentinel.ui.components.record_dialog import read_outcome, record_command

PAGE = "page@1"


def role(name: str, kind: str = "button", **more: Any) -> dict[str, Any]:
    """A recorded locator that finds an element by its role and name."""
    options = {"attrs": [], "exact": False, "name": name} | more
    return {"kind": "role", "body": kind, "options": options}


def act(
    name: str, selector: str, locator: dict[str, Any], **more: Any
) -> dict[str, Any]:
    """One recorded action on the first page."""
    base = {"name": name, "selector": selector, "locator": locator, "pageGuid": PAGE}
    return base | {"signals": []} | more


def opened(url: str = "https://shop.test/") -> dict[str, Any]:
    return {"name": "navigate", "url": url, "signals": [], "pageGuid": PAGE}


SAVE = 'internal:role=button[name="Save"i]'
SEARCH = 'internal:role=searchbox[name="Search"i]'


def steps_of(*actions: dict[str, Any]) -> list[Step]:
    return to_recording(list(actions)).steps


class TestReadingTheFile:
    def test_only_whole_action_lines_are_read(self, tmp_path: Path) -> None:
        path = tmp_path / "flow.jsonl"
        lines = [
            json.dumps({"browserName": "chromium", "launchOptions": {}}),
            json.dumps(opened()),
            "",
            '{"name": "click", "selector": "x"',  # cut off while being written
        ]
        path.write_text("\n".join(lines))
        assert [action["name"] for action in read_actions(path)] == ["navigate"]

    def test_a_missing_file_is_an_empty_recording(self, tmp_path: Path) -> None:
        assert read_actions(tmp_path / "none.jsonl") == []
        assert to_recording([]).steps == []


class TestActions:
    def test_the_first_address_starts_the_card(self) -> None:
        found = to_recording(
            [opened("https://shop.test/a"), opened("https://shop.test/b")]
        )
        assert found.start_url == "https://shop.test/a"
        assert [step.type.value for step in found.steps] == ["navigate", "navigate"]
        assert found.steps[1].options == {"url": "https://shop.test/b"}

    def test_a_blank_first_page_is_not_a_step(self) -> None:
        blank = {
            "name": "openPage",
            "url": "about:blank",
            "pageGuid": PAGE,
            "signals": [],
        }
        assert steps_of(blank) == []

    def test_a_click_keeps_how_the_recorder_found_the_element(self) -> None:
        (step,) = steps_of(act("click", SAVE, role("Save"), clickCount=1))
        assert step.text == 'click the "Save" button'
        assert step.options == {
            "verb": "click",
            "locator": {
                "strategy": "role",
                "value": "button",
                "name": "Save",
                "exact": False,
            },
        }
        assert not step.needs_ai()

    def test_a_double_click(self) -> None:
        (step,) = steps_of(act("click", SAVE, role("Save"), clickCount=2))
        assert step.options["verb"] == "double_click"
        assert step.text.startswith("double-click")

    def test_the_click_into_a_field_before_typing_is_dropped(self) -> None:
        box = role("Search", "searchbox")
        found = steps_of(
            act("click", SEARCH, box), act("fill", SEARCH, box, text="box")
        )
        assert [step.options["verb"] for step in found] == ["fill"]
        assert found[0].options["value"] == "box"

    def test_enter_after_typing_becomes_part_of_the_step(self) -> None:
        box = role("Search", "searchbox")
        found = steps_of(
            act("fill", SEARCH, box, text="box"),
            act("press", SEARCH, box, key="Enter", modifiers=0),
            act("click", SAVE, role("Save")),
        )
        assert [step.options["verb"] for step in found] == ["fill", "click"]
        assert found[0].options["submit"] is True
        assert (
            found[0].text == 'type "box" into the "Search" searchbox, then press Enter'
        )

    def test_a_key_press_keeps_its_modifier_keys(self) -> None:
        box = role("Search", "searchbox")
        (step,) = steps_of(act("press", SEARCH, box, key="a", modifiers=2 | 8))
        assert step.options["value"] == "Control+Shift+a"

    def test_choosing_ticking_and_hovering(self) -> None:
        label = {"kind": "label", "body": "Sort by", "options": {"exact": False}}
        tick = role("In stock only", "checkbox")
        found = steps_of(
            act("select", 'internal:label="Sort by"i', label, options=["title"]),
            act("check", "x", tick),
            act("uncheck", "x", tick),
            act("hover", SAVE, role("Save")),
        )
        assert [step.options["verb"] for step in found] == [
            "select",
            "check",
            "uncheck",
            "hover",
        ]
        assert found[0].options["value"] == "title"
        assert found[0].options["locator"] == {
            "strategy": "label",
            "value": "Sort by",
            "exact": False,
        }
        assert found[1].text == 'tick the "In stock only" checkbox'

    def test_what_a_card_cannot_do_is_left_out_and_said(self) -> None:
        upload = {"kind": "label", "body": "File", "options": {}}
        found = to_recording(
            [
                act("setInputFiles", "x", upload, files=["a.txt"]),
                act("select", "y", upload, options=["a", "b"]),
                act("click", SAVE, role("Save")),
            ]
        )
        assert len(found.steps) == 1
        assert any("setInputFiles" in note for note in found.notes)
        assert any("several options" in note for note in found.notes)

    def test_another_tab_is_left_out_and_said(self) -> None:
        other = act("click", SAVE, role("Save")) | {"pageGuid": "page@2"}
        found = to_recording([opened(), other, other, act("click", SAVE, role("Save"))])
        assert len(found.steps) == 2
        assert found.notes == [
            "2 actions left out: done in another tab or window, which a card "
            "cannot follow."
        ]


class TestLocators:
    def locator_of(self, selector: str, locator: dict[str, Any]) -> dict[str, Any]:
        (step,) = steps_of(act("click", selector, locator))
        return dict(step.options["locator"])

    def test_text_label_placeholder_and_test_id(self) -> None:
        text = {"kind": "text", "body": "Plain", "options": {"exact": True}}
        assert self.locator_of('internal:text="Plain"s', text) == {
            "strategy": "text",
            "value": "Plain",
            "exact": True,
        }
        code = {"kind": "test-id", "body": "code", "options": {}}
        assert self.locator_of("internal:testid=[data-testid=x]", code) == {
            "strategy": "test_id",
            "value": "code",
        }
        hint = {"kind": "placeholder", "body": "Look up", "options": {}}
        assert self.locator_of("p", hint)["strategy"] == "placeholder"

    def test_css_and_xpath(self) -> None:
        css = {"kind": "default", "body": "#save", "options": {}}
        assert self.locator_of("#save", css) == {"strategy": "css", "value": "#save"}
        path = {"kind": "default", "body": "//button[1]", "options": {}}
        assert self.locator_of("//button[1]", path)["strategy"] == "xpath"

    def test_a_heading_keeps_its_level(self) -> None:
        heading = role("Orders", "heading", attrs=[{"name": "level", "value": 2}])
        found = self.locator_of("h", heading)
        assert found["level"] == 2 and found["name"] == "Orders"

    def test_the_second_of_several_matches(self) -> None:
        text = {"kind": "text", "body": "go", "options": {"exact": False}}
        second = text | {"next": {"kind": "nth", "body": "1", "options": {}}}
        found = self.locator_of('internal:text="go"i >> nth=1', second)
        assert found == {"strategy": "text", "value": "go", "exact": False, "nth": 1}
        last = text | {"next": {"kind": "last", "body": "", "options": {}}}
        assert self.locator_of('internal:text="go"i >> nth=-1', last)["nth"] == -1

    def test_an_element_inside_a_frame(self) -> None:
        frame = 'iframe[title="Shop"]'
        chain = {
            "kind": "default",
            "body": frame,
            "options": {},
            "next": {"kind": "frame", "body": "", "options": {}, "next": role("Save")},
        }
        selector = f"{frame} >> internal:control=enter-frame >> {SAVE}"
        found = self.locator_of(selector, chain)
        assert found["frame"] == [frame]
        assert found["strategy"] == "role" and found["name"] == "Save"

    def test_an_element_inside_another_keeps_the_recorded_selector(self) -> None:
        row = role("Beta Open", "row")
        row["next"] = {"kind": "role", "body": "button", "options": {"attrs": []}}
        selector = 'internal:role=row[name="Beta Open"i] >> internal:role=button'
        (step,) = steps_of(act("click", selector, row))
        assert step.options["locator"] == {
            "strategy": "css",
            "value": f"html >> {selector}",
        }
        assert step.text == 'click the button in the "Beta Open" row'

    def test_a_filtered_element_keeps_the_recorded_selector(self) -> None:
        card = {"kind": "default", "body": "article", "options": {"hasText": "Boxer"}}
        selector = 'article >> internal:has-text="Boxer"i'
        (step,) = steps_of(act("click", selector, card))
        assert step.options["locator"] == {"strategy": "css", "value": selector}
        assert step.text == 'click the element article containing "Boxer"'

    def test_a_role_with_a_state_keeps_the_recorded_selector(self) -> None:
        ticked = role("Yes", "checkbox", attrs=[{"name": "checked", "value": True}])
        selector = 'internal:role=checkbox[name="Yes"i][checked]'
        assert self.locator_of(selector, ticked)["strategy"] == "css"

    def test_an_action_without_a_selector_is_left_out(self) -> None:
        found = to_recording([{"name": "click", "pageGuid": PAGE, "signals": []}])
        assert found.steps == []
        assert "no way to find the element" in found.notes[0]


class TestChecks:
    def test_visible_text_value_and_ticked(self) -> None:
        status = {"kind": "text", "body": "3 records", "options": {"exact": False}}
        box = role("Search", "searchbox")
        tick = role("In stock only", "checkbox")
        found = steps_of(
            act("assertVisible", "s", status),
            act("assertText", "s", status, text="3 records found", substring=True),
            act("assertText", "s", status, text="3 records found", substring=False),
            act("assertValue", SEARCH, box, value="box"),
            act("assertChecked", "t", tick, checked=True),
            act("assertChecked", "t", tick, checked=False),
        )
        assert [step.type.value for step in found] == ["assert"] * 6
        wanted = [
            ("visible", None, None),
            ("text", "3 records found", "contains"),
            ("text", "3 records found", "equals"),
            ("value", "box", "equals"),
            ("checked", None, None),
            ("unchecked", None, None),
        ]
        got = [
            (
                step.options["check"],
                step.options.get("expected"),
                step.options.get("match"),
            )
            for step in found
        ]
        assert got == wanted
        assert found[3].text == 'the "Search" searchbox has the value "box"'

    def test_a_snapshot_check_is_left_out(self) -> None:
        main = role("", "main")
        found = to_recording([act("assertSnapshot", "m", main, ariaSnapshot="- main")])
        assert found.steps == [] and "snapshot" in found.notes[0]


class TestPasswords:
    def test_a_typed_password_is_not_kept(self) -> None:
        field = {"kind": "label", "body": "Password", "options": {"exact": False}}
        name = {"kind": "label", "body": "User name", "options": {"exact": False}}
        found = to_recording(
            [
                act("fill", 'internal:label="User name"i', name, text="ada"),
                act("fill", 'internal:label="Password"i', field, text="hunter2"),
            ]
        )
        assert found.steps[0].options["value"] == "ada"
        assert found.steps[1].options["value"] == "{{password}}"
        assert "hunter2" not in dump_card(
            recorded_card("Sign in", found, SessionConfig())
        )
        assert len(found.notes) == 1 and "was not saved" in found.notes[0]


class TestTheCard:
    def test_recorded_steps_compile_without_claude(self, settings: Settings) -> None:
        box = role("Search", "searchbox")
        status = {"kind": "text", "body": "3 records", "options": {"exact": False}}
        found = to_recording(
            [
                opened(),
                act("fill", SEARCH, box, text="box"),
                act("assertVisible", "s", status),
            ]
        )
        card = recorded_card("Search", found, SessionConfig(), group="Shop")
        assert card.ai_steps_pending() == 0
        compiler = Compiler(settings, None)
        fill = compiler.compile(card.steps[1], card, None)  # type: ignore[arg-type]
        assert isinstance(fill.compiled, CompiledAction)
        assert fill.compiled.target is not None
        assert fill.compiled.target.primary.name == "Search"
        check = compiler.compile(card.steps[2], card, None)  # type: ignore[arg-type]
        assert isinstance(check.compiled, CompiledAssert)

    def test_the_card_runs_in_the_session_it_was_recorded_in(
        self, tmp_path: Path
    ) -> None:
        found = to_recording([opened(), act("click", SAVE, role("Save"))])
        session = SessionConfig(mode="profile", profile="work")
        card = recorded_card("Flow", found, session, group="Shop")
        assert card.start_url == "https://shop.test/" and card.group == "Shop"
        path = tmp_path / "flow.card.yaml"
        save_card(card, path)
        loaded = load_card(path).card
        assert isinstance(loaded, Card)
        assert loaded.session.profile == "work" and len(loaded.steps) == 2
        assert loaded.description.startswith("Recorded in the browser.")


class TestTheDialog:
    def test_the_command_only_names_what_was_given(self) -> None:
        command = record_command("My flow", "shop.test", "", "")
        assert command[2:] == [
            "sentinel.cli",
            "record",
            "My flow",
            "--json",
            "--url",
            "shop.test",
        ]
        full = record_command("F", "u", "work", "Shop")
        assert full[-4:] == ["--profile", "work", "--group", "Shop"]

    def test_the_new_card_is_read_from_the_last_line(self) -> None:
        out = 'noise\n{"card": "my-flow", "steps": 4, "notes": ["one tab"]}\n'
        done = read_outcome(0, out, "")
        assert (done.card, done.steps, done.notes) == ("my-flow", 4, ["one tab"])

    def test_a_failed_recording_gives_its_reason(self) -> None:
        assert read_outcome(1, "", "warning\nNothing was recorded.\n").error == (
            "Nothing was recorded."
        )
        assert read_outcome(0, "not json", "").error == "The recording did not finish."
