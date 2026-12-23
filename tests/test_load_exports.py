"""A load report as a file: HTML, JSON, CSV and JUnit XML, and the command
that writes them."""

import csv
import io
import json
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

import pytest
from playwright.sync_api import Browser
from test_load_web import load_card, made_report

from sentinel.cards import CardStore
from sentinel.cli import main
from sentinel.config import load_settings
from sentinel.engine.load import LoadRun, Sample
from sentinel.i18n import speaking
from sentinel.load_command import _cards_named
from sentinel.load_exports import (
    FORMATS,
    as_html,
    as_json,
    as_junit,
    export,
    file_name,
    formats_of,
    requests_csv,
    timeline_csv,
)

ODD = "<script>alert(1)</script> & \"Söhne\""


def test_the_formats_that_are_asked_for() -> None:
    assert formats_of("html, JUnit,html") == ["html", "junit"]
    assert formats_of("") == []
    with pytest.raises(ValueError, match="'pdf' is no format"):
        formats_of("html,pdf")


def test_files_are_named_after_the_card(tmp_path: Path) -> None:
    written = export(made_report(), list(FORMATS), tmp_path / "new" / "folder")
    assert [path.name for path in written] == [
        "records.html",
        "records.json",
        "records-requests.csv",
        "records-timeline.csv",
        "records.junit.xml",
    ]
    assert file_name({"card_id": "../a b"}) == "a-b"


def test_json_has_all_of_it() -> None:
    report = made_report(name=ODD)
    assert json.loads(as_json(report)) == report
    assert report["format"] == 1


def test_csv_has_each_request_and_each_second() -> None:
    report = made_report()
    report["timeline"][3] |= {"requests": 0, "p50": 0.0, "p95": 0.0, "p99": 0.0}
    rows = list(csv.DictReader(io.StringIO(requests_csv(report))))
    assert [row["request"] for row in rows] == ["GET /item", "all"]
    assert rows[1]["requests"] == "100" and rows[1]["failed"] == "5"
    assert float(rows[1]["p95_ms"]) == report["latency"]["p95"]
    seconds = list(csv.DictReader(io.StringIO(timeline_csv(report))))
    assert len(seconds) == 20 and seconds[4]["requests"] == "5"
    assert seconds[3]["p95_ms"] == ""  # nothing was answered: no time


def _tests(report: dict[str, Any]) -> list[tuple[str, str | None]]:
    root = ElementTree.fromstring(as_junit(report).encode())  # nosec B314
    cases = list(root.iter("testcase"))
    wrong = [case.find("failure") for case in cases]
    assert root.get("tests") == str(len(cases))
    assert root.get("failures") == str(sum(1 for item in wrong if item is not None))
    return [
        (case.get("name") or "", None if item is None else item.get("message"))
        for case, item in zip(cases, wrong)
    ]


def test_junit_has_a_test_for_each_threshold() -> None:
    # The p95 of the made report is past its 50 ms; its 5% of errors are allowed.
    report = made_report()
    actual = next(v["actual"] for v in report["thresholds"] if v["name"] == "p95")
    assert _tests(report) == [
        ("Load, 4 users", None),
        ("95% faster than 50 ms", f"was {actual:.0f} ms"),
        ("Failed at most 20%", None),
    ]


def test_junit_fails_for_what_no_threshold_says() -> None:
    report = made_report(thresholds=[], passed=False)
    assert _tests(report) == [("Load, 4 users", "5 x status 500")]
    silent = report | {"errors": [], "warnings": ["No request was answered."]}
    assert _tests(silent) == [("Load, 4 users", "No request was answered.")]
    assert _tests(made_report(thresholds=[], passed=True)) == [("Load, 4 users", None)]


def test_junit_can_be_read_whatever_the_texts_hold() -> None:
    report = made_report(name=ODD + "\x00\x1b", passed=False, thresholds=[])
    report["errors"][0]["kind"] = "bad \x08 'quote' \" <b>"
    root = ElementTree.fromstring(as_junit(report).encode())  # nosec B314
    assert next(root.iter("testsuite")).get("name") == ODD


def _broken_climb() -> dict[str, Any]:
    """A breakpoint run whose p95 broke at the end, and held over the whole."""
    card = load_card(shape="breakpoint", thresholds={"p95": "500ms", "rps": 9000})
    run = LoadRun(card)
    for second in range(100):
        run.tally.running(second, second + 1)
        run.tally.add(Sample("GET /item", second, 900 if second > 97 else 20, True))
    run._look_for_break(95, 100.0, 60)
    return run.report("2026-12-01T10:00:00+00:00", 100.0)


def test_a_breakpoint_run_says_what_broke() -> None:
    report = _broken_climb()
    assert report["latency"]["p95"] < 500 and not report["passed"]
    assert _tests(report)[1:] == [("95% faster than 500 ms", "was 900 ms")]
    page = as_html(report)
    assert "It broke at 60 users" in page and "900 ms" in page


def test_a_lowest_rate_fails_no_breakpoint_run() -> None:
    run = LoadRun(load_card(shape="breakpoint", thresholds={"p95": "5s", "rps": 9000}))
    run.tally.running(0, 1)
    run.tally.add(Sample("GET /item", 0, 20, True))
    run.stop("finished")
    report = run.report("2026-12-01T10:00:00+00:00", 5.0)
    assert report["passed"]
    assert [problem for _, problem in _tests(report)] == [None, None]


def test_half_a_character_in_an_answer_is_written(tmp_path: Path) -> None:
    report = made_report()
    report["errors"][0]["example"] = 'answered {"a": "\ud800"}'
    paths = export(report, list(FORMATS), tmp_path)
    assert all(path.read_text(encoding="utf-8") for path in paths)
    assert json.loads((tmp_path / "records.json").read_text("utf-8")) == report


@pytest.mark.parametrize("code", ("en", "fa"))
def test_the_page_needs_nothing_else(
    browser: Browser, tmp_path: Path, code: str
) -> None:
    report = made_report(name=ODD, warnings=["Careful <b>"])
    report["errors"][0]["example"] = "<img src=x onerror=alert(1)>"
    file = tmp_path / "report.html"
    with speaking(code):
        file.write_text(as_html(report), encoding="utf-8")
    context = browser.new_context(viewport={"width": 1000, "height": 800})
    page = context.new_page()
    asked: list[str] = []
    page.on("request", lambda request: asked.append(request.url))
    page.goto(file.as_uri())
    assert asked == [file.as_uri()]  # nothing from the network
    assert page.locator("script, img, b:has-text('Careful')").count() == 0
    assert page.locator("h1").inner_text() == ODD
    assert page.locator("svg.viz-lines").count() == 3
    assert page.locator("html").get_attribute("dir") == (
        "rtl" if code == "fa" else "ltr"
    )
    wide = page.evaluate("document.documentElement.scrollWidth")
    assert wide <= 1000
    context.close()


# ── the command ───────────────────────────────────────────────────────────


@pytest.fixture(name="project")
def fixture_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, site_url: str
) -> Path:
    """A project with two load cards, one that fails, and a card without."""
    (tmp_path / "pyproject.toml").write_text("[tool.sentinel]\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    settings = load_settings(tmp_path)
    store = CardStore(settings.cards_dir, settings.local_cards_dir)
    short = {"duration": "1s", "ramp_up": "0s", "users": 1, "think": "50ms"}
    good = load_card(site_url, **short)
    good.steps[0].options["url"] = "/api/records"
    bad = load_card(site_url, **short, thresholds={"errors": "0%"})
    bad.id, bad.steps[0].options["url"] = "broken", "/api/nothing"
    plain = load_card(site_url)
    plain.id, plain.load = "plain", None
    for card in (good, bad, plain):
        store.save(card)
    return tmp_path


def test_a_folder_runs_every_card_with_load_settings(
    project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    cards = load_settings(project).local_cards_dir
    if not list(cards.glob("*.yaml")):
        cards = load_settings(project).cards_dir
    # One of the two fails, and so the command does, after both ran.
    assert main(["load", str(cards), "--quiet", "--export", "json,junit"]) == 1
    names = sorted(path.name for path in (project / "load-report").iterdir())
    assert names == [
        "broken.json",
        "broken.junit.xml",
        "records.json",
        "records.junit.xml",
    ]
    said = capsys.readouterr().out
    assert said.count("Written: load-report/") == 4 and "plain" not in said


def test_what_the_command_cannot_do_is_said_before_a_run(
    project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (project / "empty").mkdir()
    for arguments, problem in (
        (["empty"], "No card in 'empty' has load settings"),
        (["records", "nobody"], "There is no card 'nobody'"),
        (["records", "--export", "pdf"], "'pdf' is no format"),
        (["records", "broken", "--json", "x.json"], "--json is for one card"),
    ):
        assert main(["load", *arguments]) == 2
        assert problem in capsys.readouterr().err
    assert not load_settings(project).load_dir.exists()


def test_a_card_that_cannot_be_read_is_not_left_out_silently(
    project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = load_settings(project).local_cards_dir
    assert folder is not None
    (folder / "odd.card.yaml").write_text("name: Odd\nnothing: 1\n", encoding="utf-8")
    assert main(["load", str(folder), "--quiet"]) == 2
    assert "odd.card.yaml is invalid" in capsys.readouterr().err
    assert not load_settings(project).load_dir.exists()


def test_cards_with_the_same_id(project: Path) -> None:
    settings = load_settings(project)
    store = CardStore(settings.cards_dir, settings.local_cards_dir)
    assert settings.local_cards_dir is not None
    text = (settings.local_cards_dir / "records.card.yaml").read_text("utf-8")
    # A personal card is used in place of the permanent one of the same name.
    (settings.cards_dir / "records.card.yaml").write_text(text, encoding="utf-8")
    cards, problem = _cards_named([str(settings.cards_dir)], store)
    assert (sorted(card.id for card in cards), problem) == (["broken", "records"], "")
    # Any other two would write their reports over each other.
    (settings.cards_dir / "more").mkdir()
    twin = settings.cards_dir / "more" / "records.card.yaml"
    twin.write_text(text, encoding="utf-8")
    cards, problem = _cards_named([str(settings.cards_dir)], store)
    assert not cards and "Two cards have the id 'records'" in problem


def test_ctrl_c_leaves_out_the_cards_after(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def interrupted(*_: Any) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(LoadRun, "_watch", interrupted)
    monkeypatch.setattr("sentinel.engine.load.REPORT_S", 0.3)
    assert main(["load", "records", "broken", "--quiet"]) == 1
    assert "the cards after this one did not run" in capsys.readouterr().err
    assert len(list(load_settings(project).load_dir.glob("*.load.json"))) == 1
