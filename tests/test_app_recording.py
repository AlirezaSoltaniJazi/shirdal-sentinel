"""Recording a flow in an app: what is done through the Inspector, as steps."""

import struct
from typing import Any

import pytest
from android_fake import PACKAGE, FakeShop

from sentinel.app_recording import NO_ELEMENT, NO_FIELD, Flow, is_secret
from sentinel.compiler.compiler import Compiler
from sentinel.config import DEFAULT_LOCATOR_ORDER, Settings
from sentinel.engine.android import AndroidDriver
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.inspector import TEXT, VISIBLE, Inspector, Picked
from sentinel.models import AppConfig, Locator, StepType, Strategy
from sentinel.platforms import Platform
from sentinel.ui.components.flow_panel import step_count
from sentinel.ui.pages import inspector as page


def _picture() -> bytes:
    return b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + struct.pack(">II", 1080, 2400)


@pytest.fixture
def shop() -> FakeShop:
    """The demo app on a device that is not there."""
    found = FakeShop()
    found.screenshot = _picture  # type: ignore[method-assign]
    return found


@pytest.fixture
def looking(shop: FakeShop) -> Inspector:
    """An Inspector on the demo app."""
    driver = AndroidDriver(shop, "", pace=0)  # type: ignore[arg-type]
    return Inspector(driver, DEFAULT_LOCATOR_ORDER, "a device")


def _at(looking: Inspector, name: str) -> tuple[float, float]:
    """The middle of the view of that name, on the screen as it is now."""
    box = next(mark.box for mark in looking.look().marks if mark.name == name)
    return (box[0] + box[2]) / 2, (box[1] + box[3]) / 2


def _tap(looking: Inspector, flow: Flow, name: str) -> None:
    """Tap a view as the page does: looked up first, written down after."""
    where = _at(looking, name)
    picked = looking.pick_at(*where)
    assert looking.tap(*where) == ""
    flow.tapped(picked)


def _field(secret: bool = False, value: str = "search") -> Picked:
    flags = "enabled, password" if secret else "enabled"
    return Picked(
        1,
        (0, 0, 10, 10),
        "EditText",
        "textbox",
        "Search records",
        facts=[("Is", flags)],
        locators=[Locator(strategy=Strategy.TEST_ID, value=value)],
    )


class TestTheRules:
    def test_the_tap_that_put_the_cursor_in_a_field_is_dropped(self) -> None:
        flow = Flow(Platform.ANDROID, PACKAGE)
        assert flow.tapped(_field()) and len(flow.steps) == 1
        assert flow.typed("bl") and flow.typed("ue")
        assert [step.text for step in flow.steps] == [
            'type "blue" into the textbox Search records'
        ]
        assert flow.steps[0].options["value"] == "blue"
        flow.key("enter")
        assert flow.steps[0].options["submit"] is True
        assert flow.steps[0].text.endswith(", then press Enter")
        # Enter with nothing typed before it is a key of its own.
        flow.key("enter")
        flow.key("back")
        assert [step.options.get("value") for step in flow.steps[1:]] == [
            "enter",
            "back",
        ]
        assert flow.steps[2].text == "press back"

    def test_a_text_goes_to_the_field_the_device_names(self) -> None:
        flow = Flow(Platform.IOS, PACKAGE)
        assert not flow.typed("box") and flow.notes == [NO_FIELD]
        assert flow.typed("box", _field()) and len(flow.steps) == 1
        # Something else in between: the next text is a step of its own.
        flow.swiped("up")
        assert flow.steps[-1].options == {"verb": "swipe", "value": "up"}
        assert not flow.typed("more") and len(flow.steps) == 2
        assert flow.typed("more", _field()) and len(flow.steps) == 3

    def test_a_tap_on_nothing_is_noted_once(self) -> None:
        flow = Flow(Platform.ANDROID, PACKAGE)
        nameless = Picked(0, (0, 0, 1, 1), "View", "", "View")
        assert not flow.tapped(None) and not flow.tapped(nameless)
        assert flow.steps == [] and flow.notes == [NO_ELEMENT]

    def test_a_password_is_not_kept(self) -> None:
        flow = Flow(Platform.ANDROID, PACKAGE)
        secret = _field(secret=True, value="password")
        assert is_secret(secret) and not is_secret(_field())
        flow.tapped(secret)
        flow.typed("hunter2")
        flow.typed("more")
        assert flow.steps[0].options["value"] == "{{password}}"
        assert flow.secrets == ["password"]
        card = flow.card("Sign in")
        assert card.secrets == {"password": "SIGN_IN_PASSWORD"}
        assert "hunter2" not in card.model_dump_json()
        assert "SIGN_IN_PASSWORD" in card.description

    def test_a_check_and_taking_a_step_out(self) -> None:
        flow = Flow(Platform.ANDROID, PACKAGE)
        flow.tapped(_field())
        flow.checked(_field(), VISIBLE)
        flow.checked(_field(), TEXT, "blue")
        assert [step.type for step in flow.steps][1:] == [StepType.ASSERT] * 2
        # A text typed after a check is not about the field tapped before it.
        assert not flow.typed("box")
        flow.remove(0)
        flow.remove(7)
        assert [step.options["check"] for step in flow.steps] == ["visible", "text"]
        with pytest.raises(ValueError, match="no locator finds"):
            flow.checked(Picked(0, (0, 0, 1, 1), "View", "", "View"), VISIBLE)

    def test_the_card_of_a_recording(self) -> None:
        flow = Flow(Platform.IOS, PACKAGE)
        flow.tapped(_field())
        flow.tapped(None)
        card = flow.card(" Search ")
        assert (card.name, card.platform) == ("Search", Platform.IOS)
        assert card.app == AppConfig(id=PACKAGE) and len(card.steps) == 1
        assert card.description == f"Recorded on a device.\n{NO_ELEMENT}"
        assert card.ai_steps_pending() == 0


class TestOnADevice:
    def test_a_flow_done_through_the_inspector_replays(
        self, shop: FakeShop, looking: Inspector, settings: Settings
    ) -> None:
        flow = Flow(Platform.ANDROID, PACKAGE)
        _tap(looking, flow, "Search records")
        assert looking.type_text("box") == ""
        flow.typed("box", looking.focused())
        assert looking.key("enter") == ""
        flow.key("enter")
        _tap(looking, flow, "Box of Rain")
        looking.look()
        button = looking.pick_at(*_at(looking, "Add to basket"))
        assert button is not None
        flow.checked(button, VISIBLE)
        _tap(looking, flow, "Add to basket")
        assert looking.key("back") == ""
        flow.key("back")
        assert shop.added and shop.screen == "list"
        assert [step.text for step in flow.steps] == [
            'type "box" into the textbox Search records, then press Enter',
            "tap the text Box of Rain",
            "the button Add to basket is visible",
            "tap the button Add to basket",
            "press back",
        ]
        card = flow.card("Buy a record")
        card.id = "buy"
        shop.clear()
        driver = AndroidDriver(shop, PACKAGE, pace=0)  # type: ignore[arg-type]
        options = RunOptions(
            timeout_ms=400, allow_ai=False, screens={Platform.ANDROID: driver}
        )
        result = CardRunner(None, Compiler(settings, None), options).run(card)
        assert result.passed, [step.message for step in result.steps]
        assert result.input_tokens == 0 and shop.added

    def test_the_field_that_has_the_keyboard(
        self, shop: FakeShop, looking: Inspector
    ) -> None:
        looking.look()
        assert looking.focused() is None
        shop.focused = True
        looking.look()
        field = looking.focused()
        assert field is not None and field.locators[0].value == "search"

    def test_the_app_is_opened_afresh_for_a_recording(
        self, shop: FakeShop, looking: Inspector
    ) -> None:
        shop.typed, shop.query = "box", "box"
        assert looking.restart(PACKAGE) == ""
        assert shop.query is None and shop.typed == ""
        done = [call[0] for call in shop.calls if isinstance(call[-1], dict)]
        assert done[:2] == ["terminateApp", "activateApp"]


class TestOnThePage:
    def test_how_long_a_recording_is(self) -> None:
        flow = Flow(Platform.ANDROID, PACKAGE)
        assert step_count(flow) == "No steps yet"
        flow.swiped("up")
        assert step_count(flow) == "1 step"
        flow.swiped("down")
        assert step_count(flow) == "2 steps"

    def test_only_a_check_is_added_by_hand_while_recording(self) -> None:
        assert list(page.uses_for(web=False, recording=True)) == [VISIBLE, TEXT]
        assert len(page.uses_for(web=False)) == 4

    def test_what_is_done_is_written_down_only_when_it_was_done(self) -> None:
        shown = page.InspectorPage("emulator-5554")
        kept: list[Any] = []
        assert shown._kept("", kept.append) == "" and kept == []
        shown.flow = Flow(Platform.ANDROID, PACKAGE)
        assert shown._kept("the device refused", kept.append) == "the device refused"
        assert kept == []
        assert shown._kept("", kept.append) == "" and kept == [shown.flow]

    def test_a_recording_is_saved_as_a_new_card(
        self, tmp_path: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from sentinel.cards import CardStore

        store = CardStore(tmp_path / "cards")
        monkeypatch.setattr(page, "get_cards", lambda: store)
        shown = page.InspectorPage("emulator-5554")
        assert shown._save_flow("Search") == "No recording is being made."
        shown.flow = Flow(Platform.ANDROID, PACKAGE)
        shown.flow.swiped("up")
        monkeypatch.setattr(
            shown, "_end_recording", lambda: setattr(shown, "flow", None)
        )
        assert shown._save_flow("  ") == "Give the new card a name."
        assert shown._save_flow("Search") == "" and shown.flow is None
        assert shown.saved == ("search", "Search")
        card = store.get("search").card
        assert card is not None and [step.text for step in card.steps] == ["swipe up"]
