"""Reading the report of a load run back from its file.

The file can come from another computer or from someone's editor, and the pages
and files made of a report count on every part of it. So it is checked once,
here, and a report that is read is one that can be shown.
"""

import json
import re
from datetime import UTC, datetime
from typing import Annotated, Any

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, ValidationError

_HALF = re.compile(r"\\ud[89a-f]", re.I)  # the mark of a character in two halves
_Number = Annotated[float, Field(ge=0, le=1e15, allow_inf_nan=False)]
_Change = Annotated[float, Field(ge=-1e15, le=1e15, allow_inf_nan=False)]
_Count = Annotated[int, Field(ge=0, le=10**15)]
_Second = Annotated[float, Field(ge=0, le=1e7, allow_inf_nan=False)]


def moment(stamp: str) -> datetime:
    """When a run started, to put runs in order.

    Raises:
        ValueError: When it is no time.
    """
    found = datetime.fromisoformat(stamp)
    return found if found.tzinfo else found.replace(tzinfo=UTC)


def _is_time(stamp: str) -> str:
    moment(stamp)
    return stamp


class _Part(BaseModel):
    model_config = ConfigDict(strict=True, extra="allow")


class _Latency(_Part):
    min: _Number
    avg: _Number
    p50: _Number
    p90: _Number
    p95: _Number
    p99: _Number
    max: _Number


class _Figures(_Part):
    requests: _Count
    failed: _Count
    error_rate: _Number
    rps: _Number
    latency: _Latency


class _Request(_Figures):
    line: str


class _Stage(_Figures):
    name: str
    from_s: _Second
    to_s: _Second


class _Row(_Part):
    second: Annotated[int, Field(ge=0, le=10**7)]
    users: _Count
    requests: _Number
    failed: _Number
    p50: _Number
    p95: _Number
    p99: _Number


class _Verdict(_Part):
    scope: str
    name: str
    unit: str
    limit: _Number
    actual: _Number
    passed: bool


class _Error(_Part):
    kind: str
    line: str
    example: str
    count: _Count
    first_second: _Second


class _Break(_Part):
    users: _Count
    second: _Second
    rps: _Number
    threshold: str
    scope: str
    limit: _Number
    actual: _Number
    unit: str


class _Difference(_Part):
    scope: str
    name: Annotated[str, Field(pattern="^(avg|p50|p90|p95|p99|errors|rps|users)$")]
    unit: str
    before: _Number
    after: _Number
    percent: _Change | None
    verdict: Annotated[str, Field(pattern="^(worse|better|same)$")]
    decides: bool


class _Comparison(_Part):
    started_at: Annotated[str, AfterValidator(_is_time)]
    tolerance: _Number
    changes: list[_Difference]
    unlike: list[Annotated[str, Field(pattern="^(shape|environment|peak_users)$")]]
    worse: bool


class _Report(_Figures):
    run_id: str = ""
    card_id: str
    name: str
    shape: str
    environment: str | None = None
    started_at: Annotated[str, AfterValidator(_is_time)]
    duration_s: _Second
    ended: str
    passed: bool
    peak_users: _Count
    by_request: list[_Request]
    errors: list[_Error]
    timeline: list[_Row]
    stages: list[_Stage]
    thresholds: list[_Verdict]
    warnings: list[str]
    sentinel_version: str
    breakpoint: _Break | None = None
    comparison: _Comparison | None = None


def _whole(value: Any) -> Any:
    """The same with ``�`` for half a character, which no page can show."""
    if isinstance(value, str):
        return value.encode("utf-16", "surrogatepass").decode("utf-16", "replace")
    if isinstance(value, list):
        return [_whole(item) for item in value]
    if isinstance(value, dict):
        return {_whole(key): _whole(item) for key, item in value.items()}
    return value


def read_report(text: str) -> dict[str, Any]:
    """A report from the text of its file.

    Raises:
        ValueError: When it is not the report of a load run, or a part of it is
            missing or makes no sense. It says which.
    """
    try:
        report = json.loads(text)
        if _HALF.search(text):
            report = _whole(report)
        _Report.model_validate(report)
    except ValidationError as error:
        first = error.errors()[0]
        where = ".".join(str(piece) for piece in first["loc"])
        raise ValueError(
            f"{where}: {first['msg']}" if where else first["msg"]
        ) from error
    except RecursionError as error:
        raise ValueError("it is nested too deeply") from error
    found: dict[str, Any] = report
    return found
