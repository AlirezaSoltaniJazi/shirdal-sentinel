"""Pausing, continuing and stopping a run, and starting at a later data row."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from sentinel.cards import CardStore
from sentinel.compiler.compiler import Compiler
from sentinel.config import Settings
from sentinel.engine import control
from sentinel.engine.control import PAUSE, RUN, STOP, Gate, read_request, write_request
from sentinel.engine.driver import PlaywrightDriver
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.models import Card, CompiledNavigate, Step, StepType
from sentinel.results import CardResult, Status
from sentinel.runs import failed_rows, skipped_rows
from sentinel.ui.pages import card_editor
from sentinel.ui.run_control import RunHandle, ask, poll
from sentinel.ui.run_progress import progress_text, row_summary


def scripted(*requests: str) -> Callable[[], str]:
    """A control that gives the listed requests in turn, then repeats the last."""
    left = list(requests)

    def read() -> str:
        return left.pop(0) if len(left) > 1 else left[0]

    return read


def rows_card(site_url: str) -> Card:
    """Two rule steps, so no Claude is needed, run for three rows."""
    return Card(
        id="rows",
        name="Rows",
        start_url=f"{site_url}/index.html",
        data=[{"word": "Record"}, {"word": "Shop"}, {"word": "Record Shop"}],
        steps=[
            Step(type=StepType.NAVIGATE, text="open the shop"),
            Step(
                type=StepType.ASSERT,
                text="the title has {{word}}",
                options={"check": "title", "expected": "{{word}}"},
            ),
        ],
    )


class TestRequests:
    def test_request_file_round_trip(self, tmp_path: Path) -> None:
        path = tmp_path / "run" / "control"
        assert read_request(path) == RUN  # nothing asked yet
        for request in (PAUSE, STOP, RUN):
            write_request(path, request)
            assert read_request(path) == request
        path.write_text("nonsense")
        assert read_request(path) == RUN
        assert [item.name for item in path.parent.iterdir()] == ["control"]

    def test_a_request_is_left_though_the_run_is_reading_the_file(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Windows moves no file onto one that is open: tried again a moment later.
        path = tmp_path / "control"
        write_request(path, PAUSE)
        move, refused = Path.replace, [0]

        def busy(self: Path, target: Path) -> Path:
            if refused[0] < 3:
                refused[0] += 1
                raise PermissionError("the file is in use")
            return move(self, target)

        monkeypatch.setattr(Path, "replace", busy)
        monkeypatch.setattr(control.time, "sleep", lambda seconds: None)
        write_request(path, STOP)
        assert read_request(path) == STOP and refused[0] == 3
        refused[0] = -1000
        with pytest.raises(PermissionError):
            write_request(path, RUN)

    def test_gate_waits_out_a_pause(self) -> None:
        told: list[str] = []
        naps: list[float] = []
        gate = Gate(scripted(PAUSE, PAUSE, PAUSE, RUN), told.append, naps.append)
        assert not gate.closed()
        assert told == ["run_paused", "run_resumed"] and len(naps) == 3

    def test_stop_while_paused_is_final(self) -> None:
        told: list[str] = []
        gate = Gate(scripted(PAUSE, STOP, RUN), told.append, lambda seconds: None)
        assert gate.closed() and gate.closed()  # a later 'run' does not undo it
        assert told == ["run_paused"]

    def test_gate_without_a_control_never_closes(self) -> None:
        assert not Gate(None).closed()


class TestRunner:
    def _run(
        self,
        driver: PlaywrightDriver,
        settings: Settings,
        card: Card,
        events: list[dict[str, Any]] | None = None,
        **options: Any,
    ) -> CardResult:
        sink = events.append if events is not None else None
        runner = CardRunner(
            driver,
            Compiler(settings, None),
            RunOptions(timeout_ms=2000, **options),
            sink,
        )
        return runner.run(card)

    def test_stop_in_the_middle_of_a_row(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        control = scripted(RUN, RUN, RUN, STOP)
        result = self._run(driver, settings, rows_card(site_url), control=control)
        assert result.status is Status.STOPPED and not result.passed
        assert [(step.row, step.status.value) for step in result.steps] == [
            (0, "passed"),
            (0, "passed"),
            (1, "passed"),
            (1, "skipped"),
        ]
        assert result.resume_row == 1
        assert result.error is not None and "row 2 of 3" in result.error
        assert row_summary(result.to_dict()) == "1 of 2 rows passed"

    def test_stop_between_rows_reports_nothing_for_the_next_row(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        control = scripted(RUN, RUN, STOP)
        result = self._run(driver, settings, rows_card(site_url), control=control)
        assert [step.row for step in result.steps] == [0, 0]
        assert result.stopped and result.resume_row == 1

    def test_continue_from_the_row_that_was_stopped(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        result = self._run(driver, settings, rows_card(site_url), first_row=1)
        assert result.passed and result.resume_row is None
        assert [step.row for step in result.steps] == [1, 1, 2, 2]
        assert result.steps[0].row_label == "word=Shop"

    def test_only_the_rows_that_failed_are_run_again(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = rows_card(site_url)
        card.data[0]["word"] = card.data[2]["word"] = "Bakery"  # not in the title
        first = self._run(driver, settings, card)
        failed = failed_rows(first.to_dict()["steps"])
        assert failed == [0, 2] and first.status is Status.FAILED
        card.data[0]["word"] = "Record"  # row 1 is put right, row 3 is not
        again = self._run(driver, settings, card, only_rows=tuple(failed))
        assert [(step.row, step.status.value) for step in again.steps] == [
            (0, "passed"),
            (0, "passed"),
            (2, "passed"),
            (2, "failed"),
        ]
        assert failed_rows(again.to_dict()["steps"]) == [2]

    def test_a_row_whose_work_is_already_done_is_skipped_not_failed(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = rows_card(site_url)
        card.data = [{"word": "Record"}, {"word": "Bakery"}]
        card.steps[1].text = "skip the row when the title already has {{word}}"
        card.steps[1].options["skip_rest"] = True
        card.steps.append(
            Step(
                type=StepType.ASSERT,
                text="the title has Shop",
                options={"check": "title", "expected": "Shop"},
            )
        )
        result = self._run(driver, settings, card)
        assert [(step.row, step.status.value) for step in result.steps] == [
            (0, "passed"),
            (0, "skipped"),  # the title has Record: nothing to do for this row
            (0, "skipped"),
            (1, "passed"),
            (1, "passed"),  # no Bakery in the title: the row goes on
            (1, "passed"),
        ]
        assert result.passed and result.steps[1].skip_rest
        assert result.steps[1].message.startswith("Already done")
        assert result.steps[4].message.startswith("Not done yet")
        steps = result.to_dict()["steps"]
        assert skipped_rows(steps) == [0] and failed_rows(steps) == []
        assert row_summary({"steps": steps}) == (
            "1 of 2 rows passed, 1 skipped as already done"
        )

    def test_stop_while_running_chosen_rows_offers_no_row_to_continue_from(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        result = self._run(
            driver,
            settings,
            rows_card(site_url),
            only_rows=(2, 0, 7),  # out of order, and one that does not exist
            control=scripted(RUN, RUN, STOP),
        )
        assert [step.row for step in result.steps] == [0, 0]
        assert result.stopped and result.resume_row is None
        assert result.error is not None and "row 3" in result.error

    def test_pause_then_continue_finishes_the_run(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        events: list[dict[str, Any]] = []
        control = scripted(RUN, PAUSE, PAUSE, RUN)
        result = self._run(
            driver, settings, rows_card(site_url), events, control=control
        )
        assert result.passed and len(result.steps) == 6
        kinds = [event["event"] for event in events]
        paused = kinds.index("run_paused")
        # The pause falls between the first and the second step of row 1.
        assert kinds[paused - 1] == "step_finished"
        assert kinds[paused + 1 : paused + 3] == ["run_resumed", "step_started"]

    def test_stop_on_a_card_without_rows(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = rows_card(site_url)
        card.data = []
        card.steps[1].options["expected"] = "Record"
        result = self._run(driver, settings, card, control=scripted(RUN, STOP))
        assert [step.status.value for step in result.steps] == ["passed", "skipped"]
        assert result.stopped and result.resume_row is None
        assert result.error == "You stopped this run before it finished."


class TestWebApp:
    def _handle(self, tmp_path: Path) -> RunHandle:
        return RunHandle(
            run_id="r1",
            card_id="control-card",
            events_path=tmp_path / "events.jsonl",
            log_path=tmp_path / "pytest.log",
            control_path=tmp_path / "control",
        )

    def test_requests_reach_the_run_and_its_answers_come_back(
        self, tmp_path: Path
    ) -> None:
        handle = self._handle(tmp_path)
        handle.rows, handle.row, handle.phase, handle.current = 170, 11, "running", 2
        assert progress_text(handle, 8) == "Row 12 of 170: running step 3 of 8…"
        ask(handle, PAUSE)
        assert handle.control_path is not None
        assert read_request(handle.control_path) == PAUSE
        assert progress_text(handle, 8).endswith("Pausing after this step…")
        handle.events_path.write_text('{"event": "run_paused"}\n')
        assert poll(handle) and handle.paused
        assert progress_text(handle, 8).startswith("Paused at row 12 of 170.")
        ask(handle, RUN)
        with handle.events_path.open("a") as events:
            events.write('{"event": "run_resumed"}\n')
        assert poll(handle) and not handle.paused
        ask(handle, STOP)
        assert progress_text(handle, 8).endswith("Stopping after this step…")
        assert read_request(handle.control_path) == STOP

    def test_a_card_saved_during_the_run_is_noticed(self, tmp_path: Path) -> None:
        handle = self._handle(tmp_path)
        handle.events_path.write_text('{"event": "card_saved", "card_id": "c"}\n')
        assert poll(handle) and handle.card_saves == 1 and not handle.finished

    def test_settings_changed_during_a_run_survive_its_end(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        store = CardStore(tmp_path)
        monkeypatch.setattr(card_editor, "get_cards", lambda: store)
        card = Card(
            name="Window", steps=[Step(type=StepType.NAVIGATE, text="open a.test")]
        )
        store.save(card)
        editor = card_editor.CardEditor(card)
        # A run works on its own copy of the file and writes compiled steps...
        copy = store.get(card.id).card
        assert copy is not None
        copy.steps[0].compiled = CompiledNavigate(url="https://a.test")
        store.save(copy)
        # ...while the page is switched to a hidden browser window.
        card.session.headless = True
        editor.reload()
        assert editor.card is card and card.session.headless
        assert card.steps[0].compiled == CompiledNavigate(url="https://a.test")
        assert editor.save(notify=False)
        saved = store.get(card.id).card
        assert saved is not None and saved.session.headless

    def test_a_finished_run_takes_no_more_requests(self, tmp_path: Path) -> None:
        handle = self._handle(tmp_path)
        handle.summary = {"status": "passed"}
        ask(handle, STOP)
        assert handle.request == RUN
        assert handle.control_path is not None and not handle.control_path.exists()

    def test_only_rows_whose_every_step_passed_count(self) -> None:
        steps = [
            {"row": 0, "status": "passed"},
            {"row": 1, "status": "failed"},
            {"row": 1, "status": "skipped"},
            {"row": 2, "status": "passed"},
            {"row": 2, "status": "skipped"},
        ]
        assert row_summary({"steps": steps}) == "1 of 3 rows passed"
        assert row_summary({"steps": [{"row": None, "status": "passed"}]}) == ""


class TestSoftAndHardChecks:
    def card(self, site_url: str, soft: bool) -> Card:
        """Three checks of the shop's title; the first and the third are wrong."""

        def title(expected: str, **more: Any) -> Step:
            options = {"check": "title", "expected": expected}
            return Step(
                type=StepType.ASSERT,
                text=f"title has {expected}",
                options=options,
                **more,
            )

        return Card(
            id="checks",
            name="Checks",
            start_url=f"{site_url}/index.html",
            steps=[
                Step(type=StepType.NAVIGATE, text="open the shop"),
                title("Bakery", soft=soft),
                title("Record"),
                title("Butcher", soft=soft),
                title("Shop"),
            ],
        )

    def run(
        self, driver: PlaywrightDriver, settings: Settings, card: Card
    ) -> CardResult:
        runner = CardRunner(
            driver, Compiler(settings, None), RunOptions(timeout_ms=1000)
        )
        return runner.run(card)

    def test_a_hard_check_that_fails_skips_what_follows(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        result = self.run(driver, settings, self.card(site_url, soft=False))
        assert [step.status.value for step in result.steps] == [
            "passed",
            "failed",
            "skipped",
            "skipped",
            "skipped",
        ]
        assert not any(step.soft for step in result.steps)
        assert result.status is Status.FAILED

    def test_a_soft_check_that_fails_lets_the_run_go_on(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        result = self.run(driver, settings, self.card(site_url, soft=True))
        # Both wrong titles are reported in one run, and the right ones are checked.
        assert [step.status.value for step in result.steps] == [
            "passed",
            "failed",
            "passed",
            "failed",
            "passed",
        ]
        assert [step.soft for step in result.steps] == [False, True, False, True, False]
        assert result.steps[1].message == (
            "Expected title contains 'Bakery', but got: Record Shop "
            "This is a soft check, so the run went on."
        )
        # The card fails all the same: a soft check is still a check.
        assert result.status is Status.FAILED

    def test_a_soft_check_that_passes_is_like_any_other(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = self.card(site_url, soft=True)
        card.steps = [card.steps[0], card.steps[2].model_copy(update={"soft": True})]
        result = self.run(driver, settings, card)
        assert result.passed and not result.steps[1].soft
        assert result.steps[1].message == ""

    def test_a_soft_check_that_cannot_run_at_all_still_stops_the_row(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = self.card(site_url, soft=True)
        # Not compiled, and no Claude to compile it: an error, not a failed check.
        card.steps[1] = Step(type=StepType.ASSERT, text="the logo is there", soft=True)
        result = self.run(driver, settings, card)
        assert [step.status.value for step in result.steps] == [
            "passed",
            "error",
            "skipped",
            "skipped",
            "skipped",
        ]

    def test_only_a_check_can_be_soft(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        missing = {"verb": "click", "locator": {"strategy": "css", "value": "#nope"}}
        action = Step(type=StepType.ACTION, text="click it", options=missing, soft=True)
        assert not action.is_soft()
        assert Step(type=StepType.ACCESSIBILITY, text="scan", soft=True).is_soft()
        card = self.card(site_url, soft=False)
        card.steps[1] = action
        result = self.run(driver, settings, card)
        assert [step.status.value for step in result.steps][1:3] == [
            "failed",
            "skipped",
        ]

    def test_a_failed_soft_check_fails_its_data_row_but_not_the_ones_after(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = rows_card(site_url)
        card.data = [{"word": "Bakery"}, {"word": "Shop"}]
        card.steps[1].soft = True
        card.steps.append(
            card.steps[1].model_copy(update={"id": "last", "soft": False})
        )
        card.steps[2].options = {"check": "title", "expected": "Record"}
        result = self.run(driver, settings, card)
        statuses = [(step.row, step.status.value) for step in result.steps]
        assert statuses == [
            (0, "passed"),
            (0, "failed"),
            (0, "passed"),  # the step after the soft check still ran
            (1, "passed"),
            (1, "passed"),
            (1, "passed"),
        ]
        assert failed_rows([step.to_dict() for step in result.steps]) == [0]
