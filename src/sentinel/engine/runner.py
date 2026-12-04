"""Runs a card step by step: compile what is missing, execute, heal, report."""

import json
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import TypeAdapter

from sentinel import data_rows
from sentinel.compiler.compiler import Compiler, CompileResult
from sentinel.compiler.explorer import Explorer
from sentinel.engine.api import ApiSession, execute_api
from sentinel.engine.control import Gate
from sentinel.engine.driver import BrowserDriver
from sentinel.engine.executor import Outcome, execute
from sentinel.engine.l10n import LocalizationWatcher, in_other_language
from sentinel.engine.learning import Learner, Seen
from sentinel.engine.watch import AccessibilityWatcher
from sentinel.data_rows import Row
from sentinel.models import (
    AccessibilityWatch,
    Card,
    Compiled,
    CompiledAssert,
    CompiledNavigate,
    Language,
    Step,
    StepType,
)
from sentinel.platforms import DEVICES, SCREENS, Platform, is_available, not_built
from sentinel.results import CardResult, Status, StepResult
from sentinel.secrets import MASK, hide, hide_in, own_columns
from sentinel.variables import looks_secret

EventSink = Callable[[dict[str, Any]], None]
NO_BROWSER = "This step runs in a browser, and this run has none."
NO_DEVICE = "This step runs in an app on a device, and this run has none."
FREE_NEEDS_BROWSER = (
    "A free card is worked out in a browser. Write an API card as steps: a "
    "request, then the checks on its answer."
)
LOCALIZATION = "localization"  # the type of a localization check in a report
SOFT_NOTE = "This is a soft check, so the run went on."
_COMPILED: TypeAdapter[Compiled] = TypeAdapter(Compiled)


@dataclass
class RunOptions:
    """Switches for one run."""

    allow_ai: bool = False  # let Claude compile new or changed steps
    heal: bool = False  # let Claude recompile a step whose element vanished
    timeout_ms: int = 10000
    artifacts_dir: Path | None = None
    screenshots: str = "failures"  # "failures", or "all" for one after every step
    learner: Learner | None = None  # records elements and proposes locator repairs
    exports_dir: Path | None = None  # extract steps also save here, per card
    control: Callable[[], str] | None = None  # the latest pause or stop request
    first_row: int = 0  # data row to start at, counted from 0
    only_rows: tuple[int, ...] = ()  # run just these data rows, counted from 0
    keep_card: Callable[[Card], None] | None = None  # saves a card whose steps changed
    # Scan every card's pages for accessibility problems, whatever the card says.
    accessibility: AccessibilityWatch | None = None
    # Opens the browser for one language of a card that is checked in several:
    # returns the driver, or None and why. Without it every language runs in
    # the browser the run started with.
    open_language: Callable[[Language], tuple[BrowserDriver | None, str]] | None = None
    # The card's secrets by name, read from the environment for this run. They
    # are filled into a step only when it is carried out.
    secrets: dict[str, str] = field(default_factory=dict)
    # Values the card reads the same way that are no secrets, such as an
    # address: filled in at the same moment, and shown as they are.
    variables: dict[str, str] = field(default_factory=dict)
    # The sessions the run has besides its browser, by platform: the app that
    # is open on a device, for a card with steps there.
    screens: dict[Platform, BrowserDriver] = field(default_factory=dict)


def _emit(sink: EventSink | None, event: str, **data: Any) -> None:
    if sink is not None:
        sink({"event": event, **data})


def _apply(step: Step, compiled: CompileResult, result: StepResult) -> None:
    """Store a fresh compile on the step and book its cost on the result."""
    result.input_tokens += compiled.input_tokens
    result.output_tokens += compiled.output_tokens
    result.cost_usd += compiled.cost_usd
    if compiled.success:
        step.compiled = compiled.compiled
        step.meta = compiled.meta
        result.compiled_now = True


def _with_row(compiled: Compiled, row: Row | None) -> Compiled:
    """A compiled step with one data row filled into its placeholders."""
    if row is None:
        return compiled
    raw = data_rows.render(compiled.model_dump(mode="json"), row)
    return _COMPILED.validate_python(raw)


def _as_template(compiled: Compiled, row: Row, whole: bool = False) -> Compiled:
    """A compiled step with a row's values swapped back for the placeholders."""
    raw = data_rows.templatize(compiled.model_dump(mode="json"), row, whole)
    return _COMPILED.validate_python(raw)


def with_query(url: str, name: str, value: str) -> str:
    """An address with one query parameter set, replacing an earlier value."""
    parts = urlsplit(url)
    kept = [(key, old) for key, old in parse_qsl(parts.query, True) if key != name]
    return urlunsplit(parts._replace(query=urlencode([*kept, (name, value)])))


def in_language(row: Row | None, language: Language | None) -> Row | None:
    """A data row with the language added, for ``{{language}}`` in a step."""
    if language is None:
        return row
    return {**(row or {}), "language": language.code, "language_key": language.name}


def _is_written_out(step: Step) -> bool:
    """True when a step's instruction comes straight from its options."""
    if step.type is StepType.NAVIGATE:
        return bool(step.options.get("url"))
    return step.type is not StepType.ACCESSIBILITY and not step.needs_ai()


def _keeps_placeholders(step: Step, compiled: Compiled) -> bool:
    """True when every placeholder of a step's options is still in its instruction.

    Compiling can lose one, for example in a file name, which is cleaned of
    characters such as ``{``.
    """

    def uses(text: str) -> Counter[str]:
        return Counter(found.group(1) for found in data_rows.PLACEHOLDER.finditer(text))

    wanted = uses(json.dumps(step.options, default=str))
    kept = uses(compiled.model_dump_json())
    return all(kept[name] >= times for name, times in wanted.items())


def _columns_of(step: Step) -> list[str]:
    """The data columns a step uses, in its text, its options or its compiled form."""
    parts = [step.text, json.dumps(step.options, default=str)]
    if step.compiled is not None:
        parts.append(step.compiled.model_dump_json())
    return data_rows.placeholders(" ".join(parts))


def _record(result: StepResult, outcome: Outcome) -> None:
    result.status = outcome.status
    result.message = outcome.message
    result.expected = outcome.expected
    result.actual = outcome.actual
    result.healed = result.healed or outcome.healed
    result.details = outcome.details
    result.artifact = outcome.file or result.artifact
    result.skip_rest = outcome.skip_rest
    result.exchange = outcome.exchange
    result.found_ms = outcome.found_ms
    result.found_with = outcome.found_with


class CardRunner:
    """Runs one card: in a browser, against a server's API, or both."""

    def __init__(
        self,
        driver: BrowserDriver | None,
        compiler: Compiler,
        options: RunOptions,
        on_event: EventSink | None = None,
    ) -> None:
        # One session per platform. The browser is the web platform's, and a
        # card that never touches a page runs without one. The API's session
        # costs nothing until a request is sent.
        self._sessions: dict[Platform, Any] = {Platform.API: ApiSession()}
        self._sessions.update(options.screens)
        if driver is not None:
            self._sessions[Platform.WEB] = driver
        # The screen the step being run is on: a browser, or an app on a device.
        self._on = Platform.WEB
        # What the steps of the row being run kept for the steps after them.
        self._saved: dict[str, str] = {}
        self._compiler = compiler
        self._options = options
        self._on_event = on_event
        self._gate = Gate(options.control, lambda event: _emit(on_event, event))
        self.card_changed = False  # True when any step was (re)compiled
        self._unsaved = False  # steps changed since the card was last kept
        self._watcher: AccessibilityWatcher | None = None
        self._l10n: LocalizationWatcher | None = None
        self._language: Language | None = None

    @property
    def _driver(self) -> BrowserDriver:
        """The screen the step being run is on: the browser, or an app."""
        driver: BrowserDriver = self._sessions[self._on]
        return driver

    @property
    def _browser(self) -> BrowserDriver | None:
        """The browser of the run, or None for a run that has none."""
        return self._sessions.get(Platform.WEB)

    @_driver.setter
    def _driver(self, driver: BrowserDriver) -> None:
        self._sessions[Platform.WEB] = driver

    def run(self, card: Card) -> CardResult:
        """Run a card and report every step.

        A free card whose description is new is first worked through by Claude,
        which produces its steps; every other card replays the steps it has. A
        card with data rows runs once per row: the first row is the one that
        gets compiled, and a row that fails does not stop the rows after it.
        A row whose skip check held is skipped and does not fail the card.
        A pause or stop request is obeyed before the next step starts. A card
        that checks accessibility while it runs has its pages scanned between
        the steps that are replayed.
        """
        started = time.monotonic()
        result = CardResult(
            card_id=card.id,
            name=card.name,
            started_at=datetime.now(UTC).isoformat(timespec="seconds"),
            platform=card.platform.value,
        )
        exploring = card.plan_stale()
        if not is_available(card.platform):
            result.error = not_built(card.platform)
        elif exploring and (card.platform is not Platform.WEB or not self._browser):
            result.error = FREE_NEEDS_BROWSER
        if result.error:
            _emit(self._on_event, "card_finished", **result.to_dict())
            return result
        # Pages are only scanned by a run that has a browser.
        watch = self._options.accessibility or card.accessibility
        scans = self._browser is not None
        self._watcher = AccessibilityWatcher(watch) if watch and scans else None
        self._l10n = (
            LocalizationWatcher(card.localization)
            if card.localization and scans
            else None
        )
        languages: list[Language | None] = [None]
        if card.localization:
            languages = list(card.localization.languages)
        rows: list[Row | None] = [own_columns(row, card) for row in card.data] or [None]
        numbers = self._row_numbers(len(rows))
        _emit(
            self._on_event,
            "card_started",
            card_id=card.id,
            steps=0 if exploring else len(card.steps),
            exploring=exploring,
            rows=len(card.data),
            languages=[language.code for language in languages if language],
        )
        reached = numbers[0]
        for language in languages:
            if self._gate.stopped or not self._enter(language, result):
                break
            todo = numbers
            if exploring:
                first = in_language(rows[numbers[0]], language)
                self._explore(card, result, first, numbers[0])
                self._keep(card)
                exploring = False
                if card.plan_stale():
                    break  # without finished steps there is nothing to replay
                todo = numbers[1:]
            for number in todo:
                if self._gate.stopped:
                    break
                reached = number
                self._replay(card, result, rows[number], number if card.data else None)
                self._keep(card)
        if self._gate.stopped:
            self._note_stop(card, result, reached)
        result.duration_ms = int((time.monotonic() - started) * 1000)
        _emit(self._on_event, "card_finished", **result.to_dict())
        return result

    def _enter(self, language: Language | None, result: CardResult) -> bool:
        """Start one language of a card that is checked in several.

        The browser is opened afresh for it, so nothing of the language before,
        such as a sign-in, is left. False when it could not be opened.
        """
        self._language = language
        if language is None:
            return True
        if self._options.open_language is not None and self._browser is not None:
            driver, problem = self._options.open_language(language)
            if driver is None:
                result.error = (
                    f"The browser did not open for {language.code}: {problem}"
                )
                return False
            self._driver = driver
        if self._l10n is not None:
            self._l10n.start(self._driver, language)
        _emit(self._on_event, "language_started", language=language.code)
        return True

    def _row_numbers(self, total: int) -> list[int]:
        """Which data rows this run covers, in order."""
        chosen = sorted({row for row in self._options.only_rows if 0 <= row < total})
        if chosen:
            return chosen
        first = min(max(self._options.first_row, 0), total - 1)
        return list(range(first, total))

    def _changed(self) -> None:
        self.card_changed = self._unsaved = True

    def _keep(self, card: Card) -> None:
        """Save steps that were just compiled, so a long run cannot lose them.

        Called after every row: the steps Claude worked out for the first row
        are on disk, and shown by the web app, while the other rows still run.
        """
        if self._unsaved and self._options.keep_card is not None:
            self._options.keep_card(card)
            self._unsaved = False
            _emit(self._on_event, "card_saved", card_id=card.id)

    def _note_stop(self, card: Card, result: CardResult, row: int) -> None:
        """Say on the result where the run was stopped, and where to go on."""
        result.stopped = True
        if not card.data:
            result.error = "You stopped this run before it finished."
            return
        total = len(card.data)
        if self._options.only_rows:
            result.error = (
                f"You stopped this run at row {row + 1}. That row and the "
                "chosen rows after it are not done."
            )
            return
        result.error = (
            f"You stopped this run at row {row + 1} of {total}. "
            "That row and the rows after it are not done."
        )
        if not card.plan_stale():
            result.resume_row = row

    def _replay(
        self, card: Card, result: CardResult, row: Row | None, number: int | None
    ) -> None:
        """Run the card's steps in order; steps after the first failure are skipped,
        unless the step that failed is a soft check.

        So are the steps after a skip check that held: the work is already
        done, and the row counts as skipped, not failed. A stop request ends
        the row where it is: its remaining steps are reported as skipped, or
        nothing is reported when it had not begun.
        """
        broken = False
        self._saved = {}
        label = data_rows.row_label(row) if row else ""
        code = self._language.code if self._language else ""
        row = in_language(row, self._language)
        values = data_rows.values_of(row) if row else None
        self._compiler.anchors = tuple(data_rows.anchors(values)) if values else ()
        # In a step's text a secret shows as dots, never as its value.
        shown = {
            **(values or {}),
            **self._options.variables,
            **dict.fromkeys(self._options.secrets, MASK),
        }
        for index, step in enumerate(card.steps):
            if not broken and self._gate.closed():
                if index == 0:
                    return
                broken = True
            step_result = StepResult(
                index=index,
                step_id=step.id,
                type=step.type.value,
                text=data_rows.render_text(step.text, {**shown, **self._kept()}),
                row=number,
                row_label=label,
                language=code,
                platform=card.platform_of(step).value,
            )
            # A value an earlier step kept stands in for a column of its name.
            asked = [name for name in _columns_of(step) if name not in self._saved]
            missing = data_rows.blank(row, asked) if row else []
            if missing and not broken:
                # Nothing to do for this row: the step is left out, not failed.
                step_result.status = Status.PASSED
                step_result.message = (
                    f"Left out: this row has no value for {', '.join(missing)}."
                )
            elif not broken:
                _emit(
                    self._on_event,
                    "step_started",
                    index=index,
                    step_id=step.id,
                    row=number,
                    language=code,
                )
                step_started = time.monotonic()
                self._run_step(card, step, step_result, row)
                step_result.duration_ms = int((time.monotonic() - step_started) * 1000)
                broken = self._stops_the_row(step, step_result)
                self._hide(step_result)
                self._evidence(step_result)
            result.steps.append(step_result)
            _emit(self._on_event, "step_finished", **step_result.to_dict())
            if step_result.status is Status.PASSED and not missing:
                self._scan(result, step, step_result)

    @staticmethod
    def _stops_the_row(step: Step, result: StepResult) -> bool:
        """True when the steps after this one must be skipped.

        A step that did not pass stops its row: what follows was written for a
        page in the state that step should have left. A soft check is the
        exception. When it fails, the failure is kept and the run goes on, so
        one wrong text does not hide what the checks after it would have found.
        A step that could not run at all (an error) always stops the row.
        """
        if result.status is Status.FAILED and step.is_soft():
            result.soft = True
            result.message = f"{result.message} {SOFT_NOTE}".strip()
            return False
        return result.status is not Status.PASSED

    def _scan(self, result: CardResult, step: Step, after: StepResult) -> None:
        """Check the page a step left behind, for a card that checks pages as it runs.

        What an accessibility or localization check found is reported as a
        result of its own, next to the step's. It can fail the card, but the
        steps after it still run: a page that is hard to use, or badly
        translated, is not a reason to stop testing what it does.
        """
        compiled = step.compiled
        if compiled is None or after.platform != Platform.WEB.value:
            return
        watchers = (
            (StepType.ACCESSIBILITY.value, "Accessibility", self._watcher),
            (LOCALIZATION, "Localization", self._l10n),
        )
        for kind, name, watcher in watchers:
            if watcher is None:
                continue
            started = time.monotonic()
            outcome = watcher.after(self._driver, compiled)
            if outcome is None:
                continue
            page = self._driver.title() or self._driver.url()
            scan = StepResult(
                index=after.index,
                step_id="",
                type=kind,
                text=f"{name} of {page} ({watcher.label})",
                row=after.row,
                row_label=after.row_label,
                language=after.language,
                platform=after.platform,
                auto=True,
            )
            _record(scan, outcome)
            scan.duration_ms = int((time.monotonic() - started) * 1000)
            self._hide(scan)
            self._evidence(scan)
            result.steps.append(scan)
            _emit(self._on_event, "step_finished", **scan.to_dict())

    def _explore(
        self, card: Card, result: CardResult, row: Row | None, number: int = 0
    ) -> None:
        """Let Claude carry out a free card's description and keep the steps.

        With data rows, Claude works with one row's values; they are then
        swapped back for the placeholders so the steps fit every row.
        """
        llm = self._compiler.llm
        if not card.description.strip():
            result.error = "This card has no description yet."
            return
        if not self._options.allow_ai or llm is None:
            result.error = (
                "The description is new or was edited and needs compiling. "
                "Use 'Compile & run' in the web app, or pytest --sentinel-compile."
            )
            return

        if row is not None:
            row = data_rows.values_of(row)

        def begin(index: int) -> None:
            _emit(self._on_event, "step_compiling", index=index, step_id="")

        def finish(step_result: StepResult) -> None:
            step_result.language = self._language.code if self._language else ""
            step_result.platform = card.platform.value
            self._hide(step_result)
            if row is not None:
                step_result.row = number
                step_result.row_label = data_rows.row_label(row)
            self._evidence(step_result)
            _emit(self._on_event, "step_finished", **step_result.to_dict())

        view = card
        if row is not None:
            filled = {
                "description": data_rows.render_text(card.description, row),
                "start_url": data_rows.render_text(card.start_url, row),
            }
            view = card.model_copy(update=filled)
            self._compiler.anchors = tuple(data_rows.anchors(row))

        explorer = Explorer(
            self._compiler,
            llm,
            self._options.timeout_ms,
            begin,
            finish,
            self._options.learner,
            self._save_dirs(card),
            self._gate.closed,
            # Claude writes {{name}} for a secret; the value goes in only when
            # the step is carried out, so Claude never sees it.
            lambda compiled: _with_row(compiled, self._outside() or None),
        )
        found = explorer.explore(view, self._driver)
        if row is not None:
            for step in found.steps:
                self._make_template(step, row)
        card.steps = found.steps
        # Only a finished exploration counts as compiled. A partial one would let
        # later replays pass without ever reaching the rest of the description.
        card.generated_from = card.description_hash() if found.complete else None
        self._changed()
        result.steps = found.results

    def _save_dirs(self, card: Card) -> tuple[Path, ...]:
        """Where an extract step writes: the run folder, then the card's exports."""
        folders = [self._options.artifacts_dir]
        if self._options.exports_dir is not None and card.id:
            folders.append(self._options.exports_dir / card.id)
        return tuple(folder for folder in folders if folder is not None)

    def _evidence(self, result: StepResult) -> None:
        """Screenshot a step that failed, or every step when asked to."""
        if result.status is not Status.PASSED or self._options.screenshots == "all":
            self._screenshot(result)

    @staticmethod
    def _make_template(step: Step, row: Row) -> None:
        """Swap a row's values in a freshly compiled step back for placeholders."""
        step.text = data_rows.templatize(step.text, row)
        step.options = data_rows.templatize(step.options, row)
        if step.compiled is not None:
            step.compiled = _as_template(step.compiled, row)
        if step.meta is not None:
            step.meta.source_hash = step.source_hash()

    def _run_step(
        self, card: Card, step: Step, result: StepResult, row: Row | None = None
    ) -> None:
        platform = card.platform_of(step)
        if not is_available(platform) or platform not in self._sessions:
            result.status = Status.ERROR
            missing = NO_DEVICE if platform in DEVICES else NO_BROWSER
            result.message = (
                missing if is_available(platform) else not_built(platform, "step")
            )
            return
        if platform in SCREENS:
            self._on = platform
        fresh = step.is_stale()
        # A step that names a saved element is worked out anew each time, from
        # the library as it is now.
        named = step.uses_element()
        result.element = str(step.options.get("element") or "")
        if (fresh or named) and not self._compile(card, step, result, row):
            return
        if step.compiled is None:
            result.status = Status.ERROR
            result.message = "Step has no compiled form"
            return
        compiled, wording = self._ready(card, step.compiled, row)
        if platform is Platform.API:
            self._call(card, step, compiled, result, row)
            return
        learner = self._options.learner
        # The address is kept with a repair; a secret in it must not be.
        url = hide(self._driver.url(), self._options.secrets) if learner else ""
        seen = learner.look(self._driver, compiled) if learner and fresh else None
        outcome = execute(
            self._driver,
            compiled,
            self._patience(step),
            # A repair found for one row would carry that row's values, so
            # cards with data rows do not propose locator changes. Nor does a
            # step that names a saved element: its locators are the library's.
            learner.order if learner and row is None and not named else None,
            self._save_dirs(card),
            self._base(card, row),
        )
        _record(result, outcome)
        self._note_wording(result, outcome, wording)
        if learner is not None:
            self._learn(learner, card, step, result, outcome, seen, url or "")
        if outcome.target_missing and self._can_heal(step):
            self._heal(card, step, result, row)

    def _call(
        self,
        card: Card,
        step: Step,
        compiled: Compiled,
        result: StepResult,
        row: Row | None,
    ) -> None:
        """Run a step on the API, and keep what it saved for the steps after it."""
        outcome = execute_api(
            self._sessions[Platform.API],
            compiled,
            self._patience(step),
            self._base(card, row),
        )
        _record(result, outcome)
        for value in outcome.hidden:
            self._keep_out(value)
        for name, value in outcome.saved.items():
            self._saved[name] = value
            if looks_secret(name):
                self._keep_out(value)

    def _keep_out(self, value: str) -> None:
        """Count a value seen in an answer as a secret from now on.

        It joins the card's own secrets, so reports show it as dots and
        Claude is never asked about a page with it in the question.
        """
        secrets = self._options.secrets
        if value not in secrets.values():
            # The name is none a step could use: it only stands for the value.
            secrets[f"kept:{len(secrets)}"] = value

    def _kept(self) -> dict[str, str]:
        """What the steps kept, as a step's text shows it: a secret as dots."""
        return {
            name: MASK if looks_secret(name) else value
            for name, value in self._saved.items()
        }

    def _base(self, card: Card, row: Row | None) -> str:
        """The card's start URL as this row has it: where a request whose
        address is a path goes, and the site a cookie is set for."""
        return data_rows.render_text(card.start_url, self._values(row))

    def _values(self, row: Row | None) -> dict[str, str]:
        """Everything a placeholder can stand for at this moment: the data
        row, the card's variables and secrets, and what earlier steps kept."""
        own = data_rows.values_of(row) if row else {}
        return {**own, **self._outside(), **self._saved}

    def _outside(self) -> dict[str, str]:
        """What a step gets from outside the card: its variables and secrets."""
        return {**self._options.variables, **self._options.secrets}

    def _hide(self, result: StepResult) -> None:
        """Take the values of secrets out of what a step reports.

        A message can quote one: a check that failed says what it expected and
        what it found. What is stored and shown must not carry it.
        """
        secrets = self._options.secrets
        if not secrets:
            return
        result.text = hide(result.text, secrets) or ""
        result.message = hide(result.message, secrets) or ""
        result.expected = hide(result.expected, secrets)
        result.actual = hide(result.actual, secrets)
        result.details = hide_in(result.details, secrets)
        result.exchange = hide_in(result.exchange, secrets)

    def _patience(self, step: Step) -> int:
        """How long a step waits, in milliseconds: its own time, or the run's."""
        if step.timeout:
            return int(step.timeout * 1000)
        return self._options.timeout_ms

    def _ready(
        self, card: Card, template: Compiled, row: Row | None
    ) -> tuple[Compiled, str]:
        """A compiled step as it is run now: for this data row and this language.

        The second value is the expected text of a wording check that is not
        compared in this language; empty for every other step.
        """
        compiled = self._in_language(
            card, _with_row(template, self._values(row) or None)
        )
        language, watcher = self._language, self._l10n
        if language is None or watcher is None or language == watcher.first:
            return compiled, ""
        if isinstance(compiled, CompiledAssert) and isinstance(
            template, CompiledAssert
        ):
            return in_other_language(compiled, template, language)
        return compiled, ""

    def _note_wording(self, result: StepResult, outcome: Outcome, wording: str) -> None:
        """Say on a wording check that its text was not compared in this language."""
        language, watcher = self._language, self._l10n
        if not wording or language is None or watcher is None or outcome.target_missing:
            return
        first = watcher.first.code
        result.expected = f"some text (the expected text is written in {first})"
        if outcome.passed:
            result.message = (
                f'In {language.code} this reads "{outcome.actual}". The expected '
                f'text, "{wording}", is written in {first}, so the wording was '
                "not compared."
            )
        else:
            result.message = f"Expected some text in {language.code}, but found none."

    def _in_language(self, card: Card, compiled: Compiled) -> Compiled:
        """Tell the site a Navigate step opens which language to show.

        For an app that takes it from a cookie, the cookie is set before the
        page is asked for: a site that picks its language on the server needs
        it with the very first request. For one that takes it from the address,
        the parameter is added to the address.
        """
        config, language = card.localization, self._language
        if config is None or language is None:
            return compiled
        if not isinstance(compiled, CompiledNavigate):
            return compiled
        if self._on is not Platform.WEB:
            return compiled  # an app is not told its language by a cookie
        if config.switch == "cookie":
            self._driver.set_cookie(config.name, language.name, compiled.url)
        if config.switch != "query":
            return compiled
        url = with_query(compiled.url, config.name, language.name)
        return compiled.model_copy(update={"url": url})

    @staticmethod
    def _learn(
        learner: Learner,
        card: Card,
        step: Step,
        result: StepResult,
        outcome: Outcome,
        seen: Seen | None,
        url: str,
    ) -> None:
        """Record a newly compiled element, or propose a repair for a healed one."""
        if seen is not None and outcome.passed:
            learner.learned(card, step, result.index, seen)
        elif outcome.repair is not None:
            waiting = learner.repaired(
                card, step, result.index, url, outcome.repair, outcome.found_by
            )
            if waiting:
                result.message += (
                    ". Corrected locators are waiting for your approval "
                    "(Locators page)."
                )

    def _compile_step(
        self, card: Card, step: Step, row: Row | None, healing: bool = False
    ) -> CompileResult:
        """Compile a step, with a data row's values in place of its placeholders.

        The result is turned back into a template, so it is saved once and
        fits every row.
        """
        browser = self._sessions.get(self._on)
        if row is None:
            return self._compiler.compile(step, card, browser, healing=healing)
        if _is_written_out(step):
            # A hand-written step is its own template: it is taken as it is.
            # Filling a row in and swapping the values back could put a
            # placeholder where a value merely appears again, such as
            # "furnished" in "furnished_state=furnished".
            exact = self._compiler.compile(step, card, browser, healing=healing)
            if exact.compiled is not None and _keeps_placeholders(step, exact.compiled):
                return exact
        # Only the columns this step names are filled in and swapped back, so a
        # value of another column that happens to appear in a locator ("Box" in
        # "Pieces per Box") is never mistaken for a placeholder.
        own = data_rows.for_compiling(row, _columns_of(step))
        filled = {
            "text": data_rows.render_text(step.text, own),
            "options": data_rows.render(step.options, own),
        }
        values = data_rows.values_of(row)
        start = {"start_url": data_rows.render_text(card.start_url, values)}
        compiled = self._compiler.compile(
            step.model_copy(update=filled),
            card.model_copy(update=start),
            browser,
            healing=healing,
        )
        if compiled.compiled is not None and compiled.meta is not None:
            compiled.compiled = _as_template(compiled.compiled, own, whole=True)
            compiled.meta.source_hash = step.source_hash()
        return compiled

    def _compile(
        self, card: Card, step: Step, result: StepResult, row: Row | None = None
    ) -> bool:
        if card.needs_ai(step) and not self._options.allow_ai:
            result.status = Status.ERROR
            result.message = (
                "Step is new or was edited and needs compiling. "
                "Use 'Compile & run' in the web app, or pytest --sentinel-compile."
            )
            return False
        if card.needs_ai(step):  # a rule step is worked out at once, without Claude
            _emit(self._on_event, "step_compiling", index=result.index, step_id=step.id)
        compiled = self._compile_step(card, step, row)
        _apply(step, compiled, result)
        if not compiled.success:
            result.status = Status.ERROR
            result.message = f"Compile failed: {compiled.error}"
            return False
        self._changed()
        return True

    def _can_heal(self, step: Step) -> bool:
        return self._options.heal and self._compiler.has_ai and step.needs_ai()

    def _heal(
        self, card: Card, step: Step, result: StepResult, row: Row | None = None
    ) -> None:
        """The element is gone: ask Claude to find it again and retry once."""
        _emit(self._on_event, "step_healing", index=result.index, step_id=step.id)
        before = result.message
        compiled = self._compile_step(card, step, row, healing=True)
        _apply(step, compiled, result)
        if not compiled.success or step.compiled is None:
            result.message = f"{before} Healing failed: {compiled.error}"
            return
        self._changed()
        learner = self._options.learner
        ready, wording = self._ready(card, step.compiled, row)
        seen = learner.look(self._driver, ready) if learner else None
        outcome = execute(
            self._driver,
            ready,
            self._patience(step),
            save_dirs=self._save_dirs(card),
        )
        _record(result, outcome)
        self._note_wording(result, outcome, wording)
        if learner is not None and seen is not None and outcome.passed:
            learner.learned(card, step, result.index, seen)
        result.healed = True
        if outcome.passed:
            result.message = (
                "Healed: the old locator stopped matching, Claude found the element "
                "again. Review the new locator."
            )

    def _screenshot(self, result: StepResult) -> None:
        folder = self._options.artifacts_dir
        # An API step has no screen to take a picture of.
        screen = Platform(result.platform or Platform.WEB.value)
        if folder is None or screen not in SCREENS or screen not in self._sessions:
            return
        self._on = screen
        name = f"step-{result.index + 1}{'-' + result.type if result.auto else ''}.png"
        if result.row is not None:
            name = f"row-{result.row + 1}-{name}"
        if result.language:
            name = f"{result.language}-{name}"
        path = folder / name
        if self._driver.screenshot(path):
            result.screenshot = path.name
