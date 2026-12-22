"""Connections that stay open between the requests of one virtual user."""

import json
import socket
import sys
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest

from sentinel.engine import api, load
from sentinel.engine.api import ApiSession
from sentinel.engine.kept_connections import KeptConnections
from sentinel.engine.load import LoadRun
from sentinel.models import Card, CompiledRequest


class _Seen:
    """What the server saw."""

    def __init__(self) -> None:
        self.connections = 0
        self.requests: list[str] = []
        self.closed = threading.Semaphore(0)  # up by one for each that ended


class _Handler(BaseHTTPRequestHandler):
    """A server that keeps connections open, and closes them when asked to."""

    protocol_version = "HTTP/1.1"
    seen: _Seen

    def setup(self) -> None:
        self.seen.connections += 1
        self.answered = 0  # pylint: disable=attribute-defined-outside-init
        super().setup()

    def finish(self) -> None:
        super().finish()
        self.connection.close()
        self.seen.closed.release()

    def log_message(self, *args: Any) -> None:
        del args

    def _answer(self) -> None:
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self.seen.requests.append(f"{self.command} {self.path}")
        if self.path == "/vanish-second" and self.answered:
            # Gone without a word, on a connection that was used before.
            self.close_connection = True
            return
        self.answered += 1  # pylint: disable=attribute-defined-outside-init
        if self.path == "/old":
            self._send(302, b"over there", Location="/new")
        elif self.path == "/fail":
            self._send(500, b"broken")
        elif self.path == "/nothing":
            self._send(204, b"")
        elif self.path == "/last":
            self._send(200, b"last", Connection="close")
        elif self.path == "/chunks":
            self.send_response(200)
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            self.wfile.write(b"3\r\nabc\r\n2\r\nde\r\n0\r\n\r\n")
        elif self.path == "/slow-body":
            self.send_response(200)
            self.send_header("Content-Length", "4")
            self.end_headers()
            self.wfile.write(b"ab")
            threading.Event().wait(0.6)
            self.wfile.write(b"cd")
        elif self.path == "/early":
            self.wfile.write(b"HTTP/1.1 103 Early Hints\r\n\r\n")
            threading.Event().wait(0.1)
            self._send(200, b"the answer to early")
        elif self.path == "/hang-up":
            self._send(200, b"bye")
            self.close_connection = True  # said nothing about it
        else:
            said = {"body": body.decode(), "cookie": self.headers.get("Cookie")}
            self._send(200, json.dumps(said).encode(), **{"Set-Cookie": "sid=1"})

    do_GET = do_POST = do_HEAD = _answer

    def _send(self, status: int, body: bytes, **headers: str) -> None:
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(name, value)
        if status != 204:
            self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)


@pytest.fixture(name="server")
def _server() -> Iterator[tuple[str, _Seen]]:
    seen = _Seen()
    handler = type("Handler", (_Handler,), {"seen": seen})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}", seen
    server.shutdown()
    server.server_close()


@pytest.fixture(name="session")
def _session() -> Iterator[ApiSession]:
    session = ApiSession(KeptConnections())
    yield session
    session.close()


def _ask(
    session: ApiSession, base: str, path: str, timeout: int = 10_000, **fields: Any
) -> api.Answer:
    sent = session.send(CompiledRequest(url=path, **fields), timeout, base)
    assert sent.answer is not None, sent.problem
    return sent.answer


def test_one_connection_carries_every_kind_of_answer(
    server: tuple[str, _Seen], session: ApiSession
) -> None:
    base, seen = server
    assert json.loads(_ask(session, base, "/").body)["cookie"] is None
    posted = json.loads(_ask(session, base, "/", method="POST", body={"a": 1}).body)
    assert posted == {"body": '{"a": 1}', "cookie": "sid=1"}
    assert _ask(session, base, "/fail").status == 500
    assert _ask(session, base, "/nothing").status == 204
    assert _ask(session, base, "/", method="HEAD").body == ""
    assert _ask(session, base, "/chunks").body == "abcde"
    moved = _ask(session, base, "/old")
    assert moved.status == 200 and moved.url == f"{base}/new"
    assert _ask(session, base, "/old", redirects=False).status == 302
    assert _ask(session, base, "/").status == 200
    assert seen.connections == 1


def test_a_plain_session_opens_one_for_each_request(server: tuple[str, _Seen]) -> None:
    base, seen = server
    session = ApiSession()
    _ask(session, base, "/")
    _ask(session, base, "/")
    session.close()
    assert seen.connections == 2


def test_a_connection_the_server_ends_is_replaced(
    server: tuple[str, _Seen], session: ApiSession
) -> None:
    base, seen = server
    assert _ask(session, base, "/last").body == "last"
    assert _ask(session, base, "/hang-up").body == "bye"
    assert seen.connections == 2
    assert seen.closed.acquire(timeout=5) and seen.closed.acquire(timeout=5)
    # Closed while it waited: a request that must not go twice goes once.
    assert _ask(session, base, "/", method="POST", body="x").status == 200
    assert seen.requests == ["GET /last", "GET /hang-up", "POST /"]


def test_a_request_lost_on_an_old_connection_is_sent_again_when_that_is_safe(
    server: tuple[str, _Seen], session: ApiSession
) -> None:
    base, seen = server
    _ask(session, base, "/")
    assert _ask(session, base, "/vanish-second").status == 200
    assert seen.requests.count("GET /vanish-second") == 2 and seen.connections == 2
    order = CompiledRequest(method="POST", url="/vanish-second", body="x")
    lost = session.send(order, 10_000, base)
    assert lost.answer is None and lost.problem
    assert seen.requests.count("POST /vanish-second") == 1  # not ordered twice
    assert _ask(session, base, "/").status == 200


def test_what_was_not_read_is_not_taken_for_the_next_answer(
    server: tuple[str, _Seen], session: ApiSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    base, seen = server
    with monkeypatch.context() as patch:
        patch.setattr(api, "MAX_BODY", 2)
        assert _ask(session, base, "/fail").cut
        assert _ask(session, base, "/chunks").body == "ab"
    assert _ask(session, base, "/slow-body", timeout=200).body == ""
    assert json.loads(_ask(session, base, "/").body)["body"] == ""
    assert seen.connections == 4


def test_an_answer_that_is_only_announced_is_not_the_answer(
    server: tuple[str, _Seen], session: ApiSession
) -> None:
    base, seen = server
    _ask(session, base, "/early")
    assert "early" not in _ask(session, base, "/").body
    assert seen.connections == 2


def test_each_request_waits_as_long_as_it_says(
    server: tuple[str, _Seen], session: ApiSession
) -> None:
    base, _ = server
    _ask(session, base, "/", timeout=200)
    assert _ask(session, base, "/slow-body").body == "abcd"


def test_a_server_that_is_not_there(session: ApiSession) -> None:
    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{taken.getsockname()[1]}/"
    sent = session.send(CompiledRequest(url=url), 5000)  # nobody is there now
    assert sent.answer is None and sent.problem


def _load(base: str, path: str) -> dict[str, Any]:
    card = Card.model_validate(
        {
            "id": "kept",
            "name": "Kept",
            "start_url": base,
            "steps": [{"type": "request", "text": "Ask", "options": {"url": path}}],
            "load": {"users": 3, "duration": "1s", "ramp_up": "0s", "think": "10ms"},
        }
    )
    return LoadRun(card).run()


def test_each_virtual_user_has_one_connection_and_closes_it(
    server: tuple[str, _Seen],
) -> None:
    base, seen = server
    report = _load(base, "/")
    assert report["passed"] and report["requests"] > 10 and not report["failed"]
    assert seen.connections == 3
    assert all(seen.closed.acquire(timeout=5) for _ in range(3))
    assert report["resent"] == 0 and not any("sent a" in w for w in report["warnings"])


def test_a_load_run_says_what_it_sent_twice(server: tuple[str, _Seen]) -> None:
    base, _ = server
    report = _load(base, "/vanish-second")
    assert report["resent"] > 0 and not report["failed"]
    said = f"{report['resent']} requests were sent a second time"
    assert any(said in warning for warning in report["warnings"])


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no such limit")
def test_a_run_may_open_a_connection_for_every_user() -> None:
    import resource  # pylint: disable=import-outside-toplevel

    before = resource.getrlimit(resource.RLIMIT_NOFILE)
    try:
        resource.setrlimit(resource.RLIMIT_NOFILE, (256, before[1]))
        load._allow_files(20)  # pylint: disable=protected-access
        assert resource.getrlimit(resource.RLIMIT_NOFILE)[0] == 256
        load._allow_files(500)  # pylint: disable=protected-access
        assert resource.getrlimit(resource.RLIMIT_NOFILE)[0] == 500 + load.SPARE_FILES
    finally:
        resource.setrlimit(resource.RLIMIT_NOFILE, before)
