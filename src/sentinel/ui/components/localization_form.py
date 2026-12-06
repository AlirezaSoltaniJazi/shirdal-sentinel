"""The card's settings for checking it in several languages."""

from collections.abc import Callable
from typing import Any

from pydantic import ValidationError

from sentinel.languages import (
    KEY_STYLES,
    guess_style,
    language_choices,
    language_name,
    styled_key,
    tidy_code,
)
from sentinel.localization import LEVEL_LABELS
from sentinel.models import Card, Language, Localization, LocalizationLevel
from sentinel.i18n import later, t
from sentinel.ui.layout import named

GUIDE_LINK = "/guide#localization"
SWITCH_CHOICES: dict[str, str] = {
    "storage": later("Browser storage (localStorage)"),
    "cookie": later("A cookie"),
    "query": later("A parameter in the address (?name=value)"),
    "browser": later("Nothing more: it follows the browser's language"),
}
_NAME_LABELS: dict[str, str] = {
    "storage": later("Storage key, for example i18nextLng"),
    "cookie": later("Cookie name, for example django_language"),
    "query": later("Parameter name, for example lang"),
}
Rows = list[dict[str, str]]  # one language each: its "code" and the app's "key"
_EXAMPLE: Rows = [
    {"code": "en-GB", "key": "en_GB"},
    {"code": "de-DE", "key": "de_DE"},
    {"code": "fr-FR", "key": "fr_FR"},
]


def rows_of(languages: list[Language]) -> Rows:
    """A card's languages as the rows of the form."""
    return [{"code": language.code, "key": language.key} for language in languages]


def add_language(rows: Rows, code: str, style: str) -> str:
    """Add a language at the end, with the app's value in the chosen format.

    Returns what is wrong when it cannot be added, or an empty text.
    """
    try:
        tidy = Language(code=tidy_code(code)).code
    except ValidationError:
        return t(
            "'{code}' is not a language code. One looks like de or de-DE.", code=code
        )
    if any(tidy_code(row["code"]).lower() == tidy.lower() for row in rows):
        return t("{code} is in the list already.", code=tidy)
    rows.append({"code": tidy, "key": styled_key(tidy, style)})
    return ""


def move_up(rows: Rows, index: int) -> None:
    """Swap a language with the one before it; the first one is the reference."""
    if 0 < index < len(rows):
        rows[index - 1], rows[index] = rows[index], rows[index - 1]


def restyle(rows: Rows, style: str) -> None:
    """Write the app's value of every language in one format."""
    for row in rows:
        row["key"] = styled_key(row["code"], style)


def style_of(rows: Rows) -> str:
    """The format the app's values are written in, for the select to show."""
    return guess_style([(row["code"], row["key"]) for row in rows])


def parse_lines(text: str) -> list[str]:
    """One entry per line, without blanks."""
    return [line.strip() for line in text.splitlines() if line.strip()]


def build(values: dict[str, Any]) -> tuple[Localization | None, str]:
    """The setting for what the form says, or None and what is wrong with it."""
    rows = [
        {"code": row["code"], "key": row.get("key", "").strip()}
        for row in values.get("languages") or []
    ]
    # A value that only repeats the code says nothing, so it is not kept.
    for row in rows:
        if row["key"] == tidy_code(row["code"]):
            row["key"] = ""
    try:
        return (
            Localization(
                languages=rows,  # type: ignore[arg-type]
                switch=values.get("switch", "browser"),
                name=str(values.get("name") or "").strip(),
                quoted=bool(values.get("quoted")) and values.get("switch") == "storage",
                check=values.get("check") or list(LocalizationLevel),
                report_only=bool(values.get("report_only")),
                ignore=parse_lines(values.get("ignore", "")),
            ),
            "",
        )
    except ValidationError as error:
        first = error.errors()[0]
        if first["loc"][:1] == ("languages",) and first["type"] == "too_short":
            return None, t("Add at least one language.")
        return None, str(first["msg"]).removeprefix("Value error, ")


def values_of(config: Localization | None) -> dict[str, Any]:
    """What the form shows for a card's setting; an example when it has none."""
    if config is None:
        return {
            "languages": [dict(row) for row in _EXAMPLE],
            "switch": "browser",
            "name": "",
            "quoted": False,
            "check": list(LocalizationLevel),
            "report_only": False,
            "ignore": "",
        }
    return {
        "languages": rows_of(config.languages),
        "switch": config.switch,
        "name": config.name,
        "quoted": config.quoted,
        "check": list(config.check),
        "report_only": config.report_only,
        "ignore": "\n".join(config.ignore),
    }


def _language_rows(rows: Rows, changed: Callable[[], None]) -> None:
    """The languages of the card: one list to add to, reorder and remove from."""
    from nicegui import ui

    def add(event: Any) -> None:
        if not event.value:
            return
        problem = add_language(rows, str(event.value), style.value)
        if problem:
            ui.notify(problem, type="warning")
        changed()
        listed.refresh()

    def change(action: Callable[[], None]) -> None:
        action()
        changed()
        listed.refresh()

    def set_value(row: dict[str, str], value: str) -> None:
        row["key"] = value.strip()
        changed()

    @ui.refreshable
    def listed() -> None:
        for index, row in enumerate(rows):
            with ui.row().classes("w-full items-center gap-3 no-wrap s-language"):
                ui.label(str(index + 1)).classes("s-index")
                with ui.column().classes("gap-0 grow min-w-0"):
                    ui.label(language_name(row["code"])).classes("text-sm font-medium")
                    ui.label(row["code"]).classes("s-mono s-muted")
                value = ui.input(
                    t("Value in the app"),
                    value=row["key"],
                    placeholder=row["code"],
                    on_change=lambda event, row=row: set_value(row, event.value or ""),
                ).props("outlined dense input-class='s-mono'")
                value.classes("shrink-0").style("width: 180px")
                if index == 0:
                    ui.label(t("Reference")).classes("s-pill s-muted").tooltip(
                        t(
                            "The other languages are compared with this one: a text "
                            "that reads the same as here counts as not translated."
                        )
                    )
                else:
                    up = ui.button(
                        icon="arrow_upward",
                        on_click=lambda index=index: change(
                            lambda: move_up(rows, index)
                        ),
                    ).props("flat round dense size=sm color=grey-6")
                    named(up, t("Move {code} up", code=row["code"])).tooltip(
                        t("Move up")
                    )
                remove = ui.button(
                    icon="close",
                    on_click=lambda index=index: change(lambda: rows.pop(index)),
                ).props("flat round dense size=sm color=grey-6")
                named(remove, t("Remove {name}", name=row["code"])).tooltip(t("Remove"))
        left = {
            code: label
            for code, label in language_choices().items()
            if code not in {tidy_code(row["code"]) for row in rows}
        }
        adder = ui.select(
            left,
            label=t("Add a language"),
            with_input=True,
            new_value_mode="add-unique",
            on_change=add,
        ).props("outlined dense options-dense")
        adder.classes("w-full").tooltip(
            t(
                "Search the list, or type a code that is not on it, such as de-LU, "
                "and press Enter."
            )
        )

    with ui.column().classes("w-full gap-2"):
        with ui.row().classes("w-full items-center justify-between"):
            ui.label(t("Languages")).classes("text-sm font-medium")
            style = ui.select(
                KEY_STYLES,
                value=style_of(rows),
                label=t("Value format"),
                on_change=lambda event: change(lambda: restyle(rows, event.value)),
            ).props("outlined dense options-dense")
            style.style("width: 150px").tooltip(
                t(
                    "How the app writes a language: de_DE, de or de-DE. Choosing one "
                    "rewrites the value of every language; a single one that "
                    "differs, such as no_NO, can be corrected in its box."
                )
            )
        listed()


def switch_fields(
    values: dict[str, Any], change: Callable[[str, Any], None], explained: bool = True
) -> None:
    """Where the app keeps its language: storage, a cookie or the address.

    ``explained`` adds what the choice is for, as it is said for a card.
    """
    from nicegui import ui

    def name_label(switch: str) -> str:
        """What the box for the key, cookie or parameter is called."""
        return t(_NAME_LABELS[switch]) if switch in _NAME_LABELS else t("Name")

    def choose(event: Any) -> None:
        name.props["label"] = name_label(event.value)
        name.set_visibility(event.value != "browser")
        quoted.set_visibility(event.value == "storage")
        change("switch", event.value)

    where = ui.select(
        {key: t(label) for key, label in SWITCH_CHOICES.items()},
        value=values["switch"],
        label=t("Where the app keeps its language"),
        on_change=choose,
    ).props("outlined dense options-dense")
    where.classes("w-full")
    if explained:
        where.tooltip(
            t(
                "The value of each language is written there before the card's "
                "first page opens."
            )
        )
    name = ui.input(
        name_label(values["switch"]),
        value=values["name"],
        on_change=lambda event: change("name", event.value or ""),
    ).props("outlined dense")
    name.classes("w-full")
    name.set_visibility(values["switch"] != "browser")
    quoted = ui.checkbox(
        t('The value is stored in quotes, as JSON: "de_DE"'),
        value=values["quoted"],
        on_change=lambda event: change("quoted", bool(event.value)),
    )
    quoted.tooltip(
        t(
            "Look at the value in the browser's developer tools (Application, "
            "Local storage). If it is shown with quotes around it, tick this: an "
            "app that expects them does not read a value without."
        )
    )
    quoted.set_visibility(values["switch"] == "storage")


def localization_form(card: Callable[[], Card]) -> None:
    """The card's switch for running in several languages, with its choices.

    ``card`` returns the card as it is right now: a run replaces the card
    object, and a choice must land on the new one.
    """
    from nicegui import ui

    values = values_of(card().localization)
    state = {"on": card().localization is not None}

    def apply() -> None:
        """Put what the form says on the card; say so when it cannot be used yet."""
        if not state["on"]:
            card().localization = None
            problem.set_text("")
            return
        config, wrong = build(values)
        problem.set_text(
            t("Not applied yet: {problem}", problem=wrong) if wrong else ""
        )
        if config is not None:
            card().localization = config

    def change(key: str, value: Any) -> None:
        values[key] = value
        apply()

    def switch(event: Any) -> None:
        state["on"] = bool(event.value)
        apply()

    def level(which: LocalizationLevel, wanted: bool) -> None:
        chosen = [item for item in values["check"] if item != which]
        values["check"] = [*chosen, which] if wanted else chosen
        apply()

    with ui.column().classes("w-full gap-2 pt-4"):
        with ui.row().classes("items-center gap-3"):
            enabled = ui.switch(
                t("Check localization: run the card once per language"),
                value=state["on"],
                on_change=switch,
            )
            enabled.tooltip(
                t(
                    "The card runs in each language, in a fresh browser, and every "
                    "page is checked for texts that are not translated, broken "
                    "texts, and dates and numbers in the wrong format."
                )
            )
            ui.link(t("How this works"), GUIDE_LINK).classes("text-xs")
        with ui.column().classes("w-full gap-3") as choices:
            with ui.grid().classes("w-full gap-x-6 gap-y-4 grid-cols-1 md:grid-cols-2"):
                _language_rows(values["languages"], apply)
                with ui.column().classes("w-full gap-4"):
                    switch_fields(values, change)
                    ui.textarea(
                        t("Texts that need no translation, one per line"),
                        value=values["ignore"],
                        on_change=lambda event: change("ignore", event.value or ""),
                    ).props("outlined dense autogrow").classes("w-full").tooltip(
                        t(
                            "A brand or product name, for example. A text made only "
                            "of these is not reported as not translated."
                        )
                    )
            with ui.row().classes("w-full items-center gap-4"):
                ui.label(t("Check for")).classes("text-sm s-muted")
                for which in LocalizationLevel:
                    ui.checkbox(
                        t(LEVEL_LABELS[which.value]),
                        value=which in values["check"],
                        on_change=lambda event, which=which: level(which, event.value),
                    )
                ui.switch(
                    t("Report only, never fail the card"),
                    value=values["report_only"],
                    on_change=lambda event: change("report_only", bool(event.value)),
                )
            problem = ui.label("").classes("text-sm text-warning")
        choices.bind_visibility_from(enabled, "value")
