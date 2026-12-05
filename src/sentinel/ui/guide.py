"""The guide shown in the web app: its text, cut into sections.

The guide is written in English in ``guide.md``. A translation is a file of
its own, ``locales/guide/<code>.md``, with the same sections in the same order.
A translated heading keeps the English name it is linked by, in braces after
it: ``## Pasos {#steps}``, so ``/guide#steps`` finds it in every language.
"""

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from sentinel import i18n

_GUIDE = Path(__file__).parent / "guide.md"
GUIDE_TRANSLATIONS = i18n.LOCALES_DIR / "guide"
_NAMED = re.compile(r"^(?P<title>.*?)\s*\{#(?P<anchor>[a-z0-9-]+)\}\s*$")


@dataclass(frozen=True)
class Section:
    """One part of the guide: a heading and the text under it."""

    title: str
    anchor: str  # the name the section is linked by, as in ``/guide#accessibility``
    body: str  # Markdown


def anchor_of(title: str) -> str:
    """``Record a flow`` -> ``record-a-flow``."""
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def _heading(text: str) -> tuple[str, str]:
    """The title of a heading and the name it is linked by: the one written in
    braces after it, else one made from the title."""
    named = _NAMED.match(text)
    if named:
        return named["title"], named["anchor"]
    return text, anchor_of(text)


def split_sections(text: str) -> list[Section]:
    """Cut Markdown into the sections that start with a ``## `` heading."""
    sections: list[Section] = []
    heading, lines = "", []
    for line in [*text.splitlines(), "## "]:
        if line.startswith("## "):
            if heading:
                title, anchor = _heading(heading)
                body = "\n".join(lines).strip()
                sections.append(Section(title, anchor, body))
            heading, lines = line[3:].strip(), []
        else:
            lines.append(line)
    return sections


def translation_path(code: str) -> Path:
    """Where the guide in a language is kept."""
    return GUIDE_TRANSLATIONS / f"{code}.md"


@lru_cache(maxsize=len(i18n.LANGUAGES))
def _sections_in(code: str) -> tuple[Section, ...]:
    english = tuple(split_sections(_GUIDE.read_text(encoding="utf-8")))
    path = translation_path(code)
    if code == i18n.DEFAULT or not path.is_file():
        return english
    try:
        translated = tuple(split_sections(path.read_text(encoding="utf-8")))
    except OSError:
        return english
    # A translation that lost or moved a section would break the links to it.
    if [s.anchor for s in translated] != [s.anchor for s in english]:
        return english
    return translated


def guide_sections(code: str | None = None) -> tuple[Section, ...]:
    """The sections of the guide in a language, by default the one of the page
    being drawn; in English where there is no translation."""
    return _sections_in(code or i18n.current().code)
