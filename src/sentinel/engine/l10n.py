"""Localization checks a run makes by itself, between the steps of a card."""

from collections import Counter
from typing import Any

from sentinel.engine.driver import BrowserDriver
from sentinel.engine.executor import Outcome
from sentinel.engine.watch import acts, look_of
from sentinel.data_rows import PLACEHOLDER
from sentinel.localization import (
    LEVEL_LABELS,
    LocaleFacts,
    PageTexts,
    check_page,
    comparable,
    facts_from,
    source_texts,
)
from sentinel.models import (
    Check,
    Compiled,
    CompiledAssert,
    Language,
    Localization,
    LocalizationLevel,
    Match,
)
from sentinel.results import Status

_LEVEL_ORDER = [level.value for level in LocalizationLevel]


def tally(problems: list[dict[str, Any]]) -> str:
    """``2 not translated, 1 format``: the problems counted by level."""
    counts = Counter(item["level"] for item in problems)
    return ", ".join(
        f"{counts[level]} {LEVEL_LABELS[level].lower()}"
        for level in _LEVEL_ORDER
        if counts[level]
    )


# Checks that compare wording, which is different in every language.
WORDING_CHECKS = frozenset({Check.TEXT, Check.EACH_TEXT, Check.TITLE})


def expected_in(compiled: CompiledAssert, language: Language) -> str | None:
    """The expected text a check gives for a language, by its code or its base."""
    given = {
        key.strip().replace("_", "-").lower(): text
        for key, text in compiled.expected_in.items()
    }
    return given.get(language.code.lower(), given.get(language.base))


def in_other_language(
    compiled: CompiledAssert, template: CompiledAssert, language: Language
) -> tuple[CompiledAssert, str]:
    """A check as it is run in a language other than the card's first one.

    The expected text of a check is written in the first language. In another
    language it is replaced by the text given for that language, if there is
    one. If not, a check of wording only asks that there is some text: the
    wording itself cannot be compared, and whether it was translated is what
    the localization check looks at. The second value is then the text that
    was not compared; it is empty when the check runs as strictly as ever.

    ``template`` is the check before a data row was filled in: an expected
    text that comes from a data row, such as a product name, is the same in
    every language and stays compared.
    """
    own = expected_in(compiled, language)
    if own is not None:
        return compiled.model_copy(update={"expected": own}), ""
    expected = compiled.expected
    if compiled.check not in WORDING_CHECKS or expected is None:
        return compiled, ""
    if PLACEHOLDER.search(template.expected or "") or not comparable(expected):
        return compiled, ""
    some_text = {"expected": r"\S", "match": Match.REGEX, "negate": False}
    return compiled.model_copy(update=some_text), expected


class LocalizationWatcher:
    """Reads the texts of every page while a card runs in one language after another.

    The texts of the first language are kept. In every other language a text
    that reads the same as one of them counts as not translated. Each problem
    is reported once per language, however often its page is seen.
    """

    def __init__(self, config: Localization) -> None:
        self._config = config
        self._first = config.languages[0]
        self._language = self._first
        self._facts = LocaleFacts(self._first.code, known=False)
        self._source: set[str] = set()
        self._reported: set[tuple[str, str, str]] = set()
        self._pages: set[tuple[str, tuple[str, str, tuple[str, ...]]]] = set()

    @property
    def language(self) -> Language:
        """The language the card is running in right now."""
        return self._language

    @property
    def label(self) -> str:
        """What a check's title says it checked: the language."""
        return self._language.code

    @property
    def first(self) -> Language:
        """The language the others are compared with."""
        return self._first

    def start(self, driver: BrowserDriver, language: Language) -> None:
        """Begin a language: from here on pages are judged by its rules."""
        self._language = language
        self._facts = facts_from(language.code, driver.locale_facts(language.code))

    def after(self, driver: BrowserDriver, compiled: Compiled) -> Outcome | None:
        """Check the page a passed step left behind.

        None when it shows no problem that is not reported yet and is not a
        page seen for the first time in this language.
        """
        look = look_of(driver)
        new_page = (self._language.code, look) not in self._pages
        if new_page and not acts(compiled):
            # A check passes as soon as what it looks for is there, which can
            # be before the rest of the new page is.
            driver.settle()
            look = look_of(driver)
        self._pages.add((self._language.code, look))
        raw = driver.page_texts()
        page = PageTexts(list(raw.get("texts") or []), str(raw.get("lang") or ""))
        is_first = self._language.code == self._first.code
        if is_first:
            self._source |= source_texts(page)
        # A language that shares its words with the first, such as en-US beside
        # en-GB, is right to read the same.
        compare = not is_first and self._language.base != self._first.base
        found = check_page(
            page,
            self._language,
            self._facts,
            self._source if compare else None,
            self._config.ignore,
        )
        wanted = {level.value for level in self._config.check}
        fresh = []
        for item in found:
            key = (self._language.code, item["id"], item["text"])
            if item["level"] in wanted and key not in self._reported:
                self._reported.add(key)
                fresh.append(item)
        if not fresh and not new_page:
            return None
        fresh.sort(key=lambda item: _LEVEL_ORDER.index(item["level"]))
        return self._judge(fresh)

    def _judge(self, problems: list[dict[str, Any]]) -> Outcome:
        code = self._language.code
        count = len(problems)
        outcome = Outcome(
            expected=f"no localization problems in {code}",
            actual=f"{count} problem{'s' if count != 1 else ''}",
            details=problems,
        )
        if not problems:
            outcome.message = f"No localization problems found on this page in {code}."
            if not self._facts.known:
                outcome.message += (
                    f" The browser does not know '{code}', so dates and numbers "
                    "were not checked."
                )
            return outcome
        found = (
            f"{count} localization problem{'s' if count != 1 else ''} in {code}: "
            f"{tally(problems)}"
        )
        if self._config.report_only:
            outcome.message = (
                f"{found}. Reported only: this card does not fail on them."
            )
        else:
            outcome.status = Status.FAILED
            outcome.message = found
        return outcome
