"""What one step did in a run: message, accessibility findings, screenshot."""

from typing import Any

from sentinel.i18n import later, t
from sentinel.ui.colour_vision import IDLE
from sentinel.ui.components.exchange import exchange_view
from sentinel.ui.components.findings import findings
from sentinel.ui.components.pills import CHECK_TYPES, STATUS_HEX
from sentinel.ui.layout import pressable


def format_duration(milliseconds: int) -> str:
    """``850 ms`` or ``2.4 s``."""
    if milliseconds < 1000:
        return f"{milliseconds} ms"
    return f"{milliseconds / 1000:.1f} s"


def format_cost(result: dict[str, Any]) -> str:
    """Token and money summary, or an empty string when nothing was spent."""
    tokens_in = result.get("input_tokens", 0)
    tokens_out = result.get("output_tokens", 0)
    if not tokens_in and not tokens_out:
        return ""
    cost = result.get("cost_usd", 0)
    return t(
        "{tokens_in} in / {tokens_out} out tokens · ${cost}",
        tokens_in=f"{tokens_in:,}",
        tokens_out=f"{tokens_out:,}",
        cost=f"{cost:.4f}",
    )


def step_result(result: dict[str, Any], run_id: str | None) -> None:
    """Details of a finished step. Shows nothing for a clean pass with no notes."""
    from nicegui import ui

    status = result.get("status", "skipped")
    message = result.get("message") or ""
    details = result.get("details") or []
    screenshot = result.get("screenshot")
    artifact = result.get("artifact")
    exchange = result.get("exchange")
    cost = format_cost(result)
    # A step that was never run has nothing to show; a skip check that held does.
    idle = status == "skipped" and not result.get("skip_rest")
    if idle or not (message or details or screenshot or cost or exchange):
        return
    with ui.column().classes("w-full gap-2"):
        if message and not (status == "passed" and message.startswith("Opened ")):
            colour = "text-negative" if status == "failed" else ""
            if status == "error":
                colour = "text-warning"
            ui.label(message).classes(f"text-sm s-wrap {colour}")
        if cost:
            with ui.row().classes("items-center gap-1 s-muted"):
                ui.icon("auto_awesome", size="14px")
                ui.label(
                    t("Compiled by Claude in this run: {cost}", cost=cost)
                ).classes("text-xs")
        if details:
            findings(result)
        if exchange:
            # A request that failed is opened: its answer is why it failed.
            exchange_view(exchange, opened=status in ("failed", "error"))
        if artifact and run_id:
            with ui.row().classes("items-center gap-1"):
                ui.icon("description", size="16px").classes("s-muted")
                ui.link(
                    t("Open {artifact}", artifact=artifact),
                    f"/artifacts/{run_id}/{artifact}",
                    new_tab=True,
                ).classes("text-sm")
        if screenshot and run_id:
            source = f"/artifacts/{run_id}/{screenshot}"
            with (
                ui.dialog() as dialog,
                ui.card().classes("p-2").style("max-width: 92vw"),
            ):
                ui.image(source).style("width: 88vw; max-width: 1280px")
            with ui.column().classes("gap-1"):
                caption, larger = {
                    "passed": (
                        t("Screenshot after this step"),
                        t("Screenshot after this step: show it larger"),
                    ),
                    "skipped": (
                        t("Screenshot of what was already there"),
                        t("Screenshot of what was already there: show it larger"),
                    ),
                }.get(
                    status,
                    (
                        t("Screenshot at the moment it failed"),
                        t("Screenshot at the moment it failed: show it larger"),
                    ),
                )
                ui.label(caption).classes("text-xs s-muted")
                small = ui.image(source).classes("rounded cursor-pointer")
                small.style("width: 280px; border: 1px solid var(--s-border)")
                pressable(small, larger, dialog.open)


def check_panel(scan: dict[str, Any], run_id: str | None) -> None:
    """A check the run made by itself, as a block of its own under its step."""
    from nicegui import ui

    from sentinel.ui.components.pills import status_pill

    label, colour, icon = CHECK_TYPES.get(
        scan.get("type", ""), (later("Check"), IDLE, "rule")
    )
    status = scan.get("status", "passed")
    edge = STATUS_HEX.get(status, colour) if status != "passed" else colour
    with ui.column().classes("w-full gap-2 s-check").style(f"--s-accent: {edge}"):
        with ui.row().classes("w-full items-center gap-3 no-wrap"):
            ui.icon(icon, size="20px").style(f"color: {colour}")
            with ui.column().classes("gap-0 grow min-w-0"):
                ui.label(t(label)).classes("text-xs font-semibold").style(
                    f"color: {colour}"
                )
                # The run wrote the text down in English, under the English name.
                title = str(scan.get("text") or t(label)).removeprefix(f"{label} of ")
                ui.label(title).classes("text-sm font-medium s-wrap")
            status_pill(status)
            if scan.get("duration_ms"):
                ui.label(format_duration(scan["duration_ms"])).classes(
                    "text-xs s-muted shrink-0"
                )
        step_result(scan, run_id)


def step_outcome(
    result: dict[str, Any] | None, scans: list[dict[str, Any]], run_id: str | None
) -> None:
    """What a step did and, under it, the checks the run made after it."""
    if result:
        step_result(result, run_id)
    for scan in scans:
        check_panel(scan, run_id)
