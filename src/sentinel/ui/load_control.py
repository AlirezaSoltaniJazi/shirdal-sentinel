"""Starts load runs from the web app and follows them.

A load run is a process of its own, as every run is. It would otherwise share
one Python with the pages: they would stall, and its times would be off.
"""

import asyncio
import json
import sys
import time
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sentinel.config import Settings
from sentinel.i18n import t
from sentinel.models import Card
from sentinel.runs import new_run_id
from sentinel.ui.run_control import launch

_FILES = ("events.jsonl", "log")  # what a run leaves until it is read
_OLD_S = 24 * 3600


@dataclass
class LoadHandle:
    """A load run started from the web app."""

    run_id: str
    card_id: str
    card_name: str
    folder: Path
    process: asyncio.subprocess.Process | None = None
    ticks: list[dict[str, Any]] = field(default_factory=list)  # one a second
    offset: int = 0
    stopping: bool = False
    done: bool = False  # it ended and its report is kept
    problem: str = ""  # why there is no report
    cleared: bool = False  # its process is gone, and so are its files

    @property
    def finished(self) -> bool:
        """True once there is a report, or a reason why there is none, and its
        process is gone."""
        if self.process is not None:
            return self.cleared
        return self.done or bool(self.problem)

    def file(self, kind: str) -> Path:
        """One of the files the run and the web app talk through."""
        return self.folder / f"{self.run_id}.{kind}"


class Loads:
    """The load run that is going on. There is one at a time: two from the
    same computer would each show the other's weight in its times."""

    latest: LoadHandle | None = None

    @classmethod
    def going_on(cls) -> LoadHandle | None:
        """The run in progress, whatever its card; None when there is none."""
        if cls.latest is not None:
            follow(cls.latest)
            if not cls.latest.finished:
                return cls.latest
        return None

    @classmethod
    def of(cls, card_id: str) -> LoadHandle | None:
        """The latest run started here, if it is one of this card."""
        found = cls.latest
        return found if found is not None and found.card_id == card_id else None

    @classmethod
    def stop(cls) -> None:
        """End the run in progress, when the web app itself ends."""
        handle = cls.going_on()
        if handle is not None:
            stop(handle)


def stop(handle: LoadHandle) -> None:
    """End a run; its report shows what was done until then."""
    handle.stopping = True
    if handle.process is not None and handle.process.stdin is not None:
        handle.process.stdin.close()


def _clear_old(folder: Path) -> None:
    """Remove what runs of a web app that was killed left behind."""
    for kind in _FILES:
        for path in folder.glob(f"*.{kind}"):
            with suppress(OSError):
                if time.time() - path.stat().st_mtime > _OLD_S:
                    path.unlink()


async def start_load(
    settings: Settings, card: Card, allow_production: bool = False
) -> LoadHandle | None:
    """Start a load run of a card, as it is saved; None while one is going on."""
    if Loads.going_on() is not None:
        return None
    settings.load_dir.mkdir(parents=True, exist_ok=True)
    _clear_old(settings.load_dir)
    handle = LoadHandle(new_run_id(), card.id, card.name, settings.load_dir)
    # Taken before the process is there, so a second press starts no second run.
    Loads.latest = handle
    command = [sys.executable, "-m", "sentinel.cli", "load", card.id, "--quiet"]
    command += ["--run-id", handle.run_id]
    command += ["--events", str(handle.file("events.jsonl"))]
    command += ["--watched"]
    command += ["--allow-production"] if allow_production else []
    try:
        handle.process = await launch(settings, command, handle.file("log"), line=True)
    except OSError as error:
        handle.problem = str(error)
    return handle


def follow(handle: LoadHandle) -> bool:
    """Read what a run said since the last time; True when that was something."""
    if handle.cleared:
        return False
    # Asked before the file is read: what it wrote last is then in the file.
    ended = handle.process is not None and handle.process.returncode is not None
    changed = False
    with suppress(OSError), handle.file("events.jsonl").open("rb") as events:
        events.seek(handle.offset)
        for line in events:
            if not line.endswith(b"\n"):
                break  # a half-written line: read the next time
            handle.offset += len(line)
            with suppress(ValueError, KeyError):
                _apply(handle, json.loads(line))
                changed = True
    if ended and not handle.done and not handle.problem:
        tail = ""
        with suppress(OSError):
            log = handle.file("log").read_text(encoding="utf-8", errors="replace")
            tail = log[-400:].strip()
        handle.problem = t("The run stopped unexpectedly. {tail}", tail=tail)
        changed = True
    if ended:
        handle.cleared = True
        for kind in _FILES:
            with suppress(OSError):
                handle.file(kind).unlink(missing_ok=True)
    return changed


def _apply(handle: LoadHandle, event: dict[str, Any]) -> None:
    match event["event"]:
        case "tick":
            handle.ticks.append(event)
        case "problem":
            handle.problem = str(event["text"])
        case "finished":
            handle.done = True
