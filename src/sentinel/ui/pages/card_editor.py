"""Card page: edit the steps of a test case, run it and watch the result."""

from collections.abc import Callable
from typing import Any

import yaml
from nicegui import ui

from sentinel.data_rows import clean_rows, placeholders, shape_rows
from sentinel.describe import default_text, describe_step, step_state
from sentinel.engine.control import PAUSE, RUN, STOP
from sentinel.models import (
    LANGUAGE_COLUMNS,
    Card,
    CardKind,
    Step,
    StepMeta,
    StepType,
    Strategy,
    Target,
)
from sentinel.platforms import PLATFORMS, Platform
from sentinel.runs import failed_rows
from sentinel.ui.components.accessibility_form import scan_options
from sentinel.ui.components.card_settings import card_settings
from sentinel.ui.services import (
    get_cards,
    get_favorites,
    get_locators,
    get_runs,
    get_settings,
)
from sentinel.ui.components.confirm import confirm
from sentinel.ui.components.data_rows import data_rows_editor
from sentinel.ui.components.load_section import LoadSection
from sentinel.ui.components.pills import (
    STATUS_HEX,
    TYPE_HEX,
    TYPE_ICONS,
    TYPE_LABELS,
    state_pill,
    status_pill,
    step_pills,
    type_pill,
)
from sentinel.ui.components.row_picker import pick_row
from sentinel.ui.components.run_keep import keep_menu
from sentinel.ui.components.run_several import run_card_on_several
from sentinel.ui.components.api_step import api_step_form
from sentinel.ui.components.step_options import (
    API_HINT,
    LOCATOR_HINT,
    options_editor,
)
from sentinel.ui.components.step_result import (
    format_cost,
    format_duration,
    step_outcome,
)
from sentinel.ui.layout import header, named, page_body
from sentinel.ui.run_control import ACTIVE, RunHandle, ask, poll, start_run
from sentinel.ui.run_progress import progress_text, row_summary
from sentinel.i18n import t, t_n

_STATUS_ICONS = {
    "passed": "check_circle",
    "failed": "cancel",
    "error": "error",
    "skipped": "remove_circle_outline",
}
_AUTO = "auto"
_NO_LINE_BREAK = "(event) => { if (event.key === 'Enter') event.preventDefault(); }"
# The step types whose element Claude finds, so a locator strategy can be pinned.
_LOCATED = (StepType.ACTION, StepType.ASSERT, StepType.EXTRACT)


def one_line(text: str | None) -> str:
    """A card's name as typed, on one line: a break pasted in is a space."""
    return " ".join((text or "").splitlines())


def _compiled_by(meta: StepMeta) -> str:
    """Who compiled a step and, for Claude, with which model and at what cost."""
    if meta.compiled_by == "claude":
        line = t(
            "Compiled by Claude ({model}) · {sent} in / {received} out tokens · "
            "${cost}",
            model=meta.model or t("unknown model"),
            sent=f"{meta.input_tokens:,}",
            received=f"{meta.output_tokens:,}",
            cost=f"{meta.cost_usd:.4f}",
        )
    elif meta.compiled_by == "rule":
        line = t("Compiled by a rule")
    else:
        line = t("Compiled by your options")
    return f"{line} · {meta.note}" if meta.note else line


class CardEditor:
    """State and behaviour of one open card page."""

    def __init__(self, card: Card) -> None:
        self.card = card
        self.handle: RunHandle | None = ACTIVE.get(card.id)
        self.timer: ui.timer | None = None
        self._load: LoadSection | None = None
        self._sync_description: Callable[[], None] | None = None
        self._data_shown: tuple[int, tuple[str, ...]] | None = None
        self._open: set[str] = set()  # steps whose Details are open
        # What the next run keeps, as a person chose it; None: as the settings say.
        self.keep: Callable[[], str | None] = lambda: None
        # Saves by the current run that this page has already picked up.
        self._card_saves = self.handle.card_saves if self.handle else 0

    # ── state ────────────────────────────────────────────────────────────

    @property
    def free(self) -> bool:
        """True for a free description card, whose steps Claude works out."""
        return self.card.kind is CardKind.FREE

    @property
    def running(self) -> bool:
        """True while a run of this card is in progress."""
        return self.handle is not None and not self.handle.finished

    def save(self, notify: bool = True) -> bool:
        """Write the card to disk."""
        if not self.card.name.strip():
            ui.notify(t("The card needs a name"), type="warning")
            return False
        if self._load is not None and not self._load.understood():
            return False
        kept = clean_rows(self.card.data)
        if kept != self.card.data:
            self.card.data[:] = kept
            self._data_section.refresh()
        get_cards().save(self.card)
        if notify:
            ui.notify(t("Saved"), type="positive", timeout=1200)
        return True

    def reload(self) -> None:
        """Pick up what a run wrote to the card file: its compiled steps.

        Only the steps are taken over. The rest of the card stays as it is on
        this page, so a setting changed here while the run was going, such as
        the browser window, is not thrown away when the run ends.
        """
        loaded = get_cards().get(self.card.id)
        if loaded.card is not None:
            self.card.steps = loaded.card.steps
            self.card.generated_from = loaded.card.generated_from

    # ── running ──────────────────────────────────────────────────────────

    async def _run_on_several(self) -> None:
        """Run the card, as it is saved, on several devices or browsers."""
        if not self.running and self.save(notify=False):
            await run_card_on_several(get_settings().root, self.card)

    async def run(
        self,
        allow_ai: bool = False,
        heal: bool = False,
        first_row: int = 0,
        only_rows: tuple[int, ...] = (),
    ) -> None:
        """Save, then start a run of this card.

        ``first_row`` starts at a later data row; ``only_rows`` runs just those.
        """
        if self.running or not self.save(notify=False):
            return
        if self.free and not self.card.description.strip():
            ui.notify(t("Write a description first"), type="warning")
            return
        if not self.free and not self.card.steps:
            ui.notify(t("Add a step first"), type="warning")
            return
        self.handle = await start_run(
            get_settings(),
            self.card.id,
            get_cards().path_for(self.card.id),
            allow_ai=allow_ai,
            heal=heal,
            first_row=first_row,
            only_rows=only_rows,
            keep=self.keep(),
        )
        self._card_saves = 0
        if self.timer is not None:
            self.timer.activate()
        self.refresh()

    def _ask(self, request: str) -> None:
        """Pause, continue or stop the run in progress."""
        if self.handle is not None:
            ask(self.handle, request)
            self.status_bar.refresh()

    async def _run_failed_rows(self) -> None:
        """Replay only the data rows that failed in this card's latest run."""
        summary = self.handle.summary if self.handle else None
        if summary is not None:
            steps = summary.get("steps", [])  # the run this page is showing
        else:
            latest = get_runs().recent(limit=1, card_id=self.card.id)
            steps = latest[0].steps if latest else []
        rows = [row for row in failed_rows(steps) if row < len(self.card.data)]
        if not rows:
            ui.notify(t("No row failed in the latest run of this card"), type="info")
            return
        await self.run(only_rows=tuple(rows))

    async def _run_from_row(self) -> None:
        """Ask which data row to start at, then replay from there."""
        row = await pick_row(len(self.card.data))
        if row is not None:
            await self.run(first_row=row - 1)

    def tick(self) -> None:
        """Poll the run; called by the page timer."""
        handle = self.handle
        if handle is None:
            return
        changed = poll(handle)
        if handle.finished:
            if self.timer is not None:
                self.timer.deactivate()
            self.reload()
            changed = True
        elif handle.card_saves != self._card_saves:
            # The run wrote new steps to the card: show those, not the old ones.
            self._card_saves = handle.card_saves
            self.reload()
            changed = True
        if changed:
            self.refresh()

    def refresh(self) -> None:
        """Redraw everything that depends on the card or the run."""
        self.toolbar.refresh()
        self.status_bar.refresh()
        self.steps.refresh()
        if self._sync_description is not None:
            self._sync_description()
        # Redrawn only when its columns or the card object changed, so typing
        # in a cell is never interrupted by a run's progress updates.
        if self._data_shown != self._data_key():
            self._data_section.refresh()

    # ── step editing ─────────────────────────────────────────────────────

    def add_step(self, step_type: StepType) -> None:
        """Append an empty step of the chosen type."""
        self.card.steps.append(Step(type=step_type))
        self.handle = None
        self.refresh()

    def delete_step(self, index: int) -> None:
        """Remove a step."""
        del self.card.steps[index]
        self.handle = None
        self.refresh()

    def move_step(self, index: int, offset: int) -> None:
        """Swap a step with its neighbour."""
        other = index + offset
        steps = self.card.steps
        if 0 <= other < len(steps):
            steps[index], steps[other] = steps[other], steps[index]
            self.handle = None
            self.refresh()

    def set_type(self, step: Step, value: str) -> None:
        """Change a step's type; its compiled form no longer applies."""
        step.type = StepType(value)
        step.compiled = None
        step.meta = None
        step.options = {}
        self.refresh()

    def forget(self, step: Step) -> None:
        """Drop a step's compiled form so it is compiled again."""
        step.compiled = None
        step.meta = None
        self.refresh()

    def approve(self, step: Step) -> None:
        """Accept a locator that Claude repaired."""
        if step.meta is not None:
            step.meta.needs_review = False
            self.save(notify=False)
            self.refresh()

    def set_strategy(self, step: Step, value: str) -> None:
        """Pin (or unpin) the locator strategy Claude's pick must use."""
        if value == _AUTO:
            step.options.pop("strategy", None)
        else:
            step.options["strategy"] = value
        self.refresh()

    def set_options(self, step: Step, text: str) -> None:
        """Replace a step's options from YAML typed by the user."""
        try:
            parsed = yaml.safe_load(text) if text.strip() else {}
        except yaml.YAMLError as error:
            ui.notify(t("Not valid YAML: {error}", error=error), type="negative")
            return
        if not isinstance(parsed, dict):
            ui.notify(t("Options must be a list of key: value lines"), type="negative")
            return
        step.options = parsed
        self.refresh()

    async def delete_card(self) -> None:
        """Delete this card after confirmation."""
        if await confirm(
            t("Delete '{name}'?", name=self.card.name),
            t("The card file is removed. Past runs stay in the history."),
        ):
            get_cards().delete(self.card.id)
            get_favorites().discard(self.card.id)
            ui.navigate.to("/")

    def _set_permanent(self, permanent: bool) -> bool:
        """Move the card to the committed folder, or back to this computer only."""
        if self.running:
            ui.notify(t("The card cannot be moved while it runs"), type="warning")
            return False
        if not self.save(notify=False):
            return False
        moved = get_cards().set_permanent(self.card.id, permanent)
        place = t("Permanent: part of your next commit") if permanent else t("Personal")
        ui.notify(
            moved.error or place, type="positive" if moved.success else "negative"
        )
        return moved.success

    # ── rendering ────────────────────────────────────────────────────────

    def build(self) -> None:
        """Lay out the page."""
        with page_body():
            with ui.link(target="/").classes(
                "no-underline s-muted flex items-center gap-1"
            ):
                ui.icon("arrow_back", size="16px")
                ui.label(t("All cards")).classes("text-sm")
            self._title_row()
            card_settings(
                lambda: self.card,
                self.free,
                self._set_permanent,
                # A secret is not a data column: the rows are drawn again.
                self._data_section.refresh,
            )
            if self.free:
                self._description_box()
            self._data_section()
            self.status_bar()
            self.steps()
            if not self.free:
                self._add_row()
            if self.card.platform is Platform.API:
                self._load = LoadSection(
                    lambda: self.card, lambda: self.save(notify=False)
                )
                self._load.build()
        self.timer = ui.timer(0.4, self.tick, active=self.running)

    def _title_row(self) -> None:
        # The name is a field to type in, so the page's heading is said apart.
        heading = ui.label(self.card.name or t("Card")).classes("sr-only")
        heading.props('role="heading" aria-level="1"')
        # The name has a line of its own and wraps, so a long one is read
        # whole; the buttons go under it, and wrap on a narrow window.
        name = ui.textarea(value=self.card.name, placeholder=t("Card name"))
        name.props(
            "borderless dense autogrow rows=1 input-class='text-2xl font-bold'"
        ).classes("w-full")
        named(name, t("Card name"))
        # A name is one line: Enter adds no break to it.
        name.on("keydown", js_handler=_NO_LINE_BREAK)
        name.on_value_change(
            lambda event: setattr(self.card, "name", one_line(event.value))
        )
        with ui.row().classes("w-full items-center gap-2"):
            info = PLATFORMS[self.card.platform]
            ui.label(t("{label} card", label=info.label)).classes(
                "s-pill s-muted shrink-0"
            ).tooltip(t(info.about))
            ui.space()
            self.toolbar()

    @ui.refreshable_method
    def toolbar(self) -> None:
        """Save and run buttons."""
        pending = self.card.ai_steps_pending()
        busy = self.running
        with ui.row().classes("items-center gap-2"):
            browser, device = self.card.uses_browser(), self.card.uses_device()
            if browser or device:
                # A card that only calls an API has nothing of these to keep.
                self.keep = keep_menu(get_settings().capture, browser, device)
            save = ui.button(t("Save"), on_click=self.save).props("flat")

            async def here() -> None:  # NiceGUI's click event is no ``allow_ai``
                await self.run()

            if browser or device:
                # Here, or on several devices or browsers of the card's platform.
                run = ui.dropdown_button(
                    t("Run"), icon="play_arrow", split=True, on_click=here
                ).props(f'auto-close toggle-aria-label="{t("Other ways to run")}"')
                with run:
                    ui.item(
                        t("On several devices or browsers…"),
                        on_click=self._run_on_several,
                    )
            else:
                run = ui.button(t("Run"), icon="play_arrow", on_click=here)
            run.props("outline").tooltip(t("Replay the compiled steps. Uses no AI."))
            compile_run = ui.button(
                t("Compile & run"),
                icon="auto_awesome",
                on_click=lambda: self.run(allow_ai=True),
            ).props("unelevated")
            if self.card.plan_stale():
                hint = t("Claude works through the description and saves the steps.")
            elif pending:
                hint = t_n(
                    pending,
                    "Claude compiles {count} new or edited step, then runs.",
                    "Claude compiles {count} new or edited steps, then runs.",
                )
            else:
                hint = t("Nothing to compile: every step is ready.")
            compile_run.tooltip(hint)
            if pending:
                with compile_run:
                    ui.badge(str(pending)).props("floating color=warning")
            for button in (save, run, compile_run):
                button.set_enabled(not busy)
            more = ui.button(icon="more_vert").props("flat round dense")
            with named(more, t("More actions")):
                with ui.menu():
                    repair = ui.menu_item(
                        t("Run and let Claude repair broken locators"),
                        on_click=lambda: self.run(heal=True),
                    )
                    repair.set_enabled(not busy)
                    if self.card.data:
                        chosen = ui.menu_item(
                            t("Run from a chosen row…"), on_click=self._run_from_row
                        )
                        chosen.set_enabled(not busy)
                        failed = ui.menu_item(
                            t("Run the rows that failed last time"),
                            on_click=self._run_failed_rows,
                        )
                        failed.set_enabled(not busy)
                    if self.free:
                        again = ui.menu_item(
                            t("Work out the steps again"), on_click=self._regenerate
                        )
                        convert = ui.menu_item(
                            t("Convert to a step card"), on_click=self._convert
                        )
                        for item in (again, convert):
                            item.set_enabled(not busy and bool(self.card.steps))
                    ui.separator()
                    ui.menu_item(t("Delete card"), on_click=self.delete_card).classes(
                        "text-negative"
                    )

    def _columns(self) -> list[str]:
        """The ``{{placeholder}}`` names used anywhere in the card."""
        used = placeholders(" ".join(self.card.texts()))
        # The language of a run is filled in by the run, a secret is read from
        # the environment and a kept value comes from an answer: none of them
        # is a column of the data rows.
        apart = {*LANGUAGE_COLUMNS, *self.card.outside(), *self.card.kept()}
        return [name for name in used if name not in apart]

    def _data_key(self) -> tuple[int, tuple[str, ...]]:
        return id(self.card), tuple(self._columns())

    def _data_changed(self) -> None:
        if self._data_shown != self._data_key():
            self._data_section.refresh()

    @ui.refreshable_method
    def _data_section(self) -> None:
        """Data rows, shown as soon as the card uses a placeholder or has rows."""
        self._data_shown = self._data_key()
        columns = self._columns()
        if not columns and not self.card.data:
            return
        self.card.data[:] = shape_rows(self.card.data, columns)
        unused = [name for name in (self.card.data or [{}])[0] if name not in columns]
        data_rows_editor(self.card.data, columns, unused, self._data_section.refresh)

    def _idle_hint(self, pending: int, total: int) -> str:
        """What the next run will do and cost, in one sentence."""
        if self.free and not self.card.description.strip():
            return t("Describe the test above, then press 'Compile & run'.")
        if self.card.plan_stale():
            return t(
                "On the next 'Compile & run' Claude works through the description "
                "and saves the steps. After that, runs use no AI."
            )
        if not total:
            return t("Add steps below, then compile and run.")
        if pending:
            return t(
                "{pending} of {total} steps will use Claude on the next "
                "'Compile & run'. The others cost nothing.",
                pending=pending,
                total=total,
            )
        return t("Every step is ready. Runs use no AI.")

    @ui.refreshable_method
    def status_bar(self) -> None:
        """One line on the state of the run, or on what a run would cost."""
        handle = self.handle
        total = len(self.card.steps)
        with ui.card().classes("w-full px-4 py-3"):
            if handle is None:
                pending = self.card.ai_steps_pending()
                with ui.row().classes("items-center gap-2 s-muted"):
                    ui.icon("auto_awesome" if pending else "bolt", size="18px")
                    ui.label(self._idle_hint(pending, total)).classes("text-sm")
                return
            if not handle.finished:
                with ui.row().classes("w-full items-center gap-3 no-wrap"):
                    if handle.paused:
                        ui.icon("pause_circle", size="20px").classes("s-muted")
                    else:
                        ui.spinner(size="18px")
                    ui.label(progress_text(handle, total)).classes(
                        "text-sm font-medium grow s-wrap"
                    )
                    self._run_buttons(handle)
                progress = ui.linear_progress(
                    value=len(handle.steps) / max(total, 1), show_value=False
                ).props("rounded size=4px")
                if handle.exploring:
                    progress.props("indeterminate")  # the number of steps is unknown
                progress.classes("mt-2")
                return
            if handle.failure:
                with ui.row().classes("items-center gap-2 text-negative"):
                    ui.icon("report", size="18px")
                    ui.label(handle.failure).classes("text-sm break-words")
                return
            self._finished(handle)

    def _finished(self, handle: RunHandle) -> None:
        """The outcome of the last run, and how to go on after a stop."""
        summary = handle.summary or {}
        with ui.row().classes("w-full items-center gap-3"):
            status_pill(summary.get("status", "error"))
            ui.label(format_duration(summary.get("duration_ms", 0))).classes(
                "text-sm s-muted"
            )
            cost = format_cost(summary)
            ui.label(cost or t("No Claude tokens used")).classes("text-sm s-muted")
            if summary.get("healed"):
                ui.label(t("Repaired during this run")).classes("text-sm text-warning")
            rows = row_summary(summary)
            if rows:
                ui.label(rows).classes("text-sm s-muted")
            ui.space()
            ui.link(t("Open run"), f"/runs/{handle.run_id}").classes("text-sm")
        stopped = summary.get("status") == "stopped"
        if summary.get("error"):
            tone = "s-muted" if stopped else "text-negative"
            ui.label(summary["error"]).classes(f"text-sm {tone} pt-1")
        resume = summary.get("resume_row")
        if stopped and resume is not None and resume < len(self.card.data):
            ui.button(
                t("Continue from row {value}", value=resume + 1),
                icon="play_arrow",
                on_click=lambda: self.run(first_row=resume),
            ).props("outline").classes("mt-2")
        bad = len(failed_rows(summary.get("steps", [])))
        if bad and not self.card.plan_stale():
            ui.button(
                t_n(
                    bad,
                    "Run the {count} failed row again",
                    "Run the {count} failed rows again",
                ),
                icon="replay",
                on_click=self._run_failed_rows,
            ).props("outline").classes("mt-2")
        waiting = len(get_locators().pending(self.card.id))
        if waiting:
            with ui.row().classes("items-center gap-2 pt-1 text-warning"):
                ui.icon("healing", size="18px")
                ui.label(
                    t_n(
                        waiting,
                        "{count} locator change waiting for your approval.",
                        "{count} locator changes waiting for your approval.",
                    )
                ).classes("text-sm")
                ui.link(t("Review"), "/locators").classes("text-sm")

    def _run_buttons(self, handle: RunHandle) -> None:
        """Pause or continue, and stop, for the run in progress."""
        stopping = handle.request == STOP
        with ui.row().classes("items-center gap-1 no-wrap shrink-0"):
            if handle.request == PAUSE:
                switch = ui.button(
                    t("Continue"), icon="play_arrow", on_click=lambda: self._ask(RUN)
                )
                switch.tooltip(t("Go on with the next step."))
            else:
                switch = ui.button(
                    t("Pause"), icon="pause", on_click=lambda: self._ask(PAUSE)
                )
                switch.tooltip(
                    t(
                        "Wait before the next step. The browser stays open, "
                        "and nothing is lost."
                    )
                )
            stop = ui.button(t("Stop"), icon="stop", on_click=lambda: self._ask(STOP))
            stop.tooltip(
                t(
                    "End the run after the current step. Everything saved so far is "
                    "kept, and the run gets its report."
                )
            )
            switch.props("flat dense")
            stop.props("flat dense color=negative")
            for button in (switch, stop):
                button.set_enabled(not stopping)

    @ui.refreshable_method
    def steps(self) -> None:
        """The list of step rows."""
        if self.free:
            self._generated_rows()
            return
        if not self.card.steps:
            with ui.card().classes("w-full p-8 items-center gap-2"):
                ui.icon("playlist_add", size="32px").classes("s-muted")
                ui.label(t("This card has no steps yet")).classes("font-medium")
                ui.label(t("Pick a step type below to add the first one.")).classes(
                    "text-sm s-muted"
                )
            return
        with ui.column().classes("w-full gap-3"):
            for index, step in enumerate(self.card.steps):
                self._step_row(index, step)

    def _marker(self, index: int, result: dict[str, Any] | None, active: bool) -> None:
        if active:
            ui.spinner(size="22px")
        elif result and result.get("status") in _STATUS_ICONS:
            status = result["status"]
            ui.icon(_STATUS_ICONS[status], size="26px").style(
                f"color: {STATUS_HEX[status]}"
            )
        else:
            ui.label(str(index + 1)).classes("s-index")

    def _step_row(self, index: int, step: Step) -> None:
        handle = self.handle
        result = handle.steps.get(index) if handle else None
        active = self.running and handle is not None and handle.current == index
        locked = self.running
        accent = TYPE_HEX[step.type.value]
        if result and result.get("status") in ("passed", "failed", "error"):
            accent = STATUS_HEX[result["status"]]
        with (
            ui.card().classes("s-step w-full p-3 gap-2").style(f"--s-accent: {accent}")
        ):
            with ui.row().classes("w-full items-center gap-3 no-wrap"):
                self._marker(index, result, active)
                kind = ui.select(
                    {key: t(label) for key, label in TYPE_LABELS.items()},
                    value=step.type.value,
                    on_change=lambda event, step=step: self.set_type(step, event.value),
                ).props("dense outlined options-dense")
                kind.classes("shrink-0").style("width: 184px")
                with kind.add_slot("prepend"):
                    ui.icon(TYPE_ICONS[step.type.value], size="18px").style(
                        f"color: {TYPE_HEX[step.type.value]}"
                    )
                text = ui.input(value=step.text, placeholder=default_text(step.type))
                text.props("dense outlined").classes("grow")
                state_box = ui.row().classes("shrink-0")

                def draw_state(step: Step = step, box: ui.row = state_box) -> None:
                    box.clear()
                    with box:
                        step_pills(step_state(step), step.is_soft())

                def on_text(event: Any, step: Step = step) -> None:
                    step.text = event.value or ""
                    draw_state()

                text.on_value_change(on_text)
                text.on("blur", self.toolbar.refresh)
                text.on("blur", self.status_bar.refresh)
                text.on("blur", self._data_changed)
                draw_state()
                if result and result.get("duration_ms"):
                    ui.label(format_duration(result["duration_ms"])).classes(
                        "text-xs s-muted shrink-0"
                    )
                with ui.row().classes("items-center gap-0 no-wrap shrink-0"):
                    up = ui.button(
                        icon="arrow_upward",
                        on_click=lambda i=index: self.move_step(i, -1),
                    )
                    down = ui.button(
                        icon="arrow_downward",
                        on_click=lambda i=index: self.move_step(i, 1),
                    )
                    remove = ui.button(
                        icon="delete_outline",
                        on_click=lambda i=index: self.delete_step(i),
                    )
                    for button in (up, down, remove):
                        button.props("flat round dense size=sm color=grey-6")
                        button.set_enabled(not locked)
                    number = index + 1
                    labels = (
                        (up, t("Move up"), t("Move up {number}", number=number)),
                        (down, t("Move down"), t("Move down {number}", number=number)),
                        (
                            remove,
                            t("Delete step"),
                            t("Delete step {number}", number=number),
                        ),
                    )
                    for button, label, name in labels:
                        named(button, name).tooltip(label)
            for control in (kind, text):
                control.set_enabled(not locked)
            if step.compiled is not None and not step.is_stale():
                with ui.row().classes("items-center gap-2 pl-10 s-muted no-wrap"):
                    ui.icon("subdirectory_arrow_right", size="16px")
                    ui.label(describe_step(step)).classes("text-sm s-wrap")
            scans = handle.scans.get(index, []) if handle else []
            if result or scans:
                with ui.column().classes("w-full pl-10 gap-3"):
                    step_outcome(result, scans, handle.run_id if handle else None)
            self._details(step)

    def _details(self, step: Step, editable: bool = True) -> None:
        # Kept open over a redraw, so a choice made inside does not close them.
        with (
            ui.expansion(t("Details"), value=step.id in self._open)
            .classes("w-full pl-8 s-muted")
            .props("dense header-class='text-xs'")
            .on_value_change(
                lambda e: (self._open.add if e.value else self._open.discard)(step.id)
            )
        ):
            with ui.column().classes("w-full gap-3 pt-1"):
                meta = step.meta
                if meta and meta.needs_review:
                    with ui.row().classes("items-center gap-3 text-warning"):
                        ui.icon("build_circle", size="18px")
                        ui.label(
                            t("Claude repaired this step. Check the locators below.")
                        ).classes("text-sm")
                        ui.button(
                            t("Looks right"),
                            on_click=lambda step=step: self.approve(step),
                        ).props("flat dense")
                target = getattr(step.compiled, "target", None)
                if isinstance(target, Target) and not step.is_stale():
                    self._locators(target)
                if meta and not step.is_stale():
                    ui.label(_compiled_by(meta)).classes("text-xs")
                if not editable:
                    return
                on_api = self.card.platform_of(step) is Platform.API
                if step.type in _LOCATED and not on_api:
                    self._strategy_picker(step)
                if step.type is StepType.ACCESSIBILITY:
                    scan_options(step, self.refresh)
                api_step_form(step, self.card, self.refresh)
                hint = API_HINT if on_api else LOCATOR_HINT
                options_editor(step, self.set_options, self.refresh, hint)
                if step.compiled is not None:
                    ui.button(
                        t("Compile this step again"),
                        icon="refresh",
                        on_click=lambda step=step: self.forget(step),
                    ).props("flat dense no-caps").classes("self-start")

    def _locators(self, target: Target) -> None:
        with ui.column().classes("w-full gap-1"):
            ui.label(t("Locators, in the order they are tried")).classes("text-xs")
            with ui.column().classes("w-full gap-1 s-code"):
                for position, locator in enumerate((target.primary, *target.fallbacks)):
                    with ui.row().classes("items-center gap-2 no-wrap"):
                        ui.label(
                            t("primary") if position == 0 else t("fallback")
                        ).classes("text-xs w-16")
                        ui.label(locator.describe()).classes("s-mono break-all")

    def _strategy_picker(self, step: Step) -> None:
        options = {_AUTO: t("Automatic (best available)")}
        options |= {item.value: item.value.replace("_", " ") for item in Strategy}
        picker = ui.select(
            options,
            value=step.options.get("strategy", _AUTO),
            label=t("Locator strategy"),
            on_change=lambda event, step=step: self.set_strategy(step, event.value),
        ).props("dense outlined options-dense")
        picker.style("width: 260px")
        picker.tooltip(t("Force the primary locator to use one strategy"))

    def _description_box(self) -> None:
        """The free card's one input: what Claude should do and check."""
        with ui.card().classes("w-full p-4 gap-2"):
            with ui.row().classes("w-full items-center justify-between"):
                with ui.row().classes("items-center gap-2"):
                    ui.icon("notes", size="18px").classes("s-muted")
                    ui.label(t("Description")).classes("font-semibold")
                state_box = ui.row()

            def draw_state() -> None:
                state_box.clear()
                with state_box:
                    if self.card.description.strip():
                        state_pill("stale" if self.card.plan_stale() else "ready")

            def on_text(event: Any) -> None:
                self.card.description = event.value or ""
                draw_state()

            box = ui.textarea(
                value=self.card.description,
                placeholder=(
                    t(
                        "Search for Box. The top 5 record titles should contain box. "
                        "Then check the page header has a background image."
                    )
                ),
            ).props("outlined autogrow input-style='min-height: 110px'")
            box.classes("w-full").on_value_change(on_text)
            box.on("blur", self.refresh)

            def sync() -> None:
                box.set_enabled(not self.running)
                draw_state()

            self._sync_description = sync
            sync()
            ui.label(
                t(
                    "Write what to do and what to check, in order, as you would tell a "
                    "colleague. Say exactly which values and elements you mean. Claude "
                    "follows it once on the real page and saves the steps it took. To "
                    "repeat it for many values, write a name in double braces, such as "
                    "{{product}}: a data table for it appears below."
                )
            ).classes("text-xs s-muted")

    def _generated_rows(self) -> None:
        """Steps Claude worked out for a free card, with their latest results."""
        handle = self.handle
        results = handle.steps if handle else {}
        exploring = self.running and handle is not None and handle.exploring
        steps = [] if exploring else self.card.steps
        count = max(len(steps), max(results, default=-1) + 1)
        if not count and not exploring:
            with ui.card().classes("w-full p-8 items-center gap-2"):
                ui.icon("auto_awesome", size="32px").classes("s-muted")
                ui.label(t("No steps yet")).classes("font-medium")
                ui.label(
                    t("They appear here as Claude works through the description.")
                ).classes("text-sm s-muted")
            return
        with ui.column().classes("w-full gap-3"):
            if steps and self.card.plan_stale() and not self.running:
                ui.label(
                    t(
                        "These steps do not match the description any more, or "
                        "the last attempt did not finish. Press 'Compile & run' to "
                        "redo them."
                    )
                ).classes("text-sm text-warning")
            for index in range(count):
                step = steps[index] if index < len(steps) else None
                self._generated_row(index, step, results.get(index))
            if exploring and handle is not None:
                with ui.card().classes("s-step w-full p-3"):
                    with ui.row().classes("items-center gap-3 s-muted"):
                        ui.spinner(size="22px")
                        ui.label(t("Claude is reading the page…")).classes("text-sm")

    def _generated_row(
        self, index: int, step: Step | None, result: dict[str, Any] | None
    ) -> None:
        handle = self.handle
        kind = step.type.value if step else (result or {}).get("type", "action")
        text = step.text if step else (result or {}).get("text", "")
        active = self.running and handle is not None and handle.current == index
        accent = TYPE_HEX.get(kind, TYPE_HEX["action"])
        if result and result.get("status") in ("passed", "failed", "error"):
            accent = STATUS_HEX[result["status"]]
        with (
            ui.card().classes("s-step w-full p-3 gap-2").style(f"--s-accent: {accent}")
        ):
            with ui.row().classes("w-full items-center gap-3 no-wrap"):
                exploring = handle is not None and handle.exploring
                self._marker(index, result, active and not exploring)
                type_pill(kind)
                ui.label(text or t("(no text)")).classes("grow text-sm s-wrap")
                if step is not None and not self.card.plan_stale():
                    step_pills(step_state(step), step.is_soft())
                if result and result.get("duration_ms"):
                    ui.label(format_duration(result["duration_ms"])).classes(
                        "text-xs s-muted shrink-0"
                    )
            if step is not None and step.compiled is not None:
                with ui.row().classes("items-center gap-2 pl-10 s-muted no-wrap"):
                    ui.icon("subdirectory_arrow_right", size="16px")
                    ui.label(describe_step(step)).classes("text-sm s-wrap")
            scans = handle.scans.get(index, []) if handle else []
            if result or scans:
                with ui.column().classes("w-full pl-10 gap-3"):
                    step_outcome(result, scans, handle.run_id if handle else None)
            if step is not None:
                self._details(step, editable=False)

    def _regenerate(self) -> None:
        """Forget the generated steps' link to the description, so they are redone."""
        self.card.generated_from = None
        self.handle = None
        self.save(notify=False)
        ui.notify(t("Press 'Compile & run' to work the steps out again"), type="info")
        self.refresh()

    async def _convert(self) -> None:
        """Turn a free card into a step card, keeping the steps Claude found."""
        if not await confirm(
            t("Convert to a step card?"),
            t(
                "You can then edit the steps by hand. The description stays as a note, "
                "but Claude no longer regenerates the steps from it."
            ),
            action=t("Convert"),
        ):
            return
        self.card.kind = CardKind.STEPS
        self.card.generated_from = None
        self.save(notify=False)
        ui.navigate.reload()

    def _add_row(self) -> None:
        with ui.column().classes("w-full gap-2"):
            with ui.row().classes("w-full items-center gap-2"):
                ui.label(t("Add step")).classes("text-sm font-medium mr-1")
                for step_type in StepType:
                    colour = TYPE_HEX[step_type.value]
                    button = ui.button(
                        t(TYPE_LABELS[step_type.value]),
                        icon=TYPE_ICONS[step_type.value],
                        on_click=lambda kind=step_type: self.add_step(kind),
                    ).props("outline no-caps dense")
                    button.classes("px-3").style(f"color: {colour} !important")
            ui.label(
                t(
                    "Navigate, Accessibility and Request steps never use Claude. "
                    "Action and Assert steps in a browser use it once, when they are "
                    "first compiled. A Request step calls a server's API."
                )
            ).classes("text-xs s-muted")


@ui.page("/card/{card_id}")
def page_card_editor(card_id: str) -> None:
    """Editor for one card."""
    header("Cards")
    loaded = get_cards().get(card_id)
    if loaded.card is None:
        with page_body():
            ui.label(t("This card cannot be opened")).classes("text-xl font-bold")
            ui.label(loaded.error or "").classes("s-muted")
            ui.link(t("Back to all cards"), "/")
        return
    CardEditor(loaded.card).build()
