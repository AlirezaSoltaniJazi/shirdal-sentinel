<p align="center">
  <img src="https://raw.githubusercontent.com/AlirezaSoltaniJazi/shirdal-sentinel/main/src/sentinel/assets/logo.png" alt="Sentinel logo: a griffin on a shield" width="160">
</p>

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
| Request | `GET /api/records?genre=Jazz` (see [API cards][api-cards]) | Never |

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

### The computer Sentinel runs on

| | macOS | Linux | Windows |
|---|---|---|---|
| Web and API cards | Yes | Yes | Yes |
| Android cards | Yes | Yes | Yes, not tested on a device |
| iOS cards | Yes | No | No |

Sentinel is written on macOS. Every change is tested on Linux (Ubuntu on
x64) and on Windows: the tests, and the example web and API cards in a real
browser. Android cards run on an emulator on the Linux runner; on Windows the
code for devices is tested with stand-ins for `adb` and Appium, not with a
device.

iOS cards run only on a Mac, because Xcode, which runs the simulators and
talks to an iPhone, runs nowhere else. They can be written on any computer and
run on a Mac, or in CI on a macOS runner.

On Linux, the Android emulator needs KVM. Google Chrome and Microsoft Edge
have no build for Linux on ARM, and the WebKit that Playwright downloads is
made for Debian and Ubuntu.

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
(`platform: web`). See [API cards][api-cards],
[Android cards][android-cards] and [iOS cards][ios-cards]. Until a platform is built, its
section says so and takes no new cards; a card or a step of it does not run
and says why, and `sentinel check` warns about it.

Every run and every step result records its platform, and a card's platform is
a pytest marker: `uv run pytest cards -m web`.

## Documentation

Each part of Sentinel has a page of its own under [`docs/`][docs].

| Page | What it covers |
|---|---|
| [Cards][cards] | Kinds of card, permanent and personal cards, data rows, running, the dashboard |
| [Steps, locators and checks][steps] | Locator strategies, assertions, extract steps, waiting, self-healing, comparing two systems |
| [Inspector][inspector] | Press an element on a page or a device's screen and get its locators; take a screenshot or a recording of it, a real iPhone's too |
| [Saved elements][saved-elements] | A library of locators under names, one for each platform and a common one, that steps use by name |
| [Recording a flow][recording] | Do the flow yourself, in a browser or in an app, and get a card |
| [API cards][api-cards] | Requests, checks on an answer, keeping values, data sets |
| [Load testing][load-testing] | An API card run by many virtual users at once: shapes of a run, thresholds, the report, CI |
| [Android cards][android-cards] | Testing an Android app on an emulator or a phone |
| [iOS cards][ios-cards] | Testing an iOS app on a simulator |
| [Devices][devices] | Emulators, simulators and phones, their logs, network and app data |
| [Setting up a Mac for Android and iOS][setup-mac] | What to install for each platform, and the health check that says what is missing |
| [Secrets, variables and test data][secrets-and-variables] | Secrets of a card, variables per environment, made-up people |
| [Accessibility][accessibility] | WCAG scans as a step or while a card runs |
| [Localization][localization] | Checking a site in several languages |
| [Browser, window and sessions][browsers] | Which browser, which device, saved profiles |
| [Evidence: screenshots, video and logs][evidence] | What a run keeps, and choosing it for one run |
| [Screen captures][captures] | Screenshots and recordings of the screen, a web page or a device, their library, notes and arrows drawn on pictures, and videos cut |
| [Running the cards in CI][ci] | Workflows for GitHub Actions, one for each platform, and the action they use |
| [Settings, cost and limits][settings] | Where settings live, what a compiled step costs, what Sentinel cannot do |
| [Working on Sentinel][development] | Versions and releases, the layout of the code, checks before commit and push |

The web app has the same in short, on its **Guide** page.

In other languages: [فارسی][docs-fa] · [العربية][docs-ar] · [Português][docs-pt] ·
[Nederlands][docs-nl] · [Deutsch][docs-de] · [Italiano][docs-it] ·
[Français][docs-fr] · [Español][docs-es] · [Norsk][docs-nb] · [Svenska][docs-sv] ·
[Suomi][docs-fi] · [Čeština][docs-cs]. A page not translated yet opens in English.

[api-cards]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/api-cards.md
[load-testing]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/load-testing.md
[android-cards]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/android-cards.md
[ios-cards]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/ios-cards.md
[docs]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs
[docs-fa]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/fa/README.md
[docs-ar]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/ar/README.md
[docs-pt]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/pt/README.md
[docs-nl]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/nl/README.md
[docs-de]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/de/README.md
[docs-it]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/it/README.md
[docs-fr]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/fr/README.md
[docs-es]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/es/README.md
[docs-nb]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/nb/README.md
[docs-sv]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/sv/README.md
[docs-fi]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/fi/README.md
[docs-cs]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/cs/README.md
[cards]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/cards.md
[steps]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/steps.md
[inspector]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/inspector.md
[saved-elements]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/saved-elements.md
[recording]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/recording.md
[devices]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/devices.md
[setup-mac]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/setup-mac.md
[secrets-and-variables]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/secrets-and-variables.md
[accessibility]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/accessibility.md
[localization]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/localization.md
[browsers]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/browsers.md
[evidence]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/evidence.md
[captures]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/captures.md
[ci]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/ci.md
[settings]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/settings.md
[development]: https://github.com/AlirezaSoltaniJazi/shirdal-sentinel/blob/main/docs/development.md
