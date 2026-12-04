"""A recording as the Inspector shows it while it grows, and how it is saved."""

from collections.abc import Callable

from sentinel.app_recording import Flow

HOW = (
    "Every tap, typed text, swipe and key from this page is written down as a "
    "step. Pick an element and press Add to the recording for a check."
)


def step_count(flow: Flow) -> str:
    """How long the recording is, in words."""
    count = len(flow.steps)
    return "No steps yet" if not count else f"{count} step{'s' if count != 1 else ''}"


def flow_panel(
    flow: Flow,
    remove: Callable[[int], None],
    save: Callable[[], None],
    discard: Callable[[], None],
) -> None:
    """The steps recorded so far, each with a way to take it out again."""
    from nicegui import ui

    with ui.card().classes("w-full p-4 gap-2"):
        with ui.row().classes("w-full items-center gap-2 no-wrap"):
            ui.icon("fiber_manual_record", size="16px").classes("text-negative")
            ui.label("Recording").classes("font-semibold")
            ui.label(step_count(flow)).classes("text-sm s-muted grow")
            ui.button("Throw away", on_click=discard).props("flat dense no-caps")
            done = ui.button("Stop and save", icon="save", on_click=save)
            done.props("unelevated dense no-caps").classes("px-3")
            done.set_enabled(bool(flow.steps))
        ui.label(HOW).classes("text-xs s-muted")
        for index, step in enumerate(flow.steps):
            with ui.row().classes("w-full items-center gap-2 no-wrap viz-row py-1"):
                ui.label(f"{index + 1}.").classes("text-xs s-muted shrink-0").style(
                    "width: 22px"
                )
                ui.label(step.text).classes("text-sm grow s-wrap")
                ui.button(
                    icon="close", on_click=lambda index=index: remove(index)
                ).props(
                    'flat dense round size=sm aria-label="Take this step out"'
                ).classes(
                    "s-muted"
                ).tooltip(
                    "Take this step out"
                )
        for note in flow.notes:
            ui.label(note).classes("text-xs text-warning s-wrap")


def ask_name(save: Callable[[str], str]) -> None:
    """Ask what the new card is called. ``save`` gets the name, and says what
    is wrong with it or nothing."""
    from nicegui import ui

    with (
        ui.dialog() as dialog,
        ui.card().classes("p-5 gap-3").style("width: 420px; max-width: 95vw"),
    ):
        ui.label("Save the recording").classes("text-lg font-semibold")
        name = ui.input("Name of the new card").props("outlined dense autofocus")
        name.classes("w-full")

        def done() -> None:
            problem = save(name.value or "")
            if problem:
                ui.notify(problem, type="warning")
                return
            dialog.close()

        name.on("keydown.enter", done)
        with ui.row().classes("w-full justify-end gap-2"):
            ui.button("Cancel", on_click=dialog.close).props("flat no-caps")
            ui.button("Save", on_click=done).props("unelevated no-caps")
    dialog.open()
