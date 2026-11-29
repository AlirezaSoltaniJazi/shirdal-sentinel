"""Variables kept per environment, such as Staging: names, values and secrets.

They are saved on this computer, in the project's data folder. A value marked
as a secret is encrypted before it is written. The key is kept outside the
project, in the home folder, so a copy of the project does not carry it.
"""

import csv
import io
import json
import os
import re
import secrets as random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

KEY_VARIABLE = "SENTINEL_KEY"  # the key itself, instead of the key file
ENVIRONMENT_VARIABLE = "SENTINEL_ENV"  # the environment a run uses
_PREFIX = "enc:v1:"
_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_LONGEST_NAME = 40


@dataclass(frozen=True)
class Variable:
    """One variable of an environment, as it is shown and used.

    A secret whose key is not on this computer cannot be read: its value is
    empty and ``readable`` is False.
    """

    name: str
    value: str
    secret: bool
    readable: bool = True


CSV_COLUMNS: tuple[str, ...] = ("environment", "name", "value", "secret")
# A file to start from. The names and values are examples.
SAMPLE_CSV = """\
environment,name,value,secret
Staging,SHOP_URL,https://staging.example.org,no
Staging,SHOP_USER,tester@example.org,no
Staging,SHOP_PASSWORD,change-me,yes
UAT,SHOP_URL,https://uat.example.org,no
UAT,SHOP_USER,tester@example.org,no
UAT,SHOP_PASSWORD,change-me,yes
"""
_NO = ("no", "n", "false", "0")
_YES = ("yes", "y", "true", "1")
# Names that say their value is a secret: PASSWORD, API_KEY, AUTH_TOKEN.
_SECRET_NAME = re.compile(
    r"pass|secret|token|credential|(^|_)(api_?)?key(_|$)", re.IGNORECASE
)


def looks_secret(name: str) -> bool:
    """True when a name says its value is a secret, such as SHOP_PASSWORD.

    A value is not a secret unless it is marked as one. This is what marks it
    when nobody said: the Secret switch turns itself on for such a name, and
    an imported row without a yes or no is judged by it.
    """
    return bool(_SECRET_NAME.search(name))


@dataclass
class Imported:
    """What importing a file of variables did."""

    added: int = 0
    replaced: int = 0
    environments: list[str] = field(default_factory=list)  # ones that were new
    skipped: list[str] = field(default_factory=list)  # rows left out, and why
    problem: str = ""  # why the file could not be read at all

    def summary(self) -> str:
        """One line for the person: what came in, and what was left out."""
        parts = [f"{self.added} added", f"{self.replaced} replaced"]
        if self.environments:
            parts.append(f"new environments: {', '.join(self.environments)}")
        if self.skipped:
            parts.append(
                f"{len(self.skipped)} left out ({'; '.join(self.skipped[:3])})"
            )
        return ", ".join(parts)


def _table(text: str) -> list[dict[str, str]]:
    """The rows of a CSV text, by column name in small letters."""
    lines = [line for line in text.lstrip("\ufeff").splitlines() if line.strip()]
    if not lines:
        return []
    delimiter = next((mark for mark in ("\t", ";") if mark in lines[0]), ",")
    rows = list(csv.reader(io.StringIO("\n".join(lines)), delimiter=delimiter))
    names = [name.strip().lower() for name in rows[0]]
    return [
        {name: cell.strip() for name, cell in zip(names, row, strict=False)}
        for row in rows[1:]
    ]


def keys_folder() -> Path:
    """Where keys are kept: in the home folder, outside every project."""
    return Path.home() / ".sentinel" / "keys"


class VariableStore:
    """The environments of a project and their variables, in one JSON file."""

    def __init__(self, path: Path, keys: Path | None = None) -> None:
        self._path = path
        self._keys = keys

    def _load(self) -> dict[str, Any]:
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
        except OSError, ValueError:
            data = {}
        if not isinstance(data, dict) or not isinstance(data.get("environments"), dict):
            data = {"environments": {}}
        data.setdefault("default", "")
        return data

    def _save(self, data: dict[str, Any]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        self._path.chmod(0o600)

    def _key_file(self, data: dict[str, Any]) -> Path | None:
        key_id = str(data.get("key_id") or "")
        if not re.fullmatch(r"[0-9a-f]{16}", key_id):
            return None
        return (self._keys or keys_folder()) / f"{key_id}.key"

    def _new_key(self, data: dict[str, Any]) -> Fernet:
        """Make a key, write it to its file and note the file's name in ``data``."""
        key_id = random.token_hex(8)
        path = (self._keys or keys_folder()) / f"{key_id}.key"
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        key = Fernet.generate_key()
        path.touch(mode=0o600)
        path.write_bytes(key + b"\n")
        data["key_id"] = key_id
        return Fernet(key)

    def _box(self, data: dict[str, Any], create: bool = False) -> Fernet | None:
        """What encrypts and decrypts: None when the key is not on this computer.

        With ``create``, a key is made when there is none yet; ``data`` then
        gets the name of its file and has to be saved.
        """
        given = os.environ.get(KEY_VARIABLE, "").strip()
        try:
            if given:
                return Fernet(given.encode())
            path = self._key_file(data)
            if path is not None and path.is_file():
                return Fernet(path.read_bytes().strip())
            return self._new_key(data) if create else None
        except OSError, ValueError:
            return None

    def key_place(self) -> str:
        """Where the key of this project's secrets is, in words for the person."""
        if os.environ.get(KEY_VARIABLE, "").strip():
            return f"the environment variable {KEY_VARIABLE}"
        path = self._key_file(self._load())
        return str(path) if path is not None else str(self._keys or keys_folder())

    def environments(self) -> list[str]:
        """The names of the environments, in the order they were added."""
        return list(self._load()["environments"])

    def default(self) -> str:
        """The environment a run uses when it names none; empty when there is none."""
        data = self._load()
        return data["default"] if data["default"] in data["environments"] else ""

    def find(self, name: str) -> str:
        """The environment written like ``name``, whatever its capitals; else empty."""
        wanted = name.strip().casefold()
        for known in self.environments():
            if known.casefold() == wanted:
                return known
        return ""

    def add_environment(self, name: str) -> str:
        """Add an environment; the first one becomes the default.

        Returns what is wrong with the name, and adds nothing, when it cannot
        be added.
        """
        name = " ".join(name.split())
        if not name:
            return "Give the environment a name."
        if len(name) > _LONGEST_NAME:
            return f"An environment's name can have {_LONGEST_NAME} characters."
        if self.find(name):
            return f"There is already an environment called '{self.find(name)}'."
        data = self._load()
        data["environments"][name] = {}
        if not self.default():
            data["default"] = name
        self._save(data)
        return ""

    def remove_environment(self, name: str) -> None:
        """Remove an environment with all its variables."""
        data = self._load()
        if data["environments"].pop(name, None) is None:
            return
        if data["default"] == name:
            data["default"] = next(iter(data["environments"]), "")
        self._save(data)

    def use(self, name: str) -> str:
        """Make an environment the one runs read, adding it when it is new.

        Returns what is wrong with the name when it cannot be added.
        """
        problem = "" if self.find(name) else self.add_environment(name)
        if not problem:
            self.set_default(self.find(name))
        return problem

    def set_default(self, name: str) -> None:
        """Make an environment the one a run uses when it names none."""
        data = self._load()
        if name in data["environments"]:
            data["default"] = name
            self._save(data)

    def variables(self, environment: str) -> list[Variable]:
        """The variables of an environment, secrets decrypted where possible."""
        data = self._load()
        box = self._box(data)
        found = []
        for name, kept in data["environments"].get(environment, {}).items():
            value, secret = str(kept.get("value", "")), bool(kept.get("secret"))
            if not secret:
                found.append(Variable(name, value, False))
                continue
            plain = _decrypt(box, value)
            found.append(Variable(name, plain or "", True, plain is not None))
        return found

    def set(self, environment: str, name: str, value: str, secret: bool) -> str:
        """Save a variable, replacing one of the same name.

        Returns what is wrong, and saves nothing, when it cannot be saved.
        """
        name = name.strip()
        data = self._load()
        if environment not in data["environments"]:
            return "Choose an environment first."
        if not _NAME.match(name):
            return "A name can only have letters, digits and _, and no digit first."
        if not value:
            return "Give the variable a value."
        if secret:
            box = self._box(data, create=True)
            if box is None:
                return (
                    "The key for secrets could not be read or made "
                    f"({self.key_place()}), so the secret was not saved."
                )
            value = _PREFIX + box.encrypt(value.encode()).decode()
        data["environments"][environment][name] = {"value": value, "secret": secret}
        self._save(data)
        return ""

    def remove(self, environment: str, name: str) -> None:
        """Remove one variable of an environment."""
        data = self._load()
        if data["environments"].get(environment, {}).pop(name, None) is not None:
            self._save(data)

    def to_csv(self, with_secrets: bool = False) -> str:
        """Every environment and variable as CSV text.

        The value of a secret is left empty unless ``with_secrets``: the text
        then holds every secret in plain letters. An environment without
        variables gets a row of its own, so it is not lost.
        """
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(CSV_COLUMNS)
        for environment in self.environments():
            found = self.variables(environment)
            if not found:
                writer.writerow([environment, "", "", ""])
            for item in found:
                value = item.value if with_secrets or not item.secret else ""
                writer.writerow(
                    [environment, item.name, value, "yes" if item.secret else "no"]
                )
        return buffer.getvalue()

    def from_csv(self, text: str) -> Imported:
        """Take the environments and variables of a CSV text in.

        The columns are ``environment``, ``name``, ``value`` and ``secret``. A
        row without a name only adds its environment. A variable of the same
        name is replaced. ``secret`` is yes or no; left empty, a value is a
        secret only when its name says so (see ``looks_secret``). A row that
        cannot be used is left out and named; the other rows still come in.
        """
        done = Imported()
        rows = _table(text)
        if not rows or not {"environment", "name", "value"} <= rows[0].keys():
            done.problem = (
                "The file needs the columns environment, name and value on its "
                "first line, and at least one row."
            )
            return done
        for number, row in enumerate(rows, start=2):
            wanted, name = row.get("environment", ""), row.get("name", "")
            environment = self.find(wanted)
            if not environment:
                problem = self.add_environment(wanted)
                if problem:
                    done.skipped.append(f"row {number}: {problem}")
                    continue
                environment = self.find(wanted)
                done.environments.append(environment)
            if not name:
                continue
            had = any(item.name == name for item in self.variables(environment))
            said = row.get("secret", "").lower()
            secret = said in _YES or (said not in _NO and looks_secret(name))
            problem = self.set(environment, name, row.get("value", ""), secret)
            if problem:
                done.skipped.append(f"row {number} ({name}): {problem}")
            elif had:
                done.replaced += 1
            else:
                done.added += 1
        return done

    def for_run(self, environment: str) -> tuple[dict[str, str], frozenset[str]]:
        """The values a run reads from an environment, and which are no secrets.

        A secret that cannot be read on this computer is left out, as if it
        had never been set.
        """
        found = [item for item in self.variables(environment) if item.readable]
        values = {item.name: item.value for item in found}
        return values, frozenset(item.name for item in found if not item.secret)


def _decrypt(box: Fernet | None, kept: str) -> str | None:
    """A secret's value; None when it cannot be read with the key at hand."""
    if box is None or not kept.startswith(_PREFIX):
        return None
    try:
        return box.decrypt(kept[len(_PREFIX) :].encode()).decode()
    except InvalidToken, ValueError:
        return None
