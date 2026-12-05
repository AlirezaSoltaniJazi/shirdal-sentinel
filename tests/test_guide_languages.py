"""The guide in every language: the same sections, linked by the same names,
with the commands and code left exactly as they are in English."""

import re
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

import pytest

from sentinel.i18n import DEFAULT, LANGUAGES, speaking
from sentinel.ui import guide
from sentinel.ui.guide import guide_sections, translation_path

OTHERS = [code for code in LANGUAGES if code != DEFAULT]
ENGLISH = Path(guide.__file__).parent / "guide.md"
_FENCED = re.compile(r"^ *```.*?^ *```", re.S | re.M)
_INLINE = re.compile(r"`[^`\n]+`")


def fenced(text: str) -> list[str]:
    """The blocks of code, each without the spaces it is indented by."""
    return [
        "\n".join(line.strip() for line in block.splitlines())
        for block in _FENCED.findall(text)
    ]


def inline(text: str) -> Counter[str]:
    """What is written as code inside the lines of text."""
    return Counter(_INLINE.findall(_FENCED.sub("", text)))


def shape(text: str) -> list[tuple[int, int]]:
    """For each section, how many headings and table rows it has."""
    return [
        (body.count("\n### "), body.count("\n|"))
        for body in re.split(r"^## ", text, flags=re.M)
    ]


@pytest.fixture(name="fresh")
def fixture_fresh() -> Iterator[None]:
    guide._sections_in.cache_clear()  # pylint: disable=protected-access
    yield
    guide._sections_in.cache_clear()  # pylint: disable=protected-access


@pytest.mark.parametrize("code", OTHERS)
def test_a_language_has_the_whole_guide(code: str, fresh: None) -> None:
    del fresh
    english = ENGLISH.read_text(encoding="utf-8")
    text = translation_path(code).read_text(encoding="utf-8")
    assert text.endswith("\n") and not text.endswith("\n\n")
    ours, theirs = guide_sections(DEFAULT), guide_sections(code)
    # The same sections, in the same order, under the same names for links.
    assert [s.anchor for s in theirs] == [s.anchor for s in ours]
    assert all(s.body for s in theirs)
    # The headings are translated, not copied.
    same = [s.title for s, e in zip(theirs, ours) if s.title == e.title]
    assert len(same) <= 1, same
    # Commands, code and values a card is written with stay as they are.
    assert fenced(text) == fenced(english)
    assert inline(text) == inline(english), inline(text) ^ inline(english)
    assert shape(text) == shape(english)
    # And the words around them are not left in English.
    prose = _FENCED.sub("", english).splitlines()
    lines = {line.strip() for line in prose if len(line.split()) > 4}
    kept = [
        line for line in _FENCED.sub("", text).splitlines() if line.strip() in lines
    ]
    kept = [line for line in kept if not line.strip().startswith(("|", "`"))]
    assert len(kept) <= 3, kept


def test_the_guide_is_read_in_the_language_of_the_page(fresh: None) -> None:
    del fresh
    with speaking("de"):
        german = guide_sections()
    assert german == guide_sections("de") != guide_sections()
    assert german[0].anchor == "start-here" and german[0].title != "Start here"


def test_a_translation_that_lost_a_section_is_not_used(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fresh: None
) -> None:
    del fresh
    monkeypatch.setattr(guide, "GUIDE_TRANSLATIONS", tmp_path)
    (tmp_path / "de.md").write_text("## Fang hier an {#start-here}\n\nText.\n")
    assert guide_sections("de") == guide_sections(DEFAULT)
    guide._sections_in.cache_clear()  # pylint: disable=protected-access
    (tmp_path / "nl.md").unlink(missing_ok=True)
    assert guide_sections("nl") == guide_sections(DEFAULT)


def test_a_heading_keeps_the_name_it_is_linked_by() -> None:
    (one,) = guide.split_sections("## Geheimnisse {#secrets}\n\nText.\n")
    assert (one.title, one.anchor, one.body) == ("Geheimnisse", "secrets", "Text.")
