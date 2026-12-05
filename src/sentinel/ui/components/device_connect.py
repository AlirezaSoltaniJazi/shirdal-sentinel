"""Connecting an Android phone over the network, from the Devices page."""

from collections.abc import Awaitable, Callable

from sentinel import devices
from sentinel.devices import Done, Nearby, Tools
from sentinel.i18n import later, t

STEPS = (
    later(
        "On the phone: Settings, Developer options, Wireless debugging, and switch "
        "it on. The phone and this computer must be on the same network."
    ),
    later(
        "A phone that was never connected to this computer is paired first: tap "
        "'Pair device with pairing code' on the phone, and give the address and "
        "the six digits it shows."
    ),
    later(
        "Then connect to the address the phone shows at the top of Wireless "
        "debugging. It is another port than the one for pairing."
    ),
)


def nearby_note(phone: Nearby) -> str:
    """The small line under a phone that was found on the network."""
    state = t("waits to be paired") if phone.pairing else t("found on the network")
    return f"{phone.address} · {state}"


Act = Callable[[Callable[[], Done]], Awaitable[None]]


def nearby_rows(tools: Tools, found: list[Nearby], act: Act) -> None:
    """The phones that offer themselves on the network, one row each."""
    from nicegui import ui

    for phone in found:
        with ui.row().classes("w-full items-center gap-3 no-wrap viz-row py-1"):
            ui.icon("wifi_tethering", size="20px").classes("s-muted")
            with ui.column().classes("gap-0 grow min-w-0"):
                ui.label(phone.name).classes("text-sm font-medium s-wrap")
                ui.label(nearby_note(phone)).classes("text-xs s-muted")
            if not phone.pairing:
                ui.button(
                    t("Connect"),
                    icon="link",
                    on_click=lambda phone=phone: act(
                        lambda: devices.connect(tools, phone.address)
                    ),
                ).props("outline dense no-caps")


def connect_panel(tools: Tools, found: Callable[[], None], act: Act) -> None:
    """The card that connects an Android phone over the network.

    ``found`` draws the phones that offer themselves, and is drawn again by
    the page whenever it looks; the rest of the card is left as it is, so
    what a person is typing stays. ``act`` runs one of the steps, tells the
    person how it went and has the page look again.
    """
    from nicegui import ui

    with (
        ui.expansion(t("Connect an Android phone over the network"), icon="wifi")
        .classes("w-full")
        .props("dense header-class='text-sm font-medium'")
    ):
        with ui.column().classes("w-full gap-3 pt-1"):
            for number, step in enumerate(STEPS, start=1):
                ui.label(f"{number}. {t(step)}").classes("text-sm s-muted")
            found()
            with ui.row().classes("w-full items-center gap-2"):
                pair_at = ui.input(
                    t("Address for pairing"), placeholder="192.168.1.23:37199"
                )
                pair_at.props("outlined dense").classes("grow")
                code = ui.input(t("Pairing code"), placeholder="123456")
                code.props("outlined dense").style("width: 150px")
                ui.button(
                    t("Pair"),
                    icon="key",
                    on_click=lambda: act(
                        lambda: devices.pair(
                            tools, pair_at.value or "", code.value or ""
                        )
                    ),
                ).props("outline dense no-caps")
            with ui.row().classes("w-full items-center gap-2"):
                address = ui.input(
                    t("Address to connect to"), placeholder="192.168.1.23:41851"
                )
                address.props("outlined dense").classes("grow")
                ui.button(
                    t("Connect"),
                    icon="link",
                    on_click=lambda: act(
                        lambda: devices.connect(tools, address.value or "")
                    ),
                ).props("unelevated dense no-caps")
            ui.label(
                t(
                    "A phone that is plugged in can also go on over Wi-Fi without "
                    "any of this: press 'Use over Wi-Fi' in its row, then unplug it."
                )
            ).classes("text-xs s-muted")
