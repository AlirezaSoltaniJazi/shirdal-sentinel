"""What Sentinel has learned about each element a step works on.

Every element gets one document per version: the page it was on, what it
looked like (text, id, test id and so on) and its ranked locators. Documents
are free-form JSON, because no two elements carry the same attributes, and are
kept in a small SQLite file so they survive between runs.

A card file stays the source of truth for replays: it holds the locators in
use. This store adds the history, and the repairs that wait for a decision.
When a replay finds an element only through a fallback locator, a corrected
set is saved here as ``proposed``; nothing in the card changes until the
proposal is approved.
"""

import json
import sqlite3
from contextlib import closing
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from sentinel.cards import CardStore
from sentinel.models import (
    CompiledAction,
    CompiledAssert,
    CompiledExtract,
    Locator,
    Target,
)

ACTIVE = "active"  # the locators the card uses now
PROPOSED = "proposed"  # a repair waiting for a decision
SUPERSEDED = "superseded"  # an older version, kept as history
REJECTED = "rejected"  # a repair the user turned down
OUTDATED = "outdated"  # a repair that no longer fits the card

_SCHEMA = """
CREATE TABLE IF NOT EXISTS elements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    card_id TEXT NOT NULL,
    step_id TEXT NOT NULL,
    version INTEGER NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    decided_at TEXT,
    doc TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS elements_step ON elements (card_id, step_id);
CREATE INDEX IF NOT EXISTS elements_status ON elements (status);
"""
_COLUMNS = "id, card_id, step_id, version, status, created_at, decided_at, doc"


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def locator_dicts(target: Target) -> list[dict[str, Any]]:
    """A target's locators as plain dicts, the primary one first."""
    return [
        locator.model_dump(mode="json", exclude_defaults=True)
        for locator in (target.primary, *target.fallbacks)
    ]


def describe_locator(raw: dict[str, Any]) -> str:
    """Readable form of a stored locator."""
    try:
        return Locator.model_validate(raw).describe()
    except ValidationError:
        return json.dumps(raw, sort_keys=True)


@dataclass
class ElementRow:
    """One version of one element."""

    id: int
    card_id: str
    step_id: str
    version: int
    status: str
    created_at: str
    decided_at: str | None
    doc: dict[str, Any] = field(default_factory=dict)

    @property
    def locators(self) -> list[dict[str, Any]]:
        """This version's locators, the primary one first."""
        return list(self.doc.get("locators") or [])

    @property
    def before(self) -> list[dict[str, Any]]:
        """For a proposal: the locators the card had when it was made."""
        return list(self.doc.get("before") or [])

    @property
    def site(self) -> str:
        """Base address of the site the element is on, such as https://example.com."""
        return str(self.doc.get("origin") or "")

    @property
    def page(self) -> str:
        """Address of the page the element was on, without query or fragment."""
        return f"{self.doc.get('origin', '')}{self.doc.get('path', '')}"


def group_by_site(rows: list[ElementRow]) -> list[tuple[str, list[ElementRow]]]:
    """Rows grouped by the base address of their site, sites in alphabetical order.

    The rows of a site keep the order they came in. Rows without a recorded
    page form one group, named ``""``, at the end.
    """
    groups: dict[str, list[ElementRow]] = {}
    for row in rows:
        groups.setdefault(row.site, []).append(row)
    return sorted(groups.items(), key=lambda item: (not item[0], item[0].casefold()))


@dataclass
class DiffLine:
    """One line of a locator comparison: ``+`` added, ``-`` removed, `` `` kept."""

    sign: str
    text: str


def locator_diff(
    before: list[dict[str, Any]], after: list[dict[str, Any]]
) -> list[DiffLine]:
    """Compare two ranked locator lists: the new order first, then what was dropped."""
    lines = [
        DiffLine(" " if raw in before else "+", describe_locator(raw)) for raw in after
    ]
    lines += [
        DiffLine("-", describe_locator(raw)) for raw in before if raw not in after
    ]
    return lines


def fact_changes(before: dict[str, Any], after: dict[str, Any]) -> list[str]:
    """What changed about the element itself, as ``name: old -> new`` lines."""
    if not before:
        return []
    changed = []
    for key in sorted({*before, *after}):
        old, new = before.get(key, ""), after.get(key, "")
        if old != new:
            changed.append(f"{key}: {old or '(none)'} -> {new or '(none)'}")
    return changed


class LocatorStore:
    """The element documents of one project."""

    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self._db_path, timeout=10)
        connection.executescript(_SCHEMA)
        return connection

    @staticmethod
    def _row(raw: tuple[Any, ...]) -> ElementRow:
        return ElementRow(*raw[:7], doc=json.loads(raw[7]))

    def _select(
        self, where: str, values: tuple[Any, ...], tail: str
    ) -> list[ElementRow]:
        query = f"SELECT {_COLUMNS} FROM elements WHERE {where} {tail}"  # nosec B608
        with closing(self._connect()) as connection:
            return [self._row(raw) for raw in connection.execute(query, values)]

    def _versions(self, card_id: str, step_id: str) -> list[ElementRow]:
        """Every version of one step's element, newest first."""
        return self._select(
            "card_id = ? AND step_id = ?", (card_id, step_id), "ORDER BY id DESC"
        )

    def _insert(
        self, card_id: str, step_id: str, version: int, status: str, doc: dict[str, Any]
    ) -> ElementRow:
        with closing(self._connect()) as connection:
            cursor = connection.execute(
                "INSERT INTO elements (card_id, step_id, version, status, created_at, "
                "doc) VALUES (?, ?, ?, ?, ?, ?)",
                (card_id, step_id, version, status, _now(), json.dumps(doc)),
            )
            connection.commit()
            row_id = int(cursor.lastrowid or 0)
        found = self.get(row_id)
        if found is None:  # pragma: no cover - the row was written a moment ago
            raise sqlite3.DatabaseError("the saved element could not be read back")
        return found

    def _set_status(self, row_ids: list[int], status: str) -> None:
        if not row_ids:
            return
        with closing(self._connect()) as connection:
            connection.executemany(
                "UPDATE elements SET status = ?, decided_at = ? WHERE id = ?",
                [(status, _now(), row_id) for row_id in row_ids],
            )
            connection.commit()

    def get(self, row_id: int) -> ElementRow | None:
        """One version by its id."""
        rows = self._select("id = ?", (row_id,), "")
        return rows[0] if rows else None

    def active(self, card_id: str, step_id: str) -> ElementRow | None:
        """The version a step uses now, if one was recorded."""
        for row in self._versions(card_id, step_id):
            if row.status == ACTIVE:
                return row
        return None

    def record(self, card_id: str, step_id: str, doc: dict[str, Any]) -> ElementRow:
        """Save the locators a step was just compiled with as its active version.

        The previous active version becomes history, and a repair that was
        waiting is dropped, since the step no longer has the locators it was
        made for. Recording the same locators twice changes nothing.
        """
        versions = self._versions(card_id, step_id)
        current = next((row for row in versions if row.status == ACTIVE), None)
        if current is not None and current.locators == doc.get("locators"):
            return current
        self._set_status(
            [row.id for row in versions if row.status == ACTIVE], SUPERSEDED
        )
        self._set_status(
            [row.id for row in versions if row.status == PROPOSED], OUTDATED
        )
        latest = max((row.version for row in versions), default=0)
        return self._insert(card_id, step_id, latest + 1, ACTIVE, doc)

    def propose(
        self, card_id: str, step_id: str, doc: dict[str, Any]
    ) -> ElementRow | None:
        """Save a repair for the user to decide on; None when there is nothing new.

        Nothing new means the same repair is already waiting, or the user has
        already turned exactly this one down.
        """
        versions = self._versions(card_id, step_id)
        for row in versions:
            if row.status in (PROPOSED, REJECTED) and row.locators == doc.get(
                "locators"
            ):
                if row.status == PROPOSED or row.before == doc.get("before"):
                    return None
        self._set_status(
            [row.id for row in versions if row.status == PROPOSED], OUTDATED
        )
        latest = max((row.version for row in versions), default=0)
        return self._insert(card_id, step_id, latest + 1, PROPOSED, doc)

    def pending(self, card_id: str | None = None) -> list[ElementRow]:
        """Repairs waiting for a decision, oldest first."""
        if card_id is None:
            return self._select("status = ?", (PROPOSED,), "ORDER BY id")
        return self._select(
            "status = ? AND card_id = ?", (PROPOSED, card_id), "ORDER BY id"
        )

    def history(self, limit: int = 100) -> list[ElementRow]:
        """The most recent versions of every element, newest first."""
        return self._select("1 = 1", (), f"ORDER BY id DESC LIMIT {int(limit)}")

    def approve(self, row_id: int) -> None:
        """Make a proposal the active version; the old one becomes history."""
        row = self.get(row_id)
        if row is None:
            return
        versions = self._versions(row.card_id, row.step_id)
        self._set_status(
            [old.id for old in versions if old.status == ACTIVE], SUPERSEDED
        )
        self._set_status([row_id], ACTIVE)

    def close(self, row_id: int, status: str) -> None:
        """Settle a proposal without using it (``rejected`` or ``outdated``)."""
        self._set_status([row_id], status)


@dataclass
class Decision:
    """Result of approving or rejecting a repair."""

    success: bool = True
    error: str | None = None


def _targets_match(target: Target, before: list[dict[str, Any]]) -> bool:
    return locator_dicts(target) == before


def approve(store: LocatorStore, cards: CardStore, row_id: int) -> Decision:
    """Put a proposed repair into its card and make it the active version.

    The card is only changed when the step still has the locators the repair
    was made for; otherwise the proposal is closed as outdated.
    """
    row = store.get(row_id)
    if row is None or row.status != PROPOSED:
        return Decision(False, "That change is no longer waiting for a decision")
    loaded = cards.get(row.card_id)
    step = None
    if loaded.card is not None:
        step = next(
            (item for item in loaded.card.steps if item.id == row.step_id), None
        )
    compiled = step.compiled if step is not None else None
    target = (
        compiled.target
        if isinstance(compiled, CompiledAction | CompiledAssert | CompiledExtract)
        else None
    )
    if loaded.card is None or target is None or not _targets_match(target, row.before):
        store.close(row_id, OUTDATED)
        return Decision(
            False, "The step has changed since this repair was proposed; it was dropped"
        )
    try:
        locators = [Locator.model_validate(raw) for raw in row.locators]
    except ValidationError:
        locators = []
    if not locators:
        store.close(row_id, OUTDATED)
        return Decision(
            False, "The proposed locators could not be read; it was dropped"
        )
    target.primary, target.fallbacks = locators[0], locators[1:]
    cards.save(loaded.card)
    store.approve(row_id)
    return Decision()


def reject(store: LocatorStore, row_id: int) -> Decision:
    """Turn a proposed repair down; the card keeps its locators."""
    row = store.get(row_id)
    if row is None or row.status != PROPOSED:
        return Decision(False, "That change is no longer waiting for a decision")
    store.close(row_id, REJECTED)
    return Decision()
