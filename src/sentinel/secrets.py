"""Secrets a card needs, such as a password, read from the environment.

A card names its secrets and the environment variable each one comes from. The
values never stand in the card file: they are read when the card runs, filled
into the steps at the last moment, and hidden in everything a run reports.
"""

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sentinel.compiler.claude_cli import Llm, LlmResult
from sentinel.data_rows import Row, placeholders
from sentinel.models import LANGUAGE_COLUMNS, Card
from sentinel.tokens import MASK
from sentinel.variables import ENVIRONMENT_VARIABLE, VariableStore

ENV_FILE = ".env"
# A shorter value would be hidden inside ordinary words and numbers too.
_SHORTEST_HIDDEN = 3
_LINE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$")
_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def read_env_file(path: Path) -> dict[str, str]:
    """The variables of a ``.env`` file: ``NAME=value`` lines; empty if there is none.

    Blank lines and lines starting with ``#`` are left out, ``export`` in
    front is allowed, and quotes around a value are taken off.
    """
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return {}
    found = {}
    for line in lines:
        match = _LINE.match(line)
        if match is None or line.lstrip().startswith("#"):
            continue
        value = match.group(2)
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        found[match.group(1)] = value
    return found


def environment(root: Path) -> dict[str, str]:
    """Where secrets are read from: the project's ``.env`` file, then the real
    environment, which wins when both set a variable."""
    return {**read_env_file(root / ENV_FILE), **os.environ}


def environment_prefix(name: str) -> str:
    """What marks a name as belonging to one environment: ``UAT_QA__`` for "UAT (QA)".

    ``UAT_QA__SHOP_URL`` in the ``.env`` file or the shell is the value of
    ``SHOP_URL`` in that environment only.
    """
    words = re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_").upper()
    return f"{words}__" if words else ""


@dataclass(frozen=True)
class Source:
    """Everything a run can read a card's secrets and variables from."""

    values: dict[str, str]
    plain: frozenset[str] = frozenset()  # keys whose value is not a secret
    environment: str = ""  # the environment that is in use
    problem: str = ""  # why the environment asked for cannot be used
    places: dict[str, str] = field(default_factory=dict)  # key: where it was found
    # Keys whose value is a variable under Test data that is marked as a secret.
    guarded: frozenset[str] = frozenset()

    def place(self, key: str) -> str:
        """Where the value of a key comes from, in words; empty when not set."""
        return self.places.get(key, "")


def known_environments(
    store: VariableStore, offered: tuple[str, ...] = ()
) -> list[str]:
    """Every environment a run can name: the ones with variables under Test
    data, then the ones the settings offer."""
    known = store.environments()
    taken = {name.casefold() for name in known}
    return known + [name for name in offered if name.casefold() not in taken]


def _choose(
    store: VariableStore, asked: str, offered: tuple[str, ...]
) -> tuple[str, str]:
    """The environment of a run, and why the one asked for cannot be used."""
    if not asked:
        return store.default(), ""
    known = known_environments(store, offered)
    for name in known:
        if name.casefold() == asked.strip().casefold():
            return name, ""
    return "", (
        f"There is no environment called '{asked}' "
        f"(there is: {', '.join(known) or 'none yet'})."
    )


def _for_one(found: dict[str, str], prefix: str) -> dict[str, str]:
    """The entries that carry an environment's prefix, without the prefix."""
    if not prefix:
        return {}
    return {
        key[len(prefix) :]: value
        for key, value in found.items()
        if key.startswith(prefix) and len(key) > len(prefix)
    }


def read_source(
    root: Path, store: VariableStore, asked: str = "", offered: tuple[str, ...] = ()
) -> Source:
    """What a run reads values from. The first of these that has one wins:

    1. the shell, with the environment's prefix (``UAT__NAME``), then without;
    2. the ``.env`` file with the prefix;
    3. the variables of the environment under Test data;
    4. the ``.env`` file without a prefix.

    So the shell beats files and the web app, and a value given for one
    environment beats a value given for all of them. The environment is
    ``asked``, or the one named in ``SENTINEL_ENV``, or the default one.
    """
    asked = asked or os.environ.get(ENVIRONMENT_VARIABLE, "")
    name, problem = _choose(store, asked, offered)
    prefix = environment_prefix(name)
    kept, open_names = store.for_run(name) if name else ({}, frozenset())
    file = {
        key: value for key, value in read_env_file(root / ENV_FILE).items() if value
    }
    shell = {key: value for key, value in os.environ.items() if value}
    panel = f"{name}, under Test data"
    # From the weakest to the strongest: a later layer replaces an earlier one.
    layers: list[tuple[dict[str, str], str]] = [
        (file, f"the {ENV_FILE} file"),
        (kept, panel),
        (_for_one(file, prefix), f"the {ENV_FILE} file, as {prefix}"),
        (shell, "your shell"),
        (_for_one(shell, prefix), f"your shell, as {prefix}"),
    ]
    values: dict[str, str] = {}
    places: dict[str, str] = {}
    for found, place in layers:
        for key, value in found.items():
            values[key] = value
            places[key] = f"{place}{key}" if place.endswith("__") else place
    from_panel = {key for key in kept if places[key] == panel}
    for item in store.variables(name) if name else []:
        if item.permanent and item.name in from_panel:
            places[item.name] = f"{panel} (permanent)"
    return Source(
        values,
        frozenset(from_panel & open_names),
        name,
        problem,
        places,
        frozenset(from_panel - open_names),
    )


def split(
    card: Card, values: dict[str, str], source: Source
) -> tuple[dict[str, str], dict[str, str]]:
    """A card's values in two parts: what must be hidden, and what may be shown.

    A value is shown when the card names it as a variable, or when it is a
    variable under Test data that is not marked as a secret. A variable that
    Test data marks as a secret is hidden whatever the card calls it.
    """
    keys = card.outside()

    def may_be_shown(name: str) -> bool:
        if keys[name] in source.guarded:
            return False
        return name in card.variables or keys[name] in source.plain

    shown = {name: value for name, value in values.items() if may_be_shown(name)}
    hidden = {name: value for name, value in values.items() if name not in shown}
    return hidden, shown


def used_secrets(card: Card) -> list[str]:
    """The secrets and variables of a card that a step, the description or the
    start URL uses."""
    used = set(placeholders(" ".join(card.texts())))
    return [name for name in card.outside() if name in used]


def resolve(card: Card, env: dict[str, str]) -> tuple[dict[str, str], list[str]]:
    """The value of everything the card reads from outside, and what is not set.

    The second list names what is missing as ``name (VARIABLE)``. A variable
    that is set but empty counts as missing: an empty password is never meant.
    """
    values, missing = {}, []
    keys = card.outside()
    for name in used_secrets(card):
        value = env.get(keys[name], "")
        if value:
            values[name] = value
        else:
            missing.append(f"{name} ({keys[name]})")
    return values, missing


def missing_message(missing: list[str], environment_name: str = "") -> str:
    """What to tell the person when what a card needs is not set."""
    prefix = environment_prefix(environment_name)
    panel = (
        f"add it to the {environment_name} environment under Test data"
        if environment_name
        else "add it to an environment under Test data"
    )
    only = f" (or with {prefix} in front, for this environment only)" if prefix else ""
    return (
        "This card needs values that are not set on this computer: "
        f"{', '.join(missing)}. Set the name in your shell or in the {ENV_FILE} "
        f"file next to pyproject.toml{only}, or {panel}."
    )


def hide(text: str | None, values: dict[str, str]) -> str | None:
    """A text with every secret value replaced, so it can be shown and stored."""
    if not text:
        return text
    for value in sorted(values.values(), key=len, reverse=True):
        if len(value) >= _SHORTEST_HIDDEN:
            text = text.replace(value, MASK)
    return text


def hide_in(value: Any, values: dict[str, str]) -> Any:
    """The same as ``hide``, for every text inside lists and dictionaries."""
    if isinstance(value, str):
        return hide(value, values)
    if isinstance(value, list):
        return [hide_in(item, values) for item in value]
    if isinstance(value, dict):
        return {key: hide_in(item, values) for key, item in value.items()}
    return value


def own_columns(row: Row, card: Card) -> Row:
    """A data row without the columns that are named like a secret of the card.

    Such a column is left over from before the value was moved to the
    environment. The secret is what counts, and the old value must not be
    typed, shown or handed to Claude.
    """
    return {name: value for name, value in row.items() if name not in card.outside()}


def variable_for(card_name: str, secret: str) -> str:
    """A name for the environment variable of a card's secret: ``SHOP_PASSWORD``."""
    words = re.sub(r"[^A-Za-z0-9]+", "_", f"{card_name} {secret}").strip("_").upper()
    return words if words[:1].isalpha() else f"SECRET_{words}".rstrip("_")


def name_problem(name: str, variable: str, card: Card) -> str:
    """Why a secret cannot be added to a card; empty when it can."""
    if not _NAME.match(name):
        return "The name can only have letters, digits and _, and no digit first."
    if not _NAME.match(variable):
        return (
            "An environment variable's name can only have letters, digits and _, "
            "and no digit first."
        )
    if name in LANGUAGE_COLUMNS:
        return f"'{name}' is taken: it stands for the language of a run."
    if name in card.outside():
        return f"This card already has a secret or variable called '{name}'."
    return ""


class Discreet:
    """Claude, asked without the values of a card's secrets.

    A page can show what was typed into it, and the page is part of what
    Claude is asked about. Every value is taken out of the question first.
    """

    def __init__(self, llm: Llm, values: dict[str, str]) -> None:
        self._llm = llm
        self._values = values

    def ask(self, system: str, prompt: str, schema: dict[str, Any]) -> LlmResult:
        """Ask the question with every secret value replaced."""
        return self._llm.ask(system, hide(prompt, self._values) or "", schema)
