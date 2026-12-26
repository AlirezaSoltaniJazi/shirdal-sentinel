# Changelog

All notable changes to Sentinel will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- **Hide the automation flag (experimental, for testing only).** A browser
  that a program controls says so in `navigator.webdriver`, and a site can
  read it. With the switch **Hide the automation flag** in the **Browser** tab
  of the Settings page, or `[tool.sentinel.browser] hide_webdriver = true`, a
  page reads `false` there, in every browser Sentinel opens on the computer.
  It is off by default and is meant for testing a site you run that checks
  this flag; bot protection that looks at more than the flag still sees an
  automated browser.

## [1.43.0] - 2026-12-23

### Added

- **Load tests: an API card run by many virtual users at once.**
  `sentinel load <card>` runs the card's requests and checks again and
  again, each virtual user with its own session, kept values and a
  connection that stays open between its requests, and reports how fast
  the server answered (avg, p50, p90, p95, p99, max), how
  often it failed and how many requests a second it took, for the whole run
  and for each request. A card's new `load:` part says how: the number of
  users, how long, the ramp up and down, a think time between turns, and
  one of seven shapes: `smoke`, `load`, `stress`, `spike`, `soak`,
  `breakpoint` (more users until a threshold breaks, and how many that
  was) or `custom` stages. Thresholds on times, the share of errors and the
  rate, for the whole run or for one request, decide whether it passes,
  and the command ends with `1` when one broke, so a CI job fails with it.
  Every report is kept under `.sentinel/load/`, with the errors by kind,
  every second of the run and each part of it, and `--json` writes it
  where a pipeline keeps it. A run refuses an environment named
  `Production`, `prod` or `live` unless `--allow-production` says so, and
  starts at most 500 users unless `[tool.sentinel.load] max_users` or
  `--max-users` allows more. `sentinel check` checks the load part of a
  card. In the web app, an API card's page has a **Load test** part: the
  settings as a form or as YAML with a chart of the users before the run, a
  **Run load** button, live figures with **Stop**, and a report page with the
  thresholds, charts over the run, each request, each part and the errors.
  `--export html,json,csv,junit`, and **Save as** in the web app, write the
  report as a page that needs nothing else, as data, or as test results for a
  CI server. `sentinel load <folder>` runs every card in it that has load
  settings; `sentinel ci load` writes a GitHub Actions workflow for them, and
  Sentinel's action has a new input, `load`. The new **Performance** page
  lists every load run, shows how a card's times, failures and rate went from
  run to run, sets two runs side by side, and takes in reports from
  elsewhere. `--compare baseline` fails a run that is slower than the one
  chosen as the card's baseline, by more than `--tolerance` allows.
  A new example card, **Example: Record shop API, load test**, runs
  against the demo site. See [Load testing](docs/load-testing.md).

- Dependabot looks once a week for newer versions of what Sentinel is built
  on, and opens pull requests for them: the Python packages named in
  `pyproject.toml` and held in `uv.lock`, and the actions used by the
  workflows and by Sentinel's own action. The minor and patch versions of the
  packages come in one pull request, each major version in one of its own,
  and the actions in one.

### Security

- docutils, which the web app brings in, is raised to 0.23.2: 0.23 has two
  known flaws (CVE-2026-144963 and CVE-2026-144966).

## [1.42.0] - 2026-12-21

### Added

- **A keyboard shortcut takes a screenshot from any page.** Set it on the
  Settings page, under **Screen captures**: click the box under
  **Screenshot shortcut**, then press the keys, which the box shows as they
  are held. A shortcut is `Ctrl`, `Alt` or `Command` held with another key,
  or a function key, and it is kept for the browser, as a theme is.
  Pressed on any page of Sentinel, it makes the browser ask which screen,
  window or tab to capture, and the picture is shown over the page: drag
  over the area to keep, or press `Enter` to keep the whole picture. `Esc`
  takes no screenshot. The keys are heard while a page of Sentinel is in
  front: a browser gives a page no keys that are pressed elsewhere.

### Changed

- **The Settings page has a tab for each section**, so none is scrolled to:
  Appearance, the browser, the device, evidence,
  screen captures, Claude, phones and environments. **Save settings** still
  saves every section of the project together, from any of their tabs, and
  `/settings?tab=evidence` opens a tab by its name.

## [1.41.3] - 2026-12-11

### Security

- **NiceGUI 4.2, which no longer reads what a browser sends with orjson.**
  The web app is built on NiceGUI, and NiceGUI read every message of a
  browser with orjson. orjson has four known flaws and no release that
  mends them (PYSEC-2026-4403 to 4406): among them two that write past the
  end of a buffer. NiceGUI's own advisory, rated high, says that every such
  message reaches them (GHSA-v8r2-w4jh-4x2g). NiceGUI 4.2.0 reads them with
  meteorjson, a fork of orjson by Trail of Bits with the flaws mended.
  Sentinel now asks for NiceGUI 4.2.0 or newer, which also mends two more
  flaws of NiceGUI's own. Start `sentinel ui` again after upgrading.
- **No version with a known flaw is accepted any more.** Sentinel asked for
  `cryptography` 46 or newer and NiceGUI 2.0 or newer, and for `mitmproxy`
  12 or newer with the `network` extra. An install that already held such
  old versions kept them, with the 13, 24 and 3 advisories known against
  them. It now asks for `cryptography` 50.0.0, NiceGUI 4.2.0 and
  `mitmproxy` 12.2.2, the first of each that has none.
- The audit of what Sentinel is built on leaves nothing out again. Since
  1.41.2 it had passed over the four flaws of orjson, which could not be
  mended from here.

## [1.41.2] - 2026-12-11

### Fixed

- **An iOS app that is emptied before a run starts again.** On a simulator,
  `clear: true` deleted the folders an app is given when it is installed,
  `Documents` and `tmp` among them, and iOS made only `Library` anew. An app
  that keeps a file under `Documents` then stopped as it started, at every
  start until it was installed again. With an app file, the app is now
  removed and installed again, which makes `clear` work on a real iPhone as
  well. Without one, the folders are put back after the app was emptied.
  What an app put in the keychain stays either way. An app that cannot be
  removed is not installed over itself, where it would keep what it has, and
  an install that fails says that the app was removed first.
- **A picker wheel is turned.** `select` and `fill` on a picker wheel of an
  iOS app set its value: a country, the month of a date. iOS lists no rows
  to touch, so `select` said the list had no such option, and `fill` typed
  into whatever field had the keyboard. The wheel is now handed its value
  and read back, because iOS leaves a wheel where it stands, without a
  complaint, for words it does not know. A value written in other capitals
  than the wheel shows it is found row by row, and so is the row of a wheel
  that stopped next to it. Only the same words are the same value: a wheel
  left on `70.5` does not pass for `70`, though a clock's "3 o'clock" is
  `3`. `select` on a field that opens a wheel turns that wheel, also when
  it comes up on the row that is asked for, of which an app hears nothing
  until the wheel is turned.
- An XPath that counts through everything it finds, such as
  `(//XCUIElementTypePickerWheel)[2]`, finds it in an app. It found nothing.
- **A code typed into boxes is typed.** `type` and `fill` failed on iOS with
  "unable to find an element using '(null)'" where an app keeps its input
  out of sight, as behind the six boxes of a one-time code: iOS names no
  field as having the keyboard there. The text now goes to the element the
  step found, or to the one field it holds, and an element that takes no
  room on the screen is not touched first. `fill` empties boxes that have
  no text of their own key by key, and Return after it is pressed in the
  same element.
- **A long page no longer makes a swipe take nine seconds, and `scroll_to`
  reaches its end.** An iOS screen with a long web document takes five
  seconds and more to describe itself. A swipe read it only to learn how
  large the screen is, and `scroll_to` with `top` or `bottom` read it twice
  for each of its eight swipes, which did not reach the end. After a swipe,
  Appium also waited for the page to stop gliding, and five seconds more
  when it had not stopped after two. A swipe now reads nothing and watches
  the screen come to rest in pictures of it, and `scroll_to` flicks the page
  until a picture shows that it no longer moves, for two minutes at most.
  Where no picture can be taken, or the screen never comes to rest, the
  screen is read as before.
  On a page 58 screens long, on a simulator: a swipe step takes 4 s where it
  took 9, and the bottom is reached in 44 s where three minutes did not
  reach it.
- A search for an element by scrolling reads the screen once for each swipe,
  on Android as well. It read it three times.
- **The video of a simulator lasts as long as its run.** Xcode's recorder
  writes a picture only when the screen changes. A run on a screen that
  stayed the same kept a `device.mp4` of one picture, 0.07 s long, and every
  run lost what the screen showed unchanged at its end. The last picture is
  now held until the recording was stopped, with nothing encoded anew. When
  that cannot be done, or the recorder had stopped before the run was over,
  the closing lines of the run say so, and so does the Captures page.
- An iOS app that a run installed a moment ago is given five seconds to be
  listed before opening it fails. On a simulator that had never held the
  app, iOS once answered "Unknown application" to that.

## [1.41.1] - 2026-12-11

Tagged, but never published. GitHub stopped answering while this release
was being made, so it has no release page and did not reach PyPI. What it
was to bring is in 1.41.2.

## [1.41.0] - 2026-12-10

### Added

- **Runs to keep**, under Settings › Evidence. Runs were never removed: their
  folders, with videos, pictures and logs, and the run history only grew.
  With a number there, all but that many of the newest runs are deleted
  after each run. It is 0 at first, which keeps every run as before; in
  `pyproject.toml` it is `keep_runs` under `[tool.sentinel.capture]`.

### Security

- **The web app answers only to its own address, and only to its own pages.**
  It has no sign-in and listens on this computer only, yet a page from
  anywhere, open in the same browser, could still reach it. By pointing a
  name of its own at this computer, such a page could drive the whole web
  app: run cards, read what the runs kept, export the secrets. And any page
  could send it a file of up to 4 GB to keep. A request sent to a name that
  is not this computer's is now refused, and so is one that changes
  something, or opens the line the pages talk over, and comes from another
  address. To reach the web app by another name, such as that of a proxy in
  front of it, start it with `sentinel ui --allow-host <name>`.
- **A network log kept with a run has no tokens in it.** The values of a
  card's own secrets were already written as dots. What no card names was
  not: the `Authorization` of every request, the cookies, the token a
  sign-in answered with, a token in an address. They stood in the log of
  the browser and of the device, in the run's folder, which the CI workflows
  keep as an artifact when a card fails. They are now written as dots as
  well. A log saved by hand, with `sentinel network --save` or from the
  Network page, is whole as before.
- **An API card hands its token to the server it asks, and to no other.** A
  server that was asked with an `Authorization` header, a cookie or an API
  key could answer "ask over there", and the request sent over there took
  them along. They now go along only when the redirect leads to the same
  server, and a redirect that leaves the web (`ftp:`) is not followed.
- A packed answer to an API card is unpacked no further than an answer is
  read: five megabytes. A few thousand bytes from a server could unpack
  into gigabytes of memory.
- The id of an app, written on the App data page or after `sentinel appdata`,
  may hold only what an id is made of. It goes into a line that the shell of
  the device reads, where anything after it would have been run as well.
- A database copied from an app is opened as a file this computer did not
  write: what its views and triggers say is not run on trust.
- A sign-in form's password is hidden in a kept network log like one sent as
  JSON: most sign-in pages send a form.
- What is sent to the web app as a picture and is none is refused, where it
  was kept under a picture's name.
- The workflow that publishes Sentinel to PyPI names the actions it uses by
  their commit and not by a tag, which can be moved to other code. The
  workflows that test a pull request run with a token that can only read.

### Fixed

- **The Profiles page no longer freezes the web app.** Every two seconds,
  for as long as the page was open, it read every card file once for each
  profile. With five profiles and a hundred cards the whole web app stood
  still for most of every two seconds, in every tab. It now looks only at
  which profiles there are and whose browser is open, and reads no card.
- **A card file is read again only when it changed.** The board, the search,
  the dashboard and five other places read and checked every card file each
  time they were asked. They now get the card as it was last read.
- The board asks for the latest run of each card with one question that the
  database answers from its index. It used to load the last 500 runs with
  all their steps, and a card that last ran before those showed as never
  run. Run lists that put the newest first have an index for that.
- The tables of the run history are looked at once, and not with every
  question, and every open page looks at the file of the variables only
  when it was written.
- A card that is read in the moment it is being saved is read again, where
  the page could be handed an empty or a half card.
- On Windows a Claude installed with pnpm, yarn or an older npm is started
  too: their script names its folder another way than npm's does.
- An API card's redirect to the same server keeps its token when one address
  names the usual port and the other does not.
- A recording that the browser was still sending when its tab was closed
  left its half file, of up to 4 GB, in the folder of the captures for good.
  It is removed.
- Starting an emulator left its log file open in Sentinel, one more with
  each start. And the copies of an app's files that the App data page keeps
  while it is open are thrown away when the web app stops, not only when
  the tab is closed.

## [1.40.0] - 2026-12-09

### Added

- **Sentinel runs on Windows.** Web and API cards run there as they do on
  macOS and Linux, and every change is now tested on a Windows machine too:
  the tests, and the example cards in a real browser. Android cards need
  nothing more than the Android SDK and Appium; their code is tested on
  Windows with stand-ins for a device. iOS cards need a Mac on every system.
  The README has a table of what runs where.
- The GitHub action runs on a Windows runner: `runs-on: windows-latest` in a
  workflow that `sentinel ci` wrote is all it takes.

### Fixed

- **iOS says that it needs a Mac.** On Linux and Windows the Devices page and
  `sentinel devices` told a person to install Xcode from the App Store, and a
  run of an iOS card asked for Appium or a running simulator. All three now
  say that iOS devices need a Mac, and that the cards can still be written
  there and run on a Mac or on a macOS runner. A card that names its device
  still runs through an Appium that answers, such as one on a Mac.
- The package no longer says it runs on every operating system. It names
  the three it is tested on.
- **The health check speaks for the system it runs on.** On Linux and Windows
  it gave a Mac's commands (`brew install`, `export`, "add the line to
  ~/.zshrc") under a warning that they might not fit. It now names what works
  there: `setx` on Windows, the start file of the shell on Linux, `winget` for
  Node.js and Java on Windows, and no command where no single one fits every
  Linux. The warning is gone.
- On Windows the health check finds Chrome and Edge where Windows installs
  them and reads their version from the folder beside the program. It finds
  `java.exe` under `JAVA_HOME`, and the Java of an Android Studio installed
  on Windows or Linux. A command it gives is quoted for the Windows command
  line.
- On Linux the health check looks for KVM, which the Android emulator needs,
  and says when it is missing or when the user may not use it. It says that
  Chrome and Edge have no build for Linux on ARM, in place of "not installed".
- An Android emulator started on a Linux machine with no screen is started
  without its window. Asked for a window there, it ended at once and only its
  log said why.
- **Windows: the Android SDK, mitmproxy and Claude are found.** `adb` and the
  emulator are found in the SDK by their Windows names (`adb.exe`), and the
  SDK is looked for where Windows keeps it, under the user's `AppData`.
  `mitmdump.exe` is found beside Sentinel's own Python. A Claude installed
  with npm is a script there, `claude.cmd`, which the compiler could not
  start though it said Claude was installed: it now starts what the script
  starts, and says plainly when it cannot.
- **Text to and from other programs is UTF-8 on every system.** On Windows
  `sentinel health` and `sentinel devices` ended with an error when their
  output went to a file or to another program, as it does in CI: the code
  page of Windows has no tick. A step written in Persian, Arabic or with an
  emoji could not be sent to Claude. The name of an app or a phone that `adb`
  gave came back as other letters, or ended the listing. All of these now
  read and write UTF-8, and a run started from the web app does too.
- On Windows, trusting the proxy's certificate on an Android emulator failed:
  the script sent to the device was written with the line ends of Windows,
  which the shell of the device does not take.
- **Windows: what Sentinel starts, it stops.** **Stop** on a run on several
  devices or browsers raised an error and left the run going; it now ends
  the run and its lanes. An Appium that a run started is ended with its
  server, which used to keep its port. The proxy of the network log leaves
  when the Sentinel that started it is gone, as it does elsewhere. An
  emulator started from Sentinel goes on when Sentinel's terminal is closed.
- On Windows, **Pause** and **Stop** no longer fail when the run reads their
  file at that moment, and deleting a profile whose browser a run still has
  open says to close it first.
- On Windows, a file of an app whose name has a colon, a question mark or a
  backslash can be copied from an Android device: the copy gets a name
  Windows can keep, and stays inside the folder of the copies.
- The web-app shortcuts a company-managed Chrome leaves behind for a
  throwaway profile are cleared on Linux and Windows too, from the
  applications of the desktop and from the Start menu. Not tried against a
  managed Chrome on either system.
- `sentinel ci` names the files it wrote with `/` on Windows too, as they are
  written everywhere else.

## [1.39.0] - 2026-12-07

### Added

- **Capture from the Inspector, a real iPhone too.** The Inspector has
  **Take a screenshot** and **Start recording** beside **Look again**. They
  capture the page or the device it shows into the Captures library, named as
  the Captures page names its captures. A real iPhone, which the Captures page
  cannot reach, is recorded by Appium. An Appium that Sentinel starts is lent
  the FFmpeg that comes with Sentinel when the computer has none, so it needs
  no extra install. Appium's clock for such a recording can run fast or slow,
  so Sentinel plays the video at the speed it was recorded.

### Fixed

- The Inspector's picture of a page or a screen has a text alternative for
  screen readers.

## [1.38.0] - 2026-12-06

### Added

- **Cut a recording.** **Cut**, on a video in the Captures library, opens a
  cutter to trim the video's ends, take parts out of it and keep or drop its
  sound. Each time can be typed in seconds or taken from the moment the video
  is paused at, and a bar under the video shows the parts kept. While it
  plays, the parts cut out are skipped, so it plays as it will be saved.
  **Save** keeps a new video with `-edited` in its name, in the format Settings
  names, and the original stays as it was. The cuts are kept in the captures
  folder, so opening the cut video again lets you change them. FFmpeg, which
  comes with Sentinel, does the cutting.

## [1.37.0] - 2026-12-06

### Added

- **Draw on a screenshot.** **Edit**, on a picture in the Captures library,
  opens an editor to draw arrows, boxes, circles, pen lines, a marker, notes,
  numbered steps, a tick, a cross and other icons on it, and black boxes over
  private details. A shape can be moved, resized, turned and recoloured
  afterwards; the Delete key removes it, and `Ctrl+Z` undoes. **Save** keeps a
  new picture with `-edited` in its name, in the format Settings names, and the
  original stays as it was. The shapes are kept in the captures folder, so
  opening the edited picture again lets you change them. The editor is built
  on Fabric.js, which comes with Sentinel.

## [1.36.0] - 2026-12-06

### Added

- **Screenshots and screen recordings, kept in a library.** A new page,
  **Captures**, under **Results** in the menu, takes a screenshot or records
  the screen. It can capture the whole screen, a window or a tab, a web page
  opened in the browser a card runs in, a running Android emulator or phone,
  or a running iOS simulator. A capture is named `image` or `video`, the time
  to the second, then the device and its system, the browser and its version,
  or the computer's system. Below, the library shows every capture, the newest
  first, to open, play, download or delete. **Settings › Screen captures**
  chooses the folder, `.sentinel/captures` at first, and the formats: PNG,
  JPEG or WebP for pictures, and MP4, WebM or GIF for videos. FFmpeg comes
  with Sentinel through the `imageio-ffmpeg` package, so nothing more is
  installed. The screen of a real iPhone is not captured yet.

## [1.35.1] - 2026-12-06

### Fixed

- **Open browser on the Profiles page now says when the browser could not
  open.** It used to say "Browser opened" every time, even when the browser
  chosen in Settings, such as Google Chrome, was not installed, and then
  nothing opened. The page now waits a few seconds for the browser. If it
  fails, a red notice says why and how to fix it, for example the command
  that installs the browser, and stays until you close it. "Browser opened"
  shows only when the browser is really open.
- The **Close** button of a notice is now in the notice's text colour, so it
  can be read on a red or yellow notice.

## [1.35.0] - 2026-12-06

### Added

- **Check one page for accessibility or localization, without a card.** A
  new group of the menu, **Checks**, has two pages. **Accessibility** scans
  one web page against the standard and level you choose. **Localization**
  opens one web page in its main language and in each target language, and
  lists what is not translated, broken or in the wrong format, language by
  language. Both open the page in the browser a card runs in, with a saved
  profile for a page behind a sign-in, and show what they found as a run's
  report does. **Keep as a card** saves the check as a card, to run it again
  or in CI. Both work on web pages: their scans read a page's HTML, which an
  app on a device does not have.

### Fixed

- **The coloured labels of a report can be read by everyone.** The words of a
  coloured label, such as **Critical** or **not translated**, stood out from
  their pale background by less than the 4.5 to 1 that WCAG AA asks for. They
  are a little darker now on a light page, and a little lighter on a dark one.
  **How to fix** of an accessibility problem moved from the line that opens
  the problem into the part that opens: a link inside that line was one
  control inside another, and too small to press easily.

## [1.34.0] - 2026-12-06

### Changed

- **Test distribution has a page of its own, and a card runs on several
  devices from its own page.** The form that runs cards on several devices or
  browsers sat at the foot of the Devices page, where it was easy to miss. It
  is now the **Test distribution** page, under **Run** in the menu. The
  Devices page has a tab for Android and one for iOS, and opens on the one
  used last. On a card's page, the arrow beside **Run** offers **On several
  devices or browsers…**: it runs that card on the devices or browsers of its
  platform, one after another or all at once.

## [1.33.0] - 2026-12-06

### Changed

- **The pages are in a menu down the side, in groups.** The bar at the top
  had grown too long for the pages and wrapped onto a second line. Now a menu
  down the side holds them in groups: **Build** (Cards, Locators, Test data,
  Profiles), **Run** (Devices) and **Results** (Runs, Dashboard), with Guide,
  Settings and System at its foot. The bar at the top keeps what serves every
  page: the search, the environment and the light and dark switch. In a
  window narrower than 1024 pixels the menu folds away, and the menu button
  opens it. In Persian and Arabic it stands on the right.

## [1.32.3] - 2026-12-06

### Fixed

- **A card's page shows its whole name and every button.** The name now has a
  line of its own and wraps when it is long, and the buttons go under it and
  wrap in a narrow or zoomed-in window. Before, a long name was cut off, and
  the buttons could run past the edge of the window.

## [1.32.2] - 2026-12-06

### Fixed

- **A slow first start on a fresh machine no longer fails the run.** The
  first time, Appium can take over a minute to load on a new CI runner:
  Sentinel now waits for it up to 120 s, not 45 s. The action also wakes the
  simulator service before it looks for an iPhone; on a cold macOS runner
  that could take longer than the listing waits, which then found no
  simulator and failed with *No device called ''*. When a runner has no iPhone
  simulator, the action now says so.

## [1.32.1] - 2026-12-06

### Fixed

- **`sentinel ci` runs the project's own cards folder.** The workflows it wrote
  always ran `cards`, so a project whose settings name another folder, such as
  `cards_dir = "tests/e2e"`, got workflows that failed. They now run the folder
  the settings name.

## [1.32.0] - 2026-12-06

### Changed

- **A run on several devices runs only the cards of the platforms picked.**
  Pick two Android emulators, and only the Android cards run: the web and iOS
  cards are left out, and the plan names them. Before, they ran too, on what
  the settings name. API cards need no device: `--on api`, or **API** in the
  panel of the Devices page, runs them once.

### Fixed

- **`--plan`, `--mode` and `--balance` need `--on`.** Without it they were
  ignored, so `sentinel run --plan` ran every card instead of showing a plan.
  The command now says what is missing and runs nothing.
- **A device named twice runs once.** `--on Pixel_9 --on android:Pixel_9` made
  two lanes on one emulator, which then drove the app twice at once.
- A path given to `sentinel run --on` that is not there is read from the
  folder the command ran in, as without `--on`.
- **The Real devices section of each translated Devices page is linked
  again.** Its English name had stayed above the section added before it; a
  test now checks every such name.
- **The panel says *fiches* in French**, as the rest of the app does, and
  speaks as *tú* in Spanish.

## [1.31.3] - 2026-12-06

### Fixed

- **The guide covers runs on several devices and CI.** In every language, it
  now explains the **Run cards on several devices** panel and the **Stopping**
  state of the Devices page, and lists `sentinel run --on … --mode spread` and
  `sentinel ci` among the commands.
- **The CI page names a release that has the action.** *Running the cards in
  CI* showed the action at v1.30.0, a release without it, so a workflow copied
  from the page failed. It now shows v1.31.0, and a test checks the version
  the docs give.

## [1.31.2] - 2026-12-06

### Fixed

- **A run on several devices no longer passes when a card file is broken.**
  `sentinel run --on`, and the panel of the Devices page, left out a card file
  that did not load, or a path that was not there, and could end with every
  card passed. Those now go to pytest, which says what is wrong with them,
  and the run fails, as a run without `--on` does. `--plan` lists them too, and
  a run with no cards at all says so and fails, as pytest does.

## [1.31.1] - 2026-12-06

### Fixed

- **A stopping Android emulator shows once, as stopping.** For a second or two
  after Stop, adb still lists an emulator but no longer says which one it is.
  The Devices page showed it twice then: off with a Start button, and again
  under its serial, such as `emulator-5554`, as starting with a Stop button. It
  now shows one row, stopping, until adb stops listing it, and the count of
  devices stays right.

## [1.31.0] - 2026-12-06

### Added

- **Workflows for running the cards in CI.** `sentinel ci` writes GitHub Actions
  workflows into `.github/workflows/`, one for each platform. Web cards run in a
  browser, API cards with none, Android cards on an emulator, and iOS cards on a
  simulator on macOS. They use the new action of Sentinel's repository, which
  installs Sentinel and what the platform needs (the browser, or Appium and its
  driver), then runs the cards of that platform, with inputs for the cards, the
  browser, tags and the environment. See *Running the cards in CI* in the docs.

## [1.30.0] - 2026-12-06

### Added

- **Run cards on several devices or browsers.** `sentinel run --on Pixel_9
  --on Pixel_8` runs the cards on both, and so does the new panel of the
  Devices page. `--mode sequential` runs every card on each device, one device
  after another. `--mode parallel` (the default) does the same on all of them
  at once. `--mode spread` shares the cards out, so each one runs once: the
  longest card goes first, to whichever device is free first. A card's length
  comes from its last run times (`--balance time`), its steps, or one each.
  `--plan` shows which device would run which card. Each device runs with its
  own Appium ports, and its own device even when a card names one.

## [1.29.1] - 2026-12-06

### Added

- **The documentation in thirteen languages, first pages.** Settings, the
  browser and sessions, saved elements, iOS cards and recording a flow are
  translated, each language under `docs/<code>/` with an index of every page.
  A page not translated yet is linked in English. The README links each
  language.
- **More of the documentation in thirteen languages.** Evidence and logs,
  accessibility, the Inspector, localization and setting up a Mac for Android
  and iOS are translated too. So are Android cards, secrets and variables,
  and API cards.
- **The whole documentation in thirteen languages.** Cards, steps and
  locators, and devices are translated too, so every page a user reads now has
  its own version in each language. Only the page for people who work on
  Sentinel's code stays in English.

### Fixed

- **A stopped device no longer looks running.** After Stop, an emulator or a
  simulator is shown as stopping, with no Stop button, until the system's tools
  stop listing it; the Devices page looks again every few seconds meanwhile.
  Before, the page kept showing it running, with its Stop button, until it was
  reloaded by hand.

## [1.29.0] - 2026-12-05

### Added

- **The guide in thirteen languages.** The guide is shown in the language
  chosen in Settings, and the search of the top bar looks through it in that
  language. Its sections keep their links, so a link to a part of the guide
  opens the same part in every language.

## [1.28.0] - 2026-12-05

### Added

- **Every page in thirteen languages.** The test cards board and the card
  editor, the dashboard, the runs and their reports, the devices, the device
  log, the network log, app data, the Inspector, the locators, the browser
  profiles, test data, the system page and the guide are translated, with the
  plural forms each language needs. Times such as "5 min ago" and the progress
  of a run follow the language too.

## [1.27.0] - 2026-12-05

### Added

- **The cards in thirteen languages.** What a card shows and asks for is
  translated: its settings, the steps and their options, the data rows, the
  secrets and variables, the accessibility and localization forms, the
  recorder, the results of a step and the platform health check. The pages
  around them follow.

## [1.26.0] - 2026-12-05

### Added

- **Languages.** **Settings › Appearance** chooses the language of the web
  app: English, Persian, Arabic, Portuguese, Dutch, German, Italian, French,
  Spanish, Norwegian, Swedish, Finnish or Czech. The choice is kept for the
  browser. The top bar and the Settings page are translated; the other pages
  follow, and a text with no translation yet is shown in English. Persian and
  Arabic are laid out from the right. The guide, and what a run writes down,
  stay in English.

## [1.25.0] - 2026-12-05

### Added

- **The web app without a mouse.** The first press of Tab shows **Skip to the
  content**; what has the focus has a ring round it; a card and a run open
  from their name, a row of the Network log from its path, and the rows of
  **Every element** in the Inspector, a file of the App data page and a
  screenshot of a step are reached with Tab and pressed with Enter.
- **The web app for screen readers.** Every page says its language and has
  one main heading, and every button that shows only an icon has a name.
- A test scans every page of the web app with Sentinel's own accessibility
  scan, light and dark, and expects it to find nothing.

### Changed

- The colours of a step's type and of how bad a finding is are darker on a
  light page and lighter on a dark one, so that each can be read, and so are grey
  buttons and the comments in the guide's code.
- A browser that asks for less motion gets pages that do not fade in.

## [1.24.0] - 2026-12-05

### Added

- **Colours for colour-blind people.** A switch under **Settings ›
  Appearance** shows passed in blue, failed in orange and "could not run" in
  purple or yellow, on every page. A test works out how each of the three
  kinds of colour blindness sees them and checks that they stay apart.

### Changed

- The green, red and amber of results are darker on a light page and lighter
  on a dark one, so that each can be read: a contrast of 4.5 to 1 or more on
  every theme. Grey results (skipped, stopped, never run) and tags use the
  theme's grey for words.

## [1.23.0] - 2026-12-05

### Added

- **Themes.** **Settings › Appearance** chooses how the web app looks:
  **Shirdal**, gold on black like the logo, or Indigo, Ocean, Plum or Slate.
  Each has a light and a dark side, and the choice is kept for the browser.
  The words of every theme keep a contrast of 4.5 to 1 or more, light and
  dark, which a test checks.

### Changed

- **Shirdal is the look Sentinel starts with.** The indigo look it had before
  is the theme **Indigo**.
- Links in a text have the colour of the theme. They were a blue that was too
  pale to read well on white.

## [1.22.2] - 2026-12-04

### Fixed

- **The Inspector picks the button, and not a piece of it.** On a page, a
  press on a span inside a button picked that span, so the button's test id
  (`data-testid`), id and name were missed and only a long CSS path was
  offered. A press on a part of a button, a link or a field now picks that
  control, and a press on a label picks its field. **Pick only that part**
  gives the piece itself.

## [1.22.1] - 2026-12-04

### Changed

- **A logo.** Sentinel has a logo: the Shirdal, the griffin of Persian myth,
  on a sentinel's shield. It is the web app's tab icon and stands in its top
  bar, and it heads the README.

## [1.22.0] - 2026-12-04

### Added

- **Locators › Speed.** A run writes down how long each step took to find its
  element and which locator found it. The Locators page shows every step's
  usual and slowest time over the latest 300 runs, the slowest step first,
  for all platforms or one, with a search.

## [1.21.0] - 2026-12-04

### Added

- **Time them** on the Inspector tries each locator of a picked element and
  shows how long finding took. In a browser each locator has a time of its
  own. On a device the screen is read once for all of them: the page says how
  long that took, and that no locator is the slow one there.

## [1.20.0] - 2026-12-04

### Added

- **Saved elements**, a library on the Locators page. An element is saved
  under a name, with a locator for the Web, Android and iOS, or a common one
  for every platform that has none of its own. A step uses it with
  `element: its_name`: it never uses Claude, the same steps run on each
  platform, and a change in the library changes every step that names the
  element, with no card to edit. Elements are added on the page, or with
  **Save as an element** on an element picked on the Inspector. The library is
  a file among the cards, `cards/elements.yaml`. `sentinel check` says when a
  step names an element that is not saved or has nothing for its platform.

## [1.19.2] - 2026-12-04

### Changed

- **The README is short now.** It says what Sentinel is, how to install it,
  how it works and which platforms it tests, and lists the pages of the
  documentation. Everything else it held moved, unchanged, to a page of its
  own under `docs/`: cards, steps and locators, the Inspector, recording, API,
  Android and iOS cards, devices, setting up a Mac, secrets and variables,
  accessibility, localization, browsers, evidence, settings, and working on
  Sentinel. Links between them point at the new places.

## [1.19.1] - 2026-12-04

### Added

- **Setting up a Mac for Android and iOS**, in the guide and the README: what
  to install for each platform and how, step by step, with the commands.
  Node.js and Appium for both; Android Studio, the SDK's tools, `ANDROID_HOME`,
  Java, the driver and a device for Android; Xcode, a simulator runtime, the
  driver and a device for iOS; and what the logs need. It ends with the health
  check, which says what is still missing.

## [1.19.0] - 2026-12-04

### Added

- **Logs of a web run.** A run in a browser can keep its network log, a HAR
  file with every request and what was sent and answered, and what its pages
  wrote to the console, with the errors of their scripts. Both are linked from
  the run's page, with the card's secrets written as dots. Switch them on
  under **Settings › Evidence**: the network log setting now covers browsers
  as well as Android devices, and the console has a setting of its own
  (`console_log`).
- **Keep** beside the Run buttons of a card says what the next run keeps:
  video, network log, console, log of the app. The choice goes before what
  the Settings and the card say, and stays for the runs that follow.
  `sentinel run --keep video,network` says the same on the command line, and
  `--keep none` keeps nothing.

## [1.18.0] - 2026-12-04

### Added

- **Video of a run on a device.** An Android or iOS card records the screen of
  its device when videos are on, in the Settings or for the card: the same
  setting web cards have. The video shows on the run's page. It is made with
  the device's own screen recorder on Android and with Xcode's on a simulator,
  so nothing is installed for it. A run longer than three minutes on Android
  comes in parts. A card of an app has **Video recording** in its card
  settings.

## [1.17.0] - 2026-12-04

### Added

- **Recording a flow in an app.** On the Inspector of an Android device or an
  iOS simulator, **Record a flow** opens the app on the screen afresh and
  writes down what is done from the page: a tap on the picture, typed text,
  a swipe, Back, Home and Enter, each as a step with the locators of the
  element it touched. A check is added from a picked element. **Stop and
  save** makes a new card of the steps, which replays with no AI. The tap
  that only put the cursor in a field is dropped, Enter after typing becomes
  part of that step, and a password is kept as a secret of the card.
- **Record a flow** on the Cards page leads to the Inspector from an Android
  or iOS section.

## [1.16.0] - 2026-12-04

### Added

- **The Inspector looks at a page in a browser too.** Press **Inspector** on
  the Cards page, type an address and press **Open**: the page shows as a
  picture. Press an element to see what it is and the locators that find it
  and nothing else, and **Add to a card** to make a step of it that never uses
  Claude, in a card of yours or a new one that opens the page first. Click the
  page, scroll, type, go back and load it again from the picture. The browser
  is the one cards run in, with a saved profile when one is chosen, and can
  show a window of its own.

## [1.15.0] - 2026-12-04

### Added

- **Inspector** for Android devices and iOS simulators, from the row of a
  running device on the Devices page. The screen of the device shows as a
  picture: press an element to see what the device says about it, and the
  locators that find it and nothing else, each one tried on the screen first.
  **Add to a card** makes a step of the element (a tap, typed text, a check
  that it is visible or of what it reads) that never uses Claude, in a card of
  that platform or a new one for the app on the screen. Tap, swipe, type and
  press Back, Home or Enter from the page to move through the app.
- A step that carries its locator as options can carry `fallbacks` too: a list
  of locators tried when the first finds nothing.

## [1.14.1] - 2026-12-04

### Changed

- The top bar shows the version of Sentinel in small print under its name, on
  every page.

### Removed

- The line with the latest version under Sentinel's own on the System page,
  new in 1.14.0. The page says what is newer when **Check for newer
  versions** is pressed, as it did before, and asks nothing of the Python
  package index by itself.

## [1.14.0] - 2026-12-03

### Added

- **Platform health check** on the System page: per platform, whether
  everything is installed that it needs. Web: the browser the runs use, and
  the others a card can ask for. Android: the SDK and `ANDROID_HOME`, `adb`,
  the build tools, the emulator program, a device, Java, Node.js, Appium and
  its `uiautomator2` driver. iOS: Xcode, a simulator runtime, a device,
  Node.js, Appium and its `xcuitest` driver. Extras: mitmproxy and
  `idevicesyslog`. Each item says whether it is in place, which version it is
  and how to put it right, with the command to copy. A platform that was never
  set up shows as **Not set up**. The check only looks: nothing is installed
  or changed. Each platform shows as soon as its own check is done. macOS
  first.
- `sentinel health [web] [android] [ios] [extras]` says the same in a
  terminal, as JSON with `--json`, and ends with 1 when something needs
  putting right.

### Changed

- The System page shows the latest version of Sentinel in small print under
  its own version, as soon as the page opens, and the command to take it when
  it is newer. Before, it was shown only after **Check for newer versions**
  was pressed. Only Sentinel's name is sent to the Python package index.
- The System page lists the browsers once: its **Browsers** table is gone, and
  **Web** in the Platform health check shows each browser with its version and
  where it is.

## [1.13.0] - 2026-12-03

### Added

- **App data.** What an app keeps on its device, from the data button of a
  running device on the Devices page: its databases, its preferences and its
  other files. A database shows its tables and takes a query in SQL, with the
  answer saved as CSV; preferences show as names and values; any file can be
  downloaded. **Keep looking** copies the open file again every five seconds
  and runs the same query. Only a copy is read: a query that would change the
  database is refused.
- Every app is read on an Android emulator without the Play Store (as root)
  and on an iOS simulator; on any other Android device, apps built for
  debugging.
- `sentinel appdata` lists the apps of a device and the files of an app, shows
  a file, and runs a query with `--query`, as lines or as `--csv`; `--save`
  copies a file to this computer.
- The demo apps for Android and iOS keep their records and the basket in a
  database and the last search in their preferences, and the Android one is a
  debug build: something to inspect.
- Network log: **Install it by hand** and **Remove one installed by hand**, in
  a menu beside the certificate's button of every Android device, and
  `--by-hand` for `sentinel network`. Chrome reads only a certificate that was
  installed by hand.

### Changed

- Network log: the steps for installing the certificate by hand say where the
  file chooser keeps Downloads, and the message after **Trust the
  certificate** says what Chrome needs. The certificate among the system's is
  now tried on Android 15 as well.

## [1.12.0] - 2026-12-03

### Added

- **Network log.** What a device asks of the internet and what comes back,
  live, from **Network log** on the Devices page: every request with its
  headers and body, and the answer to it. Filter by server, method, answer and
  words; open one exchange in full; pause, clear, and save what is shown as a
  HAR file. A proxy on this computer reads it: mitmproxy, installed with the
  new extra `shirdal-sentinel[network]` or any other way.
- **Read its network** points an Android emulator or phone at the proxy over
  `adb`, and stopping the proxy or Sentinel lets it go again. A device left
  pointing at a proxy that is gone is shown, with a button to take it away.
- **Trust the certificate** lets secure requests be read. An iOS simulator and
  an Android emulator without the Play Store take the certificate at once, the
  emulator until it restarts; any other Android device gets the file and the
  screen to install it on, with the steps listed. Requests of an app that does
  not trust it show as "unread". The certificate is Sentinel's own, made once
  per person under `~/.sentinel/proxy`.
- `sentinel network` reads a device's network in a terminal, with `--trust`,
  `--untrust`, `--host`, `--method`, `--failed`, `--grep`, `--save`,
  `--seconds`, `--port` and `--open`.
- **A run can keep the network log of its Android device**, as a HAR file
  linked on the run's page, with the values of the card's secrets written as
  dots. `network_log` under `[tool.sentinel.capture]`, and **Settings ›
  Evidence**, switch it on. `port` under `[tool.sentinel.proxy]` moves the
  proxy from 8899.

## [1.11.0] - 2026-12-03

### Added

- **Device logs.** The log of a running device, live, from its row on the
  Devices page: logcat on Android, the system log on an iOS simulator, and
  `idevicesyslog` for a real iPhone. Filter by app, by how serious a line is
  and by words; pause, clear, and save what is shown to a file.
- `sentinel logs` follows a device's log in a terminal, with `--app`,
  `--level`, `--grep`, `--save` and `--seconds`.
- **A run keeps the log of its app.** What the device wrote about the card's
  app while it ran is kept with the run and linked on the run's page, with the
  values of the card's secrets written as dots. `device_log` under
  `[tool.sentinel.capture]`, and **Settings › Evidence**, switch it off.
- The demo apps for Android and iOS write what they do into the device's log:
  a search, a record that is opened, something put in the basket.

## [1.10.0] - 2026-12-03

### Added

- **Real devices on the Devices page.** Android phones and real iPhones and
  iPads are listed before the emulators and simulators, with how each is
  reached (by cable or over the network) and what it still needs: a yes on the
  phone, pairing, Developer Mode.
- **Connect an Android phone over the network** from the page: pair with the
  code the phone shows, connect to its address, and let it go again. Phones
  that offer themselves on the network are listed, and a phone on a cable goes
  on over Wi-Fi with one press. The same with `sentinel devices pair`,
  `connect` and `disconnect`.
- **Runs on a real iPhone.** `ios_team` under `[tool.sentinel.mobile]`, and
  the Settings page, name the Apple developer team the helper app is signed
  for. With no device named and no simulator running, an iOS run uses an
  iPhone that is ready. **Pair** answers an iPhone that asked whether to trust
  this computer.
- A run that names a real device which is not ready says what it still needs.

### Changed

- A phone that waits for a yes on its screen, or that does not answer, is
  shown as that, with what to do, and no longer as starting.

## [1.9.0] - 2026-12-02

### Added

- **The Devices page.** It lists every Android emulator and iOS simulator of
  this computer, and the Android phones that are plugged in, with their system
  version and whether they are running. **Start** and **Stop** switch a device
  on and off, with or without its window, and the page follows a device while
  it starts.
- **Use for runs** on that page chooses the device the runs of a platform use.
  It is the `device` and `ios_device` setting; an emulator can now be named by
  its name, and a simulator by its name or its id.
- **A run starts the device it names** when it is off, waits until it can take
  an app, and leaves it running.
- `sentinel devices` lists the devices, and `sentinel devices start` and
  `stop` switch one on and off.

### Fixed

- On an emulator that has just started, Android's own box "System UI isn't
  responding" could lie over the app and fail the first step. A run now
  presses Wait on it. A box about the tested app is left alone.

## [1.8.0] - 2026-12-01

### Added

- **iOS cards.** A card of the iOS platform tests an app on an iPhone
  simulator, through Appium's XCUITest driver. It is written like an Android
  card and a web card: the same step types and checks, steps in plain words
  that Claude compiles once from the screen, fallbacks and self-healing. With
  this, all four sections of the Cards page take cards.
- A card names its app by its bundle id, and can have an `.app` folder, or a
  `.zip` or `.ipa` of one, installed first.
- Locators on iOS: the accessibility identifier (`test_id`), the accessibility
  label (`label`), what a view is and says (`role`), its text, a field's
  placeholder and XPath.
- `press` with `back` touches the back button of the screen, since an iPhone
  has no Back key; `enter` and `home` are there too.
- A run uses the simulator that is running. `ios_device` under
  `[tool.sentinel.mobile]`, and **Settings › Phones, tablets and emulators**,
  name another.
- The Record Shop demo app comes for iOS too, and **Example: Record shop app
  (iOS)** installs it and runs the same steps as the Android example.
- `sentinel check` reports a card with steps on Android and on iOS: a card
  tests one app.

### Changed

- The driver of an app on a device is shared by Android and iOS; each
  platform only says what it calls things and how it opens an app.
- The source of the demo apps is in `demo_app/android/` and `demo_app/ios/`.

## [1.7.0] - 2026-11-30

### Added

- **Android cards.** A card of the Android platform tests an app on a phone,
  a tablet or an emulator, through Appium. It is written like a web card: the
  same step types and checks, steps in plain words that Claude compiles once
  from the screen, fallbacks and self-healing. The Android section of the
  Cards page now takes cards.
- A card names its app (`app: {id: com.example.shop}`), and can have an `.apk`
  file installed first and the app's data cleared before every run. The run
  opens the app before the first step.
- Locators in an app: the view's id (`test_id`), its content description
  (`label`), what it is and says (`role`), its text, a field's hint
  (`placeholder`) and XPath. A view's id is tried first.
- New actions for a touch screen: `swipe`, `long_press`, and `press` with a
  key of the device such as `back`. An element further down a long list is
  scrolled to by itself.
- A Navigate step in an app starts the app afresh, opens a link in it, or
  brings another app to the front.
- One card can use the API and an app, or a browser and an app: a request
  runs on the API in any card, and what it keeps is used in the app's steps.
- **Settings › Phones, tablets and emulators**: the address of Appium, whether
  a run starts it, and the device to use (`[tool.sentinel.mobile]`). A run
  starts Appium when it is not running, and stops it afterwards.
- A demo Android app, the Record Shop, comes with Sentinel, and **Example:
  Record shop app (Android)** installs it and runs against it.
- `sentinel check` reports a card with steps in an app that names no app, and
  a step that only works in a browser.

## [1.6.0] - 2026-11-30

### Added

- **API cards.** A card of the API platform calls the server behind the app
  and checks what it answers. No browser opens and no AI is used. The API
  section of the Cards page now takes cards.
- **A Request step** sends one request: method, address, headers, query, a
  JSON or text body or a form, and the status the answer must have. Written as
  the step's text (`POST /api/login`), in its options, or in the form under
  the step's Details. A path is added to the card's start URL, and cookies are
  kept between the requests of a card.
- **Checks on an answer.** An assert step with `check: status`, `header`,
  `body`, `time` or `size` looks at the answer of the request before it. A
  field of a JSON body is named by its place: `user.name`, `items[0].id`,
  `items.length`, `title.length`.
- **Response schema.** `check: schema` compares a JSON body, or one
  field of it, with a JSON Schema, and names every place where it differs.
- **Query params.** A request's `query` option, and a field for it in the
  form, add values to the address.
- **Values kept between steps.** A request keeps values of its answer under a
  name (`save: {token: body.token}`), and every later step uses one as
  `{{token}}`, on any platform.
- **The API and the browser in one card.** A request runs on the API in any
  card. The new actions `set_cookie`, `set_storage`, `set_session_storage` and
  `set_header` hand a kept value to the browser. A card that touches no page
  runs without a browser.
- The run page shows every request with its answer, and a failed request is
  printed in the terminal. The card's secrets, kept values named like a
  secret, headers such as `Authorization`, and fields of a JSON body named
  like a password or a token are shown as `••••••`.
- `sentinel check` reports a request that cannot be sent, a value that is used
  before the step that keeps it, and a secret written into a request.
- The settings of an API card leave out everything about a browser: the
  window, the session, the device, and the scans of pages.
- **New card** asks which platform the card is of: Web or API, with Android
  and iOS shown as coming soon.
- The demo site has an API under `/api/` and an account page, and six example
  cards use them: signing in and an order, response schema, response time
  and size, query params, a data set, and the API together with the web.

### Fixed

- The card editor could not show a card that had a compiled refresh, hard
  refresh, clear cookies, connection or wait-until step: the summary line of
  such a step had no wording.

## [1.5.0] - 2026-11-29

### Added

- **Platforms.** A card belongs to a platform: Web, API, Android or iOS. The
  Cards page lists each platform's cards in a section of its own. Web cards
  work as before; the API, Android and iOS sections say they are under
  development and take no cards yet.
- A card file can name its `platform`, and a step can name another one. A
  card without the field is a web card, so existing cards are unchanged. A
  card or step of a platform that is not built does not run and says why, and
  `sentinel check` warns about it.
- Every run and every step result records its platform, and a card's platform
  is a pytest marker (`-m web`).

### Changed

- The runner keeps one session per platform instead of one browser. Nothing
  changes for web cards; it is the groundwork for cards that cross platforms.

## [1.4.0] - 2026-11-29

### Added

- **One card runs against several environments.** The top bar shows the
  environment in use and switches it; `--env`, `--sentinel-env` and
  `SENTINEL_ENV` choose it for one run. Every run records its environment,
  shown on the run's page and in the terminal report.
- **Variables on a card.** Next to its secrets a card names variables
  (`variables: {address: SHOP_URL}`): read the same way, but shown in reports.
  **Card settings › Secrets and variables** has a **Secret** switch per name.
- **Values per environment in `.env` and the shell.** A key with an
  environment's prefix, such as `UAT__SHOP_URL`, is that key's value in that
  environment only.
- **Permanent variables.** A variable under Test data has a **Permanent**
  switch. A permanent variable is saved in `cards/variables.yaml`, which is
  committed, so everyone with the project has it; a personal one stays on the
  computer. A secret can never be permanent, and a personal value of the same
  name takes the place of a permanent one.
- **Import and export of variables.** **Test data › Variables** imports a CSV
  file (`environment`, `name`, `value`, `secret`, `permanent`), exports one
  with or without the values of secrets, and offers a sample file.
- **Secret is off to begin with** for a new variable, on a card and under
  Test data. The switch turns itself on for a name that says what it holds,
  such as `password` or `API_KEY`.

### Changed

- The order in which a value is looked for: the shell, then `.env` with the
  environment's prefix, then the environment under Test data, then `.env`
  without a prefix. Before, a name in `.env` always won over Test data, so
  switching the environment changed nothing for that name.
- A run can name an environment that only the settings offer, without
  variables under Test data: its values then come from the prefixed names.

## [1.3.0] - 2026-11-29

### Added

- **The environments on offer are a setting.** **Settings › Environments**
  holds the list that **Test data › Variables** offers when an environment is
  added, one name per line, with a button to go back to the default list. It
  is saved in `pyproject.toml` (`[tool.sentinel.variables] environments`), so
  a team shares it.

### Fixed

- The default list of environments no longer treats different environments as
  one. Before, Pre-prod and Release Candidate were shown as other names for
  Staging, Validation and Acceptance for UAT, Regression for QA, Chaos for
  Performance, Canary for Beta, and Blue / Green and Mirror / Shadow for
  Production. Each of the 21 is now an entry of its own. Environments that
  were already added are not changed.

## [1.2.0] - 2026-11-29

### Added

- **Sentinel is published on PyPI** as `shirdal-sentinel`: `uv add
  shirdal-sentinel` or `pip install shirdal-sentinel`. Every release is built
  from its tag, checked in an empty folder and published by the release
  workflow, with no token stored (trusted publishing). The built files are
  attached to the GitHub Release too.
- **`sentinel init`** sets up a project: it adds the example cards to `cards/`
  and the lines `.gitignore` needs, and replaces nothing that is there.
- The package carries the example cards and the changelog, so an installed
  copy shows its release notes on the System page.
- The System page's check for newer versions also says when a newer Sentinel
  is out.
- CI installs the built package into an environment of its own and runs a
  card with it from an empty folder.

### Changed

- The source archive holds the package only, without the repository's tooling.

### Fixed

- The spelling of the name in the licence.

## [1.1.0] - 2026-11-29

### Added

- **Secrets.** A card names its secrets and the variable each one is read
  from (`secrets: {password: SHOP_PASSWORD}`, or **Card settings › Secrets**)
  and uses them in steps as `{{password}}`. The value is read when the card
  runs, from the shell's environment, a `.env` file or the variables under
  Test data. It is never saved in the card, never sent to Claude, and shown as
  `••••••` in results, the terminal and the run history. A card whose secret
  has no value does not start.
- **Variables per environment.** **Test data › Variables** keeps values per
  environment (Development, Staging, UAT, Production and more, or your own),
  with one as the default. A variable marked as a secret is saved encrypted,
  with its key outside the project folder. `sentinel run --env`,
  `--sentinel-env` and `SENTINEL_ENV` choose the environment of a run.
- `sentinel check` reports a secret whose value still stands in the card's
  data rows, and a secret no step uses.

### Changed

- The recorder turns a typed password into a secret of the card, read from a
  variable named after the card, where it used to ask for a data column.
- The Test data page has two tabs: Variables and Made-up person.

## [1.0.0] - 2026-11-29

### Added

- **Test cards.** A card is one test case: typed steps, or a free description
  that Claude works through once. Compiled steps are saved in the card and
  replayed by pytest with no AI.
- **Step types:** navigate, action, assert, accessibility and extract, with
  locators that are verified on the live page and up to ten fallbacks each.
- **Self-healing.** A step whose first locator stops matching carries on with a
  fallback, and the corrected locators wait for approval.
- **Data rows.** One card runs once per row, with `{{column}}` placeholders, and
  a row whose work is already done can be skipped.
- **Recorder.** `sentinel record` and **Record a flow** turn what is done in a
  browser into a card whose steps need no AI.
- **Accessibility checks**, as a step or while a card runs, for every WCAG
  version and level: A, AA and AAA of 2.0, 2.1 and 2.2.
- **Localization checks.** A card runs once per language and every page is
  checked for text that is not translated, broken text, and dates, times and
  numbers in the wrong format.
- **Hard and soft checks.** A soft check records its failure and lets the run
  go on.
- **Actions on the browser:** wait until, refresh and hard refresh, clear
  cookies, connection speed, scroll to the top or bottom of the page.
- **Waiting times:** an implicit wait per project and per card, and an explicit
  wait per step.
- **Extract.** Tables, lists, forms and repeated blocks are saved to text, CSV,
  JSON or Excel files, and the exports of two cards can be compared.
- **Browsers:** Chrome, Edge, Firefox, Chromium and Safari's engine (WebKit),
  the Beta, Dev and Canary channels, and a browser program of your own.
- **Devices:** 41 phones, 6 tablets and three desktop sizes; a browser, device,
  connection and user agent of its own for each card.
- **Sessions:** clean sessions and saved profiles that stay signed in.
- **Web app:** a board of cards with search, sorting and filters; a card editor;
  run history with a chip per run, screenshots and videos; a dashboard; pages
  for locators, profiles, test data, settings, system information and a guide;
  and a search over all of it.
- **Command line:** `sentinel ui`, `run`, `record`, `check`, `compare`,
  `profile`, `locators`, `demo` and `--version`.
