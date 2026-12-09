"""The dialog that records a flow in a browser and opens it as a new card."""

import asyncio
import json
import sys
from dataclasses import dataclass, field
from typing import Any

from sentinel.config import Settings
from sentinel.profiles import list_profiles
from sentinel.i18n import later, t
from sentinel.programs import decoded, python_environment

_CLEAN = ""
_HOW = later(
    "A browser window has opened, with the recorder's window next to it. Do the "
    "flow there. To check something, use the toolbar at the top of the page: "
    "pick 'assert visibility', 'assert text' or 'assert value', then click the "
    "element. Close the browser window when you are done."
)


@dataclass
class Recorded:
    """How a recording ended: the new card, or why there is none."""

    card: str = ""
    steps: int = 0
    notes: list[str] = field(default_factory=list)
    error: str = ""


def record_command(name: str, url: str, profile: str, group: str) -> list[str]:
    """The command that records a flow and saves it as a card."""
    command = [sys.executable, "-m", "sentinel.cli", "record", name, "--json"]
    for flag, value in (("--url", url), ("--profile", profile), ("--group", group)):
        if value:
            command += [flag, value]
    return command


def read_outcome(code: int | None, stdout: str, stderr: str) -> Recorded:
    """What the record command reported when it ended."""
    lines = [line for line in stdout.splitlines() if line.strip()]
    if code == 0 and lines:
        try:
            data = json.loads(lines[-1])
            return Recorded(
                card=str(data["card"]),
                steps=int(data.get("steps", 0)),
                notes=[str(note) for note in data.get("notes", [])],
            )
        except ValueError, KeyError, TypeError:
            pass
    problem = [line for line in stderr.splitlines() if line.strip()]
    return Recorded(
        error=problem[-1] if problem else t("The recording did not finish.")
    )


async def _record(
    command: list[str], settings: Settings, running: dict[str, Any]
) -> Recorded:
    """Run the record command until its browser is closed."""
    process = await asyncio.create_subprocess_exec(
        *command,
        cwd=settings.root,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env=python_environment(),
    )
    running["process"] = process
    out, err = await process.communicate()
    running.pop("process", None)
    return read_outcome(process.returncode, decoded(out), decoded(err))


def _form(settings: Settings, groups: list[str]) -> dict[str, Any]:
    """The questions asked before recording: name, address, session and group."""
    from nicegui import ui

    from sentinel.ui.components.card_place import group_input

    profiles = {_CLEAN: t("Clean session (nothing remembered)")}
    profiles |= {
        saved.id: t("Profile: {name}", name=saved.name)
        for saved in list_profiles(settings)
    }
    with ui.column().classes("w-full gap-4").style("width: 460px") as box:
        ui.label(
            t(
                "Do the flow yourself in a browser. Every click, typed text and "
                "check becomes a step of a new card. No AI is used."
            )
        ).classes("text-sm s-muted")
        name = ui.input(t("Card name"), placeholder=t("Order a record"))
        name.props("outlined autofocus").classes("w-full")
        url = ui.input(t("Start at"), placeholder="https://example.com")
        url.props("outlined").classes("w-full")
        profile = ui.select(profiles, value=_CLEAN, label=t("Browser session"))
        profile.props("outlined").classes("w-full")
        group = group_input("", groups, lambda value: None).classes("w-full")
        problem = ui.label("").classes("text-sm text-negative s-wrap")
    return {
        "box": box,
        "name": name,
        "url": url,
        "profile": profile,
        "group": group,
        "problem": problem,
    }


async def record_flow_dialog(settings: Settings, groups: list[str]) -> None:
    """Ask what to record, record it, then open the new card."""
    from nicegui import ui

    running: dict[str, Any] = {}
    with ui.dialog().props("persistent") as dialog, ui.card().classes("p-6 gap-4"):
        ui.label(t("Record a flow")).classes("text-lg font-semibold")
        form = _form(settings, groups)
        with ui.column().classes("w-full gap-3").style("width: 460px") as busy:
            with ui.row().classes("items-center gap-3"):
                ui.spinner(size="20px")
                ui.label(t("Recording…")).classes("font-medium")
            ui.label(t(_HOW)).classes("text-sm s-muted")
        busy.set_visibility(False)

        def show(recording: bool) -> None:
            form["box"].set_visibility(not recording)
            begin.set_visibility(not recording)
            busy.set_visibility(recording)

        async def start() -> None:
            title = (form["name"].value or "").strip()
            if not title:
                ui.notify(t("Give the card a name"), type="warning")
                return
            command = record_command(
                title,
                (form["url"].value or "").strip(),
                form["profile"].value or "",
                (form["group"].value or "").strip(),
            )
            show(True)
            done = await _record(command, settings, running)
            if done.card:
                dialog.submit(done)
                return
            form["problem"].set_text(done.error)
            show(False)

        def cancel() -> None:
            process = running.get("process")
            if process is not None and process.returncode is None:
                process.terminate()  # closes the browser; nothing is saved
            dialog.submit(None)

        with ui.row().classes("w-full justify-end gap-2"):
            ui.button(t("Cancel"), on_click=cancel).props("flat")
            begin = ui.button(
                t("Start recording"), icon="fiber_manual_record", on_click=start
            ).props("unelevated")
    done = await dialog
    if isinstance(done, Recorded) and done.card:
        for note in done.notes:
            ui.notify(note, type="warning", timeout=12000, close_button=True)
        ui.navigate.to(f"/card/{done.card}")
