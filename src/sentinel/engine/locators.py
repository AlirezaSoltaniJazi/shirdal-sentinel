"""Locator strategies: building verified candidates and resolving them at run time."""

import re
import time
from dataclasses import asdict, dataclass, field
from typing import Any

from sentinel.engine.driver import BrowserDriver, ElementFacts
from sentinel.models import Locator, Strategy, Target

_INPUT_ROLES: dict[str, str] = {
    "": "textbox",
    "text": "textbox",
    "email": "textbox",
    "tel": "textbox",
    "url": "textbox",
    "search": "searchbox",
    "number": "spinbutton",
    "range": "slider",
    "checkbox": "checkbox",
    "radio": "radio",
    "button": "button",
    "submit": "button",
    "reset": "button",
    "image": "button",
}
_TAG_ROLES: dict[str, str] = {
    "button": "button",
    "textarea": "textbox",
    "img": "img",
    "nav": "navigation",
    "main": "main",
    "ul": "list",
    "ol": "list",
    "li": "listitem",
    "table": "table",
    "tr": "row",
    "td": "cell",
    "th": "columnheader",
    "dialog": "dialog",
    "option": "option",
    "form": "form",
    "h1": "heading",
    "h2": "heading",
    "h3": "heading",
    "h4": "heading",
    "h5": "heading",
    "h6": "heading",
}
_MAX_TEXT_LOCATOR = 60
# How long the primary locator gets before the fallbacks are tried.
_FALLBACK_GRACE_MS = 2000
# How many verified locators one element keeps: the primary plus its fallbacks.
MAX_LOCATORS = 10
# Strategies where several different guesses are each worth keeping.
_MANY = (Strategy.CSS, Strategy.XPATH)


def implicit_role(facts: ElementFacts) -> str:
    """The ARIA role of an element: explicit if set, otherwise from its tag."""
    if facts.role:
        return facts.role.split()[0]
    if facts.tag == "a":
        return "link" if facts.href else ""
    if facts.tag == "select":
        return "listbox" if facts.multiple else "combobox"
    if facts.tag == "input":
        if facts.has_list and facts.type in ("", "text", "search", "email", "url"):
            return "combobox"
        return _INPUT_ROLES.get(facts.type, "")
    return _TAG_ROLES.get(facts.tag, "")


def _role_candidates(facts: ElementFacts) -> list[Locator]:
    role = implicit_role(facts)
    if not role:
        return []
    level = facts.level if role == "heading" else None
    names = [facts.aria_label, facts.label_text, facts.text, facts.alt]
    names += [facts.title, facts.placeholder, facts.accessible_name]
    seen: set[str] = set()
    found = []
    for name in names:
        if name and name not in seen and len(name) <= _MAX_TEXT_LOCATOR:
            seen.add(name)
            found.append(
                Locator(strategy=Strategy.ROLE, value=role, name=name, level=level)
            )
    return found


def _simple(strategy: Strategy, value: str) -> list[Locator]:
    return [Locator(strategy=strategy, value=value)] if value else []


def _css_candidates(facts: ElementFacts) -> list[Locator]:
    selectors = []
    if facts.id:
        selectors.append(f"#{facts.id}")
    if facts.name_attr and '"' not in facts.name_attr:
        selectors.append(f'{facts.tag}[name="{facts.name_attr}"]')
    if facts.link and '"' not in facts.link:
        selectors.append(f'{facts.tag}[href="{facts.link}"]')
    if facts.classes:
        selectors.append(facts.tag + "".join(f".{name}" for name in facts.classes))
    if facts.css_path and facts.css_path not in selectors:
        selectors.append(facts.css_path)
    return [Locator(strategy=Strategy.CSS, value=selector) for selector in selectors]


def _xpath_candidates(facts: ElementFacts) -> list[Locator]:
    """By the element's own text first, by its position in the page last."""
    paths = []
    text = facts.own_text
    if text and text == facts.text and len(text) <= _MAX_TEXT_LOCATOR:
        if '"' not in text:
            paths.append(f'//{facts.tag}[normalize-space()="{text}"]')
    if facts.xpath:
        paths.append(facts.xpath)
    return [Locator(strategy=Strategy.XPATH, value=path) for path in paths]


_MAX_IN_ROW = 20  # how many alike elements of one row are told apart by position
_ROW_SELECTORS = ('[role="row"]', "tr", '[role="listitem"]', "li", '[role="option"]')


def _row_scoped(
    driver: BrowserDriver, ref: str, facts: ElementFacts, in_row: str, frame: list[str]
) -> list[Locator]:
    """Verified locators that reach an element through the row holding ``in_row``."""
    if '"' in in_row:
        return []

    def css(value: str) -> Locator:
        return Locator(strategy=Strategy.CSS, value=value, frame=frame)

    # A row holding exactly this text comes first: "M200261" must not also pick
    # the row of "M2002610". Text that is only part of a cell is the fallback.
    rows = [f'{kind}:has(:text-is("{in_row}"))' for kind in _ROW_SELECTORS]
    rows += [f'{kind}:has-text("{in_row}")' for kind in _ROW_SELECTORS]
    row = next(
        (
            item
            for item in rows
            if driver.count(css(f'{item} >> [data-sentinel-ref="{ref}"]')) == 1
        ),
        None,
    )
    if row is None:
        return []
    role = implicit_role(facts)
    # The name that really finds it in its row: a button holding only an icon
    # is named by the icon's label, not by its own text.
    names = (facts.aria_label, facts.accessible_name, facts.text, facts.title)
    usable = [text for text in names if 0 < len(text) <= 60 and '"' not in text]
    name = next(
        (
            text
            for text in dict.fromkeys(usable)
            if role
            and driver.matches_ref(css(f'{row} >> role={role}[name="{text}"]'), ref)
        ),
        "",
    )
    named = f'role={role}[name="{name}"]' if name else ""
    # A name that other rows also carry ("Go to record") says what the element
    # is. A name only this row has (a product's title) says which row it is,
    # and would be wrong for any other row, so it is tried last.
    by_role = Locator(strategy=Strategy.ROLE, value=role, name=name, frame=frame)
    shared = bool(named) and driver.count(by_role) > 1
    parts = [named] if shared else []
    if role:
        # Its place among the row's own elements of that role, wherever that is.
        alike = min(driver.count(css(f"{row} >> role={role}")), _MAX_IN_ROW)
        parts += [
            f"role={role}",
            *(f"role={role} >> nth={index}" for index in range(alike)),
        ]
    if facts.classes:
        parts.append(facts.tag + "".join(f".{item}" for item in facts.classes))
    if named and not shared:
        parts.append(named)
    found = []
    for part in parts:
        candidate = css(f"{row} >> {part}")
        if driver.matches_ref(candidate, ref):
            found.append(candidate)
            if shared and part == named:
                # Found by what it is. A fallback by position could click
                # another element of the row on a page where this one is absent.
                break
        if len(found) == 3:
            break
    return found


def _by_meaning(
    driver: BrowserDriver,
    ref: str,
    facts: ElementFacts,
    frame: list[str],
    anchors: tuple[str, ...],
    in_row: str,
) -> list[Locator]:
    """Locators for an element that must be found by what it means, not where it is.

    That is an element reached through its row, or one with no id of its own
    whose text holds a value of the current data row. Empty for any other.
    """
    if in_row.strip():
        through_row = _row_scoped(driver, ref, facts, in_row.strip(), frame)
        if through_row:
            return through_row
    if facts.id or facts.test_id:
        return []
    # A cell of its row holds a value of the data row ("the link in the row of
    # product 1000001"): that value says which row, whatever Claude answered.
    cells = driver.row_texts(ref) if anchors else []
    own_row = [text for text in cells if text in anchors]
    through_row = _through_named_row(driver, ref, facts, frame, own_row)
    if through_row:
        return through_row
    guesses = [
        guess.model_copy(update={"frame": frame}) if frame else guess
        for guess in _anchored_candidates(facts, anchors)
    ]
    return [guess for guess in guesses if driver.matches_ref(guess, ref)]


def _said(text: str, hint: str) -> bool:
    """True when a step's wording names ``text`` as a word of its own."""
    return bool(re.search(rf"(?<!\w){re.escape(text)}(?!\w)", hint, re.IGNORECASE))


def _through_named_row(
    driver: BrowserDriver,
    ref: str,
    facts: ElementFacts,
    frame: list[str],
    names: list[str],
) -> list[Locator]:
    """Row-based locators using the first of ``names`` that identifies the row."""
    for name in names:
        found = _row_scoped(driver, ref, facts, name, frame)
        if found:
            return found
    return []


def _mentions(locator: Locator, anchors: tuple[str, ...]) -> bool:
    """True when a locator's text contains a value of the current data row."""
    text = f"{locator.value} {locator.name or ''}"
    return any(anchor in text for anchor in anchors)


def _anchored_candidates(
    facts: ElementFacts, anchors: tuple[str, ...]
) -> list[Locator]:
    """Locators that find the element by a data value somewhere in its text."""
    texts = (facts.text, facts.aria_label, facts.title)
    found = []
    for anchor in anchors:
        if '"' in anchor or not any(anchor in text for text in texts):
            continue
        role = implicit_role(facts)
        if role:
            found.append(
                Locator(strategy=Strategy.ROLE, value=role, name=anchor, exact=False)
            )
        found.append(
            Locator(strategy=Strategy.CSS, value=f'{facts.tag}:has-text("{anchor}")')
        )
    return found


def raw_candidates(facts: ElementFacts, strategy: Strategy) -> list[Locator]:
    """Unverified locator guesses for one strategy."""
    match strategy:
        case Strategy.ROLE:
            return _role_candidates(facts)
        case Strategy.LABEL:
            # A very long label is usually several facts glued together (a name,
            # a date, a position), and breaks as soon as one of them changes.
            label = facts.label_text or facts.aria_label
            return _simple(strategy, label if len(label) <= _MAX_TEXT_LOCATOR else "")
        case Strategy.PLACEHOLDER:
            return _simple(strategy, facts.placeholder)
        case Strategy.ALT:
            return _simple(strategy, facts.alt)
        case Strategy.TITLE:
            return _simple(strategy, facts.title)
        case Strategy.TEXT:
            # Only an element's own text is a stable handle; a container's text
            # is just its children glued together and changes whenever they do.
            own = facts.own_text == facts.text and len(facts.text) <= _MAX_TEXT_LOCATOR
            return _simple(strategy, facts.text if own else "")
        case Strategy.TEST_ID:
            return _simple(strategy, facts.test_id)
        case Strategy.CSS:
            return _css_candidates(facts)
        case Strategy.XPATH:
            return _xpath_candidates(facts)
    return []


@dataclass
class TargetBuild:
    """Result of turning a snapshot ref into a verified target."""

    target: Target | None = None
    error: str | None = None
    facts: ElementFacts | None = None

    @property
    def success(self) -> bool:
        """True when at least one locator was proven to match the element."""
        return self.target is not None


def build_target(
    driver: BrowserDriver,
    ref: str,
    order: tuple[Strategy, ...],
    pinned: Strategy | None = None,
    description: str = "",
    max_locators: int = MAX_LOCATORS,
    anchors: tuple[str, ...] = (),
    in_row: str = "",
    hint: str = "",
) -> TargetBuild:
    """Find locators that match exactly the element carrying ``ref``.

    Strategies are tried in ``order``; each guess is kept only if the live page
    confirms it resolves to that one element. The first survivor becomes the
    primary locator and the later ones the fallbacks, up to ``max_locators`` in
    all. Most strategies give one locator; CSS and XPath can give several, since
    an id, a name, a class and a position are different handles on the element.
    A ``pinned`` strategy must succeed and becomes the primary.

    ``anchors`` are values of the data row being compiled. An element with no
    id of its own whose text contains one, such as the matching entry of a
    lookup list, is found by that value and nothing else. Its position or its
    other text would point at a different entry for another row, and acting on
    the wrong entry is worse than failing. For every other element, locators
    that happen to contain a row value are left out for the same reason.

    ``in_row`` is the text that picks out the table or list row the element
    sits in, when it is one of several alike ("the button in the Germany row").
    The element is then found through that row and never by its position, so
    it is still the right one when the rows come in another order.

    ``hint`` is the wording of the step. When an element inside a row could
    only be found by its position, and the step names a text of that row
    ("open the Germany row"), the row is identified by that text instead: a
    position would silently open another row once the rows differ.
    """
    facts = driver.facts(ref)
    if facts is None:
        return TargetBuild(error=f"Element {ref} is not on the page")
    verified: list[Locator] = []
    frame = driver.frame_path(ref)
    special = [] if pinned else _by_meaning(driver, ref, facts, frame, anchors, in_row)
    if special:
        target = Target(
            primary=special[0], fallbacks=special[1:3], description=description
        )
        return TargetBuild(target=target, facts=facts)
    strategies = (
        order if pinned is None else (pinned, *(s for s in order if s != pinned))
    )
    for strategy in strategies:
        for guess in raw_candidates(facts, strategy):
            candidate = guess.model_copy(update={"frame": frame}) if frame else guess
            if len(verified) >= max_locators:
                break
            if driver.matches_ref(candidate, ref):
                verified.append(candidate)
                if strategy not in _MANY:
                    break
        if pinned is not None and strategy == pinned and not verified:
            return TargetBuild(
                error=f"The '{pinned.value}' strategy cannot uniquely find this element"
            )
        if len(verified) >= max_locators:
            break
    verified = [item for item in verified if not _mentions(item, anchors)] or verified
    if not verified:
        return TargetBuild(error=f"No locator uniquely identifies element {ref}")
    if pinned is None and verified[0].value in (facts.css_path, facts.xpath):
        named = [text for text in driver.row_texts(ref) if _said(text, hint)]
        named.sort(key=len, reverse=True)
        verified = _through_named_row(driver, ref, facts, frame, named)[:3] or verified
    target = Target(
        primary=verified[0], fallbacks=verified[1:], description=description
    )
    return TargetBuild(target=target, facts=facts)


@dataclass
class Learned:
    """Fresh locators for an element that was found again, and what it looks like."""

    target: Target
    facts: dict[str, Any] = field(default_factory=dict)


def facts_dict(facts: ElementFacts | None) -> dict[str, Any]:
    """An element's attributes as a plain dict, leaving out the empty ones."""
    if facts is None:
        return {}
    return {
        key: value
        for key, value in asdict(facts).items()
        if value not in ("", None, False, [])
    }


def element_facts(driver: BrowserDriver, locator: Locator) -> dict[str, Any]:
    """What the first element a locator matches looks like right now."""
    ref = driver.tag(locator)
    if ref is None:
        return {}
    try:
        return facts_dict(driver.facts(ref))
    finally:
        driver.clear_refs()


def relearn(
    driver: BrowserDriver, target: Target, used: Locator, order: tuple[Strategy, ...]
) -> Learned | None:
    """Rebuild a target's locators from the element one of its fallbacks found.

    No AI is involved: the element is on the page, so its locators are worked
    out and verified the same way as when the step was first compiled.
    """
    ref = driver.tag(used)
    if ref is None:
        return None
    try:
        built = build_target(driver, ref, order, description=target.description)
    finally:
        driver.clear_refs()
    if built.target is None:
        return None
    return Learned(built.target, facts_dict(built.facts))


@dataclass
class Resolution:
    """Which locator of a target is usable right now."""

    locator: Locator | None = None
    used_fallback: bool = False
    tried: list[str] = field(default_factory=list)
    # How long it took until the element was there: the wait for a page that
    # is still loading is part of it.
    took_ms: float = 0.0

    @property
    def found(self) -> bool:
        """True when some locator of the target matched."""
        return self.locator is not None


def resolve(
    driver: BrowserDriver, target: Target, timeout_ms: int, search: bool = True
) -> Resolution:
    """Wait for a target to appear, falling back to its other locators.

    Fallbacks are only considered after a short grace period, so a page that is
    still loading does not trigger a needless fallback.

    An app only holds the part of a long list that is showing. With ``search``,
    a target that did not appear in time is looked for by scrolling, before it
    is given up; a page in a browser has nothing more to show that way.
    """
    start = time.monotonic()
    deadline = start + timeout_ms / 1000
    grace = start + min(timeout_ms / 2, _FALLBACK_GRACE_MS) / 1000

    def took() -> float:
        return (time.monotonic() - start) * 1000

    while True:
        if driver.count(target.primary) > 0:
            return Resolution(locator=target.primary, took_ms=took())
        now = time.monotonic()
        if now >= grace:
            for fallback in target.fallbacks:
                if driver.count(fallback) > 0:
                    return Resolution(
                        locator=fallback,
                        used_fallback=True,
                        tried=[target.primary.describe()],
                        took_ms=took(),
                    )
        if now >= deadline:
            if search and driver.reveal(target.primary):
                return Resolution(locator=target.primary, took_ms=took())
            tried = [target.primary.describe()]
            tried += [fallback.describe() for fallback in target.fallbacks]
            return Resolution(tried=tried)
        time.sleep(0.1)
