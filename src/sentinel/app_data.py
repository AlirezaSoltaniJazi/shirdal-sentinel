"""What an app keeps on its device: databases, preferences and other files.

An app has a folder of its own on the device. This lists what is in it,
copies a file to this computer, and reads the copy: a database with SQL, the
preferences as names and values, anything else as text. Only the copy is
read, so nothing on the device is changed from here.

How the folder is reached depends on the device:

* an Android app that was built for debugging is read as the app itself
  (``run-as``), on any device;
* any Android app is read as root where the device gives root, which an
  emulator without the Play Store does;
* an app on an iOS simulator keeps its folder on this computer.
"""

import csv
import io
import json
import os
import plistlib
import re
import shlex
import shutil
import sqlite3
import subprocess
import time
from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Any
from xml.etree import ElementTree

from sentinel.i18n import later
from sentinel.devices import PHONE, Device, Run, Tools, run_program, size_text
from sentinel.platforms import Platform

DATABASE, PREFERENCES, TEXT, BINARY = "database", "preferences", "text", "binary"
RUN_AS, ROOT, FOLDER = "run-as", "root", "folder"
MOST_FILES = 3000  # how many files of an app are listed
ROW_LIMIT = 500  # how many rows of an answer are fetched
TEXT_LIMIT = 64000  # how many characters of a text file are shown
QUERY_SECONDS = 8.0  # how long one query may take
COPY_LIMIT = 500_000_000  # the largest file that is copied, in bytes
# The files a database keeps beside itself. They are copied with it, and not
# listed as files of their own.
COMPANIONS = ("-wal", "-shm", "-journal")
_DATABASE_ENDS = (".db", ".db3", ".sqlite", ".sqlite3", ".localstorage")
_SQLITE = b"SQLite format 3\x00"
# Tables that Android, Room and Core Data keep for themselves in a database.
_HOUSEKEEPING = frozenset(
    {
        "android_metadata",
        "room_master_table",
        "z_metadata",
        "z_modelcache",
        "z_primarykey",
    }
)
NO_IPHONE = (
    "The data of an app on a real iPhone cannot be read from here yet. On a "
    "simulator it can."
)
ONLY_READING = (
    "Only reading: this is a copy of the database, and what the app keeps on "
    "the device is not changed from here."
)

# What the id of an app is made of, on Android and on iOS.
_APP_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")

# Copies what a program writes into a file; gives its exit code and its errors.
Copy = Callable[[list[str], Path, float], tuple[int, str]]


def copy_output(command: list[str], target: Path, timeout_s: float) -> tuple[int, str]:
    """Run a program with a fixed list of arguments, its output into a file."""
    try:
        with target.open("wb") as written:
            done = subprocess.run(
                command,
                stdout=written,
                stderr=subprocess.PIPE,
                timeout=timeout_s,
                check=False,
            )
    except (OSError, subprocess.SubprocessError) as error:
        return 1, str(error)
    return done.returncode, done.stderr.decode("utf-8", "replace")


@dataclass(frozen=True)
class Entry:
    """One file of an app."""

    path: str  # inside the app's folder: ``databases/shop.db``
    size: int = 0
    modified: float = 0.0  # seconds since 1970

    @property
    def name(self) -> str:
        """The file's name without its folders."""
        return PurePosixPath(self.path).name

    @property
    def folder(self) -> str:
        """The folders the file lies in, inside the app's folder."""
        parent = str(PurePosixPath(self.path).parent)
        return "" if parent == "." else parent

    @property
    def kind(self) -> str:
        """What the file is, as far as its name tells; reading it tells for sure."""
        name, parts = self.name.lower(), PurePosixPath(self.path.lower()).parts
        if name.endswith(_DATABASE_ENDS) or (parts[:1] == ("databases",)):
            return DATABASE
        if parts[:1] == ("shared_prefs",) and name.endswith(".xml"):
            return PREFERENCES
        if "preferences" in parts and name.endswith(".plist"):
            return PREFERENCES
        return TEXT

    @property
    def when(self) -> str:
        """When it was last written, by this computer's clock."""
        if not self.modified:
            return ""
        return datetime.fromtimestamp(self.modified).strftime("%Y-%m-%d %H:%M:%S")


@dataclass
class Listing:
    """The files of an app, or why they cannot be listed."""

    entries: list[Entry] = field(default_factory=list)
    problem: str = ""
    # Every path there is, with the files a database keeps beside itself.
    paths: frozenset[str] = frozenset()
    cut: bool = False  # there are more files than are listed


@dataclass(frozen=True)
class Reach:
    """How the folder of one app on one device is reached."""

    device: Device
    app: str
    mode: str  # RUN_AS, ROOT or FOLDER
    folder: Path | None = None  # FOLDER: where the app's folder lies here

    @property
    def how(self) -> str:
        """How it is read, in words for a person."""
        return {
            RUN_AS: later("Read as the app itself: it was built for debugging."),
            ROOT: later("Read as root, which this device gives."),
            FOLDER: later("Read from the simulator's folder on this computer."),
        }[self.mode]


def _adb(tools: Tools, run: Run, device: Device, *command: str) -> tuple[int, str]:
    code, said = run([tools.adb or "adb", "-s", device.serial, *command], 40.0)
    return code, said.strip()


def _android_reach(
    device: Device, tools: Tools, app: str, run: Run
) -> tuple[Reach | None, str]:
    if tools.adb is None:
        return None, "adb was not found"
    code, said = _adb(tools, run, device, "shell", "run-as", app, "true")
    if not code:
        return Reach(device, app, RUN_AS), ""
    if "unknown package" in said or "not an application" in said:
        return None, f"{app} is not installed on {device.name}"
    folder = shlex.quote(f"/data/data/{app}")
    code, _ = _adb(tools, run, device, "shell", "su", "0", "ls", "-d", folder)
    if not code:
        return Reach(device, app, ROOT), ""
    return None, (
        f"{app} was not built for debugging, and {device.name} gives no root. "
        "The data of an app can be read when the app is a debug build, or on "
        "an emulator without the Play Store."
    )


def reach(
    device: Device, tools: Tools, app: str, run: Run = run_program
) -> tuple[Reach | None, str]:
    """Find how an app's folder is reached; or why it is not."""
    app = app.strip()
    if not app:
        return None, "Choose an app"
    if not _APP_ID.fullmatch(app):
        # It goes into a line that the shell of the device reads: nothing
        # but the letters an id is made of may stand in it.
        return None, f"'{app}' is not the id of an app, such as com.example.shop"
    if not device.running:
        return None, f"{device.name} is not running"
    if device.platform is Platform.ANDROID:
        return _android_reach(device, tools, app, run)
    if device.kind == PHONE:
        return None, NO_IPHONE
    command = [tools.xcrun or "xcrun", "simctl", "get_app_container", device.id]
    code, said = run([*command, app, "data"], 20.0)
    folder = Path(said.strip().splitlines()[-1]) if said.strip() else None
    if code or folder is None or not folder.is_dir():
        return None, f"{app} is not installed on {device.name}"
    return Reach(device, app, FOLDER, folder), ""


def installed(device: Device, tools: Tools, run: Run = run_program) -> list[str]:
    """The apps a person installed on a device, by the ids their folders go by."""
    if device.platform is Platform.ANDROID and tools.adb:
        code, said = _adb(tools, run, device, "shell", "pm", "list", "packages", "-3")
        names = [line.partition(":")[2].strip() for line in said.splitlines()]
        return sorted(name for name in names if name) if not code else []
    if device.platform is Platform.IOS and device.kind != PHONE and tools.xcrun:
        code, said = run([tools.xcrun, "simctl", "listapps", device.id], 20.0)
        ids = re.findall(r'CFBundleIdentifier = "?([^";\n]+)"?;', said)
        kinds = re.findall(r"ApplicationType = (\w+);", said)
        own = [name for name, kind in zip(ids, kinds) if kind == "User"]
        return sorted(set(own)) if not code else []
    return []


def _inside(way: Reach, script: str) -> list[str]:
    """What is put after ``adb shell`` to run a script inside an app's folder."""
    if way.mode == RUN_AS:
        return ["run-as", way.app, "sh", "-c", shlex.quote(script)]
    whole = f"cd {shlex.quote('/data/data/' + way.app)} && {script}"
    return ["su", "0", "sh", "-c", shlex.quote(whole)]


def _listed(found: list[Entry], cut: bool = False) -> Listing:
    paths = frozenset(entry.path for entry in found)
    shown = [e for e in found if not e.path.endswith(COMPANIONS)]
    shown.sort(key=lambda entry: (entry.kind != DATABASE, entry.path.lower()))
    return Listing(shown, paths=paths, cut=cut)


def _android_listing(way: Reach, tools: Tools, run: Run) -> Listing:
    script = "find . -type f -exec stat -c '%s %Y %n' {} +"
    code, said = _adb(tools, run, way.device, "shell", *_inside(way, script))
    found: list[Entry] = []
    for line in said.splitlines():
        size, _, rest = line.strip().partition(" ")
        stamp, _, path = rest.partition(" ")
        if size.isdigit() and stamp.isdigit() and path.startswith("./"):
            found.append(Entry(path[2:], int(size), float(stamp)))
    if code and not found:
        return Listing(problem=f"The files could not be listed: {said or '?'}")
    return _listed(found[:MOST_FILES], len(found) > MOST_FILES)


def _folder_listing(folder: Path) -> Listing:
    found: list[Entry] = []
    for path in sorted(folder.rglob("*")):
        try:
            if path.is_symlink() or not path.is_file():
                continue
            about = path.stat()
        except OSError:
            continue
        inside = path.relative_to(folder).as_posix()
        found.append(Entry(inside, about.st_size, about.st_mtime))
        if len(found) > MOST_FILES:
            break
    return _listed(found[:MOST_FILES], len(found) > MOST_FILES)


def listing(way: Reach, tools: Tools, run: Run = run_program) -> Listing:
    """The files an app keeps, databases first."""
    if way.mode == FOLDER:
        return _folder_listing(way.folder) if way.folder else Listing()
    return _android_listing(way, tools, run)


# What Windows takes in no file name, and the names it keeps for itself.
_NOT_ON_WINDOWS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_KEPT_BY_WINDOWS = {"CON", "PRN", "AUX", "NUL"} | {
    f"{port}{number}" for port in ("COM", "LPT") for number in range(1, 10)
}


def _on_windows(name: str) -> str:
    """One name of a path as Windows can keep it."""
    name = _NOT_ON_WINDOWS.sub("_", name).rstrip(" .") or "_"
    return f"_{name}" if name.split(".")[0].upper() in _KEPT_BY_WINDOWS else name


def local_path(path: str, windows: bool | None = None) -> Path:
    """Where a file of an app lies in its copy on this computer.

    The same folders and names as on the device. A device takes letters in a
    name that Windows does not, a colon or a question mark, and to Windows a
    backslash in a name is a step into a folder: there each name is written
    without them, so every copy stays inside the folder of the copies.
    """
    parts = PurePosixPath(path).parts
    if not (os.name == "nt" if windows is None else windows):
        return Path(*parts)
    return Path(*(_on_windows(part) for part in parts))


def _safe(path: str) -> bool:
    """True for a path that stays inside the app's folder."""
    parts = PurePosixPath(path).parts
    return bool(parts) and not path.startswith("/") and ".." not in parts


def _fetch_one(
    way: Reach, tools: Tools, path: str, target: Path, copy: Copy
) -> tuple[bool, str]:
    target.parent.mkdir(parents=True, exist_ok=True)
    if way.mode == FOLDER:
        try:
            shutil.copyfile((way.folder or Path()) / path, target)
        except OSError as error:
            return False, str(error)
        return True, ""
    script = f"cat {shlex.quote('./' + path)}"
    # ``adb exec-out`` hands every argument on as it is, signs and all, so the
    # whole of what the device is to run goes in one argument.
    whole = " ".join(_inside(way, script))
    command = [tools.adb or "adb", "-s", way.device.serial, "exec-out", whole]
    code, said = copy(command, target, 120.0)
    return not code, said.strip()


def _refusal(target: Path, expected: int) -> str:
    """What the device said in place of the file, when it gave no file.

    A copy over ``adb exec-out`` brings no exit code: a device that cannot
    read the file writes why, where the file's content would be.
    """
    try:
        if target.stat().st_size == expected or target.stat().st_size > 400:
            return ""
        said = target.read_bytes().decode("utf-8", "replace").strip()
    except OSError as error:
        return str(error)
    signs = ("sh: ", "cat: ", "run-as: ", "su: ", "/system/bin/sh: ")
    return said if said.startswith(signs) else ""


def fetch(
    way: Reach,
    tools: Tools,
    entry: Entry,
    into: Path,
    known: Listing | None = None,
    copy: Copy = copy_output,
) -> tuple[Path | None, str]:
    """Copy a file of an app to this computer; the copy, or why there is none.

    What a database keeps beside itself comes along, so the copy holds what
    the app has written and not yet put into the file itself.
    """
    if not _safe(entry.path):
        return None, "That is not a file of the app"
    if entry.size > COPY_LIMIT:
        return None, f"{entry.name} is {size_text(entry.size)}: too large to copy"
    target = into / local_path(entry.path)
    done, said = _fetch_one(way, tools, entry.path, target, copy)
    if done and way.mode != FOLDER:
        said = _refusal(target, entry.size)
        done = not said
    if not done:
        target.unlink(missing_ok=True)
        return None, f"{entry.name} could not be copied: {said or '?'}"
    paths = known.paths if known else frozenset()
    for ending in COMPANIONS:
        beside = target.with_name(target.name + ending)
        beside.unlink(missing_ok=True)  # one from an earlier copy is stale
        if entry.path + ending in paths:
            _fetch_one(way, tools, entry.path + ending, beside, copy)
    return target, ""


def kind_of(path: Path) -> str:
    """What a copied file is, by what is in it."""
    try:
        with path.open("rb") as file:
            start = file.read(4096)
    except OSError:
        return BINARY
    if start.startswith(_SQLITE):
        return DATABASE
    if start.startswith(b"bplist00") or b"<plist" in start:
        return PREFERENCES
    if b"<map" in start and start.lstrip().startswith(b"<?xml"):
        return PREFERENCES
    try:
        start.decode("utf-8")
    except UnicodeDecodeError as error:
        # A sign cut in two at the end of what was read is no sign of trouble.
        if error.start < len(start) - 4:
            return BINARY
    return BINARY if b"\x00" in start else TEXT


def preview(path: Path, limit: int = TEXT_LIMIT) -> tuple[str, bool]:
    """The beginning of a text file, and whether there is more of it."""
    try:
        with path.open(encoding="utf-8", errors="replace") as file:
            text = file.read(limit + 1)
    except OSError as error:
        return f"It could not be read: {error}", False
    return text[:limit], len(text) > limit


# Databases ------------------------------------------------------------------


@dataclass(frozen=True)
class Table:
    """One table or view of a database."""

    name: str
    kind: str = "table"
    rows: int = -1  # -1: not counted
    columns: tuple[str, ...] = ()

    def select(self) -> str:
        """A query that shows what is in it."""
        return f"SELECT * FROM {quoted(self.name)} LIMIT 100"


@dataclass
class Result:
    """What a query gave."""

    columns: list[str] = field(default_factory=list)
    rows: list[list[Any]] = field(default_factory=list)
    more: bool = False  # there are more rows than were fetched
    ms: int = 0
    problem: str = ""


def quoted(name: str) -> str:
    """A name as SQL wants it written, whatever signs are in it."""
    return '"' + name.replace('"', '""') + '"'


def _open(path: Path) -> sqlite3.Connection:
    book = sqlite3.connect(path, timeout=3)
    # Whatever is asked, the copy stays as it was fetched.
    book.execute("PRAGMA query_only = ON")
    # The file was written by an app, not by this computer: what its views
    # and triggers say is not trusted to run, and its own bookkeeping is not
    # to be written over.
    book.execute("PRAGMA trusted_schema = OFF")
    book.setconfig(sqlite3.SQLITE_DBCONFIG_DEFENSIVE, True)
    return book


def tables(path: Path) -> tuple[list[Table], str]:
    """The tables and views of a database, each with its columns and its rows."""
    found: list[Table] = []
    try:
        with closing(_open(path)) as book:
            listed = book.execute(
                "SELECT name, type FROM sqlite_master WHERE type IN ('table', "
                "'view') AND name NOT LIKE 'sqlite_%' ORDER BY type, name"
            ).fetchall()
            for name, kind in listed:
                name = str(name)
                columns = book.execute(f"PRAGMA table_info({quoted(name)})").fetchall()
                count = book.execute(f"SELECT count(*) FROM {quoted(name)}").fetchone()
                names = tuple(str(column[1]) for column in columns)
                found.append(Table(name, str(kind), int(count[0]), names))
    except sqlite3.Error as error:
        return found, f"The database could not be read: {error}"
    # What the app keeps comes first; what its tools keep for themselves, last.
    found.sort(key=lambda table: (table.name.lower() in _HOUSEKEEPING, table.kind))
    return found, ""


def query(path: Path, sql: str, limit: int = ROW_LIMIT) -> Result:
    """Run one SQL statement on a copied database and fetch its first rows."""
    sql = sql.strip().rstrip(";").strip()
    if not sql:
        return Result(problem="Write a query first")
    started = time.monotonic()
    deadline = started + QUERY_SECONDS
    try:
        with closing(_open(path)) as book:
            # Asked every so many steps: a query that takes too long is ended.
            book.set_progress_handler(lambda: int(time.monotonic() > deadline), 20000)
            asked = book.execute(sql)
            names = [str(column[0]) for column in asked.description or []]
            rows = [list(row) for row in asked.fetchmany(limit + 1)]
    except (sqlite3.Error, sqlite3.Warning) as error:
        said = str(error)
        if "one statement at a time" in said:
            said = "One statement at a time"
        elif "readonly" in said:
            said = ONLY_READING
        elif "interrupted" in said:
            said = f"The query took longer than {QUERY_SECONDS:g} s and was ended"
        return Result(problem=said)
    took = round((time.monotonic() - started) * 1000)
    return Result(names, rows[:limit], len(rows) > limit, took)


def cell_text(value: Any) -> str:
    """One value of a row as it is shown."""
    if value is None:
        return "NULL"
    if isinstance(value, (bytes, bytearray, memoryview)):
        return f"<{len(bytes(value))} bytes>"
    return str(value)


def to_csv(result: Result) -> str:
    """The rows of an answer as CSV, with the names of the columns first."""
    written = io.StringIO()
    sheet = csv.writer(written)
    sheet.writerow(result.columns)
    for row in result.rows:
        sheet.writerow([cell_text(value) for value in row])
    return written.getvalue()


def as_lines(result: Result) -> str:
    """The rows of an answer as lines of text, for a terminal."""
    rows = [
        result.columns,
        *([cell_text(value) for value in row] for row in result.rows),
    ]
    widths = [min(40, max(len(row[n]) for row in rows)) for n in range(len(rows[0]))]
    lines = [
        "  ".join(value[:40].ljust(width) for value, width in zip(row, widths)).rstrip()
        for row in rows
    ]
    lines.insert(1, "  ".join("-" * width for width in widths))
    return "\n".join(lines)


# Preferences ----------------------------------------------------------------


@dataclass(frozen=True)
class Setting:
    """One thing an app remembers: its name, what it is, and its value."""

    name: str
    kind: str
    value: str


def _plain(value: Any) -> Any:
    """A value of a property list as something JSON can write."""
    if isinstance(value, (bytes, bytearray)):
        return f"<{len(value)} bytes>"
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(name): _plain(inner) for name, inner in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(inner) for inner in value]
    return value


_PLIST_KINDS = {bool: "boolean", int: "integer", float: "number", str: "string"}


def _from_plist(raw: bytes) -> list[Setting]:
    loaded = plistlib.loads(raw)
    pairs = loaded.items() if isinstance(loaded, dict) else [("", loaded)]
    found = []
    for name, value in pairs:
        kind = _PLIST_KINDS.get(type(value)) or {
            dict: "dictionary",
            list: "list",
            bytes: "data",
            datetime: "date",
        }.get(type(value), type(value).__name__)
        plain = _plain(value)
        text = (
            plain if isinstance(plain, str) else json.dumps(plain, ensure_ascii=False)
        )
        found.append(Setting(str(name), kind, text))
    return found


def _from_android(raw: bytes) -> list[Setting]:
    found = []
    for item in ElementTree.fromstring(raw):
        name = item.get("name", "")
        if item.tag == "string":
            value = item.text or ""
        elif item.tag == "set":
            value = json.dumps([inner.text or "" for inner in item], ensure_ascii=False)
        else:
            value = item.get("value", "")
        found.append(Setting(name, item.tag, value))
    return found


def preferences(path: Path) -> tuple[list[Setting], str]:
    """What a preferences file holds: of Android (XML) or of iOS (a property list)."""
    try:
        raw = path.read_bytes()
        if raw.startswith(b"bplist00") or b"<plist" in raw[:4096]:
            found = _from_plist(raw)
        else:
            found = _from_android(raw)
    except OSError, ValueError, ElementTree.ParseError, plistlib.InvalidFileException:
        return [], "This file could not be read as preferences"
    return sorted(found, key=lambda setting: setting.name.lower()), ""
