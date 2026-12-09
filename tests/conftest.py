"""Shared fixtures: a local demo site, a real browser and a scripted fake Claude."""

import threading
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Browser, Playwright, sync_playwright

from sentinel.compiler.claude_cli import LlmResult
from sentinel import devices
from sentinel.config import Settings, load_settings
from sentinel.demo import demo_server
from sentinel.devices import Done
from sentinel.engine import device as device_opener
from sentinel.engine.driver import PlaywrightDriver

pytest_plugins = ["pytester"]


@pytest.fixture(scope="session")
def site_url() -> Iterator[str]:
    """Serve the bundled demo site, pages and API, on a free local port."""
    server = demo_server("127.0.0.1", 0, quiet=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


@pytest.fixture(autouse=True)
def no_real_devices(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep every test away from the emulators and simulators of this computer.

    A run asks which devices there are, and starts the one it names. A test
    that names ``emulator-5554`` must get just that name back, whatever is
    running on the computer the tests happen to run on.
    """
    monkeypatch.setattr(
        device_opener,
        "ready_for_run",
        lambda platform, wanted, **more: Done(serial=wanted.strip()),
    )
    monkeypatch.setattr(device_opener, "connected_iphones", lambda: [])


@pytest.fixture(autouse=True)
def as_on_a_mac(monkeypatch: pytest.MonkeyPatch) -> None:
    """Have every test run as on a Mac, whatever system the tests run on.

    The tests of iOS give their own answers in place of Xcode's, so they hold
    on Linux too. A test of another system says so itself, with ``off_a_mac``.
    """
    monkeypatch.setattr(devices, "on_a_mac", lambda: True)
    monkeypatch.setattr(device_opener, "on_a_mac", lambda: True)


@pytest.fixture(autouse=True)
def with_a_screen(monkeypatch: pytest.MonkeyPatch) -> None:
    """Have a device be started as on a computer with a screen.

    The tests run on a Linux machine without one too, where an emulator is
    started without its window. A test of that says so itself.
    """
    monkeypatch.setattr(devices, "has_display", lambda: True)


@pytest.fixture
def off_a_mac(monkeypatch: pytest.MonkeyPatch) -> None:
    """Run a test as on Linux or Windows, where there is no Xcode to install."""
    monkeypatch.setattr(devices, "on_a_mac", lambda: False)
    monkeypatch.setattr(device_opener, "on_a_mac", lambda: False)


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
