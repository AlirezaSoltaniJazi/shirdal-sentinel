"""Card files: round trip, staleness and the store."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from sentinel import cards
from sentinel.cards import (
    CardLoad,
    CardStore,
    dump_card,
    load_card,
    save_card,
    slugify,
)
from sentinel.models import (
    AccessibilityWatch,
    Card,
    CompiledAction,
    CompiledAssert,
    Check,
    Impact,
    Locator,
    SessionConfig,
    Step,
    StepMeta,
    StepType,
    Strategy,
    Target,
    Verb,
)


def _compiled_step() -> Step:
    step = Step(type=StepType.ACTION, text="search Box")
    step.compiled = CompiledAction(
        verb=Verb.FILL,
        target=Target(
            primary=Locator(strategy=Strategy.ROLE, value="searchbox", name="Search"),
            fallbacks=[Locator(strategy=Strategy.CSS, value="#q")],
        ),
        value="Box",
        submit=True,
    )
    step.meta = StepMeta(
        source_hash=step.source_hash(), compiled_at="2026-11-16T00:00:00"
    )
    return step


class TestStaleness:
    def test_new_step_is_stale(self) -> None:
        assert Step(type=StepType.ACTION, text="click Save").is_stale()

    def test_compiled_step_is_fresh_until_text_changes(self) -> None:
        step = _compiled_step()
        assert not step.is_stale()
        step.text = "search Crate"
        assert step.is_stale()

    def test_option_change_makes_step_stale(self) -> None:
        step = _compiled_step()
        step.options["strategy"] = "css"
        assert step.is_stale()


class TestNeedsAi:
    def test_navigate_and_accessibility_never_need_ai(self) -> None:
        assert not Step(type=StepType.NAVIGATE, text="open example.com").needs_ai()
        assert not Step(type=StepType.ACCESSIBILITY, text="check the page").needs_ai()

    def test_action_needs_ai_unless_locator_is_given(self) -> None:
        assert Step(type=StepType.ACTION, text="click Save").needs_ai()
        manual = Step(
            type=StepType.ACTION,
            text="click Save",
            options={"locator": {"strategy": "css", "value": "#save"}},
        )
        assert not manual.needs_ai()

    def test_page_check_needs_no_ai(self) -> None:
        step = Step(
            type=StepType.ASSERT, options={"check": "title", "expected": "Home"}
        )
        assert not step.needs_ai()

    def test_card_counts_pending_ai_steps(self) -> None:
        card = Card(
            name="x",
            steps=[
                Step(type=StepType.NAVIGATE, text="open example.com"),
                Step(type=StepType.ACTION, text="click Save"),
                _compiled_step(),
            ],
        )
        assert card.ai_steps_pending() == 1


class TestCardFiles:
    def test_round_trip_keeps_everything(self, tmp_path: Path) -> None:
        card = Card(
            name="Search for Box",
            start_url="https://example.com",
            session=SessionConfig(mode="profile", profile="work"),
            tags=["smoke"],
            steps=[
                Step(type=StepType.NAVIGATE, text="open example.com"),
                _compiled_step(),
                Step(
                    type=StepType.ASSERT,
                    text="title is right",
                    compiled=CompiledAssert(check=Check.TITLE, expected="Example"),
                ),
            ],
        )
        path = tmp_path / "search-for-box.card.yaml"
        save_card(card, path)
        loaded = load_card(path)
        assert loaded.success, loaded.error
        assert loaded.card is not None
        assert loaded.card.id == "search-for-box"
        card.id = "search-for-box"
        assert loaded.card == card

    def test_dump_is_compact(self) -> None:
        text = dump_card(Card(name="A", steps=[Step(type=StepType.ACTION, text="go")]))
        assert (
            "compiled" not in text and "options" not in text and "session" not in text
        )
        assert "text: go" in text

    def test_the_accessibility_setting_is_kept_and_written_out(
        self, tmp_path: Path
    ) -> None:
        card = Card(name="Watched", accessibility=AccessibilityWatch())
        text = dump_card(card)
        # The default standard is written too, so the file says what is checked.
        assert "accessibility:\n  standard: wcag21aa\n" in text
        assert "accessibility" not in dump_card(Card(name="Plain"))
        card.accessibility = AccessibilityWatch(
            standard="wcag22aaa", fail_on=Impact.SERIOUS, report_only=True, scan="steps"
        )
        path = tmp_path / "watched.card.yaml"
        save_card(card, path)
        loaded = load_card(path).card
        assert loaded is not None
        assert loaded.accessibility == card.accessibility

    def test_an_unknown_accessibility_standard_is_refused(self, tmp_path: Path) -> None:
        path = tmp_path / "bad.card.yaml"
        path.write_text("name: X\naccessibility:\n  standard: wcag9\n")
        loaded = load_card(path)
        assert not loaded.success
        assert "unknown standard" in (loaded.error or "")

    def test_a_soft_check_is_kept_without_making_the_step_stale(
        self, tmp_path: Path
    ) -> None:
        step = _compiled_step()
        before = step.source_hash()
        check = Step(
            type=StepType.ASSERT,
            text="title is right",
            compiled=CompiledAssert(check=Check.TITLE, expected="Example"),
        )
        check.meta = StepMeta(source_hash=check.source_hash(), compiled_at="2026-11-27")
        check.soft = True
        # Hard or soft is not part of what Claude compiled, so nothing is redone.
        assert not check.is_stale() and check.is_soft()
        step.soft = True
        assert step.source_hash() == before and not step.is_soft()  # an action
        card = Card(name="Soft", steps=[step, check])
        text = dump_card(card)
        assert text.count("soft: true") == 2
        assert "soft" not in dump_card(Card(name="Hard", steps=[_compiled_step()]))
        path = tmp_path / "soft.card.yaml"
        save_card(card, path)
        loaded = load_card(path).card
        assert loaded is not None and loaded.steps[1].is_soft()

    def test_invalid_file_returns_error(self, tmp_path: Path) -> None:
        path = tmp_path / "bad.card.yaml"
        path.write_text("name: X\nsteps:\n  - type: dance\n    text: hi\n")
        loaded = load_card(path)
        assert not loaded.success
        assert "steps.0.type" in (loaded.error or "")

    def test_broken_yaml_returns_error(self, tmp_path: Path) -> None:
        path = tmp_path / "bad.card.yaml"
        path.write_text("name: [unclosed")
        assert load_card(path).error


class TestCardStore:
    def test_save_assigns_unique_ids(self, tmp_path: Path) -> None:
        store = CardStore(tmp_path / "cards")
        first, second = Card(name="Log in!"), Card(name="Log in!")
        store.save(first)
        store.save(second)
        assert (first.id, second.id) == ("log-in", "log-in-2")
        assert [load.card.id for load in store.list() if load.card] == [
            "log-in",
            "log-in-2",
        ]

    def test_a_file_is_read_again_only_when_it_changed(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        store = CardStore(tmp_path / "cards")
        store.save(Card(name="Blue Train"))
        store.save(Card(name="Kind of Blue"))
        read: list[str] = []
        really = cards.load_card

        def counted(path: Path) -> CardLoad:
            read.append(path.name)
            return really(path)

        monkeypatch.setattr(cards, "load_card", counted)
        first = store.list()
        # The board, the search and the dashboard all ask for every card.
        for _ in range(5):
            assert [load.card.name for load in store.list() if load.card] == [
                "Blue Train",
                "Kind of Blue",
            ]
        assert sorted(read) == ["blue-train.card.yaml", "kind-of-blue.card.yaml"]
        # Each asker gets a card of its own: a change to one is in no other.
        assert first[0].card is not None
        first[0].card.name = "Changed by a page"
        first[0].card.steps.append(Step(type=StepType.NAVIGATE, text="open shop"))
        again = store.get("blue-train").card
        assert again is not None and (again.name, again.steps) == ("Blue Train", [])
        # Saved by Sentinel or written by another program, it is read again.
        again.name = "Blue Train (mono)"
        store.save(again)
        assert store.get("blue-train").card.name == "Blue Train (mono)"  # type: ignore[union-attr]
        path = store.path_for("kind-of-blue")
        path.write_text("name: So What\nsteps: []\n", encoding="utf-8")
        assert store.get("kind-of-blue").card.name == "So What"  # type: ignore[union-attr]
        # A file that is broken says so each time, and one that is gone is gone.
        path.write_text("name: [not a card\n", encoding="utf-8")
        assert "Cannot read" in (store.get("kind-of-blue").error or "")
        path.unlink()
        assert [load.card.id for load in store.list() if load.card] == ["blue-train"]

    def test_get_and_delete(self, tmp_path: Path) -> None:
        store = CardStore(tmp_path)
        store.save(Card(name="One"))
        assert store.get("one").success
        assert store.delete("one")
        assert not store.get("one").success
        assert not store.delete("one")

    def test_ids_cannot_escape_the_folder(self, tmp_path: Path) -> None:
        store = CardStore(tmp_path / "cards")
        assert store.path_for("../../etc/passwd").parent == tmp_path / "cards"

    def test_slugify(self) -> None:
        assert slugify("  Search: Box #1 ") == "search-box-1"
        assert slugify("???") == "card"


class TestPermanentAndPersonalCards:
    def _store(self, tmp_path: Path) -> CardStore:
        return CardStore(tmp_path / "cards", tmp_path / "cards" / "local")

    def test_a_new_card_is_personal_and_git_never_sees_it(self, tmp_path: Path) -> None:
        store = self._store(tmp_path)
        path = store.save(Card(name="Mine"))
        assert path == tmp_path / "cards" / "local" / "mine.card.yaml"
        assert not store.is_permanent("mine")
        assert (path.parent / ".gitignore").read_text().splitlines()[-1] == "*"
        assert not (tmp_path / "cards" / ".gitignore").exists()

    def test_a_card_can_be_created_permanent(self, tmp_path: Path) -> None:
        store = self._store(tmp_path)
        path = store.save(Card(name="Shared"), permanent=True)
        assert path == tmp_path / "cards" / "shared.card.yaml"
        assert store.is_permanent("shared")

    def test_making_a_card_permanent_moves_its_file(self, tmp_path: Path) -> None:
        store = self._store(tmp_path)
        card = Card(name="Search", group="Shop")
        store.save(card)
        assert store.set_permanent("search", True).success
        assert store.path_for("search") == tmp_path / "cards" / "search.card.yaml"
        assert not (tmp_path / "cards" / "local" / "search.card.yaml").exists()
        # A later save keeps the card where it is, and nothing of it was lost.
        card.description = "edited"
        assert store.save(card).parent == tmp_path / "cards"
        loaded = store.get("search")
        assert loaded.permanent and loaded.card is not None
        assert (loaded.card.description, loaded.card.group) == ("edited", "Shop")
        assert store.set_permanent("search", False).success
        assert not store.get("search").permanent

    def test_both_folders_are_listed_with_their_kind(self, tmp_path: Path) -> None:
        store = self._store(tmp_path)
        store.save(Card(name="B personal"))
        store.save(Card(name="A permanent"), permanent=True)
        listed = [(load.card.id, load.permanent) for load in store.list() if load.card]
        assert listed == [("a-permanent", True), ("b-personal", False)]

    def test_ids_are_unique_across_both_folders(self, tmp_path: Path) -> None:
        store = self._store(tmp_path)
        first, second = Card(name="Log in"), Card(name="Log in")
        store.save(first, permanent=True)
        store.save(second)
        assert (first.id, second.id) == ("log-in", "log-in-2")

    def test_a_move_never_overwrites_another_card(self, tmp_path: Path) -> None:
        store = self._store(tmp_path)
        store.save(Card(name="Twin"), permanent=True)
        # A file copied in by hand: the same id in the personal folder.
        save_card(
            Card(name="Twin, mine"), tmp_path / "cards" / "local" / "twin.card.yaml"
        )
        moved = store.set_permanent("twin", True)
        assert not moved.success and "already exists" in (moved.error or "")
        loaded = store.get("twin").card
        assert loaded is not None and loaded.name == "Twin, mine"

    def test_delete_and_unknown_cards(self, tmp_path: Path) -> None:
        store = self._store(tmp_path)
        store.save(Card(name="One"), permanent=True)
        assert store.delete("one") and not store.delete("one")
        assert not store.set_permanent("one", True).success

    def test_one_folder_means_every_card_is_permanent(self, tmp_path: Path) -> None:
        store = CardStore(tmp_path / "cards")
        store.save(Card(name="One"))
        assert store.is_permanent("one")
        assert not (tmp_path / "cards" / ".gitignore").exists()
        assert not store.set_permanent("one", False).success

    def test_group_is_kept_in_the_file_only_when_set(self, tmp_path: Path) -> None:
        assert "group" not in dump_card(Card(name="Plain"))
        path = tmp_path / "filed.card.yaml"
        save_card(Card(name="Filed", group="Examples"), path)
        loaded = load_card(path).card
        assert loaded is not None and loaded.group == "Examples"

    def test_video_choice_is_kept_in_the_file_only_when_made(
        self, tmp_path: Path
    ) -> None:
        assert "video" not in dump_card(Card(name="Plain"))
        for choice in (True, False):
            card = Card(name="Recorded")
            card.session.video = choice
            path = tmp_path / f"video-{choice}.card.yaml"
            save_card(card, path)
            loaded = load_card(path).card
            assert loaded is not None and loaded.session.video is choice


class TestCardsReadOnceAtTheEdges:
    def test_a_file_that_is_gone_is_forgotten(self, tmp_path: Path) -> None:
        store = CardStore(tmp_path / "cards", tmp_path / "cards" / "local")
        for name in ("One", "Two", "Three"):
            store.save(Card(name=name))
        store.list()
        kept = cards._READ  # pylint: disable=protected-access
        here = [path for path in kept if tmp_path in path.parents]
        assert len(here) == 3
        # Deleted, and moved to the other folder: neither old file is kept.
        store.delete("one")
        assert store.set_permanent("two", True).success
        listed = store.list()
        assert sorted(load.card.id for load in listed if load.card) == ["three", "two"]
        here = sorted(path for path in kept if tmp_path in path.parents)
        assert [path.name for path in here] == ["three.card.yaml", "two.card.yaml"]
        assert here[1].parent == tmp_path / "cards"
        # What another project read is not this store's to forget.
        other = CardStore(tmp_path / "elsewhere")
        other.save(Card(name="Far"))
        other.list()
        store.list()
        assert any(path.name == "far.card.yaml" for path in kept)

    def test_where_a_card_lies_is_said_anew_each_time(self, tmp_path: Path) -> None:
        store = CardStore(tmp_path / "cards", tmp_path / "cards" / "local")
        store.save(Card(name="Mine"))
        first = store.get("mine")
        assert first.card is not None and not first.permanent and first.created > 0
        assert store.set_permanent("mine", True).success
        moved = store.get("mine")
        assert moved.permanent and moved.card is not None
        # The answer of before is the asker's own, and says what was true then.
        assert not first.permanent

    def test_a_card_that_does_not_exist(self, tmp_path: Path) -> None:
        store = CardStore(tmp_path / "cards")
        assert store.get("nothing").error == "No card named 'nothing'"
        assert store.list() == []
        # pylint: disable-next=protected-access
        missing = cards._loaded(tmp_path / "cards" / "ghost.card.yaml")
        assert missing.card is None and "Cannot read" in (missing.error or "")

    def test_many_askers_at_once(self, tmp_path: Path) -> None:
        store = CardStore(tmp_path / "cards")
        for number in range(8):
            store.save(Card(name=f"Card {number}"))

        def ask(turn: int) -> int:
            if turn % 5 == 0:
                changed = store.get("card-0").card
                assert changed is not None
                changed.description = f"turn {turn}"
                store.save(changed, permanent=True)
            return len([load for load in store.list() if load.card])

        with ThreadPoolExecutor(max_workers=8) as pool:
            assert set(pool.map(ask, range(80))) == {8}
        assert (store.get("card-0").card.description or "").startswith("turn ")  # type: ignore[union-attr]

    def test_a_file_caught_while_it_is_written_is_read_again(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        store = CardStore(tmp_path / "cards")
        store.save(Card(name="Blue Train"))
        path = store.path_for("blue-train")
        whole = path.read_text(encoding="utf-8")
        really, reads = cards.load_card, [0]

        def while_it_is_written(asked: Path) -> CardLoad:
            # The first two readers come at the wrong moment: the file is
            # empty, then half there. The third finds it whole.
            reads[0] += 1
            asked.write_text(["", whole[:12], whole][min(reads[0], 3) - 1], "utf-8")
            return really(asked)

        monkeypatch.setattr(cards, "load_card", while_it_is_written)
        monkeypatch.setattr(cards.time, "sleep", lambda seconds: None)
        found = store.get("blue-train")
        assert found.card is not None and found.card.name == "Blue Train"
        assert reads[0] >= 3
        # A file that stays empty, or broken, says so after a few looks.
        monkeypatch.setattr(cards, "load_card", really)
        path.write_text("", encoding="utf-8")
        assert "is not a card" in (store.get("blue-train").error or "")
        path.write_text("name: [broken\n", encoding="utf-8")
        assert "Cannot read" in (store.get("blue-train").error or "")
