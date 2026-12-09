"""Running cards on several devices or browsers, one after another, all at
once, or spread between them: the form of the Test distribution page, and of
a card's own page for that card alone."""

import asyncio
import os
import signal
import sys
from pathlib import Path

from sentinel.config import BROWSERS
from sentinel.devices import EMULATOR, OFF, SIMULATOR, Device
from sentinel.i18n import later, t
from sentinel.models import Card
from sentinel.platforms import PLATFORMS, Platform
from sentinel.spread import API, BALANCES, BY_TIME, MODES, PARALLEL, SEQUENTIAL, SPREAD
from sentinel.programs import python_environment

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


ONE_CARD_ABOUT = later(
    "Run this card on several devices or browsers of its platform: one after "
    "another, or all at once."
)
# One card is not shared out: it runs on every target, or the form is not for it.
ONE_CARD_MODES = (SEQUENTIAL, PARALLEL)


def target_options(
    listed: list[Device], platform: Platform | None = None
) -> dict[str, str]:
    """What the run can go on: the devices that run or can be started, the
    browsers, and API for the API cards, as ``--on`` values with what the list
    shows for them. With a ``platform``, only what runs the cards of it."""
    options = {
        f"{device.platform.value}:{device.id}": f"{device.name} · {device.system}"
        for device in listed
        if (platform is None or device.platform is platform)
        and (device.state != OFF or device.kind in (EMULATOR, SIMULATOR))
    }
    if platform in (None, Platform.WEB):
        options.update({name: info.label for name, info in BROWSERS.items()})
    if platform is None:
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
    """Choose targets, cards and a way to run them; follow the run's lines.

    With a ``platform``, the form is a card's own: it runs the one card it is
    given on targets of that platform, one after another or all at once.
    """

    def __init__(
        self, root: Path, cards: dict[str, str], platform: Platform | None = None
    ) -> None:
        self.root = root
        self.cards = cards  # card id: name
        self.platform = platform
        self.process: asyncio.subprocess.Process | None = None
        self.targets_box = None
        self.log = None
        self.run_button = None

    @property
    def modes(self) -> tuple[str, ...]:
        """The ways to run that the form offers."""
        return ONE_CARD_MODES if self.platform else MODES

    def set_devices(self, listed: list[Device]) -> None:
        """Offer the devices the page found; what was picked stays picked."""
        if self.targets_box is None:
            return
        options = target_options(listed, self.platform)
        picked = [value for value in self.targets_box.value or [] if value in options]
        self.targets_box.set_options(options, value=picked)

    def build(self) -> None:
        """Lay the form out."""
        from nicegui import ui

        self.targets_box = (
            ui.select(
                target_options([], self.platform),
                multiple=True,
                label=t("Devices and browsers"),
                value=[],
            )
            .props("outlined dense use-chips")
            .classes("w-full")
        )
        cards_box = None
        if self.platform is None:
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
                {key: t(MODE_LABELS[key]) for key in self.modes}, value=PARALLEL
            ).props("no-caps dense")
            balance = None
            if SPREAD in self.modes:
                balance = (
                    ui.select(
                        {key: t(label) for key, label in BALANCE_LABELS.items()},
                        label=t("Weigh cards by"),
                        value=BY_TIME,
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
            cards = (
                list(self.cards) if cards_box is None else list(cards_box.value or [])
            )
            line = command(
                targets,
                cards,
                mode.value,
                balance.value if balance is not None else BY_TIME,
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
            env=python_environment(PYTHONUNBUFFERED="1"),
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


async def run_card_on_several(root: Path, card: Card) -> None:
    """A dialog that runs one card, as it is saved, on several devices or
    browsers of its platform. Closing it stops the run."""
    from nicegui import run, ui

    from sentinel import devices
    from sentinel.ui.layout import named

    if card.plan_stale() or card.ai_steps_pending():
        ui.notify(
            t(
                "Compile the card first: a run on several devices replays its "
                "compiled steps."
            ),
            type="warning",
        )
        return
    card_id, name, platform = card.id, card.name, card.platform
    form = RunSeveral(root, {card_id: name}, platform)
    heading = t("Run on several devices or browsers")
    with (
        ui.dialog().props(f'aria-label="{heading}"') as dialog,
        ui.card().classes("p-4 gap-2").style("width: 720px; max-width: 94vw"),
    ):
        with ui.row().classes("w-full items-center no-wrap"):
            title = ui.label(heading)
            title.classes("text-base font-medium grow")
            title.props('role="heading" aria-level="2"')
            close = ui.button(icon="close", on_click=dialog.close)
            named(close.props("flat round dense"), t("Close"))
        ui.label(t(ONE_CARD_ABOUT)).classes("text-sm s-muted")
        ui.label(name).classes("text-sm font-medium")
        form.build()
    dialog.on("hide", form.stop)
    dialog.open()
    if platform is not Platform.WEB:
        found = await run.io_bound(devices.list_devices, devices.find_tools())
        form.set_devices([d for listing in found.values() for d in listing.devices])
