"""Card, step and compiled-instruction models (the on-disk card format)."""

import hashlib
import json
import re
import uuid
from enum import StrEnum
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from sentinel.accessibility import DEFAULT_STANDARD, STANDARDS
from sentinel.load_profile import LoadProfile
from sentinel.platforms import DEVICES, SCREENS, Platform, is_available


class StepType(StrEnum):
    """What kind of step the user wrote. Picks the prompt, or skips AI entirely."""

    NAVIGATE = "navigate"
    ACTION = "action"
    ASSERT = "assert"
    ACCESSIBILITY = "accessibility"
    EXTRACT = "extract"
    REQUEST = "request"  # one call to a server's API; written out, never compiled by AI


class Strategy(StrEnum):
    """Ways to find an element, in default priority order."""

    ROLE = "role"
    LABEL = "label"
    PLACEHOLDER = "placeholder"
    ALT = "alt"
    TITLE = "title"
    TEXT = "text"
    TEST_ID = "test_id"
    CSS = "css"
    XPATH = "xpath"


class Verb(StrEnum):
    """Actions a step can perform."""

    CLICK = "click"
    DOUBLE_CLICK = "double_click"
    FILL = "fill"
    TYPE = "type"  # key by key, for fields that react to each key press
    CLEAR = "clear"
    PRESS = "press"
    SELECT = "select"
    CHECK = "check"
    UNCHECK = "uncheck"
    HOVER = "hover"
    FOCUS = "focus"
    SCROLL_TO = "scroll_to"  # to an element, or to the "top" or "bottom" of the page
    WAIT = "wait"  # a number of seconds
    # Wait until the element is "visible", "hidden", "enabled" or "disabled".
    WAIT_UNTIL = "wait_until"
    RELOAD = "reload"  # load the page again, as F5 does
    HARD_RELOAD = "hard_reload"  # load it again without the browser's cache
    CLEAR_COOKIES = "clear_cookies"  # all of them, or the one named in the value
    NETWORK = "network"  # change the connection: strong, medium, weak or offline
    # Hand the browser a value, written ``name=value``: a cookie of the site,
    # an entry of its local or session storage, or a header sent with every
    # request. How a value an API step saved gets into the pages.
    SET_COOKIE = "set_cookie"
    SET_STORAGE = "set_storage"
    SET_SESSION_STORAGE = "set_session_storage"
    SET_HEADER = "set_header"
    # On a touch screen: drag a finger ``up``, ``down``, ``left`` or ``right``
    # over the screen or over one list, and hold a finger on an element.
    SWIPE = "swipe"
    LONG_PRESS = "long_press"


class Check(StrEnum):
    """The assertion catalogue."""

    VISIBLE = "visible"
    HIDDEN = "hidden"
    ENABLED = "enabled"
    DISABLED = "disabled"
    CHECKED = "checked"
    UNCHECKED = "unchecked"
    FOCUSED = "focused"
    TEXT = "text"
    EACH_TEXT = "each_text"
    COUNT = "count"
    ATTRIBUTE = "attribute"
    CSS = "css"
    BACKGROUND_IMAGE = "background_image"
    VALUE = "value"
    URL = "url"
    TITLE = "title"


class Match(StrEnum):
    """How an actual value is compared with the expected one."""

    CONTAINS = "contains"
    EQUALS = "equals"
    REGEX = "regex"
    STARTS_WITH = "starts_with"
    ENDS_WITH = "ends_with"
    AT_LEAST = "at_least"
    AT_MOST = "at_most"


class Impact(StrEnum):
    """axe-core severity levels, least to most severe."""

    MINOR = "minor"
    MODERATE = "moderate"
    SERIOUS = "serious"
    CRITICAL = "critical"


IMPACT_ORDER: tuple[Impact, ...] = (
    Impact.MINOR,
    Impact.MODERATE,
    Impact.SERIOUS,
    Impact.CRITICAL,
)

# Checks that look at the page itself and take no element.
PAGE_CHECKS: frozenset[Check] = frozenset({Check.URL, Check.TITLE})
# Checks that look at a group of elements instead of exactly one.
GROUP_CHECKS: frozenset[Check] = frozenset({Check.EACH_TEXT, Check.COUNT})
# Checks that must not wait for the element to exist first.
ABSENCE_CHECKS: frozenset[Check] = frozenset({Check.HIDDEN, Check.COUNT})
# Verbs that work without a target element.
TARGETLESS_VERBS: frozenset[Verb] = frozenset(
    {
        Verb.PRESS,
        Verb.WAIT,
        Verb.RELOAD,
        Verb.HARD_RELOAD,
        Verb.CLEAR_COOKIES,
        Verb.NETWORK,
        Verb.SET_COOKIE,
        Verb.SET_STORAGE,
        Verb.SET_SESSION_STORAGE,
        Verb.SET_HEADER,
        Verb.SWIPE,
    }
)
# Verbs that hand the browser a value written ``name=value``.
BROWSER_VALUE_VERBS: frozenset[Verb] = frozenset(
    {Verb.SET_COOKIE, Verb.SET_STORAGE, Verb.SET_SESSION_STORAGE, Verb.SET_HEADER}
)
# Verbs that are about a browser: an app on a device has nothing to do them to.
BROWSER_ONLY_VERBS: frozenset[Verb] = BROWSER_VALUE_VERBS | {
    Verb.HOVER,
    Verb.RELOAD,
    Verb.HARD_RELOAD,
    Verb.CLEAR_COOKIES,
    Verb.NETWORK,
}
# What a "wait until" can wait for, and where a page can be scrolled to.
WAIT_STATES: tuple[str, ...] = ("visible", "hidden", "enabled", "disabled")
PAGE_ENDS: tuple[str, ...] = ("top", "bottom")


_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Locator(_Model):
    """One way to find an element (or a group of elements)."""

    strategy: Strategy
    value: str
    name: str | None = None  # role only: the accessible name
    exact: bool = True
    level: int | None = None  # role=heading only
    nth: int | None = None  # 0-based pick among several matches
    # CSS selectors of the iframes the element sits in, outermost first.
    frame: list[str] = Field(default_factory=list)

    def describe(self) -> str:
        """Short human-readable form, used in reports and the UI."""
        text = f"{self.strategy.value}={self.value}"
        if self.name:
            text += f' "{self.name}"'
        if self.level is not None:
            text += f" level={self.level}"
        if self.nth is not None:
            text += f" nth={self.nth}"
        if self.frame:
            text += f" in frame {' > '.join(self.frame)}"
        return text


class Target(_Model):
    """The element a step works on: a primary locator plus verified fallbacks."""

    primary: Locator
    fallbacks: list[Locator] = Field(default_factory=list)
    description: str = ""


class CompiledNavigate(_Model):
    """Open a URL."""

    kind: Literal["navigate"] = "navigate"
    url: str


class CompiledAction(_Model):
    """Do something to an element."""

    kind: Literal["action"] = "action"
    verb: Verb
    target: Target | None = None
    value: str | None = None
    submit: bool = False  # press Enter after a fill
    # True: when the element is not on the page the step is left out, not
    # failed. For things that only sometimes show, such as a cookie banner.
    optional: bool = False


class CompiledAssert(_Model):
    """Check something about an element, a group of elements or the page."""

    kind: Literal["assert"] = "assert"
    check: Check
    target: Target | None = None
    expected: str | None = None
    # For a card that is checked in several languages: the expected text in the
    # other ones, by language code (``de-DE``, or ``de`` for every German).
    # In a language without an entry, wording is not compared at all: the
    # check then only asks that there is some text.
    expected_in: dict[str, str] = Field(default_factory=dict)
    name: str | None = None  # attribute or CSS property name
    match: Match = Match.CONTAINS
    first: int | None = None  # each_text: only the first N elements
    ignore_case: bool = True
    negate: bool = False
    # True: the check asks whether the work is already done. When it holds, the
    # steps after it are skipped for this row, not failed; when it does not, the
    # run goes on. For cards that add data, such as "the product is in the list".
    skip_rest: bool = False


class CompiledAccessibility(_Model):
    """Scan the page (or part of it) with axe-core."""

    kind: Literal["accessibility"] = "accessibility"
    standard: str = DEFAULT_STANDARD
    fail_on: Impact = Impact.MINOR
    scope: str | None = None  # CSS selector limiting the scan
    disabled_rules: list[str] = Field(default_factory=list)


APPENDABLE = (".xlsx", ".csv", ".tsv", ".json")  # formats that can be read back
_CELL_NUMBER = re.compile(r"\s*\|\s*number\s*$")
_CELL_ATTRIBUTE = re.compile(r"^(?P<css>.*?)@(?P<attr>[A-Za-z_][-\w:.]*)$", re.DOTALL)


def parse_cell(spec: str) -> dict[str, Any]:
    """Read one cell rule of a records extract into its parts.

    A rule says where a value sits inside one record:

    - ``.price``: the text of the first element matching that CSS selector
    - ``a.link@href``: an attribute of it; ``@data-id`` reads the record itself
    - an empty rule: the text of the whole record
    - ``=Zoopla``: always that text
    - ``.price || .cost``: the first of several places that holds something
    - ``.price | number``: only the first number, without thousands separators

    Raises:
        ValueError: When a place between ``||`` is empty beside others.
    """
    number = bool(_CELL_NUMBER.search(spec))
    body = _CELL_NUMBER.sub("", spec)
    places: list[dict[str, str | None]] = []
    parts = [part.strip() for part in body.split("||")]
    for part in parts:
        if part.startswith("="):
            places.append({"css": "", "attr": "", "text": part[1:].strip()})
            continue
        if not part and len(parts) > 1:
            raise ValueError("there is nothing between two '||'")
        found = _CELL_ATTRIBUTE.match(part)
        css, attr = (found["css"].strip(), found["attr"]) if found else (part, "")
        places.append({"css": css, "attr": attr, "text": None})
    return {"places": places, "number": number}


class CompiledExtract(_Model):
    """Save the rows of a table, grid or list to a file."""

    kind: Literal["extract"] = "extract"
    # The table, grid or list that holds the rows, the form, or for "records"
    # the element around all records.
    target: Target
    # "rows": a table's rows. "fields": a form's labelled fields and their
    # values. "records": repeated blocks such as search results, one row each.
    what: Literal["rows", "fields", "records"] = "rows"
    columns: list[str] = Field(
        default_factory=list
    )  # header or field names; empty: all
    # .txt, .csv, .tsv, .json or .xlsx decides the format
    file: str = "extract.txt"
    next_page: Target | None = None  # a "next page" button to follow, if any
    allow_empty: bool = False  # pass even when there are no rows
    # For "records": the CSS selector of one record inside the target, and for
    # every column where its value sits in the record (see ``parse_cell``).
    row: str = ""
    cells: dict[str, str] = Field(default_factory=dict)
    # For "records" only. ``key``: the column that tells records apart; one
    # that comes up again is saved once. ``drop_if``: column to a pattern;
    # records whose value matches are left out. ``at_most``: column to a
    # number; records with a larger number are left out. ``append``: add to the
    # file this run already saved, for a card that searches more than once.
    key: str = ""
    drop_if: dict[str, str] = Field(default_factory=dict)
    at_most: dict[str, float] = Field(default_factory=dict)
    append: bool = False

    @model_validator(mode="after")
    def _records_are_described(self) -> "CompiledExtract":
        rules = [*self.drop_if, *self.at_most, *([self.key] if self.key else [])]
        if self.what != "records":
            if rules or self.append or self.row or self.cells:
                raise ValueError(
                    "row, cells, key, drop_if, at_most and append need 'what: records'"
                )
            return self
        if not self.row.strip() or not self.cells:
            raise ValueError(
                "a records extract needs 'row' (the CSS selector of one record) "
                "and 'cells' (column name: where its value is)"
            )
        for name, spec in self.cells.items():
            try:
                parse_cell(spec)
            except ValueError as error:
                raise ValueError(f"cell '{name}': {error}") from error
        unknown = [name for name in rules if name not in self.cells]
        if unknown:
            raise ValueError(f"no cell called {', '.join(unknown)}")
        for name, pattern in self.drop_if.items():
            try:
                re.compile(pattern)
            except re.error as error:
                raise ValueError(f"drop_if '{name}': {error}") from error
        if self.append and not self.file.lower().endswith(APPENDABLE):
            raise ValueError(f"append needs a file ending in {', '.join(APPENDABLE)}")
        return self


class AnswerPart(StrEnum):
    """What a check on an API answer looks at."""

    STATUS = "status"  # the status code, such as 200
    HEADER = "header"  # one header of the answer
    BODY = "body"  # the whole body, or one field of a JSON body
    SCHEMA = "schema"  # the shape of a JSON body, or of one field of it
    TIME = "time"  # how long the answer took, in milliseconds
    SIZE = "size"  # how many bytes the body has


METHODS: tuple[str, ...] = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")
ANSWER_CHECKS: frozenset[str] = frozenset(part.value for part in AnswerPart)


class CompiledRequest(_Model):
    """Send one request to a server's API and keep its answer."""

    kind: Literal["request"] = "request"
    method: str = "GET"
    # A whole address, or a path starting with "/" that is added to the
    # card's start URL when the request is sent.
    url: str
    headers: dict[str, str] = Field(default_factory=dict)
    query: dict[str, str] = Field(default_factory=dict)
    # A list or a mapping is sent as JSON; a text is sent as it is written.
    body: Any = None
    form: dict[str, str] = Field(default_factory=dict)  # sent as a filled-in form
    # The status the answer must have: "200", "2xx", "200, 201", or "any".
    # Empty: any status below 400.
    status: str = ""
    # Values kept for the steps that follow: a name, and where its value is in
    # the answer, such as ``body.token``, ``header.Location`` or ``status``.
    save: dict[str, str] = Field(default_factory=dict)
    redirects: bool = True  # False: a redirect is the answer, and is not followed

    @field_validator("method")
    @classmethod
    def _known_method(cls, value: str) -> str:
        method = value.strip().upper()
        if method not in METHODS:
            raise ValueError(f"unknown method; use one of: {', '.join(METHODS)}")
        return method

    @model_validator(mode="after")
    def _one_body_and_named_values(self) -> "CompiledRequest":
        if self.body is not None and self.form:
            raise ValueError("a request has a 'body' or a 'form', not both")
        for name in self.save:
            if not _NAME.match(name):
                raise ValueError(f"the name '{name}' must be letters, digits and _")
        return self


class CompiledAnswer(_Model):
    """Check the answer to the request before it."""

    kind: Literal["answer"] = "answer"
    check: AnswerPart
    # The header's name, or the place of a field in a JSON body, such as
    # ``user.name`` or ``items[0].id``. Empty for a body: the whole text.
    name: str | None = None
    # None: the header or field only has to be there.
    expected: str | None = None
    # For a check on the shape: the JSON Schema the body, or the field named
    # by ``name``, must fit.
    json_schema: dict[str, Any] | None = None
    match: Match = Match.EQUALS
    ignore_case: bool = False
    negate: bool = False
    skip_rest: bool = False  # as for a check on a page: see ``CompiledAssert``


Compiled = Annotated[
    CompiledNavigate
    | CompiledAction
    | CompiledAssert
    | CompiledAccessibility
    | CompiledExtract
    | CompiledRequest
    | CompiledAnswer,
    Field(discriminator="kind"),
]


class StepMeta(_Model):
    """How and when a step was compiled."""

    source_hash: str
    compiled_at: str
    compiled_by: Literal["claude", "rule", "manual"] = "rule"
    model: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    healed: bool = False
    needs_review: bool = False
    note: str = ""


# The step types that check something, and so can be soft.
CHECK_STEPS: frozenset[StepType] = frozenset({StepType.ASSERT, StepType.ACCESSIBILITY})


def new_step_id() -> str:
    """Short unique id that stays with a step when it is reordered."""
    return uuid.uuid4().hex[:8]


class Step(_Model):
    """One line of a test card."""

    id: str = Field(default_factory=new_step_id)
    type: StepType
    text: str = ""
    options: dict[str, Any] = Field(default_factory=dict)
    # For a check (an assert or accessibility step). False, a hard check: when
    # it fails, the steps after it are skipped. True, a soft check: the failure
    # is recorded and the run goes on, so every soft check gets its say. The
    # card fails either way.
    soft: bool = False
    # How long this step waits for its element or for its check to hold, in
    # seconds. None: as long as the card or the project says.
    timeout: float | None = Field(default=None, gt=0, le=3600)
    # What this step runs on, when that is not the card's own platform: a step
    # of a web card can call the API. None: the card's platform.
    platform: Platform | None = None
    compiled: Compiled | None = None
    meta: StepMeta | None = None

    def source_hash(self) -> str:
        """Hash of everything the user controls; a change makes the step stale."""
        parts: list[Any] = [self.type.value, self.text.strip(), self.options]
        if self.platform is not None:
            # Only when a step names a platform, so steps written before keep
            # the hash they were compiled with.
            parts.append(self.platform.value)
        raw = json.dumps(parts, sort_keys=True)
        return hashlib.sha1(raw.encode(), usedforsecurity=False).hexdigest()[:12]

    def is_soft(self) -> bool:
        """True for a check whose failure does not stop the run."""
        return self.soft and self.type in CHECK_STEPS

    def is_stale(self) -> bool:
        """True when the step must be compiled (again) before it can run."""
        if self.compiled is None or self.meta is None:
            return True
        return self.meta.source_hash != self.source_hash()

    def needs_ai(self) -> bool:
        """True when compiling this step would call Claude."""
        if self.type in (StepType.NAVIGATE, StepType.ACCESSIBILITY, StepType.REQUEST):
            return False
        if _is_page_check(self.options) or _needs_no_element(self.options):
            return False
        if "locator" in self.options or self.uses_element():
            return False
        return not self.checks_answer()

    def uses_element(self) -> bool:
        """True when the step names a saved element, whose locators are read
        from the library each time the step runs."""
        return "element" in self.options

    def checks_answer(self) -> bool:
        """True for a check on the answer to an API request."""
        return (
            self.type is StepType.ASSERT and self.options.get("check") in ANSWER_CHECKS
        )

    def is_api(self) -> bool:
        """True for a step that is about a server's API whatever card it is in."""
        return self.type is StepType.REQUEST or self.checks_answer()

    def keeps(self) -> list[str]:
        """The names a request step keeps values under, for the steps after it."""
        save = self.options.get("save") if self.type is StepType.REQUEST else None
        return [str(name) for name in save] if isinstance(save, dict) else []


def _is_page_check(options: dict[str, Any]) -> bool:
    return options.get("check") in {check.value for check in PAGE_CHECKS}


def _needs_no_element(options: dict[str, Any]) -> bool:
    """True for a hand-written action that works without an element, such as a wait."""
    verb = options.get("verb")
    if verb == Verb.SCROLL_TO.value:
        return str(options.get("value") or "").strip().lower() in PAGE_ENDS
    return verb in {verb.value for verb in TARGETLESS_VERBS}


class SessionConfig(_Model):
    """Which browser session a card runs in."""

    mode: Literal["clean", "profile"] = "clean"
    profile: str | None = None
    headless: bool = False  # False: a visible browser window (headed)
    # Record a video of this card's runs. None: as the Settings page says.
    video: bool | None = None
    # Each of these replaces the project's setting for this card alone.
    # None or empty: as the Settings page says.
    browser: str | None = None  # a key of ``config.BROWSERS``
    device: str | None = None  # a key of ``config.DEVICES``
    user_agent: str = ""  # what the browser says it is
    network: str | None = None  # a key of ``config.NETWORKS``
    # The implicit wait: how long every step waits for its element, in seconds.
    wait: float | None = Field(default=None, gt=0, le=3600)

    @model_validator(mode="before")
    @classmethod
    def _accept_old_headed_key(cls, data: Any) -> Any:
        """Read cards written when the field was called ``headed``."""
        if isinstance(data, dict) and "headed" in data:
            data = dict(data)
            headed = data.pop("headed")
            data.setdefault("headless", not headed)
        return data


class AppConfig(_Model):
    """The app a card tests on a phone, a tablet or an emulator."""

    # What the device knows the app by: its package name on Android and its
    # bundle id on iOS, such as ``com.example.shop``.
    id: str = ""
    # An app file to install before the run, as a path from the project's
    # folder: an ``.apk`` on Android; an ``.app`` folder, or a ``.zip`` or
    # ``.ipa`` of one, on iOS. Empty: the app is on the device already.
    file: str = ""
    # True: the app's own data is cleared before the run, so it starts as it
    # does after it was installed: signed out, with nothing remembered.
    clear: bool = False
    # The device to run on: on Android its serial number as ``adb devices``
    # lists it, on iOS the id of a simulator or an iPhone. Empty: as the
    # Settings page says, or the one that is connected or running.
    device: str = ""


class AccessibilityWatch(_Model):
    """Scan the pages a card visits for accessibility problems while it runs.

    The scans come on top of the card's steps and need no step of their own.
    Each problem is reported once per run, however often its page is seen.
    """

    standard: str = DEFAULT_STANDARD
    fail_on: Impact = Impact.MINOR
    # True: problems are listed in the report but never fail the run.
    report_only: bool = False
    # "pages": scan when the page is another one, told by its address, title
    # or headings. "steps": also scan after every step that does something,
    # which catches dialogs and other changes on the same page, and takes longer.
    scan: Literal["pages", "steps"] = "pages"
    disabled_rules: list[str] = Field(default_factory=list)

    @field_validator("standard")
    @classmethod
    def _known_standard(cls, value: str) -> str:
        if value not in STANDARDS:
            raise ValueError(f"unknown standard; use one of: {', '.join(STANDARDS)}")
        return value


class LocalizationLevel(StrEnum):
    """The kinds of localization problem, from a missing translation to a format."""

    UNTRANSLATED = "untranslated"  # text still in the first language, or a raw key
    CONTENT = "content"  # the text is there but broken: a placeholder, cut off, ...
    FORMAT = "format"  # a date, time or number not written the language's way


_LANGUAGE_CODE = re.compile(r"^[A-Za-z]{2,3}(?:[-_][A-Za-z0-9]{2,8})*$")


class Language(_Model):
    """One language a card is checked in."""

    # The language as browsers know it, such as ``de-DE``. It becomes the
    # browser's own language and says how dates and numbers should look.
    code: str
    # What the app under test calls this language, such as ``de_DE`` or
    # ``german``, where that differs from the code. It is the value given to
    # the app's language setting, and ``{{language_key}}`` in a step.
    key: str = ""

    @field_validator("code")
    @classmethod
    def _valid_code(cls, value: str) -> str:
        clean = value.strip().replace("_", "-")
        if not _LANGUAGE_CODE.match(clean):
            raise ValueError("a language code looks like 'de' or 'de-DE'")
        return clean

    @property
    def name(self) -> str:
        """The app's own name for the language; its code when none is given."""
        return self.key.strip() or self.code

    @property
    def base(self) -> str:
        """The language without its region: ``de`` for ``de-DE``."""
        return self.code.split("-")[0].lower()


class Localization(_Model):
    """Run a card once per language and check every page for localization problems.

    The first language is the one the others are compared with: a text that
    reads the same there and in another language counts as not translated.
    """

    languages: list[Language] = Field(min_length=1)
    # How the app is put into a language, on top of the browser's own language:
    # "browser" (nothing more), a "storage" key, a "cookie" or a "query"
    # parameter, each named by ``name`` and given the language's key.
    switch: Literal["browser", "storage", "cookie", "query"] = "browser"
    name: str = ""
    # For "storage": True when the app keeps the value as JSON text, in quotes
    # (``"de_DE"``), as apps built on a state store do. A value written
    # without the quotes is then not read by the app at all.
    quoted: bool = False
    check: list[LocalizationLevel] = Field(
        default_factory=lambda: list(LocalizationLevel)
    )
    # True: problems are listed in the report but never fail the run.
    report_only: bool = False
    # Texts that are right to read the same in every language, such as a brand.
    ignore: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _switch_is_named(self) -> "Localization":
        if self.switch != "browser" and not self.name.strip():
            raise ValueError(f"switch '{self.switch}' needs a 'name'")
        codes = [language.code.lower() for language in self.languages]
        if len(set(codes)) != len(codes):
            raise ValueError("every language can be listed only once")
        return self


# Names a step can use for the language a card is running in.
LANGUAGE_COLUMNS: tuple[str, ...] = ("language", "language_key")


class CardKind(StrEnum):
    """How a card is written."""

    STEPS = "steps"  # the author writes typed steps, one per line
    FREE = "free"  # the author writes a description; Claude works out the steps


class Card(_Model):
    """A test case: an ordered list of steps.

    On a free card the steps are generated from ``description`` and
    ``generated_from`` remembers which description they belong to.
    """

    id: str = ""  # the file name without ".card.yaml"; not stored in the file
    name: str
    # What the card tests. It says where the card is listed, and what its
    # steps run on unless a step names another platform.
    platform: Platform = Platform.WEB
    kind: CardKind = CardKind.STEPS
    description: str = ""
    tags: list[str] = Field(default_factory=list)
    group: str = ""  # the tab of the board this card is filed under, if any
    start_url: str = ""
    session: SessionConfig = Field(default_factory=SessionConfig)
    # The app the card tests, for a card with steps on a device.
    app: AppConfig | None = None
    # Set: every run of this card also scans its pages for accessibility problems.
    accessibility: AccessibilityWatch | None = None
    # Set: the card runs once per language and its pages are checked in each.
    localization: Localization | None = None
    # Set: the card can be run as a load test, by many virtual users at once.
    load: LoadProfile | None = None
    # Secrets the steps use as ``{{name}}``: the name, and the environment
    # variable its value is read from when the card runs. Only these names are
    # kept here, never a value.
    secrets: dict[str, str] = Field(default_factory=dict)
    # Values read the same way that are no secrets, such as the address of the
    # app in the environment a run uses: a name, and the key it is read from.
    variables: dict[str, str] = Field(default_factory=dict)
    generated_from: str | None = None
    # Rows of values for the {{column}} placeholders: the card runs once per row.
    data: list[dict[str, str]] = Field(default_factory=list)
    steps: list[Step] = Field(default_factory=list)

    @model_validator(mode="after")
    def _secrets_are_named(self) -> "Card":
        for name in self.variables:
            if name in self.secrets:
                raise ValueError(f"'{name}' is both a secret and a variable")
        for name, variable in self.outside().items():
            if not _NAME.match(name):
                raise ValueError(f"the name '{name}' must be letters, digits and _")
            if not _NAME.match(variable):
                raise ValueError(
                    f"'{variable}' is not the name of an environment variable"
                )
            if name in LANGUAGE_COLUMNS:
                raise ValueError(f"'{name}' is taken: it stands for the run's language")
        return self

    def platform_of(self, step: Step) -> Platform:
        """What a step of this card runs on.

        A request and a check on its answer run on the API in any card. Every
        other step runs on the platform it names, or else on the card's own.
        """
        if step.is_api():
            return Platform.API
        return step.platform or self.platform

    def needs_ai(self, step: Step) -> bool:
        """True when compiling a step of this card would call Claude.

        Only a step on a screen is compiled by Claude, in a browser or in an
        app: a step on the API is written out in its options.
        """
        return self.platform_of(step) in SCREENS and step.needs_ai()

    def platforms(self) -> list[Platform]:
        """Every platform the card touches, its own first."""
        found = dict.fromkeys([self.platform, *map(self.platform_of, self.steps)])
        return list(found)

    def uses_browser(self) -> bool:
        """True when the card, or a step of it, runs in a browser. A card
        that only calls an API needs none, and none of a browser's settings."""
        return Platform.WEB in self.platforms()

    def uses_device(self) -> bool:
        """True when the card, or a step of it, runs in an app on a device.

        Only a platform that is built counts: a step of one that is not does
        not run, and needs no device.
        """
        return any(
            platform in DEVICES and is_available(platform)
            for platform in self.platforms()
        )

    def device_platforms(self) -> list[Platform]:
        """The platforms of the card that run in an app on a device, and are built."""
        return [
            platform
            for platform in self.platforms()
            if platform in DEVICES and is_available(platform)
        ]

    def kept(self) -> list[str]:
        """Every name a step of the card keeps a value under. Like a secret,
        such a name is filled in by the run and is no column of the data rows."""
        return list(dict.fromkeys(name for step in self.steps for name in step.keeps()))

    def outside(self) -> dict[str, str]:
        """What the card takes from outside itself: its variables and secrets,
        each name with the key its value is read from."""
        return {**self.variables, **self.secrets}

    def texts(self) -> list[str]:
        """Every text of the card that may hold a ``{{column}}`` placeholder."""
        found = [self.description, self.start_url]
        for step in self.steps:
            found += [step.text, json.dumps(step.options)]
        return found

    def description_hash(self) -> str:
        """Hash of what a free card's steps are generated from."""
        raw = json.dumps([self.description.strip(), self.start_url.strip()])
        return hashlib.sha1(raw.encode(), usedforsecurity=False).hexdigest()[:12]

    def plan_stale(self) -> bool:
        """True for a free card whose description has no up-to-date steps yet."""
        if self.kind is not CardKind.FREE:
            return False
        return self.generated_from != self.description_hash()

    def ai_steps_pending(self) -> int:
        """How many steps would call Claude on the next compile.

        A free card with a new description counts as one: its steps are unknown
        until Claude has worked through it.
        """
        if self.plan_stale():
            return 1
        return sum(1 for step in self.steps if step.is_stale() and self.needs_ai(step))
