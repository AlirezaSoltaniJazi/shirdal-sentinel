"""Test data: a made-up person, address and phone number for a country."""

import json
from typing import Any

from nicegui import app, ui

from sentinel.testdata import (
    COUNTRIES,
    DEFAULT_COUNTRY,
    DEFAULT_DOMAIN,
    FIELDS,
    MAX_DIGITS,
    generate,
)
from sentinel.ui.layout import header, page_body


def _copy(value: str, what: str) -> None:
    ui.clipboard.write(value)
    ui.notify(f"{what} copied", type="positive", timeout=1200)


def _row(label: str, value: str, extra: tuple[str, str] | None = None) -> None:
    """One generated value with its Copy button; ``extra`` adds a second one."""
    with ui.row().classes("w-full items-center gap-3 no-wrap py-2 viz-row"):
        ui.label(label).classes("text-sm s-muted shrink-0").style("width: 150px")
        ui.label(value or "(none in this country)").classes("grow s-mono s-wrap")
        if extra is not None:
            ui.button(extra[0], on_click=lambda: _copy(extra[1], label)).props(
                "flat dense no-caps"
            ).tooltip("Copy the number without the country's code")
        ui.button(
            "Copy", icon="content_copy", on_click=lambda: _copy(value, label)
        ).props("flat dense no-caps").set_enabled(bool(value))


@ui.page("/data")
def page_testdata() -> None:
    """Generate a set of test data and copy single values out of it."""
    header("Test data")
    stored = app.storage.user.get("testdata") or {}
    chosen: dict[str, Any] = {
        "country": (
            stored.get("country")
            if stored.get("country") in COUNTRIES
            else DEFAULT_COUNTRY
        ),
        "digits": int(stored.get("digits") or 5),
        "domain": str(stored.get("domain") or DEFAULT_DOMAIN),
    }
    made: dict[str, dict[str, str]] = {}

    def renew() -> None:
        app.storage.user["testdata"] = dict(chosen)
        made["data"] = generate(chosen["country"], chosen["digits"], chosen["domain"])
        values.refresh()

    def choose(key: str, value: Any) -> None:
        if value in (None, ""):
            return
        chosen[key] = int(value) if key == "digits" else value
        renew()

    @ui.refreshable
    def values() -> None:
        data = made["data"]
        with ui.card().classes("w-full p-4 gap-0"):
            for key, label in FIELDS.items():
                local = ("No code", data["phone_local"]) if key == "phone" else None
                _row(label, data[key], local)

    with page_body():
        ui.label("Test data").classes("text-2xl font-bold")
        ui.label(
            "A made-up person for filling in forms: a name, an address and a phone "
            "number as the country writes them. Nothing here belongs to a real "
            "person on purpose. E-mail addresses use a domain kept for examples, "
            "so no real inbox gets your test mail; put in your own domain if you "
            "need to receive it."
        ).classes("text-sm s-muted -mt-3 max-w-2xl")
        with ui.card().classes("w-full p-4"):
            with ui.row().classes("w-full items-center gap-3"):
                ui.select(
                    {key: f"{info.label} · {key}" for key, info in COUNTRIES.items()},
                    value=chosen["country"],
                    label="Country and language",
                    with_input=True,
                    on_change=lambda event: choose("country", event.value),
                ).props("outlined dense options-dense").style("width: 320px")
                ui.number(
                    "Random number length",
                    value=chosen["digits"],
                    min=1,
                    max=MAX_DIGITS,
                    precision=0,
                    on_change=lambda event: choose("digits", event.value),
                ).props("outlined dense").style("width: 190px")
                ui.input(
                    "E-mail domain",
                    value=chosen["domain"],
                    on_change=lambda event: choose(
                        "domain", (event.value or "").strip()
                    ),
                ).props("outlined dense debounce=400").style("width: 220px")
                ui.space()
                ui.button(
                    "Copy all",
                    icon="content_copy",
                    on_click=lambda: _copy(
                        json.dumps(made["data"], ensure_ascii=False, indent=2),
                        "Everything",
                    ),
                ).props("flat no-caps").tooltip("Every value at once, as JSON")
                ui.button("Generate again", icon="refresh", on_click=renew).props(
                    "unelevated no-caps"
                )
        made["data"] = generate(chosen["country"], chosen["digits"], chosen["domain"])
        values()
