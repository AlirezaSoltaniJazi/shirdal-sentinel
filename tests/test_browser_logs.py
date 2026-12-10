"""What a browser asked and said while a card ran, and what a run is told to keep."""

import json
import threading
from pathlib import Path
from typing import Any

import pytest

from sentinel import tokens
from sentinel.browser_logs import (
    CONSOLE,
    LOG,
    NETWORK,
    VIDEO,
    Console,
    console_file,
    is_text,
    network_file,
    parse_keep,
    tidy_har,
)
from sentinel.config import CaptureSettings, Settings, load_settings
from sentinel.engine.session import BrowserLogs, Sessions
from sentinel.models import Card, SessionConfig
from sentinel.pytest_plugin import _films, for_run
from sentinel.ui.components import run_keep
from sentinel.ui.pages.runs import console_count, log_language


def _har(*contents: dict[str, Any], posted: dict[str, Any] | None = None) -> str:
    entries = [
        {
            "request": {"method": "GET", "url": "https://shop.example/api"},
            "response": {"status": 200, "content": content},
        }
        for content in contents
    ]
    if posted is not None:
        entries[0]["request"]["postData"] = posted
    return json.dumps({"log": {"version": "1.2", "entries": entries}})


class TestTheNetworkLog:
    def test_the_files_of_a_browser(self) -> None:
        assert network_file() == "browser.har" and console_file() == "console.log"
        assert network_file("de-DE") == "browser-de-DE.har"
        assert console_file("fr") == "console-fr.log"

    def test_what_reads_as_text(self) -> None:
        for kind in ("text/html; charset=utf-8", "application/json", "image/svg+xml"):
            assert is_text(kind)
        assert is_text("application/x-www-form-urlencoded")
        for kind in ("image/png", "font/woff2", "application/octet-stream", ""):
            assert not is_text(kind)

    def test_a_log_is_made_fit_to_keep(self, tmp_path: Path) -> None:
        path = tmp_path / "browser.har"
        path.write_text(
            _har(
                {"mimeType": "application/json", "text": '{"token": "hunter2"}'},
                {"mimeType": "image/png", "text": "iVBORw0KGgo=", "encoding": "base64"},
                {"mimeType": "text/html", "text": "x" * 500},
                {"mimeType": "text/css"},
                posted={"mimeType": "application/json", "text": '{"pass": "hunter2"}'},
            ),
            encoding="utf-8",
        )
        hide = lambda text: text.replace("hunter2", "•••")  # noqa: E731
        assert tidy_har(path, hide, limit=100) == 4
        written = path.read_text(encoding="utf-8")
        assert "hunter2" not in written
        entries = json.loads(written)["log"]["entries"]
        # A password is hidden by the name of its field, whatever the card names.
        assert entries[0]["request"]["postData"]["text"] == '{"pass": "••••••"}'
        first, picture, long, empty = (
            entry["response"]["content"] for entry in entries
        )
        assert first["text"] == '{"token": "•••"}' and "comment" not in first
        assert "text" not in picture and "encoding" not in picture
        assert picture["comment"] == "not kept: image/png is not text"
        assert (
            len(long["text"]) == 100 and long["comment"] == "cut after 100 characters"
        )
        assert empty == {"mimeType": "text/css"}

    def test_what_a_session_was_opened_with_is_not_kept(self, tmp_path: Path) -> None:
        # No card names these: the token a sign-in answers with, the cookie
        # of the session, the Authorization of every request after it.
        token = "eyJhbGciOiJIUzI1NiJ9.blue-train"
        entry = {
            "request": {
                "method": "POST",
                "url": f"https://shop.example/api?access_token={token}&genre=jazz",
                "headers": [
                    {"name": "Authorization", "value": f"Bearer {token}"},
                    {"name": "Cookie", "value": "session=abc123"},
                    {"name": "Accept", "value": "application/json"},
                ],
                "cookies": [{"name": "session", "value": "abc123"}],
                "queryString": [
                    {"name": "access_token", "value": token},
                    {"name": "genre", "value": "jazz"},
                ],
                "postData": {
                    "mimeType": "application/json",
                    "text": '{"user": "miles", "password": "kind-of-blue"}',
                },
            },
            "response": {
                "status": 200,
                "headers": [{"name": "Set-Cookie", "value": "session=def456; Path=/"}],
                "cookies": [{"name": "session", "value": "def456"}],
                "content": {
                    "mimeType": "application/json",
                    "text": json.dumps({"access_token": token, "token_type": "Bearer"}),
                },
            },
        }
        path = tmp_path / "browser.har"
        path.write_text(json.dumps({"log": {"entries": [entry]}}), encoding="utf-8")
        assert tidy_har(path) == 1
        written = path.read_text(encoding="utf-8")
        for secret in (token, "abc123", "def456", "kind-of-blue"):
            assert secret not in written, secret
        kept = json.loads(written)["log"]["entries"][0]
        # What is no secret stays, so the log still says what was asked.
        assert kept["request"]["url"] == (
            "https://shop.example/api?access_token=••••••&genre=jazz"
        )
        assert {"name": "Accept", "value": "application/json"} in kept["request"][
            "headers"
        ]
        assert json.loads(kept["response"]["content"]["text"]) == {
            "access_token": "••••••",
            "token_type": "Bearer",
        }
        assert '"user": "miles"' in kept["request"]["postData"]["text"]

    def test_a_file_that_cannot_be_read_is_removed(self, tmp_path: Path) -> None:
        broken = tmp_path / "browser.har"
        broken.write_text("{not json", encoding="utf-8")
        assert tidy_har(broken) == 0 and not broken.exists()
        assert tidy_har(tmp_path / "never-written.har") == 0


class _Said:
    def __init__(self, kind: str, text: str, location: Any = None) -> None:
        self.type, self.text, self.location = kind, text, location


class TestTheConsole:
    def test_what_pages_write_is_taken_down(self, tmp_path: Path) -> None:
        console = Console()
        console.said(_Said("log", "ready"))
        spot = {"url": "https://shop.example/app.js", "lineNumber": 41}
        console.said(_Said("error", "token hunter2 refused", spot))
        console.threw(ValueError("basket is undefined"))
        assert console.errors == 2 and len(console.lines) == 3
        assert console.lines[1].endswith(
            "error     token hunter2 refused  (https://shop.example/app.js:42)"
        )
        path = tmp_path / "run" / "console.log"
        hide = lambda text: text.replace("hunter2", "•••")  # noqa: E731
        assert console.save(path, hide) == 3
        lines = path.read_text(encoding="utf-8").splitlines()
        assert "hunter2" not in lines[1] and "exception basket is undefined" in lines[2]
        assert console_count(lines) == "3 lines, 2 of them errors"
        assert console_count(lines[:1]) == "1 line"

    def test_a_console_that_said_nothing_leaves_no_file(self, tmp_path: Path) -> None:
        assert Console().save(tmp_path / "console.log") == 0
        assert not (tmp_path / "console.log").exists()

    def test_a_page_that_is_gone_does_not_stop_the_run(self) -> None:
        class Gone:
            @property
            def type(self) -> str:
                raise RuntimeError("the page was closed")

        console = Console()
        console.said(Gone())
        assert console.lines == []

    def test_every_page_of_a_browser_is_listened_to(self) -> None:
        class Page:
            def __init__(self) -> None:
                self.heard: dict[str, Any] = {}

            def on(self, event: str, handler: Any) -> None:
                self.heard[event] = handler

        class Context(Page):
            def __init__(self) -> None:
                super().__init__()
                self.pages = [Page()]

        context, console = Context(), Console()
        console.watch(context)
        assert set(context.pages[0].heard) == {"console", "pageerror"}
        later = Page()
        context.heard["page"](later)
        later.heard["console"](_Said("warning", "slow"))
        assert console.lines[0].endswith("warning   slow")


class TestWhatARunKeeps:
    def test_what_a_run_is_told(self) -> None:
        assert parse_keep(None) is None
        assert parse_keep("none") == parse_keep("") == frozenset()
        assert parse_keep(" Video, network ") == {VIDEO, NETWORK}
        with pytest.raises(ValueError, match="'videos' is not kept by a run"):
            parse_keep("videos")

    def test_the_run_decides_before_the_settings_and_the_card(
        self, tmp_path: Path
    ) -> None:
        usual = Settings(
            root=tmp_path,
            cards_dir=tmp_path,
            data_dir=tmp_path,
            capture=CaptureSettings(video=True, device_log=True),
        )
        assert for_run(usual, None) is usual
        told = for_run(usual, frozenset({NETWORK, CONSOLE})).capture
        assert (told.network_log, told.console_log) == (True, True)
        assert (told.video, told.device_log, told.for_run) == (False, False, True)
        never = Card(name="Shop", session=SessionConfig(video=False))
        always = Card(name="Shop", session=SessionConfig(video=True))
        # Told nothing, the card decides for itself.
        assert not _films(never, usual) and _films(always, usual)
        nothing = for_run(usual, frozenset())
        assert not _films(always, nothing)
        assert _films(never, for_run(usual, frozenset({VIDEO})))

    def test_the_choice_where_a_run_is_started(self) -> None:
        capture = CaptureSettings(video=True, network_log=True, device_log=False)
        assert run_keep.from_settings(capture) == [VIDEO, NETWORK]
        assert run_keep.offered(browser=True, device=False) == [VIDEO, NETWORK, CONSOLE]
        assert run_keep.offered(browser=False, device=True) == [VIDEO, NETWORK, LOG]
        assert run_keep.keep_flag(None) is None
        assert run_keep.keep_flag([]) == "none"
        assert run_keep.keep_flag([LOG, VIDEO]) == "video,log"
        assert run_keep.keep_label(None) == "Keep: as set"
        assert run_keep.keep_label([]) == "Keep: nothing"
        web = run_keep.offered(browser=True, device=False)
        assert run_keep.keep_label([NETWORK, LOG], web) == "Keep: network log"

    def test_which_language_a_log_is_of(self) -> None:
        assert log_language("browser.har") == ""
        assert log_language("browser-de-DE.har") == " · de-DE"
        assert log_language("console-fr.log") == " · fr"


def test_a_browser_keeps_its_requests_and_its_console(
    tmp_path: Path, site_url: str
) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[tool.sentinel.browser]\nname = "chromium"\n', encoding="utf-8"
    )
    settings = load_settings(tmp_path)
    folder = tmp_path / "run"
    seen: dict[str, Any] = {}

    def visit() -> None:
        # In a thread of its own: the tests' shared browser has this one.
        hide = lambda text: text.replace("Record Shop", "•••")  # noqa: E731
        logs = BrowserLogs(folder, network=True, console=True, clean=hide)
        sessions = Sessions(settings, Card(name="Shop"), True, None, logs)
        try:
            opened = sessions.open()
            seen["error"] = opened.error
            if opened.driver is not None:
                opened.driver.goto(site_url)
                opened.driver.page.evaluate("console.warn('the basket is empty')")
        finally:
            sessions.close()

    thread = threading.Thread(target=visit)
    thread.start()
    thread.join(timeout=120)
    assert seen.get("error") is None
    har = json.loads((folder / "browser.har").read_text(encoding="utf-8"))
    pages = [
        entry
        for entry in har["log"]["entries"]
        if "text" in entry["response"]["content"]
    ]
    assert pages and pages[0]["request"]["url"].startswith(site_url)
    assert "•••" in pages[0]["response"]["content"]["text"]
    assert "Record Shop" not in (folder / "browser.har").read_text(encoding="utf-8")
    console = (folder / "console.log").read_text(encoding="utf-8")
    assert "warning   the basket is empty" in console


def test_a_browser_that_keeps_nothing_writes_nothing(
    tmp_path: Path, site_url: str
) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[tool.sentinel.browser]\nname = "chromium"\n', encoding="utf-8"
    )
    settings = load_settings(tmp_path)

    def visit() -> None:
        sessions = Sessions(settings, Card(name="Shop"), True)
        try:
            opened = sessions.open()
            if opened.driver is not None:
                opened.driver.goto(site_url)
        finally:
            sessions.close()

    thread = threading.Thread(target=visit)
    thread.start()
    thread.join(timeout=120)
    assert not list(tmp_path.glob("**/*.har")) and not list(tmp_path.glob("**/*.log"))


class TestTokensAtTheEdges:
    def test_a_sign_in_form_is_hidden_like_one_sent_as_json(self) -> None:
        # Most sign-in pages send a form, not JSON.
        entry = {
            "request": {
                "method": "POST",
                "url": "https://shop.example/login",
                "postData": {
                    "mimeType": "application/x-www-form-urlencoded",
                    "text": "user=miles&password=kind+of%20blue%21&remember=1",
                    "params": [
                        {"name": "user", "value": "miles"},
                        {"name": "password", "value": "kind of blue!"},
                        {"name": "remember", "value": "1"},
                    ],
                },
            },
            "response": {"status": 302},
        }
        har = {"log": {"entries": [entry]}}
        assert tokens.hide_tokens(har) == 2
        posted = entry["request"]["postData"]
        assert posted["text"] == "user=miles&password=••••••&remember=1"
        assert posted["params"][1] == {"name": "password", "value": "••••••"}
        assert posted["params"][0]["value"] == "miles"

    def test_the_fields_of_a_form(self) -> None:
        assert tokens.form_secrets("user=miles&password=blue") == ["blue", "blue"]
        assert tokens.form_secrets("pass%77ord=a%2Bb") == ["a%2Bb", "a+b"]
        long = "0123456789abcdef0123"
        assert tokens.form_secrets(f"csrf_token={long}&q=jazz") == [long, long]
        # A short token is none, a field with no value neither.
        assert tokens.form_secrets("token=abc&password=&q=jazz") == []
        # What is no form is left alone: JSON, a page, a plain sentence.
        for text in (
            '{"password": "x=1"}',
            "<a href='?password=x'>",
            "no form here",
            "",
        ):
            assert tokens.form_secrets(text) == [], text

    def test_what_is_no_log_is_left_as_it_is(self) -> None:
        for odd in (
            None,
            [],
            "text",
            {},
            {"log": None},
            {"log": {}},
            {"log": {"entries": None}},
        ):
            assert tokens.hide_tokens(odd) == 0
        sparse = {"log": {"entries": [{}, {"request": None, "response": None}]}}
        assert tokens.hide_tokens(sparse) == 0

    def test_only_what_holds_a_secret_is_touched(self) -> None:
        entry = {
            "request": {
                "url": "https://shop.example/records?genre=jazz&token=short",
                "headers": [
                    {"name": "AUTHORIZATION", "value": "Bearer abc"},
                    {"name": "Cookie", "value": ""},
                    {"name": "X-Shop", "value": "Authorization"},
                    {"value": "nameless"},
                ],
                "cookies": [{"name": "empty", "value": ""}],
                "postData": {"mimeType": "text/plain", "text": "password: hunter2"},
            },
            "response": {
                "content": {
                    "mimeType": "application/json",
                    "text": json.dumps(
                        {
                            "rows": [{"user": {"password": "pw1"}}, {"password": None}],
                            "password": 5,
                            "token_type": "Bearer",
                        }
                    ),
                }
            },
        }
        assert tokens.hide_tokens({"log": {"entries": [entry]}}) == 2
        asked = entry["request"]
        assert [header.get("value") for header in asked["headers"]] == [
            "••••••",
            "",
            "Authorization",
            "nameless",
        ]
        # A short value in an address, and a sentence that is neither JSON
        # nor a form, are not taken for secrets.
        assert asked["url"].endswith("token=short")
        assert asked["postData"]["text"] == "password: hunter2"
        answered = json.loads(entry["response"]["content"]["text"])
        assert answered["rows"][0]["user"]["password"] == "••••••"
        assert answered["password"] == 5 and answered["token_type"] == "Bearer"

    def test_a_secret_is_hidden_wherever_its_body_repeats_it(self) -> None:
        secret = "s3cr3t-0123456789abcdef"
        body = json.dumps({"api_key": secret, "note": f"use {secret} twice"})
        entry = {"request": {}, "response": {"content": {"text": body}}}
        tokens.hide_tokens({"log": {"entries": [entry]}})
        assert secret not in entry["response"]["content"]["text"]
