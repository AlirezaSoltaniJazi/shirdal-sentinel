"""The load runs that are kept: over time, against a baseline, and two of them
beside each other."""

import json
import re
import shutil
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

import pytest
from test_load_exports import fixture_project  # noqa: F401
from test_load_web import made_report

from sentinel.cli import main
from sentinel.config import Settings, load_settings
from sentinel.load_charts import both_charts, line_chart, trend_charts
from sentinel.load_exports import as_html, as_json, as_junit, export
from sentinel.load_history import (
    baselines,
    can_be_baseline,
    compare,
    history,
    prune,
    set_baseline,
    take_in,
    to_compare_with,
)
from sentinel.load_testing import save_report, saved_report
from sentinel.ui.pages.performance import choices, filtered


@pytest.fixture(name="settings")
def fixture_settings(tmp_path: Path) -> Settings:
    """A project without any load run."""
    (tmp_path / "pyproject.toml").write_text(
        "[tool.sentinel.capture]\nkeep_runs = 3\n", encoding="utf-8"
    )
    return load_settings(tmp_path)


def _slower(times: float, **changes: Any) -> dict[str, Any]:
    """The made report with every time that many times as long."""
    report = made_report()
    for part in (report, *report["by_request"]):
        part["latency"] = {k: v * times for k, v in part["latency"].items()}
    return report | changes


def _keep(settings: Settings, day: int, **changes: Any) -> str:
    run_id = f"run-{day}"
    when = f"2026-12-{day:02}T10:00:00+00:00"
    save_report(settings, made_report(started_at=when, **changes), run_id)
    return run_id


def _verdicts(comparison: dict[str, Any]) -> dict[str, str]:
    return {c["name"]: c["verdict"] for c in comparison["changes"] if not c["scope"]}


# ── the list ──────────────────────────────────────────────────────────────


def test_the_newest_run_comes_first_and_a_changed_file_is_read_again(
    settings: Settings,
) -> None:
    assert history(settings) == []
    _keep(settings, 2)
    _keep(settings, 3, card_id="other", name="Other")
    _keep(settings, 1)
    assert [row["run_id"] for row in history(settings)] == ["run-3", "run-2", "run-1"]
    assert [row["run_id"] for row in history(settings, "other")] == ["run-3"]
    assert history(settings)[0]["limits"] == {"p95": 50.0, "errors": 20.0}
    _keep(settings, 1, name="A longer name")
    assert history(settings)[-1]["name"] == "A longer name"
    # A file that is no report is left out, whatever is wrong with it.
    for number, text in enumerate(("{", "[]", "{}", as_json(made_report(latency=1)))):
        path = settings.load_dir / f"odd-{number}.load.json"
        path.write_text(text, encoding="utf-8")
    assert len(history(settings)) == 3


def test_the_filters_of_the_page(settings: Settings) -> None:
    _keep(settings, 1, environment="Staging")
    _keep(settings, 2, shape="spike", passed=True, name="Newer name")
    rows = history(settings)
    found = choices(rows)
    assert found["card"] == {"": "Every card", "records": "Newer name"}
    assert list(found["environment"]) == ["", "Staging"]
    assert list(found["shape"]) == ["", "load", "spike"]
    assert len(filtered(rows, {"card": "records", "shape": ""})) == 2
    assert [r["run_id"] for r in filtered(rows, {"result": "passed"})] == ["run-2"]
    assert [r["run_id"] for r in filtered(rows, {"environment": "Staging"})] == [
        "run-1"
    ]


def test_old_reports_go_but_a_baseline_stays(settings: Settings) -> None:
    for day in range(1, 7):
        _keep(settings, day)
    set_baseline(settings, "records", "run-1")
    assert prune(settings) == ["run-3", "run-2"]
    assert [row["run_id"][-1] for row in history(settings)] == ["6", "5", "4", "1"]
    assert prune(settings) == []


# ── baselines and other runs to compare with ──────────────────────────────


def test_a_baseline_is_set_and_taken_away(settings: Settings) -> None:
    assert baselines(settings) == {}
    found, problem = to_compare_with(settings, "records", "baseline")
    assert found is None and "has no baseline" in problem
    set_baseline(settings, "records", _keep(settings, 1))
    found, _ = to_compare_with(settings, "records", "baseline")
    assert found is not None and found["run_id"] == "run-1"
    set_baseline(settings, "records", "")
    assert baselines(settings) == {}
    set_baseline(settings, "records", "")  # nothing to take away
    set_baseline(settings, "my shop/2", "run-1")
    assert baselines(settings) == {"my shop/2": "run-1"}


def test_a_run_to_compare_with_can_be_a_file_or_a_folder(
    settings: Settings, tmp_path: Path
) -> None:
    kept = _keep(settings, 1)
    folder = tmp_path / "reports"
    folder.mkdir()
    (folder / "records.json").write_text(as_json(made_report()), encoding="utf-8")
    (folder / "plain.json").write_text('{"a": 1}', encoding="utf-8")
    for name in (kept, str(folder), str(folder / "records.json")):
        found, problem = to_compare_with(settings, "records", name)
        assert found is not None and problem == ""
    for name, words in (
        ("nothing", "no kept load run"),
        (str(folder / "plain.json"), "not the report of a load run"),
        ("../records", "no kept load run"),
    ):
        found, problem = to_compare_with(settings, "records", name)
        assert found is None and words in problem


def test_a_report_from_elsewhere_is_taken_in(settings: Settings) -> None:
    text = json.dumps({"run_id": "from-ci", **made_report()})
    assert take_in(settings, text) == "from-ci"
    assert take_in(settings, text) == "from-ci"  # the same one again
    assert len(history(settings)) == 1
    other = json.dumps({"run_id": "from-ci", **made_report(name="Another")})
    again = take_in(settings, other)  # another run with the same id
    kept = saved_report(settings, "from-ci")
    assert again != "from-ci" and kept is not None and kept["name"] == "Records"
    for wrong in (
        "no json",
        "[]",
        "{}",
        json.dumps(made_report(latency="fast")),
        json.dumps(made_report(timeline=[{"second": 1}])),
        json.dumps({"run_id": "../../x", **made_report()}),
        json.dumps(made_report(environment=["x"])),
        json.dumps(made_report(card_id=["x"])),
        json.dumps(made_report(error_rate=float("inf"))),
        json.dumps(made_report(duration_s=float("inf"))),
        json.dumps(made_report(started_at="unknown")),
        json.dumps(made_report(comparison={"changes": []})),
        json.dumps(made_report(latency={"p95": 1})),
        json.dumps(
            made_report(timeline=[made_report()["timeline"][0] | {"second": 10**12}])
        ),
    ):
        with pytest.raises(ValueError, match="not the report of a load run"):
            take_in(settings, wrong)
    assert len(history(settings)) == 2


def test_half_a_character_is_replaced(settings: Settings) -> None:
    run_id = take_in(settings, json.dumps(made_report(name="\ud800x \U0001f600")))
    found = saved_report(settings, run_id)
    assert found is not None and found["name"] == "\ufffdx \U0001f600"


def test_the_run_that_just_ended_stays_whatever_the_dates_say(
    settings: Settings,
) -> None:
    for day in (28, 29, 30, 31):
        _keep(settings, day)
    _keep(settings, 1)
    assert prune(settings, "run-1") == ["run-28"]


def test_a_run_of_another_card_is_no_base(settings: Settings, tmp_path: Path) -> None:
    _keep(settings, 1, card_id="other")
    found, problem = to_compare_with(settings, "records", "run-1")
    assert found is None and "a run of the card 'other'" in problem
    # The file of a card is found by the name an export gives it.
    [path] = export(made_report(card_id="my shop"), ["json"], tmp_path / "base")
    assert path.name == "my-shop.json"
    found, _ = to_compare_with(settings, "my shop", str(path.parent))
    assert found is not None


def test_a_run_cut_short_is_no_baseline() -> None:
    assert can_be_baseline(made_report(passed=True, ended="finished"))
    assert not can_be_baseline(made_report(passed=True, ended="max_errors"))
    assert not can_be_baseline(made_report(passed=True, ended="stopped"))
    climb = made_report(passed=False, shape="breakpoint", ended="breakpoint")
    assert can_be_baseline(climb)


# ── two runs ──────────────────────────────────────────────────────────────


def test_a_run_is_worse_only_past_the_tolerance() -> None:
    base = made_report()
    same = compare(made_report(), base)
    assert not same["worse"] and set(_verdicts(same).values()) == {"same"}
    assert not compare(_slower(1.15), base)["worse"]
    slow = compare(_slower(1.3), base)
    assert slow["worse"] and _verdicts(slow)["p95"] == "worse"
    assert not compare(_slower(1.3), base, tolerance=50)["worse"]
    assert _verdicts(compare(_slower(0.5), base))["p95"] == "better"
    rate = compare(made_report(rps=base["rps"] / 2), base)
    assert rate["worse"] and _verdicts(rate)["rps"] == "worse"
    failing = compare(made_report(error_rate=base["error_rate"] + 2), base)
    assert failing["worse"] and _verdicts(failing)["errors"] == "worse"


def test_a_few_milliseconds_are_no_change() -> None:
    base, now = _slower(0.01), _slower(0.05)
    assert now["latency"]["p95"] > 2 * base["latency"]["p95"]
    assert not compare(now, base)["worse"]


def test_one_slow_request_is_seen_behind_the_others() -> None:
    now = made_report()
    now["by_request"][0]["latency"] = {
        name: value * 3 for name, value in now["by_request"][0]["latency"].items()
    }
    comparison = compare(now, made_report())
    assert comparison["worse"]
    worse = [c["scope"] for c in comparison["changes"] if c["verdict"] == "worse"]
    assert worse == ["GET /item"]


def test_runs_that_are_not_alike_say_so() -> None:
    comparison = compare(
        made_report(environment="Staging", peak_users=9), made_report()
    )
    assert comparison["unlike"] == ["environment", "peak_users"]


def test_breakpoint_runs_are_judged_by_the_users_they_took() -> None:
    base = made_report(shape="breakpoint", peak_users=100)
    fewer = compare(_slower(1, shape="breakpoint", peak_users=60), base)
    assert fewer["worse"] and fewer["unlike"] == []
    # More users make slower answers: that is no worse server.
    more = compare(_slower(3, shape="breakpoint", peak_users=300), base)
    assert not more["worse"] and _verdicts(more)["users"] == "better"


def test_the_files_tell_of_the_comparison() -> None:
    report = _slower(1.5, passed=False, thresholds=[], errors=[])
    report["comparison"] = compare(report, made_report())
    root = ElementTree.fromstring(as_junit(report).encode())  # nosec B314
    wrong = [case.get("name") for case in root.iter("testcase") if len(case)]
    assert wrong == [
        "Not worse than before: 95% faster than",
        "Not worse than before: GET /item: 95% faster than",
    ]
    assert "Compared with the run of" in as_html(report)


# ── charts ────────────────────────────────────────────────────────────────


def test_a_trend_has_the_threshold_beside_it(settings: Settings) -> None:
    _keep(settings, 1, thresholds=[])
    _keep(settings, 2)
    charts = trend_charts(history(settings)[::-1])
    assert [len(chart.lines) for chart in charts] == [2, 2, 1]
    limit = charts[0].lines[1]
    assert limit.dashed and list(limit.values) == [None, 50.0]
    drawn = line_chart(
        "Trend",
        [0.0, 1.0],
        charts[0].lines,
        said=lambda place: f"day {place:g} at ten",
        under=lambda place: f"day {place:g}",
    )
    assert "viz-line-limit" in drawn and ">day 1</text>" in drawn
    assert len(re.findall("<title>day . at ten", drawn)) == 2


def test_two_runs_are_drawn_over_each_other() -> None:
    longer = made_report()
    shorter = made_report()
    shorter["timeline"] = shorter["timeline"][:10]
    seconds, charts = both_charts(longer, shorter)
    assert len(seconds) == 20
    for chart in charts:
        assert chart.lines[0].values[15] is not None
        assert chart.lines[1].values[5] is not None
        assert chart.lines[1].values[15] is None  # it had ended
    none = made_report(timeline=[])
    assert both_charts(none, none) == ([], [])


# ── the command ───────────────────────────────────────────────────────────


def test_the_command_compares_with_the_baseline(
    project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    settings = load_settings(project)
    run = ["load", "records", "--quiet"]
    assert main([*run, "--compare", "baseline"]) == 2
    assert "has no baseline" in capsys.readouterr().err
    assert main(["load", "records", "broken", "--compare", "baseline"]) == 2
    assert history(settings) == []  # said before the run, not after it
    assert main([*run, "--set-baseline"]) == 0
    first = history(settings)[0]["run_id"]
    assert baselines(settings) == {"records": first}
    # A baseline no run can keep up with: twenty times as many requests.
    file = settings.load_dir / f"{first}.load.json"
    fast = json.loads(file.read_text("utf-8"))
    file.write_text(json.dumps(fast | {"rps": fast["rps"] * 20}), encoding="utf-8")
    capsys.readouterr()
    assert main([*run, "--compare", "baseline", "--set-baseline"]) == 1
    said = capsys.readouterr().out
    assert "FAILED" in said and "WORSE" in said and "not made the baseline" in said
    assert baselines(settings) == {"records": first}
    newest = saved_report(settings, history(settings)[0]["run_id"])
    assert newest is not None and newest["comparison"]["worse"]


def test_a_climb_that_breaks_passes_when_it_got_as_far(project: Path) -> None:
    settings = load_settings(project)
    run = ["load", "broken", "--quiet", "--shape", "breakpoint", "--users", "2"]
    assert main([*run, "--duration", "8s", "--set-baseline"]) == 1  # it broke
    first = history(settings)[0]["run_id"]
    assert baselines(settings) == {"broken": first}
    assert main([*run, "--duration", "8s", "--compare", "baseline"]) == 0
    file = settings.load_dir / f"{first}.load.json"
    far = json.loads(file.read_text("utf-8")) | {"peak_users": 50}
    file.write_text(json.dumps(far), encoding="utf-8")
    assert main([*run, "--duration", "8s", "--compare", "baseline"]) == 1


def test_a_tolerance_is_a_share(
    project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit):
        main(["load", "records", "--tolerance", "much"])
    assert "--tolerance" in capsys.readouterr().err
    shutil.rmtree(project / ".sentinel", ignore_errors=True)
