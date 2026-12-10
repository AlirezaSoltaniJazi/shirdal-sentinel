"""Web-app logic that needs no browser: summaries, time formatting, run events."""

import asyncio
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sentinel.accessibility import LEVEL_NOTES
from sentinel.describe import describe_compiled, describe_step, step_state
from sentinel.pytest_plugin import format_result
from sentinel.system_info import sentinel_version
from sentinel.results import CardResult, Status, StepResult
from sentinel.models import (
    AccessibilityWatch,
    Check,
    CompiledAccessibility,
    CompiledAction,
    CompiledAssert,
    CompiledNavigate,
    Impact,
    Locator,
    Match,
    Step,
    StepMeta,
    StepType,
    Strategy,
    Target,
    Verb,
)
from sentinel.ui.components.accessibility_form import (
    FAIL_CHOICES,
    GUIDE_LINK,
    set_step_option,
    set_watch_fail,
    step_standard_choices,
    watch_fail_key,
)
from sentinel.runs import pass_to_show, run_passes
from sentinel.ui.formatting import local_time, time_ago
from sentinel.ui.guide import anchor_of, guide_sections, split_sections
from sentinel.ui import own_address
from sentinel.ui.layout import NAV_FOOT, NAV_GROUPS, NAV_ITEMS, version_label
from sentinel.ui.run_control import ACTIVE, RunHandle, poll

FIELD = Target(
    primary=Locator(strategy=Strategy.CSS, value="#q"), description="the search field"
)
TITLES = Target(primary=Locator(strategy=Strategy.ROLE, value="heading", level=3))


class TestDescribe:
    def test_actions(self) -> None:
        fill = CompiledAction(verb=Verb.FILL, target=FIELD, value="Box", submit=True)
        assert (
            describe_compiled(fill)
            == 'Type "Box" into the search field, then press Enter'
        )
        assert (
            describe_compiled(CompiledAction(verb=Verb.PRESS, value="Escape"))
            == "Press Escape"
        )
        assert describe_compiled(CompiledAction(verb=Verb.CLICK, target=FIELD)) == (
            "Click the search field"
        )

    def test_assertions(self) -> None:
        each = CompiledAssert(
            check=Check.EACH_TEXT, target=TITLES, expected="box", first=5
        )
        assert describe_compiled(each) == (
            'Each of the first 5 role=heading level=3 contains "box"'
        )
        count = CompiledAssert(
            check=Check.COUNT, target=TITLES, expected="3", match=Match.AT_LEAST
        )
        assert (
            describe_compiled(count)
            == "The number of role=heading level=3 is at least 3"
        )
        image = CompiledAssert(check=Check.BACKGROUND_IMAGE, target=FIELD, negate=True)
        assert describe_compiled(image) == "The search field has no background image"
        there = CompiledAssert(check=Check.VISIBLE, target=FIELD, skip_rest=True)
        assert describe_compiled(there) == (
            "Skip the steps after this one when: The search field is visible"
        )
        hidden = CompiledAssert(check=Check.HIDDEN, target=FIELD)
        assert describe_compiled(hidden) == "The search field is hidden"
        title = CompiledAssert(check=Check.TITLE, expected="Shop", match=Match.EQUALS)
        assert describe_compiled(title) == 'The page title is exactly "Shop"'

    def test_navigate_and_accessibility(self) -> None:
        assert (
            describe_compiled(CompiledNavigate(url="https://a.test"))
            == "Open https://a.test"
        )
        scan = CompiledAccessibility(
            standard="wcag22aa", fail_on=Impact.SERIOUS, scope="main"
        )
        assert describe_compiled(scan) == (
            "Accessibility scan inside main: WCAG 2.2 AA, fails on serious or worse"
        )


class TestAccessibilityChoices:
    def test_a_step_follows_its_wording_until_a_choice_is_made(self) -> None:
        step = Step(type=StepType.ACCESSIBILITY, text="page meets WCAG 2.2 AAA")
        choices = step_standard_choices(step.text)
        first = next(iter(choices))
        assert choices[first] == "As the step text says (WCAG 2.2 AAA)"
        assert "wcag21aa" in choices and "best-practice" in choices
        set_step_option(step, "standard", "wcag21a")
        set_step_option(step, "fail_on", "serious")
        assert step.options == {"standard": "wcag21a", "fail_on": "serious"}
        set_step_option(step, "standard", first)
        assert step.options == {"fail_on": "serious"}

    def test_never_failing_is_one_of_the_fail_choices_of_a_card(self) -> None:
        watch = AccessibilityWatch(fail_on=Impact.SERIOUS)
        assert watch_fail_key(watch) == "serious"
        set_watch_fail(watch, "never")
        assert watch.report_only and watch.fail_on is Impact.SERIOUS
        assert watch_fail_key(watch) == "never"
        set_watch_fail(watch, "critical")
        assert not watch.report_only and watch.fail_on is Impact.CRITICAL
        assert set(FAIL_CHOICES) == {impact.value for impact in Impact}

    def test_a_scan_made_by_the_run_does_not_replace_its_step(
        self, tmp_path: Path
    ) -> None:
        events = tmp_path / "events.jsonl"
        lines = [
            {"event": "step_finished", "index": 0, "status": "passed"},
            {"event": "step_finished", "index": 0, "status": "failed", "auto": True},
        ]
        events.write_text("".join(json.dumps(line) + "\n" for line in lines))
        handle = RunHandle("run", "card", events, tmp_path / "log")
        assert poll(handle)
        assert handle.steps[0]["status"] == "passed"
        assert [scan["status"] for scan in handle.scans[0]] == ["failed"]


class TestRunsOfACard:
    def step(self, status: str = "passed", **more: Any) -> dict[str, Any]:
        return {"status": status, "index": 0} | more

    def test_a_card_that_ran_once_has_one_run(self) -> None:
        (only,) = run_passes([self.step(), self.step("failed")])
        assert (only.number, only.label, only.status) == (1, "", "failed")
        assert run_passes([]) == []

    def test_one_run_per_language_and_data_row(self) -> None:
        steps = [
            self.step(language="en-GB", row=0, row_label="word=a"),
            self.step(language="en-GB", row=0, auto=True),
            self.step(language="en-GB", row=1, row_label="word=b"),
            self.step(language="de-DE", row=0, row_label="word=a"),
            self.step("failed", language="de-DE", row=0),
            self.step("skipped", language="de-DE", row=0),
            self.step("skipped", language="de-DE", row=1, skip_rest=True),
        ]
        passes = run_passes(steps)
        assert [(item.number, item.label, len(item.steps)) for item in passes] == [
            (1, "en-GB · row 1", 2),
            (2, "en-GB · row 2", 1),
            (3, "de-DE · row 1", 3),
            (4, "de-DE · row 2", 1),
        ]
        assert [item.status for item in passes] == [
            "passed",
            "passed",
            "failed",
            "skipped",
        ]
        assert passes[0].row_label == "word=a"
        # The page opens on the first run that did not pass.
        assert pass_to_show(passes) == 2
        assert pass_to_show(passes[:2]) == 0

    def test_rows_without_languages_and_languages_without_rows(self) -> None:
        rows = run_passes([self.step(row=0), self.step(row=1)])
        assert [item.label for item in rows] == ["row 1", "row 2"]
        languages = run_passes(
            [self.step(language="fr-FR"), self.step("error", language="es-ES")]
        )
        assert [(item.label, item.status) for item in languages] == [
            ("fr-FR", "passed"),
            ("es-ES", "error"),
        ]


class TestGuide:
    def test_the_guide_is_cut_into_linked_sections(self) -> None:
        sections = guide_sections()
        anchors = [section.anchor for section in sections]
        assert len(anchors) == len(set(anchors)) >= 6
        # The card editor links to this section by name.
        assert GUIDE_LINK == "/guide#accessibility" and "accessibility" in anchors
        assert "record-a-flow" in anchors
        assert all(section.body for section in sections)

    def test_headings_inside_a_section_stay_in_it(self) -> None:
        text = "intro\n## One thing\nfirst\n### Detail\nmore\n## Two\nsecond\n"
        one, two = split_sections(text)
        assert (one.title, one.anchor) == ("One thing", "one-thing")
        assert one.body == "first\n### Detail\nmore"
        assert (two.title, two.body) == ("Two", "second")
        assert (
            anchor_of("What a scan cannot tell you!") == "what-a-scan-cannot-tell-you"
        )

    def test_the_guide_names_every_level(self) -> None:
        body = next(s.body for s in guide_sections() if s.anchor == "accessibility")
        for level, note in LEVEL_NOTES.items():
            assert f"| {level} | {note.split('.')[0]}" in body

    def test_the_guide_is_in_the_navigation(self) -> None:
        assert ("Guide", "/guide", "menu_book") in NAV_ITEMS

    def test_every_page_has_one_place_in_the_menu(self) -> None:
        links = [link for _, link, _ in NAV_ITEMS]
        assert len(links) == len(set(links))
        for group, items in NAV_GROUPS:
            # A group short enough to take in at a glance.
            assert 1 <= len(items) <= 7, group
        # Help and setup stand at the foot, apart from the work.
        assert [label for label, _, _ in NAV_FOOT] == ["Guide", "Settings", "System"]
        # Several devices at once is run, beside the devices.
        run = dict(NAV_GROUPS)["Run"]
        assert [label for label, _, _ in run] == ["Devices", "Test distribution"]
        # A check of one page, without a card, stands apart from the runs.
        checks = dict(NAV_GROUPS)["Checks"]
        assert [label for label, _, _ in checks] == ["Accessibility", "Localization"]

    def test_the_top_bar_shows_the_version_under_the_name(self) -> None:
        assert version_label() == f"v{sentinel_version()}"
        assert re.fullmatch(r"v\d+\.\d+\.\d+", version_label())


class TestSoftChecks:
    def test_a_soft_check_says_so_under_its_step(self) -> None:
        title = CompiledAssert(check=Check.TITLE, expected="Shop", match=Match.EQUALS)
        step = Step(type=StepType.ASSERT, text="the title is Shop", compiled=title)
        assert describe_step(step) == 'The page title is exactly "Shop"'
        step.soft = True
        assert describe_step(step) == (
            'The page title is exactly "Shop" · soft check: the run goes on if it fails'
        )
        assert describe_step(Step(type=StepType.ASSERT, text="new", soft=True)) == (
            " · soft check: the run goes on if it fails"
        )

    def test_the_text_report_marks_a_soft_check_that_failed(self) -> None:
        result = CardResult(card_id="c", name="Card")
        result.steps = [
            StepResult(
                0, "a", "assert", "the title is right", Status.FAILED, soft=True
            ),
            StepResult(1, "b", "assert", "the heading is right", Status.PASSED),
        ]
        text = format_result(result)
        assert (
            "1. [FAIL] assert: the title is right (soft check: the run went on)" in text
        )
        assert "2. [PASS] assert: the heading is right" in text


class TestStepState:
    def test_states(self) -> None:
        action = Step(type=StepType.ACTION, text="click Save")
        assert step_state(action) == "stale"
        assert step_state(Step(type=StepType.NAVIGATE, text="open a.test")) == "rule"
        action.compiled = CompiledAction(verb=Verb.CLICK, target=FIELD)
        action.meta = StepMeta(source_hash=action.source_hash(), compiled_at="now")
        assert step_state(action) == "ready"
        action.meta.needs_review = True
        assert step_state(action) == "review"
        action.text = "click Cancel"
        assert step_state(action) == "stale"


class TestFormatting:
    def test_time_ago(self) -> None:
        now = datetime(2026, 11, 16, 12, 0, tzinfo=UTC)
        assert time_ago("2026-11-16T11:59:30+00:00", now) == "just now"
        assert time_ago("2026-11-16T11:15:00+00:00", now) == "45 min ago"
        assert time_ago("2026-11-16T07:00:00+00:00", now) == "5 h ago"
        assert time_ago("2026-11-15T07:00:00+00:00", now) == "1 day ago"
        assert time_ago("2026-11-01T07:00:00", now) == "15 days ago"
        assert time_ago("not a date", now) == "not a date"

    def test_local_time_keeps_bad_input(self) -> None:
        assert "2026" in local_time("2026-11-16T11:59:30+00:00")
        assert local_time("???") == "???"


class TestPoll:
    def _handle(self, tmp_path: Path) -> RunHandle:
        return RunHandle(
            run_id="r1",
            card_id="c1",
            events_path=tmp_path / "events.jsonl",
            log_path=tmp_path / "pytest.log",
        )

    def test_follows_events_incrementally(self, tmp_path: Path) -> None:
        handle = self._handle(tmp_path)
        ACTIVE["c1"] = handle
        assert not poll(handle)  # no file yet
        with handle.events_path.open("a") as events:
            events.write(json.dumps({"event": "step_started", "index": 0}) + "\n")
            events.write(json.dumps({"event": "step_compiling", "index": 0}) + "\n")
            events.write('{"event": "step_fin')  # half-written line
        assert poll(handle)
        assert (handle.current, handle.phase, handle.steps) == (0, "compiling", {})
        with handle.events_path.open("a") as events:
            events.write('ished", "index": 0, "status": "passed"}\n')
            done = {
                "event": "card_finished",
                "status": "passed",
                "steps": [{"index": 0}],
            }
            events.write(json.dumps(done) + "\n")
        assert poll(handle)
        assert handle.finished and handle.phase == "finished"
        assert handle.summary is not None and handle.summary["status"] == "passed"
        assert "c1" not in ACTIVE
        assert not poll(handle)

    def test_dead_process_is_reported(self, tmp_path: Path) -> None:
        class Dead:
            returncode = 4

        handle = self._handle(tmp_path)
        handle.process = Dead()  # type: ignore[assignment]
        handle.log_path.write_text("ERROR: file not found")
        assert poll(handle)
        assert handle.failure is not None and "file not found" in handle.failure


class TestOnlyItsOwnAddress:
    NAMES = own_address.own_names("127.0.0.1", ["tests.example"])

    def test_the_name_in_a_host(self) -> None:
        assert own_address.host_name("127.0.0.1:8080") == "127.0.0.1"
        assert own_address.host_name("LocalHost:8080") == "localhost"
        assert own_address.host_name("localhost") == "localhost"
        assert own_address.host_name("[::1]:8080") == "::1"
        assert own_address.host_name("[::1]") == "::1"

    def test_a_number_of_the_network_and_its_own_names_are_this_computer(
        self,
    ) -> None:
        for name in ("127.0.0.1", "192.168.1.20", "::1", "localhost", "tests.example"):
            assert own_address.is_own(name, self.NAMES), name
        # A name from elsewhere can be made to point here; it is still not ours.
        for name in ("evil.example", "127.0.0.1.evil.example", "localhost.evil", ""):
            assert not own_address.is_own(name, self.NAMES), name

    def test_a_request_to_another_name_is_refused(self) -> None:
        refusal = own_address.refusal
        assert refusal("GET", "127.0.0.1:8080", "", self.NAMES) == ""
        assert refusal("GET", "localhost:8080", "", self.NAMES) == ""
        assert refusal("GET", "tests.example", "", self.NAMES) == ""
        assert refusal("GET", "evil.example:8080", "", self.NAMES) == (
            own_address.REFUSED
        )
        assert refusal("GET", "", "", self.NAMES) == own_address.REFUSED

    def test_a_change_asked_for_by_another_page_is_refused(self) -> None:
        refusal = own_address.refusal
        ours, theirs = "http://127.0.0.1:8080", "https://evil.example"
        assert refusal("POST", "127.0.0.1:8080", ours, self.NAMES) == ""
        assert refusal("POST", "127.0.0.1:8080", "", self.NAMES) == ""  # no browser
        assert refusal("POST", "127.0.0.1:8080", theirs, self.NAMES)
        assert refusal("DELETE", "127.0.0.1:8080", theirs, self.NAMES)
        assert refusal("POST", "127.0.0.1:8080", "null", self.NAMES)
        # Another port of this computer is another place too.
        assert refusal("POST", "127.0.0.1:8080", "http://127.0.0.1:9000", self.NAMES)
        # Reading is refused nobody: a browser hands the answer to no other page.
        assert refusal("GET", "127.0.0.1:8080", theirs, self.NAMES) == ""
        # The line the pages talk over is held to the rule of a change.
        assert refusal("GET", "127.0.0.1:8080", theirs, self.NAMES, line=True)
        assert refusal("GET", "127.0.0.1:8080", ours, self.NAMES, line=True) == ""

    def _ask(self, scope: dict[str, Any]) -> list[dict[str, Any]]:
        sent: list[dict[str, Any]] = []

        async def inside(scope: Any, receive: Any, send: Any) -> None:
            del scope, receive
            await send({"type": "reached"})

        async def send(message: Any) -> None:
            sent.append(dict(message))

        async def receive() -> dict[str, Any]:
            return {}

        guarded = own_address.OwnAddressOnly(inside, self.NAMES)
        # In a thread of its own: this thread may already be running a loop,
        # which another test left behind.
        with ThreadPoolExecutor(max_workers=1) as worker:
            worker.submit(asyncio.run, guarded(scope, receive, send)).result()
        return sent

    def test_what_is_refused_reaches_nothing_of_the_web_app(self) -> None:
        def request(host: str, origin: str = "", **more: Any) -> dict[str, Any]:
            headers = [(b"host", host.encode())]
            headers += [(b"origin", origin.encode())] if origin else []
            return (
                {"type": "http", "method": "GET", "path": "/"}
                | more
                | {"headers": headers}
            )

        assert self._ask(request("127.0.0.1:8080")) == [{"type": "reached"}]
        refused = self._ask(request("evil.example"))
        assert refused[0]["status"] == 403 and b"allow-host" in refused[1]["body"]
        posted = request("127.0.0.1:8080", "https://evil.example", method="POST")
        assert self._ask(posted)[0]["status"] == 403
        line = request(
            "127.0.0.1:8080", "https://evil.example", path="/_nicegui_ws/socket.io/"
        )
        assert self._ask(line)[0]["status"] == 403
        socket = request("127.0.0.1:8080", "https://evil.example", type="websocket")
        assert self._ask(socket) == [{"type": "websocket.close", "code": 1008}]
        own = request("127.0.0.1:8080", "http://127.0.0.1:8080", type="websocket")
        assert self._ask(own) == [{"type": "reached"}]
        # What is neither a request nor a line is passed on as it is.
        assert self._ask({"type": "lifespan"}) == [{"type": "reached"}]


class TestOnlyItsOwnAddressAtTheEdges:
    NAMES = own_address.own_names("127.0.0.1")

    def test_a_host_written_in_odd_ways(self) -> None:
        assert own_address.host_name("  LOCALHOST:8080 ") == "localhost"
        assert own_address.host_name("localhost:") == "localhost"
        assert own_address.host_name("localhost.:8080") == "localhost."
        assert own_address.is_own("localhost.", self.NAMES)
        # An address of the newer kind without its brackets has no port to cut.
        assert own_address.host_name("::1") == "::1"
        assert own_address.host_name("[fe80::1%eth0]:8080") == "fe80::1%eth0"
        assert own_address.host_name("") == ""

    def test_what_only_looks_like_a_number_of_the_network_is_not_one(self) -> None:
        # A browser reads 2130706433 as 127.0.0.1; a name server can be asked
        # for it too. It is let through only when it is written as an address.
        for name in ("2130706433", "127.1", "0x7f.0.0.1", "127.0.0.1.", "999.1.1.1"):
            assert own_address.is_own(name, self.NAMES) == (name == "127.0.0.1."), name
        assert own_address.is_own("10.0.0.7", self.NAMES)
        assert own_address.is_own("fe80::1", self.NAMES)

    def test_the_names_of_this_computer(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(own_address.socket, "gethostname", lambda: "Studio.lan")
        monkeypatch.setattr(own_address.socket, "getfqdn", lambda: "studio.lan.")
        names = own_address.own_names("0.0.0.0", ["  Tests.Example. ", ""])
        assert {
            "localhost",
            "0.0.0.0",
            "studio.lan",
            "studio.local",
            "tests.example",
        } <= names
        assert "" not in names
        # A computer that cannot say what it is called still knows localhost.

        def unknown() -> str:
            raise OSError("no name")

        monkeypatch.setattr(own_address.socket, "gethostname", unknown)
        assert own_address.own_names() == frozenset({"localhost"})

    def test_where_a_request_says_it_comes_from(self) -> None:
        refusal = own_address.refusal
        host = "LocalHost:8080"
        # The same place, written in other letters or asked another way.
        assert refusal("POST", host, "http://localhost:8080", self.NAMES) == ""
        assert refusal("POST", host, "https://LOCALHOST:8080", self.NAMES) == ""
        # The same computer by another of its names is another place to a browser.
        assert refusal("POST", host, "http://127.0.0.1:8080", self.NAMES)
        assert refusal("POST", host, "http://localhost", self.NAMES)
        assert refusal("PUT", host, "http://localhost:8080.evil.example", self.NAMES)
        assert refusal("PATCH", host, "file://", self.NAMES)
        # Reading stays open to all, in any spelling of the word.
        for method in ("get", "HEAD", "Options"):
            assert refusal(method, host, "https://evil.example", self.NAMES) == ""
        # A name that is not ours is refused before anything else is looked at.
        assert refusal("GET", "evil.example", "http://localhost:8080", self.NAMES) == (
            own_address.REFUSED
        )

    def test_a_request_that_names_no_host_is_refused(self) -> None:
        sent: list[dict[str, Any]] = []

        async def inside(scope: Any, receive: Any, send: Any) -> None:
            del scope, receive
            await send({"type": "reached"})

        async def send(message: Any) -> None:
            sent.append(dict(message))

        async def receive() -> dict[str, Any]:
            return {}

        guarded = own_address.OwnAddressOnly(inside, self.NAMES)
        with ThreadPoolExecutor(max_workers=1) as worker:
            scope = {"type": "http", "method": "GET", "path": "/", "headers": []}
            worker.submit(asyncio.run, guarded(scope, receive, send)).result()
        assert sent[0]["status"] == 403
        length = dict(sent[0]["headers"])[b"content-length"]
        assert int(length) == len(sent[1]["body"])
