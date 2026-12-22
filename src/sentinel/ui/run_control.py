"""Starts card runs as pytest subprocesses and follows them through event files."""

import asyncio
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sentinel.config import Settings
from sentinel.engine.control import RUN, write_request
from sentinel.i18n import t
from sentinel.runs import new_run_id
from sentinel.programs import python_environment


@dataclass
class RunHandle:
    """A run started from the web app."""

    run_id: str
    card_id: str
    events_path: Path
    log_path: Path
    process: asyncio.subprocess.Process | None = None
    offset: int = 0
    steps: dict[int, dict[str, Any]] = field(default_factory=dict)
    # Checks the run made by itself (accessibility, localization), by the step
    # they came after.
    scans: dict[int, list[dict[str, Any]]] = field(default_factory=dict)
    current: int | None = None
    phase: str = "starting"  # starting, running, compiling, healing, finished
    exploring: bool = False  # Claude is working out a free card's steps
    rows: int = 0  # data rows of the card; 0 when it has none
    row: int | None = None  # the row being run, counted from 0
    languages: list[str] = field(default_factory=list)  # of a card checked in several
    language: str = ""  # the language being run
    control_path: Path | None = None  # where pause and stop requests are left
    request: str = RUN  # what was last asked of the run: run, pause or stop
    paused: bool = False  # the run is waiting for 'Continue'
    card_saves: int = 0  # times the run wrote new steps to the card file
    summary: dict[str, Any] | None = None
    failure: str | None = None

    @property
    def finished(self) -> bool:
        """True once the card has a final result or the process died."""
        return self.summary is not None or self.failure is not None


# One live run per card, so a reloaded page can pick its run up again.
ACTIVE: dict[str, RunHandle] = {}


async def launch(
    settings: Settings, command: list[str], log_path: Path, line: bool = False
) -> asyncio.subprocess.Process:
    """Start a run as a process of its own, which writes what it prints to a
    file. With ``line`` it has a line to this one, which closes when either
    of them ends."""
    with log_path.open("wb") as log:
        return await asyncio.create_subprocess_exec(
            *command,
            cwd=settings.root,
            stdin=asyncio.subprocess.PIPE if line else None,
            stdout=log,
            stderr=asyncio.subprocess.STDOUT,
            env=python_environment(),
        )


async def start_run(
    settings: Settings,
    card_id: str,
    card_path: Path,
    allow_ai: bool = False,
    heal: bool = False,
    first_row: int = 0,
    only_rows: tuple[int, ...] = (),
    keep: str | None = None,
) -> RunHandle:
    """Launch pytest on one card in the background.

    ``first_row`` starts a card with data rows at a later row and ``only_rows``
    runs just the listed rows; both count from 0. ``keep`` is what this run
    keeps, such as ``video,network``; None leaves it to the settings and the
    card.
    """
    run_id = new_run_id()
    folder = settings.runs_dir / run_id
    folder.mkdir(parents=True, exist_ok=True)
    handle = RunHandle(
        run_id=run_id,
        card_id=card_id,
        events_path=folder / "events.jsonl",
        log_path=folder / "pytest.log",
        control_path=folder / "control",
    )
    command = [
        sys.executable,
        "-m",
        "pytest",
        str(card_path),
        "--rootdir",
        str(settings.root),
        "-q",
        "-p",
        "no:cacheprovider",
        "--sentinel-events",
        str(handle.events_path),
        "--sentinel-run-id",
        run_id,
        "--sentinel-control",
        str(handle.control_path),
    ]
    command += ["--sentinel-from-row", str(first_row + 1)] if first_row else []
    if only_rows:
        command += ["--sentinel-rows", ",".join(str(row + 1) for row in only_rows)]
    command += ["--sentinel-compile"] if allow_ai else []
    command += ["--sentinel-heal"] if heal else []
    command += ["--sentinel-keep", keep] if keep is not None else []
    handle.process = await launch(settings, command, handle.log_path)
    ACTIVE[card_id] = handle
    return handle


def ask(handle: RunHandle, request: str) -> None:
    """Ask a run to pause, go on or stop. It obeys before its next step."""
    if handle.finished or handle.control_path is None:
        return
    handle.request = request
    write_request(handle.control_path, request)


def _keep(handle: RunHandle, step: dict[str, Any]) -> None:
    """File a finished step, or a scan the run made by itself, under its number."""
    if not step.get("auto"):
        handle.steps[step["index"]] = step
        return
    others = [
        scan
        for scan in handle.scans.get(step["index"], [])
        if scan.get("type") != step.get("type")
    ]
    handle.scans[step["index"]] = [*others, step]


def _apply(handle: RunHandle, event: dict[str, Any]) -> None:
    kind = event.get("event")
    if kind in ("run_paused", "run_resumed"):
        handle.paused = kind == "run_paused"
    elif kind == "card_saved":
        handle.card_saves += 1
    elif kind == "card_started":
        handle.exploring = bool(event.get("exploring"))
        handle.rows = int(event.get("rows") or 0)
        handle.languages = [str(code) for code in event.get("languages") or []]
    elif kind == "step_started":
        place = (event.get("language") or "", event.get("row"))
        if place != (handle.language, handle.row):
            # A new data row or language starts: the step list shows it from here on.
            handle.language, handle.row = place
            handle.exploring = False
            handle.steps, handle.scans = {}, {}
        handle.current, handle.phase = event["index"], "running"
    elif kind == "step_compiling":
        handle.current, handle.phase = event["index"], "compiling"
    elif kind == "step_healing":
        handle.current, handle.phase = event["index"], "healing"
    elif kind == "step_finished":
        _keep(handle, event)
    elif kind == "card_finished":
        handle.summary = event
        handle.phase = "finished"
        handle.current, handle.paused = None, False
        # The page shows the last language and row; the run's page shows them all.
        last = event.get("steps", [])[-1:] or [{}]
        place = (last[0].get("language") or "", last[0].get("row"))
        for step in event.get("steps", []):
            if (step.get("language") or "", step.get("row")) == place:
                _keep(handle, step)


def poll(handle: RunHandle) -> bool:
    """Read new events into the handle; returns True when anything changed."""
    changed = False
    if handle.events_path.is_file():
        with handle.events_path.open("r", encoding="utf-8") as events:
            events.seek(handle.offset)
            while True:
                line = events.readline()
                if not line.endswith("\n"):
                    break  # nothing more, or a half-written line: retry next poll
                handle.offset = events.tell()
                try:
                    _apply(handle, json.loads(line))
                except json.JSONDecodeError, KeyError:
                    continue
                changed = True
    process = handle.process
    if not handle.finished and process is not None and process.returncode is not None:
        tail = ""
        if handle.log_path.is_file():
            tail = handle.log_path.read_text(encoding="utf-8", errors="replace")[-400:]
        handle.failure = t("The run stopped unexpectedly. {tail}", tail=tail.strip())
        handle.phase = "finished"
        changed = True
    if handle.finished and ACTIVE.get(handle.card_id) is handle:
        ACTIVE.pop(handle.card_id, None)
    return changed
