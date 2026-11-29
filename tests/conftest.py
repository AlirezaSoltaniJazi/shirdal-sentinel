"""Shared fixtures: a local demo site, a real browser and a scripted fake Claude."""

import threading
from collections.abc import Callable, Iterator
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Browser, Playwright, sync_playwright

import sentinel
from sentinel.compiler.claude_cli import LlmResult
from sentinel.config import Settings, load_settings
from sentinel.engine.driver import PlaywrightDriver

pytest_plugins = ["pytester"]

SITE_DIR = Path(sentinel.__file__).parent / "demo_site"


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(
        self, format: str, *args: Any
    ) -> None:  # pylint: disable=redefined-builtin
        """Keep test output clean."""


@pytest.fixture(scope="session")
def site_url() -> Iterator[str]:
    """Serve the bundled demo site on a free local port."""
    handler = partial(_QuietHandler, directory=str(SITE_DIR))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


@pytest.fixture(scope="session")
def playwright() -> Iterator[Playwright]:
    """One Playwright driver for the whole test session."""
    with sync_playwright() as started:
        yield started


@pytest.fixture(scope="session")
def browser(playwright: Playwright) -> Iterator[Browser]:
    """One headless browser for the whole test session."""
    launched = playwright.chromium.launch()
    yield launched
    launched.close()


@pytest.fixture
def driver(browser: Browser) -> Iterator[PlaywrightDriver]:
    """A fresh page per test, with a short timeout so failures are quick."""
    context = browser.new_context()
    yield PlaywrightDriver(context.new_page(), timeout_ms=2000)
    context.close()


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    """Default settings rooted in an empty temp folder."""
    return load_settings(tmp_path)


def ref_of(prompt: str, needle: str) -> str:
    """The ref of the first outline line containing ``needle``."""
    for line in prompt.splitlines():
        if needle in line:
            return line.split()[0]
    raise AssertionError(f"'{needle}' is not in the outline")


class FakeLlm:
    """Stands in for the Claude CLI: answers from a function, counts calls."""

    def __init__(self, answer: Callable[[str], dict[str, Any]]) -> None:
        self._answer = answer
        self.prompts: list[str] = []

    def ask(self, system: str, prompt: str, schema: dict[str, Any]) -> LlmResult:
        """Record the prompt and return the scripted answer."""
        del system, schema
        self.prompts.append(prompt)
        return LlmResult(
            success=True,
            data=self._answer(prompt),
            input_tokens=100,
            output_tokens=20,
            cost_usd=0.001,
            model="fake",
        )


def action_answer(**fields: Any) -> dict[str, Any]:
    """A complete action answer with defaults filled in."""
    base = {"error": None, "verb": "click", "ref": None, "value": None}
    return {**base, "submit": False, "description": "", **fields}


def assert_answer(**fields: Any) -> dict[str, Any]:
    """A complete assert answer with defaults filled in."""
    base = {"error": None, "check": "visible", "ref": None, "locator": None}
    base |= {"expected": None, "name": None, "match": "contains", "first": None}
    return {**base, "ignore_case": True, "negate": False, "description": "", **fields}
