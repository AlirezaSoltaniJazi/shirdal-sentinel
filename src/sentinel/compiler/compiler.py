"""Turns a plain-language step into a compiled instruction.

Navigate, accessibility and hand-written steps are compiled by rules and cost
nothing. Action and assert steps ask Claude once; the answer is then verified
against the live page before it is accepted.
"""

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urljoin

from pydantic import ValidationError

from sentinel.compiler.api_rules import build_api_step
from sentinel.compiler.claude_cli import Llm, LlmResult
from sentinel.compiler.prompts import (
    ACTION_SCHEMA,
    ASSERT_SCHEMA,
    EXTRACT_SCHEMA,
    SYSTEM_PROMPT,
    action_prompt,
    assert_prompt,
    extract_prompt,
    feedback_block,
)
from sentinel.config import Settings
from sentinel.elements import ElementLibrary, ElementProblem
from sentinel.engine.driver import BrowserDriver, wait_seconds
from sentinel.accessibility import standard_from_words
from sentinel.engine.executor import ACCESSIBILITY_STANDARDS
from sentinel.engine.extract import Table, keep_fields, pick_columns, safe_file_name
from sentinel.engine.locators import build_target
from sentinel.models import (
    BROWSER_VALUE_VERBS,
    GROUP_CHECKS,
    PAGE_CHECKS,
    PAGE_ENDS,
    TARGETLESS_VERBS,
    Card,
    Check,
    Compiled,
    CompiledAccessibility,
    CompiledAction,
    CompiledAssert,
    CompiledExtract,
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
from sentinel.platforms import DEVICES, Platform

MAX_ATTEMPTS = 2
_PROMPTS = {
    StepType.ACTION: (ACTION_SCHEMA, action_prompt),
    StepType.ASSERT: (ASSERT_SCHEMA, assert_prompt),
    StepType.EXTRACT: (EXTRACT_SCHEMA, extract_prompt),
}
_URL = re.compile(r"https?://[^\s'\"]+", re.IGNORECASE)
_HOST = re.compile(
    r"(?<![\w@/.-])((?:localhost|(?:[a-z0-9-]+\.)+[a-z]{2,})(?::\d+)?(?:/[^\s'\"]*)?)",
    re.IGNORECASE,
)
_PATH = re.compile(r"(?<!\S)(/[^\s'\"]*)")
_LINK = re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s'\"]+", re.IGNORECASE)
_PACKAGE = re.compile(r"\b[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*){2,}\b")
_VALUE_VERBS = frozenset(
    {Verb.FILL, Verb.TYPE, Verb.SELECT, Verb.WAIT, Verb.NETWORK, Verb.WAIT_UNTIL}
    | BROWSER_VALUE_VERBS
)
_EXPECTED_CHECKS = frozenset(
    {
        Check.TEXT,
        Check.EACH_TEXT,
        Check.COUNT,
        Check.ATTRIBUTE,
        Check.CSS,
        Check.VALUE,
        Check.URL,
        Check.TITLE,
    }
)
_NAMED_CHECKS = frozenset({Check.ATTRIBUTE, Check.CSS})


@dataclass
class CompileResult:
    """Outcome of compiling one step."""

    compiled: Compiled | None = None
    meta: StepMeta | None = None
    error: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0

    @property
    def success(self) -> bool:
        """True when the step now has a usable compiled form."""
        return self.compiled is not None


def parse_url(text: str, start_url: str = "") -> str | None:
    """Find the URL a navigate step means, or None when there is none."""
    found = _URL.search(text)
    if found:
        return found.group(0).rstrip(".,)")
    found = _HOST.search(text)
    if found:
        host = found.group(1).rstrip(".,)")
        scheme = "http" if host.lower().startswith("localhost") else "https"
        return f"{scheme}://{host}"
    found = _PATH.search(text)
    if found and start_url:
        return urljoin(start_url, found.group(1))
    return start_url or None


def app_target(text: str) -> str:
    """What a navigate step in an app opens: a link, or an app's package name.

    Empty when the step names neither: it then opens the card's own app.
    """
    found = _LINK.search(text) or _PACKAGE.search(text)
    return found.group(0).rstrip(".,)") if found else ""


def parse_accessibility(text: str) -> tuple[str, Impact]:
    """Read the WCAG level and severity threshold out of a step's wording."""
    lowered = text.lower()
    standard = standard_from_words(text)
    fail_on = Impact.MINOR
    for impact in (Impact.CRITICAL, Impact.SERIOUS, Impact.MODERATE):
        if impact.value in lowered:
            fail_on = impact
            break
    return standard, fail_on


def _problems(error: ValidationError) -> str:
    return "; ".join(
        f"{'.'.join(map(str, item['loc']))}: {item['msg']}"
        for item in error.errors()[:4]
    )


class Compiler:
    """Compiles steps, using Claude only where rules cannot."""

    def __init__(self, settings: Settings, llm: Llm | None = None) -> None:
        self._settings = settings
        self._llm = llm
        # Values of the data row being compiled; see ``build_target``.
        self.anchors: tuple[str, ...] = ()

    @property
    def settings(self) -> Settings:
        """The project settings this compiler works with."""
        return self._settings

    @property
    def llm(self) -> Llm | None:
        """The model behind this compiler, if any."""
        return self._llm

    def from_answer(
        self, step: Step, data: dict[str, Any], driver: BrowserDriver
    ) -> tuple[Compiled | None, str, str]:
        """Turn Claude's answer for an action or assert step into an instruction.

        The answer is checked against the live page. Returns the instruction (or
        None), the reason it was rejected, and a note for the step's details.
        """
        if step.type is StepType.ACTION:
            return self._build_action(step, data, driver)
        if step.type is StepType.EXTRACT:
            return self._build_extract(step, data, driver)
        return self._build_assert(step, data, driver)

    def claude_meta(
        self, step: Step, usage: CompileResult, model: str | None, **extra: Any
    ) -> StepMeta:
        """Record that Claude compiled a step, and what that cost."""
        return self._meta(
            step,
            "claude",
            model=model,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            cost_usd=round(usage.cost_usd, 6),
            **extra,
        )

    @property
    def has_ai(self) -> bool:
        """True when action and assert steps can be compiled."""
        return self._llm is not None

    def compile(
        self,
        step: Step,
        card: Card,
        driver: BrowserDriver | None,
        healing: bool = False,
    ) -> CompileResult:
        """Compile one step against the page the driver is currently on.

        A step on the API is worked out from what it says alone: the driver
        is not touched, and may be missing.
        """
        if step.type is StepType.REQUEST or card.platform_of(step) is Platform.API:
            return self._api(step)
        if step.type is StepType.NAVIGATE:
            return self._navigate(step, card)
        if step.type is StepType.ACCESSIBILITY:
            return self._accessibility(step)
        if not step.needs_ai():
            return self._manual(step, card.platform_of(step))
        if driver is None:
            return CompileResult(error="This step needs a browser to be compiled in")
        if self._llm is None:
            return CompileResult(error="This step needs Claude, which is not available")
        if not step.text.strip():
            return CompileResult(error="The step is empty")
        return self._with_claude(step, driver, self._llm, healing)

    def _meta(self, step: Step, by: str, **extra: Any) -> StepMeta:
        return StepMeta(
            source_hash=step.source_hash(),
            compiled_at=datetime.now(UTC).isoformat(timespec="seconds"),
            compiled_by=by,  # type: ignore[arg-type]
            **extra,
        )

    def _done(self, step: Step, compiled: Compiled, by: str = "rule") -> CompileResult:
        return CompileResult(compiled=compiled, meta=self._meta(step, by))

    def _api(self, step: Step) -> CompileResult:
        """A request, a check on its answer or a wait: written out, no AI."""
        try:
            return self._done(step, build_api_step(step), "manual")
        except ValidationError as error:
            return CompileResult(error=f"Invalid step options: {_problems(error)}")
        except ValueError as error:
            return CompileResult(error=str(error))

    def _navigate(self, step: Step, card: Card) -> CompileResult:
        if card.platform_of(step) in DEVICES:
            # In an app: a link the app opens, another app by its package, or
            # with neither the card's own app, opened afresh.
            where = str(step.options.get("url") or app_target(step.text))
            return self._done(step, CompiledNavigate(url=where))
        url = step.options.get("url") or parse_url(step.text, card.start_url)
        if not url:
            return CompileResult(
                error="No URL found: put one in the step or set the card's start URL"
            )
        return self._done(step, CompiledNavigate(url=str(url)))

    def _accessibility(self, step: Step) -> CompileResult:
        standard, fail_on = parse_accessibility(step.text)
        options = {"standard": standard, "fail_on": fail_on.value, **step.options}
        if options["standard"] not in ACCESSIBILITY_STANDARDS:
            known = ", ".join(ACCESSIBILITY_STANDARDS)
            return CompileResult(error=f"Unknown standard. Use one of: {known}")
        try:
            return self._done(step, CompiledAccessibility.model_validate(options))
        except ValidationError as error:
            return CompileResult(
                error=f"Invalid accessibility options: {_problems(error)}"
            )

    def _manual(self, step: Step, platform: Platform) -> CompileResult:
        """Build a step from hand-written options, with no AI involved.

        A step that names a saved element gets the locators the library has
        for the platform the step runs on.
        """
        options = dict(step.options)
        options.pop("strategy", None)
        raw_locator = options.pop("locator", None)
        others = options.pop("fallbacks", None) or []
        others = others if isinstance(others, list) else [others]
        named = options.pop("element", None)
        try:
            if named is not None:
                library = ElementLibrary(self._settings.elements_path)
                options["target"] = library.target(str(named), platform)
            elif raw_locator is not None:
                options["target"] = Target(
                    primary=Locator.model_validate(raw_locator),
                    fallbacks=[Locator.model_validate(item) for item in others],
                )
            if step.type is StepType.EXTRACT:
                options["file"] = safe_file_name(options.get("file"))
                return self._done(
                    step, CompiledExtract.model_validate(options), "manual"
                )
            if step.type is StepType.ACTION:
                options.setdefault("verb", Verb.CLICK.value)
                return self._done(
                    step, CompiledAction.model_validate(options), "manual"
                )
            options.setdefault("check", Check.VISIBLE.value)
            return self._done(step, CompiledAssert.model_validate(options), "manual")
        except ValidationError as error:
            return CompileResult(error=f"Invalid step options: {_problems(error)}")
        except ElementProblem as error:
            return CompileResult(error=str(error))

    def _with_claude(
        self, step: Step, driver: BrowserDriver, llm: Llm, healing: bool
    ) -> CompileResult:
        schema, build_prompt = _PROMPTS[step.type]
        result = CompileResult()
        feedback = ""
        answer = LlmResult()
        try:
            for _ in range(MAX_ATTEMPTS):
                snapshot = driver.snapshot(self._settings.claude.snapshot_max_chars)
                prompt = build_prompt(step.text.strip(), snapshot, feedback)
                answer = llm.ask(SYSTEM_PROMPT, prompt, schema)
                result.input_tokens += answer.input_tokens
                result.output_tokens += answer.output_tokens
                result.cost_usd += answer.cost_usd
                if not answer.success or answer.data is None:
                    result.error = answer.error or "Claude gave no answer"
                    return result
                if answer.data.get("error"):
                    result.error = (
                        f"Claude could not compile this step: {answer.data['error']}"
                    )
                    return result
                compiled, problem, note = self.from_answer(step, answer.data, driver)
                if compiled is not None:
                    result.compiled = compiled
                    result.meta = self.claude_meta(
                        step,
                        result,
                        answer.model,
                        healed=healing,
                        needs_review=healing,
                        note=note,
                    )
                    return result
                result.error = f"Claude's answer did not hold on the page: {problem}"
                feedback = feedback_block(problem)
        finally:
            driver.clear_refs()
        return result

    def _pinned(self, step: Step) -> Strategy | None:
        raw = step.options.get("strategy")
        try:
            return Strategy(raw) if raw else None
        except ValueError:
            return None

    def _target_from_ref(
        self,
        step: Step,
        ref: str,
        description: str,
        driver: BrowserDriver,
        in_row: str = "",
    ) -> tuple[Target | None, str]:
        built = build_target(
            driver,
            ref,
            driver.locator_order(self._settings.locator_order),
            pinned=self._pinned(step),
            description=description,
            anchors=self.anchors,
            in_row=in_row,
            hint=step.text,
        )
        return built.target, built.error or ""

    def _build_action(
        self, step: Step, data: dict[str, Any], driver: BrowserDriver
    ) -> tuple[Compiled | None, str, str]:
        try:
            verb = Verb(data.get("verb"))
        except ValueError:
            return None, f"unknown verb {data.get('verb')!r}", ""
        value = data.get("value")
        if verb in _VALUE_VERBS and value is None:
            return None, f"'{verb.value}' needs a value", ""
        if verb is Verb.WAIT:
            if wait_seconds(str(value)) <= 0:
                return None, "'wait' needs a number of seconds above 0 in value", ""
            return CompiledAction(verb=verb, value=str(value).strip()), "", ""
        if verb is Verb.SCROLL_TO and str(value or "").strip().lower() in PAGE_ENDS:
            return CompiledAction(verb=verb, value=str(value).strip().lower()), "", ""
        target: Target | None = None
        ref = data.get("ref")
        if ref:
            target, problem = self._target_from_ref(
                step,
                ref,
                data.get("description", ""),
                driver,
                str(data.get("in_row") or ""),
            )
            if target is None:
                return None, problem, ""
        elif verb not in TARGETLESS_VERBS:
            return None, f"'{verb.value}' needs a ref from the outline", ""
        compiled = CompiledAction(
            verb=verb, target=target, value=value, submit=bool(data.get("submit"))
        )
        return compiled, "", ""

    def _build_extract(
        self, step: Step, data: dict[str, Any], driver: BrowserDriver
    ) -> tuple[Compiled | None, str, str]:
        """An extract step: the table must be readable and have the wanted columns."""
        ref = data.get("ref")
        if not ref:
            return None, "extract needs the ref of the table, grid or list", ""
        description = data.get("description", "")
        target, problem = self._target_from_ref(step, ref, description, driver)
        if target is None:
            return None, problem, ""
        columns = [str(name).strip() for name in data.get("columns") or []]
        columns = [name for name in columns if name]
        fields = data.get("what") == "fields"
        raw = driver.collect(target.primary, fields=fields)
        if raw is None or not raw["rows"]:
            holds = "labelled form fields" if fields else "table rows or list items"
            return None, f"element {ref} holds no {holds}", ""
        if fields:
            seen = Table(rows=[dict(row["cells"]) for row in raw["rows"]])
            problem = keep_fields(seen, columns)
        else:
            seen = Table(headers=dict(raw["headers"]), rows=[{}])
            _, problem = pick_columns(seen, columns)
        if problem:
            return None, problem, ""
        next_page: Target | None = None
        if data.get("next_ref"):
            next_page, problem = self._target_from_ref(
                step, data["next_ref"], "Next page", driver
            )
            if next_page is None:
                return None, f"next_ref: {problem}", ""
        compiled = CompiledExtract(
            target=target,
            what="fields" if fields else "rows",
            columns=columns,
            file=safe_file_name(data.get("file")),
            next_page=next_page,
        )
        unit = "fields" if fields else "rows"
        return compiled, "", f"{len(raw['rows'])} {unit} visible when compiled"

    def _build_assert(
        self, step: Step, data: dict[str, Any], driver: BrowserDriver
    ) -> tuple[Compiled | None, str, str]:
        try:
            check = Check(data.get("check"))
            mode = Match(data.get("match") or Match.CONTAINS.value)
        except ValueError:
            return None, "unknown check or match", ""
        expected = data.get("expected")
        if check in _EXPECTED_CHECKS and expected is None:
            return None, f"'{check.value}' needs an expected value", ""
        if check in _NAMED_CHECKS and not data.get("name"):
            return None, f"'{check.value}' needs the attribute or property name", ""
        negate = bool(data.get("negate"))
        target: Target | None = None
        note = ""
        if check not in PAGE_CHECKS:
            target, problem, note = self._assert_target(
                step, data, check, negate, driver
            )
            if target is None:
                return None, problem, ""
        compiled = CompiledAssert(
            check=check,
            target=target,
            expected=None if expected is None else str(expected),
            name=data.get("name") or None,
            match=mode,
            first=data.get("first") or None,
            ignore_case=bool(data.get("ignore_case", True)),
            negate=negate,
        )
        return compiled, "", note

    def _assert_target(
        self,
        step: Step,
        data: dict[str, Any],
        check: Check,
        negate: bool,
        driver: BrowserDriver,
    ) -> tuple[Target | None, str, str]:
        description = data.get("description", "")
        ref, raw_locator = data.get("ref"), data.get("locator")
        if ref and (check not in GROUP_CHECKS or not raw_locator):
            target, problem = self._target_from_ref(
                step, ref, description, driver, str(data.get("in_row") or "")
            )
            return target, problem, ""
        if not raw_locator:
            return None, f"'{check.value}' needs a ref or a locator", ""
        try:
            locator = Locator.model_validate(
                {key: value for key, value in raw_locator.items() if value is not None}
            )
        except ValidationError as error:
            return None, f"invalid locator: {_problems(error)}", ""
        locator = driver.place(locator)
        matched = driver.count(locator)
        may_be_absent = negate or check is Check.HIDDEN
        if check is Check.COUNT:
            wants_none = str(data.get("expected")).strip() == "0"
            may_be_absent = negate or wants_none or data.get("match") == Match.AT_MOST
        if matched == 0 and not may_be_absent:
            return None, f"locator {locator.describe()} matched 0 elements", ""
        first = data.get("first")
        if check is Check.EACH_TEXT and first and matched < first:
            problem = f"locator {locator.describe()} matched only {matched} elements"
            return None, f"{problem}, but the step needs {first}", ""
        target = Target(primary=locator, description=description)
        return target, "", f"group locator matched {matched} elements"
