"""Prompts and answer schemas, one small pair per step type."""

from typing import Any

from sentinel.engine.driver import PageSnapshot
from sentinel.models import Check, Match, Strategy, Verb

SYSTEM_PROMPT = """\
You compile one step of a web UI test into a structured instruction.

You get the step, written by a tester in plain language, and an outline of the \
page as it is right now. Each outline line is one visible element:
  ref tag[role=...] "name or text" #id testid=... other attributes
Indentation shows nesting. "bg-image" marks an element with a CSS background image.
A long table lists its first rows cell by cell, then rows as single `row` lines, \
then "… N more rows not listed"; those rows exist and an extract still reads them.
Lines nested under an `iframe` line are the embedded page inside it; pick them \
by ref like any other element.
The page can also be a screen of a mobile app. Its lines read
  ref kind "name or text" id=... other attributes
where kind is what the view is: button, textbox, text, switch, checkbox, img. \
Treat it as a page: click taps, fill types into a field. A `locator` for a group \
of views uses the strategy test_id with the id, or text, label or role; never css.

Rules:
- Pick elements only from the outline, by their ref (for example "e12").
- Use `ref` when the step is about one specific element.
- Use `locator` only when the step is about a group of similar elements \
(for example "all result titles"). Make it match exactly that group.
- Put literal text from the step in `value` / `expected` without quotes.
- A name in double braces, such as {{password}}, stands for a value that is \
filled in later. Copy it into `value` / `expected` exactly as it is, braces included.
- One step is one instruction. If the step needs several, or cannot be done on \
this page, explain briefly in `error` and leave the rest at harmless defaults.
- Otherwise set `error` to null.
"""

_NULLABLE_STRING = {"type": ["string", "null"]}

ACTION_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "error": _NULLABLE_STRING,
        "verb": {"type": "string", "enum": [verb.value for verb in Verb]},
        "ref": _NULLABLE_STRING,
        "in_row": _NULLABLE_STRING,
        "value": _NULLABLE_STRING,
        "submit": {"type": "boolean"},
        "description": {"type": "string"},
    },
    "required": ["error", "verb", "ref", "in_row", "value", "submit", "description"],
}

_GROUP_LOCATOR = {
    "anyOf": [
        {"type": "null"},
        {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "strategy": {
                    "type": "string",
                    "enum": [strategy.value for strategy in Strategy],
                },
                "value": {"type": "string"},
                "name": _NULLABLE_STRING,
                "level": {"type": ["integer", "null"]},
            },
            "required": ["strategy", "value", "name", "level"],
        },
    ]
}

ASSERT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "error": _NULLABLE_STRING,
        "check": {"type": "string", "enum": [check.value for check in Check]},
        "ref": _NULLABLE_STRING,
        "in_row": _NULLABLE_STRING,
        "locator": _GROUP_LOCATOR,
        "expected": _NULLABLE_STRING,
        "name": _NULLABLE_STRING,
        "match": {"type": "string", "enum": [match.value for match in Match]},
        "first": {"type": ["integer", "null"]},
        "ignore_case": {"type": "boolean"},
        "negate": {"type": "boolean"},
        "description": {"type": "string"},
    },
    "required": [
        "error",
        "check",
        "ref",
        "in_row",
        "locator",
        "expected",
        "name",
        "match",
        "first",
        "ignore_case",
        "negate",
        "description",
    ],
}

EXTRACT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "error": _NULLABLE_STRING,
        "ref": _NULLABLE_STRING,
        "what": {"type": "string", "enum": ["rows", "fields"]},
        "columns": {"type": "array", "items": {"type": "string"}},
        "file": _NULLABLE_STRING,
        "next_ref": _NULLABLE_STRING,
        "description": {"type": "string"},
    },
    "required": [
        "error",
        "ref",
        "what",
        "columns",
        "file",
        "next_ref",
        "description",
    ],
}

_EXTRACT_GUIDE = """\
Extract saves data from the page to a file. `what` says which kind:
- rows: the rows of one table, grid or list. `ref` is the table, grid or list \
itself, not one of its rows or cells.
- fields: the fields of a form or record page, one line per field with its label \
and current value. `ref` is the form, or the section or page area that holds \
the fields. Use it when the step asks for the values or details of one record.
- `columns`: the column headers (rows) or field labels (fields) to keep, in the \
order asked for, spelled as on the page. Empty means all of them.
- `file`: the file name. The extension picks the format: .txt (default), .csv, \
.tsv or .json. Use the name the step gives, otherwise a short one that says \
what the rows are.
- `next_ref`: the "next page" control of that table when it shows its rows in \
pages; otherwise null. Rows that only appear on scrolling are read automatically.
`description`: two to five words naming the table."""

_ACTION_GUIDE = """\
Verbs:
- click, double_click, hover, focus, scroll_to: need `ref`. scroll_to without a \
ref takes `value` "top" or "bottom": the top or the end of the page.
- fill: type `value` into a field (`ref`). Set `submit` to true when the step \
implies sending it. "search X", "search for X" and "look up X" all mean: fill the \
search field with X and submit, even when X looks like the name of something on the page.
- type: press the keys of `value` one by one, starting in a field (`ref`). Only for \
a value split over several one-character boxes, such as a verification code: give \
the first box. For an ordinary field use fill.
- clear: empty a field (`ref`).
- press: press the key named in `value` (for example Enter, Escape, Tab); `ref` is optional.
- wait: pause for the number of seconds in `value` (for example 10); no ref. Only \
when the step says to wait a given time.
- wait_until: wait until an element (`ref`) is what `value` says: visible, hidden, \
enabled or disabled. For a step such as "wait until the spinner is gone" (hidden).
- reload: load the page again; no ref. hard_reload: the same without the \
browser's cache, when the step says hard refresh or without cache.
- clear_cookies: forget every cookie, or only the one named in `value`; no ref.
- network: change the connection to `value`: strong, medium, weak or offline; no ref.
- swipe: on a touch screen, drag a finger in the direction in `value`: up, down, \
left or right. Up shows what is further down. `ref` is optional: a list to swipe \
inside. long_press: hold a finger on an element (`ref`). Only in a mobile app. \
There, press with `value` back goes back one screen.
- set_cookie, set_storage, set_session_storage, set_header: hand the browser a \
value, written name=value in `value` (for example session={{token}}); no ref. \
Only when the step says to set a cookie, a storage entry or a header.
- select: choose the option labelled `value` in a dropdown (`ref`). It works \
for a real select and for a button or combobox that opens a list of options: \
one select, not a click on the dropdown and another on the option.
- check, uncheck: a checkbox, radio button or switch (`ref`). When the step \
gives the state as a value (Yes or No, on or off), use check and put that value \
in `value`: Yes ticks it, No unticks it.
`in_row`: when the element is one of several alike in the rows of a table, grid \
or list (a link, button or cell that every row has), the text that picks out its \
row, exactly as that row shows it: for example a product number, or Germany. \
Otherwise null. The same field exists for checks.
`description`: two to five words naming the element."""

_ASSERT_GUIDE = """\
Checks:
- visible, hidden, enabled, disabled, checked, unchecked, focused: state of one element (`ref`).
- text: the text of one element (`ref`) compared with `expected`.
- each_text: every element of a group (`locator`) compared with `expected`; \
`first` = N limits it to the first N.
- count: how many elements a group (`locator`) has, compared with the number in \
`expected` (match: equals, at_least or at_most).
- attribute: HTML attribute `name` of one element compared with `expected`.
- css: computed CSS property `name` of one element compared with `expected`.
- background_image: one element (`ref`) has a CSS background image.
- value: the current value of a form field (`ref`) compared with `expected`.
- url, title: the page URL or title compared with `expected`; no ref.
`match`: contains (default), equals, regex, starts_with, ends_with, at_least, at_most.
`ignore_case`: true unless the step insists on exact case. `negate`: true for "should not".
Group `locator` strategies: role (value = ARIA role, optional `name`, `level` for \
headings), css, text, test_id, xpath. Prefer role, then css.
For an element that is expected to be absent or hidden and is not in the outline, \
give a `locator` for it instead of a ref.
`description`: two to five words naming the element or group."""


def _page_block(snapshot: PageSnapshot) -> str:
    return (
        f"Page: {snapshot.url}\nTitle: {snapshot.title}\n"
        f"Outline:\n{snapshot.text or '(the page has no visible elements)'}"
    )


def action_prompt(text: str, snapshot: PageSnapshot, feedback: str = "") -> str:
    """Prompt for compiling an action step."""
    return _join(
        f"Step (action): {text}", _ACTION_GUIDE, _page_block(snapshot), feedback
    )


def assert_prompt(text: str, snapshot: PageSnapshot, feedback: str = "") -> str:
    """Prompt for compiling an assertion step."""
    return _join(
        f"Step (assert): {text}", _ASSERT_GUIDE, _page_block(snapshot), feedback
    )


def extract_prompt(text: str, snapshot: PageSnapshot, feedback: str = "") -> str:
    """Prompt for compiling an extract step."""
    return _join(
        f"Step (extract): {text}", _EXTRACT_GUIDE, _page_block(snapshot), feedback
    )


def _join(*blocks: str) -> str:
    return "\n\n".join(block for block in blocks if block)


def feedback_block(problem: str) -> str:
    """Appended to a retry so Claude can correct a rejected answer."""
    return (
        "Your previous answer was checked against the live page and rejected: "
        f"{problem}\nGive a corrected answer."
    )


EXPLORE_KINDS: tuple[str, ...] = (
    "navigate",
    "action",
    "assert",
    "extract",
    "accessibility",
    "done",
    "fail",
)

EXPLORE_SYSTEM_PROMPT = """\
You carry out a tester's description of a web UI test, one instruction at a time.

Each turn you get the description, the instructions already carried out with \
their results, and an outline of the page as it is right now. Each outline line \
is one visible element:
  ref tag[role=...] "name or text" #id testid=... other attributes
Indentation shows nesting. "bg-image" marks an element with a CSS background image.
A long table lists its first rows cell by cell, then rows as single `row` lines, \
then "… N more rows not listed"; those rows exist and an extract still reads them.
Lines nested under an `iframe` line are the embedded page inside it; pick them \
by ref like any other element.

Reply with the single next instruction. `kind` is one of:
- navigate: open the address in `url`.
- action: do one thing to the page (see Verbs).
- assert: check one thing the description asks to be verified (see Checks).
- extract: save the rows of a table, grid or list to a file (see Extract). Use it \
when the description asks to fetch, collect, export or save data from the page.
- accessibility: scan the page with axe-core. Name the standard or severity in \
`text` when the description gives one.
- done: every part of the description has been carried out and checked.
- fail: the description cannot be continued from this page; say why in `error`.

Rules:
- Follow the description in order. Do everything it asks and nothing it does not ask.
- Every check the description asks for becomes its own assert or accessibility \
instruction, even when it is obviously true or obviously false on this page. A \
check that failed is already recorded: do not repeat it, go on with the rest.
- If something unrelated blocks the page, such as a cookie banner, deal with it first.
- Pick elements only from the outline, by their ref (for example "e12"). Use \
`locator` only for a group of similar elements, and make it match exactly that group.
- Put literal text from the description in `value` / `expected` without quotes.
- A name in double braces, such as {{password}}, stands for a value that is \
filled in later. Copy it into `value` / `expected` exactly as it is, braces included.
- `text`: the instruction as a tester would write it on a line of its own, complete \
enough to be understood without the description, for example "type Box into the \
search field and press Enter".
- Fill only the fields the kind needs. Set the others to null, or false for booleans.
"""

_NULLABLE_INTEGER = {"type": ["integer", "null"]}


def _nullable_enum(values: list[str]) -> dict[str, Any]:
    return {"type": ["string", "null"], "enum": [*values, None]}


EXPLORE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "kind": {"type": "string", "enum": list(EXPLORE_KINDS)},
        "text": {"type": "string"},
        "error": _NULLABLE_STRING,
        "url": _NULLABLE_STRING,
        "verb": _nullable_enum([verb.value for verb in Verb]),
        "ref": _NULLABLE_STRING,
        "in_row": _NULLABLE_STRING,
        "value": _NULLABLE_STRING,
        "submit": {"type": "boolean"},
        "check": _nullable_enum([check.value for check in Check]),
        "locator": _GROUP_LOCATOR,
        "expected": _NULLABLE_STRING,
        "name": _NULLABLE_STRING,
        "match": _nullable_enum([match.value for match in Match]),
        "first": _NULLABLE_INTEGER,
        "ignore_case": {"type": "boolean"},
        "negate": {"type": "boolean"},
        "what": _nullable_enum(["rows", "fields"]),
        "columns": {"type": ["array", "null"], "items": {"type": "string"}},
        "file": _NULLABLE_STRING,
        "next_ref": _NULLABLE_STRING,
        "description": {"type": "string"},
    },
    "required": [
        "kind",
        "text",
        "error",
        "url",
        "verb",
        "ref",
        "in_row",
        "value",
        "submit",
        "check",
        "locator",
        "expected",
        "name",
        "match",
        "first",
        "ignore_case",
        "negate",
        "what",
        "columns",
        "file",
        "next_ref",
        "description",
    ],
}


def explore_prompt(
    description: str, history: list[str], snapshot: PageSnapshot, feedback: str = ""
) -> str:
    """Prompt for the next instruction of a free card."""
    done = "\n".join(history) if history else "(nothing yet)"
    return _join(
        f"Description:\n{description.strip()}",
        f"Carried out so far:\n{done}",
        _ACTION_GUIDE,
        _ASSERT_GUIDE,
        _EXTRACT_GUIDE,
        _page_block(snapshot),
        feedback,
    )
