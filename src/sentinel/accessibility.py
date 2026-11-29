"""The standards an accessibility scan can check a page against.

WCAG comes in versions (2.0, 2.1, 2.2) and levels (A, AA, AAA). Each level
includes the ones below it and each version the ones before it, so "2.1 AA"
means every A and AA rule of 2.0 and 2.1.
"""

import re
from dataclasses import dataclass

VERSIONS: tuple[str, ...] = ("2.0", "2.1", "2.2")
LEVELS: tuple[str, ...] = ("A", "AA", "AAA")
BEST_PRACTICE = "best-practice"
DEFAULT_STANDARD = "wcag21aa"
# The rule groups axe-core has. It has no rules of its own for the others,
# such as 2.2 A, whose scan is then the same as the level or version below.
_AXE_TAGS = frozenset(
    {"wcag2a", "wcag2aa", "wcag2aaa", "wcag21a", "wcag21aa", "wcag22aa"}
)
# What each level asks for, in a sentence, for the web app and the guide.
LEVEL_NOTES: dict[str, str] = {
    "A": "The minimum. Without it some people cannot use the page at all.",
    "AA": "What most laws and contracts ask for. The usual target.",
    "AAA": "The strictest level. Rarely required for a whole site.",
}


@dataclass(frozen=True)
class Standard:
    """One choice of what to scan for."""

    id: str
    label: str
    version: str  # "" for the best practices, which are not part of WCAG
    level: str
    tags: tuple[str, ...]  # the axe-core rule groups that are run


def _code(version: str) -> str:
    """``2.0`` -> ``2``, ``2.1`` -> ``21``: how axe-core writes a version."""
    return version.replace(".", "").removesuffix("0")


def standard_id(version: str, level: str) -> str:
    """The id of a WCAG version and level, such as ``wcag21aa``."""
    return f"wcag{_code(version)}{level.lower()}"


def _wcag(version: str, level: str) -> Standard:
    tags = [
        f"wcag{_code(earlier)}{lower.lower()}"
        for earlier in VERSIONS[: VERSIONS.index(version) + 1]
        for lower in LEVELS[: LEVELS.index(level) + 1]
    ]
    return Standard(
        id=standard_id(version, level),
        label=f"WCAG {version} {level}",
        version=version,
        level=level,
        tags=tuple(tag for tag in tags if tag in _AXE_TAGS),
    )


STANDARDS: dict[str, Standard] = {
    found.id: found
    for found in (_wcag(version, level) for version in VERSIONS for level in LEVELS)
}
STANDARDS[BEST_PRACTICE] = Standard(
    BEST_PRACTICE, "axe best practices", "", "", (BEST_PRACTICE,)
)


def standard_label(standard: str) -> str:
    """A standard in words, such as ``WCAG 2.1 AA``; an unknown one as it is."""
    found = STANDARDS.get(standard)
    return found.label if found else standard


def standard_choices() -> dict[str, str]:
    """Every standard with a label that says what it includes, for a select."""
    choices = {}
    for found in STANDARDS.values():
        if not found.version:
            choices[found.id] = "Best practices (advice beyond WCAG)"
            continue
        below = LEVELS[: LEVELS.index(found.level)]
        extra = f" (includes {' and '.join(below)})" if below else ""
        choices[found.id] = f"WCAG {found.version}, level {found.level}{extra}"
    return choices


def standard_from_words(text: str) -> str:
    """The standard a step's wording asks for; WCAG 2.1 AA when it names none.

    ``meets WCAG 2.2 AAA`` gives ``wcag22aaa`` and ``level A`` gives
    ``wcag21a``: a missing version is 2.1 and a missing level is AA.
    """
    lowered = text.lower()
    if "best practice" in lowered or "best-practice" in lowered:
        return BEST_PRACTICE
    version = next((name for name in ("2.2", "2.0") if name in lowered), "2.1")
    if re.search(r"\baaa\b", lowered):
        level = "AAA"
    elif re.search(r"\baa\b", lowered):
        level = "AA"
    elif re.search(r"\blevel a\b|\bwcag (2\.\d )?a\b", lowered):
        level = "A"
    else:
        level = "AA"
    return standard_id(version, level)
