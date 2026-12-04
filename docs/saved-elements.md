# Saved elements

Part of the [Sentinel documentation](../README.md#documentation).

A locator lives inside the step that uses it. The same button in ten cards is
ten copies of its locator. A saved element keeps the locator once, under a
name, and steps use it by that name. When the app changes, the element is
changed in one place and every step that names it follows.

An app that exists for the web, Android and iOS has the same element three
times, found a different way on each. A saved element holds a locator for
each platform, or a common one for all of them.

## The library

**Locators › Saved elements** lists the library. **All**, **Common**, **Web**,
**Android** and **iOS** show the elements that have a locator there, and the
search looks in names, in what an element is, and in the locators.

- **Add an element** asks for a name, what the element is, and its locators
  for each place: one a line, written as `{strategy: test_id, value: search}`.
  The first is tried first, the others when it finds nothing.
- **Common** serves every platform that has no locator of its own. A
  platform's own locator goes before the common one.
- The buttons of a row copy `element: its_name` for the options of a step,
  change the element, and remove it. A row says how many steps use it; the
  name of an element that is used cannot be changed.

On the [Inspector](inspector.md), **Save as an element** saves a picked
element with the locators the Inspector found: for the platform it was picked
on, or as common. Common keeps only what means the same everywhere (an id, a
label, a role, a text, a placeholder), since a path through one platform's
screen finds nothing on another. Saving under a name that exists adds that
place to the element.

## In a card

A step names the element in its options:

```yaml
- type: action
  text: search for blue
  options: {verb: fill, value: blue, element: search_field}
- type: action
  text: press search
  options: {element: search_button}
- type: assert
  text: the status says 3 records
  options: {check: text, expected: 3 records, element: status}
```

Such a step never uses Claude. The same steps run in a web card, an Android
card and an iOS card: each finds the element by the locator of its platform.

- The locators are read from the library **each time the step runs**, so a
  change in the library needs no card to be edited or compiled again.
- A step that names an element that is not saved, or one with no locator for
  its platform and no common one, fails with a line that says so.
  `sentinel check` says the same before a run.
- A step that names an element is not repaired by itself when its locators
  stop matching: change the element in the library.

## The file

The library is one file among the cards, `cards/elements.yaml`, so it is
committed and shared as the cards are. It can be edited by hand:

```yaml
search_button:
  about: The button that starts a search
  common:
  - {strategy: test_id, value: search_button}

search_field:
  web:
  - {strategy: role, value: searchbox, name: Search records}
  - {strategy: css, value: '#q'}
  android:
  - {strategy: test_id, value: search}
  ios:
  - {strategy: test_id, value: search}
```

A place takes one locator or a list. A personal card under `cards/local`
reads the same file.

Tried here with the demo site and the Record Shop demo app: elements added on
the page, a web card that names them run with no AI, and one set of steps run
on the stand-ins of an Android device and an iPhone from one library.
