"""App data: finding an app's files, copying them, and reading the copies."""

import plistlib
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

from sentinel import app_data, devices
from sentinel.app_data import (
    BINARY,
    DATABASE,
    FOLDER,
    NO_IPHONE,
    ONLY_READING,
    PREFERENCES,
    ROOT,
    RUN_AS,
    TEXT,
    Entry,
    Listing,
    Reach,
    Result,
    fetch,
    installed,
    kind_of,
    listing,
    preferences,
    preview,
    query,
    reach,
    tables,
)
from sentinel.cli import main
from sentinel.devices import EMULATOR, PHONE, RUNNING, SIMULATOR, Device, Tools
from sentinel.platforms import Platform
from sentinel.ui.pages import app_data as app_data_page
from sentinel.ui.pages.app_data import answer_note, as_rows, grouped, matching

ADB, XCRUN = "/sdk/platform-tools/adb", "/usr/bin/xcrun"
TOOLS = Tools(adb=ADB, emulator=None, xcrun=XCRUN)
PIXEL = Device(
    Platform.ANDROID,
    EMULATOR,
    "Pixel_9",
    "Pixel 9",
    "Android 16",
    RUNNING,
    "emulator-5554",
)
IPHONE_17 = Device(
    Platform.IOS, SIMULATOR, "SIM-1", "iPhone 17", "iOS 26.5", RUNNING, "SIM-1"
)
REAL_IPHONE = Device(Platform.IOS, PHONE, "00008130-A", "Ada's iPhone", state=RUNNING)
SHOP = "dev.sentinel.recordshop"
FOUND = """24576 1796268956 ./databases/shop.db
0 1796268956 ./databases/shop.db-journal
32768 1796268957 ./databases/shop.db-wal
244 1796268960 ./shared_prefs/shop.xml
12 1796268961 ./files/notes of the day.txt
9000 1796268962 ./app_shop/History
"""


class FakeAdb:
    """Stands in for ``adb`` and ``xcrun``: an app that can be debugged, one
    that cannot, and a device that gives root or does not."""

    def __init__(self, debuggable: bool = True, root: bool = False) -> None:
        self.debuggable = debuggable
        self.root = root
        self.found = FOUND
        self.container = ""
        self.asked: list[list[str]] = []

    def __call__(self, command: list[str], timeout_s: float = 20) -> tuple[int, str]:
        del timeout_s
        self.asked.append(command)
        if command[0] == XCRUN:
            if "get_app_container" in command:
                return (0, self.container + "\n") if self.container else (2, "No such")
            return 0, ""
        rest = command[4:]
        if rest[0] == "run-as":
            if rest[1] == "no.such.app":
                return 1, "run-as: unknown package: no.such.app"
            if not self.debuggable:
                return 1, f"run-as: package not debuggable: {rest[1]}"
            return (0, self.found) if "sh" in rest else (0, "")
        if rest[0] == "su":
            if not self.root:
                return 127, "/system/bin/sh: su: inaccessible or not found"
            return (0, self.found) if "sh" in rest else (0, "")
        if rest[:3] == ["pm", "list", "packages"]:
            return 0, f"package:{SHOP}\npackage:com.example.notes\n"
        return 0, ""


def _shop(path: Path) -> Path:
    """A database as the demo app keeps it, with one record in the basket."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as book:
        book.executescript("""
            CREATE TABLE android_metadata (locale TEXT);
            INSERT INTO android_metadata VALUES ('en_US');
            CREATE TABLE records (id INTEGER PRIMARY KEY, title TEXT, genre TEXT,
                                  in_stock INTEGER, cover BLOB);
            INSERT INTO records VALUES (1, 'Box of Rain', 'Folk', 1, NULL);
            INSERT INTO records VALUES (2, 'Kind of Blue', 'Jazz', 0, x'89504e47');
            INSERT INTO records VALUES (3, 'Blue Train', 'Jazz', 1, NULL);
            CREATE TABLE basket (id INTEGER PRIMARY KEY AUTOINCREMENT,
                                 record_id INTEGER, added_at TEXT);
            INSERT INTO basket (record_id, added_at) VALUES (3, '2026-12-03 10:13:17');
            CREATE VIEW in_stock AS SELECT title FROM records WHERE in_stock = 1;
            """)
    return path


class TestWhatAFileIs:
    def test_by_its_name(self) -> None:
        assert Entry("databases/shop.db").kind == DATABASE
        assert Entry("databases/shop").kind == DATABASE
        assert Entry("Library/Application Support/shop.sqlite").kind == DATABASE
        assert Entry("shared_prefs/shop.xml").kind == PREFERENCES
        assert Entry("Library/Preferences/dev.shop.plist").kind == PREFERENCES
        assert Entry("files/shop.xml").kind == TEXT
        assert Entry("files/notes.txt").kind == TEXT

    def test_its_name_its_folder_and_when_it_was_written(self) -> None:
        entry = Entry("files/today/notes.txt", 12, 1796268961.0)
        assert (entry.name, entry.folder) == ("notes.txt", "files/today")
        assert entry.when == datetime.fromtimestamp(1796268961).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        assert Entry("notes.txt").folder == "" and Entry("notes.txt").when == ""

    def test_by_what_is_in_it(self, tmp_path: Path) -> None:
        def made(name: str, content: bytes) -> str:
            (tmp_path / name).write_bytes(content)
            return kind_of(tmp_path / name)

        assert kind_of(_shop(tmp_path / "History")) == DATABASE
        assert made("a.plist", plistlib.dumps({"a": 1}, fmt=plistlib.FMT_BINARY)) == (
            PREFERENCES
        )
        assert made("b.plist", plistlib.dumps({"a": 1})) == PREFERENCES
        assert made("c.xml", b"<?xml version='1.0'?>\n<map></map>") == PREFERENCES
        assert made("d.json", '{"title": "Café Blue"}'.encode()) == TEXT
        assert made("e.png", b"\x89PNG\r\n\x1a\n\x00\x00") == BINARY
        assert made("f.txt", b"") == TEXT
        assert kind_of(tmp_path / "missing") == BINARY

    def test_a_long_text_is_shown_from_its_beginning(self, tmp_path: Path) -> None:
        (tmp_path / "long.txt").write_text("abcdefghij", encoding="utf-8")
        assert preview(tmp_path / "long.txt", limit=4) == ("abcd", True)
        assert preview(tmp_path / "long.txt") == ("abcdefghij", False)


class TestReachingAnApp:
    def test_an_app_built_for_debugging_is_read_as_itself(self) -> None:
        adb = FakeAdb()
        way, problem = reach(PIXEL, TOOLS, SHOP, adb)
        assert problem == "" and way is not None and way.mode == RUN_AS
        assert adb.asked[0] == [
            ADB,
            "-s",
            "emulator-5554",
            "shell",
            "run-as",
            SHOP,
            "true",
        ]
        assert "built for debugging" in way.how

    def test_any_other_app_is_read_as_root_where_the_device_gives_it(self) -> None:
        way, problem = reach(PIXEL, TOOLS, SHOP, FakeAdb(debuggable=False, root=True))
        assert problem == "" and way is not None and way.mode == ROOT
        assert "root" in way.how

    def test_without_either_it_says_what_would_help(self) -> None:
        way, problem = reach(PIXEL, TOOLS, SHOP, FakeAdb(debuggable=False))
        assert way is None
        assert "was not built for debugging" in problem
        assert "emulator without the Play Store" in problem

    def test_an_app_that_is_not_there(self) -> None:
        assert reach(PIXEL, TOOLS, "no.such.app", FakeAdb()) == (
            None,
            "no.such.app is not installed on Pixel 9",
        )
        assert reach(IPHONE_17, TOOLS, SHOP, FakeAdb()) == (
            None,
            f"{SHOP} is not installed on iPhone 17",
        )

    def test_a_simulator_keeps_the_folder_on_this_computer(
        self, tmp_path: Path
    ) -> None:
        adb = FakeAdb()
        adb.container = str(tmp_path)
        way, problem = reach(IPHONE_17, TOOLS, SHOP, adb)
        assert problem == "" and way is not None
        assert (way.mode, way.folder) == (FOLDER, tmp_path)
        assert adb.asked[0][1:] == [
            "simctl",
            "get_app_container",
            "SIM-1",
            SHOP,
            "data",
        ]

    def test_what_cannot_be_reached(self) -> None:
        adb = FakeAdb()
        assert reach(REAL_IPHONE, TOOLS, SHOP, adb) == (None, NO_IPHONE)
        assert reach(PIXEL, TOOLS, "  ", adb) == (None, "Choose an app")
        off = Device(Platform.ANDROID, EMULATOR, "Pixel_8", "Pixel 8")
        assert reach(off, TOOLS, SHOP, adb) == (None, "Pixel 8 is not running")
        assert reach(PIXEL, Tools(), SHOP, adb) == (None, "adb was not found")
        assert adb.asked == []

    def test_only_the_id_of_an_app_reaches_the_device(self) -> None:
        # The id goes into a line the shell of the device reads.
        adb = FakeAdb()
        for written in ("com.shop; reboot", "com.shop && id", "$(id)", "a b", "-rf"):
            found, problem = reach(PIXEL, TOOLS, written, adb)
            assert found is None and "is not the id of an app" in problem, written
        assert adb.asked == []
        for device in (PIXEL, IPHONE_17):
            assert (
                "is not the id"
                not in reach(device, TOOLS, "com.example-shop.App_2", adb)[1]
            )

    def test_the_apps_a_person_installed(self) -> None:
        assert installed(PIXEL, TOOLS, FakeAdb()) == ["com.example.notes", SHOP]

        def simctl(command: list[str], timeout_s: float = 20) -> tuple[int, str]:
            del command, timeout_s
            return 0, (
                '"com.apple.mobilesafari" = { ApplicationType = System; '
                'CFBundleIdentifier = "com.apple.mobilesafari"; };\n'
                f'"{SHOP}" = {{ ApplicationType = User; '
                f'CFBundleIdentifier = "{SHOP}"; }};\n'
            )

        assert installed(IPHONE_17, TOOLS, simctl) == [SHOP]
        assert installed(REAL_IPHONE, TOOLS, simctl) == []


class TestListing:
    def test_an_android_apps_files_with_databases_first(self) -> None:
        adb = FakeAdb()
        found = listing(Reach(PIXEL, SHOP, RUN_AS), TOOLS, adb)
        assert found.problem == "" and not found.cut
        assert [entry.path for entry in found.entries] == [
            "databases/shop.db",
            "app_shop/History",
            "files/notes of the day.txt",
            "shared_prefs/shop.xml",
        ]
        first = found.entries[0]
        assert (first.size, first.modified) == (24576, 1796268956.0)
        # What a database keeps beside itself is known, and not listed.
        assert "databases/shop.db-wal" in found.paths
        script = adb.asked[-1][-1]
        assert adb.asked[-1][4:8] == ["run-as", SHOP, "sh", "-c"]
        assert script.startswith("'find . -type f")

    def test_as_root_it_looks_in_the_apps_folder(self) -> None:
        adb = FakeAdb(debuggable=False, root=True)
        found = listing(Reach(PIXEL, SHOP, ROOT), TOOLS, adb)
        assert len(found.entries) == 4
        assert adb.asked[-1][4:8] == ["su", "0", "sh", "-c"]
        assert f"cd /data/data/{SHOP} && find" in adb.asked[-1][-1]

    def test_more_files_than_are_listed(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(app_data, "MOST_FILES", 2)
        found = listing(Reach(PIXEL, SHOP, RUN_AS), TOOLS, FakeAdb())
        assert found.cut and len(found.paths) == 2

    def test_files_that_cannot_be_listed(self) -> None:
        def refuses(command: list[str], timeout_s: float = 20) -> tuple[int, str]:
            del command, timeout_s
            return 1, "error: device offline"

        found = listing(Reach(PIXEL, SHOP, RUN_AS), TOOLS, refuses)
        assert found.entries == []
        assert found.problem == "The files could not be listed: error: device offline"

    def test_a_simulators_folder(self, tmp_path: Path) -> None:
        _shop(tmp_path / "Library" / "Application Support" / "shop.sqlite")
        (tmp_path / "Library" / "Application Support" / "shop.sqlite-wal").touch()
        (tmp_path / "Library" / "Preferences").mkdir(parents=True)
        (tmp_path / "Library" / "Preferences" / f"{SHOP}.plist").write_bytes(
            plistlib.dumps({"searches": 3})
        )
        (tmp_path / "Documents").mkdir()
        (tmp_path / "Documents" / "notes.txt").write_text("hello")
        (tmp_path / "Documents" / "link").symlink_to(
            tmp_path / "Documents" / "notes.txt"
        )
        found = listing(Reach(IPHONE_17, SHOP, FOLDER, tmp_path), TOOLS)
        assert [(e.kind, e.path) for e in found.entries] == [
            (DATABASE, "Library/Application Support/shop.sqlite"),
            (TEXT, "Documents/notes.txt"),
            (PREFERENCES, f"Library/Preferences/{SHOP}.plist"),
        ]
        assert "Library/Application Support/shop.sqlite-wal" in found.paths
        assert found.entries[1].size == 5

    def test_how_the_page_lays_them_out(self) -> None:
        found = listing(Reach(PIXEL, SHOP, RUN_AS), TOOLS, FakeAdb())
        titles = [(title, len(own)) for title, _, own in grouped(found.entries)]
        assert titles == [("Databases", 1), ("Preferences", 1), ("Other files", 2)]
        assert [e.name for e in matching(found.entries, "NOTES day")] == [
            "notes of the day.txt"
        ]
        assert matching(found.entries, "") == found.entries
        assert grouped([]) == []


class FakeCopy:
    """Stands in for the copy over ``adb``: it writes what the device would."""

    def __init__(self, content: dict[str, bytes], refusal: bytes = b"") -> None:
        self.content = content
        self.refusal = refusal
        self.asked: list[list[str]] = []

    def __call__(
        self, command: list[str], target: Path, timeout_s: float
    ) -> tuple[int, str]:
        del timeout_s
        self.asked.append(command)
        path = next((p for p in self.content if f"./{p}'" in command[-1]), "")
        target.write_bytes(self.refusal or self.content.get(path, b""))
        return 0, ""


class TestCopying:
    def test_from_an_android_app_with_what_lies_beside_a_database(
        self, tmp_path: Path
    ) -> None:
        known = listing(Reach(PIXEL, SHOP, RUN_AS), TOOLS, FakeAdb())
        copy = FakeCopy(
            {"databases/shop.db": b"x" * 24576, "databases/shop.db-wal": b"w"}
        )
        way = Reach(PIXEL, SHOP, RUN_AS)
        local, problem = fetch(way, TOOLS, known.entries[0], tmp_path, known, copy)
        assert problem == "" and local == tmp_path / "databases" / "shop.db"
        assert (tmp_path / "databases" / "shop.db-wal").read_bytes() == b"w"
        assert (tmp_path / "databases" / "shop.db-journal").exists()
        assert not (tmp_path / "databases" / "shop.db-shm").exists()
        # Everything the device is to run goes in one argument.
        first = copy.asked[0]
        assert first[:4] == [ADB, "-s", "emulator-5554", "exec-out"]
        assert first[4] == f"run-as {SHOP} sh -c 'cat ./databases/shop.db'"
        assert len(first) == 5

    def test_a_path_with_a_space_and_as_root(self, tmp_path: Path) -> None:
        entry = Entry("files/notes of the day.txt", 12)
        copy = FakeCopy({entry.path: b"twelve bytes"})
        local, _ = fetch(Reach(PIXEL, SHOP, ROOT), TOOLS, entry, tmp_path, copy=copy)
        assert local is not None and local.read_bytes() == b"twelve bytes"
        asked = copy.asked[0][4]
        assert asked.startswith("su 0 sh -c ")
        assert f"cd /data/data/{SHOP} && cat" in asked
        assert "notes of the day.txt" in asked

    def test_a_device_that_refuses_says_why(self, tmp_path: Path) -> None:
        entry = Entry("databases/shop.db", 24576)
        copy = FakeCopy({}, refusal=b"cat: ./databases/shop.db: Permission denied\n")
        local, problem = fetch(
            Reach(PIXEL, SHOP, RUN_AS), TOOLS, entry, tmp_path, copy=copy
        )
        assert local is None
        assert problem == (
            "shop.db could not be copied: cat: ./databases/shop.db: Permission denied"
        )
        assert not (tmp_path / "databases" / "shop.db").exists()

    def test_a_small_file_that_only_looks_like_a_refusal_is_a_file(
        self, tmp_path: Path
    ) -> None:
        content = b"sh: a note about the shell"
        entry = Entry("files/note.txt", len(content))
        copy = FakeCopy({entry.path: content})
        local, _ = fetch(Reach(PIXEL, SHOP, RUN_AS), TOOLS, entry, tmp_path, copy=copy)
        assert local is not None and local.read_bytes() == content

    def test_from_a_simulators_folder(self, tmp_path: Path) -> None:
        app, into = tmp_path / "app", tmp_path / "copies"
        _shop(app / "Library" / "shop.sqlite")
        (app / "Library" / "shop.sqlite-wal").write_bytes(b"wal")
        way = Reach(IPHONE_17, SHOP, FOLDER, app)
        known = listing(way, TOOLS)
        (into / "Library").mkdir(parents=True)
        (into / "Library" / "shop.sqlite-shm").write_bytes(b"from an earlier copy")
        local, problem = fetch(way, TOOLS, known.entries[0], into, known)
        assert problem == "" and local is not None and kind_of(local) == DATABASE
        assert (into / "Library" / "shop.sqlite-wal").read_bytes() == b"wal"
        assert not (into / "Library" / "shop.sqlite-shm").exists()
        gone = Entry("Library/gone.sqlite")
        assert fetch(way, TOOLS, gone, into)[0] is None

    def test_only_files_of_the_app(self, tmp_path: Path) -> None:
        way = Reach(IPHONE_17, SHOP, FOLDER, tmp_path)
        for path in ("../other/secret.db", "/etc/passwd", ""):
            assert fetch(way, TOOLS, Entry(path), tmp_path / "copies") == (
                None,
                "That is not a file of the app",
            )

    def test_copies_still_kept_go_when_the_web_app_stops(self, tmp_path: Path) -> None:
        # pylint: disable=protected-access
        kept = tmp_path / "copies-of-one-page"
        (kept / "databases").mkdir(parents=True)
        (kept / "databases" / "shop.db").write_bytes(b"SQLite")
        app_data_page._WORK.add(kept)
        app_data_page.forget_copies()
        assert not kept.exists() and not app_data_page._WORK

    def test_a_name_windows_cannot_keep(self) -> None:
        # Elsewhere a copy has the folders and names of the device.
        kept = app_data.local_path("files/a:b?.txt", windows=False)
        assert kept == Path("files") / "a:b?.txt"
        # Windows takes no colon or question mark in a name.
        named = app_data.local_path("files/a:b?.txt", windows=True)
        assert named == Path("files") / "a_b_.txt"
        # To Windows a backslash is a step into a folder, and two dots a step
        # out of one: a name with them would leave the folder of the copies.
        out = app_data.local_path("cache/..\\..\\outside.db", windows=True)
        assert out == Path("cache") / ".._.._outside.db"
        assert app_data.local_path("C:\\Windows\\x", windows=True) == Path(
            "C__Windows_x"
        )
        # Names Windows keeps for itself, and a name that ends in a dot.
        assert app_data.local_path("NUL", windows=True) == Path("_NUL")
        assert app_data.local_path("logs/con.txt", windows=True) == Path(
            "logs/_con.txt"
        )
        assert app_data.local_path("notes. ", windows=True) == Path("notes")
        assert app_data.local_path("...", windows=True) == Path("_")

    def test_a_file_too_large_to_copy(self, tmp_path: Path) -> None:
        big = Entry("files/film.mp4", app_data.COPY_LIMIT + 1)
        local, problem = fetch(Reach(PIXEL, SHOP, RUN_AS), TOOLS, big, tmp_path)
        assert local is None and "too large to copy" in problem

    def test_what_was_written_and_not_yet_put_into_the_file(
        self, tmp_path: Path
    ) -> None:
        app, into = tmp_path / "app", tmp_path / "copies"
        app.mkdir()
        writer = sqlite3.connect(app / "live.db")
        writer.execute("PRAGMA journal_mode = WAL")
        writer.execute("PRAGMA wal_autocheckpoint = 0")
        writer.execute("CREATE TABLE basket (record TEXT)")
        writer.execute("INSERT INTO basket VALUES ('Blue Train')")
        writer.commit()
        try:
            way = Reach(IPHONE_17, SHOP, FOLDER, app)
            known = listing(way, TOOLS)
            assert "live.db-wal" in known.paths
            local, _ = fetch(way, TOOLS, known.entries[0], into, known)
            assert local is not None
            assert query(local, "SELECT record FROM basket").rows == [["Blue Train"]]
        finally:
            writer.close()


class TestADatabase:
    def test_its_tables_with_the_apps_own_first(self, tmp_path: Path) -> None:
        found, problem = tables(_shop(tmp_path / "shop.db"))
        assert problem == ""
        assert [(t.name, t.kind, t.rows) for t in found] == [
            ("basket", "table", 1),
            ("records", "table", 3),
            ("in_stock", "view", 2),
            ("android_metadata", "table", 1),
        ]
        assert found[1].columns == ("id", "title", "genre", "in_stock", "cover")
        assert found[0].select() == 'SELECT * FROM "basket" LIMIT 100'
        assert app_data.quoted('odd "name"') == '"odd ""name"""'

    def test_a_query(self, tmp_path: Path) -> None:
        result = query(
            _shop(tmp_path / "shop.db"),
            "SELECT r.title, b.added_at FROM basket b "
            "JOIN records r ON r.id = b.record_id;",
        )
        assert result.problem == "" and not result.more
        assert result.columns == ["title", "added_at"]
        assert result.rows == [["Blue Train", "2026-12-03 10:13:17"]]

    def test_only_so_many_rows_are_fetched(self, tmp_path: Path) -> None:
        result = query(_shop(tmp_path / "shop.db"), "SELECT id FROM records", limit=2)
        assert result.rows == [[1], [2]] and result.more
        assert answer_note(result).startswith("The first 2 rows; there are more")
        assert answer_note(Result(["id"], [[1]], ms=3)) == "1 row · 3 ms"

    def test_nothing_is_changed(self, tmp_path: Path) -> None:
        path = _shop(tmp_path / "shop.db")
        for statement in (
            "DELETE FROM basket",
            "INSERT INTO basket (record_id) VALUES (1)",
            "DROP TABLE records",
            "CREATE TABLE more (a)",
        ):
            assert query(path, statement).problem == ONLY_READING
        assert query(path, "SELECT count(*) FROM basket").rows == [[1]]

    def test_a_database_an_app_wrote_is_not_trusted(self, tmp_path: Path) -> None:
        # What its views and triggers say is not run on trust, and its own
        # bookkeeping is not written over.
        path = _shop(tmp_path / "shop.db")
        # pylint: disable-next=protected-access
        with closing(app_data._open(path)) as book:
            assert book.execute("PRAGMA trusted_schema").fetchone() == (0,)
            assert book.getconfig(sqlite3.SQLITE_DBCONFIG_DEFENSIVE)
            assert book.execute("PRAGMA query_only").fetchone() == (1,)

    def test_what_goes_wrong_is_said(self, tmp_path: Path) -> None:
        path = _shop(tmp_path / "shop.db")
        assert "no such table: orders" in query(path, "SELECT * FROM orders").problem
        assert query(path, "  ;  ").problem == "Write a query first"
        assert query(path, "SELECT 1; SELECT 2").problem == "One statement at a time"
        (tmp_path / "not.db").write_text("no database at all, only some words here")
        assert "could not be read" in tables(tmp_path / "not.db")[1]

    def test_a_query_that_takes_too_long_is_ended(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(app_data, "QUERY_SECONDS", 0.05)
        endless = (
            "WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM n) "
            "SELECT count(*) FROM n"
        )
        assert "was ended" in query(_shop(tmp_path / "shop.db"), endless).problem

    def test_how_values_are_shown(self, tmp_path: Path) -> None:
        result = query(
            _shop(tmp_path / "shop.db"),
            "SELECT id, title, cover FROM records WHERE id <= 2 ORDER BY id",
        )
        assert [app_data.cell_text(v) for v in result.rows[0]] == [
            "1",
            "Box of Rain",
            "NULL",
        ]
        assert app_data.cell_text(result.rows[1][2]) == "<4 bytes>"
        assert app_data.to_csv(result).splitlines() == [
            "id,title,cover",
            "1,Box of Rain,NULL",
            "2,Kind of Blue,<4 bytes>",
        ]
        lines = app_data.as_lines(result).splitlines()
        assert lines[0].split() == ["id", "title", "cover"]
        assert set(lines[1]) == {"-", " "}
        assert lines[3].split()[-2:] == ["<4", "bytes>"]

    def test_as_the_page_takes_it(self) -> None:
        columns, rows = as_rows(Result(["title", "notes"], [["Blue Train", "x" * 400]]))
        assert [c["label"] for c in columns] == ["title", "notes"]
        assert rows[0]["c0"] == "Blue Train" and rows[0]["_row"] == 0
        assert len(rows[0]["c1"]) == 301 and rows[0]["c1"].endswith("…")


class TestPreferences:
    def test_of_android(self, tmp_path: Path) -> None:
        path = tmp_path / "shop.xml"
        path.write_text(
            "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
            '  <string name="last_search">blue &amp; green</string>\n'
            '  <int name="searches" value="3" />\n'
            '  <boolean name="in_stock_only" value="false" />\n'
            '  <set name="genres"><string>Jazz</string><string>Folk</string></set>\n'
            "</map>\n",
            encoding="utf-8",
        )
        found, problem = preferences(path)
        assert problem == ""
        assert [(s.name, s.kind, s.value) for s in found] == [
            ("genres", "set", '["Jazz", "Folk"]'),
            ("in_stock_only", "boolean", "false"),
            ("last_search", "string", "blue & green"),
            ("searches", "int", "3"),
        ]

    @pytest.mark.parametrize("form", [plistlib.FMT_BINARY, plistlib.FMT_XML])
    def test_of_ios(self, tmp_path: Path, form: Any) -> None:
        path = tmp_path / "shop.plist"
        kept = {
            "last_search": "blue",
            "searches": 3,
            "in_stock_only": False,
            "window": {"width": 393, "last": datetime(2026, 12, 3, 10, 13)},
            "token": b"\x00\x01\x02",
            "genres": ["Jazz", "Folk"],
        }
        path.write_bytes(plistlib.dumps(kept, fmt=form))
        found, problem = preferences(path)
        assert problem == ""
        by_name = {s.name: (s.kind, s.value) for s in found}
        assert by_name["last_search"] == ("string", "blue")
        assert by_name["searches"] == ("integer", "3")
        assert by_name["in_stock_only"] == ("boolean", "false")
        assert by_name["token"] == ("data", "<3 bytes>")
        assert by_name["genres"] == ("list", '["Jazz", "Folk"]')
        assert by_name["window"][0] == "dictionary"
        assert '"last": "2026-12-03T10:13:00"' in by_name["window"][1]

    def test_a_file_that_is_no_preferences(self, tmp_path: Path) -> None:
        (tmp_path / "broken.xml").write_text("<map><string name='a'>", encoding="utf-8")
        assert preferences(tmp_path / "broken.xml") == (
            [],
            "This file could not be read as preferences",
        )
        assert preferences(tmp_path / "missing.xml")[1]


class TestTheCommand:
    @pytest.fixture(name="simulator")
    def _simulator(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
        """One simulator that is running, with the demo app's folder."""
        app = tmp_path / "app"
        _shop(app / "Library" / "Application Support" / "shop.sqlite")
        (app / "Library" / "Preferences").mkdir(parents=True)
        (app / "Library" / "Preferences" / f"{SHOP}.plist").write_bytes(
            plistlib.dumps({"last_search": "blue"})
        )
        (app / "notes.txt").write_text("a note", encoding="utf-8")
        found = {Platform.IOS: devices.Listing([IPHONE_17])}
        monkeypatch.setattr(devices, "list_devices", lambda tools: found)
        monkeypatch.setattr(
            app_data,
            "reach",
            lambda device, tools, name: (
                (Reach(device, name, FOLDER, app), "")
                if name == SHOP
                else (None, f"{name} is not installed on {device.name}")
            ),
        )
        monkeypatch.setattr(app_data, "installed", lambda device, tools: [SHOP])
        return app

    def test_the_apps_then_the_files(
        self, simulator: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        del simulator
        assert main(["appdata"]) == 0
        assert capsys.readouterr().out.strip() == SHOP
        assert main(["appdata", "iPhone 17", "--app", SHOP]) == 0
        lines = capsys.readouterr().out.splitlines()
        assert lines[0].startswith("database") and lines[0].endswith("shop.sqlite")
        assert any(line.endswith("notes.txt") for line in lines)

    def test_a_database_its_tables_and_a_query(
        self, simulator: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        del simulator
        base = ["appdata", "--app", SHOP, "--file", "shop.sqlite"]
        assert main(base) == 0
        assert "records  3 rows  (id, title, genre, in_stock, cover)" in (
            capsys.readouterr().out
        )
        assert main([*base, "--query", "select title from records where id = 3"]) == 0
        assert capsys.readouterr().out.splitlines() == [
            "title",
            "----------",
            "Blue Train",
        ]
        assert main([*base, "--query", "select id, title from records", "--csv"]) == 0
        assert capsys.readouterr().out.splitlines()[:2] == ["id,title", "1,Box of Rain"]
        assert main([*base, "--query", "delete from records"]) == 1
        assert ONLY_READING in capsys.readouterr().err

    def test_preferences_text_and_a_copy(
        self, simulator: Path, capsys: pytest.CaptureFixture[str], tmp_path: Path
    ) -> None:
        del simulator
        assert main(["appdata", "--app", SHOP, "--file", f"{SHOP}.plist"]) == 0
        assert capsys.readouterr().out.strip() == "last_search  string  blue"
        assert main(["appdata", "--app", SHOP, "--file", "notes.txt"]) == 0
        assert capsys.readouterr().out.strip() == "a note"
        saved = tmp_path / "copy.sqlite"
        assert (
            main(
                [
                    "appdata",
                    "--app",
                    SHOP,
                    "--file",
                    "shop.sqlite",
                    "--save",
                    str(saved),
                ]
            )
            == 0
        )
        assert kind_of(saved) == DATABASE
        assert (
            "Copied Library/Application Support/shop.sqlite" in capsys.readouterr().err
        )

    def test_what_is_not_there(
        self, simulator: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        del simulator
        assert main(["appdata", "--app", "no.such.app"]) == 1
        assert "no.such.app is not installed on iPhone 17" in capsys.readouterr().err
        assert main(["appdata", "--app", SHOP, "--file", "orders.db"]) == 2
        assert "'orders.db' is not a file" in capsys.readouterr().err
        assert main(["appdata", "Pixel 9", "--app", SHOP]) == 2
        assert "Running now: iPhone 17" in capsys.readouterr().err


def test_a_listing_starts_empty() -> None:
    assert Listing().entries == [] and Listing().paths == frozenset()


class TestNamesAtTheEdges:
    def test_names_windows_keeps_for_itself_and_names_it_does_not(self) -> None:
        def on_windows(path: str) -> str:
            return app_data.local_path(path, windows=True).as_posix()

        assert on_windows("LPT9") == "_LPT9" and on_windows("com1.log") == "_com1.log"
        assert on_windows("nul.tar.gz") == "_nul.tar.gz"
        assert on_windows("aux ") == "_aux"
        # Not kept: a tenth port, a longer word, a folder with such a file in it.
        assert (
            on_windows("COM10") == "COM10"
            and on_windows("console.log") == "console.log"
        )
        assert on_windows("nul/data.db") == "_nul/data.db"
        # Other alphabets, spaces inside a name and dots in front stay.
        assert on_windows("پرونده/my file.db") == "پرونده/my file.db"
        assert on_windows(".hidden/..data") == ".hidden/..data"
        assert on_windows("tab\there") == "tab_here"
        assert on_windows("   ") == "_"

    def test_elsewhere_every_name_is_kept_as_the_device_has_it(self) -> None:
        for path in ("a:b", "CON", "x\\y", "q?*<>|", "name. ", "databases/shop.db"):
            assert app_data.local_path(path, windows=False) == Path(path)
        # Nothing asked for gives the folder itself, which is never copied to:
        # an empty path is refused before a place for it is looked up.
        assert app_data.local_path("", windows=True) == Path()

    def test_what_the_id_of_an_app_may_be(self) -> None:
        adb = FakeAdb()
        for good in ("a", "com.example", "com.example.Shop_2", "org.x-y.z", "9gag.app"):
            assert "is not the id" not in reach(PIXEL, TOOLS, good, adb)[1], good
        asked = len(adb.asked)
        for bad in (
            ".hidden",
            "-n",
            "_x",
            "com example",
            "com.exämple",
            "a\nb",
            "a'b",
            "`id`",
        ):
            assert "is not the id of an app" in reach(PIXEL, TOOLS, bad, adb)[1], bad
        assert len(adb.asked) == asked
