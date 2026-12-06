"""Checking one web page without writing a card: for accessibility, or for
localization in a main language and the languages it is translated into.

The page opens in the browser a card would run in, with a saved profile when
one is chosen, and is looked at the way a card's run looks at its pages. A
check that was made can be kept as a card, to run again.
"""

from collections.abc import Callable
from typing import Any

from nicegui import app, run, ui

from sentinel.accessibility import DEFAULT_STANDARD, standard_choices
from sentinel.i18n import later, t
from sentinel.languages import (
    DEFAULT_KEY_STYLE,
    KEY_STYLES,
    language_choices,
    language_name,
    styled_key,
    tidy_code,
)
from sentinel.models import AccessibilityWatch, Card, LocalizationLevel
from sentinel.page_check import (
    CLEAN,
    Found,
    PageCheck,
    address_of,
    check_card,
    run_check,
)
from sentinel.profiles import list_profiles
from sentinel.ui.components.findings import (
    accessibility_findings,
    localization_findings,
)
from sentinel.ui.components.inspector_parts import session_choices
from sentinel.ui.components.localization_form import build, switch_fields
from sentinel.ui.layout import header, page_body, page_title
from sentinel.ui.services import get_cards, get_settings

ACCESSIBILITY_ABOUT = later(
    "Scan one web page for accessibility problems, without writing a card. "
    "The page opens in the browser a card runs in."
)
LOCALIZATION_ABOUT = later(
    "Check one web page in its main language and in the languages it is "
    "translated into, without writing a card. Each language opens in a fresh "
    "browser."
)
_TARGET = {"address": "", "profile": CLEAN, "window": False}


def short_address(url: str) -> str:
    """An address without its scheme, as a card's name gives it."""
    return url.split("://", 1)[-1].rstrip("/")


def _outcome(
    found: Found, show: Callable[[list[dict[str, Any]]], None], nothing: str
) -> None:
    """Why the page could not be looked at, that nothing was found, or what was."""
    if found.error:
        with ui.row().classes("w-full items-center gap-2 no-wrap"):
            ui.icon("error").classes("text-negative shrink-0")
            ui.label(found.error).classes("text-sm s-wrap")
    elif not found.details:
        with ui.row().classes("items-center gap-2 no-wrap"):
            ui.icon("check_circle").classes("text-positive shrink-0")
            ui.label(nothing).classes("text-sm")
    else:
        show(found.details)


class _CheckPage:
    """What both checks have: the page to check and the browser it opens in,
    the button that starts the check, and what it found.

    The choices are kept for the next visit.
    """

    kept = ""
    defaults: dict[str, Any] = {}

    def __init__(self) -> None:
        kept = app.storage.user.get(self.kept)
        self.values: dict[str, Any] = {
            **self.defaults,
            **(kept if isinstance(kept, dict) else {}),
        }
        self.profiles = session_choices(list_profiles(get_settings()))
        if self.values["profile"] not in self.profiles:
            self.values["profile"] = CLEAN
        self.running = False
        self.stop_asked = False
        self.check: PageCheck | None = None
        self.card: Card | None = None

    def card_for(self, url: str) -> tuple[Card | None, str]:
        """The card that checks the page, or None and what is missing."""
        raise NotImplementedError

    def form(self) -> None:
        """The choices of this check."""
        raise NotImplementedError

    def show(self, check: PageCheck) -> None:
        """What the check found."""
        raise NotImplementedError

    def change(self, key: str, value: Any) -> None:
        """Take a choice of the form."""
        self.values[key] = value

    def target(self) -> None:
        """The address of the page, and the browser to open it in."""
        with ui.row().classes("w-full items-center gap-3"):
            address = ui.input(
                t("Address"),
                value=self.values["address"],
                placeholder="https://example.com",
                on_change=lambda event: self.change("address", event.value or ""),
            )
            address.props("outlined dense").classes("grow").style("min-width: 260px")
            address.on("keydown.enter", self.go)
            ui.select(
                self.profiles,
                value=self.values["profile"],
                label=t("Browser session"),
                on_change=lambda event: self.change("profile", event.value or CLEAN),
            ).props("outlined dense options-dense").style("width: 220px")
            ui.switch(
                t("Show its window"),
                value=bool(self.values["window"]),
                on_change=lambda event: self.change("window", bool(event.value)),
            )

    def buttons(self) -> None:
        """Start the check, and stop it."""
        with ui.row().classes("items-center gap-2"):
            ui.button(t("Check the page"), icon="fact_check", on_click=self.go).props(
                "no-caps"
            ).bind_enabled_from(self, "running", lambda running: not running)
            ui.button(t("Stop"), icon="stop", on_click=self.stop).props(
                "flat no-caps"
            ).bind_visibility_from(self, "running")

    def stop(self) -> None:
        """End the check before its next language."""
        self.stop_asked = True

    async def go(self) -> None:
        """Check the page, in a browser of its own."""
        if self.running:
            return
        url = address_of(self.values["address"])
        if url is None:
            ui.notify(
                t("Type the address of a web page, such as https://example.com."),
                type="warning",
            )
            return
        card, problem = self.card_for(url)
        if card is None:
            ui.notify(problem, type="warning")
            return
        app.storage.user[self.kept] = dict(self.values)
        self.running, self.stop_asked, self.check = True, False, None
        self.results.refresh()
        try:
            self.check = await run.io_bound(
                run_check, get_settings(), card, lambda: self.stop_asked
            )
            self.card = card
        finally:
            self.running = False
            self.results.refresh()

    def keep(self) -> None:
        """Save the check as a card, and open it."""
        if self.card is None:
            return
        get_cards().save(self.card)
        ui.navigate.to(f"/card/{self.card.id}")

    @ui.refreshable_method
    def results(self) -> None:
        """What the check found, or that it is under way."""
        if self.running:
            with ui.row().classes("items-center gap-3"):
                ui.spinner(size="sm")
                ui.label(t("Checking the page…")).classes("text-sm")
            return
        check = self.check
        if check is None:
            return
        if check.error:
            _outcome(Found(error=check.error), lambda details: None, "")
            return
        if check.stopped:
            ui.label(t("Stopped before every language was checked.")).classes(
                "text-sm s-muted"
            )
        self.show(check)
        if self.card is not None:
            ui.button(
                t("Keep as a card"), icon="bookmark_add", on_click=self.keep
            ).props("flat no-caps").tooltip(
                t("Save this check as a card, to run it again or in CI.")
            )

    def build(self, title: str, about: str) -> None:
        """Lay out the page."""
        with page_body("max-w-5xl"):
            with ui.column().classes("gap-0"):
                page_title(t(title))
                ui.label(t(about)).classes("text-sm s-muted")
            with ui.card().classes("w-full p-4 gap-4"):
                self.target()
                self.form()
                self.buttons()
            with ui.column().classes("w-full gap-4").props('aria-live="polite"'):
                self.results()


class AccessibilityCheck(_CheckPage):
    """One page scanned against a standard of WCAG."""

    kept = "check_accessibility"
    defaults = {**_TARGET, "standard": DEFAULT_STANDARD}

    def card_for(self, url: str) -> tuple[Card | None, str]:
        standard = self.values["standard"]
        if standard not in standard_choices():
            standard = DEFAULT_STANDARD
        return (
            check_card(
                t("Accessibility of {page}", page=short_address(url)),
                url,
                self.values["profile"],
                bool(self.values["window"]),
                accessibility=AccessibilityWatch(standard=standard),
            ),
            "",
        )

    def form(self) -> None:
        choices = standard_choices()
        if self.values["standard"] not in choices:
            self.values["standard"] = DEFAULT_STANDARD
        with ui.row().classes("items-center gap-3"):
            ui.select(
                choices,
                value=self.values["standard"],
                label=t("Standard and level"),
                on_change=lambda event: self.change("standard", event.value),
            ).props("outlined dense options-dense").style("width: 330px")
            ui.link(t("What the levels mean"), "/guide#accessibility").classes(
                "text-xs"
            )

    def show(self, check: PageCheck) -> None:
        for found in check.found:
            _outcome(
                found,
                accessibility_findings,
                t("No accessibility problems found on this page."),
            )


class LocalizationCheck(_CheckPage):
    """One page in its main language, then in each language it is translated into."""

    kept = "check_localization"
    defaults = {
        **_TARGET,
        "main": "en-GB",
        "targets": [],
        "switch": "browser",
        "name": "",
        "quoted": False,
        "style": DEFAULT_KEY_STYLE,
        "ignore": "",
    }

    def __init__(self) -> None:
        super().__init__()
        self.style: Any = None

    def card_for(self, url: str) -> tuple[Card | None, str]:
        main = tidy_code(str(self.values["main"] or ""))
        if not main:
            return None, t("Choose the main language.")
        targets = [
            tidy_code(str(code))
            for code in self.values["targets"] or []
            if tidy_code(str(code)).lower() != main.lower()
        ]
        if not targets:
            return None, t("Choose at least one target language.")
        style = self.values["style"]
        rows = [
            {"code": code, "key": styled_key(code, style)}
            for code in dict.fromkeys([main, *targets])
        ]
        config, problem = build(
            {
                **self.values,
                "languages": rows,
                "check": list(LocalizationLevel),
                "report_only": False,
            }
        )
        if config is None:
            return None, problem
        return (
            check_card(
                t("Localization of {page}", page=short_address(url)),
                url,
                self.values["profile"],
                bool(self.values["window"]),
                localization=config,
            ),
            "",
        )

    def change(self, key: str, value: Any) -> None:
        super().change(key, value)
        if key == "switch" and self.style is not None:
            self.style.set_visibility(value != "browser")

    def form(self) -> None:
        # A language typed by hand, not on the list, is offered again.
        chosen = [self.values["main"], *(self.values["targets"] or [])]
        choices = language_choices() | {
            code: code for code in chosen if code not in language_choices()
        }
        with ui.grid().classes("w-full gap-x-6 gap-y-4 grid-cols-1 md:grid-cols-2"):
            with ui.column().classes("w-full gap-3"):
                # What a field is for is said under it: a tooltip on a list
                # stays open after a choice, over the fields below.
                main = ui.select(
                    choices,
                    value=self.values["main"],
                    label=t("Main language"),
                    with_input=True,
                    new_value_mode="add-unique",
                    on_change=lambda event: self.change("main", event.value or ""),
                ).props("outlined dense options-dense")
                main.classes("w-full").props["hint"] = t(
                    "The language the page was written in. A text that reads the "
                    "same in a target language counts as not translated."
                )
                targets = ui.select(
                    choices,
                    value=list(self.values["targets"] or []),
                    label=t("Target languages"),
                    multiple=True,
                    with_input=True,
                    new_value_mode="add-unique",
                    on_change=lambda event: self.change("targets", event.value or []),
                ).props("outlined dense options-dense use-chips")
                targets.classes("w-full").props["hint"] = t(
                    "The languages the page is translated into. Search the list, "
                    "or type a code that is not on it and press Enter."
                )
                ui.textarea(
                    t("Texts that need no translation, one per line"),
                    value=self.values["ignore"],
                    on_change=lambda event: self.change("ignore", event.value or ""),
                ).props("outlined dense autogrow").classes("w-full")
            with ui.column().classes("w-full gap-3"):
                switch_fields(self.values, self.change, explained=False)
                self.style = ui.select(
                    KEY_STYLES,
                    value=self.values["style"],
                    label=t("Value format"),
                    on_change=lambda event: self.change("style", event.value),
                ).props("outlined dense options-dense")
                self.style.classes("w-full").set_visibility(
                    self.values["switch"] != "browser"
                )
                ui.link(t("How this works"), "/guide#localization").classes("text-xs")

    def show(self, check: PageCheck) -> None:
        main = check.found[0].language if check.found else ""
        for found in check.found:
            with ui.column().classes("w-full gap-2"):
                with ui.row().classes("items-center gap-2"):
                    ui.label(
                        f"{language_name(found.language)} · {found.language}"
                    ).classes("text-base font-medium").props(
                        'role="heading" aria-level="2"'
                    )
                    if found.language == main:
                        ui.label(t("Main language")).classes("s-pill s-muted")
                _outcome(
                    found,
                    localization_findings,
                    t("No localization problems found on this page."),
                )


@ui.page("/accessibility")
def page_accessibility() -> None:
    """Scan one web page for accessibility problems."""
    header("Accessibility")
    AccessibilityCheck().build("Accessibility", ACCESSIBILITY_ABOUT)


@ui.page("/localization")
def page_localization() -> None:
    """Check one web page in several languages."""
    header("Localization")
    LocalizationCheck().build("Localization", LOCALIZATION_ABOUT)
