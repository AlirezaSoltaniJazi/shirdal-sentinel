"""The Inspector: the views of a screen, the locators of one, and steps from it."""

import struct
from pathlib import Path
from typing import Any

import pytest
from android_fake import PACKAGE, VIDEO, FakeShop, fake_appium

from sentinel.cards import CardLoad, dump_card
from sentinel.compiler.compiler import Compiler
from sentinel.config import DEFAULT_LOCATOR_ORDER, Settings, load_settings
from sentinel.engine.android import AndroidDriver
from sentinel.engine.appium import AppiumError
from sentinel.engine.ios import IosDriver
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.inspector import (
    TAP,
    TEXT,
    TYPE,
    VISIBLE,
    Inspector,
    Picked,
    area,
    locator_yaml,
    node_at,
    picture_size,
    step_for,
)
from sentinel.models import AppConfig, Card, Locator, StepType, Strategy, Target
from sentinel.platforms import Platform
from sentinel.ui.pages import inspector as page

WIDTH, HEIGHT = 1080, 2400


def _picture(width: int, height: int) -> bytes:
    """As much of a PNG as says how big it is."""
    return b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + struct.pack(">II", width, height)


def _inspector(shop: FakeShop, width: int = WIDTH, height: int = HEIGHT) -> Inspector:
    """An Inspector on the demo app, whose screen is ``width`` pixels wide."""
    shop.screenshot = lambda: _picture(width, height)  # type: ignore[method-assign]
    kind = IosDriver if shop.ios else AndroidDriver
    driver = kind(shop, "", pace=0)  # type: ignore[arg-type]
    return Inspector(driver, DEFAULT_LOCATOR_ORDER, "a device")


@pytest.fixture
def shop() -> FakeShop:
    """The demo app on a device that is not there, after a search for "box"."""
    found = FakeShop()
    found.typed, found.query = "box", "box"
    return found


def _mark(view: Any, name: str) -> Any:
    return next(mark for mark in view.marks if mark.name == name)


def _middle(box: tuple[int, int, int, int]) -> tuple[float, float]:
    return (box[0] + box[2]) / 2, (box[1] + box[3]) / 2


class TestThePicture:
    def test_how_big_a_picture_is(self) -> None:
        assert picture_size(_picture(1080, 2400)) == (1080, 2400)
        assert picture_size(b"") == picture_size(b"not a picture at all....") == (0, 0)

    def test_every_view_that_is_shown_is_on_it_the_biggest_first(
        self, shop: FakeShop
    ) -> None:
        view = _inspector(shop).look()
        assert (view.width, view.height, view.app) == (WIDTH, HEIGHT, PACKAGE)
        sizes = [area(mark.box) for mark in view.marks]
        assert sizes == sorted(sizes, reverse=True)
        names = {mark.name for mark in view.marks}
        assert {"Record Shop", "Search", "In stock only", "Box of Rain"} <= names
        assert _mark(view, "Search").kind == "Button"

    def test_a_device_that_gives_no_picture_says_so(self, shop: FakeShop) -> None:
        looking = _inspector(shop)
        shop.screenshot = lambda: b""  # type: ignore[method-assign]
        assert looking.look().problem == "The device gave no picture of its screen."
        assert looking.pick_at(10, 10) is None and looking.pick(0) is None

    def test_an_iphone_counts_in_points_and_the_picture_in_pixels(self) -> None:
        shop = FakeShop(ios=True)
        looking = _inspector(shop, WIDTH * 3, HEIGHT * 3)
        view = looking.look()
        assert looking.scale == 3
        left, top, right, bottom = _mark(view, "Search").box
        assert (left, right) == (0, WIDTH * 3) and bottom - top == 120 * 3
        picked = looking.pick_at(*_middle((left, top, right, bottom)))
        assert picked is not None and picked.name == "Search"
        assert picked.box == (left, top, right, bottom)
        assert looking.tap(*_middle(picked.box)) == ""
        # The finger touches where the device counts, not where the picture does.
        assert shop.calls[-1][:3] == ("tap", WIDTH // 2, (top + bottom) // 6)


class TestCapturing:
    def test_a_screenshot_is_the_picture_of_the_screen(self, shop: FakeShop) -> None:
        looking = _inspector(shop)
        assert looking.picture() == (_picture(WIDTH, HEIGHT), "")
        shop.screenshot = lambda: b""  # type: ignore[method-assign]
        assert looking.picture() == (b"", "The device gave no picture of its screen.")

    def test_appium_records_the_screen_into_a_file(
        self, shop: FakeShop, tmp_path: Path
    ) -> None:
        looking = _inspector(shop)
        assert looking.stop_film() == "Nothing is being recorded."
        video = tmp_path / "screen.mp4"
        assert looking.film(video) == ""
        assert shop.filming
        assert looking.stop_film() == ""
        assert video.read_bytes() == VIDEO
        assert ("start_recording", 1800) in shop.calls

    def test_a_recording_appium_refuses_says_why(
        self, shop: FakeShop, tmp_path: Path
    ) -> None:
        def refuse(seconds: int = 0) -> None:
            raise AppiumError("'ffmpeg' binary is not found in PATH")

        shop.start_recording = refuse  # type: ignore[method-assign]
        looking = _inspector(shop)
        assert "ffmpeg" in looking.film(tmp_path / "screen.mp4")
        assert looking.stop_film() == "Nothing is being recorded."

    def test_a_recording_with_nothing_in_it_says_so(
        self, shop: FakeShop, tmp_path: Path
    ) -> None:
        shop.stop_recording = lambda: b""  # type: ignore[method-assign]
        looking = _inspector(shop)
        video = tmp_path / "screen.mp4"
        assert looking.film(video) == ""
        assert looking.stop_film() == "Appium recorded nothing."
        assert not video.exists()


class TestPicking:
    def test_a_press_means_the_smallest_view_there(self, shop: FakeShop) -> None:
        looking = _inspector(shop)
        view = looking.look()
        title = _mark(view, "Box of Rain")
        picked = looking.pick_at(*_middle(title.box))
        assert picked is not None and (picked.kind, picked.role) == ("TextView", "text")
        assert picked.number == title.number and picked.box == title.box
        # The row it sits in holds the same point, and is the bigger one.
        above = looking.pick(picked.parent or 0)
        assert above is not None and above.kind == "LinearLayout"
        assert area(above.box) > area(picked.box)

    def test_outside_every_view_is_nothing(self, shop: FakeShop) -> None:
        looking = _inspector(shop)
        looking.look()
        assert looking.pick_at(-5, -5) is None and looking.pick(10_000) is None
        assert node_at(looking._screen, 5000, 5000) is None  # type: ignore[arg-type]

    def test_each_locator_finds_that_view_and_no_other(self, shop: FakeShop) -> None:
        looking = _inspector(shop)
        view = looking.look()
        button = looking.pick(_mark(view, "Search").number)
        assert button is not None and button.problem == ""
        first, *others = button.locators
        assert first == Locator(strategy=Strategy.TEST_ID, value="search_button")
        assert Locator(strategy=Strategy.ROLE, value="button", name="Search") in others
        assert others[-1].strategy is Strategy.XPATH
        screen = looking._screen
        assert screen is not None
        assert all(len(screen.find(locator)) == 1 for locator in button.locators)

    def test_an_id_several_views_share_is_no_locator(self, shop: FakeShop) -> None:
        looking = _inspector(shop)
        view = looking.look()
        title = looking.pick(_mark(view, "Box of Rain").number)
        assert title is not None and dict(title.facts)["Id"] == "record_title"
        assert title.locators and title.locators[0].strategy is not Strategy.TEST_ID
        assert all(item.value != "record_title" for item in title.locators)

    def test_what_the_device_says_about_a_view(self, shop: FakeShop) -> None:
        shop.typed = ""
        looking = _inspector(shop)
        view = looking.look()
        field = looking.pick(_mark(view, "Search records").number)
        assert field is not None
        facts = dict(field.facts)
        assert facts["Kind"] == "android.widget.EditText" and facts["Role"] == "textbox"
        assert facts["Id"] == "search" and facts["Hint"] == "Search records"
        # An empty field reads its hint, which is not its text.
        assert "Text" not in facts and "clickable" in facts["Is"]
        assert facts["Place"] == "0, 120 · 1080 × 120"
        assert field.attributes["resource-id"] == f"{PACKAGE}:id/search"
        assert locator_yaml(field.locators[0]) == "{strategy: test_id, value: search}"


class TestTouching:
    def test_a_tap_a_swipe_a_key_and_typing(self, shop: FakeShop) -> None:
        looking = _inspector(shop)
        view = looking.look()
        assert looking.tap(*_middle(_mark(view, "box").box)) == ""
        assert shop.focused
        assert looking.type_text("es") == "" and shop.typed == "boxes"
        assert looking.key("enter") == "" and shop.query == "boxes"
        assert looking.swipe("up") == "" and shop.calls[-1][0] == "swipe"
        assert looking.swipe("sideways").startswith("swipe takes one of")
        assert looking.key("escape hatch").startswith("no key called")

    def test_typing_with_no_field_says_so(self, shop: FakeShop) -> None:
        looking = _inspector(shop)
        looking.look()
        assert looking.type_text("box") == "no field has the keyboard"


class TestSteps:
    @staticmethod
    def _picked(shop: FakeShop, name: str) -> Picked:
        looking = _inspector(shop)
        found = looking.pick(_mark(looking.look(), name).number)
        assert found is not None
        return found

    def test_a_step_carries_its_locators_and_needs_no_ai(
        self, shop: FakeShop, settings: Settings
    ) -> None:
        button = self._picked(shop, "Search")
        step = step_for(button, TAP)
        assert (step.type, step.text) == (StepType.ACTION, "tap the button Search")
        assert step.options["verb"] == "click" and not step.needs_ai()
        assert step.options["locator"] == {
            "strategy": "test_id",
            "value": "search_button",
        }
        card = Card(name="Shop", platform=Platform.ANDROID, steps=[step])
        compiled = Compiler(settings, None).compile(step, card, None)
        assert compiled.meta is not None and compiled.meta.compiled_by == "manual"
        target = compiled.compiled.target  # type: ignore[union-attr]
        assert isinstance(target, Target)
        assert [target.primary, *target.fallbacks] == button.locators

    def test_what_a_step_can_do_with_a_view(self, shop: FakeShop) -> None:
        shop.typed = ""
        field = self._picked(shop, "Search records")
        typed = step_for(field, TYPE, "blue")
        assert typed.text == 'type "blue" into the textbox Search records'
        assert (typed.options["verb"], typed.options["value"]) == ("fill", "blue")
        shop.typed = "box"
        title = self._picked(shop, "Box of Rain")
        seen = step_for(title, VISIBLE)
        assert (seen.type, seen.options["check"]) == (StepType.ASSERT, "visible")
        assert seen.text == "the text Box of Rain is visible"
        reads = step_for(title, TEXT, "Box of Rain")
        assert reads.options["expected"] == "Box of Rain"
        assert reads.options["match"] == "equals"
        with pytest.raises(ValueError, match="not used to"):
            step_for(title, "juggle")
        nothing = Picked(0, (0, 0, 1, 1), "View", "", "View")
        with pytest.raises(ValueError, match="no locator finds"):
            step_for(nothing, TAP)

    def test_a_view_with_no_name_is_called_by_its_kind(self, shop: FakeShop) -> None:
        looking = _inspector(shop)
        view = looking.look()
        row = looking.pick(_mark(view, "Box of Rain").number)
        assert row is not None and row.parent is not None
        whole = looking.pick(0)
        assert whole is not None and whole.name == "FrameLayout"
        assert step_for(whole, VISIBLE).text == "the FrameLayout is visible"

    def test_fallbacks_take_one_line_each_in_the_card_file(
        self, shop: FakeShop
    ) -> None:
        step = step_for(self._picked(shop, "Search"), TAP)
        card = Card(name="Shop", platform=Platform.ANDROID, steps=[step])
        written = dump_card(card)
        assert "    - {strategy: role, value: button, name: Search}\n" in written

    def test_the_steps_of_a_card_built_here_pass(
        self, shop: FakeShop, settings: Settings
    ) -> None:
        shop.clear()
        looking = _inspector(shop)
        field = looking.pick(_mark(looking.look(), "Search records").number)
        button = looking.pick(_mark(looking.look(), "Search").number)
        assert field is not None and button is not None
        shop.typed, shop.query = "box", "box"
        title = looking.pick(_mark(looking.look(), "Box of Rain").number)
        assert title is not None
        card = Card(
            id="shop",
            name="Shop",
            platform=Platform.ANDROID,
            app=AppConfig(id=PACKAGE),
            steps=[
                step_for(field, TYPE, "box"),
                step_for(button, TAP),
                step_for(title, VISIBLE),
                step_for(title, TEXT, "Box of Rain"),
            ],
        )
        shop.clear()
        driver = AndroidDriver(shop, PACKAGE, pace=0)  # type: ignore[arg-type]
        options = RunOptions(
            timeout_ms=400, allow_ai=False, screens={Platform.ANDROID: driver}
        )
        result = CardRunner(None, Compiler(settings, None), options).run(card)
        assert result.passed, [step.message for step in result.steps]
        assert result.input_tokens == 0 and len(result.steps) == 4


class TestReaching:
    @staticmethod
    def _settings(tmp_path: Path, url: str) -> Settings:
        (tmp_path / "pyproject.toml").write_text(
            f'[tool.sentinel.mobile]\nappium_url = "{url}"\n', encoding="utf-8"
        )
        return load_settings(tmp_path)

    def test_a_device_is_reached_as_it_is(self, shop: FakeShop, tmp_path: Path) -> None:
        with fake_appium(shop) as server:
            settings = self._settings(tmp_path, server.url)
            looking, problem = Inspector.open(settings, Platform.ANDROID)
            assert looking is not None and problem == ""
            assert looking.device == "emulator-5554 · Android 16"
            assert len(looking.look().marks) > 5
            # Nothing was installed, emptied or opened to look at it.
            assert not [call for call in shop.calls if isinstance(call[-1], dict)]
            assert shop.query == "box"
            looking.close()
            looking.close()
            assert shop.calls.count(("close",)) == 1

    def test_no_device_says_why(self, shop: FakeShop, tmp_path: Path) -> None:
        with fake_appium(shop) as server:
            server.no_device = True
            settings = self._settings(tmp_path, server.url)
            looking, problem = Inspector.open(settings, Platform.ANDROID)
            assert looking is None and "No Android device is connected" in problem


class TestOnThePage:
    def test_what_is_drawn_over_the_picture(self, shop: FakeShop) -> None:
        looking = _inspector(shop)
        view = looking.look()
        picked = looking.pick(_mark(view, "Search").number)
        drawn = page.overlay(view.marks, picked, page.PICK)
        assert drawn.count('class="s-mark"') == len(view.marks)
        assert f'id="m{_mark(view, "Search").number}"' in drawn
        assert drawn.endswith(
            '<rect x="0" y="240" width="1080" height="120" class="s-picked" '
            'pointer-events="none"/>'
        )
        # To tap the device, no view is in the way of the press.
        touching = page.overlay(view.marks, picked, page.TOUCH)
        assert "s-mark" not in touching and "s-picked" in touching
        assert page.overlay(view.marks, None, page.TOUCH) == ""
        # Only numbers go into it, whatever a view is called.
        assert "Search" not in drawn

    def test_the_view_a_press_means(self) -> None:
        assert page.pressed_number("m12") == 12
        assert page.pressed_number("") is None and page.pressed_number("x3") is None
        assert page.pressed_number("m") is None

    def test_the_list_reads_from_the_top_down(self, shop: FakeShop) -> None:
        view = _inspector(shop).look()
        listed = page.in_reading_order(view.marks)
        tops = [mark.box[1] for mark in listed]
        assert tops == sorted(tops) and len(listed) == len(view.marks)
        found = page.in_reading_order(view.marks, "textview BOX")
        assert found and found[0].name == "Box of Rain"
        assert all("box" in mark.name.lower() for mark in found)
        assert page.in_reading_order(view.marks, "no such words") == []

    def test_the_cards_a_step_can_go_into(self) -> None:
        cards = [
            Card(id="a", name="An app card", platform=Platform.ANDROID),
            Card(id="w", name="A web card"),
            Card(id="i", name="An iPhone card", platform=Platform.IOS),
        ]
        loads = [CardLoad(card=card) for card in cards] + [CardLoad(error="broken")]
        assert page.card_choices(loads, Platform.ANDROID) == {
            page.NEW_CARD: "A new card",
            "a": "An app card",
        }
        made = page.new_card(" Search ", Platform.IOS, PACKAGE)
        assert (made.name, made.platform) == ("Search", Platform.IOS)
        assert made.app == AppConfig(id=PACKAGE) and made.steps == []

    def test_a_step_is_saved_into_a_new_card_and_an_old_one(
        self, shop: FakeShop, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from sentinel.cards import CardStore
        from sentinel.devices import Device

        store = CardStore(tmp_path / "cards")
        monkeypatch.setattr(page, "get_cards", lambda: store)
        looking = _inspector(shop)
        view = looking.look()
        picked = looking.pick(_mark(view, "Search").number)
        assert picked is not None
        shown = page.InspectorPage("emulator-5554")
        shown.running = [
            Device(
                Platform.ANDROID, "emulator", "emulator-5554", "Pixel", state="running"
            )
        ]
        shown.view = view
        nameless, problem = shown._save_step(picked, TAP, "", page.NEW_CARD, " ")
        assert nameless is None and problem == "Give the new card a name."
        done, problem = shown._save_step(picked, TAP, "", page.NEW_CARD, "Search")
        assert done == ("search", "Search") and problem == ""
        again, _ = shown._save_step(picked, VISIBLE, "", "search", "")
        assert again == ("search", "Search")
        card = store.get("search").card
        assert card is not None and card.app == AppConfig(id=PACKAGE)
        assert [step.text for step in card.steps] == [
            "tap the button Search",
            "the button Search is visible",
        ]
        gone, problem = shown._save_step(picked, TAP, "", "no-such-card", "")
        assert gone is None and "No card named" in problem


class TestABrowserOnThePage:
    def test_a_new_web_card_opens_the_page_first(self) -> None:
        card = page.new_web_card(" Search ", "https://shop.example/records", "")
        assert (card.name, card.platform) == ("Search", Platform.WEB)
        assert card.start_url == "https://shop.example/records"
        assert card.session.mode == "clean" and len(card.steps) == 1
        opens = card.steps[0]
        assert (opens.type, opens.text) == (
            StepType.NAVIGATE,
            "open https://shop.example/records",
        )
        signed_in = page.new_web_card("Orders", "https://shop.example", "work")
        assert (signed_in.session.mode, signed_in.session.profile) == (
            "profile",
            "work",
        )

    def test_the_words_of_a_browser(self) -> None:
        assert page.uses_for(web=False)[TAP] == "Tap it"
        assert page.uses_for(web=True)[TAP] == "Click it"
        assert page.uses_for(web=True)[TYPE] == page.uses_for(web=False)[TYPE]

        class Saved:
            id, name = "work", "Work account"

        assert page.session_choices([Saved()]) == {
            page.CLEAN: "Clean session",
            "work": "Profile: Work account",
        }

    def test_a_click_is_what_a_step_on_a_page_is_called(self) -> None:
        button = Picked(
            3,
            (0, 0, 10, 10),
            "button",
            "button",
            "Search",
            locators=[Locator(strategy=Strategy.ROLE, value="button", name="Search")],
            press="click",
        )
        step = step_for(button, TAP)
        assert (
            step.text == "click the button Search" and "fallbacks" not in step.options
        )

    def test_what_a_page_says_about_an_element(self) -> None:
        from sentinel.engine.driver import ElementFacts
        from sentinel.inspector_web import facts_of

        facts = ElementFacts(
            tag="input", type="search", id="q", placeholder="Search records"
        )
        seen = {"flags": ["enabled", "focused"], "value": "blue"}
        rows = dict(facts_of(facts, seen, (10, 20, 110, 50)))
        assert rows == {
            "Kind": "input type=search",
            "Role": "searchbox",
            "Id": "q",
            "Hint": "Search records",
            "Value": "blue",
            "Is": "enabled, focused",
            "Place": "10, 20 · 100 × 30",
        }
        secret = {"flags": ["enabled", "password"], "value": "hunter2"}
        assert dict(facts_of(facts, secret, (0, 0, 1, 1)))["Value"] == "•••"
        long = ElementFacts(tag="p", text="word " * 100)
        assert len(dict(facts_of(long, {}, (0, 0, 1, 1)))["Text"]) == 200

    def test_a_page_is_one_of_the_platforms_of_the_page(self) -> None:
        shown = page.InspectorPage(page.BROWSER)
        assert shown.web and shown.device is None
        assert shown.platform is Platform.WEB
        nothing = page.InspectorPage("")
        assert not nothing.web and nothing.platform is None

    def test_a_step_for_a_page_goes_into_a_new_web_card(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from sentinel.cards import CardStore
        from sentinel.inspector import View

        store = CardStore(tmp_path / "cards")
        monkeypatch.setattr(page, "get_cards", lambda: store)
        shown = page.InspectorPage(page.BROWSER)
        shown.view = View(app="https://shop.example/records")
        shown.profile = "work"
        button = Picked(
            3,
            (0, 0, 10, 10),
            "button",
            "button",
            "Search",
            locators=[Locator(strategy=Strategy.ROLE, value="button", name="Search")],
            press="click",
        )
        done, problem = shown._save_step(button, TAP, "", page.NEW_CARD, "Search")
        assert done == ("search", "Search") and problem == ""
        card = store.get("search").card
        assert card is not None and card.platform is Platform.WEB
        assert card.start_url == "https://shop.example/records"
        assert card.session.profile == "work"
        assert [step.text for step in card.steps] == [
            "open https://shop.example/records",
            "click the button Search",
        ]


class TestTimingLocators:
    def test_the_middle_of_some_tries_and_how_a_time_reads(self) -> None:
        from sentinel.inspector import middle, ms_text

        assert middle([9.0, 1.0, 2.0]) == 2.0 and middle([]) == 0.0
        assert ms_text(0.31) == "0.3 ms" and ms_text(4.24) == "4.2 ms"
        assert ms_text(42.4) == "42 ms"

    def test_each_locator_of_a_view_is_timed_on_the_screen(
        self, shop: FakeShop
    ) -> None:
        looking = _inspector(shop)
        view = looking.look()
        button = looking.pick(_mark(view, "Search").number)
        assert button is not None
        shared = Locator(strategy=Strategy.TEST_ID, value="record_title")
        timing = looking.time([*button.locators, shared])
        assert timing.problem == "" and timing.reading_ms > 0
        assert len(timing.found) == len(button.locators) + 1
        assert all(ms >= 0 for ms, _ in timing.found)
        # Each of its own finds the one view; an id several rows share finds them all.
        assert [many for _, many in timing.found[:-1]] == [1] * len(button.locators)
        assert timing.found[-1][1] == 7

    def test_a_screen_that_cannot_be_read_gives_no_times(self, shop: FakeShop) -> None:
        looking = _inspector(shop)
        shop.source = lambda: "<hierarchy/>"  # type: ignore[method-assign]
        timing = looking.time([Locator(strategy=Strategy.TEXT, value="Search")])
        assert timing.found == [] and "gave nothing of its screen" in timing.problem

    def test_what_the_page_shows_beside_each_locator(self) -> None:
        from sentinel.inspector import Timing

        timing = Timing(reading_ms=240.4, found=[(0.21, 1), (12.6, 3), (0.4, 0)])
        assert page.timing_texts(timing, 3) == [
            "0.2 ms",
            "13 ms · finds 3",
            "0.4 ms · finds 0",
        ]
        # Times of another element's locators are not shown beside these.
        assert page.timing_texts(timing, 2) == [] and page.timing_texts(None, 3) == []
        assert page.timing_texts(Timing(problem="the browser was closed"), 0) == []
        note = page.reading_note(timing)
        assert note.startswith("Reading the screen took 240 ms, once for all of them.")
        # A browser is asked for each locator: there is no reading to tell of.
        assert page.reading_note(Timing(found=[(0.4, 1)])) == ""
        assert page.reading_note(None) == ""
