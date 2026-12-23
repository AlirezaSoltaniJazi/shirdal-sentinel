"""Reading and writing card files (``<id>.card.yaml``)."""

import re
import threading
import time
from dataclasses import dataclass
from pathlib import Path

import yaml
from pydantic import ValidationError

from sentinel.models import Card

CARD_SUFFIX = ".card.yaml"
# Written into the folder of personal cards, so git leaves it alone whatever
# the project's own .gitignore says.
_KEEP_OUT_OF_GIT = "# Personal Sentinel cards: never committed.\n*\n"


class _CardDumper(yaml.SafeDumper):
    """Writes multi-line text, such as a free card's description, as a block."""


def _represent_text(dumper: yaml.SafeDumper, text: str) -> yaml.ScalarNode:
    style = "|" if "\n" in text else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", text, style=style)


class _OneLine(dict[str, object]):
    """A mapping written on a single line, such as a fallback locator."""


def _represent_one_line(dumper: yaml.SafeDumper, data: _OneLine) -> yaml.MappingNode:
    return dumper.represent_mapping("tag:yaml.org,2002:map", data, flow_style=True)


_CardDumper.add_representer(str, _represent_text)
_CardDumper.add_representer(_OneLine, _represent_one_line)


@dataclass
class CardLoad:
    """Result of loading one card file."""

    card: Card | None = None
    error: str | None = None
    permanent: bool = False  # set by the store: the file is in the committed folder
    created: float = 0.0  # set by the store: when the file was made, in seconds

    @property
    def success(self) -> bool:
        """True when the file held a valid card."""
        return self.card is not None


@dataclass
class MoveResult:
    """Outcome of making a card permanent or personal."""

    success: bool = True
    error: str | None = None


def card_id_from_path(path: Path) -> str:
    """``cards/search-box.card.yaml`` -> ``search-box``."""
    return path.name.removesuffix(CARD_SUFFIX)


def slugify(name: str) -> str:
    """Turn a card name into a safe file stem."""
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "card"


def _short_error(error: ValidationError) -> str:
    parts = []
    for item in error.errors()[:5]:
        where = ".".join(str(piece) for piece in item["loc"])
        parts.append(f"{where}: {item['msg']}")
    return "; ".join(parts)


def load_card(path: Path) -> CardLoad:
    """Load and validate one card file."""
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        return CardLoad(error=f"Cannot read {path.name}: {error}")
    if not isinstance(raw, dict):
        return CardLoad(error=f"{path.name} is not a card (expected a mapping)")
    raw.pop("id", None)
    try:
        card = Card.model_validate(raw)
    except ValidationError as error:
        return CardLoad(error=f"{path.name} is invalid: {_short_error(error)}")
    card.id = card_id_from_path(path)
    return CardLoad(card=card)


def dump_card(card: Card) -> str:
    """Serialise a card to YAML, leaving out defaults to keep files readable."""
    data = card.model_dump(mode="json", exclude_defaults=True, exclude={"id"})
    data.setdefault("name", card.name)
    if card.accessibility is not None:
        # Written out even when it is the default, so the file says what is checked.
        chosen = {"standard": card.accessibility.standard}
        data["accessibility"] = chosen | data.get("accessibility", {})
    if data.get("data"):
        data["data"] = [_OneLine(row) for row in data["data"]]
    for raw_step, step in zip(data.get("steps", []), card.steps, strict=True):
        raw_step.setdefault("text", step.text)
        others = raw_step.get("options", {}).get("fallbacks")
        if isinstance(others, list):
            # As for a compiled step below: one line for each fallback.
            raw_step["options"]["fallbacks"] = [
                _OneLine(item) if isinstance(item, dict) else item for item in others
            ]
        if step.compiled is not None:
            raw_step["compiled"] = {
                "kind": step.compiled.kind,
                **raw_step.get("compiled", {}),
            }
            # An element can have up to nine fallbacks: one line each keeps the
            # card readable.
            target = raw_step["compiled"].get("target") or {}
            if target.get("fallbacks"):
                target["fallbacks"] = [_OneLine(item) for item in target["fallbacks"]]
    return yaml.dump(
        data, Dumper=_CardDumper, sort_keys=False, allow_unicode=True, width=100
    )


def save_card(card: Card, path: Path) -> None:
    """Write a card file, creating the folder if needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    # Written where it lies, so the file stays the one it was: when it was
    # made is read from it. One who reads it in this moment looks again.
    path.write_text(dump_card(card), encoding="utf-8")
    # Read afresh the next time, even where the file's time is kept coarsely.
    with _READ_LOCK:
        _READ.pop(path, None)


# How often a file is read again when it changed while it was read, or was
# empty: a run saves a card while the web app reads it, and writing a file
# takes a moment in which it is empty, then half there.
_READ_TRIES = 10
_READ_AGAIN_SECONDS = 0.02
# Each card file as it was last read, with what the file looked like then.
# The pages ask for every card again and again: the board, the search, the
# dashboard. A file is read and checked again only when it has changed.
_READ: dict[Path, tuple[tuple[int, int], CardLoad]] = {}
_READ_LOCK = threading.Lock()


def _looks(path: Path) -> tuple[int, int] | None:
    """What a file looks like without reading it: when it was written and
    how long it is. None when it is not there."""
    try:
        facts = path.stat()
    except OSError:
        return None
    return facts.st_mtime_ns, facts.st_size


def _loaded(path: Path) -> CardLoad:
    """A card file as ``load_card`` reads it, read again only when the file
    changed. Each asker gets a card of its own, to change as it likes."""
    seen = _looks(path)
    if seen is None:
        with _READ_LOCK:
            _READ.pop(path, None)
        return load_card(path)
    with _READ_LOCK:
        kept = _READ.get(path)
    if kept is None or kept[0] != seen:
        load = load_card(path)
        for _ in range(_READ_TRIES):
            after = _looks(path)
            # Whole when it did not change while it was read, and was not
            # caught empty between being emptied and being written.
            if after == seen and (load.card is not None or seen[1] > 0):
                break
            time.sleep(_READ_AGAIN_SECONDS)
            seen = _looks(path) or seen
            load = load_card(path)
        kept = (seen, load)
        with _READ_LOCK:
            _READ[path] = kept
    load = kept[1]
    card = load.card.model_copy(deep=True) if load.card is not None else None
    return CardLoad(card=card, error=load.error)


def _forget_gone(folders: tuple[Path | None, ...], there: list[Path]) -> None:
    """Let go of what was read from files that are no longer in these
    folders: a card that was deleted, renamed or moved."""
    kept = set(there)
    with _READ_LOCK:
        for path in [path for path in _READ if path.parent in folders]:
            if path not in kept:
                del _READ[path]


def _made_at(path: Path) -> float:
    """When a card file was made; where that is not kept, when it last changed."""
    try:
        times = path.stat()
    except OSError:
        return 0.0
    return float(getattr(times, "st_birthtime", times.st_mtime))


class CardStore:
    """All cards of a project.

    Permanent cards live in ``cards_dir``, the folder that is committed, so
    everyone on the project gets them. Personal cards live in ``local_dir``,
    which git never sees: they exist on this computer only. A new card is
    personal until it is made permanent. Without a ``local_dir`` there is one
    folder and every card is permanent.
    """

    def __init__(self, cards_dir: Path, local_dir: Path | None = None) -> None:
        self.cards_dir = cards_dir
        self.local_dir = local_dir

    def _file(self, folder: Path, card_id: str) -> Path:
        # Ids are slugs, so no path tricks.
        return folder / f"{slugify(card_id)}{CARD_SUFFIX}"

    def find(self, card_id: str) -> Path | None:
        """The file of an existing card; a personal card hides a permanent twin."""
        for folder in (self.local_dir, self.cards_dir):
            if folder is not None and self._file(folder, card_id).is_file():
                return self._file(folder, card_id)
        return None

    def hides(self, path: Path) -> Path | None:
        """The personal card that is used in place of this file, if there is one."""
        if self.local_dir is None or path.parent.resolve() != self.cards_dir.resolve():
            return None
        twin = self.local_dir / path.name
        return twin if twin.is_file() else None

    def path_for(self, card_id: str) -> Path:
        """File path of a card id: where it is, or where a new card would go."""
        return self.find(card_id) or self._file(
            self.local_dir or self.cards_dir, card_id
        )

    def is_permanent(self, card_id: str) -> bool:
        """True when the card's file is in the committed folder."""
        return self.path_for(card_id).parent == self.cards_dir

    def paths(self) -> list[Path]:
        """Every card file, sorted by card id."""
        found: dict[str, Path] = {}
        for folder in (self.cards_dir, self.local_dir):
            if folder is not None and folder.is_dir():
                for path in folder.glob(f"*{CARD_SUFFIX}"):
                    found[card_id_from_path(path)] = path
        return [found[card_id] for card_id in sorted(found)]

    def list(self) -> list[CardLoad]:
        """Load every card; broken files come back with an error instead."""
        paths = self.paths()
        _forget_gone((self.cards_dir, self.local_dir), paths)
        return [self._load(path) for path in paths]

    def _load(self, path: Path) -> CardLoad:
        loaded = _loaded(path)
        loaded.permanent = path.parent == self.cards_dir
        loaded.created = _made_at(path)
        return loaded

    def get(self, card_id: str) -> CardLoad:
        """Load one card by id."""
        path = self.find(card_id)
        if path is None:
            return CardLoad(error=f"No card named '{card_id}'")
        return self._load(path)

    def save(self, card: Card, permanent: bool = False) -> Path:
        """Save a card under its id, giving it one from its name if needed.

        An existing card stays in the folder it is in. ``permanent`` only
        decides where a new card goes.
        """
        if not card.id:
            card.id = self.unique_id(card.name)
        path = self.find(card.id)
        if path is None:
            folder = self.cards_dir if permanent else self.local_dir or self.cards_dir
            path = self._file(folder, card.id)
        self._keep_out_of_git(path.parent)
        save_card(card, path)
        return path

    def set_permanent(self, card_id: str, permanent: bool) -> MoveResult:
        """Move a card to the committed folder, or back to the personal one."""
        path = self.find(card_id)
        if path is None:
            return MoveResult(success=False, error=f"No card named '{card_id}'")
        if self.local_dir is None:
            return MoveResult(
                success=False, error="This project has no folder for personal cards"
            )
        target = self._file(self.cards_dir if permanent else self.local_dir, card_id)
        if target == path:
            return MoveResult()
        if target.exists():
            return MoveResult(
                success=False,
                error=f"{target.parent.name}/{target.name} already exists",
            )
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            self._keep_out_of_git(target.parent)
            path.rename(target)
        except OSError as error:
            return MoveResult(success=False, error=f"Could not move the card: {error}")
        return MoveResult()

    def _keep_out_of_git(self, folder: Path) -> None:
        if folder != self.local_dir or folder == self.cards_dir:
            return
        marker = folder / ".gitignore"
        if not marker.exists():
            folder.mkdir(parents=True, exist_ok=True)
            marker.write_text(_KEEP_OUT_OF_GIT, encoding="utf-8")

    def delete(self, card_id: str) -> bool:
        """Remove a card file; False when it did not exist."""
        path = self.find(card_id)
        if path is None:
            return False
        path.unlink()
        return True

    def unique_id(self, name: str) -> str:
        """A slug of ``name`` that no existing card uses, in either folder."""
        base = slugify(name)
        candidate, number = base, 2
        while self.find(candidate) is not None:
            candidate = f"{base}-{number}"
            number += 1
        return candidate
