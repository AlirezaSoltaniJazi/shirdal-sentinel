"""How long steps took to find their elements, worked out from past runs.

A run writes down, for every step that looks for an element, how long it was
until the element was there and which locator found it. The time counts from
when the step began to look, so the wait for a page that is still loading is
part of it: it is the time the step cost the run, not the speed of a locator
alone.
"""

from dataclasses import dataclass, field
from typing import Any

from sentinel.runs import RunRecord

LOOKED_AT = 300  # how many of the latest runs the times are taken from
KEPT = 50  # how many times of one step are kept, the latest first


@dataclass
class StepTimes:
    """One step of one card, and how long finding its element took of late."""

    card_id: str
    card_name: str
    step_id: str
    text: str
    platform: str
    locator: str  # the one that found the element in the latest run
    element: str = ""  # the saved element the step names, if it names one
    times: list[float] = field(default_factory=list)  # the latest first

    @property
    def runs(self) -> int:
        """How many runs the times are from."""
        return len(self.times)

    @property
    def usual(self) -> float:
        """The middle of the times: what a run can expect."""
        ordered = sorted(self.times)
        return ordered[len(ordered) // 2] if ordered else 0.0

    @property
    def slowest(self) -> float:
        """The longest it took."""
        return max(self.times, default=0.0)

    @property
    def latest(self) -> float:
        """How long it took in the latest run."""
        return self.times[0] if self.times else 0.0


def _timed(step: dict[str, Any]) -> bool:
    """True for a step that found its element in a run of its own card."""
    if step.get("auto") or step.get("found_ms") is None:
        return False
    return step.get("status") == "passed"


def step_times(records: list[RunRecord]) -> list[StepTimes]:
    """The times of every step in some runs, the slowest step first.

    ``records`` are taken as they come, the latest run first, as the store
    gives them. A step is told from another by its card and its own id.
    """
    found: dict[tuple[str, str], StepTimes] = {}
    for record in records:
        for step in record.steps:
            if not _timed(step):
                continue
            key = (record.card_id, str(step.get("step_id") or ""))
            entry = found.get(key)
            if entry is None:
                entry = found[key] = StepTimes(
                    card_id=record.card_id,
                    card_name=record.card_name,
                    step_id=key[1],
                    text=str(step.get("text") or ""),
                    platform=str(step.get("platform") or record.platform),
                    locator=str(step.get("found_with") or ""),
                    element=str(step.get("element") or ""),
                )
            if len(entry.times) < KEPT:
                entry.times.append(float(step["found_ms"]))
    return sorted(
        found.values(),
        key=lambda entry: (-entry.usual, entry.card_name.lower(), entry.text),
    )


def narrowed(
    entries: list[StepTimes], platform: str = "", words: str = ""
) -> list[StepTimes]:
    """The steps of one platform that have every word: in the card's name,
    the step, its locator or the saved element it names."""
    wanted = words.lower().split()
    kept = []
    for entry in entries:
        if platform and entry.platform != platform:
            continue
        text = " ".join(
            [entry.card_name, entry.text, entry.locator, entry.element]
        ).lower()
        if all(word in text for word in wanted):
            kept.append(entry)
    return kept
