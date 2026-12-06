# Localization

Part of the [Sentinel documentation](../README.md#documentation).

A card can be run once per language, with every page checked in each one. It
works like the accessibility scans: no step for it, no AI. Switch on **Check
localization** in the card's settings, or write it in the card file:

```yaml
localization:
  languages:            # the first one is what the others are compared with
    - code: en-GB       # how browsers know the language; sets dates and numbers
      key: en           # what the app itself calls it (default: the code)
    - code: de-DE
      key: de
    - code: fr-FR
      key: fr
  switch: storage       # browser (default), storage, cookie or query
  name: i18nextLng      # the storage key, cookie or query parameter
  quoted: false         # storage only. true: the value is kept in quotes ("de")
  check: [untranslated, content, format]   # default: all three
  report_only: false    # true: list the problems, never fail
  ignore: [Acme]        # texts that need no translation
```

Each language runs in a fresh browser whose own language is the code, so
nothing of the language before is left. On top of that, `switch` says where
the app keeps its language:

- `storage`: a value in the browser's localStorage, put there before any script
  of a page runs. Some apps keep it as JSON text, in quotes (`"de_DE"`), and
  ignore a value without them: set `quoted: true` for those.
- `cookie`: a cookie for the site of every Navigate step, set before the page
  is asked for. A site that picks its language on the server, as Django does
  with `django_language`, needs it with the very first request.
- `query`: a parameter added to the address of every Navigate step.

A step can also use `{{language}}` (the code) and `{{language_key}}` (the app's
name for it), for example to choose the language in a menu.

In the web app the languages are added from a list (`sentinel/languages.py`),
or by typing any other code a browser knows. **Value format** writes the app's
value for all of them in one way (`de_DE`, `de` or `de-DE`), and a single value
can be corrected in its box. The first language in the list is the reference.

A check whose expected text is wording, such as `the page says Sign in to your
account`, is written in the first language. In the other languages a check of
an element's text, of every text in a list or of the page title only asks that
there is some text, and its result says what it read. Values, counts,
attributes, addresses, codes and texts that come from a data row are compared
as always. To compare the wording in a language too, give the step that text:

```yaml
- type: assert
  text: the page says Sign in to your account
  options:
    check: text
    expected: Sign in to your account
    expected_in:          # by language code; "de" stands for every German
      de: Melden Sie sich bei Ihrem Konto an
      es: Inicia sesión en tu cuenta
    locator: {strategy: css, value: h1}
```

Mark such wording checks `soft: true`, so that one wrong text in a language
does not skip the checks after it.

A step that finds its element by wording (a role with a name, a label, a
text) cannot find it in another language: such steps need a locator that does
not depend on the language, such as a test id.

After every step that passes, the texts on the page are read: visible text,
and the placeholders, tooltips, image descriptions and screen-reader labels
written in attributes. Three levels of problem are reported:

| Level | Rule | What it finds |
|---|---|---|
| `untranslated` | `same-as-source` | a text that reads the same as in the first language |
| | `translation-key` | a key shown instead of a text: `order.state.label`, `LOGIN_TITLE` |
| `content` | `placeholder` | a placeholder that was not filled in: `{{name}}`, `{0}`, `%s` |
| | `broken-characters` | wrong text encoding: `GrÃ¶ÃŸe`, `�` |
| | `html-as-text` | `&amp;` or `<b>` shown as text |
| | `cut-off` | a button, link, label, heading or column title that does not fit |
| | `page-language` | the page's `lang` attribute names another language |
| `format` | `date-format` | a date in figures with the wrong separator or order |
| | `time-format` | AM or PM where the 24-hour clock is used |
| | `number-format` | the wrong decimal or thousands separator |

How a language writes dates and numbers is asked from the browser (`Intl`,
which carries the Unicode CLDR data), not kept in a table here.

- Each problem is reported once per language. In reports the checks appear
  under a heading per language, next to the step they came after.
- Text inside table cells counts as data and is not compared with the first
  language. Elements marked `translate="no"` are left out altogether.
- Icons drawn by an icon font (Material Symbols, Font Awesome) are written as
  their name, such as `expand_more`: they are left out. A label kept for
  screen readers only is read, but never reported as cut off.
- A text made only of `ignore` terms, numbers, addresses or words shorter than
  three letters is never "not translated".
- A number that can be read two ways (`1.234`) and the international date form
  (`2026-03-07`) are never reported.
- The check finds missing and broken text. It cannot judge whether a
  translation is good.
- With video recording on, the video kept is the one of the last language.

`cards/localization-demo.card.yaml` runs against a demo page whose German
version has one defect of every kind.

## One page, without a card

**Localization**, under **Checks** in the menu, checks one web page without a
card. Choose its **Main language**, the one the page was written in, and one
or more **Target languages**. **Where the app keeps its language** and
**Value format** work as in a card's settings. **Check the page** opens the
page in the main language and then in each target language, each in a fresh
browser, and lists the problems language by language. **Keep as a card** saves
the check as a card with these languages, to run it again or in CI.
