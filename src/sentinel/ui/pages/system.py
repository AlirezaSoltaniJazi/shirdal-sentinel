"""System: which version of Sentinel this is, what it runs on, and what is missing."""

from collections.abc import Callable

from nicegui import run, ui

from sentinel import system_info
from sentinel.i18n import t
from sentinel.system_info import Part
from sentinel.ui.components.health_check import health_check
from sentinel.ui.layout import header, page_body, page_title


def _table(title: str, note: str, parts: list[Part]) -> None:
    """A card of parts. A name, a version or a note that is a text, such as
    "not found", is said in the language of the page."""
    with ui.card().classes("w-full p-4 gap-1"):
        ui.label(title).classes("font-semibold")
        ui.label(note).classes("text-sm s-muted pb-1")
        for part in parts:
            with ui.row().classes("w-full items-center gap-3 no-wrap py-2 viz-row"):
                ui.label(t(part.name)).classes("text-sm").style("width: 220px")
                ui.label(t(part.version)).classes("s-mono").style("width: 150px")
                ui.label(t(part.note)).classes("text-sm s-muted grow s-wrap")


def _about(own_update: Callable[[], None]) -> None:
    """Sentinel's own version and what changed in its latest releases."""
    with ui.card().classes("w-full p-4 gap-1"):
        with ui.row().classes("items-baseline gap-3"):
            ui.label("Sentinel").classes("font-semibold")
            ui.label(system_info.sentinel_version()).classes("text-xl font-bold s-mono")
        own_update()
        ui.label(
            t(
                "The version goes up with every release: the first number when "
                "old cards stop working, the second when something is added, the "
                "third when something is fixed. Each release is tagged, such as "
                "v1.2.0, and has its notes on GitHub."
            )
        ).classes("text-sm s-muted")
        changelog = system_info.changelog_path()
        notes = (
            system_info.releases(changelog.read_text(encoding="utf-8"))
            if changelog
            else []
        )
        for version, date, body in notes[:3]:
            if not body:
                continue
            if version == system_info.UNRELEASED:
                title = t("Coming in the next release")
            elif date:
                title = t(
                    "What changed in {version} ({date})", version=version, date=date
                )
            else:
                title = t("What changed in {version}", version=version)
            with ui.expansion(title).classes("w-full s-guide").props("dense"):
                ui.markdown(body).classes("w-full")


@ui.page("/system")
def page_system() -> None:
    """Versions of Sentinel and what it runs on, and what each platform needs."""
    header("System")
    installed = system_info.libraries()

    @ui.refreshable
    def libraries(latest: dict[str, str] | None = None) -> None:
        with ui.card().classes("w-full p-4 gap-1"):
            with ui.row().classes("w-full items-center justify-between"):
                ui.label(t("Libraries")).classes("font-semibold")
                ui.button(
                    t("Check for newer versions"), icon="update", on_click=check
                ).props("outline no-caps dense").classes("px-3")
            ui.label(
                t(
                    "What Sentinel is built on. The check asks the Python package "
                    "index for the newest release of each, and of Sentinel itself; "
                    "only the names are sent."
                )
            ).classes("text-sm s-muted pb-1")
            for part in installed:
                newest = (latest or {}).get(part.name, "")
                with ui.row().classes("w-full items-center gap-3 no-wrap py-2 viz-row"):
                    ui.label(part.name).classes("text-sm").style("width: 220px")
                    ui.label(t(part.version)).classes("s-mono").style("width: 150px")
                    if latest is None:
                        ui.label(t(part.note)).classes("text-sm s-muted grow s-wrap")
                    elif not newest:
                        ui.label(t("Could not be checked")).classes(
                            "text-sm s-muted grow"
                        )
                    elif system_info.is_newer(newest, part.version):
                        with ui.column().classes("gap-0 grow min-w-0"):
                            ui.label(t("{newest} is available", newest=newest)).classes(
                                "text-sm text-warning font-medium"
                            )
                            ui.label(system_info.upgrade_command(part.name)).classes(
                                "s-mono s-muted break-all"
                            )
                    else:
                        with ui.row().classes("items-center gap-1 grow text-positive"):
                            ui.icon("check_circle", size="16px")
                            ui.label(t("Up to date")).classes("text-sm")

    @ui.refreshable
    def own_update(latest: str | None = None) -> None:
        """Whether a newer Sentinel is out; empty until the check was made."""
        if not latest:
            return
        if system_info.is_newer(latest, system_info.sentinel_version()):
            ui.label(t("Sentinel {latest} is available", latest=latest)).classes(
                "text-sm text-warning font-medium"
            )
            ui.label(system_info.upgrade_command(system_info.PACKAGE)).classes(
                "s-mono s-muted break-all"
            )
        else:
            ui.label(t("This is the newest release.")).classes("text-sm text-positive")

    async def check() -> None:
        ui.notify(t("Asking the package index…"), type="info", timeout=1500)
        own_update.refresh(
            await run.io_bound(system_info.latest_version, system_info.PACKAGE)
        )
        found = {}
        for part in installed:
            found[part.name] = await run.io_bound(system_info.latest_version, part.name)
        libraries.refresh(found)

    with page_body():
        page_title(t("System"))
        _about(own_update)
        health_check()
        libraries()
        _table(
            t("This computer"),
            t("What the runs and the compiling use."),
            system_info.environment(),
        )
