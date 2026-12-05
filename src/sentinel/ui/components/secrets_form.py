"""The secrets and variables of a card: a name for the steps, and the key
its value is read from."""

from collections.abc import Callable
from dataclasses import dataclass

from sentinel.i18n import t
from sentinel.models import Card
from sentinel.secrets import ENV_FILE, Source, name_problem, variable_for
from sentinel.ui.layout import named
from sentinel.variables import looks_secret

GUIDE_LINK = "/guide#secrets"


@dataclass
class SecretRow:
    """One secret as the form shows it. The value itself is never part of it."""

    name: str
    variable: str
    place: str  # where its value was found; empty when it is not set
    in_data: bool  # the data rows still have a column of this name
    plain: bool = False  # a variable that is not marked as a secret
    secret: bool = True  # the card names it as a secret, not as a variable

    @property
    def is_set(self) -> bool:
        """True when the value was found somewhere on this computer."""
        return bool(self.place)


def secret_rows(card: Card, source: Source) -> list[SecretRow]:
    """The card's secrets and variables, each with where its value is found."""
    columns = card.data[0] if card.data else {}
    return [
        SecretRow(
            name,
            variable,
            source.place(variable),
            name in columns,
            variable in source.plain,
            name in card.secrets,
        )
        for name, variable in card.outside().items()
    ]


def read_from(row: SecretRow) -> str:
    """The line under a secret's name: its variable, and where that is set."""
    if row.is_set:
        return t(
            "read from {variable}, set in {place}",
            variable=row.variable,
            place=row.place,
        )
    return t("read from {variable}", variable=row.variable)


def _state_words(row: SecretRow) -> str:
    """Where a secret's value comes from, or what to do when it has none."""
    if not row.is_set:
        return t(
            "{variable} has no value on this computer: set it in your "
            "shell, in the {env_file} file, or under Test data. The card will "
            "not run without it.",
            variable=row.variable,
            env_file=ENV_FILE,
        )
    if row.plain:
        return t(
            "{variable} is set in {place}. It is not marked as a secret, so "
            "runs show its value.",
            variable=row.variable,
            place=row.place,
        )
    return t("{variable} is set in {place}.", variable=row.variable, place=row.place)


def add_secret(card: Card, name: str, variable: str, secret: bool = True) -> str:
    """Add a secret, or a variable that may be shown, to the card.

    A key left empty is named after the card. Returns what is wrong with it,
    and adds nothing, when it cannot be added.
    """
    name = name.strip().strip("{}").strip()
    variable = variable.strip() or (variable_for(card.name, name) if name else "")
    if not name:
        return t("Give it a name, such as password.")
    problem = name_problem(name, variable, card)
    if not problem:
        (card.secrets if secret else card.variables)[name] = variable
    return problem


def set_secret(card: Card, name: str, secret: bool) -> None:
    """Make a name of the card a secret, or a variable that may be shown."""
    key = card.secrets.pop(name, None) or card.variables.pop(name, None)
    if key:
        (card.secrets if secret else card.variables)[name] = key


def remove_name(card: Card, name: str) -> None:
    """Take a secret or a variable off the card."""
    card.secrets.pop(name, None)
    card.variables.pop(name, None)


def drop_column(card: Card, name: str) -> None:
    """Remove a column from the card's data rows, with every value in it."""
    for row in card.data:
        row.pop(name, None)
    card.data[:] = [row for row in card.data if row]


def secrets_form(
    card: Callable[[], Card],
    source: Callable[[], Source],
    changed: Callable[[], None],
) -> None:
    """The list of a card's secrets and variables, with a row to add one.

    ``card`` returns the card as it is right now, ``source`` what values are
    read from right now: a variable set while the page is open shows after a
    refresh of the list. ``changed`` is called when a secret is added or
    removed, because the data rows leave out what is a secret.
    """
    from nicegui import ui

    def change(action: Callable[[], object]) -> None:
        action()
        changed()
        listed.refresh()

    def add() -> None:
        problem = add_secret(
            card(), name.value or "", variable.value or "", bool(hidden.value)
        )
        if problem:
            ui.notify(problem, type="warning")
            return
        name.set_value("")
        variable.set_value("")
        hidden.set_value(False)
        changed()
        listed.refresh()

    def by_name() -> None:
        # A name such as password says what it holds: the switch goes on.
        if looks_secret(f"{name.value or ''} {variable.value or ''}"):
            hidden.set_value(True)

    @ui.refreshable
    def listed() -> None:
        rows = secret_rows(card(), source())
        if not rows:
            ui.label(t("This card has no secrets or variables.")).classes(
                "text-sm s-muted"
            )
        for row in rows:
            with ui.row().classes("w-full items-center gap-3 no-wrap s-language"):
                with ui.column().classes("gap-0 grow min-w-0"):
                    ui.label(f"{{{{{row.name}}}}}").classes("s-mono text-sm")
                    ui.label(read_from(row)).classes("s-mono s-muted")
                if row.in_data:
                    ui.button(
                        t("Remove the data column"),
                        on_click=lambda row=row: change(
                            lambda: drop_column(card(), row.name)
                        ),
                    ).props("flat dense no-caps size=sm color=negative").tooltip(
                        t(
                            "The data rows still have a column called '{name}', with "
                            "its values in the card file as plain text. Copy the value "
                            "you need first.",
                            name=row.name,
                        )
                    )
                ui.switch(
                    t("Secret"),
                    value=row.secret,
                    on_change=lambda event, row=row: change(
                        lambda: set_secret(card(), row.name, bool(event.value))
                    ),
                ).props("dense").tooltip(
                    t(
                        "On: hidden as dots in everything a run reports. Off: shown, "
                        "for a value that may be seen, such as an address."
                    )
                )
                state = ui.label(t("Set") if row.is_set else t("Not set")).classes(
                    "s-pill"
                )
                state.classes("text-positive" if row.is_set else "text-warning")
                state.tooltip(_state_words(row))
                remove = ui.button(
                    icon="close",
                    on_click=lambda row=row: change(
                        lambda: remove_name(card(), row.name)
                    ),
                ).props("flat round dense size=sm color=grey-6")
                named(remove, t("Remove {name}", name=row.name)).tooltip(t("Remove"))

    with ui.column().classes("w-full gap-2 pt-4"):
        with ui.row().classes("items-center gap-3"):
            ui.label(t("Secrets and variables")).classes("text-sm font-medium")
            ui.link(t("How this works"), GUIDE_LINK).classes("text-xs")
            ui.link(t("Variables under Test data"), "/data").classes("text-xs")
        ui.label(
            t(
                "What differs from one environment to the next is not written "
                "into the card: an address, an account, a password. Give it a "
                "name, use it in a step as {{{{name}}}}, and say which "
                "variable holds it. The value is read when the card runs: from "
                "your shell, the {env_file} file, or the variables of the "
                "environment under Test data. A secret is never shown; switch "
                "Secret off for a value that may be seen.",
                env_file=ENV_FILE,
            )
        ).classes("text-sm s-muted")
        listed()
        with ui.row().classes("w-full items-center gap-3"):
            name = ui.input(t("Name in steps"), placeholder=t("address"))
            name.props("outlined dense").style("width: 200px")
            name.on("blur", by_name)
            variable = ui.input(
                t("Variable"), placeholder=t("named after the card if empty")
            )
            variable.props("outlined dense").classes("grow").style("min-width: 220px")
            variable.on("keydown.enter", add)
            variable.on("blur", by_name)
            hidden = ui.switch(t("Secret"), value=False).props("dense")
            hidden.tooltip(
                t(
                    "Off: runs show the value. On: it is hidden as dots. The switch "
                    "turns itself on for a name such as password."
                )
            )
            ui.button(t("Add"), icon="add", on_click=add).props("flat no-caps")
            named(
                ui.button(icon="refresh", on_click=listed.refresh), t("Check again")
            ).props("flat round dense color=grey-6").tooltip(
                t("Check again which variables are set")
            )
