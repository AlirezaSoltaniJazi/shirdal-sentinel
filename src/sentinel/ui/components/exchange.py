"""A request a step sent and the answer to it, as a run shows them."""

import json
from typing import Any

from sentinel.i18n import t, t_n


def exchange_title(exchange: dict[str, Any]) -> str:
    """One line for a request and its answer: ``POST /api/login · 200 OK · 12 ms``."""
    parts = [f"{exchange.get('method', '')} {exchange.get('url', '')}".strip()]
    if "status" in exchange:
        parts.append(f"{exchange['status']} {exchange.get('reason', '')}".strip())
        parts.append(f"{exchange.get('ms', 0)} ms")
        parts.append(size_text(int(exchange.get("size", 0))))
    else:
        parts.append(t("no answer"))
    return " · ".join(parts)


def size_text(size: int) -> str:
    """``87 bytes`` or ``2.4 kB``."""
    if size < 1000:
        return t_n(size, "{count} byte", "{count} bytes")
    return f"{size / 1000:.1f} kB"


def pretty(text: str) -> str:
    """A body laid out for reading: JSON on several lines, other text as it is."""
    try:
        return json.dumps(json.loads(text), indent=2, ensure_ascii=False)
    except ValueError:
        return text


def header_lines(headers: Any) -> str:
    """Headers as ``Name: value`` lines."""
    if not isinstance(headers, dict):
        return ""
    return "\n".join(f"{name}: {value}" for name, value in headers.items())


def _side(title: str, headers: str, body: str, note: str = "") -> None:
    from nicegui import ui

    with ui.column().classes("gap-1 min-w-0").style("flex: 1 1 320px"):
        ui.label(title).classes("text-xs font-semibold")
        with ui.column().classes("w-full gap-2 s-code"):
            if headers:
                ui.label(headers).classes("s-mono text-xs s-muted").style(
                    "white-space: pre-wrap; word-break: break-all"
                )
            if body:
                ui.label(body).classes("s-mono text-xs").style(
                    "white-space: pre-wrap; word-break: break-all; "
                    "max-height: 360px; overflow: auto; width: 100%"
                )
            if not headers and not body:
                ui.label(t("Nothing")).classes("text-xs s-muted")
        if note:
            ui.label(note).classes("text-xs s-muted")


def exchange_view(exchange: dict[str, Any], opened: bool = False) -> None:
    """A request and its answer, folded away until someone wants to read them."""
    from nicegui import ui

    with (
        ui.expansion(exchange_title(exchange), icon="swap_horiz", value=opened)
        .classes("w-full s-finding")
        .props("dense header-class='text-xs'")
    ):
        with ui.row().classes("w-full gap-4 items-start"):
            _side(
                t("Request"),
                header_lines(exchange.get("request_headers")),
                pretty(str(exchange.get("request_body") or "")),
            )
            if "status" in exchange:
                cut = t("Only the beginning of a long body is kept.")
                _side(
                    t("Answer"),
                    header_lines(exchange.get("headers")),
                    pretty(str(exchange.get("body") or "")),
                    cut if exchange.get("cut") else "",
                )
