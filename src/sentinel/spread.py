"""Running cards on several devices or browsers: one after another, all at
once, or spread between them.

Three ways to run, for a set of cards and the targets they run on (Android
devices, iOS devices, browsers, and ``api`` for the API cards, which need no
device). Only the cards of the platforms of the targets run: the others are
left out, and the plan names them.

* ``sequential``: every target runs every card of its platform, one target
  after another. Nothing runs at the same time.
* ``parallel``: every target runs every card of its platform, all targets at
  the same time. The same cards, checked on each target at once.
* ``spread``: the cards are shared out between the targets of their platform,
  so each card runs once and the targets work at the same time. The longest
  card goes first, to the target that is free first: the greedy "longest
  processing time first" schedule, done while the run goes, so a card that
  takes longer than it was expected to does not hold the others back.

How long a card takes is told by ``balance``: ``time`` (the median of its
last runs; a card never run is estimated from its steps), ``steps`` (its
steps, times its data rows), or ``count`` (every card the same).
"""

import statistics
import subprocess
import sys
import threading
from collections.abc import Callable, Iterable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from queue import Empty, Queue

from sentinel.cards import CARD_SUFFIX, load_card
from sentinel.config import BROWSERS, Settings
from sentinel.engine.appium import Appium, start_server, stop_server
from sentinel.models import Card
from sentinel.platforms import DEVICES, Platform
from sentinel.programs import python_environment

SEQUENTIAL, PARALLEL, SPREAD = "sequential", "parallel", "spread"
MODES = (SEQUENTIAL, PARALLEL, SPREAD)
BY_TIME, BY_STEPS, BY_COUNT = "time", "steps", "count"
BALANCES = (BY_TIME, BY_STEPS, BY_COUNT)
# A step of a card that never ran, in seconds, when no card ran at all yet.
SECONDS_PER_STEP = 5.0
# How many of a card's last runs say how long it takes.
RUNS_TO_WEIGH = 5
# What the lines of the files that do not load as cards start with.
NOT_LOADED = "not loaded"


@dataclass(frozen=True)
class Target:
    """Where cards run: a browser, or an Android or iOS device by its id."""

    platform: Platform
    name: str

    @property
    def label(self) -> str:
        """``android:Pixel_9``, or ``api``: how a target is written on the
        command line."""
        if self.platform is Platform.API:
            return Platform.API.value
        return f"{self.platform.value}:{self.name}"


# The API cards need no device or browser: this target runs them, once.
API = Target(Platform.API, Platform.API.value)


@dataclass(frozen=True)
class Job:
    """One card to run, and how long it is expected to take, in seconds."""

    path: Path
    card_id: str
    platform: Platform
    weight: float


@dataclass
class Lane:
    """What one target runs, in order; with no target, what the settings name."""

    number: int  # from 1; it keeps the device ports of two lanes apart
    target: Target | None
    jobs: list[Job] = field(default_factory=list)

    @property
    def load(self) -> float:
        """How long the lane is expected to take, in seconds."""
        return sum(job.weight for job in self.jobs)

    @property
    def label(self) -> str:
        """What the lane's lines start with in the run's output."""
        return self.target.label if self.target else "default"


def parse_target(text: str, find: Callable[[str], Target | None]) -> Target:
    """A target from what was typed: ``firefox``, ``android:Pixel_9``,
    ``ios:SIM-1``, ``api``, or a device's name, id or serial, looked up by
    ``find``.

    Raises ValueError when nothing goes by that name.
    """
    text = text.strip()
    if text == API.label:
        return API
    platform, _, name = text.partition(":")
    if name and platform in (Platform.ANDROID.value, Platform.IOS.value):
        return Target(Platform(platform), name.strip())
    if text in BROWSERS:
        return Target(Platform.WEB, text)
    found = find(text)
    if found is None:
        raise ValueError(
            f"Nothing to run on is called '{text}': name a browser "
            f"({', '.join(sorted(BROWSERS))}), a device 'sentinel devices' lists, "
            "or api for the API cards."
        )
    return found


def cards_in(paths: list[Path]) -> tuple[list[tuple[Path, Card]], list[Path]]:
    """The cards of these files and folders, each once, and what is not a
    card that loads: a card file that does not load, or a path that is not
    there. Those still go to pytest, which says what is wrong with them."""
    files: list[Path] = []
    unloaded: list[Path] = []
    for path in paths:
        if path.is_dir():
            files += sorted(path.rglob(f"*{CARD_SUFFIX}"))
        elif path.is_file() and path.name.endswith(CARD_SUFFIX):
            files.append(path)
        else:
            # Not there, or not a card: pytest, which runs from the project's
            # folder, is given it as this command was.
            unloaded.append(path.absolute())
    cards = []
    for path in dict.fromkeys(file.resolve() for file in files):
        loaded = load_card(path)
        if loaded.card is not None:
            cards.append((path, loaded.card))
        else:
            unloaded.append(path)
    return cards, unloaded


@contextmanager
def appium_for(lanes: list[Lane], settings: Settings, mode: str) -> Iterator[None]:
    """Appium for lanes that run at once, started once before them.

    Lanes that each started Appium at the same time would race for its port;
    when the run may start it, it is started here, and stopped after.
    """
    mobile = settings.mobile
    phones = [lane for lane in lanes if lane.target and lane.target.platform in DEVICES]
    started = None
    if mode != SEQUENTIAL and len(phones) > 1 and mobile.start_appium:
        if not Appium(mobile.appium_url).ready():
            started, _ = start_server(mobile.appium_url)
    try:
        yield
    finally:
        stop_server(started)


def weights(
    cards: list[tuple[Path, Card]],
    durations: dict[str, list[float]],
    balance: str = BY_TIME,
) -> list[Job]:
    """The cards as jobs, each with how long it is expected to take.

    ``durations`` holds the seconds of each card's last runs, newest first.
    """
    if balance not in BALANCES:
        raise ValueError(f"balance is one of {', '.join(BALANCES)}, not {balance}")

    def size(card: Card) -> float:
        rows = len(card.data) or 1
        return float(max(len(card.steps), 1) * rows)

    known = {
        card.id: statistics.median(durations[card.id][:RUNS_TO_WEIGH])
        for _, card in cards
        if durations.get(card.id)
    }
    # A card that never ran is weighed by its steps, at the pace of the cards
    # that did: seconds per step over every card with runs.
    sized = sum(size(card) for _, card in cards if card.id in known)
    pace = sum(known.values()) / sized if sized else SECONDS_PER_STEP
    jobs = []
    for path, card in cards:
        if balance == BY_COUNT:
            weight = 1.0
        elif balance == BY_STEPS:
            weight = size(card)
        else:
            weight = known.get(card.id, size(card) * pace)
        jobs.append(Job(path, card.id, card.platform, weight))
    return jobs


def longest_first(jobs: Iterable[Job]) -> list[Job]:
    """The jobs, longest first; equal ones by card id, so a plan is the same
    from one run to the next."""
    return sorted(jobs, key=lambda job: (-job.weight, job.card_id))


def plan(jobs: list[Job], targets: list[Target], mode: str) -> list[Lane]:
    """The lanes of a run: which target runs which cards.

    A card runs on the targets of its platform, and a card whose platform has
    no target does not run (``left_out`` names those). For ``spread`` the plan
    is what the run does when every card takes as long as it is expected to:
    the run itself gives each card to the lane that is free first.
    """
    if mode not in MODES:
        raise ValueError(f"mode is one of {', '.join(MODES)}, not {mode}")
    lanes: list[Lane] = []
    for platform in dict.fromkeys(job.platform for job in jobs):
        mine = [job for job in jobs if job.platform is platform]
        aimed = [target for target in targets if target.platform is platform]
        if not aimed:
            continue
        group = [Lane(len(lanes) + i + 1, target) for i, target in enumerate(aimed)]
        if mode == SPREAD:
            for job in longest_first(mine):
                min(group, key=lambda lane: lane.load).jobs.append(job)
        else:
            for lane in group:
                lane.jobs = list(mine)
        lanes += group
    return [lane for lane in lanes if lane.jobs]


def left_out(jobs: list[Job], targets: list[Target]) -> list[Job]:
    """The cards of the platforms no target is of: a run leaves them out."""
    aimed = {target.platform for target in targets}
    return [job for job in jobs if job.platform not in aimed]


def expected(lanes: list[Lane], mode: str) -> float:
    """How long the run is expected to take, in seconds."""
    loads = [lane.load for lane in lanes]
    if not loads:
        return 0.0
    return sum(loads) if mode == SEQUENTIAL else max(loads)


def describe(
    lanes: list[Lane],
    mode: str,
    unloaded: Sequence[Path] = (),
    left: Sequence[Job] = (),
) -> str:
    """The plan in a few lines, for ``sentinel run --plan`` and the run's start."""
    lines = [f"{mode}: {len(lanes)} lane(s), about {_minutes(expected(lanes, mode))}"]
    for lane in lanes:
        cards = ", ".join(job.card_id for job in lane.jobs)
        lines.append(f"  {lane.label} ({_minutes(lane.load)}): {cards}")
    if left:
        cards = ", ".join(job.card_id for job in left)
        hint = (
            "; --on api runs the API cards"
            if any(job.platform is Platform.API for job in left)
            else ""
        )
        lines.append(f"  left out, nothing of their platform picked{hint}: {cards}")
    if unloaded:
        names = ", ".join(path.name for path in unloaded)
        lines.append(f"  {NOT_LOADED} (pytest says why, and the run fails): {names}")
    return "\n".join(lines)


def _minutes(seconds: float) -> str:
    if seconds < 90:
        return f"{seconds:.0f} s"
    return f"{seconds / 60:.1f} min"


def lane_flags(lane: Lane) -> list[str]:
    """What pytest is told so a lane runs on its own target."""
    flags = ["--sentinel-lane", str(lane.number)]
    if lane.target is not None and lane.target.platform is not Platform.API:
        flags += ["--sentinel-on", lane.target.label]
    return flags


Say = Callable[[str], None]


def _command(paths: list[Path], flags: list[str], lane: Lane, root: Path) -> list[str]:
    return [
        sys.executable,
        "-m",
        "pytest",
        *(str(path) for path in paths),
        *flags,
        *lane_flags(lane),
        "-p",
        "no:cacheprovider",
        "-W",
        "ignore::pytest.PytestAssertRewriteWarning",
        "--rootdir",
        str(root),
    ]


def _launch(command: list[str], root: Path, label: str, say: Say) -> int:
    """Run one pytest and say each of its lines, after the lane's label."""
    with subprocess.Popen(  # a fixed program with arguments, and no shell
        command,
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=python_environment(PYTHONUNBUFFERED="1"),
    ) as running:
        assert running.stdout is not None
        for line in running.stdout:
            say(f"[{label}] {line.rstrip()}")
        return running.wait()


Launch = Callable[[list[str], Path, str, Say], int]


def execute(
    lanes: list[Lane],
    mode: str,
    flags: list[str],
    root: Path,
    say: Say = print,
    launch: Launch = _launch,
    unloaded: Sequence[Path] = (),
) -> int:
    """Run the lanes; 0 when every card passed, else pytest's first other code.

    ``sequential`` runs one lane after another. ``parallel`` runs every lane
    at once, each with all its cards in one pytest. ``spread`` runs every lane
    at once and hands out the cards one by one, longest first, to the lane of
    their platform that is free first.

    What is ``unloaded`` goes to one pytest of its own first, on no target, so
    the run says what is wrong with it and fails, as a run of the files would.
    """
    codes: list[int] = []
    lock = threading.Lock()

    def note(code: int) -> None:
        with lock:
            codes.append(code)

    if unloaded:
        command = _command(list(unloaded), flags, Lane(0, None), root)
        note(launch(command, root, NOT_LOADED, say))

    def whole(lane: Lane) -> None:
        paths = [job.path for job in lane.jobs]
        note(launch(_command(paths, flags, lane, root), root, lane.label, say))

    if mode == SEQUENTIAL:
        for lane in lanes:
            whole(lane)
    elif mode == PARALLEL:
        _together([lambda lane=lane: whole(lane) for lane in lanes])
    else:
        _together(_pulling(lanes, flags, root, say, launch, note))
    failed = [code for code in codes if code != 0]
    return failed[0] if failed else 0


def _pulling(
    lanes: list[Lane],
    flags: list[str],
    root: Path,
    say: Say,
    launch: Launch,
    note: Callable[[int], None],
) -> list[Callable[[], None]]:
    """One worker per lane. The lanes of a platform share one queue of its
    cards, longest first; a lane with no target has its own."""
    shared: dict[Platform, Queue[Job]] = {}
    for lane in lanes:
        if lane.target is not None and lane.target.platform not in shared:
            shared[lane.target.platform] = Queue()
            group = [
                o
                for o in lanes
                if o.target and o.target.platform is lane.target.platform
            ]
            for job in longest_first(job for other in group for job in other.jobs):
                shared[lane.target.platform].put(job)

    def worker(lane: Lane, queue: Queue[Job]) -> None:
        while True:
            try:
                job = queue.get_nowait()
            except Empty:
                return
            command = _command([job.path], flags, lane, root)
            note(launch(command, root, lane.label, say))

    workers: list[Callable[[], None]] = []
    for lane in lanes:
        if lane.target is None:
            queue: Queue[Job] = Queue()
            for job in lane.jobs:
                queue.put(job)
        else:
            queue = shared[lane.target.platform]
        workers.append(lambda lane=lane, queue=queue: worker(lane, queue))
    return workers


def _together(work: list[Callable[[], None]]) -> None:
    threads = [threading.Thread(target=step, daemon=True) for step in work]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()


def _line(line: str) -> None:
    sys.stdout.write(line + "\n")
    sys.stdout.flush()


def run_on_several(
    on: list[str],
    paths: list[str],
    flags: list[str],
    settings: Settings,
    mode: str | None = None,
    balance: str | None = None,
    only_plan: bool = False,
) -> int:
    """``sentinel run --on``: the plan of the cards on these targets, said,
    then run unless ``only_plan``; what pytest would end with."""
    import pytest

    from sentinel import devices
    from sentinel.runs import RunStore

    found: list[devices.Device] = []

    def find(text: str) -> Target | None:
        if not found:
            everything = devices.list_devices(devices.find_tools())
            found.extend(d for listing in everything.values() for d in listing.devices)
        device = devices.find(found, text)
        return Target(device.platform, device.id) if device else None

    try:
        # A device named twice, by its name and by its id say, runs once.
        targets = list(dict.fromkeys(parse_target(text, find) for text in on))
    except ValueError as error:
        sys.stderr.write(f"{error}\n")
        return 2
    mode = mode or PARALLEL
    cards, unloaded = cards_in([Path(path) for path in paths])
    durations: dict[str, list[float]] = {}
    for record in RunStore(settings.db_path).recent(limit=2000):
        durations.setdefault(record.card_id, []).append(record.duration_ms / 1000)
    jobs = weights(cards, durations, balance or BY_TIME)
    lanes = plan(jobs, targets, mode)
    sys.stdout.write(describe(lanes, mode, unloaded, left_out(jobs, targets)) + "\n")
    if only_plan:
        return 0
    if not lanes and not unloaded:
        sys.stdout.write("No cards to run.\n")
        return int(pytest.ExitCode.NO_TESTS_COLLECTED)  # as pytest says it
    with appium_for(lanes, settings, mode):
        return execute(lanes, mode, flags, settings.root, _line, unloaded=unloaded)
