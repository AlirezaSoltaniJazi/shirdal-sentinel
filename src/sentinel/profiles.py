"""Saved browser profiles.

A profile is a folder under ``.sentinel/profiles`` named after a fixed id. Its
name and start page live in ``profile.json`` inside it, so renaming a profile
never moves its logins and never breaks the cards that use it.
"""

import json
import re
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path

from sentinel.config import Settings

META_NAME = "profile.json"
_LOCAL_HOSTS = ("localhost", "127.0.0.1", "[::1]")


@dataclass(frozen=True)
class Profile:
    """One saved profile."""

    id: str  # folder name; never changes
    name: str  # shown in the web app; can be changed
    url: str = ""  # page opened when the profile's browser is opened


@dataclass
class ProfileSaved:
    """Result of creating or changing a profile."""

    profile: Profile | None = None
    error: str | None = None

    @property
    def success(self) -> bool:
        """True when the profile was written."""
        return self.profile is not None


def folder_name(text: str) -> str:
    """Make any text safe to use as a folder name."""
    return re.sub(r"[^a-zA-Z0-9_-]+", "-", text).strip("-") or "default"


def normalise_url(url: str) -> str:
    """Trim a start page and add the scheme when it was left out."""
    clean = url.strip()
    if not clean or "://" in clean:
        return clean
    scheme = "http" if clean.startswith(_LOCAL_HOSTS) else "https"
    return f"{scheme}://{clean}"


def _read(folder: Path) -> Profile:
    """Load one profile; a folder with no ``profile.json`` is named after itself."""
    try:
        data = json.loads((folder / META_NAME).read_text(encoding="utf-8"))
    except OSError, ValueError:
        data = {}
    if not isinstance(data, dict):
        data = {}
    name = str(data.get("name") or "").strip() or folder.name
    return Profile(folder.name, name, str(data.get("url") or "").strip())


def list_profiles(settings: Settings) -> list[Profile]:
    """All saved profiles, sorted by name."""
    root = settings.profiles_dir
    if not root.is_dir():
        return []
    found = [_read(path) for path in root.iterdir() if path.is_dir()]
    return sorted(found, key=lambda profile: (profile.name.lower(), profile.id))


def find_profile(settings: Settings, reference: str) -> Profile | None:
    """The profile a card or command means: matched by id first, then by name."""
    profiles = list_profiles(settings)
    for profile in profiles:
        if profile.id == reference:
            return profile
    wanted = reference.strip().lower()
    for profile in profiles:
        if profile.name.lower() == wanted:
            return profile
    return None


def profile_dir(settings: Settings, reference: str, browser: str | None = None) -> Path:
    """Folder where a profile keeps its cookies and logins.

    ``reference`` is a profile id or name. A reference that matches no saved
    profile gets a folder named after it. Each browser has its own sub-folder,
    because Chrome and Firefox cannot read each other's profile data; without
    ``browser`` the profile's root folder (holding all of them) is returned.
    """
    found = find_profile(settings, reference)
    root = settings.profiles_dir / (found.id if found else folder_name(reference))
    return root / folder_name(browser) if browser else root


def _name_problem(settings: Settings, name: str, own_id: str | None) -> str | None:
    """Why ``name`` cannot be used, or None when it can."""
    if not name:
        return "Give the profile a name"
    for other in list_profiles(settings):
        if other.id == own_id:
            continue
        if name.lower() in (other.name.lower(), other.id.lower()):
            return f"Another profile is already called '{other.name}'"
    return None


def _write(settings: Settings, profile: Profile) -> ProfileSaved:
    folder = settings.profiles_dir / profile.id
    try:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / META_NAME).write_text(
            json.dumps({"name": profile.name, "url": profile.url}, indent=2) + "\n",
            encoding="utf-8",
        )
    except OSError as error:
        return ProfileSaved(error=f"Could not save the profile: {error}")
    return ProfileSaved(profile=profile)


def create_profile(settings: Settings, name: str, url: str = "") -> ProfileSaved:
    """Make a new, empty profile under a fresh id."""
    clean = name.strip()
    problem = _name_problem(settings, clean, None)
    if problem:
        return ProfileSaved(error=problem)
    return _write(settings, Profile(uuid.uuid4().hex[:12], clean, normalise_url(url)))


def update_profile(
    settings: Settings, profile_id: str, name: str, url: str
) -> ProfileSaved:
    """Change a profile's name and start page; its id and logins stay put."""
    if not _is_profile_folder(settings, profile_id):
        return ProfileSaved(error="That profile no longer exists")
    clean = name.strip()
    problem = _name_problem(settings, clean, profile_id)
    if problem:
        return ProfileSaved(error=problem)
    return _write(settings, Profile(profile_id, clean, normalise_url(url)))


def delete_profile(settings: Settings, profile_id: str) -> bool:
    """Remove a profile with its cookies and logins; False when it is not there.

    Raises:
        OSError: When a file of it cannot be removed. Windows removes no file
            that a browser still has open.
    """
    if not _is_profile_folder(settings, profile_id):
        return False
    shutil.rmtree(settings.profiles_dir / profile_id)
    return True


def _is_profile_folder(settings: Settings, profile_id: str) -> bool:
    """True when ``profile_id`` names a folder directly inside the profiles folder."""
    if not profile_id or folder_name(profile_id) != profile_id:
        return False
    folder = (settings.profiles_dir / profile_id).resolve()
    return folder.parent == settings.profiles_dir.resolve() and folder.is_dir()
