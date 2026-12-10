"""Run history, kept in a small SQLite database."""

import json
import shutil
import sqlite3
import uuid
from contextlib import closing
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sentinel.results import CardResult

_SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    card_id TEXT NOT NULL,
    card_name TEXT NOT NULL,
    status TEXT NOT NULL,
    started_at TEXT NOT NULL,
    duration_ms INTEGER NOT NULL,
    input_tokens INTEGER NOT NULL,
    output_tokens INTEGER NOT NULL,
    cost_usd REAL NOT NULL,
    healed INTEGER NOT NULL,
    error TEXT,
    steps_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS runs_card ON runs (card_id, started_at DESC);
CREATE INDEX IF NOT EXISTS runs_newest ON runs (started_at DESC, id DESC);
"""
# The databases whose tables this program has already looked at: it is done
# once for each, and not again with every question.
_LOOKED_AT: set[Path] = set()
# Columns added after the first release; older databases get them on open.
_ADDED_COLUMNS: dict[str, str] = {
    "browser": "TEXT NOT NULL DEFAULT ''",
    "headless": "INTEGER NOT NULL DEFAULT 0",
    "video": "TEXT",
    "device": "TEXT NOT NULL DEFAULT ''",
    "videos": "TEXT NOT NULL DEFAULT '[]'",
    "environment": "TEXT NOT NULL DEFAULT ''",
    "platform": "TEXT NOT NULL DEFAULT 'web'",
}
_COLUMNS = (
    "id, card_id, card_name, status, started_at, duration_ms, input_tokens, "
    "output_tokens, cost_usd, healed, error, steps_json, browser, headless, video, "
    "device, videos, environment, platform"
)


def run_folder(runs_dir: Path, run_id: str) -> Path | None:
    """The folder a run keeps its videos, pictures and logs in; None for an
    id that names no folder of its own.

    A run can be given an id of one's own choosing. Only a plain name is a
    folder inside the folder of the runs: an empty id would be that folder
    itself, and ``..`` or a path would be another folder altogether.
    """
    plain = run_id.strip(" .") == run_id and Path(run_id).name == run_id
    if not run_id or not plain or "\\" in run_id or ":" in run_id:
        return None
    return runs_dir / run_id


def new_run_id() -> str:
    """Sortable, unique id: timestamp plus a short random suffix."""
    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    return f"{stamp}-{uuid.uuid4().hex[:6]}"


@dataclass
class RunRecord:
    """One stored run."""

    id: str
    card_id: str
    card_name: str
    status: str
    started_at: str
    duration_ms: int
    input_tokens: int
    output_tokens: int
    cost_usd: float
    healed: bool
    error: str | None
    steps: list[dict[str, Any]] = field(default_factory=list)
    browser: str = ""
    headless: bool = False
    video: str | None = None
    device: str = ""
    videos: list[dict[str, str]] = field(default_factory=list)
    environment: str = ""  # the environment whose variables the run read
    platform: str = "web"  # the card's platform: web, api, android or ios

    def video_of(self, language: str) -> str | None:
        """The recording of one language; the run's own when it has no languages."""
        for video in self.videos:
            if video.get("language") == language:
                return video.get("file")
        return None if self.videos else self.video

    def device_videos(self) -> list[str]:
        """The files of the recording of the device's screen, in order."""
        return [video["file"] for video in self.videos if video.get("device")]


def failed_rows(steps: list[dict[str, Any]]) -> list[int]:
    """The data rows, counted from 0, in which a step failed or could not run."""
    bad = {
        step["row"]
        for step in steps
        if step.get("row") is not None and step.get("status") in ("failed", "error")
    }
    return sorted(bad)


def skipped_rows(steps: list[dict[str, Any]]) -> list[int]:
    """The data rows, counted from 0, that a skip check ended as already done."""
    done = {
        step["row"]
        for step in steps
        if step.get("row") is not None and step.get("skip_rest")
    }
    return sorted(done)


@dataclass
class RunPass:
    """One time a card ran its steps: for one language, one data row, or both."""

    number: int  # counted from 1, in the order they ran
    language: str = ""
    row: int | None = None
    row_label: str = ""
    steps: list[dict[str, Any]] = field(default_factory=list)

    @property
    def status(self) -> str:
        """How it ended: failed, error, skipped (already done) or passed."""
        found = {step.get("status") for step in self.steps}
        for bad in ("failed", "error"):
            if bad in found:
                return bad
        done = any(step.get("skip_rest") for step in self.steps)
        return "skipped" if done or found <= {"skipped"} else "passed"

    @property
    def label(self) -> str:
        """What tells it from the others: its language, its row, or both."""
        parts = [self.language] if self.language else []
        if self.row is not None:
            parts.append(f"row {self.row + 1}")
        return " · ".join(parts)


def run_passes(steps: list[dict[str, Any]]) -> list[RunPass]:
    """The steps of a run, cut into the times the card ran.

    A card with data rows runs once per row, and one checked in several
    languages once per language. A card with neither ran once.
    """
    passes: list[RunPass] = []
    for step in steps:
        place = (step.get("language") or "", step.get("row"))
        if not passes or (passes[-1].language, passes[-1].row) != place:
            label = step.get("row_label", "")
            passes.append(RunPass(len(passes) + 1, place[0], place[1], label))
        passes[-1].steps.append(step)
    return passes


def pass_to_show(passes: list[RunPass]) -> int:
    """Which one to open first: the first that did not pass, else the first."""
    for index, item in enumerate(passes):
        if item.status in ("failed", "error"):
            return index
    return 0


def _record(row: tuple[Any, ...]) -> RunRecord:
    return RunRecord(
        id=row[0],
        card_id=row[1],
        card_name=row[2],
        status=row[3],
        started_at=row[4],
        duration_ms=row[5],
        input_tokens=row[6],
        output_tokens=row[7],
        cost_usd=row[8],
        healed=bool(row[9]),
        error=row[10],
        steps=json.loads(row[11]),
        browser=row[12],
        headless=bool(row[13]),
        video=row[14],
        device=row[15],
        videos=json.loads(row[16] or "[]"),
        environment=row[17],
        platform=row[18],
    )


class RunStore:
    """Reads and writes run records."""

    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        # A file that is gone, or one not seen before, gets its tables.
        known = self._db_path in _LOOKED_AT and self._db_path.is_file()
        if not known:
            self._db_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self._db_path, timeout=10)
        if known:
            return connection
        connection.executescript(_SCHEMA)
        existing = {row[1] for row in connection.execute("PRAGMA table_info(runs)")}
        for column, definition in _ADDED_COLUMNS.items():
            if column not in existing:
                connection.execute(f"ALTER TABLE runs ADD COLUMN {column} {definition}")
        connection.commit()
        _LOOKED_AT.add(self._db_path)
        return connection

    def save(self, run_id: str, result: CardResult) -> None:
        """Store (or replace) the result of one card run."""
        data = result.to_dict()
        placeholders = ",".join("?" * 19)
        with closing(self._connect()) as connection:
            connection.execute(
                f"INSERT OR REPLACE INTO runs ({_COLUMNS}) VALUES ({placeholders})",
                (
                    run_id,
                    result.card_id,
                    result.name,
                    data["status"],
                    result.started_at,
                    result.duration_ms,
                    result.input_tokens,
                    result.output_tokens,
                    result.cost_usd,
                    int(result.healed),
                    result.error,
                    json.dumps(data["steps"]),
                    result.browser,
                    int(result.headless),
                    result.video,
                    result.device,
                    json.dumps(result.videos),
                    result.environment,
                    result.platform,
                ),
            )
            connection.commit()

    def prune(self, keep: int, runs_dir: Path | None = None) -> list[str]:
        """Remove every run but the newest ``keep``; returns the ids removed.

        With ``runs_dir`` the folder of each goes too: its videos, pictures
        and logs, which are most of what a run takes on the disk. Nothing is
        removed for a ``keep`` of 0 or less: that means every run is kept.
        """
        if keep <= 0:
            return []
        with closing(self._connect()) as connection:
            old = [
                str(row[0])
                for row in connection.execute(
                    "SELECT id FROM runs ORDER BY started_at DESC, id DESC "
                    "LIMIT -1 OFFSET ?",
                    (keep,),
                )
            ]
            connection.executemany("DELETE FROM runs WHERE id = ?", [(i,) for i in old])
            connection.commit()
        for run_id in old if runs_dir is not None else []:
            folder = run_folder(runs_dir, run_id)
            if folder is not None:
                shutil.rmtree(folder, ignore_errors=True)
        return old

    def get(self, run_id: str) -> RunRecord | None:
        """One run by id."""
        with closing(self._connect()) as connection:
            row = connection.execute(
                f"SELECT {_COLUMNS} FROM runs WHERE id = ?", (run_id,)
            ).fetchone()
        return _record(row) if row else None

    def recent(self, limit: int = 50, card_id: str | None = None) -> list[RunRecord]:
        """Newest runs first, optionally for one card."""
        query = f"SELECT {_COLUMNS} FROM runs"
        args: tuple[Any, ...] = ()
        if card_id:
            query += " WHERE card_id = ?"
            args = (card_id,)
        query += " ORDER BY started_at DESC, id DESC LIMIT ?"
        with closing(self._connect()) as connection:
            rows = connection.execute(query, (*args, limit)).fetchall()
        return [_record(row) for row in rows]

    def since(self, stamp: str) -> list[RunRecord]:
        """Every run started at or after an ISO timestamp, oldest first."""
        query = (
            f"SELECT {_COLUMNS} FROM runs WHERE started_at >= ? ORDER BY started_at, id"
        )
        with closing(self._connect()) as connection:
            rows = connection.execute(query, (stamp,)).fetchall()
        return [_record(row) for row in rows]

    def last_by_card(self) -> dict[str, RunRecord]:
        """The most recent run of every card, without its steps.

        One row for each card, found by the index of a card's runs: however
        many runs there are, and however long ago a card last ran. The steps
        are left out, which are most of what a run holds and which no list of
        cards shows.
        """
        columns = _COLUMNS.replace("steps_json", "'[]'")
        query = (
            f"SELECT {columns} FROM runs AS run WHERE run.id = ("
            "SELECT id FROM runs WHERE card_id = run.card_id "
            "ORDER BY started_at DESC, id DESC LIMIT 1)"
        )
        with closing(self._connect()) as connection:
            rows = connection.execute(query).fetchall()
        return {record.card_id: record for record in map(_record, rows)}
