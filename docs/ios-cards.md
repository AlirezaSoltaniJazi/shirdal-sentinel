# iOS cards

Part of the [Sentinel documentation](../README.md#documentation).

An iOS card tests an app on an iPhone simulator. It is written like an
Android card, and like a web card: the same step types and checks, steps in
plain words that Claude compiles once, and replays with no AI.

```yaml
name: Search for a record
platform: ios
app:
  id: com.example.shop          # the app's bundle id
steps:
- type: action
  text: search for blue
- type: assert
  text: the status says 3 records
- type: action
  text: open Blue Train
- type: action
  text: go back
```

## What it needs

- **A Mac with Xcode**, and **a simulator that is running**: start one from
  Xcode (Open Developer Tool › Simulator), or with `xcrun simctl boot "iPhone 17"`.
- **[Appium](https://appium.io)** with its iOS driver:
  `npm install -g appium`, then `appium driver install xcuitest`.

`uv run sentinel health ios` says which of these are in place: see
[Platform health check](setup-mac.md#platform-health-check). Installing them step by step:
[Setting up a Mac for Android and iOS](setup-mac.md).

A run uses the simulator that is running, or starts the one it names (see
[Devices](devices.md)), without its window. The first run on
a simulator takes a few minutes: Appium builds the helper app that drives it.
Later runs start in seconds.

```toml
[tool.sentinel.mobile]
ios_device = ""    # the id of a simulator, from 'xcrun simctl list devices'; empty: the one running
```

## What differs from Android

| | On iOS |
|---|---|
| `app.id` | The app's bundle id |
| `app.file` | An `.app` folder built for the simulator, or a `.zip` or `.ipa` of one |
| `app.clear` | With `app.file`, the app is removed and installed again, on a simulator and on an iPhone. Without it, what the app kept is deleted: on a simulator only. What the app put in the keychain stays either way |
| `app.device` | The id of a simulator |
| Keys (`verb: press`) | `enter`, `home`, and `back`. An iPhone has no Back key: `back` touches the back button of the screen, and fails on a screen that has none |
| `verb: select` | Also turns a picker wheel to the row that reads the value, written as the wheel shows it. Point the step at the wheel, such as `(//XCUIElementTypePickerWheel)[2]` for the second wheel of a date, or at the field that opens it. `verb: fill` on a wheel turns it too |
| `verb: type`, `verb: fill` | The text goes to the field that takes the keyboard when the element is touched. Where iOS names no such field, as for a code typed into boxes, it goes to the element the step found |
| `verb: scroll_to`, `value: bottom` | Flicks the page until it no longer moves, for two minutes at most |
| `url` check | Compares `bundle id/title of the screen` |

Locators read what iOS says about a view:

| Strategy | Matches |
|---|---|
| `test_id` | The view's accessibility identifier |
| `label` | Its accessibility label, which VoiceOver says |
| `role` | What it is (`button`, `link`, `textbox`, `text`, `heading`, `switch`, `img`, `slider`, `combobox`, `list`, `dialog`), with `name` its text |
| `text` | Its label; for a field, what is in it |
| `placeholder` | The placeholder of an empty field |
| `xpath` | A path through the views, such as `//XCUIElementTypeButton[@name='buy']` |

Swiping, long presses, scrolling to an element that is further down, and
using the API in the same card work as on Android.

## The demo app and its example card

The Record Shop demo app is there for iOS too. **Example: Record shop app
(iOS)** installs it on the running simulator (`file: sentinel:record-shop-ios.zip`)
and runs the same steps as the Android example. Its source and build script
are in `demo_app/ios/`.

## What iOS cards do not do yet

- A real iPhone can be chosen and a run signs for your Apple team (see
  [Real devices](devices.md#real-devices)), but no real iPhone was at hand to try it:
  iOS cards were built and tested on simulators.
- A simulator is started by a run only when the run names it: see [Devices](devices.md).
- As on Android: no accessibility scans, localization checks, extract steps,
  free cards.
