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
from sentinel.variables import ENVIRONMENT_VARIABLE, VariableStore

ENV_FILE = ".env"
MASK = "••••••"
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


@dataclass(frozen=True)
class Source:
    """Everything a run can read a card's secrets and variables from."""

    values: dict[str, str]
    plain: frozenset[str] = frozenset()  # keys whose value is not a secret
    environment: str = ""  # the environment under Test data that is in use
    problem: str = ""  # why the environment asked for cannot be used
    places: dict[str, str] = field(default_factory=dict)  # key: where it was found

    def place(self, key: str) -> str:
        """Where the value of a key comes from, in words; empty when not set."""
        return self.places.get(key, "")


def read_source(root: Path, store: VariableStore, asked: str = "") -> Source:
    """What a run reads values from, the first that has one winning:

    the real environment, the project's ``.env`` file, then the variables of
    an environment under Test data. That environment is ``asked``, or the one
    named in ``SENTINEL_ENV``, or the default one.
    """
    asked = asked or os.environ.get(ENVIRONMENT_VARIABLE, "")
    name = store.find(asked) if asked else store.default()
    problem = ""
    if asked and not name:
        known = ", ".join(store.environments()) or "none yet"
        problem = (
            f"There is no environment called '{asked}' under Test data "
            f"(there is: {known})."
        )
    kept, plain = store.for_run(name) if name else ({}, frozenset())
    file = {
        key: value for key, value in read_env_file(root / ENV_FILE).items() if value
    }
    shell = {key: value for key, value in os.environ.items() if value}
    places = dict.fromkeys(kept, f"{name}, under Test data")
    places |= dict.fromkeys(file, f"the {ENV_FILE} file")
    places |= dict.fromkeys(shell, "your shell")
    outside = file | shell
    return Source({**kept, **outside}, plain - outside.keys(), name, problem, places)


def split(
    card: Card, values: dict[str, str], source: Source
) -> tuple[dict[str, str], dict[str, str]]:
    """A card's values in two parts: what must be hidden, and what may be shown."""
    hidden = {
        name: value
        for name, value in values.items()
        if card.secrets[name] not in source.plain
    }
    shown = {name: value for name, value in values.items() if name not in hidden}
    return hidden, shown


def used_secrets(card: Card) -> list[str]:
    """The secrets of a card that a step, the description or the start URL uses."""
    used = set(placeholders(" ".join(card.texts())))
    return [name for name in card.secrets if name in used]


def resolve(card: Card, env: dict[str, str]) -> tuple[dict[str, str], list[str]]:
    """The value of every secret the card uses, and the ones that are not set.

    The second list names what is missing as ``name (VARIABLE)``. A variable
    that is set but empty counts as missing: an empty password is never meant.
    """
    values, missing = {}, []
    for name in used_secrets(card):
        variable = card.secrets[name]
        value = env.get(variable, "")
        if value:
            values[name] = value
        else:
            missing.append(f"{name} ({variable})")
    return values, missing


def missing_message(missing: list[str], environment_name: str = "") -> str:
    """What to tell the person when a card's secrets are not set."""
    panel = (
        f"add it to the {environment_name} environment under Test data"
        if environment_name
        else "add it to an environment under Test data"
    )
    return (
        "This card needs secrets that are not set on this computer: "
        f"{', '.join(missing)}. Set the environment variable in your shell, "
        f"write it into a {ENV_FILE} file next to pyproject.toml (git ignores "
        f"it), or {panel}."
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
    return {name: value for name, value in row.items() if name not in card.secrets}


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
    if name in card.secrets:
        return f"This card already has a secret called '{name}'."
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
