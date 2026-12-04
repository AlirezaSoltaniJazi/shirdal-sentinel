"""Saved elements: a library of locators per platform, and steps that name one."""

from pathlib import Path

import pytest
from android_fake import PACKAGE, FakeShop

from sentinel.cards import CardLoad, save_card
from sentinel.check import check_card, library_for
from sentinel.compiler.compiler import Compiler
from sentinel.config import Settings
from sentinel.elements import (
    COMMON,
    Element,
    ElementLibrary,
    ElementProblem,
    locator_line,
    name_problem,
    parse_locators,
)
from sentinel.engine.android import AndroidDriver
from sentinel.engine.ios import IosDriver
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.models import AppConfig, Card, Locator, Step, StepType, Strategy
from sentinel.platforms import Platform
from sentinel.ui.components import saved_elements as panel
from sentinel.ui.pages.locators import REPAIRS, SAVED, first_tab


def _by(strategy: str, value: str, **more: object) -> Locator:
    return Locator(strategy=Strategy(strategy), value=value, **more)  # type: ignore[arg-type]


def _library(tmp_path: Path) -> ElementLibrary:
    return ElementLibrary(tmp_path / "cards" / "elements.yaml")


def _step(kind: str, text: str, **options: object) -> Step:
    return Step(type=StepType(kind), text=text, options=dict(options))


FIELD = Element(
    "search_field",
    "The field to search in",
    {
        "web": [_by("role", "searchbox", name="Search records"), _by("css", "#q")],
        "android": [_by("test_id", "search")],
    },
)
BUTTON = Element("search_button", "", {COMMON: [_by("test_id", "search_button")]})


class TestTheLibrary:
    def test_names(self) -> None:
        assert name_problem("search_button") == name_problem("basket.total-2") == ""
        assert name_problem(" ") == "Give the element a name."
        assert name_problem("2nd").startswith("A name starts with a letter")
        assert name_problem("the button").startswith("A name starts with a letter")
        assert name_problem("common") == "'common' is a word the library uses itself."

    def test_locators_are_written_one_a_line(self) -> None:
        found = parse_locators(
            "{strategy: test_id, value: search}\n\n- {strategy: role, value: button,"
            " name: Search}\n"
        )
        assert found == [_by("test_id", "search"), _by("role", "button", name="Search")]
        assert locator_line(found[1]) == "{strategy: role, value: button, name: Search}"
        with pytest.raises(ValueError, match="Line 2 is no locator"):
            parse_locators("{strategy: css, value: a}\nnonsense")
        with pytest.raises(ValueError, match="Line 1 is no locator"):
            parse_locators("{strategy: wand, value: a}")

    def test_what_is_saved_is_read_back(self, tmp_path: Path) -> None:
        library = _library(tmp_path)
        assert library.all() == [] and library.problem == ""
        assert library.save(FIELD) == "" and library.save(BUTTON) == ""
        written = library.path.read_text(encoding="utf-8")
        assert written.startswith("# Saved elements")
        assert (
            "  - {strategy: role, value: searchbox, name: Search records}\n" in written
        )
        again = library.all()
        assert [item.name for item in again] == ["search_button", "search_field"]
        assert again[1] == FIELD and again[1].places == ["web", "android"]
        assert library.get("search_field") == FIELD and library.get("nothing") is None

    def test_a_platform_of_its_own_goes_before_the_common_one(self) -> None:
        both = FIELD.with_locators(COMMON, [_by("label", "Search")])
        assert both.for_platform(Platform.ANDROID) == [_by("test_id", "search")]
        assert both.for_platform(Platform.IOS) == [_by("label", "Search")]
        target = FIELD.target(Platform.WEB)
        assert target.primary.value == "searchbox" and target.fallbacks == [
            _by("css", "#q")
        ]
        assert target.description == "The field to search in"
        assert (
            BUTTON.target(Platform.IOS).description == "the saved element search_button"
        )
        with pytest.raises(ElementProblem, match="has no locator for iOS"):
            FIELD.target(Platform.IOS)
        assert FIELD.with_locators("web", []).places == ["android"]

    def test_saving_changing_and_removing(self, tmp_path: Path) -> None:
        library = _library(tmp_path)
        assert library.save(Element("2nd", "", {COMMON: [_by("css", "a")]}))
        assert library.save(Element("empty")).startswith("Give the element a locator")
        assert library.save(FIELD) == ""
        assert (
            library.save(FIELD) == "An element named 'search_field' is saved already."
        )
        # Changed in its own place, and under another name.
        changed = FIELD.with_locators("ios", [_by("label", "Search")])
        assert library.save(changed, was="search_field") == ""
        renamed = Element("query", changed.about, changed.locators)
        assert library.save(renamed, was="search_field") == ""
        assert [item.name for item in library.all()] == ["query"]
        assert library.get("query").places == ["web", "android", "ios"]  # type: ignore[union-attr]
        assert library.remove("query") and not library.remove("query")
        assert library.all() == []

    def test_a_file_written_by_hand(self, tmp_path: Path) -> None:
        library = _library(tmp_path)
        library.path.parent.mkdir(parents=True)
        library.path.write_text(
            "basket:\n  about: The basket\n  common: {strategy: label, value: Basket}\n",
            encoding="utf-8",
        )
        assert library.all() == [
            Element("basket", "The basket", {COMMON: [_by("label", "Basket")]})
        ]
        library.path.write_text("basket: [1, 2]\n", encoding="utf-8")
        assert library.all() == [] and "is not written as an element" in library.problem
        assert library.save(BUTTON) == library.problem and not library.remove("basket")
        with pytest.raises(ElementProblem, match="cannot be read"):
            library.target("basket", Platform.WEB)
        library.path.write_text("basket:\n  web: {strategy: wand}\n", encoding="utf-8")
        assert library.all() == [] and "under web that is no locator" in library.problem


class TestAStepThatNamesAnElement:
    @staticmethod
    def _settings(tmp_path: Path) -> Settings:
        return Settings(root=tmp_path, cards_dir=tmp_path / "cards", data_dir=tmp_path)

    def test_it_needs_no_ai_and_gets_the_locators_of_its_platform(
        self, tmp_path: Path
    ) -> None:
        settings = self._settings(tmp_path)
        assert settings.elements_path == tmp_path / "cards" / "elements.yaml"
        library = ElementLibrary(settings.elements_path)
        library.save(FIELD)
        step = _step(
            "action",
            "type into the field",
            verb="fill",
            value="box",
            element="search_field",
        )
        assert step.uses_element() and not step.needs_ai()
        compiler = Compiler(settings, None)
        on_web = compiler.compile(step, Card(name="Shop"), None)
        assert on_web.meta is not None and on_web.meta.compiled_by == "manual"
        assert on_web.compiled.target.primary.value == "searchbox"  # type: ignore[union-attr]
        phone = Card(name="Shop", platform=Platform.ANDROID, app=AppConfig(id=PACKAGE))
        on_phone = compiler.compile(step, phone, None)
        assert on_phone.compiled.target.primary == _by("test_id", "search")  # type: ignore[union-attr]
        iphone = Card(name="Shop", platform=Platform.IOS, app=AppConfig(id=PACKAGE))
        missing = compiler.compile(step, iphone, None)
        assert missing.compiled is None and "has no locator for iOS" in (
            missing.error or ""
        )
        unknown = _step("assert", "it shows", element="nothing")
        refused = compiler.compile(unknown, phone, None)
        assert "No element named 'nothing' is saved" in (refused.error or "")

    def test_one_card_runs_on_android_and_ios_with_the_library(
        self, tmp_path: Path
    ) -> None:
        settings = self._settings(tmp_path)
        library = ElementLibrary(settings.elements_path)
        library.save(Element("search_field", "", {COMMON: [_by("test_id", "search")]}))
        library.save(BUTTON)
        library.save(Element("status", "", {COMMON: [_by("test_id", "status")]}))
        steps = [
            _step(
                "action", "type box", verb="fill", value="box", element="search_field"
            ),
            _step("action", "search", element="search_button"),
            _step(
                "assert",
                "seven records",
                check="text",
                expected="7 records",
                element="status",
            ),
        ]
        for platform, kind in (
            (Platform.ANDROID, AndroidDriver),
            (Platform.IOS, IosDriver),
        ):
            shop = FakeShop(ios=platform is Platform.IOS)
            card = Card(
                id="shop",
                name="Shop",
                platform=platform,
                app=AppConfig(id=PACKAGE),
                steps=[step.model_copy(deep=True) for step in steps],
            )
            driver = kind(shop, PACKAGE, pace=0)  # type: ignore[arg-type]
            options = RunOptions(timeout_ms=400, screens={platform: driver})
            result = CardRunner(None, Compiler(settings, None), options).run(card)
            assert result.passed, [step.message for step in result.steps]
            assert shop.query == "box" and result.input_tokens == 0

    def test_a_change_in_the_library_changes_the_step_at_once(
        self, tmp_path: Path
    ) -> None:
        settings = self._settings(tmp_path)
        library = ElementLibrary(settings.elements_path)
        library.save(Element("status", "", {COMMON: [_by("test_id", "no_such_view")]}))
        card = Card(
            id="shop",
            name="Shop",
            platform=Platform.ANDROID,
            app=AppConfig(id=PACKAGE),
            steps=[_step("assert", "the status shows", element="status")],
        )
        shop = FakeShop()

        def run() -> bool:
            driver = AndroidDriver(shop, PACKAGE, pace=0)  # type: ignore[arg-type]
            options = RunOptions(timeout_ms=300, screens={Platform.ANDROID: driver})
            return CardRunner(None, Compiler(settings, None), options).run(card).passed

        assert not run()
        # The card is the same card: only the library changed.
        fixed = Element("status", "", {COMMON: [_by("test_id", "status")]})
        assert library.save(fixed, was="status") == ""
        assert run() and not card.steps[0].is_stale()

    def test_the_check_says_what_a_run_would(self, tmp_path: Path) -> None:
        cards = tmp_path / "cards"
        ElementLibrary(cards / "elements.yaml").save(FIELD)
        card = Card(
            name="Shop",
            platform=Platform.IOS,
            app=AppConfig(id=PACKAGE),
            steps=[
                _step(
                    "action", "type", verb="fill", value="box", element="search_field"
                ),
                _step("assert", "it shows", element="nothing"),
            ],
        )
        path = cards / "local" / "shop.card.yaml"
        save_card(card, path)
        # A personal card reads the library beside the folder it is in.
        assert library_for(path).path == cards / "elements.yaml"
        errors = check_card(path).errors
        assert any("step 1" in line and "no locator for iOS" in line for line in errors)
        assert any(
            "step 2" in line and "No element named 'nothing'" in line for line in errors
        )
        card.platform = Platform.ANDROID
        card.steps[0].options["locator"] = {"strategy": "css", "value": "a"}
        card.steps.pop()
        save_card(card, path)
        checked = check_card(path)
        assert checked.errors == []
        assert any(
            "names an element and gives a locator" in w for w in checked.warnings
        )


class TestOnThePages:
    def test_which_elements_show(self) -> None:
        every = [BUTTON, FIELD]
        assert panel.shown(every) == every
        assert panel.shown(every, COMMON) == [BUTTON]
        assert panel.shown(every, "android") == [FIELD]
        assert panel.shown(every, "ios") == []
        assert panel.shown(every, words="SEARCHBOX records") == [FIELD]
        assert panel.shown(every, words="search") == every
        assert panel.shown(every, "web", "button") == []

    def test_how_much_an_element_is_used(self) -> None:
        cards = [
            Card(
                name="One",
                steps=[
                    _step("action", "a", element="search_button"),
                    _step("action", "b", locator={"strategy": "css", "value": "a"}),
                ],
            ),
            Card(name="Two", steps=[_step("assert", "c", element="search_button")]),
        ]
        counted = panel.used_by(
            [*(CardLoad(card=card) for card in cards), CardLoad(error="x")]
        )
        assert counted["search_button"] == 2 and counted["search_field"] == 0
        assert panel.usage(0) == "No step uses it yet"
        assert (
            panel.usage(1) == "Used by 1 step" and panel.usage(2) == "Used by 2 steps"
        )

    def test_a_filled_in_form_is_an_element(self) -> None:
        made = panel.read_form(
            " basket ",
            " The basket ",
            {
                COMMON: "{strategy: label, value: Basket}",
                "web": "",
                "ios": "{strategy: css, value: a}",
            },
        )
        assert made == Element(
            "basket",
            "The basket",
            {COMMON: [_by("label", "Basket")], "ios": [_by("css", "a")]},
        )
        with pytest.raises(ValueError, match="Android: Line 1 is no locator"):
            panel.read_form("basket", "", {"android": "nonsense"})

    def test_a_picked_element_is_saved_for_its_platform_or_for_all(
        self, tmp_path: Path
    ) -> None:
        library = _library(tmp_path)
        found = [
            _by("test_id", "search_button"),
            _by("role", "button", name="Search"),
            _by("xpath", "/hierarchy/android.widget.Button[1]"),
        ]
        assert panel.suggested_name("button", "Search") == "search_button"
        assert panel.suggested_name("button", "3 records") == "element_3_records_button"
        assert panel.shared(found) == found[:2]
        own, was = panel.picked_element(
            library, "search_button", "The button", "android", found
        )
        assert own is not None and was == "" and own.locators == {"android": found}
        assert library.save(own, was) == ""
        # Saved again as common: the same element gets that place too, and
        # only what means the same on every platform.
        both, was = panel.picked_element(library, "search_button", "", COMMON, found)
        assert both is not None and was == "search_button"
        assert both.locators == {"android": found, COMMON: found[:2]}
        assert both.about == "The button" and library.save(both, was) == ""
        only_path, problem = panel.picked_element(library, "row", "", COMMON, found[2:])
        assert only_path is None and "of this platform only" in problem
        nothing, problem = panel.picked_element(library, "row", "", "android", [])
        assert nothing is None and problem == "No locator finds this element alone."

    def test_which_part_of_the_locators_page_shows_first(self) -> None:
        assert first_tab("", 0) == SAVED and first_tab("", 2) == REPAIRS
        assert first_tab("saved", 2) == SAVED and first_tab("repairs", 0) == REPAIRS
        assert first_tab("nonsense", 0) == SAVED
