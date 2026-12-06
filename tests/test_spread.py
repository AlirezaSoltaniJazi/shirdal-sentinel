"""Running cards on several devices or browsers: plans, weights and runs."""

import threading
from pathlib import Path

import pytest

from sentinel import spread
from sentinel.cli import main
from sentinel.config import load_settings
from sentinel.engine.device import lane_ports
from sentinel.models import Card, Step, StepType
from sentinel.platforms import Platform
from sentinel.pytest_plugin import on_target
from sentinel.spread import (
    BY_COUNT,
    BY_STEPS,
    BY_TIME,
    PARALLEL,
    SEQUENTIAL,
    SPREAD,
    Job,
    Target,
)

PIXEL = Target(Platform.ANDROID, "Pixel_9")
TABLET = Target(Platform.ANDROID, "Tablet")
IPHONE = Target(Platform.IOS, "SIM-1")


def _card(card_id: str, steps: int = 1, platform: Platform = Platform.ANDROID) -> Card:
    return Card(
        id=card_id,
        name=card_id,
        platform=platform,
        steps=[Step(type=StepType.NAVIGATE, text="Go") for _ in range(steps)],
    )


def _job(card_id: str, weight: float, platform: Platform = Platform.ANDROID) -> Job:
    return Job(Path(f"{card_id}.card.yaml"), card_id, platform, weight)


class TestTargets:
    def test_a_target_is_a_browser_a_written_out_device_or_a_device_found(
        self,
    ) -> None:
        def find(text: str) -> Target | None:
            return PIXEL if text == "Pixel 9" else None

        assert spread.parse_target("firefox", find) == Target(Platform.WEB, "firefox")
        assert spread.parse_target("ios:SIM-1", find) == IPHONE
        assert spread.parse_target(" Pixel 9 ", find) == PIXEL
        with pytest.raises(ValueError, match="'Nokia'"):
            spread.parse_target("Nokia", find)
        assert PIXEL.label == "android:Pixel_9"

    def test_a_lane_is_told_its_device_or_browser(self, tmp_path: Path) -> None:
        settings = load_settings(tmp_path)
        lane, browser = on_target(settings, "android:Pixel_9", 2)
        assert (lane.mobile.device, lane.mobile.lane, browser) == ("Pixel_9", 2, "")
        lane, _ = on_target(settings, "ios:SIM-1", 1)
        assert lane.mobile.ios_device == "SIM-1"
        lane, browser = on_target(settings, "web:firefox", 1)
        assert lane.browser.name == browser == "firefox"
        assert on_target(settings, None, 0)[0] == settings
        with pytest.raises(pytest.UsageError):
            on_target(settings, "phone", 1)

    def test_lanes_on_one_computer_keep_their_ports_apart(self) -> None:
        assert lane_ports(0, ios=False) == {} and lane_ports(0, ios=True) == {}
        first, second = lane_ports(1, ios=False), lane_ports(2, ios=False)
        assert first["appium:systemPort"] != second["appium:systemPort"]
        assert set(first.values()).isdisjoint(second.values())
        assert lane_ports(1, ios=True)["appium:wdaLocalPort"] == 8101


class TestWeights:
    def test_by_time_a_card_weighs_its_median_and_a_new_one_its_steps(self) -> None:
        cards = [
            (Path("a"), _card("a", steps=2)),
            (Path("b"), _card("b", steps=4)),
            (Path("new"), _card("new", steps=3)),
        ]
        # a: median of its last five runs, the sixth is too old to count.
        durations = {"a": [10.0, 12.0, 11.0, 50.0, 9.0, 1000.0], "b": [20.0]}
        jobs = {job.card_id: job.weight for job in spread.weights(cards, durations)}
        assert jobs["a"] == 11.0 and jobs["b"] == 20.0
        # The pace of the cards that ran: 31 s over 6 steps.
        assert jobs["new"] == pytest.approx(3 * 31 / 6)

    def test_with_no_runs_at_all_a_step_takes_a_few_seconds(self) -> None:
        jobs = spread.weights([(Path("a"), _card("a", steps=3))], {}, BY_TIME)
        assert jobs[0].weight == 3 * spread.SECONDS_PER_STEP

    def test_by_steps_rows_count_and_by_count_every_card_is_the_same(self) -> None:
        rows = _card("rows", steps=2).model_copy(update={"data": [{"x": "1"}] * 3})
        cards = [(Path("rows"), rows), (Path("one"), _card("one"))]
        assert [j.weight for j in spread.weights(cards, {}, BY_STEPS)] == [6.0, 1.0]
        assert [j.weight for j in spread.weights(cards, {}, BY_COUNT)] == [1.0, 1.0]
        with pytest.raises(ValueError):
            spread.weights(cards, {}, "luck")


class TestPlans:
    # Cards 1 to 3 take ten minutes, cards 4 and 5 nine.
    JOBS = [_job(f"card-{n}", 600 if n <= 3 else 540) for n in range(1, 6)]

    def test_spread_puts_the_longest_first_where_there_is_least(self) -> None:
        lanes = spread.plan(self.JOBS, [PIXEL, TABLET], SPREAD)
        assert [[job.card_id for job in lane.jobs] for lane in lanes] == [
            ["card-1", "card-3"],
            ["card-2", "card-4", "card-5"],
        ]
        # 28 minutes, the best two devices can do, instead of 48 on one.
        assert spread.expected(lanes, SPREAD) == 1680

    def test_parallel_and_sequential_run_every_card_on_every_target(self) -> None:
        for mode in (PARALLEL, SEQUENTIAL):
            lanes = spread.plan(self.JOBS, [PIXEL, TABLET], mode)
            assert [lane.target for lane in lanes] == [PIXEL, TABLET]
            assert all(len(lane.jobs) == 5 for lane in lanes)
        assert spread.expected(lanes, SEQUENTIAL) == 2 * 2880
        assert (
            spread.expected(spread.plan(self.JOBS, [PIXEL], PARALLEL), PARALLEL) == 2880
        )

    def test_a_card_runs_only_on_targets_of_its_platform(self) -> None:
        jobs = [
            _job("app", 10),
            _job("ios", 10, Platform.IOS),
            _job("api", 1, Platform.API),
        ]
        lanes = spread.plan(jobs, [PIXEL, TABLET, IPHONE], SPREAD)
        assert [(lane.number, lane.label) for lane in lanes] == [
            (1, "android:Pixel_9"),
            (3, "ios:SIM-1"),
        ]
        # The API card has no target: it is left out, and the plan says so.
        left = spread.left_out(jobs, [PIXEL, TABLET, IPHONE])
        assert [job.card_id for job in left] == ["api"]
        said = spread.describe(lanes, SPREAD, left=left)
        assert said.startswith("spread: 2 lane(s), about 10 s")
        assert "left out" in said and "--on api" in said and said.endswith(": api")
        with pytest.raises(ValueError):
            spread.plan(jobs, [PIXEL], "random")

    def test_only_the_platforms_picked_run_and_api_runs_once(self) -> None:
        jobs = [
            _job("app", 10),
            _job("ios", 10, Platform.IOS),
            _job("api-1", 1, Platform.API),
            _job("api-2", 2, Platform.API),
        ]
        lanes = spread.plan(jobs, [PIXEL, spread.API], PARALLEL)
        assert [(lane.label, [j.card_id for j in lane.jobs]) for lane in lanes] == [
            ("android:Pixel_9", ["app"]),
            ("api", ["api-1", "api-2"]),
        ]
        left = spread.left_out(jobs, [PIXEL, spread.API])
        assert [job.card_id for job in left] == ["ios"]
        # Nothing to aim an API card at: its lane is only told its number.
        assert spread.lane_flags(lanes[1]) == ["--sentinel-lane", "2"]
        assert "--on api" not in spread.describe(lanes, PARALLEL, left=left)

    def test_the_cards_of_files_and_folders_each_once(self, tmp_path: Path) -> None:
        (tmp_path / "more").mkdir()
        for name in ("a", "more/b"):
            (tmp_path / f"{name}.card.yaml").write_text(
                "name: X\nsteps:\n- type: navigate\n  text: open x.com\n",
                encoding="utf-8",
            )
        (tmp_path / "broken.card.yaml").write_text("name: [", encoding="utf-8")
        (tmp_path / "notes.txt").write_text("", encoding="utf-8")
        missing = Path("typo.card.yaml")  # as typed: pytest runs elsewhere
        found, unloaded = spread.cards_in([tmp_path, tmp_path / "a.card.yaml", missing])
        assert missing.absolute() in unloaded
        assert sorted(card.id for _, card in found) == ["a", "b"]
        # Not left out: pytest says what is wrong with them, and the run fails.
        assert sorted(path.name for path in unloaded) == [
            "broken.card.yaml",
            "typo.card.yaml",
        ]


class TestRuns:
    def _launch(self, codes: dict[str, int] | None = None):  # type: ignore[no-untyped-def]
        ran: list[tuple[str, list[str]]] = []
        lock = threading.Lock()

        def launch(command, root, label, say):  # type: ignore[no-untyped-def]
            cards = [part for part in command if part.endswith(".card.yaml")]
            with lock:
                ran.append((label, cards))
            say(f"[{label}] ran {len(cards)}")
            return max((codes or {}).get(card, 0) for card in cards)

        return ran, launch

    def test_sequential_runs_one_lane_after_another(self, tmp_path: Path) -> None:
        lanes = spread.plan(TestPlans.JOBS, [PIXEL, TABLET], SEQUENTIAL)
        ran, launch = self._launch()
        said: list[str] = []
        code = spread.execute(lanes, SEQUENTIAL, ["-q"], tmp_path, said.append, launch)
        assert code == 0 and [label for label, _ in ran] == [PIXEL.label, TABLET.label]
        assert [len(cards) for _, cards in ran] == [5, 5]
        assert said == ["[android:Pixel_9] ran 5", "[android:Tablet] ran 5"]

    def test_spread_runs_every_card_once_and_says_a_failure(
        self, tmp_path: Path
    ) -> None:
        lanes = spread.plan(TestPlans.JOBS, [PIXEL, TABLET], SPREAD)
        ran, launch = self._launch({"card-4.card.yaml": 1})
        code = spread.execute(lanes, SPREAD, [], tmp_path, lambda _: None, launch)
        assert code == 1
        cards = sorted(card for _, done in ran for card in done)
        assert cards == sorted(job.path.name for job in TestPlans.JOBS)
        assert all(len(done) == 1 for _, done in ran)

    @pytest.mark.parametrize("mode", [SEQUENTIAL, PARALLEL, SPREAD])
    def test_a_file_that_does_not_load_fails_the_run(
        self, tmp_path: Path, mode: str
    ) -> None:
        lanes = spread.plan(TestPlans.JOBS, [PIXEL, TABLET], mode)
        ran, launch = self._launch({"broken.card.yaml": 1})
        broken = [Path("broken.card.yaml")]
        code = spread.execute(
            lanes, mode, [], tmp_path, lambda _: None, launch, unloaded=broken
        )
        assert code == 1
        assert ran[0] == (spread.NOT_LOADED, ["broken.card.yaml"])
        assert sum(1 for label, _ in ran if label == spread.NOT_LOADED) == 1
        assert "not loaded" in spread.describe(lanes, mode, broken)
        assert "broken.card.yaml" in spread.describe(lanes, mode, broken)

    def test_parallel_gives_each_lane_its_cards_in_one_go(self, tmp_path: Path) -> None:
        lanes = spread.plan(TestPlans.JOBS, [PIXEL, TABLET], PARALLEL)
        ran, launch = self._launch()
        assert (
            spread.execute(lanes, PARALLEL, [], tmp_path, lambda _: None, launch) == 0
        )
        assert sorted(label for label, _ in ran) == [PIXEL.label, TABLET.label]

    def test_a_lane_is_told_its_number_and_target(self) -> None:
        assert spread.parse_target("api", lambda _: None) == spread.API
        lane = spread.Lane(2, PIXEL)
        assert spread.lane_flags(lane) == [
            "--sentinel-lane",
            "2",
            "--sentinel-on",
            "android:Pixel_9",
        ]
        assert spread.lane_flags(spread.Lane(1, None)) == ["--sentinel-lane", "1"]


class TestTheCommand:
    def _project(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
        monkeypatch.chdir(tmp_path)
        (tmp_path / "pyproject.toml").write_text(
            '[tool.sentinel]\ncards_dir = "cards"\n', encoding="utf-8"
        )
        cards = tmp_path / "cards"
        cards.mkdir()
        return cards

    def test_the_plan_names_a_card_file_that_does_not_load(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        cards = self._project(tmp_path, monkeypatch)
        (cards / "good.card.yaml").write_text(
            "name: Good\nsteps:\n- type: navigate\n  text: open x.com\n",
            encoding="utf-8",
        )
        (cards / "broken.card.yaml").write_text("name: [", encoding="utf-8")
        assert main(["run", "--on", "chromium", "--plan"]) == 0
        said = capsys.readouterr().out
        assert "web:chromium" in said and "good" in said
        assert "not loaded" in said and "broken.card.yaml" in said

    @pytest.mark.parametrize(
        "given", [["--plan"], ["--mode", "spread"], ["--balance", "steps"]]
    )
    def test_the_options_of_several_targets_need_on(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        given: list[str],
    ) -> None:
        # Without --on they would be ignored, and every card would run.
        self._project(tmp_path, monkeypatch)
        assert main(["run", *given]) == 2
        assert "go with --on" in capsys.readouterr().err

    def test_a_target_named_twice_runs_once_and_other_platforms_are_left_out(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        cards = self._project(tmp_path, monkeypatch)
        (cards / "web.card.yaml").write_text(
            "name: Web\nsteps:\n- type: navigate\n  text: open x.com\n",
            encoding="utf-8",
        )
        (cards / "api.card.yaml").write_text(
            "name: Api\nplatform: api\nsteps:\n- type: navigate\n  text: GET /\n",
            encoding="utf-8",
        )
        assert main(["run", "--on", "chromium", "--on", "chromium", "--plan"]) == 0
        said = capsys.readouterr().out
        assert said.count("web:chromium") == 1
        assert "left out" in said and "--on api" in said
        assert main(["run", "--on", "chromium", "--on", "api", "--plan"]) == 0
        said = capsys.readouterr().out
        assert "  api (" in said and "left out" not in said

    def test_with_no_cards_it_says_so_and_fails_as_pytest_does(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        self._project(tmp_path, monkeypatch)
        assert main(["run", "--on", "chromium"]) == pytest.ExitCode.NO_TESTS_COLLECTED
        assert "No cards to run." in capsys.readouterr().out


def test_the_panel_offers_api_and_runs_the_command_it_shows() -> None:
    from sentinel.ui.components.run_several import command, target_options

    assert target_options([])["api"] == "API"
    line = command(["api", "firefox"], [], SPREAD, BY_TIME, only_plan=True)
    assert line[-9:] == [
        "--on",
        "api",
        "--on",
        "firefox",
        "--mode",
        "spread",
        "--balance",
        "time",
        "--plan",
    ]


def test_a_card_page_offers_only_what_runs_its_platform() -> None:
    from sentinel.devices import EMULATOR, SIMULATOR, Device
    from sentinel.ui.components.run_several import (
        ONE_CARD_MODES,
        RunSeveral,
        target_options,
    )

    listed = [
        Device(Platform.ANDROID, EMULATOR, "Pixel_9", "Pixel 9", "Android 16"),
        Device(Platform.IOS, SIMULATOR, "A1B2", "iPhone 17", "iOS 26.5"),
    ]
    assert list(target_options(listed, Platform.ANDROID)) == ["android:Pixel_9"]
    assert list(target_options(listed, Platform.IOS)) == ["ios:A1B2"]
    web = target_options(listed, Platform.WEB)
    assert "chromium" in web and not any(":" in key for key in web)
    assert "api" not in web
    # The Test distribution page offers everything.
    everything = target_options(listed)
    assert {"android:Pixel_9", "ios:A1B2", "chromium", "api"} <= set(everything)
    # One card is not shared out: it runs on every target, at once or in turn.
    assert RunSeveral(Path("."), {"c": "C"}, Platform.WEB).modes == ONE_CARD_MODES
    assert SPREAD not in ONE_CARD_MODES
    assert SPREAD in RunSeveral(Path("."), {"c": "C"}).modes
