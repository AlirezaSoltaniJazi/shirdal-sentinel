# Browser, window and sessions

Part of the [Sentinel documentation](../README.md#documentation).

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

**Hide the automation flag (experimental, for testing only).** Every modern
browser has a small value, `navigator.webdriver`, that any site can read with
one line of JavaScript. The browser sets it to `true` itself when a program
such as Playwright, Selenium or Sentinel starts it: the web standard for
browser automation (W3C WebDriver) asks for that, so a site can know that a
visit is automated. What the site does with it is its own choice: ignore it,
count it as one clue, or block.

With `[tool.sentinel.browser] hide_webdriver = true`, or the switch **Hide the
automation flag** in the **Browser** tab of the Settings page, a page reads
`false` there. It is off unless you turn it on, and it is meant for testing a
site you run that checks this flag. Bot protection that looks at more than the
flag still sees an automated browser. It works in the browsers on your
computer, not in an app or browser on a phone, and it may change or go away
in a later version.

**Internet connection.** `network`: `strong` (not slowed down, the default),
`medium` (1.6 Mbit/s, 150 ms delay), `weak` (500 kbit/s, 400 ms delay) or
`offline`. Offline works in every browser; slowing the connection down is
something only Chrome, Edge and Chromium can be told to do, and a run in
another browser says so and does not start. A step can change the connection
in the middle of a card (see [Actions on the browser itself](steps.md#actions-on-the-browser-itself)).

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
