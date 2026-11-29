"""Which cards of a tab the board shows, and in what order."""

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, NamedTuple

from sentinel.cards import CardLoad
from sentinel.models import CardKind
from sentinel.runs import RunRecord

NEVER = "never"


class Sort(NamedTuple):
    """One thing the cards can be ordered by."""

    label: str
    largest_first: bool  # the order a person expects first, such as newest first
    order: str  # that order in words
    turned: str  # the other way round in words


SORTS: dict[str, Sort] = {
    "name": Sort("Name", False, "A to Z", "Z to A"),
    "created": Sort("Date created", True, "Newest first", "Oldest first"),
    "last_run": Sort("Latest run", True, "Most recent first", "Longest ago first"),
    "status": Sort("Result", False, "Problems first", "Passed first"),
    "duration": Sort("Run time", True, "Longest first", "Shortest first"),
    "steps": Sort("Number of steps", True, "Most first", "Fewest first"),
}
DEFAULT_SORT = "name"
# Results a card can be filtered by, in the order problems are sorted first.
STATUSES: dict[str, str] = {
    "failed": "Failed",
    "error": "Could not run",
    "stopped": "Stopped",
    NEVER: "Never run",
    "passed": "Passed",
}
# Other things a card can be filtered by.
MARKS: dict[str, str] = {
    "favorite": "Favourite",
    "permanent": "Permanent",
    "personal": "Personal",
    "free": "Free description",
    "to_compile": "Needs compile",
    "rows": "Has data rows",
    "accessibility": "Checks accessibility",
}


@dataclass
class BoardView:
    """What the person chose: the order, and what a card must have to be shown."""

    sort: str = DEFAULT_SORT
    reverse: bool = False
    text: str = ""
    statuses: list[str] = field(default_factory=list)
    marks: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)

    @property
    def filtering(self) -> bool:
        """True when any filter is on, so some cards may be hidden."""
        return bool(self.text.strip() or self.statuses or self.marks or self.tags)

    @property
    def largest_first(self) -> bool:
        """True when the cards run from the largest value down to the smallest."""
        return SORTS[self.sort].largest_first != self.reverse

    @property
    def order(self) -> str:
        """The direction the cards run in, in words, such as ``Newest first``."""
        chosen = SORTS[self.sort]
        return chosen.turned if self.reverse else chosen.order

    def to_dict(self) -> dict[str, Any]:
        """Plain form, kept in the browser between visits."""
        return {
            "sort": self.sort,
            "reverse": self.reverse,
            "text": self.text,
            "statuses": list(self.statuses),
            "marks": list(self.marks),
            "tags": list(self.tags),
        }


def view_from(stored: Any) -> BoardView:
    """The view kept from an earlier visit; anything unknown in it is dropped."""
    raw = stored if isinstance(stored, dict) else {}

    def names(key: str, known: Any = None) -> list[str]:
        values = raw.get(key) if isinstance(raw.get(key), list) else []
        return [str(value) for value in values if known is None or value in known]

    sort = raw.get("sort")
    return BoardView(
        sort=sort if sort in SORTS else DEFAULT_SORT,
        reverse=bool(raw.get("reverse")),
        text=str(raw.get("text") or ""),
        statuses=names("statuses", STATUSES),
        marks=names("marks", MARKS),
        tags=names("tags"),
    )


def status_of(last: RunRecord | None) -> str:
    """The result a card is filed under: its latest run's, or never run."""
    if last is None:
        return NEVER
    return last.status if last.status in STATUSES else "error"


def marks_of(load: CardLoad, favorites: set[str]) -> set[str]:
    """The marks a card carries, as keys of ``MARKS``."""
    card = load.card
    if card is None:
        return set()
    found = {"permanent" if load.permanent else "personal"}
    checks = {
        "favorite": card.id in favorites,
        "free": card.kind is CardKind.FREE,
        "to_compile": card.ai_steps_pending() > 0,
        "rows": bool(card.data),
        "accessibility": card.accessibility is not None,
    }
    return found | {mark for mark, holds in checks.items() if holds}


@dataclass
class ChipCounts:
    """How many cards of the tab each filter chip stands for."""

    statuses: Counter[str] = field(default_factory=Counter)
    marks: Counter[str] = field(default_factory=Counter)
    tags: Counter[str] = field(default_factory=Counter)


def chip_counts(
    loads: list[CardLoad], latest: dict[str, RunRecord], favorites: set[str]
) -> ChipCounts:
    """Count the cards behind every chip, for the numbers shown on them."""
    counts = ChipCounts()
    for load in loads:
        if load.card is None:
            continue
        counts.statuses[status_of(latest.get(load.card.id))] += 1
        counts.marks.update(marks_of(load, favorites))
        counts.tags.update(set(load.card.tags))
    return counts


def _matches(
    load: CardLoad, last: RunRecord | None, favorites: set[str], view: BoardView
) -> bool:
    card = load.card
    if card is None:
        return not view.filtering  # an unreadable file has nothing to filter by
    words = view.text.casefold().split()
    haystack = " ".join([card.name, card.description, card.group, *card.tags])
    if not all(word in haystack.casefold() for word in words):
        return False
    if view.statuses and status_of(last) not in view.statuses:
        return False
    if view.tags and not set(view.tags) & set(card.tags):
        return False
    # Marks narrow the list down: a card must carry every chosen one.
    return set(view.marks) <= marks_of(load, favorites)


def _sort_value(
    sort: str, load: CardLoad, last: RunRecord | None
) -> float | int | str | None:
    """What a card is ordered by; None when it has no value and goes last."""
    card = load.card
    if card is None:
        return None
    if sort == "created":
        return load.created or None
    if sort == "last_run":
        return last.started_at if last else None
    if sort == "duration":
        return last.duration_ms if last else None
    if sort == "status":
        return list(STATUSES).index(status_of(last))
    if sort == "steps":
        return len(card.steps)
    return card.name.casefold()


def arrange(
    loads: list[CardLoad],
    latest: dict[str, RunRecord],
    favorites: set[str],
    view: BoardView,
) -> list[CardLoad]:
    """The cards to show, filtered and in the chosen order.

    Chips of one kind widen the choice (failed or stopped); marks and the
    search narrow it. Cards with nothing to sort by, such as a card that never
    ran when sorting by latest run, come last whichever way the order runs.
    Cards that tie are ordered by name.
    """

    def last(load: CardLoad) -> RunRecord | None:
        return latest.get(load.card.id) if load.card else None

    def name(load: CardLoad) -> str:
        return load.card.name.casefold() if load.card else ""

    kept = [load for load in loads if _matches(load, last(load), favorites, view)]
    kept.sort(key=name)
    value: Callable[[CardLoad], Any] = lambda load: _sort_value(
        view.sort, load, last(load)
    )
    valued = [load for load in kept if value(load) is not None]
    valued.sort(key=value, reverse=view.largest_first)
    return valued + [load for load in kept if value(load) is None]
