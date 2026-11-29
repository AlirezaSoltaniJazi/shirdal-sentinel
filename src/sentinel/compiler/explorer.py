"""Works through a free card: Claude reads the description and the live page,
gives one instruction at a time, and each instruction is verified, run and kept.

The result is an ordinary list of compiled steps, so later runs replay it
without calling Claude again.
"""

import time
from collections.abc import Callable
from pathlib import Path
from dataclasses import dataclass, field
from typing import Any

from sentinel.compiler.claude_cli import Llm, LlmResult
from sentinel.compiler.compiler import MAX_ATTEMPTS, Compiler, CompileResult
from sentinel.compiler.prompts import (
    EXPLORE_SCHEMA,
    EXPLORE_SYSTEM_PROMPT,
    explore_prompt,
    feedback_block,
)
from sentinel.engine.driver import BrowserDriver
from sentinel.engine.executor import execute
from sentinel.engine.learning import Learner
from sentinel.models import Card, Compiled, Step, StepType
from sentinel.results import Status, StepResult

# Kinds that change the page: when one fails, the rest cannot be trusted.
_BLOCKING = (StepType.NAVIGATE, StepType.ACTION)
_RULE_KINDS = {
    "navigate": StepType.NAVIGATE,
    "accessibility": StepType.ACCESSIBILITY,
}
_CLAUDE_KINDS = {
    "action": StepType.ACTION,
    "assert": StepType.ASSERT,
    "extract": StepType.EXTRACT,
}


@dataclass
class Exploration:
    """What working through a description produced."""

    steps: list[Step] = field(default_factory=list)
    results: list[StepResult] = field(default_factory=list)
    complete: bool = False  # True when Claude reached the end of the description


@dataclass
class _Draft:
    """Claude's instruction, turned into a step, or the reason it was rejected."""

    step: Step | None = None
    compiled: Compiled | None = None
    problem: str = ""
    note: str = ""


def _history_line(result: StepResult) -> str:
    line = f"{result.index + 1}. {result.type}: {result.text} - {result.status.value}"
    if result.status is not Status.PASSED and result.message:
        line += f" ({result.message})"
    return line


def _charge(usage: CompileResult, answer: LlmResult) -> None:
    """Add what one call to Claude cost to the running total of a step."""
    usage.input_tokens += answer.input_tokens
    usage.output_tokens += answer.output_tokens
    usage.cost_usd += answer.cost_usd


class Explorer:
    """Turns a card's description into compiled steps by trying it on the page."""

    def __init__(
        self,
        compiler: Compiler,
        llm: Llm,
        timeout_ms: int,
        begin: Callable[[int], None] | None = None,
        finish: Callable[[StepResult], None] | None = None,
        learner: Learner | None = None,
        save_dirs: tuple[Path, ...] = (),
        halted: Callable[[], bool] | None = None,
        fill: Callable[[Compiled], Compiled] | None = None,
    ) -> None:
        self._compiler = compiler
        self._llm = llm
        self._timeout_ms = timeout_ms
        self._begin = begin
        self._finish = finish
        self._learner = learner
        self._save_dirs = save_dirs
        self._halted = halted  # waits out a pause; True when asked to stop
        # Fills in what a step is carried out with but must not be kept with,
        # such as a secret: the step that is saved stays as Claude wrote it.
        self._fill = fill
        self._card: Card | None = None

    def explore(self, card: Card, driver: BrowserDriver) -> Exploration:
        """Carry out ``card.description`` and return the steps that did it."""
        found, self._card = Exploration(), card
        if card.start_url and not self._open_start(card, driver, found):
            return found
        limit = self._compiler.settings.claude.explore_max_steps
        usage = CompileResult()
        feedback, rejected = "", 0
        while len(found.steps) < limit:
            if self._halted is not None and self._halted():
                break  # stopped on request: what was found so far is kept
            index = len(found.steps)
            if self._begin is not None:
                self._begin(index)
            started = time.monotonic()
            snapshot = driver.snapshot(
                self._compiler.settings.claude.snapshot_max_chars
            )
            history = [_history_line(result) for result in found.results]
            prompt = explore_prompt(card.description, history, snapshot, feedback)
            answer = self._llm.ask(EXPLORE_SYSTEM_PROMPT, prompt, EXPLORE_SCHEMA)
            _charge(usage, answer)
            data = answer.data or {}
            if not answer.success:
                self._stop(found, usage, answer.error or "Claude gave no answer")
                break
            if data.get("kind") == "done":
                found.complete = True
                self._book_leftover(found, usage)
                break
            if data.get("kind") == "fail":
                reason = data.get("error") or "no reason given"
                self._stop(found, usage, f"Claude could not go on: {reason}", data)
                break
            draft = self._draft(data, card, driver)
            if draft.step is None or draft.compiled is None:
                rejected += 1
                if rejected >= MAX_ATTEMPTS:
                    problem = (
                        f"Claude's answer did not hold on the page: {draft.problem}"
                    )
                    self._stop(found, usage, problem, data)
                    break
                feedback = feedback_block(draft.problem)
                continue
            feedback, rejected = "", 0
            draft.step.compiled = draft.compiled
            if draft.step.type in _CLAUDE_KINDS.values():
                draft.step.meta = self._compiler.claude_meta(
                    draft.step, usage, answer.model, note=draft.note
                )
            driver.clear_refs()
            result = self._run(
                draft.step, draft.compiled, index, driver, started, usage
            )
            usage = CompileResult()
            self._keep(found, draft.step, result)
            if result.status is not Status.PASSED and draft.step.type in _BLOCKING:
                break
        else:
            self._stop(found, usage, f"Stopped after {limit} steps without finishing")
        driver.clear_refs()
        return found

    def _open_start(
        self, card: Card, driver: BrowserDriver, found: Exploration
    ) -> bool:
        """Open the card's start URL as step one; False when that fails."""
        step = Step(type=StepType.NAVIGATE, text=f"open {card.start_url}")
        compiled = self._compiler.compile(step, card, driver)
        if compiled.compiled is None:
            self._stop(found, CompileResult(), compiled.error or "Bad start URL")
            return False
        step.compiled, step.meta = compiled.compiled, compiled.meta
        if self._begin is not None:
            self._begin(0)
        result = self._run(
            step, compiled.compiled, 0, driver, time.monotonic(), CompileResult()
        )
        self._keep(found, step, result)
        return result.status is Status.PASSED

    def _draft(self, data: dict[str, Any], card: Card, driver: BrowserDriver) -> _Draft:
        """Build a step from one answer and check it against the live page."""
        kind = data.get("kind")
        text = str(data.get("text") or data.get("description") or "").strip()
        if kind in _RULE_KINDS:
            options = (
                {"url": data["url"]} if kind == "navigate" and data.get("url") else {}
            )
            if kind == "navigate" and not options:
                return _Draft(problem="navigate needs a url")
            step = Step(type=_RULE_KINDS[kind], text=text or kind, options=options)
            compiled = self._compiler.compile(step, card, driver)
            step.meta = compiled.meta
            return _Draft(step, compiled.compiled, compiled.error or "")
        if kind in _CLAUDE_KINDS:
            if not text:
                return _Draft(problem="`text` must describe the instruction")
            step = Step(type=_CLAUDE_KINDS[kind], text=text)
            compiled_step, problem, note = self._compiler.from_answer(
                step, data, driver
            )
            return _Draft(step, compiled_step, problem, note)
        return _Draft(problem=f"unknown kind {kind!r}")

    def _run(
        self,
        step: Step,
        compiled: Compiled,
        index: int,
        driver: BrowserDriver,
        started: float,
        usage: CompileResult,
    ) -> StepResult:
        seen = self._learner.look(driver, compiled) if self._learner else None
        ready = self._fill(compiled) if self._fill else compiled
        outcome = execute(driver, ready, self._timeout_ms, save_dirs=self._save_dirs)
        if self._learner and seen and self._card and outcome.passed:
            self._learner.learned(self._card, step, index, seen)
        return StepResult(
            index=index,
            step_id=step.id,
            type=step.type.value,
            text=step.text,
            status=outcome.status,
            message=outcome.message,
            expected=outcome.expected,
            actual=outcome.actual,
            details=outcome.details,
            artifact=outcome.file or None,
            duration_ms=int((time.monotonic() - started) * 1000),
            compiled_now=True,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            cost_usd=usage.cost_usd,
        )

    def _keep(self, found: Exploration, step: Step, result: StepResult) -> None:
        found.steps.append(step)
        found.results.append(result)
        if self._finish is not None:
            self._finish(result)

    def _stop(
        self,
        found: Exploration,
        usage: CompileResult,
        message: str,
        data: dict[str, Any] | None = None,
    ) -> None:
        """Record why no further step could be produced."""
        result = StepResult(
            index=len(found.steps),
            step_id="",
            type=str((data or {}).get("kind") or "action"),
            text=str((data or {}).get("text") or "Next step"),
            status=Status.ERROR,
            message=message,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            cost_usd=usage.cost_usd,
        )
        if result.type not in _RULE_KINDS and result.type not in _CLAUDE_KINDS:
            result.type = "action"
        found.results.append(result)
        if self._finish is not None:
            self._finish(result)

    @staticmethod
    def _book_leftover(found: Exploration, usage: CompileResult) -> None:
        """Charge the closing "done" call to the last step, so no cost is lost."""
        if found.results:
            last = found.results[-1]
            last.input_tokens += usage.input_tokens
            last.output_tokens += usage.output_tokens
            last.cost_usd += usage.cost_usd
