"""Saved elements: locators kept under a name, one for each platform a card
can run on, and a common one for the platforms that have none of their own.

The library is one file among the cards, so it is committed and shared as the
cards are. A step uses an element by its name (``element: search_button``)
and is worked out from the library when it runs: changing an element changes
every step that names it.
"""

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from sentinel.i18n import later
from sentinel.models import Locator, Target
from sentinel.platforms import PLATFORMS, Platform

FILE_NAME = "elements.yaml"
COMMON = "common"
# Where a locator of an element can be kept, in the order they are shown.
PLACES: tuple[str, ...] = (
    COMMON,
    Platform.WEB.value,
    Platform.ANDROID.value,
    Platform.IOS.value,
)
PLACE_LABELS: dict[str, str] = {COMMON: later("Common")} | {
    place: PLATFORMS[Platform(place)].label for place in PLACES[1:]
}
ABOUT = "about"
_NAME = re.compile(r"^[A-Za-z][\w.-]*$")
_HEAD = (
    "# Saved elements: locators kept under a name. A step uses one with\n"
    "# 'element: <name>'. Edit them on the Locators page, or here.\n"
)


class ElementProblem(ValueError):
    """Why a step cannot use the element it names."""


def name_problem(name: str) -> str:
    """Why a name cannot be an element's; empty when it can."""
    if not name.strip():
        return "Give the element a name."
    if not _NAME.match(name.strip()):
        return (
            "A name starts with a letter and has letters, digits, _, - and . "
            "only: search_button, basket.total"
        )
    if name.strip() in (ABOUT, *PLACES):
        return f"'{name.strip()}' is a word the library uses itself."
    return ""


def locator_line(locator: Locator) -> str:
    """A locator as one line of YAML: ``{strategy: test_id, value: search}``."""
    raw = locator.model_dump(mode="json", exclude_defaults=True)
    line = yaml.safe_dump(raw, default_flow_style=True, sort_keys=False, width=10**6)
    return line.strip()


def parse_locators(text: str) -> list[Locator]:
    """The locators written one a line, the first to be tried first.

    Raises:
        ValueError: With the line that is no locator.
    """
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            raw = yaml.safe_load(line.strip().removeprefix("- "))
            found.append(Locator.model_validate(raw))
        except (yaml.YAMLError, ValidationError) as error:
            raise ValueError(
                f"Line {number} is no locator: write it as "
                "{strategy: test_id, value: search}"
            ) from error
    return found


@dataclass
class Element:
    """One saved element: its name, what it is, and how each platform finds it."""

    name: str
    about: str = ""
    # By place: the locator that is tried first, then its fallbacks.
    locators: dict[str, list[Locator]] = field(default_factory=dict)

    @property
    def places(self) -> list[str]:
        """Where the element has a locator, in the order they are shown."""
        return [place for place in PLACES if self.locators.get(place)]

    def for_platform(self, platform: Platform) -> list[Locator]:
        """The locators a platform finds the element by: its own, else the
        common ones."""
        return self.locators.get(platform.value) or self.locators.get(COMMON) or []

    def target(self, platform: Platform) -> Target:
        """The element as a step's target on a platform.

        Raises:
            ElementProblem: When it has no locator for that platform.
        """
        found = self.for_platform(platform)
        if not found:
            label = PLATFORMS[platform].label
            raise ElementProblem(
                f"The saved element '{self.name}' has no locator for {label} "
                "and no common one. Give it one on the Locators page."
            )
        return Target(
            primary=found[0],
            fallbacks=found[1:],
            description=self.about or f"the saved element {self.name}",
        )

    def with_locators(self, place: str, locators: list[Locator]) -> "Element":
        """The element with the locators of one place set, or taken away."""
        kept = {key: value for key, value in self.locators.items() if key != place}
        if locators:
            kept[place] = list(locators)
        return Element(self.name, self.about, kept)


def _read_element(name: str, raw: Any) -> Element:
    """One entry of the file. A place holds one locator or a list of them."""
    if not isinstance(raw, dict):
        raise ValueError(f"'{name}' is not written as an element")
    found: dict[str, list[Locator]] = {}
    for place in PLACES:
        held = raw.get(place)
        if held is None:
            continue
        listed = held if isinstance(held, list) else [held]
        try:
            found[place] = [Locator.model_validate(item) for item in listed]
        except ValidationError as error:
            raise ValueError(
                f"'{name}' has something under {place} that is no locator"
            ) from error
    return Element(name, str(raw.get(ABOUT) or ""), found)


def _written(element: Element) -> str:
    lines = [f"{element.name}:"]
    if element.about:
        about = yaml.safe_dump(element.about, width=10**6, allow_unicode=True)
        lines.append(f"  {ABOUT}: {about.strip().removesuffix('...').strip()}")
    for place in element.places:
        lines.append(f"  {place}:")
        lines += [f"  - {locator_line(item)}" for item in element.locators[place]]
    return "\n".join(lines)


class ElementLibrary:
    """The saved elements of a project, in their file."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.problem = ""  # why the file could not be read, when it could not

    def all(self) -> list[Element]:
        """Every saved element, by name. A file that cannot be read gives none,
        and ``problem`` says why."""
        self.problem = ""
        if not self.path.is_file():
            return []
        try:
            raw = yaml.safe_load(self.path.read_text(encoding="utf-8")) or {}
            if not isinstance(raw, dict):
                raise ValueError("it is not a list of named elements")
            found = [_read_element(str(name), entry) for name, entry in raw.items()]
        except (OSError, yaml.YAMLError, ValueError) as error:
            self.problem = f"{self.path.name} cannot be read: {error}"
            return []
        return sorted(found, key=lambda element: element.name.lower())

    def get(self, name: str) -> Element | None:
        """One element by its name."""
        return next((item for item in self.all() if item.name == name), None)

    def target(self, name: str, platform: Platform) -> Target:
        """What a step that names an element works on, on a platform.

        Raises:
            ElementProblem: When there is no such element, or none for the platform.
        """
        element = self.get(name)
        if element is None:
            raise ElementProblem(
                self.problem
                or f"No element named '{name}' is saved. Save it on the "
                "Locators page, or correct the name."
            )
        return element.target(platform)

    def _write(self, elements: list[Element]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        kept = sorted(elements, key=lambda element: element.name.lower())
        body = "\n\n".join(_written(element) for element in kept)
        self.path.write_text(_HEAD + ("\n" + body + "\n" if body else ""), "utf-8")

    def save(self, element: Element, was: str = "") -> str:
        """Add an element, or put it in the place of the one called ``was``.

        Returns why it could not be saved, or nothing.
        """
        problem = name_problem(element.name)
        if problem:
            return problem
        if not element.places:
            return "Give the element a locator: a common one, or one of a platform."
        every = self.all()
        if self.problem:
            return self.problem
        name = element.name.strip()
        if name != was and any(item.name == name for item in every):
            return f"An element named '{name}' is saved already."
        kept = [item for item in every if item.name not in (was, name)]
        self._write([*kept, Element(name, element.about.strip(), element.locators)])
        return ""

    def remove(self, name: str) -> bool:
        """Take an element out; False when there was none of that name."""
        every = self.all()
        kept = [item for item in every if item.name != name]
        if self.problem or len(kept) == len(every):
            return False
        self._write(kept)
        return True
