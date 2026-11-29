"""Pages that keep their content inside an iframe, and the wait action."""

import time
from typing import Any

from conftest import FakeLlm, ref_of
from test_free_cards import TITLES, explore, fill_search, free_card, script, step

from sentinel.cards import dump_card, load_card, save_card
from sentinel.compiler.compiler import Compiler
from sentinel.config import Settings
from sentinel.engine.driver import MAX_WAIT_S, PlaywrightDriver, wait_seconds
from sentinel.engine.executor import execute
from sentinel.engine.locators import build_target
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.models import (
    Card,
    CompiledAction,
    CompiledAssert,
    Check,
    Locator,
    Step,
    StepType,
    Strategy,
    Target,
    Verb,
)
from sentinel.results import Status

FRAME = ["#shop-frame"]


def embedded(site_url: str) -> str:
    """The demo shop shown through a full-page iframe."""
    return f"{site_url}/embedded.html"


class TestOutline:
    def test_frame_content_is_listed_under_the_iframe(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(embedded(site_url))
        snapshot = driver.snapshot(20000)
        lines = snapshot.text.splitlines()
        assert lines[0] == 'e1 iframe "Record shop" #shop-frame'
        assert snapshot.title == "Record Shop, embedded"
        search = next(line for line in lines if 'placeholder="Search records"' in line)
        assert search.startswith("  ")  # nested under the iframe line
        refs = [line.split()[0] for line in lines]
        assert len(refs) == len(set(refs)) == snapshot.count

    def test_limit_covers_the_frames_too(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(embedded(site_url))
        snapshot = driver.snapshot(300)
        assert snapshot.truncated and len(snapshot.text) < 700
        assert snapshot.text.splitlines()[-1].startswith("… outline cut short")

    def test_refs_are_removed_inside_frames(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(embedded(site_url))
        driver.snapshot(20000)
        tagged = Locator(
            strategy=Strategy.CSS, value="[data-sentinel-ref]", frame=FRAME
        )
        assert driver.count(tagged) > 5
        driver.clear_refs()
        assert driver.count(tagged) == 0

    def test_frame_without_id_or_title_is_found_by_its_position(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        driver.goto(embedded(site_url))
        driver.page.evaluate(
            "() => { const f = document.querySelector('iframe');"
            " f.removeAttribute('id'); f.removeAttribute('title'); }"
        )
        ref = ref_of(driver.snapshot(20000).text, 'button "Search"')
        built = build_target(driver, ref, settings.locator_order)
        assert built.target is not None
        assert built.target.primary.frame == ["body > iframe"]


class TestTargetsInFrames:
    def test_locators_remember_their_frame(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        driver.goto(embedded(site_url))
        ref = ref_of(driver.snapshot(20000).text, 'placeholder="Search records"')
        assert driver.frame_path(ref) == FRAME
        built = build_target(driver, ref, settings.locator_order)
        assert built.target is not None
        assert built.target.primary == Locator(
            strategy=Strategy.ROLE,
            value="searchbox",
            name="Search records",
            frame=FRAME,
        )
        assert built.target.fallbacks
        assert all(item.frame == FRAME for item in built.target.fallbacks)
        assert "in frame #shop-frame" in built.target.primary.describe()
        # Without the frame the same locator finds nothing on the outer page.
        outside = built.target.primary.model_copy(update={"frame": []})
        assert driver.count(outside) == 0

    def test_group_locator_is_placed_in_the_frame_where_it_matches(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(embedded(site_url))
        driver.snapshot(20000)
        buttons = Locator(strategy=Strategy.ROLE, value="button", name="Search")
        assert driver.place(buttons).frame == FRAME
        nowhere = Locator(strategy=Strategy.CSS, value=".no-such-thing")
        assert driver.place(nowhere) == nowhere

    def test_actions_and_checks_work_inside_a_frame(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(embedded(site_url))
        box = Locator(
            strategy=Strategy.PLACEHOLDER, value="Search records", frame=FRAME
        )
        typed = execute(
            driver,
            CompiledAction(
                verb=Verb.FILL, target=Target(primary=box), value="box", submit=True
            ),
            2000,
        )
        assert typed.status is Status.PASSED, typed.message
        titles = Locator(strategy=Strategy.CSS, value=".record-title", frame=FRAME)
        checked = execute(
            driver,
            CompiledAssert(
                check=Check.EACH_TEXT, target=Target(primary=titles), expected="box"
            ),
            2000,
        )
        assert checked.status is Status.PASSED, checked.message

    def test_frame_survives_saving_and_loading_a_card(self, tmp_path: Any) -> None:
        card = Card(name="Framed")
        target = Target(
            primary=Locator(strategy=Strategy.CSS, value=".record", frame=FRAME)
        )
        card.steps.append(step_with(CompiledAssert(check=Check.VISIBLE, target=target)))
        assert "frame:" in dump_card(card)
        save_card(card, tmp_path / "framed.card.yaml")
        loaded = load_card(tmp_path / "framed.card.yaml").card
        assert loaded is not None and loaded.steps[0].compiled == card.steps[0].compiled
        plain = Card(name="Plain")
        plain.steps.append(
            step_with(
                CompiledAssert(
                    check=Check.VISIBLE,
                    target=Target(primary=Locator(strategy=Strategy.CSS, value="a")),
                )
            )
        )
        assert "frame" not in dump_card(plain)


def step_with(compiled: CompiledAssert) -> Any:
    from sentinel.models import Step, StepType

    return Step(type=StepType.ASSERT, text="check", compiled=compiled)


class TestFreeCardOnAFramedPage:
    def test_description_is_followed_inside_the_frame_and_replays(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = free_card(embedded(site_url))
        llm = script(fill_search, TITLES)
        runner, result = explore(card, llm, driver, settings)
        assert result.passed, [item.message for item in result.steps]
        assert "iframe" in llm.prompts[0]
        fill, titles = card.steps[1].compiled, card.steps[2].compiled
        assert isinstance(fill, CompiledAction) and fill.target is not None
        assert fill.target.primary.frame == FRAME
        assert isinstance(titles, CompiledAssert) and titles.target is not None
        assert titles.target.primary.frame == FRAME  # placed automatically
        assert runner.card_changed and not card.plan_stale()

        silent = FakeLlm(lambda prompt: {})
        replay = CardRunner(driver, Compiler(settings, silent), RunOptions()).run(card)
        assert replay.passed and silent.prompts == []


class TestWait:
    def test_wait_pauses_for_the_given_seconds(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(site_url)
        started = time.monotonic()
        outcome = execute(driver, CompiledAction(verb=Verb.WAIT, value="0.4"), 2000)
        assert outcome.status is Status.PASSED
        assert time.monotonic() - started >= 0.4

    def test_seconds_are_read_safely(self) -> None:
        assert wait_seconds("10") == 10
        assert wait_seconds(" 2.5 ") == 2.5
        assert wait_seconds("soon") == 0 and wait_seconds(None) == 0
        assert wait_seconds("-3") == 0
        assert wait_seconds("99999") == MAX_WAIT_S

    def test_free_card_can_wait(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = free_card(site_url, "Wait for half a second.")
        wait = step("action", "wait 0.5 seconds", verb="wait", value="0.5")
        _, result = explore(card, script(wait), driver, settings)
        assert result.passed, [item.message for item in result.steps]
        compiled = card.steps[1].compiled
        assert isinstance(compiled, CompiledAction)
        assert (compiled.verb, compiled.value, compiled.target) == (
            Verb.WAIT,
            "0.5",
            None,
        )

    def test_hand_written_wait_needs_no_claude(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        options = {"verb": "wait", "value": "0.2"}
        card = Card(
            name="Pause",
            start_url=site_url,
            steps=[
                Step(type=StepType.NAVIGATE, text="open the shop"),
                Step(type=StepType.ACTION, text="wait a moment", options=options),
            ],
        )
        assert not card.steps[1].needs_ai()
        result = CardRunner(driver, Compiler(settings, None), RunOptions()).run(card)
        assert result.passed, [item.message for item in result.steps]

    def test_wait_without_a_number_is_rejected(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = free_card(site_url, "Wait a bit.")
        bad = step("action", "wait a bit", verb="wait", value="a bit")
        _, result = explore(card, script(bad, bad), driver, settings)
        assert not result.passed
        assert "number of seconds" in (result.steps[-1].message or "")
