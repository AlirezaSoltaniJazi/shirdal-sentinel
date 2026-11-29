"""Setting up a folder to work with Sentinel: example cards and what git ignores."""

import shutil
from dataclasses import dataclass, field
from pathlib import Path

from sentinel.cards import CARD_SUFFIX
from sentinel.config import load_settings

# What Sentinel writes that must not be committed: run data, personal cards,
# secrets, and the web app's own storage.
IGNORED: tuple[str, ...] = (".sentinel/", "cards/local/", ".env", ".nicegui/")
_HEADING = "# Sentinel: run data, personal cards and secrets"


@dataclass
class Setup:
    """What setting up a project did."""

    cards_dir: Path
    copied: list[str] = field(default_factory=list)  # example cards that were added
    kept: list[str] = field(default_factory=list)  # ones that were already there
    ignored: list[str] = field(default_factory=list)  # lines added to .gitignore


def examples_dir() -> Path:
    """Where the example cards are: inside an installed copy, or in a checkout."""
    packaged = Path(__file__).resolve().parent / "examples"
    return (
        packaged if packaged.is_dir() else Path(__file__).resolve().parents[2] / "cards"
    )


def example_cards() -> list[Path]:
    """The example cards that come with Sentinel."""
    return sorted(examples_dir().glob(f"*{CARD_SUFFIX}"))


def ignore_lines(text: str) -> list[str]:
    """The lines a ``.gitignore`` with this text still needs."""
    present = {line.strip().lstrip("/") for line in text.splitlines()}
    return [line for line in IGNORED if line not in present]


def set_up(root: Path, examples: bool = True) -> Setup:
    """Make ``root`` ready: a cards folder, the example cards, and git ignores.

    Nothing that is already there is replaced: an example card of the same
    file name is kept as it is, and ``.gitignore`` only gets the lines it lacks.
    """
    settings = load_settings(root)
    done = Setup(cards_dir=settings.cards_dir)
    settings.cards_dir.mkdir(parents=True, exist_ok=True)
    for source in example_cards() if examples else []:
        target = settings.cards_dir / source.name
        if target.exists():
            done.kept.append(source.name)
        elif source.resolve() != target.resolve():
            shutil.copyfile(source, target)
            done.copied.append(source.name)
    ignore = settings.root / ".gitignore"
    text = ignore.read_text(encoding="utf-8") if ignore.is_file() else ""
    done.ignored = ignore_lines(text)
    if done.ignored:
        start = text if not text or text.endswith("\n") else text + "\n"
        block = "\n".join([_HEADING, *done.ignored])
        ignore.write_text(f"{start}{'\n' if start else ''}{block}\n", encoding="utf-8")
    return done
