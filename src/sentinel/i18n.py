"""The languages of the web app.

The texts are written in English in the code, inside ``t("...")``. Each other
language has a file under ``locales`` that gives its words for the English
ones; a text it does not have is shown in English. A text with a value in it
names the value in braces, ``t("Delete '{name}'?", name=card.name)``, and the
translation puts the same name where its own grammar wants it.

A text that is written down where no page is drawn yet (a constant of a
module) is marked with ``later("...")`` and handed to ``t`` when it is shown.

Which language a browser reads is chosen under Settings > Appearance and kept
for that browser.
"""

import json
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

STORAGE_KEY = "language"
DEFAULT = "en"
LOCALES_DIR = Path(__file__).resolve().parent / "locales"


@dataclass(frozen=True)
class Language:
    """A language the web app can be read in."""

    code: str  # as a page says it: "de", "fa"
    own: str  # what it calls itself
    english: str
    right_to_left: bool = False

    @property
    def label(self) -> str:
        """Its name for a list: its own, and in English for those who look."""
        return self.own if self.own == self.english else f"{self.own} — {self.english}"

    @property
    def direction(self) -> str:
        """The way its lines run, as a page says it."""
        return "rtl" if self.right_to_left else "ltr"


LANGUAGES: dict[str, Language] = {
    language.code: language
    for language in (
        Language("en", "English", "English"),
        Language("fa", "فارسی", "Persian", right_to_left=True),
        Language("ar", "العربية", "Arabic", right_to_left=True),
        Language("pt", "Português", "Portuguese"),
        Language("nl", "Nederlands", "Dutch"),
        Language("de", "Deutsch", "German"),
        Language("it", "Italiano", "Italian"),
        Language("fr", "Français", "French"),
        Language("es", "Español", "Spanish"),
        Language("nb", "Norsk (bokmål)", "Norwegian"),
        Language("sv", "Svenska", "Swedish"),
        Language("fi", "Suomi", "Finnish"),
        Language("cs", "Čeština", "Czech"),
    )
}
# A language set for a stretch of code, which then goes before the browser's.
_SET: ContextVar[str] = ContextVar("sentinel_language", default="")


@cache
def catalog(code: str) -> dict[str, str]:
    """The words of a language for the English texts; none for English itself
    or for a language that has no file."""
    path = LOCALES_DIR / f"{code}.json"
    if code == DEFAULT or code not in LANGUAGES or not path.is_file():
        return {}
    try:
        words = json.loads(path.read_text(encoding="utf-8"))
    except OSError, ValueError:
        return {}
    return {str(key): str(value) for key, value in words.items() if value}


def language_named(code: str | None) -> Language:
    """The language with a code, or English for a code nobody knows."""
    return LANGUAGES.get(code or "", LANGUAGES[DEFAULT])


def current() -> Language:
    """The language of the page that is being drawn: the one set for this
    stretch of code, else the one the browser chose, else English."""
    fixed = _SET.get()
    if fixed:
        return language_named(fixed)
    try:
        from nicegui import app

        return language_named(app.storage.user.get(STORAGE_KEY))
    except RuntimeError, AssertionError, ImportError:
        # No page is being drawn: a test, the command line, a thread.
        return LANGUAGES[DEFAULT]


def choose(code: str) -> bool:
    """Keep a language for this browser. Returns whether there is such a one."""
    from nicegui import app

    if code not in LANGUAGES:
        return False
    app.storage.user[STORAGE_KEY] = code
    return True


@contextmanager
def speaking(code: str) -> Iterator[None]:
    """Draw what is inside in one language, whatever the browser chose."""
    token = _SET.set(code)
    try:
        yield
    finally:
        _SET.reset(token)


def later(text: str) -> str:
    """Mark a text that is translated when it is shown: ``t(later("..."))``."""
    return text


def t(text: str, **values: Any) -> str:
    """A text in the language of the page, with its values put in.

    A translation that names a value the text does not have is not used: the
    English text is shown, which is better than a page that breaks.
    """
    words = catalog(current().code).get(text, text)
    if not values:
        return words
    try:
        return words.format(**values)
    except KeyError, IndexError, ValueError:
        return text.format(**values)


def t_n(count: int, one: str, other: str, **values: Any) -> str:
    """A text that counts: ``one`` for a single thing and ``other`` for any
    other number. Both may name ``{count}``."""
    return t(one if count == 1 else other, count=count, **values)


def texts_in_code(package: Path | None = None) -> list[str]:
    """Every English text the code hands to ``t`` or marks with ``later``,
    in the order of the files: what a language has to have words for."""
    import ast

    def marked(node: ast.AST) -> list[str]:
        """The texts of a call to ``t``, ``later`` or ``t_n`` that are
        written out."""
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
            return []
        places = {"t": node.args[:1], "later": node.args[:1], "t_n": node.args[1:3]}
        return [
            item.value
            for item in places.get(node.func.id, [])
            if isinstance(item, ast.Constant) and isinstance(item.value, str)
        ]

    found: dict[str, None] = {}
    root = package or Path(__file__).resolve().parent
    for path in sorted(root.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            for text in marked(node):
                found.setdefault(text)
    return list(found)


def values_of(text: str) -> set[str]:
    """The values a text names in braces: ``{"name"}`` for "Delete '{name}'?"."""
    from string import Formatter

    return {
        name.split(".")[0].split("[")[0]
        for _, name, _, _ in Formatter().parse(text)
        if name
    }
