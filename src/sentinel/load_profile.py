"""The load settings of an API card: how many virtual users run it at once,
for how long, and what the run must stay within to pass."""

import re
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


_SPAN_PART = re.compile(r"(\d+(?:\.\d+)?)\s*(ms|h|m|s)", re.IGNORECASE)
_SPAN_UNITS = {"ms": 0.001, "s": 1.0, "m": 60.0, "h": 3600.0}
MAX_LOAD_SECONDS = 7 * 24 * 3600  # the longest a load run can be told to last


def span_seconds(value: Any) -> float:
    """A length of time in seconds: ``500ms``, ``30s``, ``5m``, ``1h30m``, or a
    bare number of seconds.

    Raises:
        ValueError: When the text is no length of time.
    """
    if isinstance(value, bool):
        raise ValueError(f"'{value}' is not a length of time")
    if isinstance(value, (int, float)):
        seconds = float(value)
    else:
        text = str(value).strip().lower().replace(" ", "")
        try:
            seconds = float(text)
        except ValueError:
            parts = list(_SPAN_PART.finditer(text))
            if not parts or "".join(part.group(0) for part in parts) != text:
                raise ValueError(
                    f"'{value}' is not a length of time: write it as 500ms, 30s, "
                    "5m, 1h or 1h30m"
                ) from None
            seconds = sum(
                float(part.group(1)) * _SPAN_UNITS[part.group(2)] for part in parts
            )
    if seconds < 0 or seconds > MAX_LOAD_SECONDS:
        raise ValueError(f"'{value}' is not a length of time from 0 to 7 days")
    return seconds


def _span(value: Any) -> Any:
    """A length of time as it was written, once it is known to be one."""
    if value is None:
        return value
    span_seconds(value)
    return value


def percent(value: Any) -> float:
    """A share written as ``1%``, ``0.5 %`` or a bare number of percent.

    Raises:
        ValueError: When the text is no share from 0 to 100.
    """
    text = str(value).strip().rstrip("%").strip()
    try:
        share = float(text)
    except ValueError:
        raise ValueError(f"'{value}' is not a share: write it as 1%") from None
    if isinstance(value, bool) or not 0 <= share <= 100:
        raise ValueError(f"'{value}' is not a share from 0% to 100%")
    return share


class LoadShape(StrEnum):
    """How the number of virtual users changes during a load run."""

    SMOKE = "smoke"  # one user for a short while: the card works at all
    LOAD = "load"  # up to the users, held, and down again: the expected traffic
    STRESS = "stress"  # steps past the users, then back: where it breaks, recovery
    SPIKE = "spike"  # a few users, all of them at once, a few again: a burst
    SOAK = "soak"  # the users held for a long time: leaks and slow decline
    BREAKPOINT = "breakpoint"  # more and more users until a threshold breaks
    CUSTOM = "custom"  # the stages the card lists


class LoadStage(_Model):
    """A part of a load run: in ``duration`` the users go to ``users``, evenly."""

    duration: str | int | float
    users: int = Field(ge=0, le=100_000)

    @field_validator("duration")
    @classmethod
    def _is_span(cls, value: Any) -> Any:
        return _span(value)


class LoadLimits(_Model):
    """What a load run must stay within to pass.

    Times are written as ``800ms`` or ``1.5s`` (a bare number is milliseconds),
    ``errors`` as a share such as ``1%``, ``rps`` as the fewest requests a
    second the server must answer.
    """

    avg: str | int | float | None = None
    p50: str | int | float | None = None
    p90: str | int | float | None = None
    p95: str | int | float | None = None
    p99: str | int | float | None = None
    max: str | int | float | None = None
    errors: str | int | float | None = None
    rps: float | None = Field(default=None, ge=0)

    @field_validator("avg", "p50", "p90", "p95", "p99", "max")
    @classmethod
    def _is_time(cls, value: Any) -> Any:
        if value is not None:
            limit_ms(value)
        return value

    @field_validator("errors")
    @classmethod
    def _is_share(cls, value: Any) -> Any:
        if value is not None:
            percent(value)
        return value

    def named(self) -> dict[str, Any]:
        """The limits that are set, by name, in the order a report lists them."""
        return {
            name: value
            for name, value in self.model_dump().items()
            if value is not None
        }


def limit_ms(value: Any) -> float:
    """A time limit in milliseconds: ``800ms``, ``1.5s``, or a bare number of ms.

    Raises:
        ValueError: When the text is no length of time.
    """
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if value < 0:
            raise ValueError(f"'{value}' is not a length of time")
        return float(value)
    text = str(value).strip().lower()
    try:
        return float(text)
    except ValueError:
        return span_seconds(text) * 1000


class LoadProfile(_Model):
    """How an API card is run as a load test: by how many virtual users at
    once, for how long, and what the run must stay within to pass.

    Every virtual user runs the card's steps again and again, as a client of
    its own with its own cookies and kept values, until the run ends.
    """

    shape: LoadShape = LoadShape.LOAD
    users: int = Field(default=10, ge=1, le=100_000)
    # How long the users are held. None: as long as the shape usually takes.
    duration: str | int | float | None = None
    ramp_up: str | int | float = "10s"
    ramp_down: str | int | float = "0s"
    # A pause between one user's turns: ``1s``, or ``1s-3s`` for a random one.
    think: str = "0s"
    # For the custom shape: the parts of the run, one after another.
    stages: list[LoadStage] = Field(default_factory=list)
    # The data rows are shared out in turn, or picked at random.
    rows: Literal["turn", "random"] = "turn"
    thresholds: LoadLimits = Field(default_factory=LoadLimits)
    # Limits for one request alone, by its line, such as ``POST /api/login``.
    requests: dict[str, LoadLimits] = Field(default_factory=dict)
    # The run stops after this many failed requests. None: it never stops early.
    max_errors: int | None = Field(default=None, ge=1)

    @field_validator("duration", "ramp_up", "ramp_down")
    @classmethod
    def _is_span(cls, value: Any) -> Any:
        return _span(value)

    @field_validator("think")
    @classmethod
    def _is_think(cls, value: str) -> str:
        think_range(value)
        return value

    @model_validator(mode="after")
    def _stages_fit_shape(self) -> "LoadProfile":
        if self.shape is LoadShape.CUSTOM and not self.stages:
            raise ValueError("the custom shape needs a list of stages")
        if self.stages and self.shape is not LoadShape.CUSTOM:
            raise ValueError("stages are for the custom shape: write shape: custom")
        return self


def think_range(value: str) -> tuple[float, float]:
    """The shortest and longest pause of a think time: ``1s`` or ``1s-3s``.

    Raises:
        ValueError: When it is no length of time, or no range of two.
    """
    low, _, high = str(value).partition("-")
    first = span_seconds(low)
    last = span_seconds(high) if high.strip() else first
    if last < first:
        raise ValueError(f"'{value}': the longer pause comes second, as in 1s-3s")
    return first, last
