"""Platforms: a card's home, a step's own, and what is not built yet."""

from dataclasses import replace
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
    new_card_platform,
    platform_buttons,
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


@pytest.fixture
def soon(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make iOS a platform that is still under development.

    All four platforms are built. What a platform that is not built does is
    kept, for the next one, and is tested by taking one back.
    """
    unbuilt = replace(PLATFORMS[Platform.IOS], available=False)
    monkeypatch.setitem(PLATFORMS, Platform.IOS, unbuilt)


class TestThePlatforms:
    def test_every_platform_can_run(self) -> None:
        assert list(PLATFORMS) == [
            Platform.WEB,
            Platform.API,
            Platform.ANDROID,
            Platform.IOS,
        ]
        assert available() == list(PLATFORMS)

    @pytest.mark.usefixtures("soon")
    def test_a_platform_that_is_not_built_is_announced(self) -> None:
        assert available() == [Platform.WEB, Platform.API, Platform.ANDROID]
        assert not is_available(Platform.IOS)
        assert not_built(Platform.IOS) == (
            "iOS cards are under development and will be added soon: "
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
            name="The app, then the page",
            steps=[_step("open the app", platform=Platform.IOS), _step()],
        )
        assert [card.platform_of(step) for step in card.steps] == [
            Platform.IOS,
            Platform.WEB,
        ]
        assert card.platforms() == [Platform.WEB, Platform.IOS]
        path = tmp_path / "mixed.card.yaml"
        save_card(card, path)
        text = path.read_text(encoding="utf-8")
        assert text.count("platform: ios") == 1  # on the step, not on the card
        loaded = load_card(path).card
        assert loaded is not None and loaded.steps[0].platform is Platform.IOS
        assert loaded.steps[1].platform is None

    def test_a_request_runs_on_the_api_in_any_card(self) -> None:
        request = Step(type=StepType.REQUEST, text="GET /api/records")
        check = Step(type=StepType.ASSERT, options={"check": "status"})
        page = Step(type=StepType.ASSERT, text="the title is right")
        card = Card(name="Shop", steps=[_step(), request, check, page])
        assert [card.platform_of(step) for step in card.steps] == [
            Platform.WEB,
            Platform.API,
            Platform.API,
            Platform.WEB,
        ]
        # Naming another platform does not move a request off the API.
        request.platform = Platform.WEB
        assert card.platform_of(request) is Platform.API
        # Only a step in a browser is compiled by Claude.
        assert [card.needs_ai(step) for step in card.steps] == [False] * 3 + [True]
        orders = Card(name="Orders", platform=Platform.API, steps=[page])
        assert not orders.needs_ai(page) and orders.ai_steps_pending() == 0

    def test_naming_a_platform_does_not_make_older_steps_stale(self) -> None:
        plain = _step()
        before = plain.source_hash()
        assert _step().source_hash() == before
        assert _step(platform=Platform.API).source_hash() != before

    @pytest.mark.usefixtures("soon")
    def test_the_check_says_what_will_not_run(self, tmp_path: Path) -> None:
        card = Card(
            name="Mixed",
            steps=[_step(), _step("open the app", platform=Platform.IOS)],
        )
        path = tmp_path / "mixed.card.yaml"
        save_card(card, path)
        result = check_card(path)
        assert result.success
        assert not_built(Platform.IOS, "step", ran=False) in result.warnings
        save_card(Card(name="App", platform=Platform.IOS, steps=[_step()]), path)
        assert not_built(Platform.IOS, "card", ran=False) in check_card(path).warnings


class TestRuns:
    @pytest.mark.usefixtures("soon")
    def test_a_step_of_a_platform_that_is_not_built_stops_its_row(
        self, settings: Settings, site_url: str
    ) -> None:
        request = Step(type=StepType.REQUEST, text="GET /api/records")
        card = Card(
            id="mixed",
            name="Records, then the app",
            platform=Platform.API,
            start_url=site_url,
            steps=[
                request,
                _step("open the app", platform=Platform.IOS),
                request.model_copy(update={"id": "again"}),
            ],
        )
        # The card needs no device: the step on iOS does not run at all.
        assert not card.uses_device() and card.device_platforms() == []
        result = CardRunner(None, Compiler(settings, None), RunOptions()).run(card)
        assert [(step.platform, step.status.value) for step in result.steps] == [
            ("api", "passed"),
            ("ios", "error"),
            ("api", "skipped"),
        ]
        assert result.steps[1].message == not_built(Platform.IOS, "step")

    @pytest.mark.usefixtures("soon")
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
        result = runner.run(Card(id="app", name="App", platform=Platform.IOS))
        assert not result.passed and result.error == not_built(Platform.IOS)
        assert result.platform == "ios" and not result.steps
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

    def test_every_section_takes_cards(self) -> None:
        loads = [_load("shop", Platform.WEB), _load("app", Platform.IOS)]
        assert platform_choices(loads) == {
            "web": "Web (1)",
            "api": "API (0)",
            "android": "Android (0)",
            "ios": "iOS (1)",
        }
        assert all(ready for _, _, ready in platform_buttons())
        assert new_card_platform(Platform.IOS) is Platform.IOS

    @pytest.mark.usefixtures("soon")
    def test_the_sections_say_what_is_ready(self) -> None:
        loads = [_load("shop", Platform.WEB), _load("cart", Platform.WEB)]
        assert platform_choices(loads) == {
            "web": "Web (2)",
            "api": "API (0)",
            "android": "Android (0)",
            "ios": "iOS · soon",
        }

    @pytest.mark.usefixtures("soon")
    def test_a_new_card_is_of_a_platform_that_is_built(self) -> None:
        # Every platform is offered; one under development cannot be chosen.
        assert platform_buttons() == [
            (Platform.WEB, "Web", True),
            (Platform.API, "API", True),
            (Platform.ANDROID, "Android", True),
            (Platform.IOS, "iOS · soon", False),
        ]
        # The dialog starts with the section being looked at, where it can.
        assert new_card_platform(Platform.API) is Platform.API
        assert new_card_platform(Platform.WEB) is Platform.WEB
        assert new_card_platform(Platform.IOS) is Platform.WEB

    def test_the_section_last_looked_at(self) -> None:
        assert platform_from("api") is Platform.API
        assert platform_from(None) is Platform.WEB
        assert platform_from("windows") is Platform.WEB
