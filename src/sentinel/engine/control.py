"""Pause and stop requests for a run in progress.

The web app and the run are two processes. The web app writes what it wants
into a small file in the run's folder; the run reads that file between steps.
"""

import time
from collections.abc import Callable
from pathlib import Path

RUN, PAUSE, STOP = "run", "pause", "stop"
REQUESTS = (RUN, PAUSE, STOP)
_POLL_SECONDS = 0.3
# Windows moves no file onto one that is open, and the run opens this one to
# read it several times a second: the move is tried again a moment later.
_MOVE_TRIES = 20
_MOVE_WAIT_SECONDS = 0.05


def write_request(path: Path, request: str) -> None:
    """Leave a request for the run. Written in one move, so it is never half-read."""
    path.parent.mkdir(parents=True, exist_ok=True)
    draft = path.with_name(f"{path.name}.new")
    draft.write_text(request, encoding="utf-8")
    for _ in range(_MOVE_TRIES - 1):
        try:
            draft.replace(path)
            return
        except PermissionError:
            time.sleep(_MOVE_WAIT_SECONDS)
    draft.replace(path)


def read_request(path: Path) -> str:
    """The latest request; ``run`` when there is none or it cannot be read."""
    try:
        request = path.read_text(encoding="utf-8").strip()
    except OSError:
        return RUN
    return request if request in REQUESTS else RUN


class Gate:
    """Checked by the runner before every step: waits out a pause, reports a stop."""

    def __init__(
        self,
        read: Callable[[], str] | None,
        on_change: Callable[[str], None] | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._read = read
        self._on_change = on_change
        self._sleep = sleep
        self.stopped = False

    def closed(self) -> bool:
        """True when the run must stop here. Returns only once a pause is over."""
        if self.stopped or self._read is None:
            return self.stopped
        request = self._read()
        if request == PAUSE:
            self._tell("run_paused")
            while request == PAUSE:
                self._sleep(_POLL_SECONDS)
                request = self._read()
            if request != STOP:
                self._tell("run_resumed")
        self.stopped = request == STOP
        return self.stopped

    def _tell(self, event: str) -> None:
        if self._on_change is not None:
            self._on_change(event)
