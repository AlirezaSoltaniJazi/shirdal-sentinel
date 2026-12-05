"""Variables per environment: the list, its environments and a row to add one."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from sentinel.i18n import t
from sentinel.secrets import MASK
from sentinel.ui.components.csv_upload import import_button
from sentinel.ui.layout import named
from sentinel.variables import (
    KEY_VARIABLE,
    NO_SECRET_HERE,
    SAMPLE_CSV,
    Variable,
    VariableStore,
    looks_secret,
)

GUIDE_LINK = "/guide#secrets"


def suggestions(store: VariableStore, offered: tuple[str, ...]) -> list[str]:
    """The environments still on offer: the ones of the list that are not added yet."""
    return [name for name in offered if not store.find(name)]


def environment_labels(store: VariableStore) -> dict[str, str]:
    """Every environment, the default one marked."""
    default = store.default()
    return {
        name: t("{name} (default)", name=name) if name == default else name
        for name in store.environments()
    }


def key_words(store: VariableStore) -> str:
    """Where the key is, with the home folder written as ``~``."""
    place = store.key_place()
    home = str(Path.home())
    return "~" + place[len(home) :] if place.startswith(home) else place


def permanent_words(variable: Variable, store: VariableStore) -> str:
    """What the Permanent switch of a variable means, for its tooltip."""
    if variable.secret:
        return t(NO_SECRET_HERE)
    place = Path(store.permanent_place()).name or t("a file that is committed")
    if variable.permanent:
        return t(
            "Saved in {place}, which is committed: everyone with the project "
            "has this value. Switch off to keep it on this computer only.",
            place=place,
        )
    return t(
        "Saved on this computer only. Switch on to save it in {place}, which "
        "is committed, so everyone with the project has it.",
        place=place,
    )


def shown_value(variable: Variable) -> str:
    """What the list shows for a variable: a secret is never written out."""
    if not variable.secret:
        return variable.value
    return MASK if variable.readable else t("cannot be read on this computer")


def _variable_rows(
    store: VariableStore, environment: str, changed: Callable[[], None]
) -> None:
    """The variables of one environment: value, marks and a button to remove."""
    from nicegui import ui

    def remove(name: str) -> None:
        store.remove(environment, name)
        changed()

    def move(name: str, permanent: bool) -> None:
        problem = store.make_permanent(environment, name, permanent)
        if problem:
            ui.notify(problem, type="warning", timeout=8000)
        changed()

    found = store.variables(environment)
    if not found:
        ui.label(
            t("{environment} has no variables yet.", environment=environment)
        ).classes("text-sm s-muted")
    for item in found:
        with ui.row().classes("w-full items-center gap-3 no-wrap py-2 viz-row"):
            ui.label(item.name).classes("s-mono text-sm shrink-0").style("width: 260px")
            value = ui.label(shown_value(item)).classes("grow s-mono s-wrap min-w-0")
            if item.secret and not item.readable:
                value.classes("text-warning").tooltip(
                    t(
                        "This secret was encrypted with a key that is not on this "
                        "computer. Save it again to replace it."
                    )
                )
            if item.overrides:
                ui.label(t("Yours")).classes("s-pill s-muted").tooltip(
                    t(
                        "The project has a permanent variable of this name. On this "
                        "computer your own value is used instead. Remove it to go "
                        "back to the permanent one."
                    )
                )
            if item.secret:
                ui.label(t("Secret")).classes("s-pill s-muted").tooltip(
                    t("Saved encrypted, and hidden in everything a run reports")
                )
            permanent = ui.switch(
                t("Permanent"),
                value=item.permanent,
                on_change=lambda event, name=item.name: move(name, bool(event.value)),
            ).props("dense")
            permanent.set_enabled(not item.secret)
            permanent.tooltip(permanent_words(item, store))
            gone = ui.button(icon="close", on_click=lambda name=item.name: remove(name))
            gone.props("flat round dense size=sm color=grey-6")
            named(gone, t("Remove {name}", name=item.name)).tooltip(
                t("Remove. It is gone for everyone once you commit.")
                if item.permanent
                else t("Remove")
            )


def _add_row(
    store: VariableStore, environment: str, changed: Callable[[], None]
) -> None:
    """Inputs for a new variable; a name that exists is replaced."""
    from nicegui import ui

    def save() -> None:
        problem = store.set(
            environment,
            name.value or "",
            value.value or "",
            bool(secret.value),
            bool(permanent.value) and not secret.value,
        )
        if problem:
            ui.notify(problem, type="warning")
            return
        changed()

    def by_name() -> None:
        # A name such as SHOP_PASSWORD says what it holds: the switch goes on.
        if looks_secret(name.value or ""):
            secret.set_value(True)

    with ui.row().classes("w-full items-center gap-3 pt-2"):
        name = ui.input(t("Name"), placeholder="SHOP_URL")
        name.props("outlined dense").style("width: 260px")
        name.on("blur", by_name)
        value = ui.input(t("Value"))
        value.props("outlined dense").classes("grow").style("min-width: 220px")
        value.on("keydown.enter", save)
        secret = ui.switch(
            t("Secret"),
            value=False,
            on_change=lambda event: value.props(
                f"type={'password' if event.value else 'text'}"
            ),
        )
        secret.tooltip(
            t(
                "Off: the value is saved and shown as it is. On: it is saved "
                "encrypted and never shown again, here or in a run. The switch "
                "turns itself on for a name such as SHOP_PASSWORD."
            )
        )
        permanent = ui.switch(t("Permanent"), value=False)
        permanent.bind_enabled_from(secret, "value", lambda on: not on)
        permanent.tooltip(
            t(
                "Off: saved on this computer only. On: saved in a file that is "
                "committed, so everyone with the project has it. A secret cannot "
                "be permanent."
            )
        )
        ui.button(t("Save variable"), icon="save", on_click=save).props(
            "unelevated no-caps"
        ).tooltip(t("A variable of the same name is replaced"))


def _files_row(store: VariableStore, changed: Callable[[], None]) -> None:
    """Import and export of every environment's variables as a CSV file."""
    from nicegui import ui

    def uploaded(text: str) -> None:
        done = store.from_csv(text)
        if done.problem:
            ui.notify(done.problem, type="warning", timeout=8000)
            return
        tone = "warning" if done.skipped else "positive"
        ui.notify(
            t("Imported: {summary}", summary=done.summary()), type=tone, timeout=10000
        )
        changed()

    def export(with_secrets: bool) -> None:
        name = "variables-with-secrets.csv" if with_secrets else "variables.csv"
        ui.download.content(store.to_csv(with_secrets), name, "text/csv")

    async def export_secrets() -> None:
        with ui.dialog() as dialog, ui.card():
            ui.label(t("Export with the secret values?")).classes("font-medium")
            ui.label(
                t(
                    "The file will hold every password and key in plain text. Keep it "
                    "out of the project folder, hand it over in a safe way, and "
                    "delete it afterwards."
                )
            ).classes("text-sm s-muted max-w-md")
            with ui.row().classes("w-full justify-end gap-2"):
                ui.button(t("Cancel"), on_click=lambda: dialog.submit(False)).props(
                    "flat"
                )
                ui.button(t("Export"), on_click=lambda: dialog.submit(True)).props(
                    "unelevated color=negative"
                )
        if await dialog:
            export(True)

    with ui.row().classes("w-full items-center gap-2"):
        import_button(
            uploaded,
            t(
                "Columns: environment, name, value, secret. New environments are "
                "added, and a variable of the same name is replaced."
            ),
        )
        with ui.dropdown_button(
            t("Export CSV"), icon="download", auto_close=True
        ) as out:
            ui.item(t("Without secret values"), on_click=lambda: export(False))
            ui.item(t("With secret values…"), on_click=export_secrets)
        out.props("flat dense no-caps")
        ui.button(
            t("Sample file"),
            icon="description",
            on_click=lambda: ui.download.content(
                SAMPLE_CSV, "variables-sample.csv", "text/csv"
            ),
        ).props("flat dense no-caps").classes("s-muted").tooltip(
            t("A small file in the layout the import reads")
        )


def variables_panel(
    store: VariableStore, remembered: dict[str, Any], offered: tuple[str, ...]
) -> None:
    """Environments and their variables.

    ``remembered`` keeps which environment the person was looking at, and
    ``offered`` is the list of environments to pick a new one from.
    """
    from nicegui import ui

    def chosen() -> str:
        return store.find(str(remembered.get("environment") or "")) or store.default()

    def look_at(name: str) -> None:
        remembered["environment"] = name
        body.refresh()

    def add(event: Any) -> None:
        if not event.value:
            return
        problem = store.add_environment(str(event.value))
        if problem:
            ui.notify(problem, type="warning")
            body.refresh()
            return
        look_at(store.find(str(event.value)))

    async def remove(name: str) -> None:
        with ui.dialog() as dialog, ui.card():
            ui.label(t("Remove {name} and all its variables?", name=name)).classes(
                "font-medium"
            )
            ui.label(
                t(
                    "This cannot be undone. Its permanent variables are removed too, "
                    "for everyone once you commit."
                )
            ).classes("text-sm s-muted")
            with ui.row().classes("w-full justify-end gap-2"):
                ui.button(t("Cancel"), on_click=lambda: dialog.submit(False)).props(
                    "flat"
                )
                ui.button(t("Remove"), on_click=lambda: dialog.submit(True)).props(
                    "unelevated color=negative"
                )
        if await dialog:
            store.remove_environment(name)
            look_at(store.default())

    def make_default(name: str) -> None:
        store.set_default(name)
        body.refresh()

    @ui.refreshable
    def body() -> None:
        current = chosen()
        with ui.card().classes("w-full p-4"):
            with ui.row().classes("w-full items-center gap-3"):
                if current:
                    ui.select(
                        environment_labels(store),
                        value=current,
                        label=t("Environment"),
                        on_change=lambda event: look_at(event.value),
                    ).props("outlined dense options-dense").style("width: 260px")
                    default = ui.button(
                        t("Use by default"),
                        icon="check_circle",
                        on_click=lambda: make_default(current),
                    ).props("flat no-caps")
                    default.set_enabled(current != store.default())
                    default.tooltip(
                        t(
                            "Runs read the default environment's variables, unless "
                            "a run names another one"
                        )
                    )
                    ui.button(
                        t("Remove"), icon="delete", on_click=lambda: remove(current)
                    ).props("flat no-caps color=negative")
                ui.space()
                ui.select(
                    suggestions(store, offered),
                    label=t("Add an environment"),
                    with_input=True,
                    new_value_mode="add-unique",
                    on_change=add,
                ).props("outlined dense options-dense").style("width: 320px").tooltip(
                    t(
                        "Pick one from the list, or type a name of your own and "
                        "press Enter. The list itself is set under Settings."
                    )
                )
        if not current:
            ui.label(
                t(
                    "There is no environment yet. Add one above: pick it from the "
                    "list, or type a name of your own."
                )
            ).classes("text-sm s-muted")
            return
        with ui.card().classes("w-full p-4 gap-0"):
            _variable_rows(store, current, body.refresh)
            _add_row(store, current, body.refresh)

    ui.label(
        t(
            "Values your cards need that differ from one environment to the next, "
            "such as an address, an account or a password. A card names a variable "
            "under Card settings › Secrets and variables and uses it in a step as "
            "{{name}}. Runs read the default environment, which the top bar shows."
        )
    ).classes("text-sm s-muted max-w-3xl")
    with ui.row().classes("items-center gap-3"):
        ui.label(
            t(
                "Saved on this computer only, unless a variable is permanent: those "
                "are in a file you commit. Secrets are saved encrypted, and are "
                "never permanent."
            )
        ).classes("text-sm s-muted").tooltip(
            t(
                "The key that opens the secrets is kept outside the project: "
                "{key_words}. {key_variable} can hold the key instead. In CI, "
                "set an environment variable of the same name as the variable: "
                "it wins over what is saved here.",
                key_words=key_words(store),
                key_variable=KEY_VARIABLE,
            )
        )
        ui.link(t("How secrets and variables work"), GUIDE_LINK).classes("text-xs")
    _files_row(store, body.refresh)
    body()
