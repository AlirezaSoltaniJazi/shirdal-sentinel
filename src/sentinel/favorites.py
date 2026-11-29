"""The cards a person marked as a favourite.

Favourites are personal, so they are kept beside the run history and not in
the card files, which may be shared.
"""

import json
from pathlib import Path


class Favorites:
    """A set of card ids, kept in one small JSON file."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def ids(self) -> set[str]:
        """Every favourite card id; an unreadable file counts as none."""
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except OSError, ValueError:
            return set()
        if not isinstance(raw, list):
            return set()
        return {item for item in raw if isinstance(item, str)}

    def _write(self, ids: set[str]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(sorted(ids), indent=2), encoding="utf-8")

    def toggle(self, card_id: str) -> bool:
        """Flip a card's favourite mark; True when it is a favourite now."""
        ids = self.ids()
        now = card_id not in ids
        if now:
            ids.add(card_id)
        else:
            ids.discard(card_id)
        self._write(ids)
        return now

    def discard(self, card_id: str) -> None:
        """Forget a card, for example after it was deleted."""
        ids = self.ids()
        if card_id in ids:
            ids.discard(card_id)
            self._write(ids)
