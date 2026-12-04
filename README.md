# Sentinel

Browser tests written in plain English. Claude compiles each step **once**; after
that pytest replays the card with no AI and no tokens.

```
open the record shop                      navigate        no AI
search Box                                action          Claude, once
top 5 record titles should contain box    assert          Claude, once
no serious accessibility problems         accessibility   no AI
```

## Install

Sentinel is a Python package, [`shirdal-sentinel`](https://pypi.org/project/shirdal-sentinel/)
on PyPI. It needs Python 3.14 or newer. Add it to the project that holds your
tests, or to a new folder:

```bash
uv init my-tests && cd my-tests     # skip this in a project you already have
uv add shirdal-sentinel
uv run playwright install chromium  # the browser; add firefox or webkit if you need them

uv run sentinel init                # example cards in cards/, and what git must ignore
uv run sentinel ui                  # the web app on :8080, or the next free port
```

With pip it is `pip install shirdal-sentinel`, and the commands are the same
without `uv run`.

`sentinel init` changes nothing that is already there. It adds the example
cards to `cards/` (leave them out with `--no-examples`) and makes sure
`.gitignore` names what Sentinel writes and you must not commit: `.sentinel/`
(run data and saved variables), `cards/local/` (personal cards), `.env`
(secrets) and `.nicegui/`.

Your cards, run history and secrets live in your own project. Sentinel itself
is upgraded like any other dependency: `uv lock --upgrade-package
shirdal-sentinel && uv sync`. The **System** page says when a newer release is
out.

## Quick start

To work on Sentinel itself, clone this repository instead of installing the
package:

```bash
uv sync
uv run playwright install chromium firefox webkit   # Chrome and Edge are used if installed

uv run sentinel ui          # the web app on :8080, or the next free port
```

The web app also serves a small demo site on :8765, which the example cards run
against. To run those cards without the web app, for example with `pytest`,
start the site yourself with `uv run sentinel demo`. `uv run sentinel ui
--no-demo` leaves it out.

Open the **Example: Record shop demo** card and press **Run**. It is already compiled, so
it replays in about a second without calling Claude.

To try the AI part, add a step, pick its type, write what you want, and press
**Compile & run**. That needs the `claude` command on your PATH and signed in.

The web app has a **Guide** page that explains cards, recording, data rows and
accessibility checks in plain words.

## How it works

1. **You write a card.** A card is one test case: an ordered list of steps. Each
   step has a type and one line of text.
2. **Compile.** For an action or assert step, Sentinel runs the earlier steps,
   sends Claude a compact outline of the page (not the HTML, not a screenshot),
   and gets back which element and which verb or check. The answer is verified
   against the live page before it is accepted, then saved in the card file.
3. **Replay.** pytest runs the saved instructions with Playwright. Claude is
   called again only if you edit a step, or ask it to repair one.

The step type is what keeps token use low: it selects a small prompt and answer
schema, and three of the six types need no AI at all.

| Type | Example | Uses Claude |
|---|---|---|
| Navigate | `open example.com/login` | Never |
| Action | `search Box`, `click Sign in`, `choose Title in the sort menu` | Once |
| Assert | `top 5 record titles should contain box` | Once |
| Accessibility | `page meets WCAG 2.2 AA`, `no serious accessibility problems` | Never |
| Extract | `save the code, title and price of every record to stock.csv` | Once |
| Request | `GET /api/records?genre=Jazz` (see [API cards](#api-cards)) | Never |

One step is one instruction. "Log in as admin" is three steps: fill, fill, click.

## Platforms

A card belongs to one platform. The board lists the cards of each platform in
a section of its own.

| Platform | What its cards test | State |
|---|---|---|
| **Web** | Pages in a browser: click, type and check what a person sees | Available |
| **API** | The server behind the app: send a request, check the answer, keep a value from it | Available |
| **Android** | The Android app on a device or an emulator: tap, type and check | Available |
| **iOS** | The iOS app on a simulator: tap, type and check | Available |

**New card** asks which platform the card is of: Web, API, Android or iOS.
The platform is a field of the card
file. A card without it is a web card, so
cards written before platforms existed are unchanged:

```yaml
name: Orders
platform: api
```

One card can cross platforms: get a token from the API, use it in the browser,
and check the result on the page. A request step runs on the API in any card,
and any other step can name another platform than its card's
(`platform: web`). See [API cards](#api-cards),
[Android cards](#android-cards) and [iOS cards](#ios-cards). Until a platform is built, its
section says so and takes no new cards; a card or a step of it does not run
and says why, and `sentinel check` warns about it.

Every run and every step result records its platform, and a card's platform is
a pytest marker: `uv run pytest cards -m web`.

## API cards

An API card calls the server behind the app and checks what it answers. No
browser opens and no AI is used: every step is written out, and a card of ten
requests runs in well under a second.

```yaml
name: Orders
platform: api
start_url: https://shop.example        # a path in a step is added to this
secrets: {password: SHOP_PASSWORD}
variables: {email: SHOP_EMAIL}
steps:
- type: request
  text: POST /api/login
  options:
    body: {email: '{{email}}', password: '{{password}}'}
    save: {token: body.token}
- type: assert
  text: the answer names the account
  options: {check: body, name: user.name, expected: Ada Lovelace}
- type: request
  text: POST /api/orders
  options:
    headers: {Authorization: 'Bearer {{token}}'}
    body: {record_id: 2, quantity: 1}
    status: 201
    save: {order: body.id}
- type: request
  text: GET /api/orders/{{order}}
  options:
    headers: {Authorization: 'Bearer {{token}}'}
- type: assert
  text: it is the order that was placed
  options: {check: body, name: record, expected: The Black Box}
```

In the web app, pick **API** on the Cards page and press **New card**. A step's
**Details** has a form for all of this, and the same options as YAML under it.
An API card's settings have nothing about a browser: no window, session,
device, or scans of pages. They appear when a step of the card runs in one.

### A request step

The step's text can say the method and the address: `GET /api/records`. The
options say the rest, and win over the text.

| Option | What it is |
|---|---|
| `method`, `url` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `HEAD` or `OPTIONS`, and a whole address or a path starting with `/` |
| `headers` | Headers of the request, name and value |
| `query` | Query params: values added to the address after `?`, such as `{genre: Jazz, q: kind of}`. A value takes the place of one of the same name written in the address, and a space or an accent is written the way an address needs it |
| `body` | A mapping or a list is sent as JSON. A text is sent as it is written |
| `form` | Sent as a filled-in form, in place of a body |
| `status` | The status the answer must have: `200`, a group such as `2xx`, several (`200, 201`) or `any`. Without it, every status below 400 passes |
| `save` | Values kept from the answer: a name, and the place its value is at |
| `redirects: false` | A redirect is the answer, and is not followed |

A session lasts for one card and keeps cookies between its requests, as a
client of the API would. How long a request waits for its answer is the step's
explicit wait, or the card's and the project's time.

A value in a JSON body that must be a number, and comes from a placeholder, is
written as text: `body: '{"quantity": {{amount}}}'`. In a mapping,
`quantity: '{{amount}}'` sends the text `"5"`.

### Checks on an answer

An assert step with one of these checks looks at the answer of the request
before it:

| `check` | What it compares | Compares by default |
|---|---|---|
| `status` | The status code. `expected` can be `200`, `2xx` or `200, 201` | exactly |
| `header` | The header called `name` | contains |
| `body` | The whole body, or with `name` one field of a JSON body | contains; a field exactly |
| `schema` | The schema of a JSON body, or with `name` of one field of it: it must fit the JSON Schema in `schema` | fits or not |
| `time` | How long the answer took, in milliseconds | at most |
| `size` | How many bytes the body has | at most |

`name` is the place of a field: `user.name`, `items[0].id`, `items[-1].id` for
the last item, `items.length` for the number of items of a list and
`title.length` for the number of characters of a text. `match`, `negate`,
`skip_rest` and a soft check work as they do for a check on a page. Without
`expected`, a header or a field only has to be there. Values are compared
exactly, capital letters included, unless the step says `ignore_case: true`.

A schema check takes a [JSON Schema](https://json-schema.org). It says
which fields must be there and of what kind, and a run names every place
where the answer differs:

```yaml
- type: assert
  text: every record has the shape of a record
  options:
    check: schema
    name: records            # leave out for the whole body
    schema:
      type: array
      items:
        type: object
        required: [id, title, in_stock]
        properties:
          id: {type: integer, minimum: 1}
          title: {type: string, minLength: 1}
          in_stock: {type: boolean}
```

```
Expected body records fits the schema, but got: [2].in_stock: 'yes' is not
of type 'boolean'; [4]: 'title' is a required property
```

### Keeping a value for the steps that follow

`save` keeps values of an answer under a name, and every later step of the
card uses one as `{{name}}`, in a request, a check or a step in the browser.

| Place | What it holds |
|---|---|
| `body.token`, `body.items[0].id` | A field of a JSON body |
| `body` | The whole body |
| `header.Location` | A header |
| `cookie.session` | A cookie the server set |
| `status`, `time`, `size`, `url` | The status code, the milliseconds, the bytes of the body, the address that answered |

A request whose value is not there fails, and says which. Each data row starts
with nothing kept. `sentinel check` reports a value that is used before the
step that keeps it.

### What a report shows of a request

The run page shows every request with its answer: headers and body on both
sides. A failed request is printed in the terminal too. Secrets are shown as
`••••••`:

- the card's own secrets, as everywhere;
- a kept value whose name says it is a secret, such as `token` or `api_key`;
- the headers `Authorization`, `Cookie`, `Set-Cookie`, `X-Api-Key` and the like;
- in a JSON body, a field named like a password, and a field named like a
  token, key or secret whose value is 16 characters or more.

### One card on the API and in the browser

A request, and a check on its answer, run on the API in any card. So a web
card can sign in through the API, hand the token to the browser and go on in
the pages, and later change something through the API and check that the page
shows it:

```yaml
name: Token, then the page
start_url: https://shop.example
steps:
- type: request
  text: POST /api/login
  options:
    body: {email: '{{email}}', password: '{{password}}'}
    save: {token: body.token}
- type: action
  text: hand the token to the browser
  options: {verb: set_storage, value: 'shop_token={{token}}'}
- type: navigate
  text: open /account
- type: assert
  text: the page knows who is signed in
```

These actions hand a value to the browser. They need no element and no AI,
and are in the list of ready-made actions:

| Options | What it does |
|---|---|
| `verb: set_cookie`, `value: session={{token}}` | Gives the site a cookie |
| `verb: set_storage`, `value: token={{token}}` | Puts an entry into the site's local storage |
| `verb: set_session_storage`, `value: token={{token}}` | The same for its session storage |
| `verb: set_header`, `value: Authorization=Bearer {{token}}` | Sends a header with every request the browser makes from then on, to every site |

A cookie and a storage entry belong to a site: the one whose page is open, or
before the first page the one of the card's start URL. A storage entry set
before the first page is written once, when a page of that site first opens,
so what the app does with it afterwards, such as removing it at sign-out,
stays.

In an API card, a step in the browser names the web platform
(`platform: web`), and the run then opens a browser for it. The other way
round needs nothing.

### Example cards

Six example cards run against the demo site, which answers under `/api/`:
`POST /api/login`, `GET /api/me`, `GET /api/records`, and `/api/orders`.

| Card | What it shows |
|---|---|
| **Example: Record shop API** | Signing in, keeping the token, placing an order and reading it back |
| **Example: Record shop API, response schema** | Checking a body, and one field of it, against a JSON Schema |
| **Example: Record shop API, response time, size and length** | The time an answer took, its size, its headers, the items of a list, the length of a text |
| **Example: Record shop API, query params** | Query params in the options, in the address, and both |
| **Example: Record shop API, a data set** | One card run once per row of its data: a genre, how many records, which comes first |
| **Example: Record shop, API and web** | The API and the browser in one card |

### A data set

An API card has data rows like any other card: it runs once for every row,
with `{{column}}` standing for the row's value in an address, a query value, a
body or an expected value. A row with an empty cell leaves out the step that
uses it. Rows can be typed, pasted or imported from a CSV file. See
[Data rows](#data-rows-one-card-many-values).

```yaml
data:
- {genre: Jazz, records: '3', first: The Black Box}
- {genre: Polka, records: '0', first: ''}
steps:
- type: request
  text: GET /api/records for {{genre}}
  options: {url: /api/records, query: {genre: '{{genre}}'}}
- type: assert
  text: there are {{records}} of them
  options: {check: body, name: count, expected: '{{records}}'}
- type: assert
  text: the first is {{first}}
  options: {check: body, name: 'records[0].title', expected: '{{first}}'}
```

### What API cards do not do yet

- Files cannot be uploaded in a request.
- A free card and the recorder work in a browser only: an API card is written
  as steps.
- A request is not repeated until its answer is the wanted one. A `wait`
  action between two requests is the way to give a server time.

## Android cards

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

### What it needs

- **A device**: an emulator from Android Studio's Device Manager, or a phone
  with USB debugging switched on. `adb devices` must list it.
- **[Appium](https://appium.io)** with its Android driver:
  `npm install -g appium`, then `appium driver install uiautomator2`. Appium
  needs Java and the Android SDK (`ANDROID_HOME`).

Sentinel talks to Appium itself and adds no Python package for it. When
Appium is not running, a run starts it and stops it again afterwards.
[Setting up a Mac for Android and iOS](#setting-up-a-mac-for-android-and-ios)
goes through installing all of it, step by step.
`uv run sentinel health android` says which of these are in place: see
[Platform health check](#platform-health-check).

**Settings › Phones, tablets and emulators**, or `pyproject.toml`:

```toml
[tool.sentinel.mobile]
appium_url = "http://127.0.0.1:4723"
start_appium = true     # start Appium for a run when nothing answers there
device = ""             # a serial number from 'adb devices'; empty: the one connected
```

### The app of a card

| `app` | What it is |
|---|---|
| `id` | The app's package name, such as `com.example.shop`. The run opens this app before the first step |
| `file` | An `.apk` file to install first, as a path from the project's folder. Empty: the app is on the device already |
| `clear: true` | The app's data is cleared before the run, so it starts as it does after it was installed |
| `device` | The device to run on, by its serial number. Empty: as the settings say |

### Steps in an app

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

### Locators in an app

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

### One card across platforms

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

### The demo app and its example card

Sentinel comes with a small Android app, the Record Shop, as the demo site is
for web cards. **Example: Record shop app (Android)** installs it on the
connected device and runs against it: the card names it as
`file: sentinel:record-shop.apk`. Its source and build script are in
`demo_app/android/`.

### Where there is no device

An Android or iOS card that finds no Appium or no device does not pass: it
ends with an error that says what is missing. A card's platform is a pytest
marker, so a machine without a device, such as most CI machines, leaves those
cards out:

```bash
uv run pytest cards -m "not android and not ios"
```

### What Android cards do not do yet

- Accessibility scans, localization checks and extract steps work in a
  browser only, and `sentinel check` says so.
- A free card works in a browser only.
- What is inside a web view of an app is seen only as far as Android describes it.
- An emulator is started by a run only when the run names it: see [Devices](#devices).

## iOS cards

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

### What it needs

- **A Mac with Xcode**, and **a simulator that is running**: start one from
  Xcode (Open Developer Tool › Simulator), or with `xcrun simctl boot "iPhone 17"`.
- **[Appium](https://appium.io)** with its iOS driver:
  `npm install -g appium`, then `appium driver install xcuitest`.

`uv run sentinel health ios` says which of these are in place: see
[Platform health check](#platform-health-check). Installing them step by step:
[Setting up a Mac for Android and iOS](#setting-up-a-mac-for-android-and-ios).

A run uses the simulator that is running, or starts the one it names (see
[Devices](#devices)), without its window. The first run on
a simulator takes a few minutes: Appium builds the helper app that drives it.
Later runs start in seconds.

```toml
[tool.sentinel.mobile]
ios_device = ""    # the id of a simulator, from 'xcrun simctl list devices'; empty: the one running
```

### What differs from Android

| | On iOS |
|---|---|
| `app.id` | The app's bundle id |
| `app.file` | An `.app` folder built for the simulator, or a `.zip` or `.ipa` of one |
| `app.clear` | Works on a simulator |
| `app.device` | The id of a simulator |
| Keys (`verb: press`) | `enter`, `home`, and `back`. An iPhone has no Back key: `back` touches the back button of the screen, and fails on a screen that has none |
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

### The demo app and its example card

The Record Shop demo app is there for iOS too. **Example: Record shop app
(iOS)** installs it on the running simulator (`file: sentinel:record-shop-ios.zip`)
and runs the same steps as the Android example. Its source and build script
are in `demo_app/ios/`.

### What iOS cards do not do yet

- A real iPhone can be chosen and a run signs for your Apple team (see
  [Real devices](#real-devices)), but no real iPhone was at hand to try it:
  iOS cards were built and tested on simulators.
- A simulator is started by a run only when the run names it: see [Devices](#devices).
- A picker wheel is not turned by `select`.
- As on Android: no accessibility scans, localization checks, extract steps,
  free cards.

## Devices

The **Devices** page lists what Android and iOS cards can run on: every Android
emulator and iOS simulator of this computer, and the Android phones that are
plugged in. Each one shows its system version and whether it is running, the
running ones first.

- **Start** switches a device on, with its window; the arrow next to it starts
  it without one. **Stop** switches it off. The page follows a device while it
  starts.
- **Use for runs** makes the runs of that platform use the device. It is saved
  as `device` (Android) or `ios_device` (iOS) under `[tool.sentinel.mobile]`:
  an emulator by its name, a simulator by its id. A card can name its own
  device under **Card settings**, the same way.
- **A run starts the device it names** when it is off, waits until it can take
  an app, and leaves it running. With no device named, a run uses the one that
  is running.

The same from the command line:

```bash
uv run sentinel devices                           # list them
uv run sentinel devices start Pixel_9             # by name, or by the id in the list
uv run sentinel devices start "iPhone 17" --no-window
uv run sentinel devices stop Pixel_9
```

### Real devices

Real phones are on the Devices page too, before the emulators and simulators,
with how each is reached (by cable or over the network) and, when it is not
ready, what it still needs.

**An Android phone by cable.** Switch on Developer options and USB debugging on
the phone and plug it in. The phone asks whether to allow this computer: until
you say yes, the page shows it as *Needs a yes on the device*.

**An Android phone over the network.** Open **Connect an Android phone over the
network** on the page. Both must be on the same network.

1. On the phone: Settings › Developer options › Wireless debugging, switched on.
2. A phone that was never connected to this computer is paired first: tap
   *Pair device with pairing code* on the phone, and give the page the address
   and the six digits it shows.
3. Connect to the address the phone shows at the top of Wireless debugging.

Phones that offer themselves on the network are listed with a **Connect**
button. A phone that is plugged in can also go on over Wi-Fi without pairing:
press **Use over Wi-Fi** in its row, then unplug it. **Disconnect** lets a
phone on the network go.

```bash
uv run sentinel devices pair 192.168.1.23:37199 --code 123456
uv run sentinel devices connect 192.168.1.23:41851
uv run sentinel devices disconnect 192.168.1.23:41851
```

**A real iPhone or iPad** is listed once it is plugged in and trusts this
computer; **Pair** answers a phone that asked. To run a card on one it needs
Developer Mode switched on (Settings › Privacy & Security on the phone), and
your Apple developer team, for signing the helper app that drives it:

```toml
[tool.sentinel.mobile]
ios_team = "ABCDE12345"    # the ten-character id of your team at Apple
```

With no device named, an iOS run uses the simulator that is running, and with
none running an iPhone that is ready.

A real device is not started or stopped from the page. A run that names one
which is not ready ends with what it still needs.

### Device logs

A device writes down what it and its apps do: logcat on Android, the system
log on iOS. Press the log button in the row of a running device on the Devices
page to read it live.

- **App** shows only what one app wrote: its package on Android, its name on
  iOS. The list offers the apps installed on the device.
- **This serious, or more** hides what is below a level: verbose, debug, info,
  warning, error, fatal.
- **Words** keeps the lines that have every word you type.
- **Pause** holds the page still while the log goes on being read; **Clear**
  empties the page; **Save** hands you the lines that are shown as a file.

The same in a terminal, until Ctrl-C:

```bash
uv run sentinel logs                                  # the one device that is running
uv run sentinel logs "Pixel 9" --app com.example.shop --level warning
uv run sentinel logs --grep "sign in" --save signin.log --seconds 30
```

**A run keeps the log of its app.** While an Android or iOS card runs, what
the device wrote about the card's app is kept with the run, and the run's page
links to it as **Device log of the app**. It holds the app's own lines and the
errors that name the app, such as a crash. Inside an iOS app, Apple's own
parts write thousands of lines a minute: of those only warnings and errors are
kept. The values of the card's secrets are written as dots. Switch it off under
**Settings › Evidence**, or:

```toml
[tool.sentinel.capture]
device_log = false
```

The log of a simulator is read with Xcode and that of an Android device with
`adb`. The log of a real iPhone is read with `idevicesyslog`
(`brew install libimobiledevice`), which no real iPhone was at hand to try.

### Network log

What a device asks of the internet, and what comes back: every request with
its address, headers and body, and the answer to it. Press **Network log** on
the Devices page.

A proxy on this computer stands between the device and the internet and reads
what passes. The proxy is [mitmproxy](https://mitmproxy.org), which Sentinel
runs as a program of its own. Install it once, either way:

```bash
uv add "shirdal-sentinel[network]"      # beside Sentinel
brew install mitmproxy                  # or for the whole computer
```

Two things are changed on a device, and the page takes both away again:

1. **Its proxy setting**, so its requests go through the proxy.
2. **One certificate it trusts**, so secure requests (HTTPS) can be read too.
   Without it the requests still show, as "unread", with the server they went
   to. The certificate is Sentinel's own, made once per person under
   `~/.sentinel/proxy`; its private key never leaves this computer.

| Device                                | Proxy setting                               | Certificate                                                    |
| ------------------------------------- | ------------------------------------------- | -------------------------------------------------------------- |
| Android emulator without Play Store   | **Read its network**                        | **Trust the certificate**: for every app, until it restarts    |
| Android emulator with Play Store      | **Read its network**                        | Installed by hand on its screen; the page opens the right place |
| Android phone, by cable or over Wi-Fi | **Read its network**                        | Installed by hand on its screen                                |
| iOS simulator                         | By hand: it uses the Mac's own proxy setting | **Trust the certificate**                                      |
| iPhone                                | By hand, in its Wi-Fi settings              | By hand, from `http://mitm.it`                                 |

Where a step is done by hand, the page lists what to tap. Four things to know:

- **A certificate installed by hand on Android** is read only by apps built to
  trust such certificates. Debug builds usually are, and Chrome is. An emulator
  without the Play Store has no such limit, as the certificate goes among the
  system's own.
- **Chrome reads only a certificate installed by hand**, on every device: it
  brings its own list of authorities and does not look at the system's. To read
  Chrome on an emulator without the Play Store, choose **Install it by hand**
  in the menu beside the certificate's button as well. Both can be there at
  once.
- **An app that pins its certificate** refuses the proxy's whatever the device
  trusts. Its requests stay "unread".
- **An iOS simulator has no network of its own.** It uses the Mac's, so reading
  it means setting the Mac's proxy, and then everything the Mac asks goes
  through the proxy too. Sentinel does not change the Mac's settings.

Stopping the proxy, or Sentinel, lets every device go that was pointed at it.
A device that still names a proxy that is gone has no internet: the page shows
it with **Take the proxy away**.

On the page:

- **Server**, **Method**, **Answer** and **Words** narrow the list. Words are
  looked for in the address and in what was sent and answered.
- Press a row for the whole exchange: headers and bodies, JSON laid out.
- **Pause**, **Clear**, and **Save**, which hands you a HAR file: browsers and
  API tools open it.
- **Other devices on this network** lets any device on the network use the
  proxy, which an iPhone needs. Off, only this computer and the devices it
  runs can.

The same in a terminal, until Ctrl-C. The device is let go at the end:

```bash
uv run sentinel network "Pixel 9"                       # read this device
uv run sentinel network "Pixel 9" --trust               # and make it trust the certificate first
uv run sentinel network "Pixel 9" --host api.example.com --failed --save failed.har
uv run sentinel network                                 # the proxy alone, for a device set by hand
uv run sentinel network "Pixel 9" --untrust             # take the trust away again
uv run sentinel network "Pixel 9" --trust --by-hand     # on the device's own screen: what Chrome needs
```

**A run can keep the network log of its device.** Switch it on under
**Settings › Evidence**, choose it for one run with **Keep** beside the Run
buttons (see [Logs of a run](#logs-of-a-run)), or:

```toml
[tool.sentinel.capture]
network_log = true
```

While an Android card runs, the device is pointed at a proxy of the run's own
and away from it after, and the run's page links to the **Network log** as a
HAR file. The values of the card's secrets are written as dots. A device that
already uses a proxy is left as it is, and when the log cannot be kept the
run goes on and its closing lines say why. Secure requests are read when the
device trusts the certificate, which the Network log page sets up. Bodies are
kept up to 64,000 characters; pictures and other content that is not text are
noted, not kept.

The proxy listens at port 8899. Another port:

```toml
[tool.sentinel.proxy]
port = 8900
```

Tried here on Android 12 and Android 15 emulators without the Play Store
(proxy, certificate among the system's, HTTPS of an app read, both taken away;
on Android 15 also the certificate installed by hand, and Chrome read with
it), and on an iOS 26.5 simulator (certificate added and removed, checked with
a secure request through the proxy). Not tried: a real phone; a real iPhone.

### App data

What an app keeps on its device: its databases, its preferences and its other
files. Press the data button in the row of a running device on the Devices
page, choose the app, and its files are listed: databases first, then
preferences, then the rest.

- **A database** (SQLite, which Room and Core Data use too) shows its tables,
  each with its number of rows. Press a table to see what is in it, or write a
  query of your own in SQL and press **Run** (Ctrl+Enter). **Save rows** hands
  you the answer as CSV.
- **Preferences** show as names and values: SharedPreferences on Android, the
  app's defaults on iOS.
- **Any other file** shows as text when it is text. **Download** hands you a
  copy of any file.
- **Look again** copies the open file again and runs the same query;
  **Keep looking** does that every five seconds, so you see what the app
  writes while you use it.

Only a copy is read. A file is copied to this computer, with what a database
has written and not yet put into the file itself, and the copy is thrown away
when the page closes. Nothing on the device is changed from here: a query that
would change the database is refused. The first 500 rows of an answer are
fetched, and a query that takes longer than eight seconds is ended.

Which apps can be read depends on the device:

| Device                              | Which apps                                              |
| ----------------------------------- | ------------------------------------------------------- |
| Android emulator without Play Store | Every app: the device gives root                        |
| Any other Android device            | Apps built for debugging (debug builds), read as the app |
| iOS simulator                       | Every app: its folder is on this computer               |
| iPhone                              | None yet                                                |

The same in a terminal:

```bash
uv run sentinel appdata "Pixel 9"                                   # the apps on it
uv run sentinel appdata "Pixel 9" --app com.example.shop            # the app's files
uv run sentinel appdata --app com.example.shop --file shop.db       # a database's tables
uv run sentinel appdata --app com.example.shop --file shop.db \
    --query "SELECT title, added_at FROM basket ORDER BY added_at"  # add --csv for CSV
uv run sentinel appdata --app com.example.shop --file shop.db --save shop.db
```

The Record Shop demo apps keep something to look at: their records and the
basket in a database (`shop.db` on Android, `shop.sqlite` on iOS), and the
last search in their preferences. The Android one is a debug build.

Tried here on Android 12 and Android 15 emulators (the demo app read as the
app itself, Chrome's data read as root) and on an iOS 26.5 simulator. Not
tried: a real phone. What is not read: a database that is encrypted, such as
one kept with SQLCipher, and the storage of a web view on Android, which is
not SQLite.

### Inspector

Which locator finds an element? The Inspector shows a page in a browser, or
the screen of a device, as a picture. Press an element on it and you get its
locators. Open it with **Inspector** on the Cards page, or with the Inspector
button in the row of a running device on the Devices page, and choose a
browser or a device at the top.

- **Pick an element.** Press an element on the picture. The page marks it and
  shows what it is: its kind, id, text, label, hint and state. Under that are
  the locators that find it and nothing else, in the order a card tries them:
  the first is the primary locator, the others are its fallbacks.
- **What holds it** picks the element the picked one sits in, such as the row
  of a text. **Every element** lists them all, for one that is hard to press.
- **Add to a card** makes a step of it: a click or a tap, typed text, a check
  that it is visible, or a check of what it reads. The step goes to the end of
  a card of that platform, or into a new card: for the app that is on the
  screen, or one that opens the page first.
- The copy button beside a locator copies it as `locator: {...}`, to paste
  into the options of a step under **Details**.
- **Click the page** (on a device: **Tap the screen**) turns a press on the
  picture into a click or a tap. The arrows scroll or swipe, and the buttons
  beside them go back, press Enter, load the page again or press Home. A text
  typed below them goes into the field that has the cursor. After each of
  these the picture is read again. **Look again** reads it after something
  changed by itself.

A step added here carries its locators as options, so it never uses Claude:

```yaml
- type: action
  text: tap the button Search
  options:
    verb: click
    locator: {strategy: test_id, value: search_button}
    fallbacks:
    - {strategy: role, value: button, name: Search}
    - {strategy: text, value: Search}
```

Each locator is tried on the page or the screen before it is listed, the way
the locators of a compiled step are: an id or a name that several elements
share is left out. An element with no id, text or label of its own is found
only by its place in the tree, which breaks when the layout changes.

**A browser.** Type an address and press **Open**. The browser is the one a
card runs in, as the settings say, and **Browser session** opens it with a
saved profile, already signed in. It has no window: the picture on the page is
the browser. **Show its window** opens it with a window of its own, to use the
page there as well; press **Look again** after. What is listed is what shows
in the window: scroll to reach the rest. What is inside an embedded page (an
iframe) is not listed: the frame is one element.

**A device.** The page needs Appium, as cards do, and holds the device while
it is open. Looking changes nothing on the device. A card that runs on that
device takes it over; **Look again** reaches the device anew.

Tried here in Chrome with the demo site, and on an Android 16 emulator and an
iOS 26.5 simulator with the Record Shop demo app: on each, a card built with
the Inspector alone passed with no AI. Not tried: a real phone; a real iPhone.

### What the page needs

The page reads the tools the systems bring themselves: `adb` and `emulator` of
the Android SDK (found through `ANDROID_HOME`, or in its usual place), and
`xcrun simctl` of Xcode. Without one of them, that half of the page says what
to install, and the [platform health check](#platform-health-check) on the
System page goes through everything a platform needs. Emulators are made in Android Studio (Device Manager), and
simulators installed in Xcode (Settings › Components).

An emulator that has just started can show Android's own box "System UI isn't
responding" over the app. A run presses **Wait** on it. A box that says the
tested app is not responding is left alone: that is a finding.

## Setting up a Mac for Android and iOS

Web and API cards need nothing but Sentinel and a browser. Android and iOS
cards drive a device through [Appium](https://appium.io), which needs the
tools below. Install them once. The commands use [Homebrew](https://brew.sh):
install that first if `brew` is not there.

After any step, the **Platform health check** on the System page, or
`uv run sentinel health`, says what is in place and what is still missing.

### For both: Node.js and Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

A run starts Appium by itself, and stops it again, so there is nothing to keep
running.

### Android

1. **Android Studio**, which brings the Android SDK, `adb` and the emulator:

   ```bash
   brew install --cask android-studio
   ```

   Open it once and let its setup wizard finish: it puts the SDK in
   `~/Library/Android/sdk`.
2. **The SDK's tools.** In Android Studio: Settings, Languages & Frameworks,
   Android SDK, SDK Tools. Tick **Android SDK Build-Tools**, **Android SDK
   Platform-Tools** and **Android Emulator**, and apply.
3. **Say where the SDK is.** Appium looks for it under `ANDROID_HOME`. Add
   these lines to `~/.zshrc`:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   The second line is for you: with it `adb devices` works in a terminal.
4. **Java.** Appium needs a Java under `JAVA_HOME`. Android Studio brings one;
   the health check finds it and gives the `export JAVA_HOME=...` line to
   copy into `~/.zshrc`. Without Android Studio's:

   ```bash
   brew install openjdk@17
   export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
   ```
5. **Appium's Android driver:**

   ```bash
   appium driver install uiautomator2
   ```
6. **A device.** An emulator: Android Studio, Device Manager, the plus sign.
   A system image without the Play Store ("Google APIs") lets Sentinel read
   the data and the network of every app. Or a phone: switch on USB debugging
   in its Developer options and plug it in.

### iOS

iOS apps are tested on a Mac only: Xcode runs nowhere else.

1. **Xcode**, from the App Store. Open it once, then let it finish from a
   terminal:

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **An iOS simulator runtime:** Xcode, Settings, Components, or

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **Appium's iOS driver:**

   ```bash
   appium driver install xcuitest
   ```
4. **A device.** The runtime brings simulators: start one on the Devices
   page. The first run on a simulator takes a few minutes, while Appium builds
   the helper app that drives it. A real iPhone needs your Apple developer
   team as well: see [Real devices](#real-devices).

### For the logs

| For | Install |
|---|---|
| The network log of a device | `brew install mitmproxy`, or `uv add "shirdal-sentinel[network]"` beside Sentinel |
| The log of a real iPhone | `brew install libimobiledevice` |

The log of an Android device and of a simulator, a video of the device's
screen, and the network log and console of a browser need nothing more.

### Check it

Start Sentinel from a new terminal, so it sees the lines added to `~/.zshrc`,
and look at the health check:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Each platform should say **Ready**. Then start a device on the Devices page
and run **Example: Record shop app (Android)** or **(iOS)**: it installs the
demo app that comes with Sentinel and runs against it.

## Platform health check

Is everything installed that a platform needs? The **System** page answers it
per platform, and so does `sentinel health`. Each item says whether it is in
place, which version it is, and how to put it right, with the command to copy
where a command does it. The check only looks: it installs nothing and changes
nothing.

| Platform | What is looked for |
|---|---|
| Web | The browser the runs use, as the settings say, and the others a card can ask for: Chrome, Edge, and Playwright's Chromium, Firefox and WebKit. The video recorder, which is needed when runs record video |
| Android | The Android SDK and whether `ANDROID_HOME` names it, `adb`, the SDK's build tools, the emulator program, a device to run on (an emulator or a phone), Java, Node.js, Appium and its `uiautomator2` driver |
| iOS | Xcode (the whole of it, with its first start done), an iOS simulator runtime, a device to run on (a simulator or an iPhone), Node.js, Appium and its `xcuitest` driver |
| Extras | mitmproxy for the network log, and `idevicesyslog` for the log of a real iPhone |

A platform is **Ready**, has **things to put right**, or is **Not set up**:
its base (the Android SDK, Xcode) is not there at all, which is no fault for
someone who tests one platform only. An item marked optional does not hold a
platform back.

The check looks from where Sentinel runs, so it sees what a run sees. A tool
that only one terminal knows (its folder is added to the `PATH` by that
terminal's start-up file) is missing when Sentinel was started from somewhere
else. Two more things it finds that are easy to miss: an SDK that Sentinel
finds in its usual place while `ANDROID_HOME` is not set, which Appium needs;
and a `JAVA_HOME` that names a folder with no Java in it.

When Appium runs on another computer (`appium_url`), only whether it answers
is checked: its drivers cannot be read from here.

```bash
uv run sentinel health                 # every platform
uv run sentinel health android ios     # only these
uv run sentinel health web --json      # as JSON, for another program
```

The command ends with 1 when something needs putting right. A platform that
was never set up counts only when it is named: on a computer without the
Android SDK, `sentinel health android` ends with 1 and `sentinel health` does
not.

The check knows macOS first. On Linux and Windows it looks for the same
things, and what it says about installing them is written for a Mac. Tried
here on a Mac that has everything, and on the same Mac started with an empty
environment; not tried on Linux or Windows.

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

## Recording a flow

Instead of writing steps you can do the flow yourself and let Sentinel write
them. On the Cards page press **Record a flow**, or from the command line:

```bash
uv run sentinel record "Order a record" --url http://127.0.0.1:8765
uv run sentinel record "Check an order" --url example.com --profile work
```

A browser window opens with Playwright's recorder switched on. Every click,
typed text, chosen option and ticked box becomes a step. The small toolbar at
the top of the page adds checks: that an element is visible, what text it
shows, or what value it has. Close the browser window and the new card opens.

- **No AI is used.** Every step carries the locator the recorder found, as
  hand-written options, so the card replays at once with **Run**.
- The browser is the one a card would run in: the browser and device from the
  settings, and the saved profile you chose, already signed in.
- Enter pressed in a field you just filled becomes part of that step
  (`submit: true`), and the click that only put the cursor in a field is dropped.
- A password typed into a field named "password" is not saved. The step gets
  `{{password}}`, and the card a secret of that name, read from a variable
  named after the card: see "Secrets and variables". Other typed text is saved
  as you typed it.
- Only the first tab is recorded. Actions in another tab or window, file
  uploads and snapshot checks are left out, and the card's description says so.
- An element found inside another one, such as "the button in the row Beta",
  keeps the selector the recorder used, written as a `css` locator with `>>`
  between its parts.

Recording uses Playwright's own recorder, started through an internal call
that Playwright's Python package does not document. If a Playwright update
changes it, `sentinel record` says so and `tests/test_record_browser.py` fails.


### Recording a flow in an app

A flow in an Android or iOS app is recorded on the [Inspector](#inspector).
Open the app on the device, open the Inspector for that device (**Record a
flow** on the Cards page takes you there from an Android or iOS section), and
press **Record a flow**. The app is opened afresh, as a run opens it. From
then on what you do to the device from the page is written down:

| You do | The step |
|---|---|
| Tap an element on the picture | `tap the button Search`, with the element's locators |
| Type a text | `type "blue" into the textbox Search records`; the tap that put the cursor in the field is dropped |
| Press Enter after typing | The typing step gets `submit: true` |
| Swipe, or press Back or Home | `swipe up`, `press back` |
| Pick an element and press **Add to the recording** | A check: that it is visible, or what it reads |

The steps show beside the picture as they come, each with a button that takes
it out again. **Stop and save** asks for a name and saves them as a new card
of that platform, for the app that was on the screen. **Throw away** ends the
recording and keeps nothing.

- **No AI is used.** Every step carries its locators, the first and its
  fallbacks, so the card replays at once with **Run**.
- A text typed into a password field is not saved. The step gets
  `{{password}}` and the card a secret of that name, as in a browser.
- Only what is done from the page is written down. What you do on the
  emulator's own window, or on the phone itself, is not seen: press **Look
  again** after it, and the recording goes on from there.
- A tap where the device describes no element is not kept, and the card's
  description says so. A long press and a double tap are not recorded: add
  such a step by hand.

- An iPhone does not say which field has the cursor: on iOS a typed text is
  written down when its field was tapped first.

Tried here with the Record Shop demo app: on an Android 16 emulator a flow of
five steps recorded from the page, and on an iOS 26.5 simulator the same flow
done through the Inspector by a script. Both were saved and run with no AI.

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
"Secrets and variables".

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

## Secrets and variables

What differs from one environment to the next does not belong in a card file:
the address of the app, an account, a password. A card names these, says which
key each one is read from, and nothing else:

```yaml
name: Shop sign in
variables:
  address: SHOP_URL         # {{address}} in a step; shown in reports
secrets:
  password: SHOP_PASSWORD   # {{password}} in a step; shown as dots
steps:
  - type: navigate
    text: open {{address}}
    options: {url: "{{address}}"}
  - type: action
    text: type {{password}} into Password
```

In the web app this is **Card settings › Secrets and variables**: a name, the
key, a **Secret** switch, and where the value is found on this computer (never
the value itself). A new name is a variable unless the switch is on; it
switches itself on for a name such as `password` or `API_KEY`. The same goes
for a new variable under Test data.

### One card, several environments

The same card runs against any environment. Each environment gives the same
keys its own values, and a run reads the environment that is in use. The top
bar of the web app shows that environment and switches it; on the command line
it is `--env`:

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

A value can be given in three places. In `.env` and in the shell, a key with
an environment's prefix belongs to that environment only. The prefix is the
environment's name in capitals, with `_` for anything that is not a letter or
a digit, and two `_` after it: `UAT__` for UAT, `PRE_PROD__` for Pre-prod.

```bash
# .env
SHOP_PASSWORD=...                              # the same in every environment
STAGING__SHOP_URL=https://staging.example.org  # in Staging only
UAT__SHOP_URL=https://uat.example.org          # in UAT only
```

The first of these that has a value wins:

| Order | Where | Good for |
|---|---|---|
| 1 | The shell: `UAT__SHOP_URL`, then `SHOP_URL` | CI, and one run with another value |
| 2 | `.env` with the prefix: `UAT__SHOP_URL` | Values per environment, kept in a file. Git ignores the file. |
| 3 | **Test data › Variables**, the environment in use: your own value, then the permanent one | Values kept in the web app |
| 4 | `.env` without a prefix: `SHOP_URL` | What is the same in every environment |

So the shell beats files and the web app, and a value for one environment
beats a value for all of them. Every run records its environment: the run's
page and the terminal report say where it ran.

- The value is put into a step only at the moment the step is carried out. It
  is never saved in the card, and Claude is never sent it: a step is compiled
  with `{{password}}` in it, and every value is taken out of what Claude is
  asked.
- Step texts, messages, the terminal, the event file and the run history show
  `••••••` in its place.
- A card whose secret has no value does not start: the run fails at once and
  names the variable.
- A variable is shown as it is. A secret is hidden, and so is a variable that
  Test data marks as a secret, whatever the card calls it.
- `uv run sentinel check` reports a card whose data rows still hold a column of
  a secret's or variable's name, and warns about one no step uses.
- Screenshots and videos show what the page shows. A password field shows
  dots; a secret typed into an ordinary field can be read in them.

### Variables per environment

**Test data › Variables** keeps values in the web app, one set per
environment. Pick an environment from the list or type a name of your own.

The list is a setting. It starts with 21 common environments: Development,
Integration, QA, Regression, Staging, UAT, Acceptance, Validation, Pre-prod,
Release Candidate, Training, Demo, Sandbox, Performance, Chaos, Security, Beta,
Canary, Blue / Green, Mirror / Shadow and Production. Every name is an
environment of its own; none stands for another. Change the list to the
environments your project has under **Settings › Environments**, or in
`pyproject.toml`, which the whole team then shares:

```toml
[tool.sentinel.variables]
environments = ["Development", "UAT", "Validation", "Production"]
```

The list only says what is offered. Environments that were already added, and
their variables, are not changed by it.

**Personal and permanent variables.** A variable is personal unless you make
it permanent, the same way a card is.

| | Saved in | Committed | Who has it |
|---|---|---|---|
| Personal variable (default) | `.sentinel/variables.json` | No | You |
| Permanent variable | `cards/variables.yaml` | Yes | Everyone with the project |

Switch **Permanent** on for what the whole team needs and may see, such as the
address of each environment. A secret can never be permanent: it would stand
in a file that is committed. Your own value of the same name takes the place
of a permanent one on your computer, without changing it for anyone else.

**Import and export.** The Variables tab imports a CSV file and exports one,
so a set of variables can be handed to a colleague or kept as a starting
point. The columns are `environment`, `name`, `value`, `secret` and
`permanent`; the last two can be left out:

```csv
environment,name,value,secret,permanent
Staging,SHOP_URL,https://staging.example.org,no,yes
Staging,SHOP_PASSWORD,change-me,yes,no
```

An import adds environments that are new, replaces a variable of the same
name, and says which rows it left out and why. A row that says neither yes nor
no under `secret` is a secret only when its name says so, such as
`SHOP_PASSWORD`. An export leaves the values of
secrets empty unless you ask for them; a file with them holds every password
in plain text. **Sample file** downloads a small file in this layout.

One environment is the default: runs read it. Another one can be named for a
run:

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

Each variable has a name, a value and a **Secret** switch. A secret is saved
encrypted (Fernet: AES with an HMAC), is never shown again and is hidden in
runs. A variable that is not a secret, such as an address, is shown as it is.

Personal variables are saved in `.sentinel/variables.json`, which git ignores,
so they stay on your computer. The key that opens the secrets is kept in
`~/.sentinel/keys/`, outside the project: a copy of the project folder does
not carry it, and without it a secret has to be saved again. `SENTINEL_KEY`
can hold the key instead of the file. In CI, set environment variables of the
same names: they win over what is saved in the web app.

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

Beside `locator`, `fallbacks` takes a list of locators that are tried when the
first finds nothing. The [Inspector](#inspector) finds an element's locators
for you: press the element on a picture of the page or the screen.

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

## Accessibility

Accessibility is checked with [axe-core](https://github.com/dequelabs/axe-core),
which runs inside the page and needs no AI.

### Levels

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

### An accessibility step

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

### Checking while the card runs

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

## Localization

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
| `verb: set_cookie`, `set_storage`, `set_session_storage`, `set_header` | Hands the browser a value an API step kept: see [API cards](#one-card-on-the-api-and-in-the-browser) |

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

## Browser, window and sessions

**Browser.** Chosen on the Settings page (or `[tool.sentinel.browser] name`),
and a card can take over the choice for itself (`session: {browser: edge}`):

| Name | Browser | Comes from |
|---|---|---|
| `chrome` (default) | Google Chrome | Installed on your computer |
| `edge` | Microsoft Edge | Installed on your computer |
| `firefox` | Firefox | Playwright's own build |
| `webkit` | Safari's engine, WebKit | Playwright's own build; not the Safari app itself |
| `chromium` | Chromium | Playwright's own build |
| `chrome-beta`, `chrome-canary`, `edge-beta`, `edge-dev` | The versions that come after the stable one | Installed on your computer |

Compiled steps are not tied to a browser, so the same card runs in all of them.
`uv run playwright install webkit firefox chromium` downloads Playwright's builds.

**Browser version.** A browser's version is the one that is installed. Chrome
and Edge run as they are on the computer, and their Beta, Dev and Canary
channels are browsers of their own in the list above. Chromium, Firefox and
WebKit come with Playwright, one fixed version per Playwright release (the
System page shows which). To run any other version, point
`[tool.sentinel.browser] executable_path` at that browser's program; it must be
of the same family as `name`.

**Device (responsive mode).** `device` and `landscape`: three desktop sizes and
a custom one, 41 phones and 6 tablets, from iPhone SE to iPhone 17 Pro Max and
from Pixel 5 to Pixel 10 Pro XL and the Galaxy S, A, Z and Tab lines. Phones
and tablets take the screen size, user agent, pixel density and touch input
from Playwright's device list, like Chrome's responsive mode. Firefox applies
the size, user agent and touch but cannot switch a page to its mobile layout.
A page needs a `<meta name="viewport">` tag to lay out at phone width, as on a
real phone. A card can have a device of its own (`session: {device: iphone-16}`).

**User agent.** `user_agent` replaces what the browser tells a site it is, for
the project or for one card (`session: {user_agent: "MyBot/1.0"}`).

**Internet connection.** `network`: `strong` (not slowed down, the default),
`medium` (1.6 Mbit/s, 150 ms delay), `weak` (500 kbit/s, 400 ms delay) or
`offline`. Offline works in every browser; slowing the connection down is
something only Chrome, Edge and Chromium can be told to do, and a run in
another browser says so and does not start. A step can change the connection
in the middle of a card (see "Actions on the browser itself").

**Window.** Each card chooses **Visible window (headed)**, the default, or
**Hidden (headless)** in its card settings (`session: {headless: true}` in the
file). `--sentinel-headless` and `--sentinel-headed` override every card for
one session. On a machine with no screen, such as CI, cards always run
headless.

**Session.** A card runs in a **clean session** by default: a throwaway profile
with no cookies. To test behind a login, create a **saved profile** on the
Profiles page (or `uv run sentinel profile open work --url https://example.com/login`),
sign in by hand, close the window, and select the profile in the card settings.
A profile's **start page** is saved with it and opens every time you open the
profile's browser. The name and start page can be changed later on the Profiles
page: each profile is stored under a fixed id, so renaming keeps its logins and
the cards that use it. Logins are kept separately for each browser. Sentinel also keeps the profile's
session cookies, which a browser normally forgets when it quits, so sign-ins
that live only in those survive until the site itself ends the session.

## Evidence: screenshots and video

Set on the Settings page (or under `[tool.sentinel.capture]`):

- **Screenshots:** only when a step fails (default), or after every step.
- **Video:** record every run: the browser of a web card as `video.webm`, the
  screen of the device of an Android or iOS card as `device.mp4`.

A card can decide about video for itself: **Video recording** in its card
settings is **As in Settings**, **Always record** or **Never record**
(`session: {video: true}` or `false` in the file). Use it to record one card
without recording all of them, or to keep one card out of the recordings.

Both are shown on the run's page and stored under `.sentinel/runs/<run id>/`.

**The video of a device** is made with what the systems bring: the screen
recorder of the Android device, reached through `adb`, and Xcode's for a
simulator. Nothing is installed for it.

- Android's recorder ends a file after three minutes, so a longer run comes in
  parts, `device.mp4`, `device-2.mp4` and so on, each shown on the run's page.
  A part is kept on the device while the run goes on, and taken off it after.
- A card that uses a browser and a device gets both videos.
- The screen of a real iPhone is not recorded yet. When a video cannot be made
  the run goes on, and its closing lines say why.
- A video shows what the screen showed: a secret typed into a field that does
  not hide it can be read there.

Tried here on an Android 16 emulator and an iOS 26.5 simulator with the
example cards: both videos were kept and play on the run's page. Not tried: a
real phone, and a run longer than three minutes, which is tested with a
stand-in recorder only.

### Logs of a run

A run can keep what was asked of the internet and what was written down while
its card ran. Each is a file under `.sentinel/runs/<run id>/`, linked from the
run's page, with the values of the card's secrets written as dots.

| What | For | File | Setting |
|---|---|---|---|
| Network log of the browser | Web cards | `browser.har` | `network_log` |
| Console of the browser | Web cards | `console.log` | `console_log` |
| Network log of the device | Android cards | `network.har` | `network_log` |
| Log of the app | Android and iOS cards | `device.log` | `device_log` |

```toml
[tool.sentinel.capture]
network_log = true     # off unless set
console_log = true     # off unless set
device_log = false     # on unless set
```

- **The network log of a browser** holds every request of the session with
  what was sent and answered: a HAR file, which browsers and API tools open.
  The browser writes it itself, so nothing is installed for it and no proxy is
  involved. A body that is not text, such as a picture, is noted and not
  kept, and a body is kept up to 64,000 characters.
- **The console** holds what the pages wrote to it, with how serious each line
  is and where in a script it came from, and the errors of scripts that
  nobody caught. A run whose pages wrote nothing keeps no file.
- A card that is checked in several languages opens a browser for each: it
  keeps one of each file per language, such as `browser-de-DE.har`.
- The network log of an Android device and the log of an app are described
  under [Devices](#devices).
- An iOS run keeps no network log. A simulator uses the Mac's own network, so
  reading it means setting the Mac's proxy, and Sentinel leaves the Mac's
  settings alone. The [Network log](#network-log) page lists how to read a
  simulator by hand.

**Choosing for one run.** **Keep** beside the Run buttons of a card says what
the next run keeps: video, network log, console, log of the app. It starts as
**As the Settings and the card say**; switch that off to choose. The choice is
your own, stays for the runs that follow, and goes before what the Settings
and the card say. From the command line:

```bash
uv run sentinel run my-card --keep video,network,console
uv run sentinel run --keep none          # keep nothing, whatever the settings say
```

Tried here in Chrome and Chromium with the demo site: the requests with their
bodies and a line of the console were kept, a secret was written as dots, and
the choice beside **Run** was passed to the run.

## Test data

The **Test data** page has two tabs. **Variables** keeps values per
environment: see "Secrets and variables". **Made-up person** makes up a person
for filling in forms: first and last
name, phone number (with and without the country's code), address, city, postal
code, region, e-mail address, date of birth, a UUID and a random number of a
length you choose, each with a Copy button. Names and addresses come from the
Faker library and look as they do in the chosen country; 35 countries are
offered, the ones Faker has addresses and phone numbers of their own for.
E-mail addresses use `example.com`, a domain kept for examples, unless you give
your own. Phone numbers follow the country's pattern but are not checked
against a real numbering plan.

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

## Cost

Measured on the demo card with the Claude CLI's default model at the time
(Opus 5.5): about 2,300–3,000 input and 170–300 output tokens per compiled
step, roughly $0.015–0.02. Replays cost nothing. To spend less, set a smaller
model:

```toml
[tool.sentinel.claude]
model = "haiku"
```

## Settings

All settings live under `[tool.sentinel]` in `pyproject.toml`, so the web app,
pytest and CI share them. The Settings page edits the common ones (browser and
its program, device and window size, the implicit wait, internet connection,
user agent, screenshots, video, Claude model, effort, budget cap, outline size,
the environments on offer) and writes them back to that file, leaving the rest of it alone. A card can
take over the browser, device, connection, wait and user agent for itself.

## Versions and releases

Sentinel has one version, written in `pyproject.toml` and read from there by
`sentinel --version`, by `sentinel.__version__`, by the **System** page and by
the top bar of the web app, which shows it under the name.
The numbers are `MAJOR.MINOR.PATCH`: the first changes when cards written for
the version before stop working, the second when something is added, the third
when something is only fixed.

Nobody raises the version by hand. A release is made by a pull request:

1. In the pull request, write what changed under `## [Unreleased]` at the top
   of `CHANGELOG.md`.
2. Give the pull request one label: `release:patch`, `release:minor` or
   `release:major`.
3. Merge it into `main`.

The **Bump Version & Release** workflow then does the rest: it raises the
version in `pyproject.toml` and `uv.lock`, turns `[Unreleased]` into the new
version with today's date, commits that to `main`, tags the commit (`v1.2.0`)
and publishes a GitHub Release whose notes are that section of the changelog.
Then it builds the package from the tag, checks that it installs and runs in
an empty folder, publishes it to PyPI and attaches the built files to the
GitHub Release.
A pull request without a release label is merged without a release, and its
changelog lines wait under `[Unreleased]` for the next one. The workflow can
also be started by hand from the Actions tab.

| Workflow | When | What it does |
|---|---|---|
| `bump-version.yml` | A labelled pull request is merged, or by hand | Version, changelog, tag, GitHub Release, package on PyPI |
| `pr-version-check.yml` | Every pull request | Fails if the version would go backwards |
| `auto-assign-author.yml` | A pull request is opened | Assigns it to its author |
| `tests.yml` | Every pull request and push to `main` | Style, lint, security checks, the full tests, the example cards, a fresh install of the built package |

**Publishing to PyPI stores no password or token.** PyPI is told once, under
the project's *Publishing* settings, to trust this repository's
`bump-version.yml` workflow in the `pypi` environment ("trusted publishing").
The workflow then proves who it is with a short-lived identity from GitHub.
If the publish job fails, fix the cause and press **Re-run failed jobs**: the
version is not raised a second time.

The package holds the code, the guide, the demo site, the changelog and the
example cards. The example cards are named one by one in `pyproject.toml`, so
that nothing from `cards/local/` can ever be taken along; a test fails when a
new example card is not added there.

A released version can also be installed straight from its tag:

```bash
uv add "git+https://github.com/AlirezaSoltaniJazi/shirdal-sentinel@v1.1.0"
```

The System page also lists the versions of Playwright, pytest and the other
libraries, of Python and of the Claude command, and its **Check for newer
versions** button asks the Python package index for the newest release of each
library and of Sentinel. Only names are sent. Its
[platform health check](#platform-health-check) says what each platform still
needs on this computer, and lists the browsers with their versions.

## Limits

- Sites with bot protection may block automated browsers. DuckDuckGo refuses
  a headless browser (error 418) but works in a visible one, so keep the
  bundled DuckDuckGo card headed. Google serves a CAPTCHA either way.
- The page outline sent to Claude grows with the page. A heavy page such as a
  search results page can reach the `snapshot_max_chars` cap (about 12,000
  input tokens per compiled step). To keep it small, wrappers that carry no
  meaning are left out and a long table shows its first 5 rows cell by cell,
  the next 40 as one line each, and the rest as a count. A step that must act
  on a row further down needs the table filtered or searched first.
- The page outline covers the main document, open shadow DOM and visible
  iframes (up to 8 frames, 3 levels deep). A locator inside a frame carries a
  `frame:` list of iframe selectors. Accessibility scans still cover the main
  document only.
- Safari is tested through WebKit, its engine. The Safari app itself, and
  Internet Explorer, cannot be driven.
- A browser's version cannot be picked from a list: see "Browser version".

## Layout

```
src/sentinel/
  models.py          card, step and compiled-instruction models
  cards.py           reading and writing *.card.yaml, permanent and personal
  accessibility.py   the WCAG versions and levels a scan can check
  platforms.py       the platforms a card can test, and which are built
  testdata.py        made-up people and addresses for the Test data page
  project.py         sets up a new project: example cards, .gitignore
  secrets.py         a card's secrets: read when it runs, hidden in reports
  variables.py       variables per environment, secrets encrypted
  system_info.py     the versions of Sentinel and its libraries, and what is newer
  health.py          the platform health check: what each platform needs here
  devices.py         the emulators, simulators and phones of this computer
  inspector.py       a device's screen as a picture, and the locators of what is on it
  inspector_web.py   the same for a page in a browser
  localization.py    finds localization problems in the texts of a page
  languages.py       the languages offered for localization checks
  recording.py       turns a recorded flow into the steps of a card
  favorites.py       the cards you starred
  demo.py            serves the demo site
  demo_api.py        the API of the demo shop
  demo_app/          the demo apps for Android and iOS, built from demo_app/ at the top
  engine/            driver (Playwright), locators, executor, runner, sessions,
                     api.py: the requests and checks of the API platform,
                     appium.py, app.py, android.py, ios.py and device.py:
                     apps on a device
  compiler/          Claude CLI adapter, prompts, compiler
  pytest_plugin.py   collects cards as pytest tests
  check.py           static card checks for the pre-commit hook
  runs.py            run history (SQLite)
  reports.py         numbers behind the dashboard
  ui/                web app (NiceGUI)
  demo_site/         pages used by the demo cards and the tests
cards/               permanent cards, committed (the examples live here)
demo_app/            source and build scripts of the demo apps (android/, ios/)
cards/local/         your personal cards, never committed
tests/               unit and real-browser tests
CHANGELOG.md         what changed in every release
.github/workflows/   tests, the version check and the release workflow
```

The engine talks to the browser only through the `BrowserDriver` interface in
`engine/driver.py`, so the browser layer can be replaced without touching
cards, the compiler or the web app.

## Checks before commit and push

```bash
uv run pre-commit install     # once per clone
```

| When | What runs |
|---|---|
| Every commit | Whitespace and file hygiene, YAML/TOML syntax, merge-conflict markers, large files, private keys, leftover `breakpoint()` calls; `uv.lock` in sync; autoflake, Black, pylint; Bandit (high severity); `sentinel check` on changed cards; the fast tests |
| Every push | `pip-audit` for known vulnerabilities in dependencies |
| On GitHub, every pull request and push to `main` | All of the above; the full test suite in real browsers; the example cards replayed; a fresh install of the built package |

`sentinel check` blocks a commit when a card file is invalid, has an empty step
or duplicate step ids, names no profile in profile mode, or contains a step that
Claude repaired and nobody has reviewed. It warns, without blocking, about
uncompiled steps, a card that does not start with a navigate step, and a typed
value that looks like a secret.

```bash
uv run sentinel check                                        # all cards
uv run pre-commit run --all-files                            # commit checks
uv run pre-commit run --all-files --hook-stage pre-push      # push checks
uv run pytest tests                                          # the full tests: about 880, about 10 minutes
```
