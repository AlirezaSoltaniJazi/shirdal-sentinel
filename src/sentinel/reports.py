"""Turns run history into the numbers shown on the dashboard."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Any

from sentinel.runs import RunRecord

RANGES: tuple[int, ...] = (7, 30, 90)
_RECENT = 10
_BAD = ("failed", "error")


@dataclass
class DayStats:
    """Results of the runs started on one calendar day."""

    day: date
    passed: int = 0
    failed: int = 0
    error: int = 0

    @property
    def total(self) -> int:
        """All runs of the day."""
        return self.passed + self.failed + self.error


@dataclass
class CardStats:
    """How one card did over the period."""

    card_id: str
    name: str
    runs: int = 0
    passed: int = 0
    total_duration_ms: int = 0
    cost_usd: float = 0.0
    last_status: str = ""
    last_started_at: str = ""
    last_run_id: str = ""
    recent: list[str] = field(default_factory=list)  # oldest first, at most 10

    @property
    def pass_rate(self) -> float:
        """Share of runs that passed, 0 to 1."""
        return self.passed / self.runs if self.runs else 0.0

    @property
    def avg_duration_ms(self) -> int:
        """Mean run time."""
        return self.total_duration_ms // self.runs if self.runs else 0

    @property
    def flaky(self) -> bool:
        """True when recent results keep flipping between pass and not-pass."""
        outcomes = [status == "passed" for status in self.recent]
        flips = sum(1 for a, b in zip(outcomes, outcomes[1:]) if a != b)
        return flips >= 3  # one isolated failure already makes two flips


# What the card table can be ordered by: how the value of a card is read, and
# whether the first click on the column puts the largest value on top.
CARD_SORTS: dict[str, tuple[Callable[[CardStats], Any], bool]] = {
    "name": (lambda card: card.name.lower(), False),
    "pass_rate": (lambda card: card.pass_rate, False),  # weakest first
    "runs": (lambda card: card.runs, True),
    "avg_time": (lambda card: card.avg_duration_ms, True),
    "cost": (lambda card: card.cost_usd, True),
    "last_run": (lambda card: card.last_started_at, True),  # newest first
}
DEFAULT_CARD_SORT = "last_run"


def sort_cards(
    cards: Iterable[CardStats],
    by: str = DEFAULT_CARD_SORT,
    descending: bool | None = None,
) -> list[CardStats]:
    """Order the cards of a report by one column.

    Args:
        cards: The cards to order.
        by: A key of ``CARD_SORTS``; an unknown one means the default.
        descending: Largest value first. None: the column's own first order.

    Returns:
        A new list. Cards with the same value stay in alphabetical order.
    """
    value, largest_first = CARD_SORTS.get(by, CARD_SORTS[DEFAULT_CARD_SORT])
    by_name = sorted(cards, key=lambda card: card.name.lower())
    reverse = largest_first if descending is None else descending
    return sorted(by_name, key=value, reverse=reverse)


@dataclass
class StepFailure:
    """A step that stopped runs during the period."""

    card_id: str
    card_name: str
    step_text: str
    count: int
    last_message: str
    last_run_id: str


@dataclass
class ViolationStats:
    """An accessibility rule that was broken during the period."""

    rule: str
    help: str
    impact: str
    runs: int
    elements: int


@dataclass
class Report:
    """Everything the dashboard shows for one period."""

    days: int
    total: int = 0
    passed: int = 0
    failed: int = 0
    error: int = 0
    healed: int = 0
    total_duration_ms: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    previous_total: int = 0
    previous_passed: int = 0
    daily: list[DayStats] = field(default_factory=list)
    cards: list[CardStats] = field(default_factory=list)
    step_failures: list[StepFailure] = field(default_factory=list)
    violations: list[ViolationStats] = field(default_factory=list)

    @property
    def pass_rate(self) -> float | None:
        """Share of runs that passed, or None when nothing ran."""
        return self.passed / self.total if self.total else None

    @property
    def pass_rate_change(self) -> float | None:
        """Pass rate minus the previous period's, in points; None if unknown."""
        if not self.total or not self.previous_total:
            return None
        previous = self.previous_passed / self.previous_total
        return (self.passed / self.total - previous) * 100

    @property
    def avg_duration_ms(self) -> int:
        """Mean run time over the period."""
        return self.total_duration_ms // self.total if self.total else 0


def _local(stamp: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(stamp)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone()


def period_start(days: int, now: datetime | None = None) -> datetime:
    """Midnight (local time) at the start of a period of ``days`` ending today."""
    today = (now or datetime.now(UTC)).astimezone()
    start = today.replace(hour=0, minute=0, second=0, microsecond=0)
    return start - timedelta(days=days - 1)


def _add_step_findings(
    record: RunRecord,
    failures: dict[tuple[str, str], StepFailure],
    violations: dict[str, ViolationStats],
) -> None:
    for step in record.steps:
        if step.get("status") in _BAD:
            key = (record.card_id, step.get("text", ""))
            entry = failures.setdefault(
                key, StepFailure(record.card_id, record.card_name, key[1], 0, "", "")
            )
            entry.count += 1
            entry.last_message = step.get("message", "")
            entry.last_run_id = record.id
        for detail in step.get("details") or []:
            if "level" in detail:
                continue  # a localization finding, not an accessibility rule
            rule = detail.get("id", "")
            found = violations.setdefault(
                rule,
                ViolationStats(
                    rule, detail.get("help", ""), detail.get("impact", "minor"), 0, 0
                ),
            )
            found.runs += 1
            found.elements += int(detail.get("nodes", 0))


def build_report(
    records: list[RunRecord], days: int, now: datetime | None = None
) -> Report:
    """Summarise ``records`` for the last ``days`` days.

    Runs from the ``days`` before that are only counted for the comparison with
    the previous period; anything older is ignored.
    """
    start = period_start(days, now)
    previous_start = start - timedelta(days=days)
    report = Report(days=days)
    by_day = {
        (start + timedelta(days=offset)).date(): DayStats(
            (start + timedelta(days=offset)).date()
        )
        for offset in range(days)
    }
    cards: dict[str, CardStats] = {}
    failures: dict[tuple[str, str], StepFailure] = {}
    violations: dict[str, ViolationStats] = {}
    for record in sorted(records, key=lambda item: (item.started_at, item.id)):
        when = _local(record.started_at)
        if when is None or when < previous_start:
            continue
        passed = record.status == "passed"
        if when < start:
            report.previous_total += 1
            report.previous_passed += int(passed)
            continue
        status = record.status if record.status in ("passed", "failed") else "error"
        report.total += 1
        setattr(report, status, getattr(report, status) + 1)
        report.healed += int(record.healed)
        report.total_duration_ms += record.duration_ms
        report.input_tokens += record.input_tokens
        report.output_tokens += record.output_tokens
        report.cost_usd += record.cost_usd
        day = by_day.get(when.date())
        if day is not None:
            setattr(day, status, getattr(day, status) + 1)
        card = cards.setdefault(
            record.card_id, CardStats(record.card_id, record.card_name)
        )
        card.name = record.card_name
        card.runs += 1
        card.passed += int(passed)
        card.total_duration_ms += record.duration_ms
        card.cost_usd += record.cost_usd
        card.last_status = status
        card.last_started_at = record.started_at
        card.last_run_id = record.id
        card.recent = [*card.recent, status][-_RECENT:]
        _add_step_findings(record, failures, violations)
    report.daily = list(by_day.values())
    report.cards = sort_cards(cards.values())
    report.step_failures = sorted(failures.values(), key=lambda item: -item.count)[:8]
    report.violations = sorted(violations.values(), key=lambda item: -item.elements)[:8]
    return report
