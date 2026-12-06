"""The panel of the Devices page that runs cards on several devices or
browsers: one after another, all at once, or spread between them."""

import asyncio
import os
import signal
import sys
from pathlib import Path

from sentinel.config import BROWSERS
from sentinel.devices import EMULATOR, OFF, SIMULATOR, Device
from sentinel.i18n import later, t
from sentinel.platforms import PLATFORMS, Platform
from sentinel.spread import API, BALANCES, MODES, PARALLEL, SPREAD

MODE_LABELS = {
    "sequential": later("Sequential"),
    "parallel": later("Parallel"),
    "spread": later("Spread"),
}
BALANCE_LABELS = {
    "time": later("Last run times"),
    "steps": later("Steps"),
    "count": later("One each"),
}
ABOUT = later(
    "Pick the devices or browsers, and the cards. Only the cards of their "
    "platforms run; pick API for the API cards. Sequential and parallel run "
    "every card on each one, one after another or all at once; spread shares "
    "the cards out between them, longest first, so the run ends sooner."
)


def target_options(listed: list[Device]) -> dict[str, str]:
    """What the run can go on: the devices that run or can be started, the
    browsers, and API for the API cards, as ``--on`` values with what the list
    shows for them."""
    options = {
        f"{device.platform.value}:{device.id}": f"{device.name} · {device.system}"
        for device in listed
        if device.state != OFF or device.kind in (EMULATOR, SIMULATOR)
    }
    options.update({name: info.label for name, info in BROWSERS.items()})
    options[API.label] = PLATFORMS[Platform.API].label
    return options


def command(
    targets: list[str],
    cards: list[str],
    mode: str,
    balance: str,
    only_plan: bool = False,
) -> list[str]:
    """The ``sentinel run`` that does what the panel was set to."""
    assert mode in MODES and balance in BALANCES
    line = [sys.executable, "-m", "sentinel.cli", "run", *cards]
    for target in targets:
        line += ["--on", target]
    line += ["--mode", mode, "--balance", balance]
    return line + (["--plan"] if only_plan else [])


class RunSeveral:
    """Choose targets, cards and a way to run them; follow the run's lines."""

    def __init__(self, root: Path, cards: dict[str, str]) -> None:
        self.root = root
        self.cards = cards  # card id: name
        self.process: asyncio.subprocess.Process | None = None
        self.targets_box = None
        self.log = None
        self.run_button = None

    def set_devices(self, listed: list[Device]) -> None:
        """Offer the devices the page found; what was picked stays picked."""
        if self.targets_box is None:
            return
        options = target_options(listed)
        picked = [value for value in self.targets_box.value or [] if value in options]
        self.targets_box.set_options(options, value=picked)

    def build(self) -> None:
        """Lay the panel out."""
        from nicegui import ui

        ui.label(t("Run cards on several devices")).classes("text-base font-medium")
        ui.label(t(ABOUT)).classes("text-sm s-muted")
        self.targets_box = (
            ui.select(
                target_options([]),
                multiple=True,
                label=t("Devices and browsers"),
                value=[],
            )
            .props("outlined dense use-chips")
            .classes("w-full")
        )
        cards_box = (
            ui.select(
                self.cards,
                multiple=True,
                label=t("Cards (none: all of them)"),
                value=[],
            )
            .props("outlined dense use-chips")
            .classes("w-full")
        )
        with ui.row().classes("items-center gap-4"):
            mode = ui.toggle(
                {key: t(label) for key, label in MODE_LABELS.items()}, value=PARALLEL
            ).props("no-caps dense")
            balance = (
                ui.select(
                    {key: t(label) for key, label in BALANCE_LABELS.items()},
                    label=t("Weigh cards by"),
                    value="time",
                )
                .props("outlined dense")
                .classes("min-w-40")
                .bind_visibility_from(mode, "value", lambda value: value == SPREAD)
            )

        async def go(only_plan: bool) -> None:
            targets = list(self.targets_box.value or [])
            if not targets:
                ui.notify(t("Pick at least one device or browser"), type="warning")
                return
            line = command(
                targets,
                list(cards_box.value or []),
                mode.value,
                balance.value,
                only_plan,
            )
            await self.follow(line)

        with ui.row().classes("items-center gap-2"):
            ui.button(
                t("Show the plan"), icon="account_tree", on_click=lambda: go(True)
            ).props("flat no-caps")
            self.run_button = ui.button(
                t("Run"), icon="play_arrow", on_click=lambda: go(False)
            ).props("no-caps")
            ui.button(t("Stop"), icon="stop", on_click=self.stop).props(
                "flat no-caps"
            ).bind_visibility_from(self, "process", lambda p: p is not None)
        self.log = ui.log(max_lines=2000).classes("w-full h-64 text-xs")

    async def follow(self, line: list[str]) -> None:
        """Start the run and show its lines as they come."""
        from nicegui import ui

        if self.process is not None or self.log is None:
            return
        self.log.clear()
        self.process = await asyncio.create_subprocess_exec(
            *line,
            cwd=self.root,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            env={**os.environ, "PYTHONUNBUFFERED": "1"},
            start_new_session=True,  # so Stop ends its lanes too
        )
        assert self.process.stdout is not None
        try:
            async for raw in self.process.stdout:
                self.log.push(raw.decode(errors="replace").rstrip())
            code = await self.process.wait()
        finally:
            self.process = None
        if "--plan" not in line:
            ui.notify(
                (
                    t("The run ended: every card passed")
                    if code == 0
                    else t("The run ended: some cards did not pass")
                ),
                type="positive" if code == 0 else "negative",
            )

    def stop(self) -> None:
        """End the run and every lane it started."""
        if self.process is not None and self.process.returncode is None:
            try:
                os.killpg(self.process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
