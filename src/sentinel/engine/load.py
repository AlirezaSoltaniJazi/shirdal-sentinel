"""Load runs: an API card run again and again by many virtual users at once.

Every virtual user is a client of its own. It has its own session, so its own
cookies, and its own connection to the server, which stays open between its
requests. It runs the card's steps from the first to the last, keeping values
for the steps after them as a single run does; then it pauses for the think
time and starts again, with the next data row. How many users run at a moment
follows the stages of the run's shape. Each answer is timed, and the run ends
with a report: how fast the server answered, how often it failed, and whether
that stayed within the card's thresholds.

No browser and no AI are involved. The users are threads: a request spends
its time waiting for the server, which threads do well, up to some hundreds.
"""

import math
from array import array
import random
import threading
import time
import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Any

from pydantic import TypeAdapter

from sentinel import data_rows
from sentinel.compiler.api_rules import build_api_step
from sentinel.data_rows import Row
from sentinel.engine.api import ApiSession, execute_api, full_url
from sentinel.engine.executor import Outcome
from sentinel.engine.kept_connections import KeptConnections, secured
from sentinel.load_profile import (
    LoadLimits,
    LoadProfile,
    LoadShape,
    limit_ms,
    percent,
    span_seconds,
    think_range,
)
from sentinel.models import Card, Compiled, CompiledRequest, Step, StepType
from sentinel.results import Status
from sentinel.secrets import hide, own_columns
from sentinel.system_info import sentinel_version
from sentinel.variables import looks_secret

_COMPILED: TypeAdapter[Compiled] = TypeAdapter(Compiled)
TICK_S = 0.1  # how often the number of users is brought to what the stage asks
REPORT_S = 1.0  # how often the run says how it is going
WINDOW_S = 5  # the seconds a breakpoint run looks back over to see a break
GENERATOR_BUSY = 0.85  # share of one core above which the sender is the limit
SHOWN_ERRORS = 20  # kinds of error a report lists
EXAMPLE_LENGTH = 300  # characters of an error's example message
# How long each shape lasts when the card does not say, in seconds.
SHAPE_SECONDS: dict[LoadShape, float] = {
    LoadShape.SMOKE: 30,
    LoadShape.LOAD: 300,
    LoadShape.STRESS: 600,
    LoadShape.SPIKE: 300,
    LoadShape.SOAK: 3600,
    LoadShape.BREAKPOINT: 600,
    LoadShape.CUSTOM: 0,
}
STRESS_LEVELS = (1.0, 1.5, 2.0, 3.0)  # the users of a stress run, times the card's
SPIKE_BASE = 0.1  # the users of a spike run before and after it, times the card's
# A request that never left this computer, for want of a free connection.
_OUT_OF_CONNECTIONS = re.compile(
    r"Errno (49|99|24|55|105)\b|assign requested address|Too many open files|"
    r"No buffer space",
    re.IGNORECASE,
)
OUT_OF_CONNECTIONS = "this computer ran out of connections"
MAX_MS = 2**32 - 1  # the longest time a bucket can hold
REPORT_FORMAT = 1  # goes up when a part of a report changes its meaning
SPARE_FILES = 200  # files open beside the users' connections
LATENCIES = ("avg", "p50", "p90", "p95", "p99", "max")
LoadSink = Callable[[dict[str, Any]], None]


# ── the stages ────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Stage:
    """A part of a run: in ``seconds`` the users go evenly to ``users``."""

    name: str
    seconds: float
    users: int


def stages_of(profile: LoadProfile) -> list[Stage]:
    """The stages a run of this profile goes through, one after another.

    Within a stage the users go evenly from where the stage before left them
    to the stage's own number; a stage of no length jumps there at once.
    """
    users = profile.users
    hold = (
        span_seconds(profile.duration)
        if profile.duration is not None
        else SHAPE_SECONDS[profile.shape]
    )
    up, down = span_seconds(profile.ramp_up), span_seconds(profile.ramp_down)
    found: list[Stage]
    match profile.shape:
        case LoadShape.CUSTOM:
            found = [
                Stage(f"stage {number}", span_seconds(stage.duration), stage.users)
                for number, stage in enumerate(profile.stages, 1)
            ]
            return found
        case LoadShape.SMOKE:
            return [Stage("start", 0, 1), Stage("hold", hold, 1)]
        case LoadShape.STRESS:
            levels = [max(1, math.ceil(users * times)) for times in STRESS_LEVELS]
            part = hold / (len(levels) + 1)
            found = []
            for level in levels:
                found += [
                    Stage(f"up to {level}", up, level),
                    Stage(f"hold {level}", part, level),
                ]
            found += [
                Stage(f"back to {users}", up, users),
                Stage("recovery", part, users),
            ]
        case LoadShape.SPIKE:
            base = max(1, math.floor(users * SPIKE_BASE))
            found = [
                Stage("start", 0, base),
                Stage("before", hold * 0.3, base),
                Stage("spike", 1, users),
                Stage("peak", hold * 0.2, users),
                Stage("drop", 1, base),
                Stage("after", hold * 0.5, base),
            ]
        case LoadShape.BREAKPOINT:
            return [Stage("start", 0, 1), Stage("climb", hold, users)]
        case _:  # load and soak: up, held, down
            found = [Stage("ramp up", up, users), Stage("hold", hold, users)]
    if down > 0:
        found.append(Stage("ramp down", down, 0))
    return found


def users_at(stages: list[Stage], second: float) -> int | None:
    """How many users run at a moment of the run; None once it is over."""
    began, before = 0.0, 0
    for stage in stages:
        if second < began + stage.seconds:
            share = (second - began) / stage.seconds
            return round(before + (stage.users - before) * share)
        began += stage.seconds
        before = stage.users
    return None


def total_seconds(stages: list[Stage]) -> float:
    """How long a run of these stages lasts."""
    return sum(stage.seconds for stage in stages)


def peak_users(stages: list[Stage]) -> int:
    """The most users the stages ever ask for at once."""
    return max((stage.users for stage in stages), default=0)


# ── numbers ───────────────────────────────────────────────────────────────


def percentile(ordered: Sequence[int], share: float) -> float:
    """The value below which ``share`` percent of sorted values lie."""
    if not ordered:
        return 0.0
    rank = max(math.ceil(share / 100 * len(ordered)), 1)
    return float(ordered[min(rank, len(ordered)) - 1])


def latency(times: Iterable[int]) -> dict[str, float]:
    """The usual figures of a list of milliseconds."""
    ordered = sorted(times)
    if not ordered:
        return dict.fromkeys(("min", *LATENCIES), 0.0)
    return {
        "min": float(ordered[0]),
        "avg": round(sum(ordered) / len(ordered), 1),
        "p50": percentile(ordered, 50),
        "p90": percentile(ordered, 90),
        "p95": percentile(ordered, 95),
        "p99": percentile(ordered, 99),
        "max": float(ordered[-1]),
    }


@dataclass
class Sample:
    """One request a virtual user sent, and how it went."""

    line: str  # the request as the card writes it: ``GET /api/orders/{{order}}``
    second: int  # the second of the run its answer came in
    ms: int
    ok: bool = True
    kind: str = ""  # what went wrong, for errors of the same kind to be counted
    example: str = ""  # one message of it, with secrets hidden


class Bucket:
    """The answers to one request of the card in one second of the run.

    The times are kept as a compact array, not as one object each: an hour
    at a thousand requests a second is millions of them.
    """

    __slots__ = ("count", "failed", "ms")

    def __init__(self) -> None:
        self.count = 0
        self.failed = 0
        self.ms = array("I")

    def add(self, sample: Sample) -> None:
        """Count one answer."""
        self.count += 1
        self.failed += 0 if sample.ok else 1
        self.ms.append(min(max(sample.ms, 0), MAX_MS))

    def copy(self) -> "Bucket":
        """The bucket as it is now, for reading while the users go on."""
        twin = Bucket()
        twin.count, twin.failed, twin.ms = self.count, self.failed, array("I", self.ms)
        return twin


@dataclass
class _Error:
    kind: str
    line: str
    count: int = 0
    first_second: int = 0
    example: str = ""


class Tally:
    """Every answer of a run, counted as it comes in, by second and request,
    so a report can be made at any moment without going over each answer."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._buckets: dict[tuple[int, str], Bucket] = {}
        self._errors: dict[tuple[str, str], _Error] = {}
        self.users: dict[int, int] = {}  # second: most users running in it
        self.requests = 0
        self.failed = 0
        self.iterations = 0
        self.failed_iterations = 0

    def add(self, sample: Sample) -> None:
        """Count one request."""
        with self._lock:
            key = (sample.second, sample.line)
            if key not in self._buckets:
                self._buckets[key] = Bucket()
            self._buckets[key].add(sample)
            self.requests += 1
            if sample.ok:
                return
            self.failed += 1
            wrong = (sample.kind, sample.line)
            if wrong not in self._errors:
                self._errors[wrong] = _Error(
                    sample.kind, sample.line, 0, sample.second, sample.example
                )
            self._errors[wrong].count += 1

    def turn(self, ok: bool) -> None:
        """Count one pass of a user through the card."""
        with self._lock:
            self.iterations += 1
            self.failed_iterations += 0 if ok else 1

    def running(self, second: int, users: int) -> None:
        """Note how many users ran in a second."""
        with self._lock:
            self.users[second] = max(self.users.get(second, 0), users)

    def select(
        self, line: str | None = None, start: float = 0, end: float = math.inf
    ) -> list[Bucket]:
        """The answers of a request (every one for None) between two seconds."""
        with self._lock:
            return [
                bucket.copy()
                for (second, own), bucket in self._buckets.items()
                if (line is None or own == line) and start <= second < end
            ]

    def errors(self) -> list[dict[str, Any]]:
        """The errors, one entry per kind and request, most frequent first."""
        with self._lock:
            found = sorted(
                self._errors.values(),
                key=lambda error: (-error.count, error.first_second),
            )
            return [asdict(error) for error in found]

    def timeline(self) -> list[dict[str, Any]]:
        """The run second by second: users, requests, failures and times."""
        with self._lock:
            by_second: dict[int, list[Bucket]] = {}
            for (second, _), bucket in self._buckets.items():
                by_second.setdefault(second, []).append(bucket.copy())
            users = dict(self.users)
        last = max([*by_second, *users], default=-1)
        rows = []
        for second in range(last + 1):
            numbers = figures(by_second.get(second, []), 1)
            rows.append(
                {
                    "second": second,
                    "users": users.get(second, 0),
                    "requests": numbers["requests"],
                    "failed": numbers["failed"],
                    "p50": numbers["latency"]["p50"],
                    "p95": numbers["latency"]["p95"],
                    "p99": numbers["latency"]["p99"],
                }
            )
        return rows


def figures(buckets: list[Bucket], seconds: float) -> dict[str, Any]:
    """Count, failures, rate and times of some answers over some seconds."""
    count = sum(bucket.count for bucket in buckets)
    failed = sum(bucket.failed for bucket in buckets)
    times = array("I")
    for bucket in buckets:
        times.extend(bucket.ms)
    return {
        "requests": count,
        "failed": failed,
        "error_rate": round(failed / count * 100, 2) if count else 0.0,
        "rps": round(count / seconds, 2) if seconds > 0 else 0.0,
        "latency": latency(times),
    }


def judge(
    limits: LoadLimits, numbers: dict[str, Any], scope: str = ""
) -> list[dict[str, Any]]:
    """Each limit that is set, with what the run measured and whether it held."""
    verdicts = []
    for name, limit in limits.named().items():
        if name in LATENCIES:
            wanted, actual = limit_ms(limit), numbers["latency"][name]
            holds, unit = actual <= wanted, "ms"
        elif name == "errors":
            wanted, actual = percent(limit), numbers["error_rate"]
            holds, unit = actual <= wanted, "%"
        else:  # rps: the fewest requests a second
            wanted, actual = float(limit), numbers["rps"]
            holds, unit = actual >= wanted, "rps"
        verdicts.append(
            {
                "scope": scope,
                "name": name,
                "limit": wanted,
                "actual": actual,
                "unit": unit,
                "passed": holds,
            }
        )
    return verdicts


# ── the card as a virtual user runs it ────────────────────────────────────


@dataclass(frozen=True)
class _Prepared:
    """A step of the card, compiled once for every user and every turn."""

    step: Step
    compiled: Compiled
    line: str  # for a request: how a report names it
    columns: tuple[str, ...]  # the data columns the step uses


def load_problems(card: Card) -> list[str]:
    """Why a card cannot be run as a load test; empty when it can."""
    if card.load is None:
        return ["The card has no load settings: add a 'load:' part to it."]
    found = []
    for index, step in enumerate(card.steps, 1):
        if not step.is_api() and not _is_wait(step):
            found.append(
                f"Step {index} runs in a browser or an app: a load run sends "
                "requests only, and checks their answers."
            )
    if not any(step.type is StepType.REQUEST for step in card.steps):
        found.append("The card sends no request: a load run needs one.")
    limits = [card.load.thresholds, *card.load.requests.values()]
    if card.load.shape is LoadShape.BREAKPOINT and not any(
        name != "rps" for limit in limits for name in limit.named()
    ):
        found.append(
            "A breakpoint run looks for the moment a threshold on times or "
            "errors breaks: give the card's load settings one. A lowest rate "
            "(rps) does not count, since the climb starts with one user."
        )
    return found


def _is_wait(step: Step) -> bool:
    return step.type is StepType.ACTION and step.options.get("verb") == "wait"


def prepare(card: Card) -> list[_Prepared]:
    """The card's steps compiled for a load run.

    Raises:
        ValueError: When a step is not written out well enough to run.
    """
    prepared = []
    for index, step in enumerate(card.steps, 1):
        try:
            compiled = build_api_step(step)
        except ValueError as error:
            raise ValueError(f"Step {index}: {str(error).splitlines()[0]}") from error
        line = ""
        if isinstance(compiled, CompiledRequest):
            line = f"{compiled.method} {compiled.url}"
        raw = " ".join([step.text, compiled.model_dump_json()])
        prepared.append(
            _Prepared(step, compiled, line, tuple(data_rows.placeholders(raw)))
        )
    return prepared


def request_lines(card: Card) -> list[str]:
    """How a load report names each request of the card, in order."""
    try:
        return list(dict.fromkeys(item.line for item in prepare(card) if item.line))
    except ValueError:
        return []


def _filled(compiled: Compiled, values: dict[str, str]) -> Compiled:
    if not values:
        return compiled
    return _COMPILED.validate_python(
        data_rows.render(compiled.model_dump(mode="json"), values)
    )


class _User(threading.Thread):
    """One virtual user: runs the card again and again until it is told to stop."""

    def __init__(self, run: "LoadRun", number: int) -> None:
        super().__init__(name=f"load-user-{number}", daemon=True)
        self._run = run
        self._number = number
        self.halt = threading.Event()
        self._kept = KeptConnections(run.secured)
        self._session = ApiSession(self._kept)
        self._random = random.Random(number)  # nosec B311 - pacing, not secrets
        # What an error message must not show: the card's secrets, and in a
        # turn the values it kept that are secrets. Made anew for each turn,
        # so it does not grow with every turn of a long run.
        self._hidden: dict[str, str] = dict(run.secrets)

    def run(self) -> None:
        try:
            self._turns()
        finally:
            self._session.close()
            self._run.add_resent(self._kept.resent)

    def _turns(self) -> None:
        while not self.halt.is_set() and not self._run.over.is_set():
            self._turn(self._run.next_row(self._random))
            low, high = self._run.think
            pause = self._random.uniform(low, high) if high > low else low
            if pause > 0:
                self.halt.wait(pause)

    def _turn(self, row: Row | None) -> None:
        """One pass through the card's steps, with one data row."""
        saved: dict[str, str] = {}
        own = data_rows.values_of(row) if row else {}
        self._hidden = dict(self._run.secrets)
        pending: Sample | None = None
        ok = True
        for prepared in self._run.prepared:
            if self.halt.is_set() or self._run.over.is_set():
                # The checks of the last request were not done: whether it
                # was right is not known, so it is not counted either way.
                return
            asked = [name for name in prepared.columns if name not in saved]
            if row and data_rows.blank(row, asked):
                continue  # this row has nothing for the step: it is left out
            values = {**own, **self._run.variables, **self._run.secrets, **saved}
            compiled = _filled(prepared.compiled, values)
            if isinstance(compiled, CompiledRequest):
                self._commit(pending)
                pending, outcome = self._request(prepared, compiled, values)
            else:
                outcome = execute_api(
                    self._session, compiled, self._timeout(prepared.step)
                )
                if outcome.skip_rest:
                    break  # a skip check held: the turn is done, and went well
                if outcome.status is not Status.PASSED and pending is not None:
                    pending.ok = False
                    pending.kind = f"check failed: {prepared.step.text}"
                    pending.example = self._shown(outcome.message)
            for value in outcome.hidden:
                self._hidden.setdefault(f"kept:{value}", value)
            for name, value in outcome.saved.items():
                saved[name] = value
                if looks_secret(name):
                    self._hidden.setdefault(f"kept:{value}", value)
            if outcome.status is not Status.PASSED:
                ok = False
                if not prepared.step.is_soft():
                    break
        self._commit(pending)
        self._run.tally.turn(ok)

    def _request(
        self, prepared: _Prepared, compiled: CompiledRequest, values: dict[str, str]
    ) -> tuple[Sample, Outcome]:
        base = data_rows.render_text(self._run.card.start_url, values)
        began = time.monotonic()
        outcome = execute_api(
            self._session, compiled, self._timeout(prepared.step), base
        )
        exchange = outcome.exchange or {}
        answered = "status" in exchange
        ms = (
            int(exchange.get("ms", 0))
            if answered
            else int((time.monotonic() - began) * 1000)
        )
        sample = Sample(prepared.line, self._run.second(), ms)
        if outcome.status is not Status.PASSED:
            sample.ok = False
            sample.example = self._shown(outcome.message)
            if not answered:
                url = full_url(compiled.url, base, compiled.query)
                reason = outcome.message.removeprefix(f"Could not reach {url}: ")
                if _OUT_OF_CONNECTIONS.search(reason):
                    reason = OUT_OF_CONNECTIONS
                    self._run.out_of_connections = True
                sample.kind = f"no answer: {reason}"
            elif "expects status" in outcome.message:
                sample.kind = f"status {exchange['status']}"
            else:
                sample.kind = "a value could not be kept"
        return sample, outcome

    def _commit(self, pending: Sample | None) -> None:
        if pending is not None:
            self._run.tally.add(pending)

    def _timeout(self, step: Step) -> int:
        return int(step.timeout * 1000) if step.timeout else self._run.timeout_ms

    def _shown(self, text: str) -> str:
        shown = hide(text, self._hidden) or ""
        return (
            shown if len(shown) <= EXAMPLE_LENGTH else shown[: EXAMPLE_LENGTH - 1] + "…"
        )


def _allow_files(users: int) -> None:
    """Let this process hold a connection open for every user.

    Each is an open file, and a Mac allows a process 256 unless told more.
    """
    try:
        import resource  # pylint: disable=import-outside-toplevel
    except ImportError:
        return  # Windows has no such limit
    wanted = users + SPARE_FILES
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    if soft == resource.RLIM_INFINITY or soft >= wanted:
        return
    if hard != resource.RLIM_INFINITY:
        wanted = min(wanted, hard)
    try:
        resource.setrlimit(resource.RLIMIT_NOFILE, (wanted, hard))
    except OSError, ValueError:
        pass  # the run says so when it runs out


# ── the run ───────────────────────────────────────────────────────────────


@dataclass
class LoadOptions:
    """What a load run needs besides its card."""

    secrets: dict[str, str] = field(default_factory=dict)
    variables: dict[str, str] = field(default_factory=dict)
    timeout_ms: int = 10000
    environment: str = ""
    on_tick: LoadSink | None = None  # told how the run is going, once a second
    max_users: int = 0  # 0: as many as the card asks for


class LoadRun:
    """One load run of a card, from its first user to its report."""

    def __init__(self, card: Card, options: LoadOptions | None = None) -> None:
        problems = load_problems(card)
        if problems:
            raise ValueError(" ".join(problems))
        assert card.load is not None  # load_problems says so otherwise
        options = options or LoadOptions()
        self.card = card
        self.profile: LoadProfile = card.load
        self.stages = stages_of(self.profile)
        if options.max_users and peak_users(self.stages) > options.max_users:
            raise ValueError(
                f"This run would start {peak_users(self.stages)} users at once, "
                f"and at most {options.max_users} are allowed. Lower the users, "
                "or raise the limit (--max-users, or load.max_users in the settings)."
            )
        self.prepared = prepare(card)
        self.secrets = options.secrets
        self.variables = options.variables
        self.timeout_ms = options.timeout_ms
        self.environment = options.environment
        self.think = think_range(self.profile.think)
        self.tally = Tally()
        self.over = threading.Event()
        self.secured = secured()  # shared: reading the certificates takes a while
        self._on_tick = options.on_tick
        self._rows = [own_columns(row, card) for row in card.data]
        self._row_lock = threading.Lock()
        self._next_row = 0
        self._started = 0.0
        self._why = ""
        self._broke: dict[str, Any] | None = None
        self._cpu: list[float] = []
        self._ended = 0.0  # when the load stopped, before the last answers came
        self.out_of_connections = False  # this computer had no connection left
        self.resent = 0  # requests sent again, since their connection was dropped

    # what the users ask of the run

    def second(self) -> int:
        """The second of the run it is now, counted from 0."""
        return int(time.monotonic() - self._started)

    def next_row(self, chance: random.Random) -> Row | None:
        """The data row of a user's next turn: the next one, or one at random."""
        if not self._rows:
            return None
        if self.profile.rows == "random":
            return chance.choice(self._rows)
        with self._row_lock:
            row = self._rows[self._next_row % len(self._rows)]
            self._next_row += 1
        return row

    def add_resent(self, count: int) -> None:
        """Add up what a user sent twice, once that user is done."""
        with self._row_lock:
            self.resent += count

    def stop(self, why: str = "stopped") -> None:
        """End the run now; the report shows what was done until then."""
        if not self.over.is_set():
            self._why = why
            self.over.set()

    # running

    def run(self) -> dict[str, Any]:
        """Run the card under load and return the report."""
        _allow_files(peak_users(self.stages))
        started_at = datetime.now(UTC).isoformat(timespec="seconds")
        self._started = time.monotonic()
        users: list[_User] = []
        made = 0
        last_report = 0.0
        cpu_at, wall_at = time.process_time(), time.monotonic()
        try:
            while not self.over.is_set():
                now = time.monotonic() - self._started
                wanted = users_at(self.stages, now)
                if wanted is None:
                    self.stop("finished")
                    break
                while len(users) < wanted:
                    made += 1
                    user = _User(self, made)
                    users.append(user)
                    user.start()
                while len(users) > wanted:
                    users.pop().halt.set()
                self.tally.running(int(now), len(users))
                if now - last_report >= REPORT_S:
                    cpu, wall = time.process_time(), time.monotonic()
                    self._cpu.append((cpu - cpu_at) / max(wall - wall_at, 1e-6))
                    cpu_at, wall_at = cpu, wall
                    last_report = now
                    self._watch(now, len(users))
                self.over.wait(TICK_S)
        except KeyboardInterrupt:
            self.stop("stopped")
        finally:
            self.over.set()
            # The run is as long as the load lasted: the wait below for the
            # answers still on their way is not part of it.
            self._ended = time.monotonic()
            for user in users:
                user.halt.set()
            patience = self.timeout_ms / 1000 + 1
            for user in users:
                user.join(patience)
        return self.report(started_at, self._ended - self._started)

    def _watch(self, now: float, running: int) -> None:
        """Once a second: say how it goes, and end a run that must end."""
        since = int(now) - WINDOW_S
        recent = self.tally.select(start=since)
        if self._on_tick is not None:
            numbers = figures(recent, min(WINDOW_S, max(now, 1e-6)))
            self._on_tick(
                {
                    "second": int(now),
                    "of": int(total_seconds(self.stages)),
                    "users": running,
                    "requests": self.tally.requests,
                    "failed": self.tally.failed,
                    "rps": numbers["rps"],
                    "p95": numbers["latency"]["p95"],
                }
            )
        limit = self.profile.max_errors
        if limit is not None and self.tally.failed >= limit:
            self.stop("max_errors")
            return
        if self.profile.shape is LoadShape.BREAKPOINT and now >= WINDOW_S and recent:
            self._look_for_break(since, now, running)

    def _look_for_break(self, since: int, now: float, running: int) -> None:
        """For a breakpoint run: stop at the first threshold the last seconds broke.

        A lowest rate is no sign of a break: a climb starts with one user,
        which sends few requests a second whatever the server can take.
        """
        verdicts = self._verdicts(
            lambda line: self.tally.select(line, start=since), WINDOW_S
        )
        broken = [v for v in verdicts if not v["passed"] and v["name"] != "rps"]
        if broken:
            first = broken[0]
            self._broke = {
                "users": running,
                "second": int(now),
                "rps": figures(self.tally.select(start=since), WINDOW_S)["rps"],
                "threshold": first["name"],
                "scope": first["scope"],
                "limit": first["limit"],
                "actual": first["actual"],
                "unit": first["unit"],
            }
            self.stop("breakpoint")

    def _verdicts(
        self, pick: Callable[[str | None], list[Bucket]], seconds: float
    ) -> list[dict[str, Any]]:
        verdicts = judge(self.profile.thresholds, figures(pick(None), seconds))
        for line, limits in self.profile.requests.items():
            verdicts += judge(limits, figures(pick(line), seconds), line)
        return verdicts

    # the report

    def report(self, started_at: str, seconds: float) -> dict[str, Any]:
        """What the run found, as a report shows it and a file keeps it."""
        seconds = max(seconds, 1e-6)
        overall = figures(self.tally.select(), seconds)
        answered = overall["requests"] > 0
        lines = list(dict.fromkeys(item.line for item in self.prepared if item.line))
        verdicts = self._verdicts(self.tally.select, seconds)
        warnings = self._warnings(answered, verdicts)
        errors = self.tally.errors()
        held = all(verdict["passed"] for verdict in verdicts) and answered
        if self.profile.shape is LoadShape.SMOKE:
            # A smoke run checks that the card works at all: one error fails it.
            passed = held and overall["failed"] == 0
        elif self.profile.shape is LoadShape.BREAKPOINT:
            # It passes when the server took every user without a break.
            passed = answered and self._broke is None and self._why == "finished"
            verdicts = self._breakpoint_verdicts(verdicts)
        else:
            passed = held
        cpu = self._cpu or [0.0]
        return {
            "kind": "load",
            "format": REPORT_FORMAT,
            "card_id": self.card.id,
            "name": self.card.name,
            "shape": self.profile.shape.value,
            "environment": self.environment,
            "started_at": started_at,
            "duration_s": round(seconds, 1),
            "planned_s": round(total_seconds(self.stages), 1),
            "ended": self._why or "finished",
            "passed": passed,
            "peak_users": max(self.tally.users.values(), default=0),
            "iterations": self.tally.iterations,
            "failed_iterations": self.tally.failed_iterations,
            **overall,
            "by_request": [
                {
                    "line": line,
                    **figures(self.tally.select(line), seconds),
                }
                for line in lines
            ],
            "resent": self.resent,
            "errors": errors[:SHOWN_ERRORS],
            "status_codes": _status_codes(errors),
            "timeline": self.tally.timeline(),
            "stages": self._stage_figures(seconds),
            "thresholds": verdicts,
            "breakpoint": self._broke,
            "generator": {
                "cpu_avg": round(sum(cpu) / len(cpu), 2),
                "cpu_max": round(max(cpu), 2),
                "busy": self._busy(),
            },
            "warnings": warnings,
            "profile": self.profile.model_dump(mode="json", exclude_defaults=True),
            "sentinel_version": sentinel_version(),
        }

    def _breakpoint_verdicts(
        self, verdicts: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """The thresholds of a breakpoint run as it judges them: over a few
        seconds at a time, and without a lowest rate. The one that broke has
        what was measured then; over the whole climb it may well have held."""
        broke = self._broke or {}
        found = []
        for verdict in verdicts:
            if verdict["name"] == "rps":
                continue
            here = (verdict["name"], verdict["scope"]) == (
                broke.get("threshold"),
                broke.get("scope"),
            )
            found.append(
                verdict
                | {
                    "passed": not here,
                    "actual": broke["actual"] if here else verdict["actual"],
                }
            )
        return found

    def _stage_figures(self, lasted: float) -> list[dict[str, Any]]:
        """The figures of each part, as far as the run got: a part it did not
        reach is left out, and one it ended in is as long as it was."""
        found, began = [], 0.0
        for stage in self.stages:
            if stage.seconds <= 0:
                continue
            end = min(began + stage.seconds, lasted)
            if end <= began:
                break
            some = self.tally.select(start=began, end=end)
            found.append(
                {
                    "name": stage.name,
                    "from_s": round(began, 1),
                    "to_s": round(end, 1),
                    "users": stage.users,
                    **figures(some, end - began),
                }
            )
            began += stage.seconds
        return found

    def _busy(self) -> bool:
        """True when the computer sending the load was the limit, not the server.

        The users share one Python process, which does its work on one core at
        a time. When that core was nearly always busy, the users waited for it,
        and slower answers may be the sender's, not the server's.
        """
        return (
            bool(self._cpu) and sorted(self._cpu)[len(self._cpu) // 2] >= GENERATOR_BUSY
        )

    def _warnings(self, answered: bool, verdicts: list[dict[str, Any]]) -> list[str]:
        found = []
        if self.out_of_connections:
            found.append(
                "The computer sending the load ran out of connections, so some "
                "requests never left it: those errors are its own, not the "
                "server's. Run fewer users from here, or let this computer open "
                "more files at once (ulimit -n)."
            )
        if self.resent:
            found.append(
                f"{self.resent} requests were sent a second time, since the server "
                "closed the connection as they arrived. It may close connections "
                "that wait too soon, or drop requests under this load."
            )
        if self._busy():
            found.append(
                "The computer sending the load was busy most of the run, so the "
                "times may show its limits rather than the server's. Run fewer "
                "users from here, or share the users between several computers."
            )
        if not verdicts and self.profile.shape not in (LoadShape.SMOKE,):
            found.append(
                "The card has no thresholds, so this run cannot fail on speed or "
                "errors: add some under load: thresholds."
            )
        if not answered:
            found.append("No request was answered or sent in this run.")
        known = {item.line for item in self.prepared if item.line}
        for line in self.profile.requests:
            if line not in known:
                found.append(
                    f"The thresholds for '{line}' name no request of the card "
                    f"(it has: {', '.join(sorted(known))})."
                )
        return found


def _status_codes(errors: list[dict[str, Any]]) -> dict[str, int]:
    """How many requests failed with each status, such as ``{"500": 12}``."""
    found: dict[str, int] = {}
    for error in errors:
        if error["kind"].startswith("status "):
            code = error["kind"].removeprefix("status ")
            found[code] = found.get(code, 0) + error["count"]
    return found
