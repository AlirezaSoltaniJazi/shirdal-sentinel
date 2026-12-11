"""iOS cards: what an iPhone calls its views, its keys, and running cards on it."""

from pathlib import Path
from typing import Any

import pytest
from android_fake import PACKAGE, FakeShop, fake_appium

from sentinel.cards import load_card, save_card
from sentinel.check import check_card
from sentinel.compiler.compiler import Compiler
from sentinel.config import DEFAULT_LOCATOR_ORDER, Settings, load_settings
from sentinel.devices import NEEDS_A_MAC
from sentinel.engine import device
from sentinel.engine.app import Screen
from sentinel.engine.device import (
    IOS_FOLDERS,
    NO_SIMULATOR,
    DeviceSessions,
    app_file,
    ios_capabilities,
    why_not,
)
from sentinel.engine.appium import AppiumError
from sentinel.engine.executor import execute
from sentinel.engine.ios import IosDriver, IosNode
from sentinel.engine.locators import build_target
from sentinel.engine.runner import CardRunner, RunOptions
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
from sentinel.ui.components.card_settings import APP_WORDS

from conftest import FakeLlm, action_answer, assert_answer, ref_of

ROOT = Path(__file__).resolve().parents[1]
SIMULATOR = {"udid": "SIM-1", "name": "iPhone 17"}


def _by(strategy: str, value: str, **more: Any) -> Locator:
    return Locator(strategy=Strategy(strategy), value=value, **more)


def _id(name: str) -> Locator:
    return _by("test_id", name)


def _act(verb: str, locator: Locator | None = None, value: str | None = None) -> Any:
    target = Target(primary=locator) if locator else None
    return CompiledAction(verb=Verb(verb), target=target, value=value)


def _card(*steps: Step, **fields: Any) -> Card:
    fields.setdefault("app", AppConfig(id=PACKAGE))
    return Card(
        id="shop", name="Shop", platform=Platform.IOS, steps=list(steps), **fields
    )


@pytest.fixture
def shop() -> FakeShop:
    """The demo app on an iPhone that is not there."""
    return FakeShop(ios=True)


@pytest.fixture
def driver(shop: FakeShop) -> IosDriver:  # pylint: disable=redefined-outer-name
    """The driver of an app whose screen answers at once."""
    return IosDriver(shop, PACKAGE, pace=0)  # type: ignore[arg-type]


def _searched(shop: FakeShop, words: str = "box") -> None:
    shop.typed, shop.query = words, words


class TestTheScreen:
    def test_a_view_is_found_by_what_an_iphone_says_of_it(self, shop: FakeShop) -> None:
        _searched(shop)
        screen = Screen(shop.source(), IosNode)
        assert [node.text for node in screen.find(_id("search_button"))] == ["Search"]
        assert len(screen.find(_id("record_title"))) == 7
        assert [n.text for n in screen.find(_by("text", "Boxer"))] == ["Boxer"]
        assert [n.short_id for n in screen.find(_by("label", "In stock only"))] == [
            "in_stock"
        ]
        field = screen.find(_by("placeholder", "Search records"))
        assert [node.short_id for node in field] == ["search"]
        assert screen.find(_by("role", "button", name="Search"))[0].kind == "Button"
        assert screen.find(_by("css", "#search")) == []
        for path, texts in (
            ("//XCUIElementTypeStaticText[@name='status']", ["7 records"]),
            ("//*[contains(@label, 'Box Set')]", ["Box Set: Volume One"]),
            ('//XCUIElementTypeButton[normalize-space()="Search"]', ["Search"]),
            (screen.find(_by("text", "Boxer"))[0].path, ["Boxer"]),
        ):
            found = screen.find(_by("xpath", path))
            assert [node.text for node in found] == texts, path

    def test_what_a_view_is_comes_from_its_kind(self, shop: FakeShop) -> None:
        _searched(shop)
        screen = Screen(shop.source(), IosNode)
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
        switch = screen.find(_id("in_stock"))[0]
        assert switch.on("checkable") and not switch.on("checked")
        assert switch.on("clickable") and switch.on("enabled") and switch.shown
        assert screen.app == PACKAGE

    def test_a_name_that_is_only_the_label_is_no_id(self) -> None:
        source = (
            '<AppiumAUT><XCUIElementTypeApplication type="XCUIElementTypeApplication" '
            'name="Shop" label="Shop" visible="true" x="0" y="0" width="400" '
            'height="800" bundleId="com.example.shop">'
            '<XCUIElementTypeButton type="XCUIElementTypeButton" name="Buy" '
            'label="Buy" enabled="true" visible="true" x="0" y="0" width="100" '
            'height="40" traits="Button, Selected"/>'
            "</XCUIElementTypeApplication></AppiumAUT>"
        )
        screen = Screen(source, IosNode)
        button = screen.find(_by("text", "Buy"))[0]
        assert button.short_id == "" and button.ids == ("Buy",)
        assert screen.find(_id("Buy")) == [button]  # a locator may still name it
        assert button.on("selected") and button.box == (0, 0, 100, 40)
        # The app itself holds every view, and is none a step is about.
        assert [node.kind for node in screen.listed()] == ["Button"]

    def test_a_field_that_shows_its_hint_holds_nothing(self, shop: FakeShop) -> None:
        field = Screen(shop.source(), IosNode).find(_id("search"))[0]
        assert (field.text, field.hint, field.value) == ("Search records",) * 2 + ("",)
        shop.typed = "blue"
        assert Screen(shop.source(), IosNode).find(_id("search"))[0].value == "blue"


class TestTheOutline:
    def test_claude_reads_the_screen_as_lines_with_refs(
        self, shop: FakeShop, driver: IosDriver
    ) -> None:
        _searched(shop, "blue train")
        outline = driver.snapshot(5000)
        assert outline.text.splitlines() == [
            'e1 heading "Record Shop" id=title',
            'e2 textbox "blue train" id=search hint="Search records"',
            'e3 button "Search" id=search_button',
            'e4 switch "In stock only" id=in_stock',
            'e5 text "1 record" id=status',
            'e6 text "Blue Train" id=record_title',
            'e7 text "Jazz" id=record_genre',
        ]
        assert (outline.url, outline.title) == (PACKAGE, PACKAGE)
        order = driver.locator_order(DEFAULT_LOCATOR_ORDER)
        status = build_target(driver, ref_of(outline.text, "id=status"), order)
        assert status.target is not None
        assert status.target.primary.describe() == "test_id=status"
        assert [item.describe() for item in status.target.fallbacks[:2]] == [
            "label=1 record",
            'role=text "1 record"',
        ]


class TestTouching:
    def test_typing_and_the_return_key(self, shop: FakeShop, driver: IosDriver) -> None:
        fill = CompiledAction(
            verb=Verb.FILL,
            target=Target(primary=_id("search")),
            value="Blue",
            submit=True,
        )
        assert execute(driver, fill, 1000).passed
        assert (shop.typed, shop.query) == ("Blue", "blue")
        assert shop.calls[-1] == ("type", "\n", False)  # Return, not a key code
        assert driver.read(_id("status"), "text") == ["3 records"]
        assert driver.read(_id("search"), "value") == ["Blue"]

    def test_a_switch(self, shop: FakeShop, driver: IosDriver) -> None:
        assert execute(driver, _act("check", _id("in_stock")), 1000).passed
        assert shop.stock_only and driver.state(_id("in_stock"), "checked")
        assert execute(driver, _act("uncheck", _id("in_stock")), 1000).passed
        assert not shop.stock_only

    def test_back_is_the_button_of_the_screen(
        self, shop: FakeShop, driver: IosDriver
    ) -> None:
        _searched(shop, "blue")
        assert execute(driver, _act("click", _by("text", "Blue Train")), 1000).passed
        assert driver.url() == f"{PACKAGE}/Blue Train"
        assert execute(driver, _act("click", _id("add_to_basket")), 1000).passed
        assert driver.read(_id("detail_status"), "text") == [
            "Added to your basket: Blue Train"
        ]
        assert execute(driver, _act("press", value="back"), 1000).passed
        assert shop.screen == "list" and not any(
            call[0] == "key" for call in shop.calls
        )
        # The first screen has no back button, and an iPhone no Back key.
        nowhere = execute(driver, _act("press", value="back"), 1000)
        assert nowhere.status is Status.FAILED
        assert "this screen has no back button to touch" in nowhere.message

    def test_the_keys_an_iphone_has(self, shop: FakeShop, driver: IosDriver) -> None:
        assert execute(driver, _act("press", value="home"), 1000).passed
        assert shop.calls[-1] == ("pressButton", {"name": "home"})
        unknown = execute(driver, _act("press", value="menu"), 1000)
        assert unknown.message.endswith(
            "iOS has no key called 'menu'; use one of: enter, back, home"
        )
        assert execute(driver, _act("swipe", value="up"), 1000).passed
        assert shop.calls[-1][0] == "swipe"

    def test_a_view_further_down_is_scrolled_to(self) -> None:
        small = FakeShop(shown_rows=3, ios=True)
        _searched(small, "")
        scrolled = IosDriver(small, PACKAGE, pace=0)  # type: ignore[arg-type]
        opened = execute(scrolled, _act("click", _by("text", "Kind of Blue")), 300)
        assert opened.passed and small.record is not None
        assert small.record["title"] == "Kind of Blue"

    def test_opening_the_app_and_a_link(
        self, shop: FakeShop, driver: IosDriver
    ) -> None:
        _searched(shop)
        assert execute(driver, CompiledNavigate(url=""), 1000).message == (
            "Opened the app"
        )
        started = [
            call for call in shop.calls if call[0] in ("terminateApp", "launchApp")
        ]
        assert started == [
            ("terminateApp", {"bundleId": PACKAGE}),
            ("launchApp", {"bundleId": PACKAGE}),
        ]
        assert shop.query is None
        assert execute(driver, CompiledNavigate(url="shop://records/8"), 1000).passed
        asked = ("deepLink", {"url": "shop://records/8", "bundleId": PACKAGE})
        assert asked in shop.calls


class TestRuns:
    @staticmethod
    def _run(card: Card, settings: Settings, driver: IosDriver, llm: Any = None) -> Any:
        options = RunOptions(
            timeout_ms=400, allow_ai=llm is not None, screens={Platform.IOS: driver}
        )
        return CardRunner(None, Compiler(settings, llm), options).run(card)

    def test_the_example_card_passes(
        self, settings: Settings, shop: FakeShop, driver: IosDriver
    ) -> None:
        path = ROOT / "cards" / "record-shop-app-ios.card.yaml"
        card = load_card(path).card
        assert card is not None and card.device_platforms() == [Platform.IOS]
        assert check_card(path).errors == check_card(path).warnings == []
        assert card.app == AppConfig(
            id=PACKAGE, file="sentinel:record-shop-ios.zip", clear=True
        )
        result = self._run(card, settings, driver)
        assert result.passed, [step.message for step in result.steps]
        assert result.platform == "ios" and len(result.steps) == 14
        assert {step.platform for step in result.steps} == {"ios"}
        assert shop.added and shop.screen == "list"

    def test_the_two_example_cards_ask_the_same_of_their_app(self) -> None:
        android = load_card(ROOT / "cards" / "record-shop-app.card.yaml").card
        ios = load_card(ROOT / "cards" / "record-shop-app-ios.card.yaml").card
        assert android is not None and ios is not None
        assert [(step.type, step.text, step.options) for step in android.steps] == [
            (step.type, step.text, step.options) for step in ios.steps
        ]

    def test_claude_compiles_a_step_from_the_screen(
        self, settings: Settings, shop: FakeShop, driver: IosDriver
    ) -> None:
        def answer(prompt: str) -> dict[str, Any]:
            if "Step (action)" in prompt:
                ref = ref_of(prompt, " textbox ")
                return action_answer(verb="fill", ref=ref, value="box", submit=True)
            ref = ref_of(prompt, "id=status")
            return assert_answer(check="text", ref=ref, expected="7 records")

        llm = FakeLlm(answer)
        card = _card(
            Step(type=StepType.ACTION, text="search for box"),
            Step(type=StepType.ASSERT, text="the status says 7 records"),
        )
        assert card.ai_steps_pending() == 2
        result = self._run(card, settings, driver, llm)
        assert result.passed, [step.message for step in result.steps]
        primaries = [step.compiled.target.primary.describe() for step in card.steps]  # type: ignore[union-attr]
        assert primaries == ["test_id=search", "test_id=status"]
        shop.clear()
        assert self._run(card, settings, driver).passed and len(llm.prompts) == 2

    def test_the_checks(self, shop: FakeShop, driver: IosDriver) -> None:
        _searched(shop, "blue")

        def held(check: str, locator: Locator | None = None, **fields: Any) -> bool:
            target = Target(primary=locator) if locator else None
            compiled = CompiledAssert(check=check, target=target, **fields)
            return execute(driver, compiled, 300).passed

        assert held("text", _id("status"), expected="3 records", match="equals")
        assert held("count", _id("record_title"), expected="3")
        assert held("each_text", _id("record_title"), expected="blue")
        assert held("value", _id("search"), expected="blue", match="equals")
        assert held("unchecked", _id("in_stock")) and held(
            "enabled", _id("search_button")
        )
        assert held("hidden", _id("detail_title")) and held("url", expected=PACKAGE)


class TestOpeningTheApp:
    @staticmethod
    def _settings(tmp_path: Path, url: str, **mobile: Any) -> Settings:
        lines = [f'appium_url = "{url}"', *(f"{k} = {v}" for k, v in mobile.items())]
        (tmp_path / "pyproject.toml").write_text(
            "[tool.sentinel.mobile]\n" + "\n".join(lines) + "\n", encoding="utf-8"
        )
        return load_settings(tmp_path)

    def test_the_app_is_installed_emptied_and_opened_on_the_running_simulator(
        self, shop: FakeShop, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(device, "running_simulators", lambda: [SIMULATOR])
        shop.installed = False
        app = AppConfig(id=PACKAGE, file="sentinel:record-shop-ios.zip", clear=True)
        with fake_appium(shop) as server:
            settings = self._settings(tmp_path, server.url)
            sessions = DeviceSessions(settings, _card(app=app), Platform.IOS)
            opened = sessions.open()
            assert opened.error is None and isinstance(opened.driver, IosDriver)
            assert opened.device == "iPhone 17 · iOS 26.5"
            asked = server.capabilities
            assert (asked["platformName"], asked["appium:udid"]) == ("iOS", "SIM-1")
            assert asked["appium:automationName"] == "XCUITest"
            done = [call for call in shop.calls if isinstance(call[-1], dict)]
            # With its file at hand the app is removed and installed anew:
            # the one sure way iOS has to make an app start empty.
            assert [call[0] for call in done[:4]] == [
                "removeApp",
                "installApp",
                "terminateApp",
                "launchApp",
            ]
            assert done[0][1] == {"bundleId": PACKAGE}
            sent = Path(done[1][1]["app"])
            assert sent.parts[-2:] == ("demo_app", "record-shop-ios.zip")
            assert opened.driver.count(_id("search_button")) == 1
            sessions.close()

    def test_an_app_with_no_file_is_emptied_and_keeps_its_folders(
        self, shop: FakeShop, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(device, "running_simulators", lambda: [SIMULATOR])
        _searched(shop)
        with fake_appium(shop) as server:
            settings = self._settings(tmp_path, server.url)
            app = AppConfig(id=PACKAGE, clear=True)
            sessions = DeviceSessions(settings, _card(app=app), Platform.IOS)
            assert sessions.open().error is None and shop.query is None
            done = [call for call in shop.calls if isinstance(call[-1], dict)]
            assert done[0] == ("clearApp", {"bundleId": PACKAGE})
            # Emptying an app on a simulator deletes the folders it was given
            # when it was installed, and an app that keeps a file under
            # Documents then stops as it starts. Each is made again by
            # writing a file into it, which is deleted.
            made = [call for call in done if call[0] in ("pushFile", "deleteFile")]
            assert [(kind, sent["remotePath"]) for kind, sent in made] == [
                (kind, f"@{PACKAGE}:data/{folder}/.sentinel")
                for folder in IOS_FOLDERS
                for kind in ("pushFile", "deleteFile")
            ]
            assert IOS_FOLDERS[0] == "Documents" and "tmp" in IOS_FOLDERS
            assert all(sent.get("payload") for kind, sent in made if kind == "pushFile")
            assert [call[0] for call in done[9:11]] == ["terminateApp", "launchApp"]
            assert not any(call[0] in ("removeApp", "installApp") for call in done)
            sessions.close()
            # An app that is left as it is has nothing done to its folders.
            shop.calls.clear()
            kept = DeviceSessions(settings, _card(), Platform.IOS)
            assert kept.open().error is None
            assert [call[0] for call in shop.calls if isinstance(call[-1], dict)][
                :2
            ] == ["terminateApp", "launchApp"]
            kept.close()

    def test_an_app_installed_a_moment_ago_is_given_time_to_be_listed(
        self, shop: FakeShop, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(device, "running_simulators", lambda: [SIMULATOR])
        slept: list[float] = []
        monkeypatch.setattr(device.time, "sleep", slept.append)
        unknown = (
            'Error Domain=FBSOpenApplicationServiceErrorDomain Code=1 "The request '
            f'to open "{PACKAGE}" failed." (Unknown application display identifier)'
        )
        refusals = [unknown, unknown]
        mobile = shop.mobile

        def not_yet(command: str, **arguments: Any) -> Any:
            if command == "launchApp" and refusals:
                raise AppiumError(refusals.pop())
            return mobile(command, **arguments)

        monkeypatch.setattr(shop, "mobile", not_yet)
        with fake_appium(shop) as server:
            settings = self._settings(tmp_path, server.url)
            app = AppConfig(id=PACKAGE, file="sentinel:record-shop-ios.zip")
            sessions = DeviceSessions(settings, _card(app=app), Platform.IOS)
            # iOS does not list an app the moment it was installed for the
            # first time: opening it is tried again, a second apart.
            # (The driver's own short waits are slept through as well.)
            assert sessions.open().error is None and slept.count(1) == 2
            sessions.close()
            # An app the run did not install is not waited for.
            refusals += [unknown]
            sessions = DeviceSessions(settings, _card(), Platform.IOS)
            assert sessions.open().error == f"The app {PACKAGE} did not open: {unknown}"
            assert slept.count(1) == 2
            sessions.close()
            # Nor is it waited for without end.
            refusals += [unknown] * 9
            sessions = DeviceSessions(settings, _card(app=app), Platform.IOS)
            assert unknown in (sessions.open().error or "")
            assert slept.count(1) == 2 + 5
            sessions.close()

    def test_an_app_that_cannot_be_removed_is_not_installed_over_itself(
        self, shop: FakeShop, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(device, "running_simulators", lambda: [SIMULATOR])
        mobile = shop.mobile
        stays = [True]

        def refusing(command: str, **arguments: Any) -> Any:
            if command == "removeApp":
                shop.calls.append((command, arguments))
                if not stays[0]:
                    shop.installed = False
                return False  # Appium's answer to a removal that failed
            return mobile(command, **arguments)

        monkeypatch.setattr(shop, "mobile", refusing)
        # The id of the app is given as it is meant, whatever is around it.
        app = AppConfig(
            id=f" {PACKAGE} ", file="sentinel:record-shop-ios.zip", clear=True
        )
        with fake_appium(shop) as server:
            settings = self._settings(tmp_path, server.url)
            sessions = DeviceSessions(settings, _card(app=app), Platform.IOS)
            # Installed over itself, the app would start with all it has,
            # and a card that asked for an empty app would not know.
            assert sessions.open().error == (
                "The app could not be made ready: the app could not be removed "
                "from the device, and installed over itself it would keep what "
                "it has"
            )
            done = [call for call in shop.calls if isinstance(call[-1], dict)]
            assert done == [
                ("removeApp", {"bundleId": PACKAGE}),
                ("isAppInstalled", {"bundleId": PACKAGE}),
            ]
            sessions.close()
            # An app that was not there to be removed is no problem.
            stays[0] = False
            shop.calls.clear()
            sessions = DeviceSessions(settings, _card(app=app), Platform.IOS)
            assert sessions.open().error is None
            kinds = [call[0] for call in shop.calls if isinstance(call[-1], dict)]
            assert kinds[:3] == ["removeApp", "isAppInstalled", "installApp"]
            sessions.close()

    def test_an_install_that_fails_says_that_the_app_is_gone(
        self, shop: FakeShop, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(device, "running_simulators", lambda: [SIMULATOR])
        with fake_appium(shop) as server:
            settings = self._settings(tmp_path, server.url)
            app = AppConfig(id=PACKAGE, file="sentinel:record-shop-ios.zip", clear=True)
            shop.refuse_install = "the build is signed for another team"
            sessions = DeviceSessions(settings, _card(app=app), Platform.IOS)
            # To start empty the app was removed before it was installed:
            # what was on the device is no longer there for the next card.
            assert sessions.open().error == (
                "The app could not be made ready: the build is signed for "
                "another team. The app was removed first, to start empty, and "
                "is no longer on the device"
            )
            assert not shop.installed
            sessions.close()
            # Without clear, nothing was removed, and nothing is said of it.
            shop.installed, shop.refuse_install = True, "the file is no app"
            kept = AppConfig(id=PACKAGE, file="sentinel:record-shop-ios.zip")
            sessions = DeviceSessions(settings, _card(app=kept), Platform.IOS)
            assert sessions.open().error == (
                "The app could not be made ready: the file is no app"
            )
            assert shop.installed
            sessions.close()

    def test_folders_that_cannot_be_made_stop_the_run(
        self, shop: FakeShop, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(device, "running_simulators", lambda: [SIMULATOR])
        mobile = shop.mobile

        def refusing(command: str, **arguments: Any) -> Any:
            if command == "pushFile":
                raise AppiumError("the container is not there")
            return mobile(command, **arguments)

        monkeypatch.setattr(shop, "mobile", refusing)
        with fake_appium(shop) as server:
            settings = self._settings(tmp_path, server.url)
            app = AppConfig(id=PACKAGE, clear=True)
            sessions = DeviceSessions(settings, _card(app=app), Platform.IOS)
            opened = sessions.open()
            assert opened.driver is None and opened.error == (
                "The app could not be made ready: the container is not there"
            )
            sessions.close()

    @pytest.mark.usefixtures("off_a_mac")
    def test_off_a_mac_a_run_says_that_ios_needs_one(
        self, shop: FakeShop, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(device, "running_simulators", lambda: [])
        # Nothing answers at this address, and no Appium started here would
        # reach an iPhone: said in place of how to install Appium.
        settings = self._settings(tmp_path, "http://127.0.0.1:9")
        opened = DeviceSessions(settings, _card(), Platform.IOS).open()
        assert opened.error == NEEDS_A_MAC and opened.driver is None
        android = DeviceSessions(settings, _card(), Platform.ANDROID).open()
        assert android.error != NEEDS_A_MAC
        with fake_appium(shop) as server:
            # An Appium that answers and no device named: nothing runs here.
            settings = self._settings(tmp_path, server.url)
            nothing = DeviceSessions(settings, _card(), Platform.IOS).open()
            assert nothing.error == NEEDS_A_MAC and not shop.calls
            # A device that Appium knows by name is reached from any computer.
            named = self._settings(tmp_path, server.url, ios_device='"SIM-1"')
            sessions = DeviceSessions(named, _card(), Platform.IOS)
            assert sessions.open().error is None
            sessions.close()

    def test_a_named_device_needs_no_running_simulator(
        self, shop: FakeShop, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(device, "running_simulators", lambda: [])
        with fake_appium(shop) as server:
            settings = self._settings(tmp_path, server.url)
            nothing = DeviceSessions(settings, _card(), Platform.IOS).open()
            assert nothing.error == NO_SIMULATOR and not shop.calls
            named = self._settings(tmp_path, server.url, ios_device='"PHONE-9"')
            sessions = DeviceSessions(named, _card(), Platform.IOS)
            opened = sessions.open()
            assert (
                opened.driver is not None and opened.device == "iOS device · iOS 26.5"
            )
            assert server.capabilities["appium:udid"] == "PHONE-9"
            sessions.close()
            # The card's own device wins over the one of the settings.
            own = _card(app=AppConfig(id=PACKAGE, device="SIM-2"))
            sessions = DeviceSessions(named, own, Platform.IOS)
            assert sessions.open().driver is not None
            assert server.capabilities["appium:udid"] == "SIM-2"
            sessions.close()

    def test_what_appium_is_asked_for_and_what_it_refuses(self, tmp_path: Path) -> None:
        asked = ios_capabilities("SIM-1")
        assert asked["appium:isHeadless"] is True and asked["appium:noReset"] is True
        missing = AppiumError(
            "Could not find a driver for automationName 'XCUITest' and "
            "platformName 'iOS'"
        )
        assert why_not(missing).startswith(
            "Appium has no driver for iOS. Install it with 'appium driver "
            "install xcuitest'."
        )
        bundled = app_file("sentinel:record-shop-ios.zip", tmp_path)
        assert bundled.is_file() and bundled.read_bytes()[:2] == b"PK"

    def test_the_simulators_that_are_running(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        listing = (
            '{"devices": {"iOS-26-5": [{"udid": "SIM-1", "name": "iPhone 17", '
            '"state": "Booted"}, {"udid": "SIM-2", "name": "iPad", "state": '
            '"Shutdown"}]}}'
        )

        class Done:
            stdout = listing

        monkeypatch.setattr(device.shutil, "which", lambda name: "/usr/bin/xcrun")
        monkeypatch.setattr(device.subprocess, "run", lambda *args, **kw: Done())
        assert device.running_simulators() == [SIMULATOR]
        monkeypatch.setattr(device.shutil, "which", lambda name: None)
        assert device.running_simulators() == []  # no Xcode on this computer


class TestTheCheck:
    def test_a_card_tests_one_app(self, tmp_path: Path) -> None:
        back = Step(type=StepType.ACTION, options={"verb": "press", "value": "back"})
        both = _card(
            back, back.model_copy(update={"id": "b", "platform": Platform.ANDROID})
        )
        path = tmp_path / "both.card.yaml"
        save_card(both, path)
        assert check_card(path).errors == [
            "the card has steps on Android and on iOS: a card tests one app, so "
            "write one card for each"
        ]
        save_card(_card(back, app=None), path)
        assert "names no app" in check_card(path).errors[0]

    def test_the_fields_of_an_app_are_named_for_the_device(self) -> None:
        assert APP_WORDS[Platform.IOS]["id"] == "App: its bundle id"
        assert APP_WORDS[Platform.ANDROID]["id"] == "App: its package name"
        assert set(APP_WORDS[Platform.IOS]) == set(APP_WORDS[Platform.ANDROID])
