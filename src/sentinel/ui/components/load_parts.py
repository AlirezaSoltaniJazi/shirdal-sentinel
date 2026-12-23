"""What the pages about load runs are made of: boxes, tables and comparisons."""

from typing import Any

from nicegui import ui

from sentinel.i18n import t
from sentinel.load_charts import Line
from sentinel.load_words import change_name, change_verdict, measured, unlike_note
from sentinel.ui.components.load_section import chart
from sentinel.ui.formatting import local_time

_TONES = {"worse": "text-negative", "better": "text-positive", "same": "s-muted"}


def box(title: str, note: str = "") -> Any:
    """A card of the page with its name on top."""
    card = ui.card().classes("w-full p-4 gap-2")
    with card:
        with ui.column().classes("gap-0"):
            ui.label(title).classes("font-semibold")
            if note:
                ui.label(note).classes("text-xs s-muted")
    return card


def table(columns: list[str], rows: list[list[str]]) -> Any:
    """Figures in rows: the first column is words, the others numbers."""
    return (
        ui.table(
            columns=[
                {
                    "name": str(index),
                    "label": label,
                    "field": str(index),
                    "align": "left" if index == 0 else "right",
                }
                for index, label in enumerate(columns)
            ],
            rows=[
                {"id": number} | {str(index): cell for index, cell in enumerate(row)}
                for number, row in enumerate(rows)
            ],
            row_key="id",
        )
        .props("flat dense wrap-cells")
        .classes("w-full viz-num")
    )


def legend(lines: list[Line]) -> None:
    """The names of the lines of a chart, each with its colour."""
    with ui.row().classes("items-center gap-4"):
        for line in lines:
            with ui.row().classes("items-center gap-2"):
                ui.element("span").classes("viz-key").style(
                    f"background: {line.colour}"
                )
                ui.label(line.name).classes("text-xs s-muted")


def chart_box(
    title: str,
    seconds: list[float],
    lines: list[Line],
    unit: str = "",
    note: str = "",
    **more: Any,
) -> None:
    """A chart in a box of its own, with a legend when it has several lines."""
    with box(title, note):
        if len(lines) > 1:
            legend(lines)
        chart(title, seconds, lines, unit, **more)


def comparison_box(comparison: dict[str, Any]) -> None:
    """The figures of a run beside those of the run it was compared with."""
    when = local_time(comparison["started_at"])
    note = t(
        "Up to {percent}% worse counts as the same.",
        percent=f"{comparison['tolerance']:g}",
    )
    with box(t("Compared with the run of {when}", when=when), note):
        unlike = unlike_note(comparison)
        if unlike:
            with ui.row().classes("items-start gap-2 no-wrap text-warning"):
                ui.icon("warning", size="18px")
                ui.label(unlike).classes("text-sm s-wrap")
        changes = comparison["changes"]
        drawn = table(
            [t("Figure"), t("Before"), t("Now"), t("Change")],
            [
                [
                    change_name(item),
                    measured(item["before"], item["unit"]),
                    measured(item["after"], item["unit"]),
                    change_verdict(item),
                ]
                for item in changes
            ],
        )
        for row, item in zip(drawn.rows, changes, strict=True):
            row["tone"] = _TONES[item["verdict"]]
        drawn.add_slot(
            "body-cell-3",
            '<q-td :props="props"><span :class="props.row.tone">'
            "{{ props.value }}</span></q-td>",
        )
