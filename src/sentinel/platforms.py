"""The platforms a card can test: web pages, a server's API, Android and iOS apps.

A card has a home platform, which says where it is listed and what its steps
run on. A step can name another platform, so one card can follow a scenario
from the API to the web and on to an app.
"""

from dataclasses import dataclass
from enum import StrEnum

from sentinel.i18n import later


class Platform(StrEnum):
    """What a card, or one step of it, runs on."""

    WEB = "web"
    API = "api"
    ANDROID = "android"
    IOS = "ios"


@dataclass(frozen=True)
class PlatformInfo:
    """One platform as the web app shows it."""

    label: str
    icon: str
    available: bool  # False: under development, cards of it cannot run yet
    about: str  # what cards of this platform test


PLATFORMS: dict[Platform, PlatformInfo] = {
    Platform.WEB: PlatformInfo(
        "Web",
        "public",
        True,
        later("Pages in a browser: click, type and check what a person sees."),
    ),
    Platform.API: PlatformInfo(
        "API",
        "dns",
        True,
        later(
            "The server behind the app: send a request, check the answer, and "
            "keep a value from it, such as a token, for the steps that follow."
        ),
    ),
    Platform.ANDROID: PlatformInfo(
        "Android",
        "android",
        True,
        later("The Android app on a device or an emulator: tap, type and check."),
    ),
    Platform.IOS: PlatformInfo(
        "iOS",
        "phone_iphone",
        True,
        later("The iOS app on a device or a simulator: tap, type and check."),
    ),
}


# The platforms with a screen a person looks at: a step on one of them finds
# an element and can be compiled by Claude. A step on the API cannot.
SCREENS: frozenset[Platform] = frozenset({Platform.WEB, Platform.ANDROID, Platform.IOS})
# The platforms that run in an app on a phone, a tablet or an emulator.
DEVICES: frozenset[Platform] = frozenset({Platform.ANDROID, Platform.IOS})


def is_available(platform: Platform) -> bool:
    """True when cards and steps of a platform can run."""
    return PLATFORMS[platform].available


def available() -> list[Platform]:
    """The platforms that can run, in the order they are shown."""
    return [platform for platform in PLATFORMS if is_available(platform)]


def not_built(platform: Platform, what: str = "card", ran: bool = True) -> str:
    """What to tell the person about a card or step that cannot run yet.

    ``ran`` is False before a run: the text then says it will not run.
    """
    label = PLATFORMS[platform].label
    outcome = "did not run" if ran else "will not run"
    return (
        f"{label} cards are under development and will be added soon: "
        f"this {what} {outcome}."
    )
