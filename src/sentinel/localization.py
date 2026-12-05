"""Finding localization problems in the texts a page shows.

Everything here works on plain texts and needs no browser and no AI. There are
three levels of problem:

- **untranslated**: a text reads the same as in the first language, or a
  translation key is shown instead of a text
- **content**: the text is there but broken: a placeholder that was not filled
  in, broken characters, HTML shown as text, a label that is cut off, or a page
  that names another language than the one it is in
- **format**: a date, time or number that is not written the language's way
"""

import re
from dataclasses import dataclass
from typing import Any

from sentinel.i18n import later
from sentinel.models import Language, LocalizationLevel

_SPACES = "   "  # no-break, narrow no-break and thin space
_APOSTROPHES = "'’"
_WORD = re.compile(r"[^\W\d_]{3,}")  # three letters or more, in any alphabet
_DOTTED_KEY = re.compile(r"^[A-Za-z][A-Za-z0-9]*(?:[._:][A-Za-z0-9_-]+)+$")
_SNAKE_KEY = re.compile(r"^(?:[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+|[a-z]+(?:_[a-z0-9]+)+)$")
# Endings that make a dotted word an address or a file name, not a key.
_NOT_A_KEY = frozenset(
    "com net org io de uk eu fr it es nl pl se dk fi no ch at be pt cz gr us co "
    "html htm php pdf png jpg jpeg gif svg csv txt json xml js css zip xlsx "
    "docx".split()
)
_PLACEHOLDER = re.compile(
    r"\{\{[^{}]*\}\}|\{[A-Za-z_][\w.]*\}|\{\d+\}|\$\{[^{}]*\}"
    r"|%\([A-Za-z_]\w*\)[sd]|%\d\$[sd]|%[sd]\b"
)
_BROKEN = re.compile(r"�|Ã[\u0080-¿¤¶¼Ÿ©¨«®±³µº»§]|â€.|Â[ -¿]")
_HTML = re.compile(
    r"&(?:[a-z]{2,8}|#\d{2,5});|</?(?:b|i|u|br|strong|em|p|span|div|a|ul|li)\b[^<>]*>",
    re.IGNORECASE,
)
_DATE = re.compile(r"(?<![\d./-])(\d{1,4})([./-])(\d{1,2})\2(\d{2,4})(?![\d./-])")
_AM_PM = re.compile(r"\b\d{1,2}[:.]\d{2}\s?(?:[AaPp]\.?[Mm]\.?)(?![\w])")
_NUMBER = re.compile(
    rf"(?<![\w.,])\d[\d.,{_APOSTROPHES}{_SPACES}]*\d(?![\w]|[.,]\d)", re.UNICODE
)
_SHOWN = 120  # characters of a text kept in a report

HELP: dict[str, str] = {
    "same-as-source": "This text reads the same as in the first language",
    "translation-key": "A translation key is shown instead of a text",
    "placeholder": "A placeholder was not filled in",
    "broken-characters": "Characters are broken (wrong text encoding)",
    "html-as-text": "HTML is shown as text",
    "cut-off": "The text does not fit and is cut off",
    "page-language": "The page names another language than the one it is in",
    "date-format": "A date is not written this language's way",
    "time-format": "A time uses AM or PM where the 24-hour clock is used",
    "number-format": "A number is not written this language's way",
}
LEVEL_OF: dict[str, LocalizationLevel] = {
    "same-as-source": LocalizationLevel.UNTRANSLATED,
    "translation-key": LocalizationLevel.UNTRANSLATED,
    "placeholder": LocalizationLevel.CONTENT,
    "broken-characters": LocalizationLevel.CONTENT,
    "html-as-text": LocalizationLevel.CONTENT,
    "cut-off": LocalizationLevel.CONTENT,
    "page-language": LocalizationLevel.CONTENT,
    "date-format": LocalizationLevel.FORMAT,
    "time-format": LocalizationLevel.FORMAT,
    "number-format": LocalizationLevel.FORMAT,
}
LEVEL_LABELS: dict[str, str] = {
    LocalizationLevel.UNTRANSLATED.value: later("Not translated"),
    LocalizationLevel.CONTENT.value: later("Content"),
    LocalizationLevel.FORMAT.value: later("Format"),
}


@dataclass(frozen=True)
class LocaleFacts:
    """How one language writes numbers, dates and times, as the browser knows it."""

    locale: str
    decimal: str = "."
    group: str = ","
    date_order: tuple[str, ...] = ("day", "month", "year")
    date_separator: str = "/"
    time_separator: str = ":"
    hour12: bool = False
    date_example: str = ""
    number_example: str = ""
    known: bool = True  # False: the browser has no data for it, formats go unchecked


def facts_from(locale: str, raw: dict[str, Any] | None) -> LocaleFacts:
    """The facts the browser gave for a language; plain defaults without them."""
    raw = raw or {}
    order = tuple(str(part) for part in raw.get("dateOrder") or ()) or (
        "day",
        "month",
        "year",
    )
    return LocaleFacts(
        locale=locale,
        decimal=str(raw.get("decimal") or "."),
        group=str(raw.get("group") or ","),
        date_order=order,
        date_separator=_plain(raw.get("dateSeparator")) or "/",
        time_separator=_plain(raw.get("timeSeparator")) or ":",
        hour12=bool(raw.get("hour12")),
        date_example=_plain(raw.get("dateExample")),
        number_example=str(raw.get("numberExample") or ""),
        known=bool(raw.get("known")),
    )


def _plain(value: Any) -> str:
    """A separator or example without the invisible marks of right-to-left text."""
    return re.sub(r"[\u200e\u200f\u061c]", "", str(value or "")).strip()


def normalise(text: str) -> str:
    """A text with every run of white space made one space."""
    return " ".join(str(text).split())


def comparable(text: str) -> bool:
    """True for a text that should differ between two languages.

    Numbers, codes, addresses and very short words are left out: they are
    right to read the same everywhere.
    """
    if "@" in text or "://" in text:
        return False
    return bool(_WORD.search(text))


def _without(text: str, ignore: list[str]) -> str:
    """A text with the terms that need no translation taken out."""
    for term in sorted((item.strip() for item in ignore), key=len, reverse=True):
        if term:
            text = re.sub(re.escape(term), " ", text, flags=re.IGNORECASE)
    return text


def looks_like_key(text: str) -> bool:
    """True for ``login.title`` or ``LOGIN_TITLE``: a key nobody translated."""
    if " " in text or len(text) > 80:
        return False
    if _SNAKE_KEY.match(text):
        return True
    if not _DOTTED_KEY.match(text):
        return False
    parts = re.split(r"[._:]", text)
    if parts[-1].lower() in _NOT_A_KEY:
        return False
    return not any(part.isdigit() for part in parts)


def _kind(mark: str) -> str:
    """Separators that look alike count as one: every space, both apostrophes."""
    if mark in _SPACES or mark == " ":
        return "space"
    return "apostrophe" if mark in _APOSTROPHES else mark


def number_marks(token: str) -> tuple[str | None, str | None, str, str] | None:
    """How a number is written: its group mark, its decimal mark and its digits.

    Returns ``(group, decimal, whole digits, decimal digits)``, or None when
    the token is not a formatted number or cannot be read for certain, such as
    ``1.234``, which is a thousand in one language and a fraction in another.
    """
    marks = [char for char in token if not char.isdigit()]
    parts = re.split(r"\D", token)
    if not marks or any(not part for part in parts):
        return None
    kinds = list(dict.fromkeys(_kind(mark) for mark in marks))
    grouped = all(len(part) == 3 for part in parts[1:]) and 1 <= len(parts[0]) <= 3
    if len(kinds) == 1:
        if len(marks) > 1:
            return (marks[0], None, "".join(parts), "") if grouped else None
        if kinds[0] in ("space", "apostrophe"):
            return (marks[0], None, "".join(parts), "") if grouped else None
        if grouped:
            return None  # 1.234 or 1,234: cannot be told apart
        return None, marks[0], parts[0], parts[1]
    if len(kinds) != 2 or marks[-1] not in ".," or marks.count(marks[-1]) != 1:
        return None
    whole = parts[:-1]
    if not all(len(part) == 3 for part in whole[1:]) or not 1 <= len(whole[0]) <= 3:
        return None
    return marks[0], marks[-1], "".join(whole), parts[-1]


def _written(whole: str, decimals: str, grouped: bool, facts: LocaleFacts) -> str:
    """A number written with a language's own marks."""
    if grouped:
        head = len(whole) % 3 or 3
        chunks = [whole[:head], *(whole[i : i + 3] for i in range(head, len(whole), 3))]
        whole = facts.group.join(chunks)
    return f"{whole}{facts.decimal}{decimals}" if decimals else whole


def _looks_like_day_or_time(token: str, facts: LocaleFacts) -> bool:
    """True for ``24.11`` or ``14.05`` where the language writes dates or times so."""
    found = re.fullmatch(r"(\d{1,2})([.,:])(\d{2})", token)
    if not found:
        return False
    first, mark, second = int(found[1]), found[2], int(found[3])
    is_day = mark == facts.date_separator and first <= 31 and second <= 12
    is_time = mark == facts.time_separator and first <= 23 and second <= 59
    return is_day or is_time


def wrong_number(token: str, facts: LocaleFacts) -> str | None:
    """How a number should be written in a language; None when it is right."""
    read = number_marks(token)
    if read is None or _looks_like_day_or_time(token, facts):
        return None
    group, decimal, whole, decimals = read
    bad_decimal = decimal is not None and decimal != facts.decimal
    bad_group = group is not None and _kind(group) != _kind(facts.group)
    if not bad_decimal and not bad_group:
        return None
    return _written(whole, decimals, group is not None, facts)


def wrong_date(found: re.Match[str], facts: LocaleFacts) -> bool:
    """True for a date in figures that this language writes another way."""
    first, mark, second, last = found[1], found[2], found[3], found[4]
    year_first = len(first) == 4
    numbers = [int(first), int(second), int(last)]
    day_month = numbers[1:] if year_first else numbers[:2]
    if not (min(day_month) >= 1 and max(day_month) <= 31 and min(day_month) <= 12):
        return False  # not a date at all
    wants_year_first = facts.date_order[:1] == ("year",)
    if year_first:
        # 2026-03-07 is the international form, understood everywhere.
        return mark != "-" and not wants_year_first
    if wants_year_first or mark != facts.date_separator:
        return True
    day_first = facts.date_order.index("day") < facts.date_order.index("month")
    # A 13 or more where the month belongs says day and month are swapped.
    return numbers[1] > 12 if day_first else numbers[0] > 12


def _formats(text: str, facts: LocaleFacts) -> list[tuple[str, str, str]]:
    """Format problems in one text: rule, what was found, how it should look."""
    found: list[tuple[str, str, str]] = []
    rest = text
    for date in _DATE.finditer(text):
        if wrong_date(date, facts):
            found.append(("date-format", date[0], facts.date_example))
        rest = rest.replace(date[0], " ")
    for time in _AM_PM.finditer(rest):
        if not facts.hour12:
            found.append(
                ("time-format", time[0], "14:05".replace(":", facts.time_separator))
            )
        rest = rest.replace(time[0], " ")
    for number in _NUMBER.finditer(rest):
        better = wrong_number(number[0], facts)
        if better is not None:
            found.append(("number-format", number[0], better))
    return found


def _problem(
    rule: str, text: str, item: dict[str, Any], note: str = ""
) -> dict[str, Any]:
    shown = text if len(text) <= _SHOWN else text[:_SHOWN] + "…"
    return {
        "id": rule,
        "level": LEVEL_OF[rule].value,
        "help": HELP[rule],
        "text": shown,
        "note": note,
        "where": str(item.get("where") or ""),
        "kind": str(item.get("kind") or "text"),
        "nodes": 1,
    }


@dataclass
class PageTexts:
    """What a page shows: its texts and the language its ``lang`` attribute names."""

    texts: list[dict[str, Any]]
    lang: str = ""


def check_page(
    page: PageTexts,
    language: Language,
    facts: LocaleFacts,
    source: set[str] | None,
    ignore: list[str],
) -> list[dict[str, Any]]:
    """Every localization problem in the texts of one page, each text once.

    ``source`` holds the texts of the first language, in lower case; None when
    this is the first language, or one that shares its words (en-GB, en-US).
    """
    problems: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    def add(rule: str, text: str, item: dict[str, Any], note: str = "") -> None:
        if (rule, text) not in seen:
            seen.add((rule, text))
            problems.append(_problem(rule, text, item, note))

    named = page.lang.strip().replace("_", "-").split("-")[0].lower()
    if named and named != language.base:
        note = f"lang=\"{page.lang}\", expected {language.code}"
        add("page-language", page.lang, {"where": "html"}, note)
    for item in page.texts:
        text = normalise(item.get("text", ""))
        if not text:
            continue
        if looks_like_key(text):
            add("translation-key", text, item)
            continue
        # A table cell holds data, such as a name, which no language changes.
        meaning = "" if item.get("data") else _without(text, ignore)
        if source is not None and comparable(meaning) and text.casefold() in source:
            add("same-as-source", text, item)
        for rule, pattern in (
            ("placeholder", _PLACEHOLDER),
            ("broken-characters", _BROKEN),
            ("html-as-text", _HTML),
        ):
            hit = pattern.search(text)
            if hit:
                add(rule, text, item, f"found: {hit[0]}")
        if item.get("clipped"):
            add("cut-off", text, item)
        for rule, found, better in _formats(text, facts) if facts.known else ():
            add(rule, found, item, f"expected like {better}" if better else "")
    return problems


def source_texts(page: PageTexts) -> set[str]:
    """The texts of a page in the first language, as later pages are compared."""
    return {normalise(item.get("text", "")).casefold() for item in page.texts} - {""}
