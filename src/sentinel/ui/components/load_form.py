"""The load settings of an API card, as a form and as YAML."""

from collections.abc import Callable
from typing import Any

import yaml
from nicegui import ui
from pydantic import ValidationError

from sentinel.engine.load import (
    SHAPE_SECONDS,
    peak_users,
    request_lines,
    stages_of,
    total_seconds,
    users_at,
)
from sentinel.i18n import t
from sentinel.load_charts import Line, line_chart
from sentinel.load_profile import (
    LoadLimits,
    LoadProfile,
    LoadShape,
    LoadStage,
    limit_ms,
    percent,
    span_seconds,
    think_range,
)
from sentinel.models import Card
from sentinel.ui.components.load_words import (
    LIMITS,
    SHAPES,
    shape_name,
    span_text,
    users_text,
)
from sentinel.ui.layout import named

_WHOLE_RUN = ""
_FIRST_LIMITS = {"p95": "800ms", "errors": "1%"}  # of a card that had none
# The fields a shape does not read are not shown for it.
_NO_USERS = (LoadShape.SMOKE, LoadShape.CUSTOM)
_RAMPS_UP = (LoadShape.LOAD, LoadShape.STRESS, LoadShape.SOAK)
_RAMPS_DOWN = (*_RAMPS_UP, LoadShape.SPIKE)
_PREVIEW_POINTS = 60


def first_profile() -> LoadProfile:
    """The load settings a card starts with."""
    return LoadProfile(
        duration="1m", thresholds=LoadLimits.model_validate(_FIRST_LIMITS)
    )


def changed_profile(profile: LoadProfile, **changes: Any) -> LoadProfile:
    """A profile with some settings changed; None or nothing typed takes one
    back to what is usual.

    Raises:
        ValueError: When the settings are not valid together.
    """
    raw = profile.model_dump(mode="json", exclude_defaults=True)
    for name, value in changes.items():
        raw.pop(name, None)
        if value not in (None, "", {}, []):
            raw[name] = value
    shape = raw.get("shape", "load")
    if shape != "custom":
        raw.pop("stages", None)
    elif not raw.get("stages"):
        # Its own stages start as the run it was, so there is one to change.
        users = raw.get("users", 10)
        raw["stages"] = [
            {"duration": raw.get("ramp_up", "10s"), "users": users},
            {"duration": raw.get("duration", "1m"), "users": users},
        ]
    return LoadProfile.model_validate(raw)


def yaml_of(profile: LoadProfile) -> str:
    """Load settings as they stand in the card's file."""
    raw = profile.model_dump(mode="json", exclude_defaults=True)
    return yaml.safe_dump({"shape": profile.shape.value} | raw, sort_keys=False)


def profile_from(text: str) -> tuple[LoadProfile | None, str]:
    """Load settings from YAML someone typed, or what is wrong with it."""
    try:
        return LoadProfile.model_validate(yaml.safe_load(text) or {}), ""
    except yaml.YAMLError as error:
        return None, t("Not valid YAML: {error}", error=error)
    except ValidationError as error:
        first = error.errors()[0]
        place = ".".join(str(part) for part in first["loc"])
        return None, f"{place}: {first['msg']}" if place else first["msg"]


def _reads(read: Callable[[Any], Any], value: Any) -> bool:
    try:
        read(value)
    except ValueError:
        return False
    return True


class LoadForm:
    """The form of one card's load settings. What is typed goes into the card
    as soon as it makes sense; until then the field says what it needs."""

    def __init__(self, card: Callable[[], Card], changed: Callable[[], None]) -> None:
        self._card = card
        self._changed = changed
        self._scope = _WHOLE_RUN
        self._wrong: set[str] = set()  # fields that hold what makes no sense

    @property
    def ready(self) -> bool:
        """True when every field was understood."""
        return not self._wrong

    @property
    def profile(self) -> LoadProfile:
        """The card's load settings."""
        found = self._card().load
        assert found is not None  # the form is drawn for a card that has them
        return found

    def _put(self, **changes: Any) -> None:
        self._card().load = changed_profile(self.profile, **changes)
        self.preview.refresh()
        self._changed()

    # ── one field ────────────────────────────────────────────────────────

    def _typed(
        self,
        key: str,
        label: str,
        value: Any,
        wants: str,
        read: Callable[[Any], Any],
        put: Callable[[str], None],
        placeholder: str = "",
    ) -> Any:
        """A field for a time or a share, which says so when it is neither."""

        def fits(text: Any) -> bool:
            return not str(text or "").strip() or _reads(read, text)

        def took(event: Any) -> None:
            text = str(event.value or "").strip()
            if fits(text):
                self._wrong.discard(key)
                put(text)
            else:
                self._wrong.add(key)

        return ui.input(
            label,
            value="" if value is None else str(value),
            placeholder=placeholder,
            validation={wants: fits},
            on_change=took,
        ).props("outlined dense debounce=300 stack-label")

    def _span(
        self, name: str, label: str, value: Any, usual: str, tip: str = ""
    ) -> None:
        wants = t("Write a time, such as 30s, 5m or 1h")
        field = self._typed(
            name,
            label,
            value,
            wants,
            think_range if name == "think" else span_seconds,
            lambda text: self._put(**{name: text}),
            usual,
        )
        if tip:
            field.tooltip(tip)

    # ── the form ─────────────────────────────────────────────────────────

    def build(self) -> None:
        """Draw the form and the preview of the run."""
        self.fields()
        self.preview()
        self.limits()
        with ui.expansion(t("As YAML"), icon="code").classes("w-full").props("dense"):
            self._yaml()

    def _redraw(self) -> None:
        self._wrong.clear()
        self.fields.refresh()
        self.limits.refresh()
        self.preview.refresh()
        self._changed()

    def _shape(self, event: Any) -> None:
        self._put(shape=event.value)
        self._redraw()

    @ui.refreshable_method
    def fields(self) -> None:
        """The settings that make the shape of the run."""
        profile = self.profile
        shape = profile.shape
        given = profile.model_fields_set
        ui.label(t(SHAPES[shape.value][1])).classes("text-sm s-muted")
        with ui.grid().classes(
            "w-full gap-4 grid-cols-1 sm:grid-cols-2 md:grid-cols-3"
        ):
            ui.select(
                {key: t(name) for key, (name, _) in SHAPES.items()},
                value=shape.value,
                label=t("Shape"),
                on_change=self._shape,
            ).props("outlined dense options-dense")
            if shape not in _NO_USERS:
                ui.number(
                    t("Virtual users"),
                    value=profile.users,
                    min=1,
                    max=100_000,
                    precision=0,
                    on_change=self._users,
                ).props("outlined dense debounce=300 stack-label")
            if shape is not LoadShape.CUSTOM:
                self._span(
                    "duration",
                    t("How long"),
                    profile.duration,
                    span_text(SHAPE_SECONDS[shape]),
                )
            if shape in _RAMPS_UP:
                ramp = profile.ramp_up if "ramp_up" in given else None
                self._span("ramp_up", t("Time to start the users"), ramp, "10s")
            if shape in _RAMPS_DOWN:
                ramp = profile.ramp_down if "ramp_down" in given else None
                self._span("ramp_down", t("Time to end the users"), ramp, "0s")
            self._span(
                "think",
                t("Pause between turns"),
                profile.think if "think" in given else None,
                "0s",
                t(
                    "How long a user waits before going through the card again: 1s, "
                    "or 1s-3s for a random pause. Without one, each user asks as "
                    "fast as it is answered."
                ),
            )
            ui.number(
                t("End after this many failed requests"),
                value=profile.max_errors,
                min=1,
                precision=0,
                placeholder=t("Never"),
                on_change=lambda event: self._put(
                    max_errors=int(event.value) if (event.value or 0) >= 1 else None
                ),
            ).props("outlined dense debounce=300 stack-label clearable")
            if self._card().data:
                ui.select(
                    {"turn": t("In turn"), "random": t("At random")},
                    value=profile.rows,
                    label=t("Data rows"),
                    on_change=lambda event: self._put(rows=event.value),
                ).props("outlined dense options-dense")
        if shape is LoadShape.CUSTOM:
            self._stages()

    def _users(self, event: Any) -> None:
        if (event.value or 0) >= 1:
            self._wrong.discard("users")
            self._put(users=int(event.value))
        else:
            self._wrong.add("users")

    # ── the stages of the custom shape ───────────────────────────────────

    def _stages(self) -> None:
        def put(index: int, **changes: Any) -> None:
            stages = [stage.model_dump() for stage in self.profile.stages]
            stages[index] |= changes
            self._put(stages=stages)

        def add() -> None:
            stages = [stage.model_dump() for stage in self.profile.stages]
            self._put(stages=[*stages, LoadStage(**stages[-1]).model_dump()])
            self._redraw()

        def remove(index: int) -> None:
            stages = [stage.model_dump() for stage in self.profile.stages]
            del stages[index]
            self._put(stages=stages)
            self._redraw()

        only = len(self.profile.stages) == 1
        with ui.column().classes("w-full gap-2"):
            for index, stage in enumerate(self.profile.stages):
                with ui.row().classes("items-start gap-3 no-wrap"):
                    ui.label(str(index + 1)).classes("s-index mt-1")
                    time = self._typed(
                        f"stage {index}",
                        t("Takes"),
                        stage.duration,
                        t("Write a time, such as 30s, 5m or 1h"),
                        span_seconds,
                        lambda text, index=index: (
                            put(index, duration=text) if text else None
                        ),
                    )
                    named(time, t("How long stage {number} takes", number=index + 1))
                    users = ui.number(
                        t("Goes to this many users"),
                        value=stage.users,
                        min=0,
                        max=100_000,
                        precision=0,
                        on_change=lambda event, index=index: (
                            put(index, users=int(event.value))
                            if event.value is not None and event.value >= 0
                            else None
                        ),
                    ).props("outlined dense debounce=300 stack-label")
                    named(users, t("Users of stage {number}", number=index + 1))
                    drop = ui.button(
                        icon="delete_outline",
                        on_click=lambda index=index: remove(index),
                    ).props("flat round dense size=sm color=grey-6")
                    named(drop, t("Delete stage {number}", number=index + 1))
                    drop.set_enabled(not only)
            ui.button(t("Add stage"), icon="add", on_click=add).props(
                "flat dense no-caps"
            ).classes("self-start")

    # ── thresholds ───────────────────────────────────────────────────────

    def _limits_of(self, scope: str) -> LoadLimits:
        if scope == _WHOLE_RUN:
            return self.profile.thresholds
        return self.profile.requests.get(scope, LoadLimits())

    def _put_limit(self, scope: str, name: str, value: Any) -> None:
        limits = self._limits_of(scope).named()
        limits.pop(name, None)
        if value not in (None, ""):
            limits[name] = value
        if scope == _WHOLE_RUN:
            self._put(thresholds=limits)
            return
        requests = {
            line: own.named()
            for line, own in self.profile.requests.items()
            if line != scope
        }
        self._put(requests=requests | ({scope: limits} if limits else {}))

    @ui.refreshable_method
    def limits(self) -> None:
        """What the run must stay within, as a whole or for one request."""
        ui.label(t("Thresholds: the run fails when one of them breaks")).classes(
            "text-sm font-medium"
        )
        lines = [*request_lines(self._card()), *self.profile.requests]
        scopes = {_WHOLE_RUN: t("The whole run")}
        for line in dict.fromkeys(lines):
            count = len(self._limits_of(line).named())
            scopes[line] = f"{line} ({count})" if count else line
        if self._scope not in scopes:
            self._scope = _WHOLE_RUN
        scope = self._scope

        def choose(event: Any) -> None:
            self._scope = event.value
            self.limits.refresh()

        if len(scopes) > 1:
            ui.select(
                scopes, value=scope, label=t("Thresholds of"), on_change=choose
            ).props("outlined dense options-dense").classes("w-full md:w-1/2")
        limits = self._limits_of(scope)
        with ui.grid().classes("w-full gap-4 grid-cols-2 md:grid-cols-4"):
            for name, label in LIMITS.items():
                self._limit(scope, name, t(label), getattr(limits, name))

    def _limit(self, scope: str, name: str, label: str, value: Any) -> None:
        def put(text: Any) -> None:
            self._put_limit(scope, name, text)

        if name == "rps":
            ui.number(
                label, value=value, min=0, on_change=lambda event: put(event.value)
            ).props("outlined dense debounce=300 stack-label")
            return
        share = name == "errors"
        self._typed(
            f"limit {scope} {name}",
            label,
            value,
            (
                t("Write a share, such as 1%")
                if share
                else t("Write a time, such as 800ms or 1.5s")
            ),
            percent if share else limit_ms,
            put,
        )

    # ── the preview and the YAML ─────────────────────────────────────────

    @ui.refreshable_method
    def preview(self) -> None:
        """How the users go up and down over the run."""
        stages = stages_of(self.profile)
        whole = total_seconds(stages)
        peak = peak_users(stages)
        ui.label(
            t(
                "{shape}: up to {users}, about {time}",
                shape=shape_name(self.profile.shape.value),
                users=users_text(peak),
                time=span_text(whole),
            )
        ).classes("text-sm font-medium")
        if whole <= 0:
            return
        moments = [whole * part / _PREVIEW_POINTS for part in range(_PREVIEW_POINTS)]
        users = [users_at(stages, moment) for moment in moments]
        ui.html(
            line_chart(
                t("Virtual users over the run"),
                moments,
                [Line(t("Virtual users"), "var(--viz-1)", users)],
                until=whole,
            ),
            sanitize=False,
        ).classes("w-full")

    def _yaml(self) -> None:
        box = ui.textarea(value=yaml_of(self.profile)).props(
            "outlined dense autogrow input-class='s-mono'"
        )
        named(box.classes("w-full"), t("Load settings as YAML"))

        def apply() -> None:
            profile, problem = profile_from(box.value or "")
            if profile is None:
                ui.notify(problem, type="negative", timeout=8000)
                return
            self._card().load = profile
            self._redraw()
            ui.notify(t("Applied"), type="positive", timeout=1200)

        with ui.row().classes("gap-2 pt-2"):
            ui.button(t("Apply"), on_click=apply).props("outline dense")
            ui.button(
                t("Show the settings above"),
                on_click=lambda: box.set_value(yaml_of(self.profile)),
            ).props("flat dense")
