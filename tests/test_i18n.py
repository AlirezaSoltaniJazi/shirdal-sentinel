"""The languages of the web app: every one has every text, and a text with a
value in it keeps that value."""

import json

import pytest

from sentinel import i18n
from sentinel.i18n import (
    DEFAULT,
    LANGUAGES,
    LOCALES_DIR,
    catalog,
    language_named,
    later,
    speaking,
    t,
    texts_in_code,
    values_of,
)

OTHERS = [code for code in LANGUAGES if code != DEFAULT]


def test_the_languages_on_offer() -> None:
    assert list(LANGUAGES) == [
        *("en", "fa", "ar", "pt", "nl", "de", "it"),
        *("fr", "es", "nb", "sv", "fi", "cs"),
    ]
    assert LANGUAGES["en"].label == "English"
    assert LANGUAGES["de"].label == "Deutsch — German"
    # Each is listed in its own words, for one who reads no English.
    assert LANGUAGES["fa"].own == "فارسی" and LANGUAGES["ar"].own == "العربية"
    from_the_right = {code for code, item in LANGUAGES.items() if item.right_to_left}
    assert from_the_right == {"fa", "ar"}
    assert LANGUAGES["ar"].direction == "rtl" and LANGUAGES["cs"].direction == "ltr"
    for unknown in (None, "", "tlh"):
        assert language_named(unknown).code == DEFAULT


def test_with_no_page_being_drawn_a_text_is_english() -> None:
    assert i18n.current().code == DEFAULT
    assert t("Save settings") == "Save settings"
    assert t("{count} waiting for approval", count=3) == "3 waiting for approval"
    assert later("Cards") == "Cards"
    assert catalog(DEFAULT) == {} and catalog("tlh") == {}


def test_a_text_is_said_in_the_language_that_is_set() -> None:
    german = catalog("de")
    with speaking("de"):
        assert i18n.current().code == "de"
        assert t("Settings") == german["Settings"] != "Settings"
        waiting = t("{count} waiting for approval", count=3)
        assert "3" in waiting and waiting != "3 waiting for approval"
        # A text nobody translated is shown as it is written.
        assert t("A text only this test has") == "A text only this test has"
        with speaking("fa"):
            assert i18n.current().right_to_left
        assert i18n.current().code == "de"
    assert i18n.current().code == DEFAULT


def test_a_translation_that_lost_its_value_is_not_used(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    broken = {"Delete '{name}'?": "'{nom}' löschen?", "Half {done": "Halb {done"}
    monkeypatch.setattr(i18n, "catalog", lambda code: broken)
    with speaking("de"):
        assert t("Delete '{name}'?", name="Search") == "Delete 'Search'?"
        # With no value to put in, a text is not read for braces at all.
        assert t("Half {done") == "Halb {done"


def test_the_texts_of_the_code_are_found() -> None:
    texts = texts_in_code()
    assert len(texts) == len(set(texts)) > 100
    # From a call, from a constant marked for later, and from another module.
    assert {"Save settings", "Cards", "Only when a step fails"} <= set(texts)
    assert values_of("Runs now read the values of {name}.") == {"name"}
    assert values_of("No value here") == set()
    assert values_of("{count:.1f} of {total}") == {"count", "total"}


@pytest.mark.parametrize("code", OTHERS)
def test_a_language_has_every_text_and_nothing_else(code: str) -> None:
    path = LOCALES_DIR / f"{code}.json"
    words = json.loads(path.read_text(encoding="utf-8"))
    texts = texts_in_code()
    assert [text for text in texts if not str(words.get(text, "")).strip()] == []
    assert [text for text in words if text not in texts] == []
    for text in texts:
        said = words[text]
        assert values_of(said) == values_of(text), text
        if values_of(text):
            said.format(**{name: 1 for name in values_of(text)})
        # No line of a translation starts or ends with a stray space.
        assert said == said.strip(), text
    # A language is not a copy of the English.
    alike = [text for text in texts if words[text] == text and len(text.split()) > 3]
    assert len(alike) < len(texts) / 20
