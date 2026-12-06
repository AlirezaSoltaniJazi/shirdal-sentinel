"""The documentation in other languages, under ``docs/<code>/``.

A translated page keeps everything a reader copies or follows exactly as the
English page has it: its code, its commands, its sections and tables, and
where its links lead. A page that is not translated yet is linked in English.
"""

import re
from collections import Counter
from pathlib import Path

import pytest

from sentinel.i18n import DEFAULT, LANGUAGES

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
OTHERS = [code for code in LANGUAGES if code != DEFAULT]
ENGLISH = sorted(path.name for path in DOCS.glob("*.md"))
# For people who work on Sentinel's code, and so kept in English.
UNTRANSLATED = {"development.md"}
# Pages named after a part of the app, whose name is not translated.
SAME_TITLE = {"inspector.md"}

_FENCED = re.compile(r"^ *```.*?^ *```", re.S | re.M)
_INLINE = re.compile(r"`[^`\n]+`")
_LINK = re.compile(r"\]\(([^)\s]+)\)")
_ANCHOR = re.compile(r'<a id="([a-z0-9-]+)"></a>')


def pages(code: str) -> list[str]:
    return sorted(p.name for p in (DOCS / code).glob("*.md") if p.name != "README.md")


def fenced(text: str) -> list[str]:
    return [
        "\n".join(line.strip() for line in block.splitlines())
        for block in _FENCED.findall(text)
    ]


def inline(text: str) -> Counter[str]:
    return Counter(_INLINE.findall(_FENCED.sub("", text)))


def shape(text: str) -> list[tuple[int, int]]:
    """For each section, how many sub-headings and table rows it has."""
    return [
        (body.count("\n### "), body.count("\n|"))
        for body in re.split(r"^## ", text, flags=re.M)
    ]


def anchors(path: Path) -> set[str]:
    """The names a link can point to inside a page, as GitHub makes them."""
    text = _FENCED.sub("", path.read_text(encoding="utf-8"))
    names = set(_ANCHOR.findall(text))
    for heading in re.findall(r"^#+ (.+)$", text, flags=re.M):
        names.add(re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-"))
    return names


def links(path: Path) -> list[tuple[Path, str]]:
    """Where the links of a page lead: a file of the repository and an anchor."""
    found = []
    for target in _LINK.findall(_FENCED.sub("", path.read_text(encoding="utf-8"))):
        if "://" in target or target.startswith("#"):
            continue
        file, _, anchor = target.partition("#")
        found.append(((path.parent / file).resolve(), anchor))
    return found


def as_english(target: Path, code: str) -> Path:
    """The English page a link in a language's folder stands for."""
    folder = (DOCS / code).resolve()
    return DOCS.resolve() / target.name if target.parent == folder else target


@pytest.mark.parametrize("code", OTHERS)
def test_every_language_has_the_same_pages(code: str) -> None:
    assert pages(code) == pages(OTHERS[0])
    assert set(pages(code)) <= set(ENGLISH) - UNTRANSLATED


@pytest.mark.parametrize(
    ("code", "name"), [(code, name) for code in OTHERS for name in pages(code)]
)
def test_a_translated_page_keeps_what_the_english_one_has(code: str, name: str) -> None:
    english = (DOCS / name).read_text(encoding="utf-8")
    path = DOCS / code / name
    text = path.read_text(encoding="utf-8")
    assert text.endswith("\n") and not text.endswith("\n\n")
    # The title is translated, unless it is the name of a part of the app.
    assert text.splitlines()[0].startswith("# ")
    if name not in SAME_TITLE:
        assert text.splitlines()[0] != english.splitlines()[0]
    # Commands, code and the values a card is written with stay as they are.
    assert fenced(text) == fenced(english)
    assert inline(text) == inline(english), inline(text) ^ inline(english)
    assert shape(text) == shape(english)
    # And the words around them are not left in English.
    prose = {
        line.strip()
        for line in _FENCED.sub("", english).splitlines()
        if len(line.split()) > 4
    }
    kept = [
        line for line in _FENCED.sub("", text).splitlines() if line.strip() in prose
    ]
    kept = [line for line in kept if not line.strip().startswith(("|", "`"))]
    assert len(kept) <= 3, kept


@pytest.mark.parametrize(
    ("code", "name"), [(code, name) for code in OTHERS for name in pages(code)]
)
def test_a_translated_page_links_where_the_english_one_does(
    code: str, name: str
) -> None:
    path = DOCS / code / name
    ours = links(path)
    for target, anchor in ours:
        assert target.is_file(), target
        if anchor:
            assert anchor in anchors(target), (target, anchor)
        # A page that is translated is linked in this language.
        if target.parent == DOCS.resolve() and (DOCS / code / target.name).is_file():
            pytest.fail(f"{target.name} is translated: link docs/{code}/{target.name}")
    readme = (DOCS / code / "README.md").resolve()
    theirs = Counter((as_english(t, code), a) for t, a in ours if t != readme)
    english = Counter(
        (t, a) for t, a in links(DOCS / name) if t != (ROOT / "README.md").resolve()
    )
    assert theirs == english


@pytest.mark.parametrize("code", OTHERS)
def test_a_translated_page_can_be_linked_by_its_english_names(code: str) -> None:
    """A section other pages link to keeps its English name, as an anchor."""
    for name in ENGLISH:
        for target, anchor in links(DOCS / name):
            translated = DOCS / code / target.name
            if anchor and target.parent == DOCS.resolve() and translated.is_file():
                assert anchor in anchors(translated), (translated, anchor)


def headings(text: str) -> list[str]:
    """The headings of a page, in order, with code blocks left out."""
    return re.findall(r"^#+ (.+)$", _FENCED.sub("", text), flags=re.M)


def heading_name(heading: str) -> str:
    """The name GitHub links a heading by."""
    return re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")


@pytest.mark.parametrize("code", OTHERS)
def test_an_english_name_stays_above_its_own_heading(code: str) -> None:
    """A section added above a named one must not take its name: the English
    name stays right above the heading it stands for."""
    for name in pages(code):
        text = _FENCED.sub("", (DOCS / code / name).read_text(encoding="utf-8"))
        english = headings((DOCS / name).read_text(encoding="utf-8"))
        for match in _ANCHOR.finditer(text):
            after = text[match.end() :].lstrip("\n")
            assert after.startswith("#"), (name, match.group(1), "no heading below")
            # The heading below it is the one at the same place in English.
            place = len(headings(text[: match.end()]))
            assert heading_name(english[place]) == match.group(1), (
                name,
                match.group(1),
                english[place],
            )


@pytest.mark.parametrize("code", OTHERS)
def test_each_language_has_an_index_of_every_page(code: str) -> None:
    index = DOCS / code / "README.md"
    listed = links(index)
    assert all(target.is_file() for target, _ in listed)
    shown = sorted(target.name for target, _ in listed if target.suffix == ".md")
    assert [n for n in shown if n != "README.md"] == ENGLISH
    for target, _ in listed:
        if target.name in pages(code):
            assert target.parent == (DOCS / code).resolve(), target
