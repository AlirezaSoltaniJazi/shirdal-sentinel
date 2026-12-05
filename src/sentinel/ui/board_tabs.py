"""Which tabs the board shows, and which cards each one holds."""

from collections import Counter
from dataclasses import dataclass

from sentinel.cards import CardLoad
from sentinel.i18n import t
from sentinel.platforms import PLATFORMS, Platform, is_available

ALL = "*all"
FAVORITES = "*favorites"
_GROUP = "group:"


@dataclass(frozen=True)
class BoardTab:
    """One tab above the cards."""

    key: str
    label: str
    count: int
    icon: str | None = None


def _by_name(name: str) -> tuple[str, str]:
    # Alphabetical without regard to case; names that differ only in case
    # still get a fixed order.
    return name.casefold(), name


def group_names(loads: list[CardLoad]) -> list[str]:
    """Every group that holds a card, in alphabetical order."""
    names = {load.card.group.strip() for load in loads if load.card is not None}
    return sorted((name for name in names if name), key=_by_name)


def tag_names(loads: list[CardLoad]) -> list[str]:
    """Every tag any card carries, in alphabetical order."""
    names = {tag for load in loads if load.card is not None for tag in load.card.tags}
    return sorted(names, key=_by_name)


def clean_tags(values: list[str]) -> list[str]:
    """Tags as typed, without blanks and repeats, in the order given."""
    kept: list[str] = []
    for value in values:
        tag = value.strip()
        if tag and tag not in kept:
            kept.append(tag)
    return kept


def board_tabs(loads: list[CardLoad], favorites: set[str]) -> list[BoardTab]:
    """All cards first, then the favourites, then one tab per group.

    A tab only exists while it holds a card, so a board without favourites and
    groups has the single tab ``All``.
    """
    cards = [load.card for load in loads if load.card is not None]
    tabs = [BoardTab(ALL, t("All"), len(loads))]
    starred = sum(1 for card in cards if card.id in favorites)
    if starred:
        tabs.append(BoardTab(FAVORITES, t("Favourites"), starred, "star"))
    sizes = Counter(card.group.strip() for card in cards)
    tabs += [BoardTab(_GROUP + name, name, sizes[name]) for name in group_names(loads)]
    return tabs


def cards_in_tab(
    loads: list[CardLoad], favorites: set[str], key: str
) -> list[CardLoad]:
    """The cards a tab shows. Unreadable card files are listed under All only."""
    if key == FAVORITES:
        return [load for load in loads if load.card and load.card.id in favorites]
    if key.startswith(_GROUP):
        name = key.removeprefix(_GROUP)
        return [load for load in loads if load.card and load.card.group.strip() == name]
    return loads


def platform_of(load: CardLoad) -> Platform:
    """The section a card file belongs to. A file that cannot be read is
    listed with the web cards, where it was before sections existed."""
    return load.card.platform if load.card is not None else Platform.WEB


def cards_of_platform(loads: list[CardLoad], platform: Platform) -> list[CardLoad]:
    """The cards of one section of the board."""
    return [load for load in loads if platform_of(load) is platform]


def platform_choices(loads: list[CardLoad]) -> dict[str, str]:
    """The sections of the board, each with its number of cards, or "soon"
    for a platform that is still under development."""
    counts = Counter(platform_of(load) for load in loads)
    return {
        platform.value: (
            f"{info.label} ({counts[platform]})"
            if is_available(platform)
            else t("{label} · soon", label=info.label)
        )
        for platform, info in PLATFORMS.items()
    }


def platform_buttons() -> list[tuple[Platform, str, bool]]:
    """What a new card can be: every platform with its label and whether it
    can be chosen. One that is still under development is shown, as "soon"."""
    return [
        (
            platform,
            (
                info.label
                if is_available(platform)
                else t("{label} · soon", label=info.label)
            ),
            is_available(platform),
        )
        for platform, info in PLATFORMS.items()
    ]


def new_card_platform(section: Platform) -> Platform:
    """The platform a new card starts with: the section being looked at, or
    the web when that section takes no cards yet."""
    return section if is_available(section) else Platform.WEB


def platform_from(stored: object) -> Platform:
    """The section last looked at; the web one when nothing valid is stored."""
    try:
        return Platform(str(stored))
    except ValueError:
        return Platform.WEB
