# Android cards

Part of the [Sentinel documentation](../README.md#documentation).

An Android card tests an app on a phone, a tablet or an emulator. It is written
like a web card: the same step types, the same checks, steps in plain words
that Claude compiles once, and replays with no AI.

```yaml
name: Search for a record
platform: android
app:
  id: com.example.shop          # the app's package name
steps:
- type: action
  text: search for blue
- type: assert
  text: the status says 3 records
- type: action
  text: open Blue Train
- type: assert
  text: the add to basket button is enabled
```

In the web app, pick **Android** on the Cards page and press **New card**.

## What it needs

- **A device**: an emulator from Android Studio's Device Manager, or a phone
  with USB debugging switched on. `adb devices` must list it.
- **[Appium](https://appium.io)** with its Android driver:
  `npm install -g appium`, then `appium driver install uiautomator2`. Appium
  needs Java and the Android SDK (`ANDROID_HOME`).

Sentinel talks to Appium itself and adds no Python package for it. When
Appium is not running, a run starts it and stops it again afterwards.
[Setting up a Mac for Android and iOS](setup-mac.md)
goes through installing all of it, step by step.
`uv run sentinel health android` says which of these are in place: see
[Platform health check](setup-mac.md#platform-health-check).

**Settings › Phones, tablets and emulators**, or `pyproject.toml`:

```toml
[tool.sentinel.mobile]
appium_url = "http://127.0.0.1:4723"
start_appium = true     # start Appium for a run when nothing answers there
device = ""             # a serial number from 'adb devices'; empty: the one connected
```

## The app of a card

| `app` | What it is |
|---|---|
| `id` | The app's package name, such as `com.example.shop`. The run opens this app before the first step |
| `file` | An `.apk` file to install first, as a path from the project's folder. Empty: the app is on the device already |
| `clear: true` | The app's data is cleared before the run, so it starts as it does after it was installed |
| `device` | The device to run on, by its serial number. Empty: as the settings say |

## Steps in an app

| Step | In an app |
|---|---|
| Navigate | `open the app` starts the card's app afresh. With a link (`open shop://records/8`) the app opens that link; with a package name (`open com.android.settings`) that app comes to the front |
| Action | `click` taps, `fill` types into a field (and with `submit` presses Enter), `clear`, `check` and `uncheck` for a switch or a box, `select`, `double_click`, `wait`, `wait_until`, and the ones below |
| Assert | `visible`, `hidden`, `enabled`, `disabled`, `checked`, `unchecked`, `focused`, `text`, `each_text`, `count`, `value` and `attribute`. `url` compares `package/activity`, the screen the app is on |

Actions only an app has, also offered as ready-made actions:

| Options | What it does |
|---|---|
| `verb: press`, `value: back` | Presses a key of the device: `back`, `home`, `enter`, `search`, `tab`, `delete`, `menu`, `recents` and the arrows |
| `verb: swipe`, `value: up` | Drags a finger `up`, `down`, `left` or `right`. Up shows what is further down. With a locator, inside that list |
| `verb: long_press` | Holds a finger on an element |

**Scrolling.** An app only holds the part of a long list that is showing. A
step whose element is not on the screen scrolls down, then back up, looking
for it, before it fails. A step marked `optional` and a skip check do not.

## Locators in an app

The same strategies as on a page, read from what Android says about a view:

| Strategy | Matches | Example |
|---|---|---|
| `test_id` | The view's id, with or without its package | `{strategy: test_id, value: search_button}` |
| `label` | Its content description, which a screen reader says | `{strategy: label, value: Open basket}` |
| `role` | What it is (`button`, `textbox`, `text`, `heading`, `switch`, `checkbox`, `radio`, `img`, `combobox`, `slider`, `list`), with `name` its text | `{strategy: role, value: button, name: Search}` |
| `text` | Its text | `{strategy: text, value: Blue Train}` |
| `placeholder` | The hint of an empty field | `{strategy: placeholder, value: Search records}` |
| `xpath` | A path through the views, or conditions on their attributes | `{strategy: xpath, value: "//*[contains(@text, 'Box')]"}` |

CSS, alt and title belong to web pages and find nothing in an app. When Claude
compiles a step, a view's id is tried first: it stays when the wording
changes. The other locators are kept as fallbacks, as on a page.

## One card across platforms

A request runs on the API in any card, so an Android card can prepare its data
through the API and check the app, with the values the API step kept. A step
of a web card can name `platform: android`, and the run then opens the
browser and the app.

```yaml
name: An order placed through the API shows in the app
platform: android
app: {id: com.example.shop}
start_url: https://shop.example      # where a request's path is added
steps:
- type: request
  text: POST /api/orders
  options:
    body: {record_id: 8}
    save: {record: body.record}
- type: action
  text: open my orders
- type: assert
  text: the order of {{record}} is listed
```

## The demo app and its example card

Sentinel comes with a small Android app, the Record Shop, as the demo site is
for web cards. **Example: Record shop app (Android)** installs it on the
connected device and runs against it: the card names it as
`file: sentinel:record-shop.apk`. Its source and build script are in
`demo_app/android/`.

## Where there is no device

An Android or iOS card that finds no Appium or no device does not pass: it
ends with an error that says what is missing. A card's platform is a pytest
marker, so a machine without a device, such as most CI machines, leaves those
cards out:

```bash
uv run pytest cards -m "not android and not ios"
```

## What Android cards do not do yet

- Accessibility scans, localization checks and extract steps work in a
  browser only, and `sentinel check` says so.
- A free card works in a browser only.
- What is inside a web view of an app is seen only as far as Android describes it.
- An emulator is started by a run only when the run names it: see [Devices](devices.md).
