"""Secrets in a real run: typed into the page, absent from everything kept."""

import json
from typing import Any

from conftest import FakeLlm, ref_of
from test_free_cards import step

from sentinel.cards import dump_card
from sentinel.compiler.compiler import Compiler
from sentinel.config import Settings
from sentinel.engine.driver import PlaywrightDriver
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.models import Card, CardKind, Step, StepType
from sentinel.results import Status
from sentinel.secrets import MASK, Discreet

SEARCH = {"strategy": "placeholder", "value": "Search records"}
# "Train" finds one record, so a run shows the value really reached the page.
SECRETS = {"word": "Train"}


def _card(site_url: str, *checks: Step, **fields: Any) -> Card:
    fill = {"verb": "fill", "value": "{{word}}", "submit": True, "locator": SEARCH}
    steps = [
        Step(type=StepType.NAVIGATE, text="open the shop"),
        Step(type=StepType.ACTION, text="search for {{word}}", options=fill),
        *checks,
    ]
    secrets = {"word": "SHOP_WORD"}
    return Card(
        id="shop", name="Shop", start_url=site_url, steps=steps, secrets=secrets
    ).model_copy(update=fields)


def _check(text: str, **options: Any) -> Step:
    return Step(type=StepType.ASSERT, text=text, options=options)


def _run(
    card: Card, driver: PlaywrightDriver, settings: Settings, **options: Any
) -> tuple[Any, list[dict[str, Any]]]:
    events: list[dict[str, Any]] = []
    chosen = RunOptions(timeout_ms=1500, secrets=SECRETS, **options)
    runner = CardRunner(driver, Compiler(settings, None), chosen, events.append)
    return runner.run(card), events


class TestARun:
    def test_the_value_is_typed_and_never_reported(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        one = _check(
            "one record is listed",
            check="count",
            expected="1",
            locator={"strategy": "css", "value": ".record"},
        )
        card = _card(site_url, one)
        result, events = _run(card, driver, settings)
        assert result.passed, [item.message for item in result.steps]
        assert result.steps[1].text == f"search for {MASK}"
        assert "Train" not in json.dumps(result.to_dict())
        assert "Train" not in json.dumps(events)
        # The card still holds the name, not the value.
        assert "Train" not in dump_card(card) and "{{word}}" in dump_card(card)

    def test_a_failed_check_does_not_quote_the_value(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        wrong = _check("the title has {{word}}", check="title", expected="{{word}}")
        result, events = _run(_card(site_url, wrong), driver, settings)
        failed = result.steps[2]
        assert failed.status is Status.FAILED and MASK in failed.message
        assert "Record Shop" in failed.message
        assert "Train" not in json.dumps(result.to_dict())
        assert "Train" not in json.dumps(events)

    def test_a_leftover_data_column_is_not_used(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        one = _check(
            "one record is listed",
            check="count",
            expected="1",
            locator={"strategy": "css", "value": ".record"},
        )
        card = _card(site_url, one, data=[{"word": "Box"}])  # "Box" finds seven
        result, _ = _run(card, driver, settings)
        assert result.passed, [item.message for item in result.steps]

    def test_without_a_value_the_name_is_all_there_is(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        none = _check(
            "nothing is listed",
            check="count",
            expected="0",
            locator={"strategy": "css", "value": ".record"},
        )
        runner = CardRunner(
            driver, Compiler(settings, None), RunOptions(timeout_ms=1500)
        )
        result = runner.run(_card(site_url, none))
        assert result.passed and result.steps[1].text == "search for {{word}}"


class TestClaude:
    def test_a_free_card_is_explored_without_claude_seeing_the_value(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        def fill(prompt: str) -> dict[str, Any]:
            return step(
                "action",
                "type {{word}} into the search field and press Enter",
                verb="fill",
                ref=ref_of(prompt, 'placeholder="Search records"'),
                value="{{word}}",
                submit=True,
                description="Search field",
            )

        found = step(
            "assert",
            "one record is listed",
            check="count",
            locator={"strategy": "css", "value": ".record", "name": None},
            expected="1",
        )
        queue = [fill, found]

        def reply(prompt: str) -> dict[str, Any]:
            if not queue:
                return step("done")
            item = queue.pop(0)
            return item(prompt) if callable(item) else item

        llm = FakeLlm(reply)
        card = Card(
            id="free",
            name="Free",
            kind=CardKind.FREE,
            description="Search for {{word}}. One record must be listed.",
            start_url=site_url,
            secrets={"word": "SHOP_WORD"},
        )
        options = RunOptions(allow_ai=True, timeout_ms=1500, secrets=SECRETS)
        compiler = Compiler(settings, Discreet(llm, SECRETS))
        result = CardRunner(driver, compiler, options).run(card)
        assert result.passed, [item.message for item in result.steps]
        assert not card.plan_stale() and len(llm.prompts) == 3
        # After the search the page shows what was typed: Claude gets dots.
        assert "{{word}}" in llm.prompts[0]
        assert MASK in llm.prompts[1]
        assert not any("Train" in prompt for prompt in llm.prompts)
        assert "Train" not in dump_card(card) and "{{word}}" in dump_card(card)
        assert "Train" not in json.dumps(result.to_dict())

        # The steps replay with the value read again, and with no Claude.
        replay = CardRunner(
            driver,
            Compiler(settings, None),
            RunOptions(timeout_ms=1500, secrets=SECRETS),
        )
        assert replay.run(card).passed
