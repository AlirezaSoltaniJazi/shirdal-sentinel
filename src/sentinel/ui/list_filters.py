"""Which runs, locator versions, profiles and cards a page's filters let through."""

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from sentinel.cards import CardLoad
from sentinel.i18n import later
from sentinel.locator_store import ElementRow
from sentinel.reports import period_start
from sentinel.runs import RunRecord

RUN_STATUSES: dict[str, str] = {
    "failed": later("Failed"),
    "error": later("Could not run"),
    "stopped": later("Stopped"),
    "passed": later("Passed"),
}
RUN_MARKS: dict[str, str] = {
    "repaired": later("Repaired"),
    "claude": later("Used Claude"),
    "video": later("Has a video"),
    "languages": later("Several languages"),
}
RUN_PERIODS: dict[int, str] = {
    0: later("All time"),
    1: later("Today"),
    7: later("Last 7 days"),
    30: later("Last 30 days"),
}
RUN_SORTS: dict[str, str] = {
    "newest": later("Newest first"),
    "oldest": later("Oldest first"),
    "longest": later("Longest first"),
    "cost": later("Most Claude spend first"),
}
LOCATOR_STATUSES: dict[str, str] = {
    "active": later("In use"),
    "superseded": later("Replaced"),
    "rejected": later("Rejected"),
    "outdated": later("Dropped"),
}
PROFILE_USES: dict[str, str] = {
    "used": later("Used by a card"),
    "unused": later("Not used"),
}


def has_words(text: str, query: str) -> bool:
    """True when a text holds every word of what was typed, in any case."""
    lowered = text.casefold()
    return all(word in lowered for word in query.casefold().split())


@dataclass
class RunsView:
    """What the Runs page shows: the filters and the order."""

    text: str = ""
    statuses: list[str] = field(default_factory=list)
    marks: list[str] = field(default_factory=list)
    days: int = 0
    sort: str = "newest"

    @property
    def filtering(self) -> bool:
        """True when a filter may hide runs."""
        return bool(self.text.strip() or self.statuses or self.marks or self.days)

    def to_dict(self) -> dict[str, Any]:
        """Plain form, kept in the browser between visits."""
        return {
            "text": self.text,
            "statuses": list(self.statuses),
            "marks": list(self.marks),
            "days": self.days,
            "sort": self.sort,
        }


def runs_view_from(stored: Any) -> RunsView:
    """The view kept from an earlier visit; anything unknown in it is dropped."""
    raw = stored if isinstance(stored, dict) else {}

    def names(key: str, known: dict[str, str]) -> list[str]:
        values = raw.get(key) if isinstance(raw.get(key), list) else []
        return [value for value in values if value in known]

    return RunsView(
        text=str(raw.get("text") or ""),
        statuses=names("statuses", RUN_STATUSES),
        marks=names("marks", RUN_MARKS),
        days=raw.get("days") if raw.get("days") in RUN_PERIODS else 0,
        sort=raw.get("sort") if raw.get("sort") in RUN_SORTS else "newest",
    )


def run_status(record: RunRecord) -> str:
    """The result a run is filed under."""
    return record.status if record.status in RUN_STATUSES else "error"


def run_marks(record: RunRecord) -> set[str]:
    """The marks a run carries, as keys of ``RUN_MARKS``."""
    languages = {step.get("language") for step in record.steps if step.get("language")}
    checks = {
        "repaired": record.healed,
        "claude": bool(record.input_tokens or record.output_tokens),
        "video": bool(record.video or record.videos),
        "languages": len(languages) > 1,
    }
    return {mark for mark, holds in checks.items() if holds}


def run_counts(records: list[RunRecord]) -> tuple[Counter[str], Counter[str]]:
    """How many runs stand behind each result chip and each mark chip."""
    statuses: Counter[str] = Counter(run_status(record) for record in records)
    marks: Counter[str] = Counter()
    for record in records:
        marks.update(run_marks(record))
    return statuses, marks


def filter_runs(
    records: list[RunRecord], view: RunsView, now: datetime | None = None
) -> list[RunRecord]:
    """The runs to show, in the chosen order.

    Result chips widen the choice (failed or stopped); marks narrow it.
    """
    since = ""
    if view.days:
        since = period_start(view.days, now).astimezone().isoformat(timespec="seconds")
    kept = []
    for record in records:
        if not has_words(f"{record.card_name} {record.card_id}", view.text):
            continue
        if view.statuses and run_status(record) not in view.statuses:
            continue
        if not set(view.marks) <= run_marks(record):
            continue
        if since and _local(record.started_at) < since:
            continue
        kept.append(record)
    orders = {
        "newest": lambda record: record.started_at,
        "oldest": lambda record: record.started_at,
        "longest": lambda record: record.duration_ms,
        "cost": lambda record: record.cost_usd,
    }
    return sorted(kept, key=orders[view.sort], reverse=view.sort != "oldest")


def _local(stamp: str) -> str:
    """A stored time in this computer's time zone, for comparing with a day's start."""
    try:
        return datetime.fromisoformat(stamp).astimezone().isoformat(timespec="seconds")
    except ValueError:
        return stamp


def filter_elements(
    rows: list[ElementRow], text: str, statuses: list[str]
) -> list[ElementRow]:
    """The locator versions whose card, step, page or locators hold what was typed."""
    kept = []
    for row in rows:
        if statuses and row.status not in statuses:
            continue
        about = " ".join(
            [
                str(row.doc.get("card_name", "")),
                str(row.doc.get("step_text", "")),
                row.card_id,
                row.page,
                " ".join(str(raw.get("value", "")) for raw in row.locators),
            ]
        )
        if has_words(about, text):
            kept.append(row)
    return kept


def filter_profiles(
    profiles: list[tuple[Any, list[str]]], text: str, uses: list[str]
) -> list[tuple[Any, list[str]]]:
    """The profiles to show; each comes with the names of the cards that use it."""
    kept = []
    for profile, cards in profiles:
        use = "used" if cards else "unused"
        if uses and use not in uses:
            continue
        if has_words(f"{profile.name} {profile.url} {' '.join(cards)}", text):
            kept.append((profile, cards))
    return kept


def cards_matching(
    loads: list[CardLoad], group: str, tags: list[str], text: str
) -> set[str] | None:
    """The ids of the cards a report is narrowed to; None when it is not narrowed.

    A card must be in the group, carry at least one of the tags, and hold what
    was typed in its name.
    """
    if not (group or tags or text.strip()):
        return None
    found = set()
    for load in loads:
        card = load.card
        if card is None:
            continue
        if group and card.group.strip() != group:
            continue
        if tags and not set(tags) & set(card.tags):
            continue
        if has_words(card.name, text):
            found.add(card.id)
    return found
