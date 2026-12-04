"""How long a step took to find its element: noted by a run, summed up after."""

from pathlib import Path
from typing import Any

from android_fake import PACKAGE, FakeShop

from sentinel.compiler.compiler import Compiler
from sentinel.config import Settings
from sentinel.elements import COMMON, Element, ElementLibrary
from sentinel.engine.android import AndroidDriver
from sentinel.engine.executor import execute
from sentinel.engine.locators import resolve
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.locator_times import StepTimes, narrowed, step_times
from sentinel.models import (
    AppConfig,
    Card,
    CompiledAction,
    CompiledAssert,
    Locator,
    Step,
    StepType,
    Strategy,
    Target,
)
from sentinel.platforms import Platform
from sentinel.runs import RunRecord
from sentinel.ui.components.locator_speed import summary
from sentinel.ui.pages.locators import SPEED, first_tab


def _id(name: str) -> Locator:
    return Locator(strategy=Strategy.TEST_ID, value=name)


def _driver(shop: FakeShop) -> AndroidDriver:
    return AndroidDriver(shop, PACKAGE, pace=0)  # type: ignore[arg-type]


def _run(
    run_id: str, card: str, *steps: dict[str, Any], platform: str = "web"
) -> RunRecord:
    return RunRecord(
        run_id,
        card,
        card.title(),
        "passed",
        "",
        1,
        0,
        0,
        0.0,
        False,
        None,
        steps=list(steps),
        platform=platform,
    )


def _step(step_id: str, ms: float | None, **more: Any) -> dict[str, Any]:
    made = {"step_id": step_id, "text": f"step {step_id}", "status": "passed"}
    return made | {"found_ms": ms, "found_with": f"test_id={step_id}"} | more


class TestARun:
    def test_finding_an_element_is_timed(self) -> None:
        driver = _driver(FakeShop())
        found = resolve(driver, Target(primary=_id("search_button")), 400)
        assert found.found and found.took_ms >= 0
        # A fallback that found it is timed from the start of the looking.
        behind = Target(primary=_id("gone"), fallbacks=[_id("search_button")])
        later = resolve(driver, behind, 300)
        assert later.used_fallback and later.took_ms >= 100
        assert resolve(driver, Target(primary=_id("gone")), 100, False).took_ms == 0

    def test_a_step_knows_how_long_it_looked_and_what_found_it(self) -> None:
        driver = _driver(FakeShop())
        target = Target(primary=_id("search_button"))
        tapped = execute(driver, CompiledAction(verb="click", target=target), 400)
        assert tapped.found_ms is not None and tapped.found_ms >= 0
        assert tapped.found_with == "test_id=search_button"
        shown = execute(driver, CompiledAssert(check="visible", target=target), 400)
        assert shown.found_with == "test_id=search_button"
        gone = Target(primary=_id("gone"))
        missing = execute(driver, CompiledAction(verb="click", target=gone), 100)
        assert missing.found_ms is None and missing.found_with == ""
        # A key of the device looks for no element.
        key = execute(driver, CompiledAction(verb="press", value="back"), 100)
        assert key.passed and key.found_ms is None

    def test_the_result_of_a_run_carries_it(self, tmp_path: Path) -> None:
        settings = Settings(
            root=tmp_path, cards_dir=tmp_path / "cards", data_dir=tmp_path
        )
        ElementLibrary(settings.elements_path).save(
            Element("search_button", "", {COMMON: [_id("search_button")]})
        )
        card = Card(
            id="shop",
            name="Shop",
            platform=Platform.ANDROID,
            app=AppConfig(id=PACKAGE),
            steps=[
                Step(
                    type=StepType.ACTION,
                    text="search",
                    options={"element": "search_button"},
                ),
                Step(
                    type=StepType.ACTION,
                    text="go back",
                    options={"verb": "press", "value": "back"},
                ),
            ],
        )
        options = RunOptions(
            timeout_ms=400, screens={Platform.ANDROID: _driver(FakeShop())}
        )
        result = CardRunner(None, Compiler(settings, None), options).run(card)
        assert result.passed
        named, key = (step.to_dict() for step in result.steps)
        assert named["element"] == "search_button" and named["found_ms"] is not None
        assert named["found_with"] == "test_id=search_button"
        assert key["found_ms"] is None and key["element"] == ""


class TestSummedUp:
    def test_the_times_of_a_step_over_its_runs(self) -> None:
        runs = [
            _run("r3", "shop", _step("a", 30.0), _step("b", 4.0, element="basket")),
            _run("r2", "shop", _step("a", 10.0), _step("b", 2.0, status="failed")),
            _run(
                "r1",
                "shop",
                _step("a", 500.0),
                _step("c", None),
                _step("d", 9.0, auto=True),
            ),
            _run(
                "r0", "phone", _step("a", 7.0, platform="android"), platform="android"
            ),
        ]
        found = step_times(runs)
        # The slowest step first; a step is told from another by its card too.
        assert [(e.card_id, e.step_id) for e in found] == [
            ("shop", "a"),
            ("phone", "a"),
            ("shop", "b"),
        ]
        slow = found[0]
        assert slow.times == [30.0, 10.0, 500.0] and slow.runs == 3
        assert (slow.usual, slow.slowest, slow.latest) == (30.0, 500.0, 30.0)
        assert slow.locator == "test_id=a" and slow.platform == "web"
        assert found[1].platform == "android"
        # Only a run in which the step found its element counts.
        assert found[2].times == [4.0] and found[2].element == "basket"

    def test_which_steps_show(self) -> None:
        entries = [
            StepTimes("shop", "Shop", "a", "search", "web", "css=#q", times=[5.0]),
            StepTimes(
                "phone",
                "Phone",
                "b",
                "open basket",
                "android",
                "test_id=basket",
                element="basket_button",
                times=[2.0, 3.0],
            ),
        ]
        assert narrowed(entries) == entries
        assert narrowed(entries, "android") == entries[1:]
        assert narrowed(entries, "ios") == []
        assert narrowed(entries, words="BASKET_button") == entries[1:]
        assert narrowed(entries, "web", "shop #q") == entries[:1]
        assert summary(entries) == "2 steps, timed 3 times"
        assert summary(entries[:1]) == "1 step, timed 1 time" and summary([]) == ""
        assert StepTimes("c", "C", "s", "", "web", "").usual == 0.0

    def test_the_speed_part_of_the_page_can_be_asked_for(self) -> None:
        assert first_tab("speed", 3) == SPEED
