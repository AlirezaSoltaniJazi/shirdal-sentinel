"""Shared, lazily created services for the web app pages."""

from functools import lru_cache

from sentinel.cards import CardStore
from sentinel.config import Settings, load_settings
from sentinel.favorites import Favorites
from sentinel.locator_store import LocatorStore
from sentinel.runs import RunStore


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Project settings, loaded once per server process."""
    return load_settings()


def get_cards() -> CardStore:
    """The card store of this project."""
    settings = get_settings()
    return CardStore(settings.cards_dir, settings.local_cards_dir)


def get_favorites() -> Favorites:
    """The cards this person marked as a favourite."""
    return Favorites(get_settings().favorites_path)


def get_locators() -> LocatorStore:
    """The learned elements and locator repairs of this project."""
    return LocatorStore(get_settings().locators_path)


def get_runs() -> RunStore:
    """The run history of this project."""
    return RunStore(get_settings().db_path)
