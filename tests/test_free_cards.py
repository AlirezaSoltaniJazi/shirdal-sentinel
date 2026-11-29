"""Free description cards: Claude works out the steps once, then they replay."""

import socket
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

from conftest import FakeLlm, ref_of

from sentinel.cards import load_card, save_card
from sentinel.check import check_card
from sentinel.cli import free_port, port_is_free
from sentinel.compiler.compiler import Compiler
from sentinel.config import Settings
from sentinel.engine.driver import PlaywrightDriver
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.models import Card, CardKind, StepType
from sentinel.results import Status

Answer = Callable[[str], dict[str, Any]]
AI = RunOptions(allow_ai=True, timeout_ms=1500)
DESCRIPTION = (
    "Search for Box. The first five record titles must contain box, and the page "
    "header must have a background image. Finish with an accessibility check."
)


def step(kind: str, text: str = "", **fields: Any) -> dict[str, Any]:
    """A complete explorer answer with every unused field empty."""
    base: dict[str, Any] = {"kind": kind, "text": text, "error": None, "url": None}
    base |= {"verb": None, "ref": None, "value": None, "submit": False, "check": None}
    base |= {"locator": None, "expected": None, "name": None, "match": None}
    base |= {"first": None, "ignore_case": True, "negate": False, "description": ""}
    return {**base, **fields}


def script(*answers: Answer | dict[str, Any]) -> FakeLlm:
    """A fake Claude that gives the listed answers in order, then says done."""
    queue = list(answers)

    def reply(prompt: str) -> dict[str, Any]:
        if not queue:
            return step("done")
        item = queue.pop(0)
        return item(prompt) if callable(item) else item

    return FakeLlm(reply)


def fill_search(prompt: str) -> dict[str, Any]:
    return step(
        "action",
        "type Box into the search field and press Enter",
        verb="fill",
        ref=ref_of(prompt, 'placeholder="Search records"'),
        value="Box",
        submit=True,
        description="Search field",
    )


TITLES = step(
    "assert",
    "the first 5 record titles contain box",
    check="each_text",
    locator={"strategy": "role", "value": "heading", "name": None, "level": 3},
    expected="box",
    first=5,
)


def hero(prompt: str) -> dict[str, Any]:
    return step(
        "assert",
        "the page header has a background image",
        check="background_image",
        ref=ref_of(prompt, "testid=hero"),
    )


def free_card(site_url: str, description: str = DESCRIPTION) -> Card:
    return Card(
        id="free",
        name="Free card",
        kind=CardKind.FREE,
        description=description,
        start_url=site_url,
    )


def explore(
    card: Card, llm: FakeLlm, driver: PlaywrightDriver, settings: Settings
) -> tuple[CardRunner, Any]:
    runner = CardRunner(driver, Compiler(settings, llm), AI)
    return runner, runner.run(card)


class TestExploring:
    def test_description_becomes_steps_that_replay_for_free(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = free_card(site_url)
        assert card.plan_stale() and card.ai_steps_pending() == 1
        llm = script(
            fill_search, TITLES, hero, step("accessibility", "no serious problems")
        )
        runner, result = explore(card, llm, driver, settings)
        assert result.passed, [item.message for item in result.steps]
        assert [item.type for item in card.steps] == [
            StepType.NAVIGATE,
            StepType.ACTION,
            StepType.ASSERT,
            StepType.ASSERT,
            StepType.ACCESSIBILITY,
        ]
        assert card.steps[1].text == "type Box into the search field and press Enter"
        assert not card.plan_stale() and card.ai_steps_pending() == 0
        assert runner.card_changed and len(llm.prompts) == 5  # four steps and "done"
        assert result.input_tokens == 500 and result.steps[0].input_tokens == 0
        assert "1. navigate: open" in llm.prompts[1]
        assert "2. action: type Box" in llm.prompts[2]

        replay = CardRunner(
            driver, Compiler(settings, None), RunOptions(timeout_ms=1500)
        )
        again = replay.run(card)
        assert again.passed and again.input_tokens == 0 and not replay.card_changed
        assert len(llm.prompts) == 5

    def test_saved_card_round_trips(
        self,
        driver: PlaywrightDriver,
        site_url: str,
        settings: Settings,
        tmp_path: Path,
    ) -> None:
        card = free_card(site_url, "Search for Box.")
        explore(card, script(fill_search), driver, settings)
        path = tmp_path / "free.card.yaml"
        save_card(card, path)
        loaded = load_card(path).card
        assert loaded is not None and loaded.kind is CardKind.FREE
        assert not loaded.plan_stale() and len(loaded.steps) == 2
        assert check_card(path).success and not check_card(path).warnings

    def test_needs_permission_to_use_claude(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = free_card(site_url)
        llm = script(fill_search)
        result = CardRunner(driver, Compiler(settings, llm), RunOptions()).run(card)
        assert result.status is Status.ERROR and "needs compiling" in (
            result.error or ""
        )
        assert not llm.prompts and not card.steps

    def test_editing_the_description_makes_it_stale_again(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = free_card(site_url, "Search for Box.")
        explore(card, script(fill_search), driver, settings)
        assert not card.plan_stale()
        card.description = "Search for Train."
        assert card.plan_stale() and card.ai_steps_pending() == 1

    def test_failed_check_is_recorded_and_the_rest_still_runs(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        wrong_title = step(
            "assert", "the title is Bakery", check="title", expected="Bakery"
        )
        card = free_card(site_url, "The title is Bakery and the header has an image.")
        _, result = explore(card, script(wrong_title, hero), driver, settings)
        assert [item.status for item in result.steps] == [
            Status.PASSED,
            Status.FAILED,
            Status.PASSED,
        ]
        assert result.status is Status.FAILED
        assert (
            not card.plan_stale()
        )  # the plan is complete, so replays keep failing here

    def test_failed_action_leaves_the_card_uncompiled(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        def impossible(prompt: str) -> dict[str, Any]:
            return step(
                "action",
                "choose Jazz in the search button",
                verb="select",
                ref=ref_of(prompt, 'button "Search"'),
                value="Jazz",
            )

        card = free_card(site_url)
        llm = script(impossible, TITLES)
        _, result = explore(card, llm, driver, settings)
        assert result.steps[-1].status is Status.FAILED and len(llm.prompts) == 1
        assert card.plan_stale() and len(card.steps) == 2

    def test_claude_can_give_up_with_a_reason(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = free_card(site_url, "Log in as admin.")
        stuck = step("fail", "log in", error="There is no login form on this page")
        _, result = explore(card, script(stuck), driver, settings)
        assert result.status is Status.ERROR and card.plan_stale()
        assert "no login form" in result.steps[-1].message

    def test_rejected_answer_gets_feedback_then_a_limit(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        ghost = step("action", "click the ghost", verb="click", ref="e999")
        card = free_card(site_url, "Search for Box.")
        llm = script(ghost, fill_search)
        _, result = explore(card, llm, driver, settings)
        assert result.passed and "rejected" in llm.prompts[1]

        card = free_card(site_url, "Click the ghost.")
        _, result = explore(card, script(ghost, ghost, fill_search), driver, settings)
        assert result.status is Status.ERROR and card.plan_stale()
        assert "did not hold on the page" in result.steps[-1].message

    def test_step_limit_stops_a_runaway(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        limited = replace(
            settings, claude=replace(settings.claude, explore_max_steps=3)
        )
        visible = step(
            "assert", "the header is visible", check="title", expected="Record"
        )
        llm = FakeLlm(lambda prompt: visible)
        card = free_card(site_url, "Keep checking forever.")
        result = CardRunner(driver, Compiler(limited, llm), AI).run(card)
        assert len(card.steps) == 3 and card.plan_stale()
        assert "Stopped after 3 steps" in result.steps[-1].message

    def test_navigation_to_another_page(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        other = step(
            "navigate", "open the accessible page", url=f"{site_url}/a11y-good.html"
        )
        title = step(
            "assert", "the title is right", check="title", expected="Accessible page"
        )
        card = free_card(site_url, "Open the accessible page and check its title.")
        _, result = explore(card, script(other, title), driver, settings)
        assert result.passed and card.steps[1].type is StepType.NAVIGATE
        replay = CardRunner(
            driver, Compiler(settings, None), RunOptions(timeout_ms=1500)
        )
        assert replay.run(card).passed


class TestFreeCardChecks:
    def test_empty_description_is_an_error(self, tmp_path: Path) -> None:
        path = tmp_path / "free.card.yaml"
        save_card(Card(name="Empty", kind=CardKind.FREE), path)
        assert "needs a description" in check_card(path).errors[0]

    def test_uncompiled_description_is_a_warning(self, tmp_path: Path) -> None:
        path = tmp_path / "free.card.yaml"
        save_card(Card(name="New", kind=CardKind.FREE, description="Search."), path)
        result = check_card(path)
        assert result.success and "not compiled" in result.warnings[0]


class TestFreePort:
    def test_wanted_port_is_kept_when_free(self) -> None:
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        assert free_port("127.0.0.1", port) == port

    def test_next_free_port_is_used_when_taken(self) -> None:
        with socket.socket() as taken:
            taken.bind(("127.0.0.1", 0))
            taken.listen()
            port = taken.getsockname()[1]
            found = free_port("127.0.0.1", port)
            assert found is not None and found > port
            assert free_port("127.0.0.1", port, attempts=1) is None

    def test_listener_on_all_addresses_counts_as_taken(self) -> None:
        # How Docker publishes a port: bound to every address, not to 127.0.0.1.
        for family, address in ((socket.AF_INET, "0.0.0.0"), (socket.AF_INET6, "::")):
            try:
                taken = socket.socket(family, socket.SOCK_STREAM)
                taken.bind((address, 0))
            except OSError:
                continue  # no IPv6 on this machine
            with taken:
                taken.listen()
                port = taken.getsockname()[1]
                assert not port_is_free("127.0.0.1", port), address
                assert not port_is_free("localhost", port), address
