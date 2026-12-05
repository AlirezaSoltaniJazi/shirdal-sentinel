"""The guide: how to write, record, run and read cards."""

from nicegui import ui

from sentinel.ui.guide import guide_sections
from sentinel.ui.layout import header, page_body, page_title
from sentinel.i18n import t

# Moves to the section named in the address, such as /guide#accessibility. The
# page is drawn after it loads, so the browser's own jump comes too early.
_GO_TO_SECTION = """
const name = decodeURIComponent(location.hash.slice(1));
const section = name && document.getElementById(name);
if (section) section.scrollIntoView();
"""


@ui.page("/guide")
async def page_guide() -> None:
    """Every section of the guide, with a list of them at the side."""
    header("Guide")
    sections = guide_sections()
    with page_body("max-w-6xl"):
        page_title(t("Guide"))
        with ui.row().classes("w-full items-start gap-8 no-wrap"):
            with ui.column().classes("gap-1 shrink-0 s-guide-list"):
                ui.label(t("On this page")).classes("viz-head pb-1")
                for section in sections:
                    ui.link(section.title, f"#{section.anchor}").classes(
                        "text-sm no-underline s-muted"
                    )
            with ui.column().classes("grow min-w-0 gap-4"):
                for section in sections:
                    with ui.card().classes("w-full p-5 gap-2 s-guide"):
                        ui.link_target(section.anchor)
                        title = ui.label(section.title).classes("text-lg font-semibold")
                        title.props('role="heading" aria-level="2"')
                        ui.markdown(section.body).classes("w-full")
    await ui.context.client.connected()
    ui.run_javascript(_GO_TO_SECTION)
