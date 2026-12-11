"""Android cards: reading an app's screen, touching it, and running cards on it."""

import os
from pathlib import Path
from typing import Any

import pytest
from android_fake import PACKAGE, VIDEO, FakeShop, fake_appium

from sentinel import captures, config
from sentinel.cards import load_card, save_card
from sentinel.check import check_card
from sentinel.compiler.compiler import Compiler, app_target
from sentinel.config import DEFAULT_LOCATOR_ORDER, Settings, load_settings
from sentinel.describe import describe_compiled
from sentinel.engine import appium
from sentinel.engine.android import AndroidDriver, AndroidNode
from sentinel.engine.app import ONLY_IN_A_BROWSER, Screen
from sentinel.engine.appium import NOT_INSTALLED, Appium, AppiumError, DeviceSession
from sentinel.engine.device import (
    NO_APP,
    NO_DEVICE,
    DeviceSessions,
    app_file,
    capabilities,
    why_not,
)
from sentinel.engine.executor import execute
from sentinel.engine.locators import build_target
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.engine.runner import NO_DEVICE as NO_DEVICE_SESSION
from sentinel.models import (
    AppConfig,
    Card,
    CompiledAction,
    CompiledAssert,
    CompiledNavigate,
    Locator,
    Step,
    StepType,
    Strategy,
    Target,
    Verb,
)
from sentinel.platforms import Platform
from sentinel.results import Status
from sentinel.ui.components.card_settings import set_app

from conftest import FakeLlm, action_answer, assert_answer, ref_of

ROOT = Path(__file__).resolve().parents[1]


def _by(strategy: str, value: str, **more: Any) -> Locator:
    return Locator(strategy=Strategy(strategy), value=value, **more)


def _id(name: str) -> Locator:
    return _by("test_id", name)


def _target(locator: Locator) -> Target:
    return Target(primary=locator)


def _act(verb: str, locator: Locator | None = None, value: str | None = None) -> Any:
    target = _target(locator) if locator else None
    return CompiledAction(verb=Verb(verb), target=target, value=value)


def _step(kind: str, text: str = "", **options: Any) -> Step:
    return Step(type=StepType(kind), text=text, options=options)


def _card(*steps: Step, **fields: Any) -> Card:
    fields.setdefault("app", AppConfig(id=PACKAGE))
    return Card(
        id="shop", name="Shop", platform=Platform.ANDROID, steps=list(steps), **fields
    )


@pytest.fixture
def shop() -> FakeShop:
    """The demo app on a device that is not there."""
    return FakeShop()


@pytest.fixture
def driver(shop: FakeShop) -> AndroidDriver:  # pylint: disable=redefined-outer-name
    """The driver of an app whose screen answers at once."""
    return AndroidDriver(shop, PACKAGE, pace=0)  # type: ignore[arg-type]


def _searched(shop: FakeShop, words: str = "box") -> None:
    shop.typed, shop.query = words, words


class TestTheScreen:
    def test_a_view_is_found_the_ways_a_web_element_is(self, shop: FakeShop) -> None:
        _searched(shop)
        screen = Screen(shop.source(), AndroidNode)
        assert [node.text for node in screen.find(_id("search_button"))] == ["Search"]
        # An id can be written in full, as the device gives it.
        assert len(screen.find(_id(f"{PACKAGE}:id/status"))) == 1
        assert len(screen.find(_id("record_title"))) == 7
        assert [n.text for n in screen.find(_by("text", "Boxer"))] == ["Boxer"]
        assert len(screen.find(_by("text", "box", exact=False))) == 7 + 1  # the field
        assert screen.find(_by("text", "box"))[0].short_id == "search"
        row = screen.find(_by("label", "Boxer, Rock"))
        assert len(row) == 1 and row[0].on("clickable")
        assert len(screen.find(_by("label", "rock", exact=False))) == 2
        assert [
            n.short_id for n in screen.find(_by("placeholder", "Search records"))
        ] == ["search"]
        # CSS belongs to web pages: it finds nothing in an app.
        assert screen.find(_by("css", "#search")) == []

    def test_what_a_view_is_comes_from_its_class(self, shop: FakeShop) -> None:
        _searched(shop)
        screen = Screen(shop.source(), AndroidNode)
        roles = {node.short_id: node.role for node in screen.nodes if node.short_id}
        assert roles == {
            "title": "heading",
            "search": "textbox",
            "search_button": "button",
            "in_stock": "switch",
            "status": "text",
            "record_title": "text",
            "record_genre": "text",
        }
        button = screen.find(_by("role", "button", name="Search"))
        assert [node.short_id for node in button] == ["search_button"]
        # A row that can be touched and has a name is a button to a person.
        assert len(screen.find(_by("role", "button"))) == 1 + 7
        assert screen.find(_by("role", "switch", name="in stock", exact=False))
        assert screen.find(_by("role", "link")) == []

    def test_the_nth_and_a_path(self, shop: FakeShop) -> None:
        _searched(shop)
        screen = Screen(shop.source(), AndroidNode)
        third = screen.find(_id("record_title").model_copy(update={"nth": 2}))
        assert [node.text for node in third] == ["Music Box Dancer"]
        assert screen.find(_id("record_title").model_copy(update={"nth": 9})) == []
        for path, texts in (
            ("//*[contains(@resource-id, 'status')]", ["7 records"]),
            ("//android.widget.Button[@text='Search']", ["Search"]),
            (
                "//*[starts-with(@text,'Box') and @resource-id='%s:id/record_title']"
                % PACKAGE,
                ["Box of Rain", "Boxer", "Box Set: Volume One"],
            ),
            (
                '//android.widget.Switch[normalize-space()="In stock only"]',
                ["In stock only"],
            ),
            (screen.find(_by("text", "Boxer"))[0].path, ["Boxer"]),
            ("//*[position()=1]", []),  # a path this reader does not understand
        ):
            found = screen.find(_by("xpath", path))
            assert [node.text for node in found] == texts, path

    def test_a_field_that_shows_its_hint_holds_nothing(self, shop: FakeShop) -> None:
        field = Screen(shop.source(), AndroidNode).find(_id("search"))[0]
        assert (field.text, field.hint, field.value) == ("Search records",) * 2 + ("",)
        shop.typed = "blue"
        assert Screen(shop.source(), AndroidNode).find(_id("search"))[0].value == "blue"

    def test_a_screen_that_cannot_be_read_is_empty(self) -> None:
        assert (
            Screen("not xml", AndroidNode).nodes == []
            and Screen("", AndroidNode).listed() == []
        )


class TestTheOutline:
    def test_claude_reads_the_screen_as_lines_with_refs(
        self, shop: FakeShop, driver: AndroidDriver
    ) -> None:
        _searched(shop, "blue train")
        outline = driver.snapshot(5000)
        assert outline.text.splitlines() == [
            'e1 heading "Record Shop" id=title',
            'e2 textbox "blue train" id=search hint="Search records"',
            'e3 button "Search" id=search_button',
            'e4 switch "In stock only" id=in_stock',
            'e5 text "1 record" id=status',
            'e6 button "Blue Train, Jazz"',
            ' e7 text "Blue Train" id=record_title',
            ' e8 text "Jazz" id=record_genre',
        ]
        assert (outline.url, outline.title) == (f"{PACKAGE}/.MainActivity", PACKAGE)
        assert outline.count == 8 and not outline.truncated
        assert driver.snapshot(60).truncated

    def test_an_id_comes_first_among_the_locators_of_a_view(
        self, shop: FakeShop, driver: AndroidDriver
    ) -> None:
        _searched(shop)
        order = driver.locator_order(DEFAULT_LOCATOR_ORDER)
        assert order[:2] == (Strategy.TEST_ID, Strategy.LABEL)
        assert sorted(order, key=str) == sorted(DEFAULT_LOCATOR_ORDER, key=str)
        outline = driver.snapshot(5000).text
        status = build_target(driver, ref_of(outline, "id=status"), order)
        assert status.target is not None
        found = [status.target.primary, *status.target.fallbacks]
        assert [item.describe() for item in found] == [
            "test_id=status",
            'role=text "7 records"',
            "text=7 records",
            'xpath=//android.widget.TextView[normalize-space()="7 records"]',
            f"xpath={Screen(shop.source(), AndroidNode).find(_id('status'))[0].path}",
        ]
        # An id that several views share does not tell one of them apart.
        title = build_target(driver, ref_of(outline, '"Boxer" id=record_title'), order)
        assert title.target is not None
        assert title.target.primary.describe() == 'role=text "Boxer"'
        row = build_target(driver, ref_of(outline, '"Boxer, Rock"'), order)
        assert row.target is not None
        assert row.target.primary.describe() == "label=Boxer, Rock"
        assert driver.facts("e999") is None and not driver.matches_ref(_id("x"), "e1")


class TestTouching:
    def test_typing_and_sending_a_search(
        self, shop: FakeShop, driver: AndroidDriver
    ) -> None:
        fill = CompiledAction(
            verb=Verb.FILL, target=_target(_id("search")), value="Blue", submit=True
        )
        assert execute(driver, fill, 1000).passed
        assert (shop.typed, shop.query) == ("Blue", "blue")
        assert driver.read(_id("status"), "text") == ["3 records"]
        assert driver.read(_id("search"), "value") == ["Blue"]
        # Typing again replaces what was there; typing key by key adds to it.
        assert execute(driver, _act("fill", _id("search"), "box"), 1000).passed
        assert execute(driver, _act("type", _id("search"), "er"), 1000).passed
        assert shop.typed == "boxer"
        assert execute(driver, _act("clear", _id("search")), 1000).passed
        assert shop.typed == ""

    def test_a_switch_is_turned_to_what_the_step_says(
        self, shop: FakeShop, driver: AndroidDriver
    ) -> None:
        on = _act("check", _id("in_stock"))
        assert execute(driver, on, 1000).passed and shop.stock_only
        taps = len(shop.calls)
        assert execute(driver, on, 1000).passed and len(shop.calls) == taps  # as it is
        assert execute(driver, _act("uncheck", _id("in_stock")), 1000).passed
        assert not shop.stock_only
        assert execute(driver, _act("check", _id("in_stock"), "No"), 1000).passed
        assert not shop.stock_only
        assert driver.state(_id("in_stock"), "checked") is False

    def test_opening_a_record_and_going_back(
        self, shop: FakeShop, driver: AndroidDriver
    ) -> None:
        _searched(shop, "blue")
        assert execute(driver, _act("click", _by("text", "Blue Train")), 1000).passed
        assert driver.url() == f"{PACKAGE}/.RecordActivity"
        assert driver.state(_id("add_to_basket"), "enabled")
        assert execute(driver, _act("click", _id("add_to_basket")), 1000).passed
        assert driver.read(_id("detail_status"), "text") == [
            "Added to your basket: Blue Train"
        ]
        assert execute(driver, _act("press", value="back"), 1000).passed
        assert shop.screen == "list" and ("key", 4) in shop.calls
        held = execute(driver, _act("long_press", _id("search_button")), 1000)
        assert held.passed and shop.calls[-1][0] == "tap" and shop.calls[-1][3] == 900

    def test_a_view_further_down_is_scrolled_to(self, driver: AndroidDriver) -> None:
        small = FakeShop(shown_rows=3)
        _searched(small, "")
        scrolled = AndroidDriver(small, PACKAGE, pace=0)  # type: ignore[arg-type]
        assert scrolled.count(_by("text", "Kind of Blue")) == 0
        opened = execute(scrolled, _act("click", _by("text", "Kind of Blue")), 300)
        assert opened.passed and small.record is not None
        assert small.record["title"] == "Kind of Blue"
        assert [call[0] for call in small.calls].count("swipe") == 3
        # A search costs one reading of the screen for each swipe, after the
        # one it starts from: a long screen takes seconds to describe.
        small.clear()
        _searched(small, "")
        before = small.reads
        assert scrolled.reveal(_by("text", "Kind of Blue"))
        assert small.reads - before == 4
        # What may be missing is not searched the whole screen for.
        small.clear()
        _searched(small, "")
        maybe = CompiledAction(
            verb=Verb.CLICK,
            target=_target(_by("text", "No such record")),
            optional=True,
        )
        before = len(small.calls)
        assert execute(scrolled, maybe, 300).message.startswith("Left out")
        assert len(small.calls) == before
        missing = execute(driver, _act("click", _by("text", "No such record")), 300)
        assert missing.status is Status.FAILED and missing.target_missing

    def test_swiping_and_keys(self, shop: FakeShop, driver: AndroidDriver) -> None:
        assert execute(driver, _act("swipe", value="up"), 1000).passed
        kind, start, end, _ = shop.calls[-1]
        assert kind == "swipe" and start[0] == end[0] and start[1] > end[1]
        assert execute(driver, _act("swipe", value="left"), 1000).passed
        assert shop.calls[-1][1][0] > shop.calls[-1][2][0]
        sideways = execute(driver, _act("swipe", value="around"), 1000)
        assert sideways.status is Status.FAILED
        assert "swipe takes one of: up, down, left, right" in sideways.message
        unknown = execute(driver, _act("press", value="F13"), 1000)
        assert "no key called 'f13'" in unknown.message
        assert execute(driver, _act("wait", value="0.1"), 1000).passed

    def test_what_only_a_browser_has_is_refused_in_plain_words(
        self, driver: AndroidDriver
    ) -> None:
        for verb in ("reload", "clear_cookies", "set_header"):
            value = "a=b" if verb == "set_header" else None
            refused = execute(driver, _act(verb, value=value), 1000)
            assert not refused.passed and ONLY_IN_A_BROWSER in refused.message, verb
        hover = execute(driver, _act("hover", _id("search")), 1000)
        assert ONLY_IN_A_BROWSER in hover.message
        assert driver.run_axe({}, None).error == (
            f"An accessibility scan {ONLY_IN_A_BROWSER}"
        )
        assert (
            driver.collect(_id("status")) is None and driver.page_texts()["texts"] == []
        )

    def test_opening_the_app_another_app_or_a_link(
        self, shop: FakeShop, driver: AndroidDriver
    ) -> None:
        _searched(shop)
        assert execute(driver, CompiledNavigate(url=""), 1000).message == (
            "Opened the app"
        )
        assert shop.query is None  # the app started afresh
        assert execute(
            driver, CompiledNavigate(url="com.android.settings"), 1000
        ).passed
        assert driver.title() == "com.android.settings"
        link = execute(driver, CompiledNavigate(url="shop://records/8"), 1000)
        asked = ("deepLink", {"url": "shop://records/8", "package": PACKAGE})
        assert link.passed and asked in shop.calls
        nameless = AndroidDriver(shop, "")  # type: ignore[arg-type]
        assert "names no app" in str(nameless.goto("").error)

    def test_a_screenshot_is_saved(self, driver: AndroidDriver, tmp_path: Path) -> None:
        picture = tmp_path / "run" / "step-1.png"
        assert driver.screenshot(picture) and picture.read_bytes().startswith(
            b"\x89PNG"
        )


class TestChecks:
    def test_the_checks_a_page_has_work_on_a_screen(
        self, shop: FakeShop, driver: AndroidDriver
    ) -> None:
        _searched(shop, "blue")

        def held(check: str, locator: Locator | None = None, **fields: Any) -> bool:
            target = _target(locator) if locator else None
            compiled = CompiledAssert(check=check, target=target, **fields)
            return execute(driver, compiled, 300).passed

        assert held("visible", _id("status")) and held("hidden", _id("detail_title"))
        assert held("text", _id("status"), expected="3 records", match="equals")
        assert held("count", _id("record_title"), expected="3")
        assert held("each_text", _id("record_title"), expected="blue")
        assert not held("each_text", _id("record_genre"), expected="jazz")
        assert held("value", _id("search"), expected="blue", match="equals")
        assert held("enabled", _id("search_button"))
        assert held("unchecked", _id("in_stock"))
        assert held("attribute", _id("in_stock"), name="checkable", expected="true")
        assert held("url", expected="MainActivity") and held("title", expected=PACKAGE)
        assert not held("visible", _by("text", "No such record"))


class TestRuns:
    @staticmethod
    def _run(
        card: Card, settings: Settings, driver: AndroidDriver, llm: Any = None
    ) -> Any:
        options = RunOptions(
            timeout_ms=400,
            allow_ai=llm is not None,
            screens={Platform.ANDROID: driver},
        )
        return CardRunner(None, Compiler(settings, llm), options).run(card)

    def test_the_example_card_passes(
        self, settings: Settings, shop: FakeShop, driver: AndroidDriver
    ) -> None:
        path = ROOT / "cards" / "record-shop-app.card.yaml"
        card = load_card(path).card
        assert card is not None and card.uses_device() and not card.uses_browser()
        assert check_card(path).errors == check_card(path).warnings == []
        assert card.app == AppConfig(
            id=PACKAGE, file="sentinel:record-shop.apk", clear=True
        )
        result = self._run(card, settings, driver)
        assert result.passed, [step.message for step in result.steps]
        assert result.platform == "android" and len(result.steps) == 14
        assert {step.platform for step in result.steps} == {"android"}
        assert shop.added and shop.record is not None

    def test_a_failure_gets_a_picture_of_the_screen(
        self, settings: Settings, driver: AndroidDriver, tmp_path: Path
    ) -> None:
        card = _card(
            _step(
                "assert",
                check="text",
                locator=_id("status").model_dump(mode="json"),
                expected="9 records",
            ),
            _step("action", verb="press", value="back"),
        )
        options = RunOptions(
            timeout_ms=300, artifacts_dir=tmp_path, screens={Platform.ANDROID: driver}
        )
        result = CardRunner(None, Compiler(settings, None), options).run(card)
        failed, skipped = result.steps
        assert failed.status is Status.FAILED and skipped.status is Status.SKIPPED
        assert failed.message == (
            "Expected text contains '9 records', but got: Type a word and press Search."
        )
        assert failed.screenshot == "step-1.png" and (tmp_path / "step-1.png").is_file()

    def test_claude_compiles_a_step_from_the_screen(
        self, settings: Settings, shop: FakeShop, driver: AndroidDriver
    ) -> None:
        def answer(prompt: str) -> dict[str, Any]:
            if "Step (action): search for box" in prompt:
                ref = ref_of(prompt, " textbox ")
                return action_answer(verb="fill", ref=ref, value="box", submit=True)
            ref = ref_of(prompt, "id=status")
            return assert_answer(check="text", ref=ref, expected="7 records")

        llm = FakeLlm(answer)
        card = _card(
            _step("action", "search for box"),
            _step("assert", "the status says 7 records"),
        )
        assert card.ai_steps_pending() == 2
        result = self._run(card, settings, driver, llm)
        assert result.passed, [step.message for step in result.steps]
        assert (
            len(llm.prompts) == 2
            and 'e3 button "Search" id=search_button' in llm.prompts[0]
        )
        compiled = [step.compiled for step in card.steps]
        assert all(item is not None for item in compiled)
        assert compiled[0].target.primary.describe() == "test_id=search"  # type: ignore[union-attr]
        assert compiled[1].target.primary.describe() == "test_id=status"  # type: ignore[union-attr]
        # Compiled once: the card replays with no Claude at all.
        shop.clear()
        again = self._run(card, settings, driver)
        assert again.passed and len(llm.prompts) == 2

    def test_one_card_on_the_api_and_in_the_app(
        self, settings: Settings, shop: FakeShop, driver: AndroidDriver, site_url: str
    ) -> None:
        card = _card(
            Step(
                type=StepType.REQUEST,
                text="GET /api/records/8",
                options={"save": {"title": "body.title"}},
            ),
            _step(
                "action",
                verb="fill",
                locator=_id("search").model_dump(mode="json"),
                value="{{title}}",
                submit=True,
            ),
            _step(
                "assert",
                check="text",
                locator=_id("record_title").model_dump(mode="json"),
                expected="{{title}}",
                match="equals",
            ),
            start_url=site_url,
        )
        result = self._run(card, settings, driver)
        assert result.passed, [step.message for step in result.steps]
        assert [step.platform for step in result.steps] == ["api", "android", "android"]
        assert shop.typed == "Blue Train"

    def test_a_run_without_a_device_says_so(self, settings: Settings) -> None:
        card = _card(_step("action", verb="press", value="back"))
        result = CardRunner(None, Compiler(settings, None), RunOptions()).run(card)
        assert (result.steps[0].status, result.steps[0].message) == (
            Status.ERROR,
            NO_DEVICE_SESSION,
        )


class TestCompiling:
    def test_what_a_navigate_step_opens_in_an_app(self, settings: Settings) -> None:
        assert app_target("open the app") == ""
        assert app_target("open com.android.settings.") == "com.android.settings"
        assert app_target("open shop://records/8 in the app") == "shop://records/8"
        assert app_target("open https://shop.example/r/8") == "https://shop.example/r/8"
        compiler = Compiler(settings, None)
        opened = compiler.compile(_step("navigate", "open the app"), _card(), None)
        assert opened.compiled == CompiledNavigate(url="")
        assert describe_compiled(opened.compiled) == "Open the app"
        named = _step("navigate", "start over", url="com.android.settings")
        assert compiler.compile(named, _card(), None).compiled == CompiledNavigate(
            url="com.android.settings"
        )

    def test_a_step_on_a_screen_is_one_claude_can_compile(self) -> None:
        tap = _step("action", "press Search")
        assert _card(tap).needs_ai(tap) and Card(name="Web", steps=[tap]).needs_ai(tap)
        api = Card(name="Api", platform=Platform.API, steps=[tap])
        assert not api.needs_ai(tap)
        back = _step("action", verb="press", value="back")
        swipe = _step("action", verb="swipe", value="up")
        assert not back.needs_ai() and not swipe.needs_ai()
        assert describe_compiled(_act("swipe", value="up")) == "Swipe up"
        assert describe_compiled(_act("long_press", _id("status"))).startswith(
            "Hold a finger on"
        )


class TestTheCheck:
    @staticmethod
    def _found(card: Card, tmp_path: Path) -> tuple[list[str], list[str]]:
        path = tmp_path / "shop.card.yaml"
        save_card(card, path)
        result = check_card(path)
        return result.errors, result.warnings

    def test_a_card_in_an_app_names_the_app(self, tmp_path: Path) -> None:
        back = _step("action", "go back", verb="press", value="back")
        assert self._found(_card(back), tmp_path) == ([], [])
        errors, _ = self._found(_card(back, app=None), tmp_path)
        assert errors == [
            "the card has steps in an app but names no app: give it one under "
            "Card settings, or in the file as app: {id: com.example.shop}"
        ]
        # A web card with one step in an app needs the app too.
        mixed = Card(
            name="Shop",
            start_url="https://shop.example",
            steps=[
                _step("navigate", "open https://shop.example"),
                back.model_copy(update={"platform": Platform.ANDROID}),
            ],
        )
        assert mixed.uses_device() and mixed.uses_browser()
        assert len(self._found(mixed, tmp_path)[0]) == 1

    def test_what_only_a_browser_can_do_is_an_error_in_an_app(
        self, tmp_path: Path
    ) -> None:
        card = _card(
            _step("accessibility", "the screen meets WCAG 2.2 AA"),
            _step(
                "extract", "save the records", locator={"strategy": "css", "value": "a"}
            ),
            _step("action", "refresh", verb="reload"),
            _step("action", "hand a cookie over", verb="set_cookie", value="a=b"),
        )
        errors, _ = self._found(card, tmp_path)
        assert errors == [
            "step 1 (the screen meets WCAG 2.2 AA): a step of type accessibility "
            "works in a browser, not in an app",
            "step 2 (save the records): a step of type extract works in a "
            "browser, not in an app",
            "step 3 (refresh): 'reload' works in a browser, not in an app",
            "step 4 (hand a cookie over): 'set_cookie' works in a browser, not "
            "in an app",
        ]


class TestAppium:
    def test_the_protocol(self, shop: FakeShop) -> None:
        with fake_appium(shop) as server:
            client = Appium(server.url)
            assert client.ready()
            session = DeviceSession.open(client, {"platformName": "Android"})
            assert session.capabilities["deviceName"] == "emulator-5554"
            assert "search_button" in session.source()
            assert session.screenshot().startswith(b"\x89PNG")
            assert session.mobile("getCurrentPackage") == PACKAGE
            with pytest.raises(AppiumError, match="no such element"):
                session.type_text("box")
            session.tap(500, 180)  # the search field
            session.type_text("box", clear=True)
            # A view can be looked up the device's own way, read and written.
            assert session.find("xpath", "//*[@resource-id='none']") == []
            field = session.find("xpath", "//*[@resource-id='search']")
            assert field == [session.active()] == ["field"]
            assert session.attribute(field[0], "value") == "box"
            session.write(field[0], "es")
            assert shop.typed == "boxes"
            session.write(field[0], "box", clear=True)
            session.settings(animationCoolOffTimeout=0)
            assert shop.waits == [{"animationCoolOffTimeout": 0}]
            session.press_key(66)
            assert shop.query == "box"
            session.swipe((500, 900), (500, 300))
            session.tap(500, 300, hold_ms=900)
            assert session.stop_recording() == b""  # none was started
            session.start_recording()
            assert session.stop_recording() == VIDEO
            started = [body for _, path, body in server.asked if "start_rec" in path]
            assert started[0]["options"]["timeLimit"] == "1800"
            assert started[0]["options"]["videoType"] == "libx264"
            session.close()
            session.close()  # a session that is gone is no problem
            kinds = [call[0] for call in shop.calls]
            assert kinds.count("swipe") == 1 and kinds[-1] == "close"
            assert ("tap", 500, 300, 900) in shop.calls

    def test_a_server_that_is_not_there(self, monkeypatch: pytest.MonkeyPatch) -> None:
        nobody = Appium("http://127.0.0.1:9")
        assert not nobody.ready()
        with pytest.raises(AppiumError, match="Appium did not answer"):
            nobody.call("GET", "/status", timeout_s=1)
        with pytest.raises(AppiumError, match="must start with http"):
            Appium("ftp://127.0.0.1").call("GET", "/status")
        monkeypatch.setattr(appium.shutil, "which", lambda name: None)
        assert appium.start_server("http://127.0.0.1:9") == (None, NOT_INSTALLED)
        started, problem = appium.start_server("http://appium.example:4723")
        assert started is None and "not on this computer" in problem
        appium.stop_server(None)

    def test_stopping_a_server_this_run_started(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        class Running:
            pid, ended, asked = 77, False, 0

            def poll(self) -> int | None:
                return 0 if self.ended else None

            def terminate(self) -> None:
                self.asked += 1

            def wait(self, timeout: float) -> int:
                del timeout
                return 0

        stopped: list[int] = []
        monkeypatch.setattr(appium, "stop_all", stopped.append)
        monkeypatch.setattr(appium, "_ON_WINDOWS", False)
        server = Running()
        appium.stop_server(server)  # type: ignore[arg-type]
        assert server.asked == 1 and not stopped
        # On Windows what was started is the shell that reads Appium's script:
        # ended alone, it leaves the server at its port.
        monkeypatch.setattr(appium, "_ON_WINDOWS", True)
        appium.stop_server(server)  # type: ignore[arg-type]
        assert server.asked == 1 and stopped == [77]
        server.ended = True
        appium.stop_server(server)  # type: ignore[arg-type]
        assert stopped == [77]

    def test_an_appium_started_here_is_lent_ffmpeg_when_there_is_none(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Appium records an iPhone with a program called ffmpeg on its PATH."""
        monkeypatch.setenv("PATH", "/usr/bin")
        monkeypatch.setattr(appium.shutil, "which", lambda name: None)
        folder = appium.server_environment()["PATH"].split(os.pathsep)[0]
        lent = Path(folder) / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
        assert lent.resolve() == Path(captures.ffmpeg()).resolve()
        assert appium.server_environment()["PATH"] == f"{folder}{os.pathsep}/usr/bin"
        monkeypatch.setattr(appium.shutil, "which", lambda name: f"/opt/{name}")
        assert appium.server_environment()["PATH"] == "/usr/bin"

    def test_a_slow_first_start_is_waited_for(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """On a fresh CI runner Appium can take over a minute to answer."""
        clock = [0.0]

        def wait(seconds: float) -> None:
            clock[0] += seconds

        class Running:
            def poll(self) -> None:
                return None

        monkeypatch.setattr(appium.time, "monotonic", lambda: clock[0])
        monkeypatch.setattr(appium.time, "sleep", wait)
        monkeypatch.setattr(appium.shutil, "which", lambda name: "/bin/appium")
        monkeypatch.setattr(appium.subprocess, "Popen", lambda *a, **k: Running())
        monkeypatch.setattr(Appium, "ready", lambda self: clock[0] > 75)
        started, problem = appium.start_server("http://127.0.0.1:4723")
        assert isinstance(started, Running) and problem == ""

    def test_known_refusals_are_told_in_plain_words(self) -> None:
        gone = AppiumError("Could not find a connected Android device in 20000ms")
        assert why_not(gone) == NO_DEVICE
        named = AppiumError(
            "Device emulator-5 was not in the list of connected devices"
        )
        assert why_not(named).startswith(NO_DEVICE)
        assert why_not(AppiumError("something else")) == "something else"


class TestOpeningTheApp:
    @staticmethod
    def _settings(tmp_path: Path, url: str, **mobile: Any) -> Settings:
        lines = [f'appium_url = "{url}"', *(f"{k} = {v}" for k, v in mobile.items())]
        (tmp_path / "pyproject.toml").write_text(
            "[tool.sentinel.mobile]\n" + "\n".join(lines) + "\n", encoding="utf-8"
        )
        return load_settings(tmp_path)

    def test_the_app_is_installed_emptied_and_opened(
        self, shop: FakeShop, tmp_path: Path
    ) -> None:
        shop.installed = False
        _searched(shop)
        app = AppConfig(id=PACKAGE, file="sentinel:record-shop.apk", clear=True)
        with fake_appium(shop) as server:
            settings = self._settings(tmp_path, server.url, device='"emulator-5554"')
            sessions = DeviceSessions(settings, _card(app=app))
            opened = sessions.open()
            assert opened.error is None and opened.driver is not None
            assert opened.device == "emulator-5554 · Android 16"
            assert server.capabilities["appium:udid"] == "emulator-5554"
            assert server.capabilities["appium:noReset"] is True
            done = [call[0] for call in shop.calls if isinstance(call[-1], dict)]
            assert done[:4] == ["installApp", "clearApp", "terminateApp", "activateApp"]
            assert shop.installed and shop.query is None
            assert opened.driver.count(_id("search_button")) == 1
            sessions.close()
            assert shop.calls[-1] == ("close",)

    def test_a_build_signed_with_another_key_is_put_in_place_of_the_old_one(
        self, shop: FakeShop, tmp_path: Path
    ) -> None:
        shop.refuse_install = "Failure [INSTALL_FAILED_UPDATE_INCOMPATIBLE: no match]"
        app = AppConfig(id=PACKAGE, file="sentinel:record-shop.apk")
        with fake_appium(shop) as server:
            sessions = DeviceSessions(
                self._settings(tmp_path, server.url), _card(app=app)
            )
            assert sessions.open().driver is not None
            sessions.close()
        done = [call[0] for call in shop.calls if isinstance(call[-1], dict)]
        assert done[:3] == ["installApp", "removeApp", "installApp"]

    def test_what_stops_the_app_from_opening(
        self, shop: FakeShop, tmp_path: Path
    ) -> None:
        with fake_appium(shop) as server:
            settings = self._settings(tmp_path, server.url)
            assert DeviceSessions(settings, _card(app=None)).open().error == NO_APP
            lost = _card(app=AppConfig(id=PACKAGE, file="builds/shop.apk"))
            sessions = DeviceSessions(settings, lost)
            assert sessions.open().error == "The app file builds/shop.apk is not there"
            sessions.close()
            shop.installed = False
            sessions = DeviceSessions(settings, _card())
            assert sessions.open().error == (
                f"The app {PACKAGE} did not open: The app {PACKAGE} is not installed"
            )
            sessions.close()
            server.no_device = True
            assert DeviceSessions(settings, _card()).open().error == NO_DEVICE
        off = self._settings(tmp_path, "http://127.0.0.1:9", start_appium="false")
        told = DeviceSessions(off, _card()).open().error or ""
        assert told.startswith("Appium is not answering at http://127.0.0.1:9")

    def test_where_an_app_file_is(self, tmp_path: Path) -> None:
        bundled = app_file("sentinel:record-shop.apk", tmp_path)
        assert bundled.is_file() and bundled.parent.name == "demo_app"
        assert bundled.read_bytes()[:2] == b"PK"  # an app file is a zip archive
        # Nothing outside the folder of demo apps can be named this way.
        assert app_file("sentinel:../cli.py", tmp_path).parent.name == "demo_app"
        assert app_file("builds/shop.apk", tmp_path) == tmp_path / "builds" / "shop.apk"
        # A whole path is kept as it is, whatever folder the project is in.
        elsewhere = tmp_path.parent / "builds" / "shop.apk"
        assert app_file(str(elsewhere), tmp_path) == elsewhere

    def test_what_appium_is_asked_for(self) -> None:
        asked = capabilities(AppConfig(id=PACKAGE), "")
        assert asked["platformName"] == "Android" and "appium:udid" not in asked
        assert asked["appium:automationName"] == "UiAutomator2"
        own = capabilities(AppConfig(id=PACKAGE, device="pixel"), "emulator-5554")
        assert own["appium:udid"] == "pixel"  # the card's device wins


class TestSettings:
    def test_how_devices_are_reached_is_a_setting(self, tmp_path: Path) -> None:
        usual = load_settings(tmp_path).mobile
        assert (usual.appium_url, usual.start_appium, usual.device) == (
            "http://127.0.0.1:4723",
            True,
            "",
        )
        saved = config.save_settings(
            tmp_path, {"mobile": {"appium_url": "http://127.0.0.1:4999", "device": "x"}}
        )
        assert saved.success and load_settings(tmp_path).mobile.device == "x"
        bad = config.save_settings(tmp_path, {"mobile": {"appium_url": "localhost"}})
        assert bad.error == "The address of Appium must start with http:// or https://"

    def test_the_app_of_a_card_is_set_field_by_field(self) -> None:
        card = Card(name="Shop", platform=Platform.ANDROID)
        set_app(card, "id", " com.example.shop ")
        set_app(card, "clear", True)
        assert card.app == AppConfig(id="com.example.shop", clear=True)


class TestStoppingAppiumAtTheEdges:
    def test_a_server_that_does_not_end_when_asked_is_ended_outright(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        class Stubborn:
            pid, killed = 78, 0

            def poll(self) -> None:
                return None

            def terminate(self) -> None:
                """Asked, and not obeyed."""

            def wait(self, timeout: float) -> int:
                raise appium.subprocess.TimeoutExpired("appium", timeout)

            def kill(self) -> None:
                self.killed += 1

        monkeypatch.setattr(appium, "_ON_WINDOWS", False)
        server = Stubborn()
        appium.stop_server(server)  # type: ignore[arg-type]
        assert server.killed == 1
