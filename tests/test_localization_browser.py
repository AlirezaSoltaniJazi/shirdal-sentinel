"""Localization checks in a real browser, on the demo page with planted defects."""

from typing import Any

from playwright.sync_api import Browser

from sentinel.compiler.compiler import Compiler
from sentinel.config import Settings
from sentinel.engine.driver import BrowserDriver, PlaywrightDriver
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.engine.session import apply_language
from sentinel.localization import facts_from
from sentinel.models import (
    Card,
    Language,
    Localization,
    LocalizationLevel,
    Step,
    StepType,
)
from sentinel.results import CardResult, Status, StepResult

LANGUAGES = [
    Language(code="en-GB", key="en"),
    Language(code="de-DE", key="de"),
    Language(code="fr-FR", key="fr"),
]
# What the German version of the demo page gets wrong, on purpose.
GERMAN_DEFECTS = {
    ("same-as-source", "Your order is on its way."),
    ("same-as-source", "Search orders"),
    ("translation-key", "order.state.label"),
    ("page-language", "en"),
    ("placeholder", "Hallo {{name}}, danke für Ihre Bestellung."),
    ("cut-off", "Sendung jetzt verfolgen"),
    ("number-format", "1,234.50"),
    ("date-format", "03/07/2026"),
    ("time-format", "2:05 PM"),
}


def demo_card(site_url: str, **config: Any) -> Card:
    """A card that opens the demo page, checked in three languages."""
    settings = {"languages": LANGUAGES, "ignore": ["Record Shop"]} | config
    url = f"{site_url}/l10n.html"
    return Card(
        name="Order page",
        localization=Localization(**settings),
        steps=[
            Step(type=StepType.NAVIGATE, text="open the order", options={"url": url})
        ],
    )


def run_card(
    driver: BrowserDriver, settings: Settings, card: Card, **options: Any
) -> CardResult:
    runner = CardRunner(
        driver, Compiler(settings, None), RunOptions(timeout_ms=2000, **options)
    )
    return runner.run(card)


def checks(result: CardResult, language: str) -> list[StepResult]:
    return [step for step in result.steps if step.auto and step.language == language]


def problems(result: CardResult, language: str) -> set[tuple[str, str]]:
    return {
        (item["id"], item["text"])
        for check in checks(result, language)
        for item in check.details
    }


class TestTheBrowsersOwnFormats:
    def test_numbers_dates_and_times_per_language(
        self, driver: PlaywrightDriver
    ) -> None:
        def facts(code: str) -> tuple[Any, ...]:
            found = facts_from(code, driver.locale_facts(code))
            assert found.known
            return (
                found.decimal,
                found.group,
                found.date_order[0],
                found.date_separator,
                found.hour12,
            )

        assert facts("en-GB") == (".", ",", "day", "/", False)
        assert facts("en-US") == (".", ",", "month", "/", True)
        assert facts("de-DE") == (",", ".", "day", ".", False)
        assert facts("sv-SE")[2:4] == ("year", "-")
        assert facts_from("fi-FI", driver.locale_facts("fi-FI")).time_separator == "."
        german = facts_from("de-DE", driver.locale_facts("de-DE"))
        assert (german.date_example, german.number_example) == (
            "07.03.2026",
            "1.234.567,891",
        )

    def test_a_code_no_browser_knows(self, driver: PlaywrightDriver) -> None:
        assert not facts_from("zz-ZZ", driver.locale_facts("zz-ZZ")).known
        assert not facts_from("not a code", driver.locale_facts("not a code")).known


class TestTheTextsOfAPage:
    def test_every_readable_text_comes_with_what_it_is(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(f"{site_url}/l10n.html?lang=de")
        page = driver.page_texts()
        assert page["lang"] == "en"
        found = {(item["kind"], item["text"]): item for item in page["texts"]}
        assert found[("text", "Bestellübersicht")]["where"] == "#title"
        assert ("placeholder", "Search orders") in found
        assert ("label", "Bestellung") in found  # the table's aria-label
        assert found[("text", "Kind of Blue")]["data"] is True
        assert found[("text", "Platte")]["data"] is False  # a column heading
        assert found[("text", "Sendung jetzt verfolgen")]["clipped"] is True
        assert not any("const TEXTS" in item["text"] for item in page["texts"])

    def test_a_label_that_fits_is_not_cut_off(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(f"{site_url}/l10n.html?lang=en")
        texts = {item["text"]: item for item in driver.page_texts()["texts"]}
        assert texts["Track order"]["clipped"] is False

    def test_icons_and_screen_reader_labels_are_not_false_alarms(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(f"{site_url}/l10n.html?lang=en")
        driver.page.evaluate("""
            document.querySelector('main').insertAdjacentHTML('beforeend',
              '<span style="font-family: \\'Material Symbols Outlined\\'">expand_more</span>' +
              '<label style="position:absolute;width:1px;height:1px;overflow:hidden">' +
              'Email address</label>')
        """)
        texts = {item["text"]: item for item in driver.page_texts()["texts"]}
        # An icon font shows a picture for its name: no text to translate.
        assert "expand_more" not in texts
        # A label for screen readers is read out, so it counts, but it is
        # squeezed into one pixel on purpose and is not "cut off".
        assert texts["Email address"]["clipped"] is False

    def test_what_is_marked_as_not_to_translate_is_left_out(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(f"{site_url}/l10n.html?lang=en")
        driver.page.evaluate(
            "document.getElementById('brand').setAttribute('translate', 'no')"
        )
        texts = [item["text"] for item in driver.page_texts()["texts"]]
        assert "Record Shop" not in texts and "Order summary" in texts


class TestCheckingWhileRunning:
    def test_every_planted_defect_is_found_and_nothing_else(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = demo_card(site_url, switch="query", name="lang")
        result = run_card(driver, settings, card)
        own = [step for step in result.steps if not step.auto]
        assert [step.language for step in own] == ["en-GB", "de-DE", "fr-FR"]
        assert all(step.status is Status.PASSED for step in own)
        assert "lang=de" in own[1].message
        assert problems(result, "en-GB") == set()
        assert problems(result, "fr-FR") == set()
        assert problems(result, "de-DE") == GERMAN_DEFECTS
        (german,) = checks(result, "de-DE")
        assert german.status is Status.FAILED and german.type == "localization"
        assert german.text == "Localization of Bestellübersicht (de-DE)"
        assert german.message == (
            "9 localization problems in de-DE: 3 not translated, 3 content, 3 format"
        )
        assert german.screenshot is None  # no folder to save one in
        (french,) = checks(result, "fr-FR")
        assert french.message == "No localization problems found on this page in fr-FR."
        assert result.status is Status.FAILED

    def test_only_the_chosen_levels_are_checked(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = demo_card(
            site_url, switch="query", name="lang", check=[LocalizationLevel.FORMAT]
        )
        result = run_card(driver, settings, card)
        assert {rule for rule, _ in problems(result, "de-DE")} == {
            "number-format",
            "date-format",
            "time-format",
        }

    def test_report_only_lists_the_problems_and_passes(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = demo_card(site_url, switch="query", name="lang", report_only=True)
        result = run_card(driver, settings, card)
        (german,) = checks(result, "de-DE")
        assert german.status is Status.PASSED and len(german.details) == 9
        assert "Reported only" in german.message and result.passed

    def test_a_name_that_is_not_listed_as_needing_no_translation_is_reported(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = demo_card(site_url, switch="query", name="lang", ignore=[])
        result = run_card(driver, settings, card)
        assert ("same-as-source", "Record Shop") in problems(result, "fr-FR")

    def test_a_step_can_use_the_languages_own_name(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = demo_card(site_url)
        card.steps[0].options["url"] += "?lang={{language_key}}"
        card.steps.append(
            Step(
                type=StepType.ASSERT,
                text="the address is the one for {{language}}",
                options={"check": "url", "expected": "lang={{language_key}}"},
            )
        )
        result = run_card(driver, settings, card)
        own = [step for step in result.steps if not step.auto]
        assert [step.status for step in own] == [Status.PASSED] * 6
        assert own[3].text == "the address is the one for de-DE"
        assert problems(result, "de-DE") == GERMAN_DEFECTS

    def test_a_wording_check_holds_in_every_language(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = demo_card(site_url, switch="query", name="lang", report_only=True)
        heading = {"strategy": "css", "value": "#title"}
        card.steps += [
            Step(
                type=StepType.ASSERT,
                text="the page says Order summary",
                options={
                    "check": "text",
                    "expected": "Order summary",
                    "match": "equals",
                    "locator": heading,
                },
            ),
            Step(
                type=StepType.ASSERT,
                text="the price column is there",
                options={
                    "check": "text",
                    "expected": "Price",
                    "match": "equals",
                    "expected_in": {"de": "Preis", "fr": "Tarif"},
                    "locator": {"strategy": "css", "value": "#col-price"},
                },
            ),
            Step(
                type=StepType.ASSERT,
                text="the record is listed",
                options={
                    "check": "text",
                    "expected": "Kind of Blue",
                    "locator": {"strategy": "css", "value": "td"},
                },
            ),
        ]
        result = run_card(driver, settings, card)
        by_language: dict[str, list[StepResult]] = {}
        for step in result.steps:
            if not step.auto:
                by_language.setdefault(step.language, []).append(step)
        english, german, french = (
            by_language[code] for code in ("en-GB", "de-DE", "fr-FR")
        )
        # In the first language everything is compared as written.
        assert [step.status for step in english] == [Status.PASSED] * 4
        assert english[1].message == ""
        # Without a translation the wording is not compared, and the step says so.
        assert german[1].status is Status.PASSED
        assert german[1].message == (
            'In de-DE this reads "Bestellübersicht". The expected text, '
            '"Order summary", is written in en-GB, so the wording was not compared.'
        )
        # With a translation it is compared: German is right, French is "Prix".
        assert german[2].status is Status.PASSED and german[2].message == ""
        assert french[2].status is Status.FAILED
        assert "Expected text equals 'Tarif', but got: Prix" in french[2].message
        # A failed step ends the row, as in any run.
        assert french[3].status is Status.SKIPPED
        # The same check without a translation would have gone on in German.
        assert german[3].status is Status.PASSED

    def test_soft_wording_checks_report_every_wrong_text_of_a_language(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        # The way to test wording per language: the text of each language on
        # the step, as soft checks, so one wrong text does not hide the next.
        def says(element: str, english: str, **others: str) -> Step:
            return Step(
                type=StepType.ASSERT,
                text=f"{element} says {english}",
                soft=True,
                options={
                    "check": "text",
                    "expected": english,
                    "match": "equals",
                    "expected_in": others,
                    "locator": {"strategy": "css", "value": element},
                },
            )

        card = demo_card(site_url, switch="query", name="lang", report_only=True)
        card.steps += [
            says(
                "#title",
                "Order summary",
                de="Bestellung",
                fr="Récapitulatif de commande",
            ),
            says("#col-price", "Price", de="Preis", fr="Tarif"),
            says("#col-item", "Record", de="Schallplatte", fr="Disque"),
        ]
        result = run_card(driver, settings, card)
        wrong = {
            language: [
                step.text
                for step in result.steps
                if step.soft and step.language == language
            ]
            for language in ("en-GB", "de-DE", "fr-FR")
        }
        assert wrong == {
            "en-GB": [],
            "de-DE": ["#title says Order summary", "#col-item says Record"],
            "fr-FR": ["#col-price says Price"],
        }
        assert not any(step.status is Status.SKIPPED for step in result.steps)
        german = [
            step for step in result.steps if step.soft and step.language == "de-DE"
        ]
        assert "Expected text equals 'Bestellung', but got: Bestellübersicht" in (
            german[0].message
        )

    def test_each_language_gets_a_browser_of_its_own(
        self, browser: Browser, site_url: str, settings: Settings
    ) -> None:
        # No setting of the app is touched: the page follows the browser's language.
        opened: list[str] = []
        contexts = []

        def open_language(language: Language) -> tuple[PlaywrightDriver | None, str]:
            opened.append(language.code)
            context = browser.new_context(locale=language.code)
            contexts.append(context)
            return PlaywrightDriver(context.new_page(), timeout_ms=2000), ""

        first = browser.new_context()
        try:
            driver = PlaywrightDriver(first.new_page(), timeout_ms=2000)
            result = run_card(
                driver, settings, demo_card(site_url), open_language=open_language
            )
        finally:
            for context in (first, *contexts):
                context.close()
        assert opened == ["en-GB", "de-DE", "fr-FR"]
        assert problems(result, "de-DE") == GERMAN_DEFECTS
        assert problems(result, "fr-FR") == set()

    def test_a_browser_that_does_not_open_ends_the_run_with_the_reason(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        def open_language(language: Language) -> tuple[PlaywrightDriver | None, str]:
            if language.code == "de-DE":
                return None, "Firefox is not installed"
            return driver, ""

        result = run_card(
            driver, settings, demo_card(site_url), open_language=open_language
        )
        assert result.status is Status.ERROR
        assert result.error == (
            "The browser did not open for de-DE: Firefox is not installed"
        )
        assert {step.language for step in result.steps} == {"en-GB"}


class TestTellingTheAppItsLanguage:
    def test_a_value_in_browser_storage(self, browser: Browser, site_url: str) -> None:
        config = Localization(languages=LANGUAGES, switch="storage", name="lang")
        context = browser.new_context(locale="en-GB")
        try:
            apply_language(context, config, LANGUAGES[2])
            page = context.new_page()
            page.goto(f"{site_url}/l10n.html")
            assert page.evaluate("localStorage.getItem('lang')") == "fr"
            assert page.locator("#title").inner_text() == "Récapitulatif de commande"
        finally:
            context.close()

    def test_a_value_an_app_keeps_in_quotes(
        self, browser: Browser, site_url: str
    ) -> None:
        # An app built on a state store reads its value as JSON text.
        config = Localization(
            languages=[Language(code="de-DE", key="de_DE")],
            switch="storage",
            name="Store__preferredLocale",
            quoted=True,
        )
        context = browser.new_context()
        try:
            apply_language(context, config, config.languages[0])
            page = context.new_page()
            page.goto(f"{site_url}/l10n.html")
            stored = page.evaluate("localStorage.getItem('Store__preferredLocale')")
            assert stored == '"de_DE"'
        finally:
            context.close()

    def test_a_cookie_goes_out_with_the_first_request(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        # A site that picks its language on the server needs the cookie before
        # it is asked for the page, not once the page has loaded.
        sent: list[str] = []

        def note(route: Any) -> None:
            # Every header as it goes out; cookies are not in the short list.
            sent.append(route.request.all_headers().get("cookie", ""))
            route.continue_()

        # Watching the requests also keeps the browser from answering the
        # second and third visit out of its cache.
        driver.page.route("**/l10n.html", note)
        card = demo_card(site_url, switch="cookie", name="lang")
        result = run_card(driver, settings, card)
        assert sent == ["lang=en", "lang=de", "lang=fr"]
        assert problems(result, "de-DE") == GERMAN_DEFECTS
        assert problems(result, "fr-FR") == set()
