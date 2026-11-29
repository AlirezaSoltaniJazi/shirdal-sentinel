"""Thin adapter around the headless Claude CLI (``claude -p``).

One call = one question with a JSON Schema answer. Tools, project settings,
MCP servers and session history are all switched off, so a call carries only
our short system prompt, the step and the page outline.
"""

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from sentinel.config import ClaudeSettings


@dataclass
class LlmResult:
    """Answer from the model, with what it cost."""

    success: bool = False
    data: dict[str, Any] | None = None
    error: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    model: str | None = None
    duration_ms: int = 0


class Llm(Protocol):
    """Anything that can answer a prompt with schema-shaped JSON."""

    def ask(self, system: str, prompt: str, schema: dict[str, Any]) -> LlmResult:
        """Ask one question; never raises."""


def claude_available() -> bool:
    """True when the ``claude`` command is on the PATH."""
    return shutil.which("claude") is not None


def _main_model(model_usage: dict[str, Any]) -> str | None:
    """The model that did the work: the CLI may also list a small helper model."""
    if not model_usage:
        return None
    return max(model_usage, key=lambda name: model_usage[name].get("costUSD", 0) or 0)


def parse_cli_output(raw: str) -> LlmResult:
    """Turn the CLI's ``--output-format json`` document into an ``LlmResult``."""
    try:
        doc = json.loads(raw)
    except json.JSONDecodeError:
        return LlmResult(error=f"Claude CLI returned non-JSON output: {raw[:200]!r}")
    if not isinstance(doc, dict):
        return LlmResult(error="Claude CLI returned an unexpected document")
    usage = doc.get("usage") or {}
    result = LlmResult(
        input_tokens=int(usage.get("input_tokens", 0))
        + int(usage.get("cache_creation_input_tokens", 0))
        + int(usage.get("cache_read_input_tokens", 0)),
        output_tokens=int(usage.get("output_tokens", 0)),
        cost_usd=float(doc.get("total_cost_usd") or 0.0),
        model=_main_model(doc.get("modelUsage") or {}),
        duration_ms=int(doc.get("duration_ms") or 0),
    )
    if doc.get("is_error"):
        result.error = str(
            doc.get("result") or doc.get("subtype") or "Claude CLI error"
        )
        return result
    data = doc.get("structured_output")
    if data is None:
        try:
            data = json.loads(doc.get("result") or "")
        except json.JSONDecodeError:
            data = None
    if not isinstance(data, dict):
        result.error = "Claude did not return structured output"
        return result
    result.success = True
    result.data = data
    return result


class ClaudeCli:
    """Calls ``claude -p`` as a subprocess."""

    def __init__(self, settings: ClaudeSettings, workdir: Path) -> None:
        self._settings = settings
        self._workdir = workdir

    def _command(self, system: str, schema: dict[str, Any]) -> list[str]:
        command = [
            "claude",
            "-p",
            "--output-format",
            "json",
            "--json-schema",
            json.dumps(schema, separators=(",", ":")),
            "--system-prompt",
            system,
            "--tools",
            "",
            "--setting-sources",
            "",
            "--strict-mcp-config",
            "--no-session-persistence",
            "--disable-slash-commands",
        ]
        if self._settings.model:
            command += ["--model", self._settings.model]
        if self._settings.effort:
            command += ["--effort", self._settings.effort]
        if self._settings.max_budget_usd > 0:
            command += ["--max-budget-usd", str(self._settings.max_budget_usd)]
        return command

    def ask(self, system: str, prompt: str, schema: dict[str, Any]) -> LlmResult:
        """Send one prompt on stdin and parse the structured answer."""
        if not claude_available():
            return LlmResult(error="The 'claude' command was not found on the PATH")
        self._workdir.mkdir(parents=True, exist_ok=True)
        try:
            done = subprocess.run(
                self._command(system, schema),
                input=prompt,
                capture_output=True,
                text=True,
                timeout=self._settings.timeout_s,
                cwd=self._workdir,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return LlmResult(
                error=f"Claude CLI timed out after {self._settings.timeout_s}s"
            )
        except OSError as error:
            return LlmResult(error=f"Could not start the Claude CLI: {error}")
        if not done.stdout.strip():
            detail = done.stderr.strip()[:300] or f"exit code {done.returncode}"
            return LlmResult(error=f"Claude CLI produced no output: {detail}")
        return parse_cli_output(done.stdout)
