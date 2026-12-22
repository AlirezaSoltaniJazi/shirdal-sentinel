"""Load runs in the web app: the settings form, the charts, a run that is
followed, and its report on a page."""

import asyncio
import json
import re
import subprocess
import sys
import time
from collections.abc import Coroutine, Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

import pytest

from sentinel.cards import CardStore
from sentinel.config import load_settings
from sentinel.engine.load import LoadRun, Sample, stages_of
from sentinel.i18n import speaking
from sentinel.load_charts import Line, Mark, clock, condensed, line_chart
from sentinel.load_profile import LoadProfile, LoadShape
from sentinel.load_testing import save_report, saved_report, saved_reports
from sentinel.models import Card
from sentinel.ui.components.load_form import (
    changed_profile,
    first_profile,
    profile_from,
    yaml_of,
)
from sentinel.ui.components.load_words import (
    SHAPES,
    limit_name,
    measured,
    span_text,
    stage_name,
)
from sentinel.ui.load_control import LoadHandle, Loads, follow, start_load, stop
from sentinel.ui.pages.load_report import whole_seconds


def load_card(url: str = "http://127.0.0.1:9", **load: Any) -> Card:
    """An API card with one request and load settings."""
    return Card.model_validate(
        {
            "id": "records",
            "name": "Records",
            "platform": "api",
            "start_url": url,
            "steps": [
                {"type": "request", "text": "GET /item", "options": {"url": "/item"}}
            ],
            "load": {"users": 4, "duration": "20s", "ramp_up": "5s"} | load,
        }
    )


def made_report(**changes: Any) -> dict[str, Any]:
    """The report of a run that was never sent: twenty seconds, some failures."""
    run = LoadRun(load_card(thresholds={"p95": "50ms", "errors": "20%"}))
    for second in range(20):
        run.tally.running(second, min(4, second + 1))
        for number in range(5):
            wrong = second > 14 and number == 0
            run.tally.add(
                Sample(
                    "GET /item",
                    second,
                    10 + second * number,
                    not wrong,
                    "status 500" if wrong else "",
                    "GET /item answered 500" if wrong else "",
                )
            )
    return run.report("2026-12-01T10:00:00+00:00", 20.0) | changes


# ── the form ──────────────────────────────────────────────────────────────


def test_a_setting_that_is_emptied_goes_back_to_what_is_usual() -> None:
    profile = changed_profile(first_profile(), users=25, think="1s-2s", ramp_up="5s")
    assert (profile.users, profile.think, profile.ramp_up) == (25, "1s-2s", "5s")
    profile = changed_profile(profile, think="", ramp_up=None)
    assert (profile.users, profile.think, profile.ramp_up) == (25, "0s", "10s")
    with pytest.raises(ValueError, match="length of time"):
        changed_profile(profile, duration="soon")


def test_the_custom_shape_starts_with_stages_and_another_drops_them() -> None:
    profile = changed_profile(first_profile(), users=7, shape="custom")
    assert [(stage.duration, stage.users) for stage in profile.stages] == [
        ("10s", 7),
        ("1m", 7),
    ]
    back = changed_profile(profile, shape="spike")
    assert back.shape is LoadShape.SPIKE and not back.stages


def test_the_settings_as_yaml_come_back_the_same() -> None:
    profile = changed_profile(
        first_profile(), requests={"GET /item": {"p99": "1s"}}, max_errors=5
    )
    assert profile_from(yaml_of(profile)) == (profile, "")
    assert yaml_of(LoadProfile()) == "shape: load\n"
    assert profile_from("users: 0")[1].startswith("users: ")
    assert profile_from("users: [")[1].startswith("Not valid YAML")
    assert profile_from("- 1")[0] is None
    assert profile_from("duration: 2026-13-45")[1].startswith("Not valid YAML")


def test_every_shape_and_stage_has_words() -> None:
    assert set(SHAPES) == {shape.value for shape in LoadShape}
    # The Persian of each is another word, so one that has none is found.
    with speaking("fa"):
        for shape in LoadShape:
            stages = [{"duration": "1s", "users": 1}]
            custom = {"stages": stages} if shape is LoadShape.CUSTOM else {}
            profile = LoadProfile(shape=shape, ramp_down="1s", **custom)
            for stage in stages_of(profile):
                assert stage_name(stage.name) != stage.name, stage.name
    assert stage_name("hold 15") == "hold 15" and stage_name("odd one") == "odd one"


def test_numbers_are_said_with_their_units() -> None:
    assert [span_text(second) for second in (0, 45, 300, 5400)] == [
        "0 s",
        "45 s",
        "5 min",
        "1 h 30 min",
    ]
    assert (measured(800, "ms"), measured(1.5, "%"), measured(20, "rps")) == (
        "800 ms",
        "1.5%",
        "20/s",
    )
    verdict = {"name": "p95", "scope": "GET /item"}
    assert limit_name(verdict) == "GET /item: 95% faster than"


# ── the charts ────────────────────────────────────────────────────────────


def test_a_long_run_is_thinned_out_and_keeps_its_peaks() -> None:
    timeline = [
        {
            "second": second,
            "users": second,
            "requests": 0 if second >= 200 else 10,
            "failed": 1 if second == 7 else 0,
            "p50": 5,
            "p95": 900 if second == 7 else 20,
            "p99": 30,
        }
        for second in range(240)
    ]
    points, span = condensed(timeline, 60)
    assert (len(points), span) == (60, 4)
    assert points[1] == {
        "second": 4,
        "users": 7,
        "requests": 10,
        "failed": 0.2,
        "p50": 5,
        "p95": 900,
        "p99": 30,
    }
    assert points[-1]["p95"] is None  # nothing was answered: no time, not 0 ms
    assert condensed(timeline[:5])[1] == 1 and condensed([]) == ([], 1)


def test_a_chart_is_a_picture_that_says_its_values() -> None:
    drawn = line_chart(
        "Times <of> a run",
        [0, 1, 2],
        [Line("p95 & more", "var(--viz-2)", [10, None, 30])],
        " ms",
        [Mark(0, "ramp up"), Mark(1, "it broke", strong=True)],
        until=4,
    )
    root = ElementTree.fromstring(drawn)  # nosec B314: drawn here
    assert root.get("aria-label") == "Times <of> a run"
    said = [title.text or "" for title in root.iter("title")]
    assert said == [
        "0:00 · ramp up\np95 & more: 10 ms",
        "0:01 · it broke\np95 & more: –",
        "0:02 · it broke\np95 & more: 30 ms",
    ]
    (path,) = [item.get("d") or "" for item in root.iter("path")]
    assert path.count("M") == 2 and "L" not in path  # a gap is not drawn over
    assert "it broke" in [text.text for text in root.iter("text")]
    # A chart of nothing is still a chart.
    assert "<svg" in line_chart("Empty", [], [Line("p95", "red", [])])


@pytest.mark.parametrize("highest", (0.4, 1, 7, 999, 1000, 12_345))
def test_the_highest_value_fits_the_chart(highest: float) -> None:
    drawn = line_chart("One", [0], [Line("x", "red", [highest])])
    tops = [float(y) for y in re.findall(r'cy="([\d.-]+)"', drawn)]
    assert tops and all(13.9 <= y <= 196 for y in tops)


def test_a_moment_of_a_run() -> None:
    assert [clock(second) for second in (5, 750, 3725)] == ["0:05", "12:30", "1:02:05"]


def test_the_last_second_is_left_out_when_it_was_cut_short() -> None:
    report = made_report()
    assert len(whole_seconds(report)) == 20
    assert len(whole_seconds(report | {"duration_s": 19.3})) == 19
    assert len(whole_seconds(report | {"duration_s": 0.2})) == 1


# ── a run that is followed ────────────────────────────────────────────────


@pytest.fixture(name="project")
def fixture_project(tmp_path: Path) -> Iterator[Path]:
    (tmp_path / "pyproject.toml").write_text("[tool.sentinel]\n", encoding="utf-8")
    Loads.latest = None
    yield tmp_path
    Loads.latest = None


def test_a_kept_report_is_found_by_its_id(project: Path) -> None:
    settings = load_settings(project)
    for number in range(3):
        save_report(settings, made_report(), f"run-{number}")
    assert [r["run_id"] for r in saved_reports(settings, "records", 2)] == [
        "run-2",
        "run-1",
    ]
    found = saved_report(settings, "run-1")
    assert found is not None and found["run_id"] == "run-1"
    # A file that lacks a part, by another version or by hand, is passed over.
    odd = {"run_id": "run-8", "card_id": "records", "kind": "load"}
    (settings.load_dir / "run-8.load.json").write_text(json.dumps(odd))
    assert len(saved_reports(settings)) == 3
    for unknown in ("run-8", "run-9", "", "../run-1"):
        assert saved_report(settings, unknown) is None


def test_what_a_run_says_is_read_as_it_comes(tmp_path: Path) -> None:
    handle = LoadHandle("one", "records", "Records", tmp_path)
    assert not follow(handle)
    said = handle.file("events.jsonl")
    said.write_text('{"event": "tick", "second": 1}\n{"event": "ti', encoding="utf-8")
    assert follow(handle) and len(handle.ticks) == 1
    assert not follow(handle)  # half a line is no news
    with said.open("a", encoding="utf-8") as events:
        events.write('ck", "second": 2}\n{"event": "finished", "passed": true}\n')
    assert follow(handle) and handle.finished
    assert [tick["second"] for tick in handle.ticks] == [1, 2]


def _ran[T](work: Coroutine[Any, Any, T]) -> T:
    """What some work gives. In a thread of its own: the browser of other tests
    leaves an event loop going on in this one."""
    with ThreadPoolExecutor(1) as worker:
        return worker.submit(asyncio.run, work).result()


async def _to_the_end(handle: LoadHandle, stop_after: int = 0) -> None:
    until = time.monotonic() + 40
    while not handle.finished and time.monotonic() < until:
        follow(handle)
        if stop_after and len(handle.ticks) >= stop_after and not handle.stopping:
            stop(handle)
        await asyncio.sleep(0.05)
    assert handle.finished


def test_a_run_is_started_stopped_and_leaves_its_report(
    project: Path, site_url: str
) -> None:
    settings = load_settings(project)
    card = load_card(site_url, duration="60s", ramp_up="0s", think="50ms")
    card.steps[0].options["url"] = "/api/records"
    CardStore(settings.cards_dir, settings.local_cards_dir).save(card)

    async def go() -> LoadHandle:
        handle = await start_load(settings, card)
        assert handle is not None
        assert await start_load(settings, card) is None  # one at a time
        assert Loads.of("records") is handle and Loads.of("another") is None
        await _to_the_end(handle, stop_after=2)
        return handle

    handle = _ran(go())
    assert not handle.problem and handle.ticks[-1]["requests"] > 0
    assert Loads.going_on() is None
    report = saved_report(settings, handle.run_id)
    assert report is not None and report["ended"] == "stopped"
    assert report["duration_s"] < 40 and not report["failed"]


def test_a_run_that_cannot_start_says_why(project: Path) -> None:
    settings = load_settings(project)

    async def go(card: Card) -> str:
        handle = await start_load(settings, card)
        assert handle is not None
        await _to_the_end(handle)
        return handle.problem

    # The card was never saved, so the command does not find it.
    assert "There is no card 'records'" in _ran(go(load_card()))
    card = load_card(users=5000)
    CardStore(settings.cards_dir, settings.local_cards_dir).save(card)
    assert "at most 500 are allowed" in _ran(go(card))
    left = [path.name for path in settings.load_dir.iterdir()]
    assert not left, json.dumps(left)


def test_a_run_ends_when_the_web_app_is_gone(project: Path, site_url: str) -> None:
    settings = load_settings(project)
    card = load_card(site_url, duration="60s", ramp_up="0s", think="50ms")
    card.steps[0].options["url"] = "/api/records"
    CardStore(settings.cards_dir, settings.local_cards_dir).save(card)
    # A program that starts a run and is killed without a word.
    code = (
        "import asyncio, os\n"
        "from sentinel.config import load_settings\n"
        "from sentinel.cards import CardStore\n"
        "from sentinel.ui.load_control import follow, start_load\n"
        "async def go():\n"
        "    settings = load_settings()\n"
        "    store = CardStore(settings.cards_dir, settings.local_cards_dir)\n"
        "    handle = await start_load(settings, store.get('records').card)\n"
        "    while not handle.ticks:\n"
        "        follow(handle)\n"
        "        await asyncio.sleep(0.05)\n"
        "    os._exit(0)\n"
        "asyncio.run(go())\n"
    )
    subprocess.run([sys.executable, "-c", code], cwd=project, timeout=60, check=True)
    until = time.monotonic() + 30
    while not saved_reports(settings) and time.monotonic() < until:
        time.sleep(0.1)
    (report,) = saved_reports(settings)
    assert report["ended"] == "stopped" and report["duration_s"] < 40
