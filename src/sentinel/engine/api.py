"""The API side of a run: sends requests, keeps the last answer and checks it.

No browser and no AI are involved. One session lasts for one card and keeps
cookies between its requests, as a client of the API would.
"""

import json
import re
import time
import zlib
from dataclasses import dataclass, field
from http.client import HTTPException
from http.cookiejar import CookieJar
from typing import Any
from urllib.error import HTTPError
from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit
from urllib.request import (
    HTTPCookieProcessor,
    HTTPRedirectHandler,
    Request,
    build_opener,
)

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError
from jsonschema.validators import validator_for

from sentinel.engine.driver import wait_seconds
from sentinel.engine.executor import Outcome, compare, skip_or_go_on
from sentinel.engine.kept_connections import KeptConnections
from sentinel.models import (
    AnswerPart,
    Compiled,
    CompiledAction,
    CompiledAnswer,
    CompiledRequest,
    Match,
    Verb,
)
from sentinel.results import Status
from sentinel.tokens import HIDDEN_HEADERS, MASK, secret_values
from sentinel.system_info import sentinel_version

MAX_BODY = 5_000_000  # bytes of an answer that are read
SHOWN_BODY = 20_000  # characters of a body that are kept in a report
PLACES = "status, time, size, url, header.<name>, cookie.<name>, body or body.<field>"
SHOWN_DIFFERENCES = 5  # how many ways a body differs from its schema are listed
_PLACE = re.compile(
    r"^(status|time|size|url|header|cookie|body)\b\.?(.*)$", re.IGNORECASE
)
_PATH_STEP = re.compile(r'\[(-?\d+)\]|\["([^"]*)"\]|([^.\[\]]+)')
_STATUS = re.compile(r"^(\d{3}|\dxx|any)$")
_TEXT_TYPES = ("json", "text", "xml", "html", "javascript", "urlencoded", "yaml")
ABSENT: Any = object()


@dataclass
class Answer:
    """What a server answered to one request."""

    status: int
    reason: str
    headers: list[tuple[str, str]]
    body: str
    ms: int
    url: str  # the address that answered, after redirects
    size: int = 0
    cut: bool = False  # the body was longer than what is read

    def header(self, name: str) -> str | None:
        """A header's value, whatever the case of its name; None when not sent."""
        wanted = name.strip().lower()
        found = [value for key, value in self.headers if key.lower() == wanted]
        return ", ".join(found) if found else None

    def json(self) -> Any:
        """The body read as JSON; ``ABSENT`` when it is not JSON."""
        try:
            return json.loads(self.body)
        except ValueError:
            return ABSENT


@dataclass
class Sent:
    """One request and what came of it."""

    answer: Answer | None = None
    problem: str = ""  # why no answer came
    url: str = ""
    exchange: dict[str, Any] = field(default_factory=dict)  # both sides, for reports
    hidden: list[str] = field(default_factory=list)  # values reports must not show


def _server(url: str) -> tuple[str, str, int | None]:
    """Who an address is asked of: how, which computer, and at which port."""
    parts = urlsplit(url)
    scheme = parts.scheme.lower()
    # With or without its number, the usual port is the same server.
    port = parts.port or {"http": 80, "https": 443}.get(scheme)
    return scheme, (parts.hostname or "").lower(), port


class _SameServerOnly(HTTPRedirectHandler):
    """Follows a redirect, and hands what signs a request in to nobody else.

    A server that is asked with a token can answer "ask over there". Asked
    over there with the same headers, another server would be handed the
    token. What signs a request in goes along only when the redirect leads
    to the same server; and a redirect that leaves the web is not followed.
    """

    def redirect_request(
        self, req: Request, *args: Any, **kwargs: Any
    ) -> Request | None:
        again = super().redirect_request(req, *args, **kwargs)
        if again is None:
            return None
        if urlsplit(again.full_url).scheme not in ("http", "https"):
            return None  # handed back as the answer, like any redirect not followed
        if _server(again.full_url) != _server(req.full_url):
            for kept in (again.headers, again.unredirected_hdrs):
                for name in [name for name in kept if name.lower() in HIDDEN_HEADERS]:
                    del kept[name]
        return again


class _NoRedirect(HTTPRedirectHandler):
    """Hands a redirect back as the answer."""

    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        """Follow nothing."""
        del args, kwargs


def status_problem(expected: str) -> str:
    """Why a text does not name statuses; empty when it does."""
    parts = _status_parts(expected)
    if parts and all(_STATUS.match(part) for part in parts):
        return ""
    return (
        f"'{expected}' is not a status: write a number such as 200, a group "
        "such as 2xx, several of them with commas, or any"
    )


def _status_parts(expected: str) -> list[str]:
    return [part for part in re.split(r"[,\s]+|\bor\b", expected.lower()) if part]


def status_matches(actual: int, expected: str) -> bool:
    """True when a status is one of those named: ``200``, ``2xx``, ``200, 201``."""
    for part in _status_parts(expected):
        if part == "any":
            return True
        if part.endswith("xx") and part[:1].isdigit():
            if actual // 100 == int(part[0]):
                return True
        elif part.isdigit() and int(part) == actual:
            return True
    return False


def full_url(url: str, base: str = "", query: dict[str, str] | None = None) -> str:
    """The address a request goes to.

    A path that starts with ``/`` is added to ``base``, the card's start URL.
    The query values are added to the address, replacing ones of the same name.
    """
    url = url.strip()
    if url.startswith("/") and base.strip():
        url = base.strip().rstrip("/") + url
    if query:
        parts = urlsplit(url)
        kept = [(k, v) for k, v in parse_qsl(parts.query, True) if k not in query]
        url = urlunsplit(parts._replace(query=urlencode([*kept, *query.items()])))
    # A value filled into the address can hold a space or an accent.
    return quote(url, safe="%/:=&?~#+!$,;'@()*[]")


def _payload(request: CompiledRequest) -> tuple[bytes | None, str, str]:
    """A request's body: the bytes, their content type and the text to show."""
    if request.form:
        text = urlencode(request.form)
        return text.encode(), "application/x-www-form-urlencoded", text
    body = request.body
    if body is None:
        return None, "", ""
    if isinstance(body, str):
        try:
            json.loads(body)
            kind = "application/json"
        except ValueError:
            kind = "text/plain; charset=utf-8"
        return body.encode("utf-8"), kind, body
    text = json.dumps(body, ensure_ascii=False)
    return text.encode("utf-8"), "application/json", text


def _headers(request: CompiledRequest, content_type: str) -> dict[str, str]:
    """The headers of a request: Sentinel's own, then the step's over them."""
    headers = {"Accept": "*/*", "User-Agent": f"Sentinel/{sentinel_version()}"}
    if content_type:
        headers["Content-Type"] = content_type
    for name, value in request.headers.items():
        same = [known for known in headers if known.lower() == name.strip().lower()]
        for known in same:
            del headers[known]
        headers[name.strip()] = str(value)
    return headers


def _shown_headers(pairs: Any) -> dict[str, str]:
    """Headers as a report shows them: the value of a secret one as dots."""
    shown: dict[str, str] = {}
    for name, value in pairs:
        text = MASK if name.lower() in HIDDEN_HEADERS else str(value)
        shown[name] = f"{shown[name]}, {text}" if name in shown else text
    return shown


def _shown_body(answer: Answer) -> str:
    """An answer's body as a report shows it: text only, and not all of a long one."""
    kind = (answer.header("Content-Type") or "").lower()
    if answer.body and kind and not any(word in kind for word in _TEXT_TYPES):
        return f"({answer.size} bytes of {kind.split(';')[0]})"
    return answer.body[:SHOWN_BODY]


def _unpacked(raw: bytes) -> tuple[bytes, bool]:
    """A packed body unpacked, as far as a body is read at all; and whether
    there was more. A few bytes can unpack into gigabytes: they are not
    unpacked past the limit. What is not packed after all is left as it is."""
    unpack = zlib.decompressobj(16 + zlib.MAX_WBITS)
    try:
        whole = unpack.decompress(raw, MAX_BODY + 1)
    except zlib.error:
        return raw, False
    return whole[:MAX_BODY], len(whole) > MAX_BODY


def _read(reply: Any, started: float) -> Answer:
    """Read what came back, an error status included."""
    try:
        raw = reply.read(MAX_BODY + 1) or b""
    except OSError, HTTPException, ValueError:
        raw = b""
    cut = len(raw) > MAX_BODY
    raw = raw[:MAX_BODY]
    if (reply.headers.get("Content-Encoding") or "").lower() == "gzip":
        raw, longer = _unpacked(raw)
        cut = cut or longer
    try:
        text = raw.decode(reply.headers.get_content_charset() or "utf-8", "replace")
    except LookupError:
        text = raw.decode("utf-8", "replace")
    return Answer(
        status=int(getattr(reply, "status", 0) or getattr(reply, "code", 0)),
        reason=str(getattr(reply, "reason", "") or ""),
        headers=[(str(name), str(value)) for name, value in reply.headers.items()],
        body=text,
        ms=int((time.monotonic() - started) * 1000),
        url=str(getattr(reply, "url", "") or ""),
        size=len(raw),
        cut=cut,
    )


def _why(error: Exception) -> str:
    """Why no answer came, in plain words where the reason is a known one."""
    reason = getattr(error, "reason", None) or error
    text = str(reason) or error.__class__.__name__
    if isinstance(reason, TimeoutError) or "timed out" in text:
        return "no answer came in time"
    if isinstance(reason, ConnectionRefusedError):
        return f"nothing is answering at that address. Is the server running? ({text})"
    return text


class ApiSession:
    """Sends the requests of one card and remembers the last answer.

    Each request opens a connection of its own, unless ``kept`` holds the ones
    that stay open between requests.
    """

    def __init__(self, kept: KeptConnections | None = None) -> None:
        self._jar = CookieJar()
        self._kept = kept
        self.last: Answer | None = None

    def close(self) -> None:
        """Close the connections that were kept open."""
        if self._kept is not None:
            self._kept.close()

    def cookie(self, name: str) -> str | None:
        """The value of a cookie the server set; None when there is none."""
        for cookie in self._jar:
            if cookie.name == name:
                return cookie.value
        return None

    def send(self, request: CompiledRequest, timeout_ms: int, base: str = "") -> Sent:
        """Send one request and keep its answer as the last one."""
        url = full_url(request.url, base, request.query)
        sent = Sent(url=url)
        if urlsplit(url).scheme not in ("http", "https"):
            sent.problem = (
                "the address must start with http:// or https://, or be a path "
                "such as /api/records on a card that has a start URL"
            )
            return sent
        data, content_type, shown = _payload(request)
        headers = _headers(request, content_type)
        sent.exchange = {
            "method": request.method,
            "url": url,
            "request_headers": _shown_headers(headers.items()),
            "request_body": shown[:SHOWN_BODY],
        }
        sent.hidden = secret_values(shown)
        handlers: list[Any] = [HTTPCookieProcessor(self._jar)]
        handlers.append(_SameServerOnly() if request.redirects else _NoRedirect())
        if self._kept is not None:
            handlers += self._kept.handlers()
        # Only http and https get this far: the scheme was checked above.
        asked = Request(url, data=data, headers=headers, method=request.method)
        started = time.monotonic()
        try:
            with build_opener(*handlers).open(
                asked, timeout=max(timeout_ms, 1) / 1000
            ) as reply:
                answer = _read(reply, started)
        except HTTPError as error:
            # A status of 400 or more, or a redirect that is not followed, is
            # an answer like any other.
            answer = _read(error, started)
        except (OSError, HTTPException, ValueError) as error:
            sent.problem = _why(error)
            return sent
        self.last = sent.answer = answer
        sent.hidden += secret_values(answer.body)
        sent.exchange |= {
            "status": answer.status,
            "reason": answer.reason,
            "headers": _shown_headers(answer.headers),
            "body": _shown_body(answer),
            "cut": answer.cut or len(answer.body) > SHOWN_BODY,
            "ms": answer.ms,
            "size": answer.size,
        }
        return sent


def as_text(value: Any) -> str:
    """A JSON value as the text it is compared with and kept as."""
    if isinstance(value, str):
        return value
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "null"
    return json.dumps(value, ensure_ascii=False)


def walk(data: Any, path: str) -> Any:
    """The value at a place in JSON data; ``ABSENT`` when there is none.

    A place is written ``user.name``, ``items[0].id`` or ``items.0.id``;
    ``items[-1]`` is the last item. ``items.length`` is the number of items
    of a list, and ``title.length`` the number of characters of a text.
    """
    for found in _PATH_STEP.finditer(path):
        index, quoted, key = found.groups()
        if key == "length" and isinstance(data, (list, str)):
            data = len(data)
            continue
        if index is None and isinstance(data, list) and key is not None:
            index = key if key.lstrip("-").isdigit() else None
        if index is not None:
            if not isinstance(data, list) or not -len(data) <= int(index) < len(data):
                return ABSENT
            data = data[int(index)]
            continue
        name = quoted if quoted is not None else key
        if not isinstance(data, dict) or name not in data:
            return ABSENT
        data = data[name]
    return data


def _read_body(answer: Answer, path: str) -> tuple[str | None, str]:
    if not path:
        return answer.body, ""
    data = answer.json()
    if data is ABSENT:
        return None, "the body of the answer is not JSON, so it has no fields"
    value = walk(data, path)
    if value is ABSENT:
        return None, f"the body of the answer has no field '{path}'"
    return as_text(value), ""


def read_place(session: ApiSession, place: str) -> tuple[str | None, str]:
    """The value at a place in the last answer, or None and why there is none.

    A place is ``status``, ``time`` (milliseconds), ``size`` (bytes of the
    body), ``url``, ``header.<name>``, ``cookie.<name>``, ``body`` (all of it)
    or ``body.<field>``.
    """
    answer = session.last
    if answer is None:
        return None, "no request was sent yet"
    found = _PLACE.match(place.strip())
    if not found:
        return None, f"'{place}' is not a place in an answer; use {PLACES}"
    part, rest = found.group(1).lower(), found.group(2).strip()
    if part == "body":
        return _read_body(answer, rest)
    if part in ("header", "cookie"):
        if not rest:
            return None, f"'{place}' does not say which {part}"
        value = answer.header(rest) if part == "header" else session.cookie(rest)
        return value, "" if value is not None else f"the answer has no {part} '{rest}'"
    values = {
        "status": str(answer.status),
        "time": str(answer.ms),
        "size": str(answer.size),
        "url": answer.url,
    }
    return values[part], ""


def schema_problem(schema: Any) -> str:
    """Why a mapping is not a JSON Schema; empty when it is one."""
    if not isinstance(schema, (dict, bool)):
        return "the schema must be a mapping, as a JSON Schema is"
    try:
        validator_for(schema, default=Draft202012Validator).check_schema(schema)
    except SchemaError as error:
        return f"the schema is not a JSON Schema: {error.message}"
    return ""


def _where(path: Any) -> str:
    """A place inside JSON data as a step writes it: ``records[2].title``."""
    text = ""
    for part in path:
        text += f"[{part}]" if isinstance(part, int) else f".{part}"
    return text.lstrip(".")


def differences(data: Any, schema: Any) -> list[str]:
    """Every way JSON data differs from a JSON Schema, each with its place."""
    kind = validator_for(schema, default=Draft202012Validator)
    checker = kind(schema, format_checker=kind.FORMAT_CHECKER)
    found = sorted(
        checker.iter_errors(data), key=lambda error: _where(error.absolute_path)
    )
    return [
        f"{_where(error.absolute_path) or 'the whole of it'}: {error.message}"
        for error in found
    ]


def _fits(answer: Answer, compiled: CompiledAnswer) -> tuple[bool, str]:
    """Whether a body, or one field of it, has the shape its schema describes."""
    data = answer.json()
    if data is ABSENT:
        return False, "the body of the answer is not JSON"
    if compiled.name:
        data = walk(data, compiled.name)
        if data is ABSENT:
            return False, f"the body of the answer has no field '{compiled.name}'"
    found = differences(data, compiled.json_schema or {})
    if not found:
        return True, "it fits the schema"
    more = len(found) - SHOWN_DIFFERENCES
    listed = "; ".join(found[:SHOWN_DIFFERENCES])
    return False, listed + (f"; and {more} more" if more > 0 else "")


def place_problem(place: str) -> str:
    """Why a text does not name a place in an answer; empty when it does."""
    found = _PLACE.match(place.strip())
    if found and (found.group(2).strip() or found.group(1).lower() != "header"):
        if found.group(2).strip() or found.group(1).lower() != "cookie":
            return ""
    return f"'{place}' is not a place in an answer; use {PLACES}"


def _brief(text: str, limit: int = 300) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _request(
    session: ApiSession, compiled: CompiledRequest, timeout_ms: int, base: str
) -> Outcome:
    sent = session.send(compiled, timeout_ms, base)
    outcome = Outcome(exchange=sent.exchange or None, hidden=sent.hidden)
    answer = sent.answer
    if answer is None:
        outcome.status = Status.FAILED
        outcome.message = f"Could not reach {sent.url}: {sent.problem}"
        return outcome
    line = (
        f"{compiled.method} {sent.url} answered {answer.status} "
        f"{answer.reason} in {answer.ms} ms".replace("  ", " ")
    )
    wanted = compiled.status.strip()
    if wanted:
        outcome.expected, outcome.actual = f"status {wanted}", str(answer.status)
    if not (status_matches(answer.status, wanted) if wanted else answer.status < 400):
        outcome.status = Status.FAILED
        outcome.message = f"{line}, but the step expects status {wanted or 'below 400'}"
        return outcome
    for name, place in compiled.save.items():
        value, problem = read_place(session, place)
        if value is None:
            outcome.status = Status.FAILED
            outcome.message = f"{line}, but '{name}' could not be kept: {problem}"
            return outcome
        outcome.saved[name] = value
    kept = f". Kept: {', '.join(outcome.saved)}" if outcome.saved else ""
    outcome.message = f"{line}{kept}"
    return outcome


def expectation(compiled: CompiledAnswer) -> str:
    """What a check on an answer asks for, in a few words."""
    parts = ["not"] if compiled.negate else []
    if compiled.check is AnswerPart.SCHEMA:
        what = f"body {compiled.name}" if compiled.name else "body"
        return " ".join([*parts, what, "fits the schema"])
    parts.append(compiled.check.value)
    if compiled.name and compiled.check in (AnswerPart.HEADER, AnswerPart.BODY):
        parts.append(compiled.name)
    if compiled.expected is None:
        parts.append("is there")
    else:
        parts.append(f"{compiled.match.value} '{compiled.expected}'")
    return " ".join(parts)


def _check(session: ApiSession, compiled: CompiledAnswer) -> Outcome:
    if session.last is None:
        return Outcome(
            status=Status.ERROR,
            message="There is no answer to check: put a request step before this one",
        )
    named = compiled.check in (AnswerPart.HEADER, AnswerPart.BODY) and compiled.name
    place = f"{compiled.check.value}.{compiled.name}" if named else compiled.check.value
    outcome = Outcome(expected=expectation(compiled))
    value, problem = None, ""
    if compiled.check is not AnswerPart.SCHEMA:
        value, problem = read_place(session, place)
    if compiled.check is AnswerPart.SCHEMA:
        holds, actual = _fits(session.last, compiled)
    elif value is None:
        holds, actual = False, problem
    elif compiled.expected is None:
        holds, actual = True, value
    elif compiled.check is AnswerPart.STATUS and compiled.match is Match.EQUALS:
        holds, actual = status_matches(int(value), compiled.expected), value
    else:
        holds = compare(value, compiled.expected, compiled.match, compiled.ignore_case)
        actual = value
    holds = holds != compiled.negate
    actual = _brief(actual, 900 if compiled.check is AnswerPart.SCHEMA else 300)
    if compiled.skip_rest:
        return skip_or_go_on(outcome, holds, actual)
    outcome.actual = actual
    if not holds:
        outcome.status = Status.FAILED
        outcome.message = f"Expected {outcome.expected}, but got: {actual}"
    return outcome


def execute_api(
    session: ApiSession, compiled: Compiled, timeout_ms: int, base: str = ""
) -> Outcome:
    """Run one compiled step of the API platform and report what happened.

    ``base`` is the card's start URL, for a request whose address is a path.
    """
    match compiled:
        case CompiledRequest():
            return _request(session, compiled, timeout_ms, base)
        case CompiledAnswer():
            return _check(session, compiled)
        case CompiledAction() if compiled.verb is Verb.WAIT:
            seconds = wait_seconds(compiled.value)
            time.sleep(seconds)
            return Outcome(message=f"Waited {seconds:g} s")
    return Outcome(
        status=Status.ERROR,
        message="This step works in a browser: give it the web platform "
        "(platform: web), or make it a request or a check on an answer",
    )
