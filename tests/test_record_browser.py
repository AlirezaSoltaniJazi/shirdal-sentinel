"""Recording a real flow in a browser, then replaying the card made from it."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from sentinel.cards import load_card
from sentinel.compiler.compiler import Compiler
from sentinel.config import Settings
from sentinel.engine.driver import PlaywrightDriver
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.results import Status

_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Orders</title></head>
<body>
  <h1>Orders</h1>
  <form onsubmit="event.preventDefault(); say('searched ' + q.value)">
    <input id="q" type="search" aria-label="Search orders">
  </form>
  <label>Password <input id="secret" type="password"></label>
  <table>
    <tr><th>Name</th><th>Action</th></tr>
    <tr><td>Alpha</td><td><button onclick="say('opened Alpha')">Open</button></td></tr>
    <tr><td>Beta</td><td><button onclick="say('opened Beta')">Open</button></td></tr>
  </table>
  <span class="go" onclick="say('went 1')">go</span>
  <span class="go" onclick="say('went 2')">go</span>
  <p id="log"></p>
  <iframe title="Inner part" src="inner.html" width="300" height="80"></iframe>
  <script>
    function say(text) { document.getElementById('log').textContent += text + ';'; }
  </script>
</body></html>
"""
_INNER = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Inner</title></head>
<body>
  <button onclick="document.getElementById('done').textContent = 'pressed inside'">
    Inside
  </button>
  <p id="done"></p>
</body></html>
"""
# Runs ``sentinel record`` with a script in place of the person: it does the
# flow, then closes the tab as a person would. It runs as its own process: the
# recorder's own window is only kept hidden when the variable in ``_record`` is
# set before Playwright starts, and the tests' shared browser has started already.
_PERSON = """
import os
import sys
import sentinel.engine.record as record
from sentinel.cli import main

real_open = record.open_session


def hidden(settings, session, headless):
    return real_open(settings, session, True)


def person(context, folder):
    page = context.pages[0]
    page.wait_for_timeout(1000)
    inner = page.frame_locator("iframe")
    if os.environ.get("NOTHING_TO_DO"):
        page.close()
        return
    for act in (
        lambda: page.click("#q"),
        lambda: page.keyboard.type("box", delay=30),
        lambda: page.keyboard.press("Enter"),
        lambda: page.click("#secret"),
        lambda: page.keyboard.type("hunter2", delay=30),
        lambda: page.click("tr:has-text('Beta') button"),
        lambda: page.click(".go >> nth=1"),
        lambda: inner.get_by_role("button").click(),
    ):
        act()
        page.wait_for_timeout(600)
    page.wait_for_timeout(800)
    page.close()


record.open_session = hidden
record.watch_until_closed = person
sys.exit(main(["record", *sys.argv[1:]]))
"""


def _record(
    project: Path, *arguments: str, idle: bool = False
) -> subprocess.CompletedProcess[str]:
    """Run the record command in a throwaway project, with nothing shown.

    With ``idle`` the person closes the browser without doing anything.
    """
    extra = {"PWTEST_CLI_HEADLESS": "1"} | ({"NOTHING_TO_DO": "1"} if idle else {})
    return subprocess.run(
        [sys.executable, "-c", _PERSON, *arguments],
        cwd=project,
        env=os.environ | extra,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """A project with the page to record on, set to the bundled Chromium."""
    (tmp_path / "pyproject.toml").write_text(
        '[tool.sentinel.browser]\nname = "chromium"\n', encoding="utf-8"
    )
    (tmp_path / "orders.html").write_text(_PAGE, encoding="utf-8")
    (tmp_path / "inner.html").write_text(_INNER, encoding="utf-8")
    return tmp_path


def test_a_recorded_flow_replays_as_a_card(
    project: Path, driver: PlaywrightDriver, settings: Settings
) -> None:
    address = (project / "orders.html").as_uri()
    done = _record(
        project, "Orders flow", "--url", address, "--group", "Shop", "--json"
    )
    assert done.returncode == 0, done.stderr or done.stdout
    said = json.loads(done.stdout.splitlines()[-1])
    assert said["card"] == "orders-flow" and said["steps"] == 6
    assert any("password" in note.lower() for note in said["notes"])

    path = project / "cards" / "local" / "orders-flow.card.yaml"
    assert "hunter2" not in path.read_text(encoding="utf-8")
    card = load_card(path).card
    assert card is not None
    assert card.group == "Shop" and card.start_url == address
    assert [step.text for step in card.steps][1:] == [
        'type "box" into the "Search orders" searchbox, then press Enter',
        'type "{{password}}" into the "Password" textbox',
        'click the button in the "Beta Open" row',
        'click the text "go" (number 2)',
        'click the "Inside" button',
    ]
    assert card.steps[0].type.value == "navigate"
    assert card.ai_steps_pending() == 0  # no step needs Claude
    assert card.steps[-1].options["locator"]["frame"] == ['iframe[title="Inner part"]']

    runner = CardRunner(driver, Compiler(settings, None), RunOptions(timeout_ms=3000))
    result = runner.run(card)
    assert [step.status for step in result.steps] == [Status.PASSED] * 6, [
        step.message for step in result.steps
    ]
    page = driver.page
    assert page.locator("#log").inner_text() == "searched box;opened Beta;went 2;"
    inside = page.frame_locator("iframe").locator("#done").inner_text()
    assert inside == "pressed inside"


def test_closing_the_browser_at_once_saves_no_card(project: Path) -> None:
    done = _record(project, "Empty", "--json", idle=True)
    assert done.returncode == 1
    assert "Nothing was recorded." in done.stderr
    assert not (project / "cards").exists()
