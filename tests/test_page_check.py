"""Checking one web page without a card: for accessibility, or for
localization in a main language and the languages it is translated into."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

import pytest

from sentinel.config import Settings
from sentinel.models import (
    AccessibilityWatch,
    Card,
    CompiledNavigate,
    Language,
    Localization,
    StepType,
)
from sentinel.page_check import (
    CLEAN,
    PageCheck,
    address_of,
    check_card,
    found_in,
    run_check,
)
from sentinel.results import CardResult, Status, StepResult


def checked(
    settings: Settings, card: Card, stopped: Callable[[], bool] | None = None
) -> PageCheck:
    """Run a check in a thread of its own, as the web app does: the tests'
    shared browser already uses this thread, and two cannot share one."""
    with ThreadPoolExecutor(max_workers=1) as worker:
        return worker.submit(run_check, settings, card, stopped).result(timeout=120)


@pytest.mark.parametrize(
    ("typed", "address"),
    (
        ("https://example.com/shop?page=2", "https://example.com/shop?page=2"),
        ("  example.com/shop ", "https://example.com/shop"),
        ("localhost:3000", "http://localhost:3000"),
        ("127.0.0.1:8765/a11y-bad.html", "http://127.0.0.1:8765/a11y-bad.html"),
        ("192.168.1.20/shop", "http://192.168.1.20/shop"),
        ("[::1]:8080/", "http://[::1]:8080/"),
    ),
)
def test_an_address_is_read_with_or_without_its_scheme(
    typed: str, address: str
) -> None:
    assert address_of(typed) == address


@pytest.mark.parametrize(
    "typed", ("", "shop", "/shop", "two words.com", "ftp://example.com", "http://")
)
def test_what_is_not_the_address_of_a_web_page_is_turned_down(typed: str) -> None:
    assert address_of(typed) is None


def test_a_check_is_a_card_of_one_step_that_needs_no_compiling() -> None:
    watch = AccessibilityWatch(standard="wcag22aa")
    card = check_card("Shop", "https://example.com/shop", accessibility=watch)
    (step,) = card.steps
    assert step.type is StepType.NAVIGATE
    assert step.compiled == CompiledNavigate(url="https://example.com/shop")
    assert not step.is_stale() and not step.needs_ai()
    assert card.start_url == "https://example.com/shop"
    assert card.accessibility == watch and card.localization is None
    # A clean browser, out of sight, unless asked otherwise.
    assert card.session.mode == "clean" and card.session.headless


def test_a_check_opens_a_saved_profile_and_its_window_when_asked() -> None:
    card = check_card("Shop", "https://example.com", profile="shop-admin", window=True)
    assert card.session.mode == "profile"
    assert card.session.profile == "shop-admin"
    assert not card.session.headless
    assert check_card("Shop", "https://example.com", profile=CLEAN).session.mode == (
        "clean"
    )


def _step(index: int, **fields: object) -> StepResult:
    return StepResult(index=index, step_id="s", type="navigate", text="", **fields)


def test_what_a_check_found_is_read_from_its_run_language_by_language() -> None:
    problem = {"id": "same-as-source", "level": "untranslated", "text": "Shop"}
    result = CardResult(card_id="", name="Shop")
    result.steps = [
        _step(0, status=Status.PASSED, language="en-GB"),
        _step(0, status=Status.PASSED, language="en-GB", auto=True),
        _step(0, status=Status.FAILED, language="de-DE", message="Could not open"),
        _step(0, status=Status.PASSED, language="fr-FR"),
        _step(0, status=Status.FAILED, language="fr-FR", auto=True, details=[problem]),
    ]
    check = found_in(result)
    assert not check.error
    assert [(found.language, found.error) for found in check.found] == [
        ("en-GB", ""),
        ("de-DE", "Could not open"),
        ("fr-FR", ""),
    ]
    assert check.found[2].details == [problem]


def test_a_check_that_could_not_start_says_why() -> None:
    result = CardResult(card_id="", name="Shop", error="No browser")
    assert found_in(result).error == "No browser"


def test_one_page_is_scanned_for_accessibility(
    settings: Settings, site_url: str
) -> None:
    card = check_card(
        "Bad page", f"{site_url}/a11y-bad.html", accessibility=AccessibilityWatch()
    )
    check = checked(settings, card)
    assert not check.error and not check.stopped
    (found,) = check.found
    rules = {item["id"] for item in found.details}
    assert {"button-name", "image-alt", "label"} <= rules


def test_one_page_is_checked_in_its_main_language_and_a_target(
    settings: Settings, site_url: str
) -> None:
    languages = [Language(code="en-GB"), Language(code="de-DE")]
    config = Localization(languages=languages, switch="query", name="lang")
    card = check_card("Order page", f"{site_url}/l10n.html", localization=config)
    check = checked(settings, card)
    assert [found.language for found in check.found] == ["en-GB", "de-DE"]
    main, german = check.found
    assert main.details == []
    found = {(item["id"], item["text"]) for item in german.details}
    assert ("translation-key", "order.state.label") in found
    assert ("same-as-source", "Your order is on its way.") in found


def test_a_check_stops_before_its_next_language(
    settings: Settings, site_url: str
) -> None:
    languages = [Language(code="en-GB"), Language(code="de-DE")]
    config = Localization(languages=languages, switch="query", name="lang")
    card = check_card("Order page", f"{site_url}/l10n.html", localization=config)
    check = checked(settings, card, stopped=lambda: True)
    assert check.stopped
    assert "de-DE" not in [found.language for found in check.found]


def test_a_page_that_does_not_open_says_why(settings: Settings) -> None:
    card = check_card(
        "Gone", "http://127.0.0.1:9/gone", accessibility=AccessibilityWatch()
    )
    check = checked(settings, card)
    (found,) = check.found
    assert found.error and not found.details
