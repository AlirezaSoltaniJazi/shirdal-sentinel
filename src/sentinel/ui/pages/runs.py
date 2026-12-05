"""Run history and the detail of one run."""

import json
from collections.abc import Callable
from typing import Any

from nicegui import app, ui

from sentinel.config import BROWSERS
from sentinel.device_logs import RUN_LOG
from sentinel.i18n import t, t_n
from sentinel.network import RUN_FILE
from sentinel.runs import RunPass, RunRecord, pass_to_show, run_passes
from sentinel.ui.colour_vision import IDLE
from sentinel.ui.components.board_filters import chip_row, chips_to_show
from sentinel.ui.list_filters import (
    RUN_MARKS,
    RUN_PERIODS,
    RUN_SORTS,
    RUN_STATUSES,
    RunsView,
    filter_runs,
    run_counts,
    runs_view_from,
)
from sentinel.ui.services import get_runs, get_settings
from sentinel.ui.components.pills import (
    STATUS_HEX,
    STATUS_ICONS,
    STATUS_LABELS,
    status_pill,
    type_pill,
)
from sentinel.ui.components.step_result import format_cost, format_duration, step_result
from sentinel.ui.formatting import local_time, time_ago
from sentinel.ui.layout import header, name_link, named, page_body, page_title

_RUNS_SHOWN = 300  # the latest runs the list is filtered from


def _cost(record: RunRecord) -> str:
    return format_cost(
        {
            "input_tokens": record.input_tokens,
            "output_tokens": record.output_tokens,
            "cost_usd": record.cost_usd,
        }
    )


def _run_row(record: RunRecord) -> None:
    def open_run(run_id: str = record.id) -> None:
        ui.navigate.to(f"/runs/{run_id}")

    with ui.card().classes("s-tile w-full px-4 py-3").on("click", open_run):
        with ui.row().classes("w-full items-center gap-4 no-wrap"):
            with ui.element("div").style("width: 130px"):
                status_pill(record.status)
            with ui.column().classes("gap-0 grow min-w-0"):
                name_link(
                    record.card_name, f"/runs/{record.id}", "font-medium truncate"
                )
                ui.label(
                    f"{local_time(record.started_at)} · {time_ago(record.started_at)}"
                ).classes("text-xs s-muted")
            if record.healed:
                ui.label(t("Repaired")).classes("text-xs text-warning")
            ui.label(_cost(record) or t("No AI")).classes("text-xs s-muted")
            ui.label(format_duration(record.duration_ms)).classes(
                "text-sm s-muted text-right"
            ).style("width: 64px")


def _said(labels: dict[str, str]) -> dict[str, str]:
    """The names of a row of chips in the language of the page."""
    return {key: t(label) for key, label in labels.items()}


def _runs_filters(
    view: RunsView, records: list[RunRecord], changed: Callable[[], None]
) -> None:
    """Search, period, order and chips above the list of runs."""

    def put(name: str, value: Any) -> None:
        setattr(view, name, value)
        changed()

    statuses, marks = run_counts(records)
    with ui.column().classes("w-full gap-2"):
        with ui.row().classes("w-full items-center gap-3"):
            search = ui.input(placeholder=t("Search by card"), value=view.text)
            search.props("outlined dense clearable debounce=250").style("width: 280px")
            named(search, t("Search runs by card"))
            search.on_value_change(lambda event: put("text", event.value or ""))
            with search.add_slot("prepend"):
                ui.icon("search", size="18px")
            ui.select(
                {key: t(label) for key, label in RUN_PERIODS.items()},
                value=view.days,
                label=t("When"),
                on_change=lambda event: put("days", event.value),
            ).props("outlined dense options-dense").style("width: 170px")
            ui.select(
                {key: t(label) for key, label in RUN_SORTS.items()},
                value=view.sort,
                label=t("Sort by"),
                on_change=lambda event: put("sort", event.value),
            ).props("outlined dense options-dense").style("width: 230px")
        chip_row(
            t("Result"),
            chips_to_show(_said(RUN_STATUSES), statuses, view.statuses),
            view.statuses,
            changed,
        )
        chip_row(
            t("Show"),
            chips_to_show(_said(RUN_MARKS), marks, view.marks),
            view.marks,
            changed,
        )


@ui.page("/runs")
def page_runs() -> None:
    """The latest runs of every card, searched, filtered and ordered."""
    header("Runs")
    records = get_runs().recent(limit=_RUNS_SHOWN)
    view = runs_view_from(app.storage.user.get("runs_view"))

    def changed() -> None:
        app.storage.user["runs_view"] = view.to_dict()
        listed.refresh()

    @ui.refreshable
    def listed() -> None:
        shown = filter_runs(records, view)
        spent = f"{sum(record.cost_usd for record in shown):.4f}"
        ui.label(
            t(
                "{shown} of {total} runs · ${spent} spent on compiling in total",
                shown=len(shown),
                total=len(records),
                spent=spent,
            )
            if view.filtering
            else t_n(
                len(shown),
                "{count} run · ${spent} spent on compiling in total",
                "{count} runs · ${spent} spent on compiling in total",
                spent=spent,
            )
        ).classes("text-sm s-muted")
        if not shown:
            with ui.card().classes("w-full p-8 items-center gap-2"):
                ui.icon("filter_alt_off", size="32px").classes("s-muted")
                ui.label(t("No run matches these filters")).classes("font-medium")
            return
        with ui.column().classes("w-full gap-2"):
            for record in shown:
                _run_row(record)

    with page_body():
        page_title(t("Runs"))
        if not records:
            with ui.card().classes("w-full p-10 items-center gap-2"):
                ui.icon("history", size="40px").classes("s-muted")
                ui.label(t("Nothing has run yet")).classes("text-lg font-semibold")
                ui.label(t("Open a card and press Run.")).classes("text-sm s-muted")
            return
        _runs_filters(view, records, changed)
        listed()


def _step_card(step: dict[str, Any], run_id: str) -> None:
    """One step of a run, or a check the run made by itself, with what it did."""
    accent = STATUS_HEX.get(step["status"], IDLE)
    with ui.card().classes("s-step w-full p-3 gap-2").style(f"--s-accent: {accent}"):
        with ui.row().classes("w-full items-center gap-3 no-wrap"):
            if step.get("auto"):  # a scan the run made by itself
                ui.icon("add", size="18px").classes("s-index").tooltip(
                    t("Added by the run: the card checks its pages as it runs")
                )
            else:
                ui.label(str(step["index"] + 1)).classes("s-index")
            type_pill(step["type"])
            ui.label(step["text"] or t("(no text)")).classes("grow text-sm s-wrap")
            if step.get("healed"):
                ui.label(t("Repaired")).classes("text-xs text-warning")
            if step.get("soft"):
                ui.label(t("Soft check")).classes("text-xs s-muted").tooltip(
                    t("It failed, and the run went on with the next step.")
                )
            status_pill(step["status"])
            ui.label(format_duration(step.get("duration_ms", 0))).classes(
                "text-xs s-muted text-right"
            ).style("width: 56px")
        with ui.column().classes("w-full pl-10"):
            step_result(step, run_id)


def log_language(file_name: str) -> str:
    """The language a browser's log is of, from its file's name: `` · de-DE``
    for ``browser-de-DE.har``, nothing for ``browser.har``."""
    stem = file_name.rpartition(".")[0]
    code = stem.partition("-")[2]
    return f" · {code}" if code else ""


def console_count(lines: list[str]) -> str:
    """How much a console said, and how much of it went wrong."""
    wrong = sum(1 for line in lines if line[11:20].strip() in ("error", "exception"))
    if not wrong:
        return t_n(len(lines), "{count} line", "{count} lines")
    return t_n(
        len(lines),
        "{count} line, {wrong} of them errors",
        "{count} lines, {wrong} of them errors",
        wrong=wrong,
    )


def _recording(record: RunRecord, language: str = "") -> None:
    """The video of a browser session: the run's, or the one of a language."""
    file = record.video_of(language)
    if not file:
        return
    with ui.card().classes("w-full p-4 gap-2"):
        with ui.row().classes("items-center gap-2"):
            ui.icon("videocam", size="18px").classes("s-muted")
            ui.label(
                t("Session recording · {language}", language=language)
                if language
                else t("Session recording")
            ).classes("font-semibold")
        ui.video(f"/artifacts/{record.id}/{file}").classes("w-full rounded").style(
            "max-width: 860px; border: 1px solid var(--s-border)"
        )


def _device_recording(record: RunRecord) -> None:
    """The video of the device's screen: in parts when the run was a long one."""
    files = record.device_videos()
    for number, file in enumerate(files, start=1):
        with ui.card().classes("w-full p-4 gap-2"):
            with ui.row().classes("items-center gap-2"):
                ui.icon("videocam", size="18px").classes("s-muted")
                ui.label(
                    t(
                        "Recording of the device · part {number} of {total}",
                        number=number,
                        total=len(files),
                    )
                    if len(files) > 1
                    else t("Recording of the device")
                ).classes("font-semibold")
            ui.video(f"/artifacts/{record.id}/{file}").classes("rounded").style(
                "max-height: 70vh; max-width: 100%; border: 1px solid var(--s-border)"
            )


def _pass_heading(item: RunPass, total: int) -> None:
    """Which run of the card the steps below belong to."""
    with ui.row().classes("items-center gap-3 pt-2"):
        ui.label(t("Run {number} of {total}", number=item.number, total=total)).classes(
            "font-semibold"
        )
        if item.language:
            with ui.row().classes("items-center gap-1 s-muted"):
                ui.icon("translate", size="16px")
                ui.label(item.language).classes("text-sm")
        if item.row is not None:
            ui.label(
                t("Row {number}: {label}", number=item.row + 1, label=item.row_label)
            ).classes("text-sm s-muted s-wrap")
        if item.status == "skipped":
            ui.label(t("Skipped: already done")).classes("text-xs s-muted")


def _pass_chip(item: RunPass, chosen: bool, choose: Callable[[], None]) -> None:
    """The chip of one run: its number, what it ran for, and how it ended."""
    colour = STATUS_HEX.get(item.status, IDLE)
    label = (
        t("Run {number} · {label}", number=item.number, label=item.label)
        if item.label
        else t("Run {number}", number=item.number)
    )
    chip = ui.button(label, icon=STATUS_ICONS.get(item.status), on_click=choose)
    chip.props(
        "no-caps dense rounded unelevated"
        if chosen
        else "no-caps dense rounded outline"
    )
    chip.classes("s-run-chip px-3").style(
        f"background: {colour} !important; color: var(--s-surface) !important"
        if chosen
        else f"color: {colour} !important"
    )
    chip.props(f'aria-pressed="{str(chosen).lower()}"')
    chip.tooltip(
        t(
            "{status}. Show only this run.",
            status=t(STATUS_LABELS.get(item.status, item.status)),
        )
    )


def _steps(record: RunRecord) -> None:
    """The steps of a run. A card that ran several times gets a chip per run.

    One run is shown at a time, so the last one is a click away and not at the
    end of a long page. The run opened first is the first that did not pass.
    """
    passes = run_passes(record.steps)
    if len(passes) <= 1:
        _recording(record, passes[0].language if passes else "")
        with ui.column().classes("w-full gap-3"):
            for step in record.steps:
                _step_card(step, record.id)
        return
    state: dict[str, int | None] = {"chosen": pass_to_show(passes)}

    def choose(index: int | None) -> None:
        state["chosen"] = index
        view.refresh()

    @ui.refreshable
    def view() -> None:
        chosen = state["chosen"]
        with ui.row().classes("w-full items-center gap-2 s-run-chips"):
            everything = ui.button(t("All runs"), on_click=lambda: choose(None))
            everything.props(
                "no-caps dense rounded " + ("unelevated" if chosen is None else "flat")
            )
            everything.classes("px-3")
            for index, item in enumerate(passes):
                _pass_chip(item, index == chosen, lambda index=index: choose(index))
        shown = passes if chosen is None else [passes[chosen]]
        with ui.column().classes("w-full gap-3"):
            filmed: set[str] = set()
            for item in shown:
                _pass_heading(item, len(passes))
                # One browser session, and so one video, per language: the
                # data rows of a language share it.
                if item.language not in filmed:
                    filmed.add(item.language)
                    _recording(record, item.language)
                for step in item.steps:
                    _step_card(step, record.id)

    view()


def _device_log(run_id: str, device: str) -> None:
    """A link to what the device wrote about the app while the card ran."""
    written = get_settings().runs_dir / run_id / RUN_LOG
    if not written.is_file():
        return
    lines = sum(1 for _ in written.open(encoding="utf-8", errors="replace"))
    with ui.row().classes("items-center gap-2 s-muted"):
        ui.icon("subject", size="16px")
        ui.link(
            t_n(
                lines,
                "Device log of the app ({count} line)",
                "Device log of the app ({count} lines)",
            ),
            f"/artifacts/{run_id}/{RUN_LOG}",
            new_tab=True,
        ).classes("text-sm")
        if device:
            ui.label(t("on {device}", device=device)).classes("text-sm")


def _network_log(run_id: str) -> None:
    """A link to what the device asked of the internet while the card ran."""
    written = get_settings().runs_dir / run_id / RUN_FILE
    if not written.is_file():
        return
    try:
        entries = json.loads(written.read_text(encoding="utf-8"))["log"]["entries"]
    except OSError, ValueError, KeyError:
        return
    with ui.row().classes("items-center gap-2 s-muted"):
        ui.icon("sensors", size="16px")
        ui.link(
            t_n(
                len(entries),
                "Network log ({count} exchange)",
                "Network log ({count} exchanges)",
            ),
            f"/artifacts/{run_id}/{RUN_FILE}",
            new_tab=True,
        ).classes("text-sm").tooltip(t("A HAR file: browsers and API tools open it"))


def _browser_logs(run_id: str) -> None:
    """Links to what the browser asked and said while the card ran: one of
    each for a card that ran in one language, one per language otherwise."""
    folder = get_settings().runs_dir / run_id
    for path in sorted(folder.glob("browser*.har")):
        try:
            entries = json.loads(path.read_text(encoding="utf-8"))["log"]["entries"]
        except OSError, ValueError, KeyError:
            continue
        with ui.row().classes("items-center gap-2 s-muted"):
            ui.icon("sensors", size="16px")
            ui.link(
                t_n(
                    len(entries),
                    "Network log of the browser{language} ({count} request)",
                    "Network log of the browser{language} ({count} requests)",
                    language=log_language(path.name),
                ),
                f"/artifacts/{run_id}/{path.name}",
                new_tab=True,
            ).classes("text-sm").tooltip(
                t("A HAR file: browsers and API tools open it")
            )
    for path in sorted(folder.glob("console*.log")):
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        with ui.row().classes("items-center gap-2 s-muted"):
            ui.icon("terminal", size="16px")
            ui.link(
                t(
                    "Console of the browser{language} ({said})",
                    language=log_language(path.name),
                    said=console_count(lines),
                ),
                f"/artifacts/{run_id}/{path.name}",
                new_tab=True,
            ).classes("text-sm")


@ui.page("/runs/{run_id}")
def page_run_detail(run_id: str) -> None:
    """Every step of one run."""
    header("Runs")
    record = get_runs().get(run_id)
    with page_body():
        with ui.link(target="/runs").classes(
            "no-underline s-muted flex items-center gap-1"
        ):
            ui.icon("arrow_back", size="16px")
            ui.label(t("All runs")).classes("text-sm")
        if record is None:
            ui.label(t("This run does not exist")).classes("text-xl font-bold")
            return
        with ui.row().classes("w-full items-center gap-3"):
            page_title(record.card_name)
            status_pill(record.status)
            ui.space()
            ui.link(t("Open card"), f"/card/{record.card_id}").classes("text-sm")
        when, took = local_time(record.started_at), format_duration(record.duration_ms)
        spent = _cost(record) or t("no Claude tokens used")
        ui.label(f"{when} · {took} · {spent}").classes("text-sm s-muted -mt-3")
        if record.browser:
            info = BROWSERS.get(record.browser)
            window = (
                t("hidden (headless)")
                if record.headless
                else t("visible window (headed)")
            )
            with ui.row().classes("items-center gap-2 s-muted -mt-3"):
                ui.icon("public", size="16px")
                parts = [info.label if info else record.browser, record.device, window]
                if record.environment:
                    parts.append(t("environment {name}", name=record.environment))
                ui.label(", ".join(part for part in parts if part)).classes("text-sm")
        if record.error:
            with ui.card().classes("w-full p-4"):
                tone = "s-muted" if record.status == "stopped" else "text-negative"
                ui.label(record.error).classes(tone)
        _device_log(run_id, record.device)
        _network_log(run_id)
        _browser_logs(run_id)
        _device_recording(record)
        _steps(record)
