"""The network log: reading what the proxy writes, filtering it, keeping it."""

import io
import json
import os
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from urllib.request import ProxyHandler, build_opener

import pytest

from sentinel import devices, network, network_addon
from sentinel.cli import main
from sentinel.network import (
    NOT_INSTALLED,
    UNTRUSTED,
    Authority,
    Exchange,
    Filter,
    Proxy,
    follow,
    parse,
    save,
    size_text,
    to_har,
)
from sentinel.network_addon import MARK
from sentinel.ui.pages.network import body_note, row_of, shown, summary

STARTED = 1796290000.25


def _line(**changed: Any) -> str:
    """One line as the proxy writes it for a request that was answered."""
    record = {
        "started": STARTED,
        "method": "POST",
        "url": "https://shop.example/api/orders?page=2&sort=new",
        "http": "HTTP/2.0",
        "client": "127.0.0.1",
        "request_headers": [["content-type", "application/json"], ["x-shop", "1"]],
        "request_body": '{"record": "Kind of Blue"}',
        "request_size": 26,
        "status": 201,
        "reason": "Created",
        "headers": [["Content-Type", "application/json; charset=utf-8"]],
        "body": '{"order": 7}',
        "size": 12,
        "ms": 48,
    } | changed
    return MARK + json.dumps(record) + "\n"


def _untrusted(host: str, at: float = STARTED) -> str:
    return MARK + json.dumps({"started": at, "untrusted": host, "error": "no"}) + "\n"


def _read(line: str) -> Exchange:
    exchange = parse(line)
    assert exchange is not None
    return exchange


class FakeProgram:
    """Stands in for the proxy: it prints fixed lines and then goes on running."""

    def __init__(self, text: str = "", ended: bool = False) -> None:
        self.stdout = io.StringIO(text)
        self.stopped = ended

    def poll(self) -> int | None:
        """Running until it was told to stop."""
        return 0 if self.stopped else None

    def wait(self, timeout: float | None = None) -> int:
        """It ends at once."""
        del timeout
        return 0

    def terminate(self) -> None:
        """Stop."""
        self.stopped = True


def fake_proxy(
    monkeypatch: pytest.MonkeyPatch, folder: Path, text: str = "", **more: Any
) -> Proxy:
    """A proxy whose program is a stand-in, with its certificate in ``folder``."""
    monkeypatch.setattr(network, "answers", lambda port, host="127.0.0.1": True)
    monkeypatch.setattr(network, "port_free", lambda port, host="127.0.0.1": True)
    started: list[Any] = []

    def opener(command: list[str], **how: Any) -> FakeProgram:
        started.append((command, how))
        return FakeProgram(text)

    proxy = Proxy(
        authority=Authority(folder), opener=opener, program="mitmdump", **more
    )
    proxy.started = started  # type: ignore[attr-defined]
    return proxy


def _wait_for(proxy: Proxy, count: int) -> list[Exchange]:
    for _ in range(300):
        if len(proxy.exchanges_after(0)) >= count:
            break
        time.sleep(0.01)
    return proxy.exchanges_after(0)


class TestLeavingWithSentinel:
    @pytest.mark.skipif(os.name == "nt", reason="the way of the other systems")
    def test_the_program_that_started_the_proxy_is_watched(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Elsewhere a program whose parent ended gets another parent. A
        # number given by name is not used there: what starts the proxy may
        # not be Sentinel itself.
        monkeypatch.setenv(network_addon.OWNER_VARIABLE, "1")
        assert network_addon.owner_pid() == os.getppid()
        assert network_addon.wait_until_gone(os.getppid() + 1)

    @pytest.mark.skipif(os.name != "nt", reason="the way of Windows")
    def test_on_windows_the_sentinel_that_named_itself_is_watched(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # There the parent is a small program that starts the proxy, and who
        # the parent is never changes: Windows says when the program ends.
        with subprocess.Popen(
            [sys.executable, "-c", "import time; time.sleep(60)"]
        ) as sentinel:
            monkeypatch.setenv(network_addon.OWNER_VARIABLE, str(sentinel.pid))
            assert network_addon.owner_pid() == sentinel.pid
            gone: list[bool] = []
            watch = threading.Thread(
                target=lambda: gone.append(network_addon.wait_until_gone(sentinel.pid))
            )
            watch.start()
            watch.join(timeout=1)
            assert watch.is_alive()
            sentinel.kill()
            watch.join(timeout=20)
            assert gone == [True]


class TestReadingALine:
    def test_a_request_and_its_answer(self) -> None:
        exchange = _read(_line())
        assert (exchange.method, exchange.status, exchange.ms) == ("POST", 201, 48)
        assert exchange.host == "shop.example"
        assert exchange.path == "/api/orders?page=2&sort=new"
        assert exchange.kind == "json"
        assert exchange.header("content-type").startswith("application/json")
        assert exchange.header("X-Shop", request=True) == "1"
        assert not exchange.failed
        assert exchange.outcome == "201"

    def test_as_one_line(self) -> None:
        text = _read(_line()).text()
        assert "POST" in text and "201" in text and "48 ms" in text
        assert "shop.example/api/orders?page=2&sort=new" in text
        assert text.endswith("12 B  48 ms")

    def test_a_request_that_got_no_answer(self) -> None:
        raw = json.loads(_line()[len(MARK) :])
        for key in ("status", "reason", "headers", "body", "size", "ms"):
            del raw[key]
        raw["error"] = "Connection refused"
        exchange = _read(MARK + json.dumps(raw))
        assert exchange.failed and exchange.outcome == "failed"
        assert "Connection refused" in exchange.text()
        assert "status" not in exchange.as_dict()

    def test_a_request_the_device_would_not_show(self) -> None:
        exchange = _read(_untrusted("pay.example"))
        assert exchange.host == "pay.example"
        assert exchange.outcome == "unread" and exchange.failed
        assert exchange.error == UNTRUSTED

    def test_what_is_known_about_the_bodies(self) -> None:
        exchange = _read(_line(body="", binary=True, request_cut=True))
        assert exchange.marks == {"binary", "request_cut"}
        note = body_note(exchange)
        assert "answer's body is not text" in note
        assert "beginning of the request's long body" in note
        assert body_note(_read(_line())) == ""

    @pytest.mark.parametrize(
        "line", ["", "Error logged during startup", MARK + "{not json", MARK + "[1]"]
    )
    def test_any_other_line_is_none(self, line: str) -> None:
        assert parse(line) is None

    def test_sizes(self) -> None:
        assert size_text(87) == "87 B"
        assert size_text(2400) == "2.4 kB"
        assert size_text(1_200_000) == "1.2 MB"


class TestFiltering:
    def _some(self) -> list[Exchange]:
        return [
            _read(_line()),
            _read(_line(method="GET", url="https://cdn.example/a.png", status=200)),
            _read(_line(method="GET", status=404, body='{"error": "no such record"}')),
            _read(_line(status=503)),
            _read(_untrusted("pay.example")),
        ]

    def _count(self, **wanted: str) -> int:
        return sum(1 for one in self._some() if Filter(**wanted).takes(one))

    def test_by_server_and_by_method(self) -> None:
        assert self._count() == 5
        assert self._count(host="SHOP") == 3
        assert self._count(host="cdn") == 1
        assert self._count(method="get") == 2

    def test_by_the_answer(self) -> None:
        assert self._count(answer="2xx") == 2
        assert self._count(answer="4xx") == 1
        assert self._count(answer="5xx") == 1
        assert self._count(answer="failed") == 3

    def test_by_words_in_the_address_and_in_what_was_said(self) -> None:
        assert self._count(words="orders page=2") == 3
        assert self._count(words="no such") == 1
        assert self._count(words="Kind of Blue") == 4
        assert self._count(words="nothing has this") == 0

    def test_what_the_page_shows(self) -> None:
        some = [_read(_line(status=200 + n)) for n in range(5)]
        numbered = [
            Exchange(**{**one.__dict__, "number": n}) for n, one in enumerate(some)
        ]
        newest = shown(numbered, Filter(), most=2)
        assert [one.number for one in newest] == [4, 3]
        row = row_of(_read(_line(status=404)))
        assert row["outcome"] == "404" and row["bad"] and row["took"] == "48 ms"
        assert row_of(_read(_untrusted("pay.example")))["took"] == ""
        assert summary([], 0) == "Nothing was read yet."
        assert summary(self._some(), 5) == "5 exchanges, 3 went wrong"
        assert summary(self._some()[:2], 5) == "2 of 5 exchanges"


class TestTheCertificate:
    def test_it_is_made_once_and_kept(self, tmp_path: Path) -> None:
        authority = Authority(tmp_path / "proxy")
        assert authority.ensure() == ""
        first = authority.certificate.read_bytes()
        assert authority.key.read_bytes().endswith(first)
        assert b"PRIVATE KEY" in authority.key.read_bytes()
        assert b"PRIVATE KEY" not in first
        if os.name != "nt":  # Windows keeps no such modes
            assert authority.key.stat().st_mode & 0o077 == 0
        assert authority.ensure() == ""
        assert authority.certificate.read_bytes() == first

    def test_it_can_sign_for_servers_and_says_whose_it_is(self, tmp_path: Path) -> None:
        from cryptography import x509

        authority = Authority(tmp_path)
        authority.ensure()
        loaded = x509.load_pem_x509_certificate(authority.certificate.read_bytes())
        basic = loaded.extensions.get_extension_for_class(x509.BasicConstraints)
        assert basic.value.ca and basic.critical
        assert network.AUTHORITY_NAME in loaded.subject.rfc4514_string()

    def test_what_the_devices_know_it_by(self, tmp_path: Path) -> None:
        authority = Authority(tmp_path)
        authority.ensure()
        name = authority.android_name()
        assert len(name) == 10 and name.endswith(".0")
        assert int(name[:8], 16) >= 0
        assert name == authority.android_name()
        assert len(authority.fingerprint()) == 32

    def test_a_folder_that_cannot_be_written_says_why(self, tmp_path: Path) -> None:
        blocked = tmp_path / "file"
        blocked.write_text("in the way")
        assert "could not be made" in Authority(blocked / "proxy").ensure()

    def test_one_per_person(self, tmp_path: Path) -> None:
        assert network.default_authority(tmp_path).folder == (
            tmp_path / ".sentinel" / "proxy"
        )


class TestTheProxy:
    def test_it_reads_numbers_and_remembers(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        text = _line() + "a line of the program's own\n" + _line(status=404)
        proxy = fake_proxy(monkeypatch, tmp_path, text)
        assert proxy.start() == ""
        read = _wait_for(proxy, 2)
        assert [(one.number, one.status) for one in read] == [(1, 201), (2, 404)]
        assert [one.number for one in proxy.exchanges_after(1)] == [2]
        assert proxy.running
        proxy.clear()
        assert proxy.exchanges_after(0) == []
        proxy.stop()
        assert not proxy.running

    def test_how_the_program_is_started(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        proxy = fake_proxy(monkeypatch, tmp_path, port=8123)
        proxy.start()
        command, how = proxy.started[0]  # type: ignore[attr-defined]
        assert command[0] == "mitmdump"
        assert command[command.index("--listen-host") + 1] == "127.0.0.1"
        assert command[command.index("--listen-port") + 1] == "8123"
        assert f"confdir={tmp_path}" in command
        assert Path(command[command.index("--scripts") + 1]).is_file()
        assert how["env"]["SENTINEL_BODY_LIMIT"] == str(network.BODY_LIMIT)
        # It is told which Sentinel it reads for, to leave when that one is gone.
        assert how["env"][network_addon.OWNER_VARIABLE] == str(os.getpid())
        # The certificate is there before the program asks for it.
        assert (tmp_path / "mitmproxy-ca.pem").is_file()
        open_one = fake_proxy(monkeypatch, tmp_path, open_to_network=True)
        assert open_one.command("mitmdump")[3] == "0.0.0.0"

    def test_an_app_that_asks_again_and_again_is_one_line_a_minute(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        text = (
            _untrusted("pay.example")
            + _untrusted("pay.example", STARTED + 5)
            + _untrusted("maps.example", STARTED + 6)
            + _untrusted("pay.example", STARTED + 70)
        )
        proxy = fake_proxy(monkeypatch, tmp_path, text)
        proxy.start()
        read = _wait_for(proxy, 3)
        assert [one.host for one in read] == [
            "pay.example",
            "maps.example",
            "pay.example",
        ]

    def test_without_the_program_it_says_how_to_get_it(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        monkeypatch.setattr(network, "find_program", lambda: None)
        proxy = Proxy(authority=Authority(tmp_path))
        assert proxy.start() == NOT_INSTALLED
        assert "shirdal-sentinel[network]" in NOT_INSTALLED
        assert not proxy.running

    def test_a_port_that_is_taken(self, tmp_path: Path) -> None:
        with socket.socket() as taken:
            taken.bind(("127.0.0.1", 0))
            taken.listen()
            port = taken.getsockname()[1]
            proxy = Proxy(port=port, authority=Authority(tmp_path), program="mitmdump")
            assert f"Port {port} is taken" in proxy.start()
        assert network.port_free(network.free_port())

    def test_a_program_that_ends_at_once_says_why(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        monkeypatch.setattr(network, "port_free", lambda port, host="127.0.0.1": True)
        ended = FakeProgram("Unknown option: --quiet\n", ended=True)
        proxy = Proxy(
            authority=Authority(tmp_path),
            opener=lambda *a, **k: ended,
            program="mitmdump",
        )
        problem = proxy.start()
        assert "stopped as soon as it was started" in problem
        assert "Unknown option: --quiet" in problem

    def test_a_program_that_cannot_be_started(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        monkeypatch.setattr(network, "port_free", lambda port, host="127.0.0.1": True)

        def broken(*args: Any, **how: Any) -> Any:
            raise OSError("no such program")

        proxy = Proxy(authority=Authority(tmp_path), opener=broken, program="mitmdump")
        assert "could not be started: no such program" in proxy.start()

    def test_following_until_the_time_is_up(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        proxy = fake_proxy(monkeypatch, tmp_path, _line() + _line(status=500))
        proxy.start()
        _wait_for(proxy, 2)
        written: list[str] = []
        kept = follow(proxy, Filter(answer="failed"), written.append, seconds=0.3)
        assert [one.status for one in kept] == [500]
        assert len(written) == 1 and "500" in written[0]


class TestKeeping:
    def test_a_run_keeps_its_log_without_its_tokens(self, tmp_path: Path) -> None:
        token = "eyJhbGciOiJIUzI1NiJ9.blue-train"
        signed_in = _read(
            _line(
                request_headers=[["authorization", f"Bearer {token}"], ["x-shop", "1"]],
                headers=[["set-cookie", "session=abc123"]],
                body=json.dumps({"refresh_token": token}),
            )
        )
        # Saved by hand, the log is whole: the person asked for it.
        whole = tmp_path / "whole.har"
        assert network.save([signed_in], whole) == 1
        assert token in whole.read_text(encoding="utf-8")
        # Kept with a run, where others read it, it has no tokens.
        kept = tmp_path / "run.har"
        assert network.save([signed_in], kept, tokens=False) == 1
        written = kept.read_text(encoding="utf-8")
        assert token not in written and "abc123" not in written
        assert '"x-shop"' in written and "••••••" in written

    def test_a_har_file_that_other_tools_open(self) -> None:
        har = to_har([_read(_line()), _read(_untrusted("pay.example"))], "1.2.3")
        log = har["log"]
        assert log["version"] == "1.2" and log["creator"]["version"] == "1.2.3"
        entry = log["entries"][0]
        assert entry["request"]["method"] == "POST"
        assert entry["request"]["queryString"] == [
            {"name": "page", "value": "2"},
            {"name": "sort", "value": "new"},
        ]
        assert entry["request"]["postData"]["text"] == '{"record": "Kind of Blue"}'
        assert entry["response"]["status"] == 201
        assert entry["response"]["content"]["text"] == '{"order": 7}'
        assert entry["time"] == 48
        assert entry["startedDateTime"].startswith("2026-")
        unread = log["entries"][1]
        assert unread["response"]["status"] == 0
        assert unread["response"]["_error"] == UNTRUSTED
        assert "untrusted" in unread["comment"]

    def test_saved_without_what_must_stay_out(self, tmp_path: Path) -> None:
        path = tmp_path / "run" / "network.har"
        secret = _line(request_body='{"password": "hunter2"}')
        count = save([_read(secret)], path, lambda text: text.replace("hunter2", "***"))
        assert count == 1
        text = path.read_text(encoding="utf-8")
        assert "hunter2" not in text and "***" in text
        assert json.loads(text)["log"]["entries"]


def _message(body: bytes, kind: str = "", text: str | None = None) -> Any:
    headers = _Headers([("content-type", kind)] if kind else [])
    return SimpleNamespace(
        raw_content=body,
        headers=headers,
        get_text=lambda strict=False: text if text is not None else body.decode(),
    )


class _Headers(list):  # type: ignore[type-arg]
    """Headers as the proxy hands them over: many values under one name."""

    def get(self, name: str, default: str = "") -> str:
        """The first value of a header."""
        return next((value for key, value in self if key == name), default)

    def items(self, multi: bool = False) -> list[tuple[str, str]]:
        """Every header with its value."""
        del multi
        return list(self)


class TestWhatTheProxyLoads:
    def test_bodies_that_are_text_and_bodies_that_are_not(self) -> None:
        body = network_addon._body  # pylint: disable=protected-access
        assert body(_message(b"")) == ("", False, False)
        assert body(_message(b'{"a": 1}', "application/json")) == (
            '{"a": 1}',
            False,
            False,
        )
        assert body(_message(b"\x89PNG", "image/png")) == ("", False, True)
        assert body(_message(b"plain words")) == ("plain words", False, False)
        assert body(_message(b"\xff\xfe\x00")) == ("", False, True)

    def test_a_long_body_is_cut(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(network_addon, "BODY_LIMIT", 5)
        body = network_addon._body  # pylint: disable=protected-access
        assert body(_message(b"1234567890", "text/plain")) == ("12345", True, False)

    def test_what_it_writes_is_what_sentinel_reads(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        asked = _message(b'{"record": 1}', "application/json")
        asked.timestamp_start = STARTED
        asked.method, asked.http_version = "PUT", "HTTP/1.1"
        asked.pretty_url = "http://shop.example/api/records/1"
        answer = _message(b"saved", "text/plain")
        answer.status_code, answer.reason = 200, "OK"
        answer.timestamp_end, answer.timestamp_start = STARTED + 0.031, STARTED
        flow = SimpleNamespace(
            request=asked,
            response=answer,
            error=None,
            client_conn=SimpleNamespace(peername=("192.168.1.40", 51000)),
        )
        network_addon.response(flow)
        exchange = _read(capsys.readouterr().out)
        assert (exchange.method, exchange.status, exchange.ms) == ("PUT", 200, 31)
        assert exchange.body == "saved" and exchange.client == "192.168.1.40"
        assert exchange.request_body == '{"record": 1}'

        flow.response, flow.error = None, "the server hung up"
        network_addon.error(flow)
        failed = _read(capsys.readouterr().out)
        assert failed.failed and failed.error == "the server hung up"

    def test_a_device_that_refuses_the_certificate(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        client = SimpleNamespace(sni="pay.example", peername=("127.0.0.1", 5))
        data = SimpleNamespace(
            context=SimpleNamespace(
                client=client, server=SimpleNamespace(address=None)
            ),
            conn=SimpleNamespace(error="unknown ca"),
        )
        network_addon.tls_failed_client(data)
        exchange = _read(capsys.readouterr().out)
        assert exchange.host == "pay.example" and "untrusted" in exchange.marks


class _Shop(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # pylint: disable=invalid-name
        """Answer every request with a small piece of JSON."""
        body = b'{"records": 3}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(
        self, format: str, *args: Any
    ) -> None:  # pylint: disable=redefined-builtin
        """Say nothing."""


@pytest.mark.skipif(network.find_program() is None, reason="mitmproxy is not installed")
class TestTheRealProxy:
    def test_a_request_through_it_is_read(self, tmp_path: Path) -> None:
        shop = ThreadingHTTPServer(("127.0.0.1", 0), _Shop)
        threading.Thread(target=shop.serve_forever, daemon=True).start()
        proxy = Proxy(port=network.free_port(), authority=Authority(tmp_path))
        try:
            assert proxy.start() == ""
            through = build_opener(
                ProxyHandler({"http": f"http://127.0.0.1:{proxy.port}"})
            )
            address = f"http://127.0.0.1:{shop.server_port}/api/records?genre=jazz"
            with through.open(address, timeout=20) as reply:
                assert reply.read() == b'{"records": 3}'
            read = _wait_for(proxy, 1)
            assert len(read) == 1
            assert (read[0].method, read[0].status) == ("GET", 200)
            assert read[0].path == "/api/records?genre=jazz"
            assert read[0].body == '{"records": 3}' and read[0].kind == "json"
        finally:
            proxy.stop()
            shop.shutdown()
        assert not proxy.running


class TestTheCommand:
    def test_a_device_that_is_not_running(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.setattr(devices, "list_devices", lambda tools: {})
        assert main(["network", "Pixel 9"]) == 2
        assert "'Pixel 9' is not running" in capsys.readouterr().err

    def test_without_the_program_it_says_how_to_get_it(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.setattr(network, "find_program", lambda: None)
        assert main(["network", "--port", "8123"]) == 1
        assert "mitmproxy" in capsys.readouterr().err

    def test_reading_until_the_time_is_up(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        tmp_path: Path,
    ) -> None:
        made = fake_proxy(monkeypatch, tmp_path, _line() + _line(status=500))
        monkeypatch.setattr(network, "Proxy", lambda **how: made)
        saved = tmp_path / "kept.har"
        code = main(["network", "--failed", "--seconds", "0.5", "--save", str(saved)])
        assert code == 0
        said = capsys.readouterr()
        assert "500" in said.out and "201" not in said.out
        assert "The proxy reads at 127.0.0.1:" in said.err
        assert len(json.loads(saved.read_text())["log"]["entries"]) == 1
        assert not made.running


class TestLeavingWithSentinelAtTheEdges:
    def test_a_name_that_is_no_number_is_not_used(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        for odd in ("", "sentinel", "-1", "12 34", "1.5"):
            monkeypatch.setenv(network_addon.OWNER_VARIABLE, odd)
            assert network_addon.owner_pid() == os.getppid(), odd
        monkeypatch.delenv(network_addon.OWNER_VARIABLE)
        assert network_addon.owner_pid() == os.getppid()

    @pytest.mark.skipif(os.name == "nt", reason="the way of the other systems")
    def test_the_proxy_waits_for_as_long_as_its_parent_is_there(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        asked = iter([7, 7, 7, 1])
        waited: list[float] = []
        monkeypatch.setattr(network_addon.os, "getppid", lambda: next(asked))
        monkeypatch.setattr(network_addon.time, "sleep", waited.append)
        assert network_addon.wait_until_gone(7)
        assert waited == [2, 2, 2]
