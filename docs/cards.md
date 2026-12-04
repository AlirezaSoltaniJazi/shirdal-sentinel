# Cards

Part of the [Sentinel documentation](../README.md#documentation).

## Card types

When you create a card you choose how to write it.

**Steps.** The card described above: you write one step per line and pick its
type. It gives the most control and uses the fewest tokens.

**Free description.** You write the test in your own words:

```yaml
name: 'Example: Record shop, free description'
kind: free
start_url: http://127.0.0.1:8765
description: |
  Search for Box. The top 5 record titles should contain "box".
  Then show only records that are in stock and check that 5 records are listed.
```

On **Compile & run**, Claude works through the description on the real page, one
instruction at a time. Each instruction is verified, executed and saved as an
ordinary compiled step, so later runs replay it with no AI. Things to know:

- It costs more to compile than a step card: one Claude call per generated
  step, each carrying the whole description. The demo card above took seven
  steps and about $0.20 once.
- A check that fails is recorded and the rest of the description still runs, so
  the saved steps cover the whole description.
- If an action fails, or Claude cannot continue, the card stays uncompiled and
  the next compile starts again from the description.
- Editing the description (or the start URL) makes the steps stale; they are
  worked out again on the next compile.
- The steps are read-only. **Convert to a step card** in the card menu hands
  them over for editing by hand.
- Be exact about values and elements. "Check the results look right" gives
  Claude nothing to assert.

## Permanent and personal cards, groups and favourites

**A new card is personal.** It is saved in `cards/local/`, a folder git never
sees, so it exists on your computer only. Each person can keep their own cards
without committing them.

**A permanent card is for everyone.** Turn on **Permanent card** when you create
a card, or later in its **Card settings**. Sentinel moves the file to `cards/`,
the folder you commit. Turn the switch off and the file goes back to
`cards/local/`. The card keeps its id, so its address and run history stay the
same. The example cards that come with Sentinel are permanent.

| | Folder | Committed |
|---|---|---|
| Personal card (default) | `cards/local/` | No |
| Permanent card | `cards/` | Yes |

A permanent card is part of your next commit. Check first that it holds no
password or private data: `uv run sentinel check` warns about steps that may
type a secret. Keep passwords out of the file with the card's **Secrets**: see
[Secrets and variables](secrets-and-variables.md#secrets-and-variables).

**Groups.** Give a card a **Group** in its settings. The board then shows a tab
for that group after **All**. A tab exists as long as a card is in the group.
The group is saved in the card file, so a permanent card brings its group along.

**The three-dot menu.** Every card on the board has one. From it you can add the
card to a group, remove it from its group, add or remove tags, and delete the
card, without opening it.

**Favourites.** Click the star on a card. Your favourites get their own tab.
They are saved in `.sentinel/favorites.json`, so they are yours alone.

**Search, sort and filter.** Above the cards of a tab there is a search box, a
sort order and rows of chips. The cards can be sorted by name, date created,
latest run, result, run time or number of steps. The button next to it says
which way they run, such as "Newest first", and a click turns the order round. Chips filter by the result of the latest
run, by tag, and by what a card is: permanent or personal, a free description,
needing a compile, having data rows, or checking accessibility. Result chips
and tag chips widen the choice (failed or stopped); the other chips narrow it.
Each chip shows how many cards of the tab are behind it. Your choice is kept
in the browser. "Date created" goes by when the card file was made.

Both folders can be changed in `pyproject.toml`:

```toml
[tool.sentinel]
cards_dir = "cards"              # permanent cards
local_cards_dir = "cards/local"  # personal cards
```

`uv run pytest cards` and `uv run sentinel run` run the cards of both folders.
On CI only the permanent cards exist.

## Data rows: one card, many values

Give a card a small table and it runs once for every row. Write the column
names as `{{column}}` placeholders where the values belong, in the description
of a free card or in the steps of a step card. As soon as a card uses a
placeholder, a **Data rows** table appears on its page with one column per
placeholder. Type the rows in, or use **Import CSV**: the file needs the column
names on its first line (commas, semicolons or tabs between values), and a
column matches a placeholder when the names agree apart from case, spaces and
punctuation, so `Music Genre` fills `{{music_genre}}`. Columns the card does
not use are left out, and entirely empty rows are dropped when the card is
saved.

```yaml
description: |-
  Open https://shop.example/window
  Click "New window item", type {{code}} into the Product field,
  select the record with the same code and click Save.
  Check that the message says: Saved {{code}}
data:
- {code: R-1002}
- {code: R-1005}
```

- **Cost:** Claude compiles the card with the first row only. The row's values
  are then swapped back for the placeholders, so every other row replays
  without AI.
- **Rows are independent:** a row that fails does not stop the rows after it.
  The run page and the pytest report group the steps by row.
- **No guessing:** an element that is only identified by a row's value, such as
  the matching entry of a lookup list, is found by that value alone. If the
  value matches nothing, or several entries, the step fails instead of acting
  on another entry.
- **Limits:** values shorter than 3 characters are not swapped back, and cards
  with data rows do not propose locator repairs.

### Filling in forms from data rows

A card that fills in a form usually has one column per field, and not every
row has something for every field.

- **A blank cell leaves the field alone.** Every step that uses that column is
  left out for that row and reported as "Left out". A step can name a column
  only in its wording ("open the {{country}} row") to tie it to that cell.
- **`<empty>` clears the field.** Use it in a cell when the value should be
  removed, not skipped. It works for text fields.
- **Dropdowns** are set with one `select` step, whether the page uses a real
  select or a button that opens a list of options. The option must have
  exactly the given label; if it is not offered, the step fails.
- **Checkboxes and switches** are set with `check` and a value: `Yes` ticks,
  `No` unticks, whatever the state was before.
- **Many columns:** write a step card with one step per field. Each step is
  compiled with its own column only, so "Box" as a unit never rewrites the
  field name "Pieces per Box".

```yaml
- type: action
  text: choose {{unit}} in the Units of Measure dropdown
  options:
    verb: select
    value: '{{unit}}'
    locator: {strategy: role, value: combobox, name: Units of Measure}
- type: action
  text: set the Open for Orders switch to {{orders}}
  options:
    verb: check
    value: '{{orders}}'
    locator: {strategy: role, value: switch, name: Open for Orders}
```

Steps written with a locator like these need no AI at all.

## Running cards

```bash
uv run pytest cards                         # replay everything, no AI
uv run pytest cards -m "smoke and not external"   # card tags are pytest markers
uv run pytest cards -m "not android and not ios"   # leave out the cards that need a device
uv run pytest cards --sentinel-compile      # let Claude compile new or edited steps
uv run pytest cards --sentinel-heal         # let Claude repair broken locators
uv run pytest cards --sentinel-headless     # hide the browser for every card
uv run pytest cards --sentinel-headed       # show it for every card
uv run pytest cards --sentinel-browser firefox    # another browser for this session
uv run pytest cards --sentinel-device iphone-15   # another device for this session
uv run pytest cards/prices.card.yaml --sentinel-from-row 61   # start at data row 61
uv run pytest cards/prices.card.yaml --sentinel-rows 13,130   # only these data rows
uv run pytest cards --sentinel-accessibility wcag22aa   # also scan every page
uv run sentinel run record-shop-demo        # same thing, by card id
```

A step that is new or edited fails with "needs compiling" unless
`--sentinel-compile` is given, so a CI run can never spend tokens by accident.
The terminal summary shows the tokens and cost of every session.

### Pausing and stopping a run

While a card runs in the web app, its status line has **Pause** and **Stop**.
Both take effect before the next step, so the step in progress always
finishes first.

- **Pause** holds the run with the browser open; **Continue** goes on with the
  next step.
- **Stop** ends the run. The run still gets its report, marked *Stopped*, and
  the browser closes in the normal way, so a saved profile keeps its login.
- After stopping a card with data rows, **Continue from row N** starts a new
  run at the row that was interrupted. The ⋮ menu has **Run from a chosen
  row…** for starting anywhere.
- When rows failed, **Run the N failed rows again** replays just those rows.
  The ⋮ menu has the same action, taken from the card's latest run.

What a run saves, and when:

| What | When |
|---|---|
| Files written by extract steps | at once, step by step, into `.sentinel/exports/<card-id>/` and the run folder |
| Steps Claude compiled | when the row they were compiled on is done |
| Screenshots | at once |
| The run report (Runs page) | when the run ends or is stopped |

So stopping never loses files that were already saved. Only a run that is
killed from outside (the process ends, the computer sleeps) loses its report;
its files stay.

## Search and filters

**Search** in the top bar looks through cards (name, group, tags, description,
step texts), the sections of the guide, the pages of the app and the saved
profiles. Enter opens the first thing found.

The Runs page filters by card, result, period, and by runs that were repaired,
used Claude, have a video or ran in several languages. The Locators page
filters by card, step, page or locator, and by status. The Dashboard can be
narrowed to a group, to tags or to cards by name. The Profiles page filters by
name, start page, and whether a card uses the profile.

## Dashboard

The Dashboard page summarises the last 7, 30 or 90 days: number of runs, pass
rate against the previous period, average run time, Claude spend, runs per day
by result, a health table per card (pass rate, Claude spend, recent results, a
*Flaky* mark when results keep flipping), the steps that stop runs most often,
and the accessibility rules broken most often.

The card table starts with the card that ran last on top. Click a column title
to sort by it, and click it again to turn the order round; the choice is
remembered.

Token use and cost are recorded for every run: on the Runs list, on the run's
page (per step that was compiled), in the card's status bar after a run, and in
pytest's terminal summary. A replay shows no cost because it calls no AI.
