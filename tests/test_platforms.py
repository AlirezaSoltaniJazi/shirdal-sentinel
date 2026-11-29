"""Platforms: a card's home, a step's own, and what is not built yet."""

from pathlib import Path
from typing import Any

import pytest
import yaml

from sentinel.cards import CardLoad, dump_card, load_card, save_card
from sentinel.check import check_card
from sentinel.compiler.compiler import Compiler
from sentinel.config import Settings
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.models import Card, Step, StepType
from sentinel.platforms import PLATFORMS, Platform, available, is_available, not_built
from sentinel.results import CardResult
from sentinel.runs import RunStore
from sentinel.ui.board_tabs import (
    cards_of_platform,
    platform_choices,
    platform_from,
    platform_of,
)


def _step(text: str = "open the shop", **fields: Any) -> Step:
    return Step(type=StepType.NAVIGATE, text=text, **fields)


def _load(name: str, platform: Platform | None) -> CardLoad:
    if platform is None:
        return CardLoad(error=f"{name} cannot be read")
    return CardLoad(card=Card(id=name, name=name, platform=platform))


def _names(loads: list[CardLoad]) -> list[str]:
    return [load.card.id if load.card else str(load.error) for load in loads]


class TestThePlatforms:
    def test_web_can_run_and_the_others_are_announced(self) -> None:
        assert list(PLATFORMS) == [
            Platform.WEB,
            Platform.API,
            Platform.ANDROID,
            Platform.IOS,
        ]
        assert available() == [Platform.WEB]
        assert not any(
            map(is_available, (Platform.API, Platform.ANDROID, Platform.IOS))
        )
        assert not_built(Platform.API) == (
            "API cards are under development and will be added soon: "
            "this card did not run."
        )
        assert "this step will not run" in not_built(Platform.IOS, "step", ran=False)


class TestCards:
    def test_a_card_is_a_web_card_unless_it_says_otherwise(self) -> None:
        old = Card.model_validate(yaml.safe_load("name: Shop\nsteps: []\n"))
        assert old.platform is Platform.WEB
        # A card written before platforms existed is saved as it was.
        assert "platform" not in dump_card(old)
        api = Card.model_validate(yaml.safe_load("name: Orders\nplatform: api\n"))
        assert api.platform is Platform.API and "platform: api" in dump_card(api)
        with pytest.raises(ValueError):
            Card(name="A", platform="windows")  # type: ignore[arg-type]

    def test_a_step_can_run_on_another_platform(self, tmp_path: Path) -> None:
        card = Card(
            name="Token, then the page",
            steps=[_step("get a token", platform=Platform.API), _step()],
        )
        assert [card.platform_of(step) for step in card.steps] == [
            Platform.API,
            Platform.WEB,
        ]
        assert card.platforms() == [Platform.WEB, Platform.API]
        path = tmp_path / "mixed.card.yaml"
        save_card(card, path)
        text = path.read_text(encoding="utf-8")
        assert text.count("platform: api") == 1  # on the step, not on the card
        loaded = load_card(path).card
        assert loaded is not None and loaded.steps[0].platform is Platform.API
        assert loaded.steps[1].platform is None

    def test_naming_a_platform_does_not_make_older_steps_stale(self) -> None:
        plain = _step()
        before = plain.source_hash()
        assert _step().source_hash() == before
        assert _step(platform=Platform.API).source_hash() != before

    def test_the_check_says_what_will_not_run(self, tmp_path: Path) -> None:
        card = Card(
            name="Mixed",
            steps=[_step(), _step("get a token", platform=Platform.API)],
        )
        path = tmp_path / "mixed.card.yaml"
        save_card(card, path)
        result = check_card(path)
        assert result.success
        assert not_built(Platform.API, "step", ran=False) in result.warnings
        save_card(Card(name="App", platform=Platform.IOS, steps=[_step()]), path)
        assert not_built(Platform.IOS, "card", ran=False) in check_card(path).warnings


class TestRuns:
    def test_a_card_of_a_platform_that_is_not_built_does_not_run(
        self, settings: Settings
    ) -> None:
        events: list[dict[str, Any]] = []
        runner = CardRunner(
            None,  # type: ignore[arg-type]  # no browser is needed, or touched
            Compiler(settings, None),
            RunOptions(),
            events.append,
        )
        result = runner.run(Card(id="orders", name="Orders", platform=Platform.API))
        assert not result.passed and result.error == not_built(Platform.API)
        assert result.platform == "api" and not result.steps
        assert [event["event"] for event in events] == ["card_finished"]

    def test_the_run_history_keeps_the_platform(self, tmp_path: Path) -> None:
        store = RunStore(tmp_path / "runs.db")
        store.save("one", CardResult(card_id="shop", name="Shop"))
        store.save("two", CardResult(card_id="orders", name="Orders", platform="api"))
        one, two = store.get("one"), store.get("two")
        assert one is not None and two is not None
        assert (one.platform, two.platform) == ("web", "api")


class TestTheBoard:
    def test_every_card_is_listed_in_its_section(self) -> None:
        loads = [
            _load("shop", Platform.WEB),
            _load("orders", Platform.API),
            _load("cart", Platform.WEB),
            _load("broken", None),
        ]
        # A file that cannot be read stays with the web cards, where it was.
        assert _names(cards_of_platform(loads, Platform.WEB)) == [
            "shop",
            "cart",
            "broken cannot be read",
        ]
        assert platform_of(loads[3]) is Platform.WEB
        assert len(cards_of_platform(loads, Platform.API)) == 1
        assert cards_of_platform(loads, Platform.IOS) == []

    def test_the_sections_say_what_is_ready(self) -> None:
        loads = [_load("shop", Platform.WEB), _load("cart", Platform.WEB)]
        assert platform_choices(loads) == {
            "web": "Web (2)",
            "api": "API · soon",
            "android": "Android · soon",
            "ios": "iOS · soon",
        }

    def test_the_section_last_looked_at(self) -> None:
        assert platform_from("api") is Platform.API
        assert platform_from(None) is Platform.WEB
        assert platform_from("windows") is Platform.WEB
