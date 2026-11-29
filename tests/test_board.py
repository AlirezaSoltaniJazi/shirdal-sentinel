"""The board: favourites, and the tabs for groups."""

from pathlib import Path
from typing import Any

from sentinel.cards import CardLoad, CardStore
from sentinel.favorites import Favorites
from sentinel.models import Card, Step, StepType
from sentinel.runs import RunRecord
from sentinel.ui.board_view import (
    SORTS,
    STATUSES,
    BoardView,
    arrange,
    chip_counts,
    marks_of,
    status_of,
    view_from,
)
from sentinel.ui.components.board_filters import chips_to_show
from sentinel.ui.board_tabs import (
    ALL,
    FAVORITES,
    board_tabs,
    cards_in_tab,
    clean_tags,
    group_names,
    tag_names,
)


def _load(card_id: str, group: str = "") -> CardLoad:
    card = Card(name=card_id.title(), group=group)
    card.id = card_id
    return CardLoad(card=card)


class TestFavorites:
    def test_toggle_remembers_and_forgets(self, tmp_path: Path) -> None:
        favorites = Favorites(tmp_path / "data" / "favorites.json")
        assert favorites.ids() == set()
        assert favorites.toggle("login") is True
        assert favorites.toggle("search") is True
        assert Favorites(favorites.path).ids() == {"login", "search"}
        assert favorites.toggle("login") is False
        assert favorites.ids() == {"search"}

    def test_discard_forgets_a_deleted_card(self, tmp_path: Path) -> None:
        favorites = Favorites(tmp_path / "favorites.json")
        favorites.toggle("login")
        favorites.discard("login")
        favorites.discard("never-there")
        assert favorites.ids() == set()

    def test_a_damaged_file_counts_as_no_favourites(self, tmp_path: Path) -> None:
        path = tmp_path / "favorites.json"
        for text in ("{not json", '{"a": 1}', "[1, 2]"):
            path.write_text(text)
            assert Favorites(path).ids() == set()
        assert Favorites(path).toggle("login") is True


class TestBoardTabs:
    def test_without_groups_or_favourites_there_is_only_all(self) -> None:
        tabs = board_tabs([_load("a"), _load("b")], set())
        assert [(tab.key, tab.count) for tab in tabs] == [(ALL, 2)]

    def test_all_comes_first_then_favourites_then_groups(self) -> None:
        loads = [
            _load("a", "Shop"),
            _load("b", "portal"),
            _load("c", "Shop"),
            _load("d"),
        ]
        tabs = board_tabs(loads, {"d", "a", "deleted-card"})
        assert [(tab.label, tab.count) for tab in tabs] == [
            ("All", 4),
            ("Favourites", 2),
            ("portal", 1),
            ("Shop", 2),
        ]

    def test_each_tab_shows_its_own_cards(self) -> None:
        loads = [_load("a", "Shop"), _load("b"), _load("c", " Shop ")]
        tabs = {tab.label: tab.key for tab in board_tabs(loads, {"b"})}

        def ids(key: str) -> list[str]:
            return [
                load.card.id for load in cards_in_tab(loads, {"b"}, key) if load.card
            ]

        assert ids(tabs["All"]) == ["a", "b", "c"]
        assert ids(tabs["Favourites"]) == ["b"]
        assert ids(tabs["Shop"]) == ["a", "c"]
        assert group_names(loads) == ["Shop"]

    def test_a_group_may_be_called_favourites(self) -> None:
        loads = [_load("a", "Favourites"), _load("b")]
        keys = [tab.key for tab in board_tabs(loads, {"b"})]
        assert len(set(keys)) == 3
        assert [
            load.card.id for load in cards_in_tab(loads, {"b"}, keys[2]) if load.card
        ] == ["a"]
        assert [
            load.card.id for load in cards_in_tab(loads, {"b"}, FAVORITES) if load.card
        ] == ["b"]

    def test_an_unreadable_card_file_is_listed_under_all_only(self) -> None:
        broken = CardLoad(error="bad.card.yaml is invalid")
        loads = [_load("a", "Shop"), broken]
        tabs = board_tabs(loads, set())
        assert tabs[0].count == 2
        assert broken in cards_in_tab(loads, set(), ALL)
        assert broken not in cards_in_tab(loads, set(), tabs[1].key)


class TestTags:
    def test_every_tag_in_use_is_listed_once(self) -> None:
        first, second = _load("a"), _load("b")
        assert first.card is not None and second.card is not None
        first.card.tags, second.card.tags = ["smoke", "Portal"], ["portal", "smoke"]
        loads = [first, second, CardLoad(error="broken")]
        assert tag_names(loads) == ["Portal", "portal", "smoke"]

    def test_typed_tags_lose_blanks_and_repeats(self) -> None:
        assert clean_tags([" smoke ", "", "portal", "smoke", "  "]) == [
            "smoke",
            "portal",
        ]


def _run(card_id: str, status: str, started: str, duration: int = 1000) -> RunRecord:
    return RunRecord(
        card_id, card_id, card_id, status, started, duration, 0, 0, 0, False, None
    )


def _card(
    card_id: str,
    name: str,
    created: float = 0.0,
    permanent: bool = False,
    **fields: Any,
) -> CardLoad:
    card = Card(name=name, **fields)
    card.id = card_id
    return CardLoad(card=card, permanent=permanent, created=created)


class TestBoardView:
    LOADS = [
        _card("login", "Login", 30.0, tags=["smoke", "auth"]),
        _card("search", "search for a record", 10.0, permanent=True, tags=["smoke"]),
        _card("order", "Order", 20.0, kind="free", description="Buy a record"),
        _card("zebra", "Zebra", 40.0, data=[{"word": "a"}]),
    ]
    LATEST = {
        "login": _run("login", "failed", "2026-11-20T10:00:00", 9000),
        "search": _run("search", "passed", "2026-11-25T10:00:00", 2000),
        "order": _run("order", "stopped", "2026-11-22T10:00:00", 500),
    }

    def shown(self, favorites: set[str] | None = None, **view: Any) -> list[str]:
        found = arrange(self.LOADS, self.LATEST, favorites or set(), BoardView(**view))
        return [load.card.id for load in found if load.card]

    def test_by_name_without_regard_to_case(self) -> None:
        assert self.shown() == ["login", "order", "search", "zebra"]
        assert self.shown(reverse=True) == ["zebra", "search", "order", "login"]

    def test_the_order_is_said_in_words(self) -> None:
        assert BoardView().order == "A to Z" and not BoardView().largest_first
        assert BoardView(reverse=True).order == "Z to A"
        newest = BoardView(sort="created")
        assert newest.order == "Newest first" and newest.largest_first
        oldest = BoardView(sort="created", reverse=True)
        assert oldest.order == "Oldest first" and not oldest.largest_first
        assert BoardView(sort="status").order == "Problems first"
        for sort in SORTS.values():
            assert sort.order != sort.turned

    def test_newest_card_first(self) -> None:
        assert self.shown(sort="created") == ["zebra", "login", "order", "search"]
        assert self.shown(sort="created", reverse=True)[0] == "search"

    def test_a_card_that_never_ran_comes_last_either_way(self) -> None:
        assert self.shown(sort="last_run") == ["search", "order", "login", "zebra"]
        assert self.shown(sort="last_run", reverse=True) == [
            "login",
            "order",
            "search",
            "zebra",
        ]
        assert self.shown(sort="duration") == ["login", "search", "order", "zebra"]

    def test_problems_come_first_when_sorting_by_result(self) -> None:
        assert self.shown(sort="status") == ["login", "order", "zebra", "search"]

    def test_most_steps_first_and_ties_by_name(self) -> None:
        loads = [
            _card("b", "Beta"),
            _card("a", "Alpha"),
            _card("c", "Gamma", steps=[Step(type=StepType.NAVIGATE, text="open x")]),
        ]
        found = arrange(loads, {}, set(), BoardView(sort="steps"))
        assert [load.card.id for load in found if load.card] == ["c", "a", "b"]

    def test_result_chips_widen_the_choice(self) -> None:
        assert self.shown(statuses=["failed"]) == ["login"]
        assert self.shown(statuses=["failed", "never"]) == ["login", "zebra"]

    def test_marks_narrow_the_choice(self) -> None:
        assert self.shown(marks=["permanent"]) == ["search"]
        assert self.shown(marks=["personal", "rows"]) == ["zebra"]
        assert self.shown(marks=["free"]) == ["order"]
        assert self.shown({"login"}, marks=["favorite"]) == ["login"]
        assert self.shown(marks=["accessibility"]) == []

    def test_tags_and_search(self) -> None:
        assert self.shown(tags=["smoke"]) == ["login", "search"]
        assert self.shown(tags=["auth", "missing"]) == ["login"]
        assert self.shown(text="RECORD") == ["order", "search"]  # name or description
        assert self.shown(text="record buy") == ["order"]
        assert self.shown(text="smoke", statuses=["passed"]) == ["search"]

    def test_an_unreadable_file_is_hidden_while_filtering(self) -> None:
        loads = [*self.LOADS, CardLoad(error="broken.card.yaml is invalid")]
        assert len(arrange(loads, self.LATEST, set(), BoardView())) == 5
        assert arrange(loads, self.LATEST, set(), BoardView())[-1].card is None
        assert len(arrange(loads, self.LATEST, set(), BoardView(text="o"))) == 3

    def test_chips_carry_the_number_of_cards_behind_them(self) -> None:
        counts = chip_counts(self.LOADS, self.LATEST, {"login"})
        assert counts.statuses == {"failed": 1, "passed": 1, "stopped": 1, "never": 1}
        assert counts.marks["personal"] == 3 and counts.marks["permanent"] == 1
        assert counts.marks["favorite"] == 1 and counts.marks["free"] == 1
        assert counts.tags == {"smoke": 2, "auth": 1}
        assert chips_to_show(STATUSES, counts.statuses, []) == [
            ("failed", "Failed 1"),
            ("stopped", "Stopped 1"),
            ("never", "Never run 1"),
            ("passed", "Passed 1"),
        ]
        # A chosen chip stays even when no card is behind it any more.
        assert ("error", "Could not run 0") in chips_to_show(
            STATUSES, counts.statuses, ["error"]
        )

    def test_a_kept_view_survives_a_round_trip_and_drops_what_is_unknown(self) -> None:
        view = BoardView(sort="status", reverse=True, text="box", statuses=["failed"])
        view.marks, view.tags = ["free"], ["smoke"]
        assert view_from(view.to_dict()) == view
        assert view.filtering and not BoardView(sort="created").filtering
        odd = {"sort": "colour", "statuses": ["failed", "purple"], "marks": "free"}
        assert view_from(odd) == BoardView(statuses=["failed"])
        assert view_from(None) == BoardView()

    def test_the_store_says_when_a_card_was_made(self, tmp_path: Path) -> None:
        store = CardStore(tmp_path / "cards", tmp_path / "cards" / "local")
        store.save(Card(name="First"))
        (load,) = store.list()
        assert load.created > 0 and marks_of(load, set()) == {"personal"}
        assert status_of(None) == "never"
