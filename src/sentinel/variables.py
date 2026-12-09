"""Variables kept per environment, such as Staging: names, values and secrets.

A variable is personal unless it is made permanent. Personal ones are saved on
this computer, in the project's data folder, which git ignores; a value marked
as a secret is encrypted before it is written, and the key is kept outside the
project, in the home folder. Permanent ones are saved next to the permanent
cards, in a file that is committed, so everyone with the project has them. A
secret is never permanent.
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

import yaml
from cryptography.fernet import Fernet, InvalidToken

from sentinel.i18n import later
from sentinel.config import Settings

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
    permanent: bool = False  # saved in the committed file, for everyone
    overrides: bool = False  # a personal value that hides a permanent one


CSV_COLUMNS: tuple[str, ...] = ("environment", "name", "value", "secret", "permanent")
# A file to start from. The names and values are examples.
SAMPLE_CSV = """\
environment,name,value,secret,permanent
Staging,SHOP_URL,https://staging.example.org,no,yes
Staging,SHOP_USER,tester@example.org,no,no
Staging,SHOP_PASSWORD,change-me,yes,no
UAT,SHOP_URL,https://uat.example.org,no,yes
UAT,SHOP_USER,tester@example.org,no,no
UAT,SHOP_PASSWORD,change-me,yes,no
"""
_PERMANENT_HEADER = (
    "# Permanent variables, per environment. This file is committed, so everyone\n"
    "# with the project has these values. Never put a password or a key here.\n"
)
NO_SECRET_HERE = later(
    "A secret cannot be permanent: a permanent variable is written to a file "
    "that is committed. Hand a secret over through an export, or set it in CI."
)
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


def open_store(settings: Settings) -> "VariableStore":
    """The variables of a project: the personal ones and the permanent ones."""
    return VariableStore(
        settings.variables_path, permanent=settings.permanent_variables_path
    )


class VariableStore:
    """The environments of a project and their variables.

    Personal variables are in one JSON file, permanent ones in a YAML file
    that is committed. Without ``permanent`` there are only personal ones.
    """

    def __init__(
        self, path: Path, keys: Path | None = None, permanent: Path | None = None
    ) -> None:
        self._path = path
        self._keys = keys
        self._permanent = permanent

    def _shared(self) -> dict[str, dict[str, str]]:
        """The permanent variables: environment, then name and value."""
        if self._permanent is None:
            return {}
        try:
            raw = yaml.safe_load(self._permanent.read_text(encoding="utf-8"))
        except OSError, yaml.YAMLError:
            return {}
        if not isinstance(raw, dict):
            return {}
        return {
            str(environment): {str(name): str(value) for name, value in found.items()}
            for environment, found in raw.items()
            if isinstance(found, dict)
        }

    def _save_shared(self, data: dict[str, dict[str, str]]) -> None:
        if self._permanent is None:
            return
        kept = {environment: found for environment, found in data.items() if found}
        if not kept:
            self._permanent.unlink(missing_ok=True)
            return
        self._permanent.parent.mkdir(parents=True, exist_ok=True)
        text = yaml.safe_dump(kept, sort_keys=False, allow_unicode=True, width=1000)
        self._permanent.write_text(_PERMANENT_HEADER + text, encoding="utf-8")

    def permanent_place(self) -> str:
        """The file the permanent variables are in; empty when there is none."""
        return str(self._permanent) if self._permanent else ""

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
        # Only this person may read the key. The modes say so on macOS and
        # Linux. Windows takes no modes: there the key is kept from others
        # by where it lies, in the person's own folder, which Windows opens
        # to nobody else.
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
        """The names of the environments: the ones added here, in that order,
        then the ones that only have permanent variables."""
        known = list(self._load()["environments"])
        taken = {name.casefold() for name in known}
        return known + [name for name in self._shared() if name.casefold() not in taken]

    def stamp(self) -> tuple[tuple[int, int], ...]:
        """What the files of the variables look like now, without reading
        them: it differs when one of them was written, made or removed."""
        seen = []
        for path in (self._path, self._permanent):
            try:
                facts = path.stat() if path is not None else None
            except OSError:
                facts = None
            seen.append((facts.st_mtime_ns, facts.st_size) if facts else (0, 0))
        return tuple(seen)

    def default(self) -> str:
        """The environment a run uses when it names none; empty when there is none."""
        chosen = self._load()["default"]
        return chosen if chosen in self.environments() else ""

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
        """Remove an environment with all its variables, the permanent ones too."""
        shared = self._shared()
        if shared.pop(name, None) is not None:
            self._save_shared(shared)
        data = self._load()
        data["environments"].pop(name, None)
        if data["default"] == name:
            data["default"] = ""
        self._save(data)
        if not self.default() and self.environments():
            self.set_default(self.environments()[0])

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
        if name in self.environments():
            data["default"] = name
            self._save(data)

    def variables(self, environment: str) -> list[Variable]:
        """The variables of an environment, secrets decrypted where possible.

        The permanent ones come first. A personal variable of the same name
        takes the place of a permanent one: on this computer it is what counts.
        """
        data = self._load()
        box = self._box(data)
        found = {
            name: Variable(name, value, False, permanent=True)
            for name, value in self._shared().get(environment, {}).items()
        }
        for name, kept in data["environments"].get(environment, {}).items():
            value, secret = str(kept.get("value", "")), bool(kept.get("secret"))
            plain = _decrypt(box, value) if secret else value
            found[name] = Variable(
                name, plain or "", secret, plain is not None, overrides=name in found
            )
        return list(found.values())

    def _set_permanent(self, environment: str, name: str, value: str) -> None:
        shared = self._shared()
        shared.setdefault(environment, {})[name] = value
        self._save_shared(shared)

    def set(
        self,
        environment: str,
        name: str,
        value: str,
        secret: bool,
        permanent: bool = False,
    ) -> str:
        """Save a variable, replacing one of the same name in the same place.

        A permanent variable goes into the file that is committed, a personal
        one stays on this computer. Returns what is wrong, and saves nothing,
        when it cannot be saved.
        """
        name = name.strip()
        data = self._load()
        if environment not in self.environments():
            return "Choose an environment first."
        if not _NAME.match(name):
            return "A name can only have letters, digits and _, and no digit first."
        if not value:
            return "Give the variable a value."
        if permanent and secret:
            return NO_SECRET_HERE
        if permanent and self._permanent is None:
            return "This project has no file for permanent variables."
        if permanent:
            self._set_permanent(environment, name, value)
            return ""
        if secret:
            box = self._box(data, create=True)
            if box is None:
                return (
                    "The key for secrets could not be read or made "
                    f"({self.key_place()}), so the secret was not saved."
                )
            value = _PREFIX + box.encrypt(value.encode()).decode()
        data["environments"].setdefault(environment, {})[name] = {
            "value": value,
            "secret": secret,
        }
        self._save(data)
        return ""

    def remove(self, environment: str, name: str) -> None:
        """Remove one variable of an environment.

        A personal one goes first: if it hid a permanent variable of the same
        name, that one shows again. Otherwise the permanent one is removed.
        """
        data = self._load()
        if data["environments"].get(environment, {}).pop(name, None) is not None:
            self._save(data)
            return
        shared = self._shared()
        if shared.get(environment, {}).pop(name, None) is not None:
            self._save_shared(shared)

    def make_permanent(self, environment: str, name: str, permanent: bool) -> str:
        """Move a variable to the committed file, or back to this computer.

        Returns what is wrong, and moves nothing, when it cannot be moved.
        """
        found = {item.name: item for item in self.variables(environment)}.get(name)
        if found is None or found.permanent == permanent:
            return ""
        if permanent and found.secret:
            return NO_SECRET_HERE
        self.remove(environment, name)
        return self.set(environment, name, found.value, False, permanent)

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
                writer.writerow([environment, "", "", "", ""])
            for item in found:
                value = item.value if with_secrets or not item.secret else ""
                marks = [
                    "yes" if mark else "no" for mark in (item.secret, item.permanent)
                ]
                writer.writerow([environment, item.name, value, *marks])
        return buffer.getvalue()

    def from_csv(self, text: str) -> Imported:
        """Take the environments and variables of a CSV text in.

        The columns are ``environment``, ``name``, ``value``, ``secret`` and
        ``permanent``; the last two can be left out. A row without a name only
        adds its environment. A variable of the same name is replaced.
        ``secret`` is yes or no; left empty, a value is a secret only when its
        name says so (see ``looks_secret``). ``permanent`` is no unless it
        says yes. A row that cannot be used is left out and named; the other
        rows still come in.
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
            permanent = row.get("permanent", "").lower() in _YES
            problem = self.set(
                environment, name, row.get("value", ""), secret, permanent
            )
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
