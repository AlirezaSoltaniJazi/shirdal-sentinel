"""Saved browser profiles: sign in by hand once, reuse in every run."""

import asyncio
import sys
from collections import Counter
from collections.abc import Awaitable, Callable
from typing import Any

from nicegui import ui

from sentinel.engine.session import remove_app_shortcuts
from sentinel.i18n import t, t_n
from sentinel.profiles import (
    Profile,
    create_profile,
    delete_profile,
    find_profile,
    list_profiles,
    profile_dir,
    update_profile,
)
from sentinel.ui.components.board_filters import chip_row, chips_to_show
from sentinel.ui.components.confirm import confirm
from sentinel.ui.components.profile_form import profile_form
from sentinel.ui.layout import header, named, page_body, page_title
from sentinel.ui.list_filters import PROFILE_USES, filter_profiles
from sentinel.ui.services import get_cards, get_settings

_Handler = Callable[[Profile], Awaitable[None]]
# Sign-in browser windows that are currently open, by profile id.
_OPEN: dict[str, asyncio.subprocess.Process] = {}


def _is_open(profile_id: str) -> bool:
    process = _OPEN.get(profile_id)
    if process is not None and process.returncode is not None:
        _OPEN.pop(profile_id, None)
        return False
    return process is not None


async def _open_browser(profile: Profile) -> None:
    """Open a visible browser on the profile's start page, as a separate process."""
    if _is_open(profile.id):
        ui.notify(t("That profile's browser is already open"), type="warning")
        return
    command = [sys.executable, "-m", "sentinel.cli", "profile", "open", profile.id]
    _OPEN[profile.id] = await asyncio.create_subprocess_exec(
        *command,
        cwd=get_settings().root,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
    )
    ui.notify(t("Browser opened. Sign in, then close the window."), type="info")


def _used_by(profile: Profile) -> list[str]:
    """Names of the cards that run on this profile."""
    settings = get_settings()
    names = []
    for load in get_cards().list():
        card = load.card
        if card is None or card.session.mode != "profile" or not card.session.profile:
            continue
        found = find_profile(settings, card.session.profile)
        if found is not None and found.id == profile.id:
            names.append(card.name)
    return names


def _status(profile: Profile, cards: list[str]) -> str:
    if _is_open(profile.id):
        return t("Browser window is open")
    used = t_n(len(cards), "Used by {count} card", "Used by {count} cards")
    return f"{profile.url or t('No start page')} · {used}"


def _rows(text: str = "", uses: list[str] | None = None) -> list[tuple[Profile, str]]:
    """The profiles the filters let through, each with its status line as it is now."""
    every = [(profile, _used_by(profile)) for profile in list_profiles(get_settings())]
    kept = filter_profiles(every, text, uses or [])
    return [(profile, _status(profile, cards)) for profile, cards in kept]


def _profile_row(
    profile: Profile, status: str, edit: _Handler, delete: _Handler
) -> None:
    """One profile: its name, start page, and the open, edit and delete buttons."""
    with ui.card().classes("w-full px-4 py-3"):
        with ui.row().classes("w-full items-center gap-3 no-wrap"):
            ui.icon("account_circle", size="26px").classes("s-muted")
            with ui.column().classes("gap-0 grow min-w-0"):
                ui.label(profile.name).classes("font-medium")
                ui.label(status).classes("text-xs s-muted truncate w-full")
            ui.button(
                t("Open browser"),
                icon="open_in_new",
                on_click=lambda: _open_browser(profile),
            ).props("flat no-caps").classes("shrink-0")
            edit_button = ui.button(icon="edit", on_click=lambda: edit(profile))
            edit_button.props("flat round dense")
            named(edit_button, t("Edit profile {name}", name=profile.name))
            edit_button.classes("s-muted").tooltip(t("Rename or change the start page"))
            delete_button = ui.button(
                icon="delete_outline", on_click=lambda: delete(profile)
            )
            delete_button.props("flat round dense")
            named(delete_button, t("Delete profile {name}", name=profile.name))
            delete_button.classes("s-muted").tooltip(t("Delete profile"))


def _nothing(filtering: bool) -> None:
    """What stands in place of the list when it is empty."""
    with ui.card().classes("w-full p-8 items-center gap-2"):
        ui.icon("account_circle", size="36px").classes("s-muted")
        ui.label(
            t("No profile matches these filters")
            if filtering
            else t("No saved profiles")
        ).classes("font-medium")
        if not filtering:
            ui.label(
                t("Cards run in a clean session unless you pick a profile.")
            ).classes("text-sm s-muted")


def _filters(chosen: dict[str, Any], changed: Callable[[], None]) -> None:
    """Search and chips above the profiles; left out while there is one or none."""
    every = [(profile, _used_by(profile)) for profile in list_profiles(get_settings())]
    if len(every) < 2:
        return

    def typed(event: Any) -> None:
        chosen["text"] = event.value or ""
        changed()

    counts = Counter("used" if cards else "unused" for _, cards in every)
    with ui.column().classes("w-full gap-2"):
        search = ui.input(placeholder=t("Search by name, start page or card"))
        search.props("outlined dense clearable debounce=250").style("width: 340px")
        named(search, t("Search profiles")).on_value_change(typed)
        with search.add_slot("prepend"):
            ui.icon("search", size="18px")
        uses = {key: t(label) for key, label in PROFILE_USES.items()}
        chip_row(
            t("Show"),
            chips_to_show(uses, counts, chosen["uses"]),
            chosen["uses"],
            changed,
        )


@ui.page("/profiles")
def page_profiles() -> None:
    """List, create, open, edit and delete saved profiles."""
    header("Profiles")
    settings = get_settings()
    shown: list[tuple[Profile, str]] = []

    async def create() -> None:
        saved = create_profile(settings, new_name.value or "", new_url.value or "")
        if saved.profile is None:
            ui.notify(saved.error or t("Could not create the profile"), type="warning")
            return
        await _open_browser(saved.profile)
        new_name.value = ""
        new_url.value = ""
        profile_list.refresh()

    async def edit(profile: Profile) -> None:
        def save(name: str, url: str) -> str | None:
            return update_profile(settings, profile.id, name, url).error

        # The dialog is built in ``dialogs``, outside the list, so that the list
        # being redrawn does not take an open dialog with it.
        with dialogs:
            if await profile_form(profile.name, profile.url, save):
                ui.notify(t("Profile saved"), type="positive")
                profile_list.refresh()

    async def delete(profile: Profile) -> None:
        if _is_open(profile.id):
            ui.notify(t("Close that profile's browser window first"), type="warning")
            return
        cards = _used_by(profile)
        note = t("Its cookies and logins are removed for good.")
        if cards:
            note = t(
                "Its cookies and logins are removed for good. Used by: {cards}.",
                cards=", ".join(cards),
            )
        with dialogs:
            if await confirm(t("Delete profile '{name}'?", name=profile.name), note):
                folder = profile_dir(settings, profile.id).resolve()
                if delete_profile(settings, profile.id) and sys.platform == "darwin":
                    remove_app_shortcuts(folder)
                profile_list.refresh()

    chosen: dict[str, Any] = {"text": "", "uses": []}

    @ui.refreshable
    def profile_list() -> None:
        shown[:] = _rows(chosen["text"], chosen["uses"])
        if not shown:
            _nothing(bool(chosen["text"].strip() or chosen["uses"]))
            return
        for profile, status in shown:
            _profile_row(profile, status, edit, delete)

    def refresh_if_changed() -> None:
        """Redraw only when something changed, such as a browser window closing."""
        if _rows(chosen["text"], chosen["uses"]) != shown:
            profile_list.refresh()

    with page_body():
        page_title(t("Browser profiles"))
        ui.label(
            t(
                "A profile keeps cookies and logins between runs. Open it once, "
                "sign in by hand, close the window, then choose the profile in a "
                "card's settings. The start page opens every time you open the "
                "profile's browser. Logins are kept separately for each browser, "
                "so sign in again after changing the browser in Settings."
            )
        ).classes("text-sm s-muted -mt-3 max-w-2xl")
        with ui.card().classes("w-full p-4"):
            with ui.row().classes("w-full items-center gap-3 no-wrap"):
                new_name = ui.input(t("New profile name"), placeholder=t("work"))
                new_name.props("outlined dense").style("width: 220px")
                new_url = ui.input(
                    t("Start page (optional)"),
                    placeholder="https://example.com/login",
                )
                new_url.props("outlined dense").classes("grow")
                ui.button(t("Create and open"), icon="add", on_click=create).props(
                    "unelevated no-caps"
                )
        _filters(chosen, profile_list.refresh)
        profile_list()
        dialogs = ui.element("div")
        ui.timer(2.0, refresh_if_changed)
