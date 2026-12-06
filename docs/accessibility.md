# Accessibility

Part of the [Sentinel documentation](../README.md#documentation).

Accessibility is checked with [axe-core](https://github.com/dequelabs/axe-core),
which runs inside the page and needs no AI.

## Levels

WCAG has three levels, and each includes the ones below it: **A** (the
minimum), **AA** (what most laws and contracts ask for) and **AAA** (the
strictest). It also has versions, each of which keeps the rules of the ones
before. Every combination can be chosen:

| | A | AA | AAA |
|---|---|---|---|
| WCAG 2.0 | `wcag2a` | `wcag2aa` | `wcag2aaa` |
| WCAG 2.1 | `wcag21a` | `wcag21aa` (default) | `wcag21aaa` |
| WCAG 2.2 | `wcag22a` | `wcag22aa` | `wcag22aaa` |

`best-practice` runs axe-core's advice that is not part of WCAG.

A scan finds only what a tool can find. axe-core 4.12, the version bundled
today, has about 60 rules for level A, 7 for AA and 3 for AAA, so a passed AAA
scan covers a small part of what AAA asks for. It has no rules of its own for
2.2 A, whose scan is therefore the same as 2.1 A.

## An accessibility step

An Accessibility step scans the page at that point of the card. The wording
sets the standard and the severity that fails the step (`minor`, `moderate`,
`serious`, `critical`): `page meets WCAG 2.2 AAA`, `no serious accessibility
problems`. A missing version means 2.1 and a missing level means AA. In the web
app the step's **Details** have a select for the standard and one for what
fails. Options give finer control:

```yaml
- type: accessibility
  text: the checkout form is accessible
  options:
    standard: wcag22aa
    fail_on: serious
    scope: "#checkout"
    disabled_rules: [color-contrast]
```

## Checking while the card runs

A card can also have every run scan the pages it visits, with no step for it.
Switch on **Check accessibility while the card runs** in the card's settings,
or write it in the card file:

```yaml
accessibility:
  standard: wcag21aa      # any standard from the table above
  fail_on: serious        # default: minor, so any problem fails the card
  report_only: false      # true: list the problems, never fail
  scan: pages             # pages: each new page or screen. steps: also after
                          # every step that acts, which finds dialogs and is slower
```

- A page counts as new when its address, its title or its headings changed.
  That is looked at after every step, because the next page often arrives a
  moment after the click, while a check is already waiting for it.
- A problem fails the card, but its steps still run to the end.
- Each problem (one rule broken by one element) is reported once per run, even
  when its page is opened again for every data row.
- In reports the scans appear next to the step they came after, marked with a
  plus sign, and count on the dashboard like any accessibility step.
- The scans run when steps are replayed, not while Claude works out the steps
  of a free card.

To scan with any card without changing it:

```bash
uv run sentinel run my-card --accessibility wcag22aa
uv run pytest cards --sentinel-accessibility wcag21aaa
```

Each violation is reported with its severity, the affected elements and a link
to the fix.

## One page, without a card

**Accessibility**, under **Checks** in the menu, scans one web page without a
card. Type its address, choose the **Browser session** (a clean one, or a
saved profile to reach a page behind a sign-in) and the
**Standard and level**, and press **Check the page**. The page opens in the
browser a card runs in, out of sight unless **Show its window** is on, and its
problems are listed as in a run's report. **Keep as a card** saves the check
as a card with one Navigate step and the scan switched on, to run it again or
in CI.

## The web app itself

Sentinel's own pages are held to what it checks in other sites. A test scans
every page with the same scan a card uses, for WCAG 2.2 at levels A and AA and
for what the scan calls best practice, with the light and the dark side of
the theme, and expects it to find nothing.

- **Keyboard.** Every page can be used without a mouse. The first press of Tab
  shows **Skip to the content**, which jumps past the top bar and the menu.
  What has the focus has a ring round it. A card and a run open from their
  name, which is a link; a row of the Network log opens from its path.
- **The Inspector.** The picture of a page or a screen needs a pointer.
  **Every element** below it lists the same elements, and each row is reached
  with Tab and picked with Enter.
- **Screen readers.** A page says its language, has one main heading, and
  every button that shows only an icon has a name.
- **Colour.** Words keep a contrast of 4.5 to 1 or more on every theme, and a
  result is told by an icon and a word as well as a colour. **Settings ›
  Appearance** has colours for colour-blind people: see
  [Settings](settings.md#appearance).
- **Motion.** A browser that asks for less motion gets pages that do not fade
  in or move.

A scan cannot judge everything: whether a name makes sense, or whether the
order of the Tab key follows the meaning of a page, takes a person.
