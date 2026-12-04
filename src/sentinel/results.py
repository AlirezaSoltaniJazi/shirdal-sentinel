"""Result objects produced by a run."""

from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Any


class Status(StrEnum):
    """Outcome of a step or a whole card."""

    PASSED = "passed"
    FAILED = "failed"  # the page did not behave as the step expected
    ERROR = "error"  # the step could not be run at all (not compiled, bad locator...)
    SKIPPED = "skipped"  # not run: after a failure, a stop, or a skip check
    STOPPED = "stopped"  # a whole run that was stopped before it finished


@dataclass
class StepResult:
    """What happened when one step ran."""

    index: int
    step_id: str
    type: str
    text: str
    status: Status = Status.SKIPPED
    message: str = ""
    expected: str | None = None
    actual: str | None = None
    duration_ms: int = 0
    screenshot: str | None = None
    artifact: str | None = None  # file an extract step saved in the run folder
    row: int | None = None  # data row this step ran for, counted from 0
    row_label: str = ""  # that row's values, for reports
    language: str = ""  # language the step ran in, for a card checked in several
    platform: str = ""  # what the step ran on: web, api, android or ios
    healed: bool = False
    # True: a check marked ``skip_rest`` held, so the steps after it were
    # skipped on purpose. The row is then skipped, not failed.
    skip_rest: bool = False
    # True: a soft check failed. The steps after it ran all the same.
    soft: bool = False
    # True: not a step of the card. The run added it itself: the accessibility
    # scan of a card that checks accessibility while it runs. ``index`` is then
    # the step after which the page was scanned.
    auto: bool = False
    compiled_now: bool = False
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    details: list[dict[str, Any]] = field(default_factory=list)
    # For a request step: the request that was sent and the answer to it.
    exchange: dict[str, Any] | None = None
    # How long the step took to find its element, and the locator that found
    # it; None for a step that looks for none. ``element`` is the saved
    # element the step names, if it names one.
    found_ms: float | None = None
    found_with: str = ""
    element: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Plain-dict form for JSON storage and events."""
        data = asdict(self)
        data["status"] = self.status.value
        return data


@dataclass
class CardResult:
    """What happened when a card ran."""

    card_id: str
    name: str
    started_at: str = ""
    duration_ms: int = 0
    steps: list[StepResult] = field(default_factory=list)
    error: str | None = None
    browser: str = ""
    device: str = ""  # the device label the run used, in words
    environment: str = ""  # the environment whose variables the run read
    platform: str = "web"  # the card's own platform
    headless: bool = False
    video: str | None = None  # file name of the session recording, if any
    # Every recording of the run: one per language for a card checked in
    # several, each with its "language" (empty otherwise) and its "file".
    videos: list[dict[str, str]] = field(default_factory=list)
    stopped: bool = False  # stopped on request; ``error`` then says where
    resume_row: int | None = None  # data row to go on from after a stop, from 0

    @property
    def status(self) -> Status:
        """Stopped on request, failed if any step failed, error if any could not run."""
        if self.stopped:
            return Status.STOPPED
        if self.error:
            return Status.ERROR
        statuses = {step.status for step in self.steps}
        for bad in (Status.FAILED, Status.ERROR):
            if bad in statuses:
                return bad
        return Status.PASSED

    @property
    def passed(self) -> bool:
        """True when every step passed."""
        return self.status is Status.PASSED

    @property
    def input_tokens(self) -> int:
        """Input tokens spent compiling during this run."""
        return sum(step.input_tokens for step in self.steps)

    @property
    def output_tokens(self) -> int:
        """Output tokens spent compiling during this run."""
        return sum(step.output_tokens for step in self.steps)

    @property
    def cost_usd(self) -> float:
        """Money spent compiling during this run."""
        return sum(step.cost_usd for step in self.steps)

    @property
    def healed(self) -> bool:
        """True when any step only passed thanks to a fallback or a recompile."""
        return any(step.healed for step in self.steps)

    def to_dict(self) -> dict[str, Any]:
        """Plain-dict form for JSON storage and events."""
        return {
            "card_id": self.card_id,
            "name": self.name,
            "status": self.status.value,
            "started_at": self.started_at,
            "duration_ms": self.duration_ms,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "cost_usd": self.cost_usd,
            "healed": self.healed,
            "error": self.error,
            "browser": self.browser,
            "device": self.device,
            "environment": self.environment,
            "platform": self.platform,
            "headless": self.headless,
            "video": self.video,
            "videos": self.videos,
            "resume_row": self.resume_row,
            "steps": [step.to_dict() for step in self.steps],
        }
