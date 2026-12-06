"""Test distribution: run cards on several devices or browsers, one after
another, all at once, or shared out between them so the run ends sooner."""

from nicegui import run, ui

from sentinel import devices
from sentinel.ui.components.run_several import ABOUT, RunSeveral
from sentinel.ui.layout import header, page_body, page_title
from sentinel.ui.services import get_cards, get_settings
from sentinel.i18n import t


class DistributionPage:
    """The run form, with the devices of this computer to pick from."""

    def __init__(self) -> None:
        self.tools = devices.find_tools()
        cards = {
            loaded.card.id: loaded.card.name
            for loaded in get_cards().list()
            if loaded.card is not None
        }
        self.several = RunSeveral(get_settings().root, cards)

    async def load(self) -> None:
        """Ask the system's tools which devices there are, and offer them."""
        found = await run.io_bound(devices.list_devices, self.tools)
        self.several.set_devices(
            [device for listing in found.values() for device in listing.devices]
        )

    def build(self) -> None:
        """Lay out the page."""
        with page_body("max-w-4xl"):
            with ui.row().classes("w-full items-center justify-between no-wrap"):
                with ui.column().classes("gap-0"):
                    page_title(t("Test distribution"))
                    ui.label(t(ABOUT)).classes("text-sm s-muted")
                ui.button(t("Look again"), icon="refresh", on_click=self.load).props(
                    "flat no-caps"
                ).classes("shrink-0")
            with ui.card().classes("w-full p-4 gap-2"):
                self.several.build()
        ui.timer(0.1, self.load, once=True)


@ui.page("/distribution")
def page_distribution() -> None:
    """Run cards on several devices or browsers."""
    header("Test distribution")
    DistributionPage().build()
