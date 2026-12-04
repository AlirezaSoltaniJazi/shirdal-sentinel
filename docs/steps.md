# Steps, locators and checks

Part of the [Sentinel documentation](../README.md#documentation).

## Locator strategies

Claude only points at an element in the outline. Sentinel then builds the
locators itself, trying strategies in this order and keeping only those the live
page confirms match exactly that element:

`role` + name → `label` → `placeholder` → `alt` → `title` → `text` → `test_id` → `css` → `xpath`

The first survivor is the primary locator; up to nine others are stored as
fallbacks, ten in all. CSS and XPath can each contribute several: an id, a
`name` attribute, an `href`, hand-written class names, the element's own text
and its position are all different handles on the same element. You can:

- change the order for the project: `locator_order` under `[tool.sentinel]`;
- pin one strategy for a step: **Details → Locator strategy** in the web app,
  or `options: {strategy: css}` in the card file;
- write the locator yourself and skip Claude entirely:

```yaml
- type: assert
  text: the logo is shown
  options:
    check: visible
    locator: {strategy: css, value: "#logo"}
```

A locator that many steps share is kept once, under a name: see
[Saved elements](saved-elements.md). A step then says `element: its_name`.

Beside `locator`, `fallbacks` takes a list of locators that are tried when the
first finds nothing. The [Inspector](inspector.md) finds an element's locators
for you: press the element on a picture of the page or the screen.

## How fast a step finds its element

A run writes down, for every step that looks for an element, how long it was
until the element was there and which locator found it. **Locators › Speed**
shows it for the latest 300 runs: every step with its usual time (the middle
one of its runs), its slowest, and how many runs the times are from, the
slowest step first. **Web**, **Android** and **iOS** show the steps of one
platform, and the search looks in the card, the step, the locator and the
saved element a step names.

- The time counts from when the step began to look. On a page that is still
  loading it holds the wait for the page, so it says what the step cost the
  run, and a slow step is often a slow page and not a slow locator.
- A step that found its element only through a fallback took at least the two
  seconds the first locator is given: such a step shows on the Repairs tab
  too.
- Only runs in which the step passed are counted. A step that looks for no
  element, such as a key or a request, has no time.

To compare the locators of one element with each other, pick it on the
[Inspector](inspector.md) and press **Time them**.

## Assertions

`visible` `hidden` `enabled` `disabled` `checked` `unchecked` `focused` `text`
`each_text` `count` `attribute` `css` `background_image` `value` `url` `title`

Values are compared with `contains` (default), `equals`, `regex`, `starts_with`,
`ends_with`, `at_least` or `at_most`; `negate` flips any check. Every assertion
retries until it holds or the timeout passes, and a failure reports what was
expected and what was actually on the page.

### Hard and soft checks

A check (an assert or accessibility step) is **hard** by default: when it
fails, the steps after it are skipped. Marked `soft: true`, its failure is
recorded and the run goes on, so one run reports every soft check that fails
and not only the first. The card fails either way.

```yaml
- type: assert
  text: the heading says Orders
  soft: true
  options:
    check: text
    expected: Orders
    locator: {strategy: css, value: h1}
```

In the web app the switch is under the step's **Details**. Keep a check hard
when the rest depends on it (the right page opened, the sign-in worked) and
make it soft when it can be wrong on its own (a label, a heading, a price).
`soft` is not part of what Claude compiled, so changing it never recompiles a
step. Only checks can be soft, and a check that could not run at all (it was
never compiled, say) stops the run even when it is soft.

## Extract: saving a table to a file

An extract step reads every row of a table, an ARIA grid or a list and writes
the columns you name to a file. Claude only picks the table and the columns
once; the reading itself is plain code, so replays cost nothing.

- **Rows:** rows that only appear on scrolling are read by scrolling the table,
  and a "next page" button is followed until it is disabled or adds no rows.
- **Columns:** a name matches a header that equals it, starts with it or
  contains it, so `Product ID` finds `Product ID (Product)`.
- **Format:** the file extension decides: `.txt` (comma-separated lines, the
  default), `.csv`, `.tsv`, `.json` or `.xlsx`. An Excel file gets a bold header
  row that stays in view, a filter on every column, numbers as numbers and web
  addresses as links.
- **Where:** `.sentinel/runs/<run>/<file>` (linked from the run), and the
  latest copy in `.sentinel/exports/<card>/<file>`.

```yaml
- type: extract
  text: save the stock list
  options:
    locator: {strategy: css, value: '#stock'}
    columns: [Code, Title, Price]
    file: stock.csv
```

A step fails when a named column is missing, or when the table has no rows
(set `allow_empty: true` to accept that).

An extract can also save **the fields of a form**: one line per field, with its
label and its current value ("save all fields of the record as
`{{product}}.record.json`"). It reads text boxes, dropdowns, checkboxes and
switches, and on model-driven Power Apps (Dynamics 365) forms also lookups and
read-only values. In a card file this is `what: fields`.

### Search results and other repeated blocks

Search results are usually not a table: every result is a block of its own. With
`what: records` you say which block is one record and where each column's value
sits inside it. This is written by hand; Claude is not involved.

```yaml
- type: extract
  text: save the flats
  options:
    what: records
    locator: {strategy: css, value: '#results'}   # the element around all results
    row: article.result                            # one result
    cells:
      Site: =Demo lets                 # always this text
      Title: a.title                   # text of the first match in the result
      Link: a.title@href               # an attribute; a link comes out in full
      Id: '@data-id'                   # an attribute of the result itself
      Rent: .price || .cost | number   # first place that holds something; the number only
    file: flats.xlsx
```

A list that loads more results as you scroll is scrolled to its end, and a
`next_page` button is followed like for a table. If a pop-up opens over the
results and blocks that button, Escape is pressed and the click tried once more.

A records extract takes four more options:

| Option | What it does |
|---|---|
| `key: Id` | The column that tells results apart. A result that comes up again, for example as a featured copy, is saved once. Without a key, results that read exactly the same are saved once. |
| `drop_if: {Description: 'room to rent'}` | Leaves out results whose column matches the pattern (a regular expression, whatever the case). |
| `at_most: {Rent: 1600}` | Leaves out results whose column holds a larger number. A value that is not a number passes. |
| `append: true` | Adds to the file this run already saved, for a card that searches more than once, such as once per data row. A new run starts a new file. Needs `.xlsx`, `.csv`, `.tsv` or `.json`. |

### Typing key by key

`verb: type` presses the keys of a value one by one, starting in the field you
name. Use it for a value that is split over several one-character boxes, such as
a six-digit verification code: the page moves to the next box after each key,
which a normal `fill` does not trigger.

```yaml
- type: action
  text: type the code {{code}} into the code boxes
  options:
    verb: type
    locator: {strategy: css, value: '#otp-box-0'}
    value: '{{code}}'
```

### Actions on the browser itself

Some actions are not about an element. They need no locator and no AI, and the
card editor offers them as **Ready-made action** under a step's Details:

| Options | What it does |
|---|---|
| `verb: reload` | Refreshes the page (a soft refresh, as F5 does) |
| `verb: hard_reload` | Refreshes it without the browser's cache (a hard refresh) |
| `verb: clear_cookies` | Forgets every cookie; with `value: name`, only that one |
| `verb: network`, `value: offline` | Changes the connection: `strong`, `medium`, `weak` or `offline` |
| `verb: scroll_to`, `value: bottom` | Scrolls to the `top` or `bottom` of the page; with a locator, to that element |
| `verb: wait`, `value: 5` | Waits that many seconds |
| `verb: set_cookie`, `set_storage`, `set_session_storage`, `set_header` | Hands the browser a value an API step kept: see [API cards](api-cards.md#one-card-on-the-api-and-in-the-browser) |

### Waiting

- **Implicit wait.** Every step waits for its element, and every check waits
  to hold, for up to the step timeout: `[tool.sentinel.browser] timeout_ms`
  (10 seconds), or a card's own `session: {wait: 30}` in seconds.
- **Explicit wait.** One step can have its own time: `timeout: 60` on the
  step, in seconds. Use it for the one step that is slow, or to make a check
  give up sooner. It does not recompile a step.
- **Wait until.** An action that waits for an element to be `visible`,
  `hidden`, `enabled` or `disabled`:

  ```yaml
  - type: action
    text: wait until the spinner is gone
    timeout: 45
    options:
      verb: wait_until
      value: hidden
      locator: {strategy: css, value: .spinner}
  ```

  To wait for a text, a number of rows or an address, use an Assert step: it
  already waits until it holds.
- **Fixed wait.** `verb: wait` pauses for a number of seconds. Prefer the
  others: a fixed wait is either too short or wastes time.

### Steps that may have nothing to do

A hand-written action can be marked `optional: true`. When its element is not on
the page after five seconds, the step is left out and the run goes on. Use it for
things that only sometimes show, such as a cookie question:

```yaml
- type: action
  text: choose Reject all if the cookie question shows
  options:
    verb: click
    locator: {strategy: css, value: '#reject-all'}
    optional: true
```

### Skipping work that is already done

A hand-written check can be marked `skip_rest: true`. It then asks whether the
work of this row is already done. When the check holds within five seconds, the
steps after it are skipped for that row and the row counts as skipped, not as
failed; the card still passes. When it does not hold, the run goes on. Use it in
cards that add data, so a second run leaves alone what the first one added:

```yaml
- type: assert
  text: skip the row when the list already has product {{product}}
  options:
    check: visible
    locator: {strategy: css, value: '[role="row"]:has-text("{{product}}")'}
    skip_rest: true
```

Make the check look for the thing itself, not for a sign that it is missing. A
page that is slow or broken then goes on to the next step and fails there,
instead of being taken for work that is done. The card page and the run page say
how many rows were skipped, and "Run the rows that failed last time" leaves
them out.

## Self-healing

When a primary locator stops matching, the fallbacks are tried and the step is
reported as *healed* rather than passing silently. No AI is involved: the
element is on the page, so Sentinel works out a fresh set of locators for it
and saves that as a **proposed** change. The card is not touched.

Proposed changes are listed on the **Locators** page (and by
`uv run sentinel locators`) as a diff: locators added, kept and removed, plus
what changed on the element itself, such as its text or id. **Approve** writes
the new locators into the card; **Reject** keeps the old ones and the same
change is not proposed again.

```bash
uv run sentinel locators                # what is waiting
uv run sentinel locators approve 3      # or: approve all
uv run sentinel locators reject 3
```

Every version of every element is kept in `.sentinel/locators.db`, a small
document store: the page (origin and path), the element (tag, text, id, test id,
classes and so on) and its ranked locators. The card file stays the source of
truth for replays, so CI and teammates need nothing but the cards.

If every locator is dead, the step fails; with `--sentinel-heal` Claude finds
the element again, the step is retried, and it is marked **Review** until
someone approves the new locator.

## Comparing two systems

To check that one system holds the same data as another, and to bring it in
line where it does not:

1. **Read both.** Make two free cards with the same data rows, one per system,
   that open a record and save its fields as `{{product}}.<form>.json`. A row
   whose record does not exist fails.
2. **Compare.** `uv run sentinel compare <trusted-card> <other-card>` compares
   the files of the same name and prints which fields differ and which records
   the other system lacks. It writes `differences.csv`, and under `by-field`
   one small table per field with the columns `product`, `value` (what the
   trusted system has) and `current`. `--ignore "Created On" Owner` leaves
   fields out.
3. **Apply.** For each field that should be fixed, make a card that sets it,
   with `{{product}}` and `{{value}}` in its description, and import that
   field's table as its data rows. Nothing is changed until you run such a
   card, so the differences can be reviewed first.

The comparison is plain file reading: no browser, no AI.
