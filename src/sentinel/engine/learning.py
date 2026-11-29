"""Feeds the locator store while cards run.

When a step is compiled and then works, its element is recorded. When a replay
finds an element only through a fallback, the corrected locators are saved as a
proposal for the user to approve.
"""

from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlsplit

from sentinel.engine.driver import BrowserDriver
from sentinel.engine.locators import Learned, element_facts
from sentinel.locator_store import (
    ElementRow,
    LocatorStore,
    describe_locator,
    locator_dicts,
)
from sentinel.models import (
    Card,
    Compiled,
    CompiledAction,
    CompiledAssert,
    CompiledExtract,
    Step,
    Strategy,
    Target,
)


@dataclass
class Seen:
    """What a step's element and page looked like just before the step ran."""

    url: str = ""
    facts: dict[str, Any] = field(default_factory=dict)


def target_of(compiled: Compiled | None) -> Target | None:
    """The element a compiled step works on, if it has one."""
    if isinstance(compiled, CompiledAction | CompiledAssert | CompiledExtract):
        return compiled.target
    return None


def _page(url: str) -> dict[str, str]:
    parts = urlsplit(url)
    origin = f"{parts.scheme}://{parts.netloc}" if parts.netloc else ""
    return {"origin": origin, "path": parts.path}


class Learner:
    """Records elements and proposes repairs for one run."""

    def __init__(self, store: LocatorStore, order: tuple[Strategy, ...]) -> None:
        self._store = store
        self.order = order
        self.proposed: list[ElementRow] = []  # repairs this run put up for approval

    def look(self, driver: BrowserDriver, compiled: Compiled | None) -> Seen:
        """Note the page and the element before a step runs and may change both."""
        seen = Seen(url=driver.url())
        target = target_of(compiled)
        if target is not None:
            seen.facts = element_facts(driver, target.primary)
        return seen

    def _doc(self, card: Card, step: Step, index: int, url: str) -> dict[str, Any]:
        return {
            "card_name": card.name,
            "step_text": step.text,
            "step_index": index,
            **_page(url),
        }

    def learned(self, card: Card, step: Step, index: int, seen: Seen) -> None:
        """A freshly compiled step worked: its locators become the active version."""
        target = target_of(step.compiled)
        if target is None or not card.id:
            return
        doc = self._doc(card, step, index, seen.url)
        doc |= {
            "description": target.description,
            "facts": seen.facts,
            "locators": locator_dicts(target),
        }
        self._store.record(card.id, step.id, doc)

    def repaired(
        self, card: Card, step: Step, index: int, url: str, repair: Learned, used: str
    ) -> bool:
        """A fallback found the element: put the corrected locators up for approval.

        Returns True when a proposal is waiting for this step, new or not.
        """
        target = target_of(step.compiled)
        if target is None or not card.id:
            return False
        before = locator_dicts(target)
        after = locator_dicts(repair.target)
        if before == after:
            return False
        known = self._store.active(card.id, step.id)
        doc = self._doc(card, step, index, url)
        if known is None:
            # Compiled before the store existed: keep what the card had as the
            # first version, so the history shows both sides of the change.
            old_doc = {**doc, "description": target.description, "locators": before}
            known = self._store.record(card.id, step.id, old_doc)
        old = describe_locator(before[0])
        doc |= {
            "description": target.description,
            "facts": repair.facts,
            "before_facts": known.doc.get("facts", {}) if known else {},
            "locators": after,
            "before": before,
            "reason": f"{old} stopped matching; found by {used}",
        }
        row = self._store.propose(card.id, step.id, doc)
        if row is not None:
            self.proposed.append(row)
        return bool(self._store.pending(card.id))
