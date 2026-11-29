"""The guide shown in the web app: its text, cut into sections."""

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

_GUIDE = Path(__file__).parent / "guide.md"


@dataclass(frozen=True)
class Section:
    """One part of the guide: a heading and the text under it."""

    title: str
    anchor: str  # the name the section is linked by, as in ``/guide#accessibility``
    body: str  # Markdown


def anchor_of(title: str) -> str:
    """``Record a flow`` -> ``record-a-flow``."""
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def split_sections(text: str) -> list[Section]:
    """Cut Markdown into the sections that start with a ``## `` heading."""
    sections: list[Section] = []
    title, lines = "", []
    for line in [*text.splitlines(), "## "]:
        if line.startswith("## "):
            if title:
                body = "\n".join(lines).strip()
                sections.append(Section(title, anchor_of(title), body))
            title, lines = line[3:].strip(), []
        else:
            lines.append(line)
    return sections


@lru_cache(maxsize=1)
def guide_sections() -> tuple[Section, ...]:
    """The sections of the guide, read once."""
    return tuple(split_sections(_GUIDE.read_text(encoding="utf-8")))
