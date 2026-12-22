"""Load runs: shapes, numbers, thresholds, virtual users and the load command."""

import json
import socket
import threading
import time
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest
from pydantic import ValidationError

from sentinel.cards import save_card
from sentinel.check import check_card
from sentinel.cli import main
from sentinel.config import Settings, load_settings, validate_values
from sentinel.engine.api import ApiSession, Sent
from sentinel.engine.load import (
    OUT_OF_CONNECTIONS,
    Bucket,
    LoadOptions,
    LoadRun,
    Sample,
    Stage,
    Tally,
    figures,
    judge,
    latency,
    load_problems,
    peak_users,
    percentile,
    request_lines,
    stages_of,
    total_seconds,
    users_at,
)
from sentinel.load_testing import (
    is_production,
    prepare_run,
    progress,
    save_report,
    saved_reports,
    summary,
    with_changes,
)
from sentinel.load_profile import (
    LoadLimits,
    LoadProfile,
    LoadShape,
    limit_ms,
    percent,
    span_seconds,
    think_range,
)
from sentinel.models import Card, Step, StepType
from sentinel.platforms import Platform

SECRET = "tok-0123456789abcdefghij"


# ── a small server to load ────────────────────────────────────────────────


class _Shop:
    """What the test server saw, shared between its threads."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.sessions: set[str] = set()
        self.rows: list[str] = []
        self.made = 0


class _Handler(BaseHTTPRequestHandler):
    shop: _Shop

    def log_message(self, *args: Any) -> None:
        del args

    def _send(
        self, status: int, body: Any, headers: dict[str, str] | None = None
    ) -> None:
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self) -> None:  # pylint: disable=invalid-name
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        with self.shop.lock:
            self.shop.made += 1
            number = self.shop.made
        self._send(200, {"token": SECRET}, {"Set-Cookie": f"sid=s{number}; Path=/"})

    def do_GET(self) -> None:  # pylint: disable=invalid-name
        parts = urlsplit(self.path)
        if parts.path == "/me":
            cookie = self.headers.get("Cookie") or ""
            sid = cookie.removeprefix("sid=")
            if not sid or self.headers.get("Authorization") != f"Bearer {SECRET}":
                self._send(401, {"error": "who are you"})
                return
            with self.shop.lock:
                self.shop.sessions.add(sid)
            self._send(200, {"sid": sid})
        elif parts.path == "/fail":
            self._send(500, {"error": "broken"})
        elif parts.path == "/slow":
            time.sleep(0.05)
            self._send(200, {"ok": True})
        elif parts.path == "/item":
            row = parse_qs(parts.query).get("row", [""])[0]
            with self.shop.lock:
                self.shop.rows.append(row)
            self._send(200, {"row": row})
        else:
            self._send(200, {"ok": True, "secret": SECRET})


@pytest.fixture
def shop() -> Iterator[tuple[str, _Shop]]:
    seen = _Shop()
    handler = type("Handler", (_Handler,), {"shop": seen})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}", seen
    server.shutdown()
    server.server_close()


def _closed_port() -> int:
    with socket.socket() as spare:
        spare.bind(("127.0.0.1", 0))
        return int(spare.getsockname()[1])


def _request(text: str, **options: Any) -> Step:
    return Step(type=StepType.REQUEST, text=text, options=options)


def _check(text: str, **options: Any) -> Step:
    return Step(type=StepType.ASSERT, text=text, options=options)


def _card(base: str, steps: list[Step], **load: Any) -> Card:
    load.setdefault("shape", "custom")
    load.setdefault("stages", [{"duration": "1s", "users": 3}])
    return Card(
        name="Records under load",
        platform=Platform.API,
        start_url=base,
        steps=steps,
        load=LoadProfile.model_validate(load),
    )


def _tally(*samples: Sample) -> Tally:
    tally = Tally()
    for sample in samples:
        tally.add(sample)
    return tally


def _run(card: Card, **options: Any) -> dict[str, Any]:
    return LoadRun(card, LoadOptions(timeout_ms=2000, **options)).run()


# ── how lengths, shares and limits are written ────────────────────────────


class TestWrittenValues:
    @pytest.mark.parametrize(
        ("text", "seconds"),
        [
            ("500ms", 0.5),
            ("30s", 30),
            ("5m", 300),
            ("1h30m", 5400),
            ("2", 2),
            (1.5, 1.5),
        ],
    )
    def test_a_length_of_time(self, text: Any, seconds: float) -> None:
        assert span_seconds(text) == seconds

    @pytest.mark.parametrize(
        "text", ["soon", "5 minutes", "-1s", "8d", "", True, "1m soon"]
    )
    def test_what_is_no_length_of_time(self, text: Any) -> None:
        with pytest.raises(ValueError):
            span_seconds(text)

    def test_a_share(self) -> None:
        assert percent("1%") == 1
        assert percent("0.5 %") == 0.5
        assert percent(3) == 3
        for wrong in ("lots", "101%", "-1"):
            with pytest.raises(ValueError):
                percent(wrong)

    def test_a_time_limit_is_milliseconds_unless_it_says_otherwise(self) -> None:
        assert limit_ms(800) == 800
        assert limit_ms("800ms") == 800
        assert limit_ms("1.5s") == 1500
        assert limit_ms("250") == 250

    def test_a_think_time_is_one_pause_or_a_range(self) -> None:
        assert think_range("1s") == (1, 1)
        assert think_range("500ms-2s") == (0.5, 2)
        with pytest.raises(ValueError):
            think_range("3s-1s")


class TestTheProfile:
    def test_the_custom_shape_needs_stages(self) -> None:
        with pytest.raises(ValidationError, match="needs a list of stages"):
            LoadProfile(shape=LoadShape.CUSTOM)

    def test_stages_belong_to_the_custom_shape(self) -> None:
        with pytest.raises(ValidationError, match="write shape: custom"):
            LoadProfile.model_validate({"stages": [{"duration": "1s", "users": 1}]})

    def test_wrong_values_are_refused(self) -> None:
        for wrong in (
            {"duration": "soon"},
            {"users": 0},
            {"think": "fast"},
            {"thresholds": {"p95": "quick"}},
            {"thresholds": {"errors": "200%"}},
            {"unknown": 1},
        ):
            with pytest.raises(ValidationError):
                LoadProfile.model_validate(wrong)

    def test_the_limits_that_are_set_in_report_order(self) -> None:
        limits = LoadLimits.model_validate({"rps": 5, "p95": "1s", "errors": "1%"})
        assert list(limits.named()) == ["p95", "errors", "rps"]

    def test_a_card_keeps_its_load_settings(self, tmp_path: Path) -> None:
        card = _card("http://shop.example", [_request("GET /records")], think="1s-2s")
        path = tmp_path / "records.card.yaml"
        save_card(card, path)
        text = path.read_text(encoding="utf-8")
        assert "load:" in text and "think: 1s-2s" in text
        assert check_card(path).success


# ── stages ────────────────────────────────────────────────────────────────


class TestStages:
    def test_load_goes_up_holds_and_comes_down(self) -> None:
        profile = LoadProfile(users=10, duration="1m", ramp_up="10s", ramp_down="5s")
        assert stages_of(profile) == [
            Stage("ramp up", 10, 10),
            Stage("hold", 60, 10),
            Stage("ramp down", 5, 0),
        ]

    def test_each_shape_has_its_usual_length(self) -> None:
        assert total_seconds(stages_of(LoadProfile(shape=LoadShape.SMOKE))) == 30
        assert total_seconds(stages_of(LoadProfile(shape=LoadShape.SOAK))) == 3610

    def test_smoke_is_one_user_whatever_the_card_says(self) -> None:
        stages = stages_of(LoadProfile(shape=LoadShape.SMOKE, users=50))
        assert peak_users(stages) == 1

    def test_stress_goes_past_the_users_and_comes_back(self) -> None:
        stages = stages_of(
            LoadProfile(shape=LoadShape.STRESS, users=10, duration="50s", ramp_up="0s")
        )
        holds = [stage.users for stage in stages if stage.name.startswith("hold")]
        assert holds == [10, 15, 20, 30]
        assert stages[-1] == Stage("recovery", 10, 10)

    def test_spike_jumps_from_a_few_to_all(self) -> None:
        stages = stages_of(
            LoadProfile(shape=LoadShape.SPIKE, users=50, duration="100s")
        )
        assert [stage.users for stage in stages] == [5, 5, 50, 50, 5, 5]
        assert users_at(stages, 10) == 5
        assert users_at(stages, 40) == 50

    def test_breakpoint_climbs_to_the_users(self) -> None:
        stages = stages_of(
            LoadProfile(shape=LoadShape.BREAKPOINT, users=100, duration="100s")
        )
        assert users_at(stages, 0) == 1
        assert users_at(stages, 50) == 50
        assert users_at(stages, 100) is None

    def test_custom_stages_are_the_cards_own(self) -> None:
        profile = LoadProfile.model_validate(
            {
                "shape": "custom",
                "stages": [
                    {"duration": "10s", "users": 4},
                    {"duration": 0, "users": 9},
                ],
            }
        )
        stages = stages_of(profile)
        assert users_at(stages, 5) == 2
        assert users_at(stages, 10) is None
        assert peak_users(stages) == 9


# ── numbers and verdicts ──────────────────────────────────────────────────


class TestNumbers:
    def test_percentiles_by_nearest_rank(self) -> None:
        values = list(range(1, 101))
        assert percentile(values, 50) == 50
        assert percentile(values, 95) == 95
        assert percentile(values, 99) == 99
        assert percentile([7], 99) == 7
        assert percentile([], 50) == 0

    def test_the_figures_of_some_times(self) -> None:
        found = latency([30, 10, 20])
        assert found["min"] == 10 and found["max"] == 30 and found["avg"] == 20

    def test_rate_and_errors(self) -> None:
        tally = _tally(
            Sample("GET /", 0, 10), Sample("GET /", 1, 20, ok=False, kind="status 500")
        )
        numbers = figures(tally.select(), 2)
        assert numbers["rps"] == 1 and numbers["error_rate"] == 50
        assert tally.requests == 2 and tally.failed == 1

    def test_answers_are_picked_by_request_and_second(self) -> None:
        tally = _tally(
            Sample("GET /a", 0, 1), Sample("GET /b", 1, 2), Sample("GET /a", 2, 3)
        )
        assert figures(tally.select("GET /a"), 1)["requests"] == 2
        assert figures(tally.select(start=1, end=2), 1)["requests"] == 1

    def test_a_bucket_holds_any_time(self) -> None:
        bucket = Bucket()
        bucket.add(Sample("GET /", 0, -5))
        bucket.add(Sample("GET /", 0, 2**40))
        assert list(bucket.ms) == [0, 2**32 - 1]

    def test_errors_are_grouped_by_kind_and_request(self) -> None:
        tally = _tally(
            Sample("GET /a", 1, 1, ok=False, kind="status 500", example="first"),
            Sample("GET /a", 3, 1, ok=False, kind="status 500", example="second"),
            Sample("GET /b", 2, 1, ok=False, kind="no answer: refused"),
            Sample("GET /a", 2, 1),
        )
        errors = tally.errors()
        assert errors[0] == {
            "kind": "status 500",
            "line": "GET /a",
            "count": 2,
            "first_second": 1,
            "example": "first",
        }
        assert len(errors) == 2

    def test_the_timeline_has_every_second(self) -> None:
        tally = _tally(Sample("GET /", 2, 5))
        for second, users in {0: 1, 1: 2, 2: 2}.items():
            tally.running(second, users)
        rows = tally.timeline()
        assert [row["second"] for row in rows] == [0, 1, 2]
        assert rows[2]["requests"] == 1 and rows[1]["users"] == 2

    def test_limits_are_judged(self) -> None:
        numbers = figures(
            _tally(Sample("GET /", 0, 100), Sample("GET /", 0, 300)).select(), 1
        )
        verdicts = judge(
            LoadLimits.model_validate({"p95": "200ms", "errors": "1%", "rps": 1}),
            numbers,
        )
        assert [(v["name"], v["passed"]) for v in verdicts] == [
            ("p95", False),
            ("errors", True),
            ("rps", True),
        ]


# ── what a load run can be made of ────────────────────────────────────────


class TestWhatCanBeLoaded:
    def test_a_step_in_a_browser_cannot(self) -> None:
        card = _card(
            "http://shop.example",
            [_request("GET /"), Step(type=StepType.NAVIGATE, text="open /")],
        )
        assert any("browser" in problem for problem in load_problems(card))

    def test_a_card_without_requests_cannot(self) -> None:
        card = _card("http://shop.example", [])
        assert any("no request" in problem for problem in load_problems(card))

    def test_a_breakpoint_needs_a_threshold(self) -> None:
        card = _card(
            "http://shop.example", [_request("GET /")], shape="breakpoint", stages=[]
        )
        assert any("threshold" in problem for problem in load_problems(card))

    def test_requests_are_named_as_written(self) -> None:
        card = _card(
            "http://x", [_request("GET /orders/{{order}}"), _request("POST /orders")]
        )
        assert request_lines(card) == ["GET /orders/{{order}}", "POST /orders"]

    def test_too_many_users_are_refused(self) -> None:
        card = _card(
            "http://x", [_request("GET /")], stages=[{"duration": "1s", "users": 50}]
        )
        with pytest.raises(ValueError, match="at most 10"):
            LoadRun(card, LoadOptions(max_users=10))

    def test_check_names_a_threshold_for_no_request(self, tmp_path: Path) -> None:
        card = _card(
            "http://x",
            [_request("GET /records")],
            requests={"GET /nothing": {"p95": 100}},
        )
        path = tmp_path / "records.card.yaml"
        save_card(card, path)
        found = check_card(path)
        assert any("GET /nothing" in error for error in found.errors)

    def test_check_warns_of_a_run_that_cannot_fail(self, tmp_path: Path) -> None:
        path = tmp_path / "records.card.yaml"
        save_card(_card("http://x", [_request("GET /records")]), path)
        found = check_card(path)
        assert found.success and any("no thresholds" in w for w in found.warnings)


# ── running ───────────────────────────────────────────────────────────────


class TestRunning:
    def test_every_user_is_a_client_of_its_own(self, shop: tuple[str, _Shop]) -> None:
        base, seen = shop
        card = _card(
            base,
            [
                _request(
                    "POST /login", body={"name": "ada"}, save={"token": "body.token"}
                ),
                _request("GET /me", headers={"Authorization": "Bearer {{token}}"}),
                _check("the session is there", check="body", name="sid"),
            ],
            thresholds={"errors": "0%"},
        )
        report = _run(card)
        assert report["passed"], report
        assert report["failed"] == 0 and report["requests"] > 6
        assert report["peak_users"] == 3
        # Each user kept the cookie it was given, and was not handed another's.
        assert 3 <= len(seen.sessions) <= seen.made
        assert [item["line"] for item in report["by_request"]] == [
            "POST /login",
            "GET /me",
        ]
        assert report["profile"]["shape"] == "custom"

    def test_a_failed_check_fails_the_request_before_it(
        self, shop: tuple[str, _Shop]
    ) -> None:
        base, _ = shop
        card = _card(
            base,
            [
                _request("GET /ok"),
                _check("it is broken", check="body", name="ok", expected="false"),
            ],
            thresholds={"errors": "5%"},
        )
        report = _run(card)
        assert not report["passed"]
        assert report["error_rate"] == 100
        assert report["errors"][0]["kind"] == "check failed: it is broken"

    def test_a_bad_status_is_counted_by_its_code(self, shop: tuple[str, _Shop]) -> None:
        base, _ = shop
        report = _run(_card(base, [_request("GET /fail")]))
        assert report["errors"][0]["kind"] == "status 500"
        assert report["status_codes"] == {"500": report["failed"]}

    def test_no_answer_is_an_error_of_its_own(self) -> None:
        card = _card(f"http://127.0.0.1:{_closed_port()}", [_request("GET /")])
        report = _run(card)
        assert report["failed"] == report["requests"] > 0
        # Refused at once on most systems; Windows tries again until the time
        # runs out. Either way no answer came.
        assert report["errors"][0]["kind"].startswith("no answer: ")

    def test_secrets_never_show_in_an_error(self, shop: tuple[str, _Shop]) -> None:
        base, _ = shop
        card = _card(
            base,
            [
                _request("GET /ok", save={"api_token": "body.secret"}),
                _check(
                    "the token is another", check="body", name="secret", expected="nope"
                ),
            ],
        )
        report = _run(card)
        assert report["errors"]
        assert SECRET not in json.dumps(report)

    def test_data_rows_are_shared_out_in_turn(self, shop: tuple[str, _Shop]) -> None:
        base, seen = shop
        card = _card(
            base,
            [_request("GET /item?row={{name}}")],
            stages=[{"duration": 0, "users": 1}, {"duration": "2s", "users": 1}],
            think="50ms",
        )
        card.data = [{"name": "a"}, {"name": "b"}, {"name": "c"}]
        _run(card)
        assert seen.rows[:3] == ["a", "b", "c"]

    def test_a_skip_check_that_holds_ends_the_turn_well(
        self, shop: tuple[str, _Shop]
    ) -> None:
        base, _ = shop
        card = _card(
            base,
            [
                _request("GET /ok"),
                _check("already done", check="body", name="ok", skip_rest=True),
                _request("GET /fail"),
            ],
            thresholds={"errors": "0%"},
        )
        report = _run(card)
        assert report["passed"] and report["failed"] == 0
        assert [item["requests"] > 0 for item in report["by_request"]] == [True, False]
        assert report["failed_iterations"] == 0

    def test_a_breakpoint_is_not_a_low_rate(self) -> None:
        card = _card(
            "http://x",
            [_request("GET /")],
            shape="breakpoint",
            stages=[],
            thresholds={"rps": 50},
        )
        assert any("rps" in problem for problem in load_problems(card))

    def test_a_breakpoint_ignores_its_lowest_rate_while_it_climbs(
        self, shop: tuple[str, _Shop]
    ) -> None:
        base, _ = shop
        card = _card(
            base,
            [_request("GET /ok")],
            shape="breakpoint",
            stages=[],
            users=2,
            duration="6s",
            think="200ms",
            thresholds={"errors": "1%", "rps": 100_000},
        )
        report = _run(card)
        assert report["breakpoint"] is None and report["ended"] == "finished"

    def test_the_length_leaves_out_the_wait_for_the_last_answers(
        self, shop: tuple[str, _Shop]
    ) -> None:
        base, _ = shop
        stages = [{"duration": 0, "users": 2}, {"duration": "1s", "users": 2}]
        card = _card(base, [_request("GET /slow")], stages=stages)
        report = _run(card)
        assert report["duration_s"] < 1.5

    def test_a_computer_out_of_connections_is_named(
        self, shop: tuple[str, _Shop], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        base, _ = shop

        def no_connection(_: ApiSession, request: Any, *args: Any) -> Sent:
            return Sent(
                problem="[Errno 49] Can't assign requested address", url=request.url
            )

        monkeypatch.setattr(ApiSession, "send", no_connection)
        report = _run(_card(base, [_request("GET /ok")]))
        assert report["errors"][0]["kind"] == f"no answer: {OUT_OF_CONNECTIONS}"
        assert any(
            "ran out of connections" in warning for warning in report["warnings"]
        )

    def test_too_many_errors_end_the_run(self, shop: tuple[str, _Shop]) -> None:
        base, _ = shop
        card = _card(
            base,
            [_request("GET /fail")],
            stages=[{"duration": "20s", "users": 2}],
            max_errors=5,
        )
        began = time.monotonic()
        report = _run(card)
        assert report["ended"] == "max_errors"
        assert time.monotonic() - began < 10

    def test_a_breakpoint_stops_where_it_breaks(self, shop: tuple[str, _Shop]) -> None:
        base, _ = shop
        card = _card(
            base,
            [_request("GET /slow")],
            shape="breakpoint",
            stages=[],
            users=20,
            duration="30s",
            thresholds={"p50": "1ms"},
        )
        report = _run(card)
        assert report["ended"] == "breakpoint" and not report["passed"]
        assert report["breakpoint"]["threshold"] == "p50"
        assert report["breakpoint"]["users"] >= 1
        assert report["duration_s"] < 15

    def test_a_run_can_be_stopped(self, shop: tuple[str, _Shop]) -> None:
        base, _ = shop
        stages = [{"duration": 0, "users": 2}, {"duration": "30s", "users": 2}]
        card = _card(base, [_request("GET /ok")], stages=stages)
        run = LoadRun(card, LoadOptions(timeout_ms=2000))
        threading.Timer(1.2, run.stop).start()
        report = run.run()
        assert report["ended"] == "stopped" and report["duration_s"] < 10
        assert report["requests"] > 0

    def test_the_run_says_how_it_goes(self, shop: tuple[str, _Shop]) -> None:
        base, _ = shop
        ticks: list[dict[str, Any]] = []
        card = _card(
            base, [_request("GET /ok")], stages=[{"duration": "2.5s", "users": 2}]
        )
        _run(card, on_tick=ticks.append)
        assert ticks and ticks[-1]["users"] == 2 and ticks[-1]["of"] == 2
        assert "users    2" in progress(ticks[-1])

    def test_a_smoke_run_fails_on_one_error(self, shop: tuple[str, _Shop]) -> None:
        base, _ = shop
        card = _card(
            base, [_request("GET /fail")], shape="smoke", stages=[], duration="1s"
        )
        report = _run(card)
        assert report["peak_users"] == 1 and not report["passed"]

    def test_stage_figures_are_kept(self, shop: tuple[str, _Shop]) -> None:
        base, _ = shop
        card = _card(
            base,
            [_request("GET /ok")],
            stages=[{"duration": "1s", "users": 1}, {"duration": "1s", "users": 2}],
        )
        report = _run(card)
        assert [stage["name"] for stage in report["stages"]] == ["stage 1", "stage 2"]


# ── the run as the command line and the web app start it ──────────────────


class TestStartingARun:
    def test_production_is_named_as_such(self) -> None:
        assert is_production("Production") and is_production(" prod ")
        assert not is_production("Staging")

    def test_a_card_without_load_settings_gets_the_usual_ones(self) -> None:
        card = Card(name="x", platform=Platform.API, steps=[_request("GET /")])
        changed = with_changes(card, {"users": 3, "duration": "5s", "shape": None})
        assert changed.load is not None
        assert changed.load.users == 3 and changed.load.shape is LoadShape.LOAD

    def test_another_shape_replaces_the_cards_stages(self) -> None:
        card = _card("http://x", [_request("GET /")])
        assert with_changes(card, {"shape": "spike"}).load.stages == []  # type: ignore[union-attr]

    def test_wrong_changes_are_refused(self) -> None:
        card = _card("http://x", [_request("GET /")])
        with pytest.raises(ValueError, match="not valid"):
            with_changes(card, {"duration": "soon"})

    def test_production_is_refused_unless_it_is_meant(self, settings: Settings) -> None:
        card = _card("http://x", [_request("GET /")])
        refused = prepare_run(card, settings, "Production")
        assert refused.run is None and "real users" in refused.problem
        assert prepare_run(card, settings, "Production", allow_production=True).run

    def test_a_missing_secret_is_named(self, settings: Settings) -> None:
        card = _card("http://x", [_request("GET /", headers={"X-Key": "{{key}}"})])
        card.secrets = {"key": "SHOP_LOAD_KEY_UNSET"}
        ready = prepare_run(card, settings)
        assert ready.run is None and "SHOP_LOAD_KEY_UNSET" in ready.problem

    def test_reports_are_kept_and_read_back(
        self, settings: Settings, shop: tuple[str, _Shop]
    ) -> None:
        base, _ = shop
        report = _run(_card(base, [_request("GET /ok")], thresholds={"p99": "5s"}))
        path = save_report(settings, report, "20260101-000000-abcdef")
        assert path.parent == settings.load_dir
        assert saved_reports(settings)[0]["run_id"] == "20260101-000000-abcdef"
        assert saved_reports(settings, "another") == []
        text = summary(report)
        assert text.startswith("PASSED") and "GET /ok" in text and "p99" in text

    def test_the_limit_on_users_is_a_setting(self, tmp_path: Path) -> None:
        (tmp_path / "pyproject.toml").write_text(
            "[tool.sentinel.load]\nmax_users = 7\n"
        )
        assert load_settings(tmp_path).load.max_users == 7
        assert validate_values({"load": {"max_users": 0}})


class TestTheCommand:
    @pytest.fixture
    def project(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
        (tmp_path / "pyproject.toml").write_text("[tool.sentinel]\n")
        (tmp_path / "cards").mkdir()
        monkeypatch.chdir(tmp_path)
        monkeypatch.delenv("SENTINEL_ENV", raising=False)
        return tmp_path

    def _save(self, project: Path, card: Card) -> None:
        save_card(card, project / "cards" / "records.card.yaml")

    def test_a_run_within_its_thresholds_passes(
        self, project: Path, shop: tuple[str, _Shop], capsys: pytest.CaptureFixture[str]
    ) -> None:
        base, _ = shop
        self._save(
            project, _card(base, [_request("GET /ok")], thresholds={"errors": "0%"})
        )
        out = project / "report.json"
        assert main(["load", "records", "--quiet", "--json", str(out)]) == 0
        assert "PASSED" in capsys.readouterr().out
        assert json.loads(out.read_text())["passed"]
        assert list((project / ".sentinel" / "load").glob("*.load.json"))

    def test_a_broken_threshold_fails_the_command(
        self, project: Path, shop: tuple[str, _Shop]
    ) -> None:
        base, _ = shop
        self._save(
            project, _card(base, [_request("GET /fail")], thresholds={"errors": "1%"})
        )
        assert main(["load", "records", "--quiet"]) == 1

    def test_the_command_changes_the_cards_settings(
        self, project: Path, shop: tuple[str, _Shop], capsys: pytest.CaptureFixture[str]
    ) -> None:
        base, _ = shop
        self._save(project, _card(base, [_request("GET /ok")]))
        code = main(
            ["load", "records", "--quiet", "--shape", "smoke", "--duration", "1s"]
        )
        assert code == 0
        assert "(smoke, up to 1 users" in capsys.readouterr().out

    def test_what_cannot_run_is_a_usage_error(
        self, project: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert main(["load", "nothing"]) == 2
        self._save(project, _card("http://x", [_request("GET /")]))
        assert main(["load", "records", "--env", "Production"]) == 2
        assert (
            main(
                [
                    "load",
                    "records",
                    "--shape",
                    "load",
                    "--users",
                    "9",
                    "--max-users",
                    "3",
                ]
            )
            == 2
        )
        assert main(["load", "records", "--duration", "soon"]) == 2
        err = capsys.readouterr().err
        assert "no card 'nothing'" in err and "real users" in err and "at most 3" in err


def test_a_part_the_run_ended_in_is_as_long_as_it_was() -> None:
    card = _card(
        "http://127.0.0.1:9",
        [Step(type=StepType.REQUEST, text="GET /item", options={"url": "/item"})],
        stages=[
            {"duration": "5s", "users": 1},
            {"duration": "60s", "users": 1},
            {"duration": "60s", "users": 1},
        ],
    )
    run = LoadRun(card)
    for second in range(15):
        for _ in range(10):
            run.tally.add(Sample("GET /item", second, 5))
    parts = run.report("2026-12-01T10:00:00+00:00", 15.0)["stages"]
    assert [(p["name"], p["to_s"], p["rps"]) for p in parts] == [
        ("stage 1", 5.0, 10.0),
        ("stage 2", 15.0, 10.0),
    ]
