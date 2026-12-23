"""The load test of an API card on its page: settings, the run that is going
on, and the latest reports."""

from collections.abc import Callable
from typing import Any
from urllib.parse import quote

from nicegui import ui

from sentinel.engine.load import load_problems
from sentinel.i18n import t
from sentinel.load_charts import Line, condensed, line_chart
from sentinel.load_testing import is_production, ms_text, saved_reports
from sentinel.models import Card
from sentinel.secrets import read_source
from sentinel.ui.components.charts import stat_tile
from sentinel.ui.components.confirm import confirm
from sentinel.ui.components.load_form import LoadForm, first_profile
from sentinel.load_words import shape_name, span_text, users_text
from sentinel.ui.components.pills import status_pill
from sentinel.ui.formatting import local_time
from sentinel.ui.layout import name_link
from sentinel.ui.load_control import (
    LoadHandle,
    Loads,
    follow,
    start_load,
    stop,
)
from sentinel.ui.services import get_settings
from sentinel.variables import open_store

_REPORTS_SHOWN = 5


class LoadSection:
    """The part of a card's page that is about load runs."""

    def __init__(self, card: Callable[[], Card], save: Callable[[], bool]) -> None:
        self._card = card
        self._save = save
        self._form = LoadForm(card, lambda: None)
        self._open = False
        self._timer: ui.timer | None = None
        # The run this page follows. Another card's may have started since.
        self._handle = Loads.of(card().id)

    @property
    def _going(self) -> bool:
        return self._handle is not None and not self._handle.finished

    def understood(self) -> bool:
        """Whether every setting makes sense; says so when one does not."""
        if self._card().load is None or self._form.ready:
            return True
        ui.notify(
            t("A load setting is not understood: it says why."),
            type="warning",
            timeout=8000,
        )
        return False

    def build(self) -> None:
        """Draw it, for a card that calls an API."""
        with ui.card().classes("w-full p-4 gap-3"):
            self.head()
            self.settings()
            self.live()
            self.reports()
        self._timer = ui.timer(1.0, self._tick, active=self._going)

    # ── drawing ──────────────────────────────────────────────────────────

    @ui.refreshable_method
    def head(self) -> None:
        """What it is, and the button that starts a run."""
        with ui.row().classes("w-full items-center gap-2"):
            ui.icon("speed", size="18px").classes("s-muted")
            ui.label(t("Load test")).classes("font-semibold")
            ui.label(t("Many virtual users run the card at once")).classes(
                "text-xs s-muted"
            )
            ui.space()
            if self._card().load is None:
                ui.button(t("Set up"), icon="add", on_click=self._set_up).props(
                    "flat dense no-caps"
                )
                return
            run = ui.button(t("Run load"), icon="speed", on_click=self._run)
            run.props("outline").set_enabled(not self._going)

    @ui.refreshable_method
    def settings(self) -> None:
        """The load settings, folded away until they are wanted."""
        if self._card().load is None:
            return
        with (
            ui.expansion(t("Load settings"), icon="tune", value=self._open)
            .classes("w-full")
            .props("dense")
        ):
            with ui.column().classes("w-full gap-4 pt-2"):
                self._form.build()
                ui.button(
                    t("Remove the load test"),
                    icon="delete_outline",
                    on_click=self._remove,
                ).props("flat dense no-caps").classes("s-muted self-start")

    @ui.refreshable_method
    def live(self) -> None:
        """The run that is going on, second by second."""
        handle = self._handle
        if handle is None:
            return
        if handle.problem:
            with ui.row().classes("items-center gap-2 text-negative no-wrap"):
                ui.icon("report", size="18px")
                ui.label(handle.problem).classes("text-sm s-wrap")
            return
        if handle.finished:
            return
        _live(handle)

    @ui.refreshable_method
    def reports(self) -> None:
        """The card's latest load runs, each a link to its report."""
        found = saved_reports(get_settings(), self._card().id, _REPORTS_SHOWN)
        if not found:
            return
        ui.label(t("Latest load runs")).classes("text-sm font-medium")
        with ui.column().classes("w-full gap-0"):
            for report in found:
                _report_row(report)
        name_link(
            t("All of them, and how they went over time"),
            f"/performance?card={quote(self._card().id)}",
            "text-sm",
        )

    # ── doing ────────────────────────────────────────────────────────────

    def _set_up(self) -> None:
        self._card().load = first_profile()
        self._open = True
        self.head.refresh()
        self.settings.refresh()

    async def _remove(self) -> None:
        if await confirm(
            t("Remove the load test?"),
            t("Its settings leave the card. Reports of past load runs stay."),
            action=t("Remove"),
        ):
            self._card().load = None
            self.head.refresh()
            self.settings.refresh()

    async def _run(self) -> None:
        card = self._card()
        other = Loads.going_on()
        if other is not None:
            ui.notify(
                t(
                    "A load run of {name} is going on. One runs at a time, so that "
                    "two do not slow each other down.",
                    name=other.card_name,
                ),
                type="warning",
            )
            return
        problems = load_problems(card)
        if problems:
            ui.notify(" ".join(problems), type="warning", timeout=8000)
            return
        if not self._save():
            return
        settings = get_settings()
        store = open_store(settings)
        source = read_source(settings.root, store, offered=settings.environments)
        meant = is_production(source.environment)
        if meant and not await confirm(
            t("Run a load test on {name}?", name=source.environment),
            t("It slows the service for the people who are using it."),
            action=t("Run load"),
        ):
            return
        started = await start_load(settings, card, allow_production=meant)
        if started is None:
            return  # another page was quicker
        self._handle = started
        if self._timer is not None:
            self._timer.activate()
        self.head.refresh()
        self.live.refresh()

    def _tick(self) -> None:
        handle = self._handle
        if handle is None:
            return
        follow(handle)
        if not handle.finished:
            self.live.refresh()
            return
        if self._timer is not None:
            self._timer.deactivate()
        self.head.refresh()
        self.live.refresh()
        self.reports.refresh()


def _live(handle: LoadHandle) -> None:
    """The figures of a run in progress, its chart and its Stop button."""
    now = handle.ticks[-1] if handle.ticks else None
    with ui.row().classes("w-full items-center gap-3 no-wrap"):
        ui.spinner(size="18px")
        if handle.stopping:
            text = t("Stopping: waiting for the last answers…")
        elif now is None:
            text = t("Starting the users…")
        else:
            text = t(
                "{done} of {total}",
                done=span_text(now["second"]),
                total=span_text(now["of"]),
            )
        ui.label(text).classes("text-sm font-medium grow")

        def end() -> None:
            stop(handle)
            button.set_enabled(False)

        button = ui.button(t("Stop"), icon="stop", on_click=end)
        button.props("flat dense color=negative")
        button.tooltip(t("End the run now. Its report shows what was done until then."))
        button.set_enabled(not handle.stopping)
    if now is None:
        return
    with ui.row().classes("w-full gap-3"):
        stat_tile(t("Virtual users"), f"{now['users']:,}")
        stat_tile(t("Requests a second"), f"{now['rps']:g}")
        stat_tile(t("95% faster than"), ms_text(now["p95"]) if now["rps"] else "–")
        stat_tile(
            t("Failed requests"),
            f"{now['failed']:,}",
            t("of {count}", count=f"{now['requests']:,}"),
        )
    # A tick has the time over the last seconds; the points of a long run are
    # thinned out as those of its report are.
    # Nothing answered for some seconds is a gap: a server that stalls is not
    # one that answers at once.
    rows = [
        {**tick, "requests": tick["rps"], "p50": 0, "p99": 0} for tick in handle.ticks
    ]
    points, _ = condensed(rows)
    seconds = [point["second"] for point in points]
    p95 = [point["p95"] for point in points]
    ui.label(t("Response time: 95% of the requests are faster")).classes(
        "text-xs s-muted"
    )
    chart(
        t("Response time over the run"),
        seconds,
        [Line(t("95% faster than"), "var(--viz-2)", p95)],
        " ms",
        until=now["of"],
    )


def chart(
    title: str, seconds: list[float], lines: list[Line], unit: str = "", **more: Any
) -> None:
    """A line chart of the page."""
    ui.html(line_chart(title, seconds, lines, unit, **more), sanitize=False).classes(
        "w-full"
    )


def _report_row(report: dict[str, Any]) -> None:
    with ui.row().classes("w-full items-center gap-3 py-2 viz-row"):
        status_pill("passed" if report["passed"] else "failed")
        name_link(
            local_time(report["started_at"]), f"/load/{report['run_id']}", "text-sm"
        )
        parts = [
            shape_name(report["shape"]),
            users_text(report["peak_users"]),
            span_text(report["duration_s"]),
            report.get("environment") or "",
        ]
        ui.label(" · ".join(part for part in parts if part)).classes("text-xs s-muted")
        ui.space()
        ui.label(
            t(
                "95% under {time}, {share}% failed",
                time=ms_text(report["latency"]["p95"]),
                share=f"{report['error_rate']:g}",
            )
        ).classes("text-xs s-muted")
