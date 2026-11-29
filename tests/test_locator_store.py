"""The locator store: what is learned, how repairs are proposed and approved."""

from pathlib import Path
from typing import Any

import pytest
from conftest import FakeLlm, action_answer, ref_of

from sentinel.cards import CardStore, dump_card, load_card
from sentinel.compiler.compiler import Compiler
from sentinel.config import Settings
from sentinel.engine.driver import PlaywrightDriver
from sentinel.engine.learning import Learner
from sentinel.engine.locators import MAX_LOCATORS, build_target, relearn
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.locator_store import (
    ElementRow,
    ACTIVE,
    OUTDATED,
    PROPOSED,
    REJECTED,
    SUPERSEDED,
    LocatorStore,
    approve,
    fact_changes,
    group_by_site,
    locator_diff,
    reject,
)
from sentinel.models import (
    Card,
    CompiledAction,
    Locator,
    Step,
    StepMeta,
    StepType,
    Strategy,
)

ROLE = {"strategy": "role", "value": "button", "name": "Search"}
TEXT = {"strategy": "text", "value": "Search"}
CSS = {"strategy": "css", "value": "#go"}
XPATH = {"strategy": "xpath", "value": "/html/body/button"}


@pytest.fixture
def store(tmp_path: Path) -> LocatorStore:
    return LocatorStore(tmp_path / "locators.db")


def doc(*locators: dict[str, Any], **extra: Any) -> dict[str, Any]:
    return {"locators": list(locators), **extra}


class TestVersions:
    def test_first_record_is_version_one_and_active(self, store: LocatorStore) -> None:
        row = store.record("card", "step", doc(ROLE, CSS, origin="https://a.test"))
        assert (row.version, row.status) == (1, ACTIVE)
        assert row.locators == [ROLE, CSS] and row.page == "https://a.test"
        assert store.active("card", "step") == row
        assert store.active("card", "other") is None

    def test_same_locators_are_not_recorded_twice(self, store: LocatorStore) -> None:
        first = store.record("card", "step", doc(ROLE, CSS))
        assert store.record("card", "step", doc(ROLE, CSS)).id == first.id
        assert len(store.history()) == 1

    def test_new_locators_keep_the_old_version_as_history(
        self, store: LocatorStore
    ) -> None:
        store.record("card", "step", doc(ROLE, CSS))
        second = store.record("card", "step", doc(TEXT, CSS))
        assert (second.version, second.status) == (2, ACTIVE)
        assert [row.status for row in store.history()] == [ACTIVE, SUPERSEDED]

    def test_data_survives_a_new_store_object(
        self, store: LocatorStore, tmp_path: Path
    ) -> None:
        store.record("card", "step", doc(ROLE, facts={"id": "go", "text": "Search"}))
        again = LocatorStore(tmp_path / "locators.db").active("card", "step")
        assert again is not None and again.doc["facts"] == {
            "id": "go",
            "text": "Search",
        }


class TestProposals:
    def test_repair_waits_and_is_not_repeated(self, store: LocatorStore) -> None:
        store.record("card", "step", doc(ROLE, CSS))
        row = store.propose("card", "step", doc(CSS, XPATH, before=[ROLE, CSS]))
        assert row is not None and (row.version, row.status) == (2, PROPOSED)
        assert (
            store.propose("card", "step", doc(CSS, XPATH, before=[ROLE, CSS])) is None
        )
        assert [item.id for item in store.pending()] == [row.id]
        assert store.pending("another-card") == []
        # The card keeps using version 1 until someone decides.
        active = store.active("card", "step")
        assert active is not None and active.version == 1

    def test_newer_repair_replaces_the_one_waiting(self, store: LocatorStore) -> None:
        first = store.propose("card", "step", doc(CSS, before=[ROLE]))
        second = store.propose("card", "step", doc(XPATH, before=[ROLE]))
        assert first is not None and second is not None
        assert [item.id for item in store.pending()] == [second.id]
        old = store.get(first.id)
        assert old is not None and old.status == OUTDATED

    def test_rejected_repair_is_not_proposed_again(self, store: LocatorStore) -> None:
        row = store.propose("card", "step", doc(CSS, before=[ROLE]))
        assert row is not None and reject(store, row.id).success
        assert store.propose("card", "step", doc(CSS, before=[ROLE])) is None
        assert store.pending() == []
        # A different repair is still welcome.
        assert store.propose("card", "step", doc(XPATH, before=[ROLE])) is not None

    def test_recompiling_drops_a_waiting_repair(self, store: LocatorStore) -> None:
        row = store.propose("card", "step", doc(CSS, before=[ROLE]))
        store.record("card", "step", doc(TEXT))
        assert row is not None and store.pending() == []


class TestGroupBySite:
    def _row(self, row_id: int, origin: str) -> ElementRow:
        doc = {"origin": origin, "path": "/list"} if origin else {}
        return ElementRow(row_id, "card", f"s{row_id}", 1, "active", "", None, doc)

    def test_rows_are_grouped_by_base_address(self) -> None:
        rows = [
            self._row(5, "https://shop.example.com"),
            self._row(4, ""),
            self._row(3, "https://Admin.example.com"),
            self._row(2, "https://shop.example.com"),
            self._row(1, "http://127.0.0.1:8765"),
        ]
        groups = group_by_site(rows)
        assert [(site, [row.id for row in found]) for site, found in groups] == [
            ("http://127.0.0.1:8765", [1]),
            ("https://Admin.example.com", [3]),
            ("https://shop.example.com", [5, 2]),
            ("", [4]),
        ]
        assert rows[0].site == "https://shop.example.com"
        assert rows[0].page == "https://shop.example.com/list"

    def test_no_rows_means_no_groups(self) -> None:
        assert group_by_site([]) == []


class TestDiff:
    def test_lines_show_added_kept_and_removed(self) -> None:
        lines = locator_diff([ROLE, CSS], [CSS, XPATH])
        assert [(line.sign, line.text) for line in lines] == [
            (" ", "css=#go"),
            ("+", "xpath=/html/body/button"),
            ("-", 'role=button "Search"'),
        ]

    def test_element_changes_are_listed(self) -> None:
        before = {"id": "go", "text": "Search", "tag": "button"}
        after = {"text": "Find", "tag": "button", "classes": ["primary"]}
        assert fact_changes(before, after) == [
            "classes: (none) -> ['primary']",
            "id: go -> (none)",
            "text: Search -> Find",
        ]
        assert fact_changes({}, after) == []  # nothing known before: nothing to compare


def _card_with_button(cards: CardStore) -> Card:
    target = {"primary": ROLE, "fallbacks": [CSS]}
    step = Step(
        id="s1",
        type=StepType.ACTION,
        text="click Search",
        compiled=CompiledAction.model_validate({"verb": "click", "target": target}),
    )
    card = Card(name="Shop", steps=[step])
    cards.save(card)
    return card


class TestApproval:
    def test_approve_rewrites_the_card_and_keeps_history(
        self, store: LocatorStore, tmp_path: Path
    ) -> None:
        cards = CardStore(tmp_path / "cards")
        card = _card_with_button(cards)
        store.record(card.id, "s1", doc(ROLE, CSS))
        row = store.propose(card.id, "s1", doc(CSS, XPATH, before=[ROLE, CSS]))
        assert row is not None
        assert approve(store, cards, row.id).success
        saved = cards.get(card.id).card
        assert saved is not None
        compiled = saved.steps[0].compiled
        assert isinstance(compiled, CompiledAction) and compiled.target is not None
        assert compiled.target.primary == Locator(strategy=Strategy.CSS, value="#go")
        assert [item.strategy for item in compiled.target.fallbacks] == [Strategy.XPATH]
        assert [(item.version, item.status) for item in store.history()] == [
            (2, ACTIVE),
            (1, SUPERSEDED),
        ]
        assert not approve(store, cards, row.id).success  # already decided

    def test_reject_leaves_the_card_alone(
        self, store: LocatorStore, tmp_path: Path
    ) -> None:
        cards = CardStore(tmp_path / "cards")
        card = _card_with_button(cards)
        before = cards.path_for(card.id).read_text(encoding="utf-8")
        row = store.propose(card.id, "s1", doc(CSS, XPATH, before=[ROLE, CSS]))
        assert row is not None and reject(store, row.id).success
        assert cards.path_for(card.id).read_text(encoding="utf-8") == before
        closed = store.get(row.id)
        assert closed is not None and closed.status == REJECTED

    def test_repair_for_a_step_that_changed_is_dropped(
        self, store: LocatorStore, tmp_path: Path
    ) -> None:
        cards = CardStore(tmp_path / "cards")
        card = _card_with_button(cards)
        row = store.propose(card.id, "s1", doc(XPATH, before=[TEXT]))
        gone = store.propose("deleted-card", "s1", doc(XPATH, before=[ROLE, CSS]))
        assert row is not None and gone is not None
        for proposal in (row, gone):
            decision = approve(store, cards, proposal.id)
            assert not decision.success and "dropped" in (decision.error or "")
            closed = store.get(proposal.id)
            assert closed is not None and closed.status == OUTDATED


class TestCardFile:
    def test_fallbacks_take_one_line_each(self, tmp_path: Path) -> None:
        cards = CardStore(tmp_path / "cards")
        card = _card_with_button(cards)
        text = dump_card(card)
        assert "      - {strategy: css, value: '#go'}" in text
        loaded = load_card(cards.path_for(card.id)).card
        assert loaded is not None and loaded.steps[0].compiled == card.steps[0].compiled


class TestLearningInTheBrowser:
    def test_element_keeps_up_to_ten_locators(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        driver.goto(site_url)
        ref = ref_of(driver.snapshot(20000).text, 'button "Search"')
        built = build_target(driver, ref, settings.locator_order)
        assert built.target is not None and built.facts is not None
        found = [built.target.primary, *built.target.fallbacks]
        assert [item.describe() for item in found] == [
            'role=button "Search"',
            "text=Search",
            "css=#search-form > button",
            'xpath=//button[normalize-space()="Search"]',
            "xpath=/html/body/main/form/button",
        ]
        assert len(found) <= MAX_LOCATORS
        two = build_target(driver, ref, settings.locator_order, max_locators=2)
        assert two.target is not None and len(two.target.fallbacks) == 1

    def test_relearn_rebuilds_locators_from_the_element_a_fallback_found(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        driver.goto(site_url)
        ref = ref_of(driver.snapshot(20000).text, 'button "Search"')
        target = build_target(driver, ref, settings.locator_order).target
        driver.clear_refs()
        assert target is not None
        driver.page.evaluate(
            "() => { document.querySelector('#search-form button').textContent = 'Find'; }"
        )
        used = target.fallbacks[1]  # the css locator still matches
        assert driver.count(target.primary) == 0 and driver.count(used) == 1
        learned = relearn(driver, target, used, settings.locator_order)
        assert learned is not None and learned.facts["text"] == "Find"
        assert learned.target.primary == Locator(
            strategy=Strategy.ROLE, value="button", name="Find"
        )
        tagged = Locator(strategy=Strategy.CSS, value="[data-sentinel-ref]")
        assert driver.count(tagged) == 0  # nothing left on the page


def _click_search(prompt: str) -> dict[str, Any]:
    return action_answer(
        ref=ref_of(prompt, 'button "Search"'), description="Search button"
    )


class TestCardsCompiledBeforeTheStore:
    def test_old_locators_become_version_one(
        self,
        driver: PlaywrightDriver,
        site_url: str,
        settings: Settings,
        tmp_path: Path,
    ) -> None:
        store = LocatorStore(tmp_path / "locators.db")
        cards = CardStore(tmp_path / "cards")
        broken = {"strategy": "css", "value": "#old-id"}
        works = {"strategy": "css", "value": "#q"}
        target = {"primary": broken, "fallbacks": [works]}
        step = Step(
            id="s1",
            type=StepType.ACTION,
            text="clear the search field",
            compiled=CompiledAction.model_validate({"verb": "clear", "target": target}),
        )
        step.meta = StepMeta(source_hash=step.source_hash(), compiled_at="2026-01-01")
        card = Card(name="Old card", steps=[step])
        cards.save(card)
        driver.goto(site_url)
        learner = Learner(store, settings.locator_order)
        options = RunOptions(timeout_ms=1000, learner=learner)
        result = CardRunner(driver, Compiler(settings, None), options).run(card)
        assert result.passed and result.steps[0].healed
        (proposal,) = store.pending(card.id)
        assert proposal.version == 2 and proposal.before == [broken, works]
        first = store.active(card.id, "s1")
        assert first is not None and first.version == 1
        assert first.locators == [broken, works]
        assert approve(store, cards, proposal.id).success
        assert [(row.version, row.status) for row in store.history()] == [
            (2, ACTIVE),
            (1, SUPERSEDED),
        ]


class TestWholeFlow:
    """Compile once, break the page, replay, approve the repair, replay clean."""

    def test_repair_is_proposed_then_used_after_approval(
        self,
        driver: PlaywrightDriver,
        site_url: str,
        settings: Settings,
        tmp_path: Path,
    ) -> None:
        cards = CardStore(tmp_path / "cards")
        store = LocatorStore(tmp_path / "locators.db")
        card = Card(
            name="Search button",
            start_url=site_url,
            steps=[
                Step(type=StepType.NAVIGATE, text="open the shop"),
                Step(type=StepType.ACTION, text="click the Search button"),
            ],
        )
        cards.save(card)
        step_id = card.steps[1].id

        def run(allow_ai: bool, rename: str = "") -> tuple[Any, Learner, FakeLlm]:
            llm = FakeLlm(_click_search)
            learner = Learner(store, settings.locator_order)
            options = RunOptions(allow_ai=allow_ai, timeout_ms=1500, learner=learner)
            loaded = cards.get(card.id).card
            assert loaded is not None
            if rename:
                # The page changes under the card: its start page now renames the button.
                loaded.steps[0].compiled.url = f"{site_url}/?renamed"  # type: ignore[union-attr]
                driver.page.add_init_script(
                    "addEventListener('DOMContentLoaded', () => {"
                    " document.querySelector('#search-form button').textContent ="
                    f" '{rename}'; }});"
                )
            runner = CardRunner(driver, Compiler(settings, llm), options)
            result = runner.run(loaded)
            if runner.card_changed:
                cards.save(loaded)
            return result, learner, llm

        # 1. First run: Claude compiles, the element is recorded as version 1.
        result, learner, llm = run(allow_ai=True)
        assert result.passed and len(llm.prompts) == 1
        first = store.active(card.id, step_id)
        assert first is not None and first.version == 1
        assert first.doc["facts"]["text"] == "Search" and first.doc["path"] == "/"
        assert first.doc["origin"] == site_url and len(first.locators) == 5
        assert learner.proposed == []

        # 2. The button is renamed: the replay heals itself for free and proposes.
        result, learner, llm = run(allow_ai=False, rename="Find")
        assert result.passed and result.steps[1].healed and llm.prompts == []
        assert "waiting for your approval" in result.steps[1].message
        (proposal,) = store.pending(card.id)
        assert learner.proposed == [proposal] and proposal.status == PROPOSED
        assert proposal.doc["before_facts"]["text"] == "Search"
        assert proposal.doc["facts"]["text"] == "Find"
        assert proposal.locators[0] == {
            "strategy": "role",
            "value": "button",
            "name": "Find",
        }
        assert "stopped matching; found by css=" in proposal.doc["reason"]
        # The card on disk is untouched until the user decides.
        on_disk = cards.get(card.id).card
        assert on_disk is not None
        assert on_disk.steps[1].compiled.target.primary.name == "Search"  # type: ignore[union-attr]

        # 3. Running again does not pile up proposals.
        result, learner, _ = run(allow_ai=False)
        assert result.steps[1].healed and learner.proposed == []
        assert len(store.pending()) == 1

        # 4. Approved: the card takes the new locators and replays without healing.
        assert approve(store, cards, proposal.id).success
        result, learner, llm = run(allow_ai=False)
        assert result.passed and not result.steps[1].healed and llm.prompts == []
        assert store.pending() == []
        statuses = [(row.version, row.status) for row in store.history()]
        assert statuses == [(2, ACTIVE), (1, SUPERSEDED)]
