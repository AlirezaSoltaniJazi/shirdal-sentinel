"""Search over everything the web app holds: pages, the guide, cards, profiles."""

import re
from dataclasses import dataclass
from typing import Any

from sentinel.cards import CardLoad
from sentinel.i18n import later, t
from sentinel.ui.guide import Section

MAX_HITS = 40
_SNIPPET = 90  # characters of text shown around a match
# Each page of the web app: its name in English, its address, and the words it
# is found by. A page is found by its name in the language of the page too.
PAGES: tuple[tuple[str, str, str], ...] = (
    (
        later("Cards"),
        "/",
        "board test cards new card record a flow sort filter groups tags "
        "inspector pick element locator",
    ),
    (
        later("Runs"),
        "/runs",
        "history results passed failed video screenshots recording",
    ),
    (
        later("Locators"),
        "/locators",
        "self-healing repairs approve reject elements saved library common web "
        "android ios named element speed fast slow time",
    ),
    (
        later("Dashboard"),
        "/dashboard",
        "report pass rate flaky cost accessibility chart",
    ),
    (
        later("Performance"),
        "/performance",
        "load test stress spike soak breakpoint p95 latency response time speed "
        "slow trend baseline compare virtual users throughput",
    ),
    (
        later("Captures"),
        "/captures",
        "screenshot screen shot picture image recording record video screen "
        "capture whole screen window tab web page android ios simulator "
        "library annotate notes arrows marker cut trim gif png jpeg webp mp4 webm",
    ),
    (
        later("Profiles"),
        "/profiles",
        "saved browser profile sign in login cookies session",
    ),
    (
        later("Devices"),
        "/devices",
        "android emulator ios simulator iphone phone tablet start stop device "
        "log logcat network log requests https proxy certificate traffic har "
        "app data database sqlite sql query preferences local storage files "
        "inspector pick element locator id xpath screen tap swipe",
    ),
    (
        later("Test distribution"),
        "/distribution",
        "run several devices browsers sequential parallel spread share out "
        "distribute plan lanes at once one after another",
    ),
    (
        later("Accessibility"),
        "/accessibility",
        "a11y wcag axe scan one page contrast screen reader label alt text level "
        "aa aaa audit check",
    ),
    (
        later("Localization"),
        "/localization",
        "l10n i18n translation translated language languages main target locale "
        "date number format untranslated one page check",
    ),
    (
        later("Test data"),
        "/data",
        "variables environments staging uat production secrets password encrypted "
        "random generator name phone address postal email uuid",
    ),
    (
        later("Settings"),
        "/settings",
        "browser chrome edge firefox safari webkit version device responsive "
        "implicit wait timeout connection offline user agent screenshots video "
        "claude model budget environments list staging pre-prod uat",
    ),
    (
        later("System"),
        "/system",
        "versions playwright pytest python update release about health check "
        "installed missing android sdk adb java appium driver xcode simulator",
    ),
    (
        later("Guide"),
        "/guide",
        "help documentation how to install set up android ios sdk xcode appium",
    ),
)


@dataclass(frozen=True)
class Hit:
    """One thing a search found, and where a click on it leads."""

    kind: str  # "Page", "Guide", "Card" or "Profile"
    title: str
    detail: str
    link: str


def _words(query: str) -> list[str]:
    return [word for word in query.casefold().split() if word]


def _has_all(text: str, words: list[str]) -> bool:
    lowered = text.casefold()
    return all(word in lowered for word in words)


def snippet(text: str, word: str) -> str:
    """The part of a text around the first place a word stands, on one line."""
    plain = re.sub(r"[`*_#|>]+", "", " ".join(text.split()))
    at = plain.casefold().find(word.casefold())
    if at < 0:
        return plain[:_SNIPPET]
    start = max(at - _SNIPPET // 3, 0)
    cut = plain[start : start + _SNIPPET].strip()
    return ("…" if start else "") + cut + ("…" if start + _SNIPPET < len(plain) else "")


def _card_hits(loads: list[CardLoad], words: list[str]) -> list[Hit]:
    hits = []
    for load in loads:
        card = load.card
        if card is None:
            continue
        link = f"/card/{card.id}"
        about = " ".join([card.name, card.group, *card.tags])
        if _has_all(about, words):
            where = " · ".join(
                part for part in (card.group, ", ".join(card.tags)) if part
            )
            hits.append(Hit("Card", card.name, where or t("Card"), link))
            continue
        if card.description and _has_all(card.description, words):
            hits.append(
                Hit("Card", card.name, snippet(card.description, words[0]), link)
            )
            continue
        for number, step in enumerate(card.steps, 1):
            if _has_all(step.text, words):
                detail = t(
                    "Step {number}: {words}",
                    number=number,
                    words=snippet(step.text, words[0]),
                )
                hits.append(Hit("Card", card.name, detail, link))
                break
    return hits


def search(
    query: str,
    loads: list[CardLoad],
    sections: tuple[Section, ...],
    profiles: list[Any],
) -> list[Hit]:
    """Everything that holds every word of the query, pages and the guide first.

    A page is found by its name, in English or in the language of the page,
    or by one of its words; a card by its name, group, tags, description or
    the text of a step; a guide section by its title or its text; a profile
    by its name or start page. Nothing is found for fewer than two letters.
    """
    words = _words(query)
    if len("".join(words)) < 2:
        return []
    hits = [
        Hit("Page", t(name), t("Open this page"), link)
        for name, link, keywords in PAGES
        if _has_all(f"{name} {t(name)} {keywords}", words)
    ]
    for section in sections:
        if _has_all(f"{section.title} {section.body}", words):
            in_title = _has_all(section.title, words)
            detail = snippet(section.body, words[0])
            if in_title:
                detail = t("Guide section")
            hits.append(Hit("Guide", section.title, detail, f"/guide#{section.anchor}"))
    hits += _card_hits(loads, words)
    for profile in profiles:
        if _has_all(f"{profile.name} {profile.url}", words):
            detail = profile.url or t("Saved profile")
            hits.append(Hit("Profile", profile.name, detail, "/profiles"))
    return hits[:MAX_HITS]
