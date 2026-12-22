## Start here

A **card** is one test case: a list of steps that a browser carries out in
order. A card passes when every step did what it should.

There are three ways to make a card. All three end up as the same thing, a list
of steps you can read, edit and run.

| Way | You do this | Good for |
|---|---|---|
| Write steps | Add steps one by one and say in plain words what each does | Full control |
| Describe it | Write the whole test as a short text; Claude works out the steps | A quick first version |
| Record it | Do the flow yourself in a browser or on a device; every click or tap becomes a step | Long flows, no AI needed |

Create a card with **New card** or **Record a flow** on the Cards page.

Claude is only used when a step is new or was edited. It looks at the page
once, finds the element the step means, and saves that in the card. After that
the card replays without Claude, so runs are fast and cost nothing.

### Platforms

The Cards page has a section per platform: **Web**, **API**, **Android** and
**iOS**. Web cards test pages in a browser. API cards call the server behind
the app: see **API cards** below. Android cards test an app on a phone or an
emulator, and iOS cards on an iPhone simulator: see **Android cards** and
**iOS cards** below. **New card** asks which platform the new card is of.

## Steps

Each step has a type. The type decides what the step can do and whether it
needs Claude.

| Type | What it does | Example | Uses Claude |
|---|---|---|---|
| Navigate | Opens an address | `open example.com/login` | Never |
| Action | Clicks, types, chooses, ticks, presses a key, waits | `click Sign in` | Once |
| Assert | Checks something on the page | `the title contains Welcome` | Once |
| Accessibility | Scans the page for accessibility problems | `page meets WCAG 2.2 AA` | Never |
| Extract | Saves a table, list or form to a file | `save every order to orders.csv` | Once |
| Request | Calls a server's API | `GET /api/orders` | Never |

One step is one instruction. "Log in as admin" is three steps: type the name,
type the password, click the button.

A step that says **Needs compile** is new or was edited: press **Compile & run**
and Claude compiles it. A step that says **Compiled** replays as it is.

Under **Details** you can give a step its locator yourself, as options. Such a
step never uses Claude. Recorded cards are written this way.

### Saved elements

A locator that many steps share is kept once, under a name. **Locators ›
Saved elements** is the library: an element has a locator for the **Web**,
**Android** and **iOS**, or a **Common** one for every platform that has none
of its own. Add one there, or with **Save as an element** on an element picked
on the Inspector. A step uses it in its options as `element: its_name`, and
never uses Claude. The same steps then run on each platform, and when the
element changes in the library every step that names it follows.

**Locators › Speed** shows how long each step took to find its element in
past runs: its usual time, its slowest, and the locator that found it, the
slowest step first. The time holds the wait for a page that is still loading.

### Inspector

To find a locator without writing it, press **Inspector** on the Cards page.
Choose **A browser**, type an address and press **Open**: the page shows as a
picture. Press an element on it to see what it is and the locators that find
it and nothing else. A press on a part of a button, a link or a field picks
that control, which is the one with the test id. **Add to a card** makes a
step of it (a click, typed text, or a check) in a card you choose or a new
one that opens the page first.
**Click the page**, the arrows and typing move through the site from the
picture; **Browser session** opens the page with a saved profile, signed in.
**Time them** tries each locator of the picked element and shows how long
finding took.
The same page looks at the screen of an Android device or an iOS simulator.
**Take a screenshot** and **Start recording** keep the page or the screen in
the Captures library; a real iPhone is captured only this way.

### Actions on the browser itself

Some actions are not about an element: refreshing the page, a hard refresh
(without the browser's cache), clearing cookies, changing the internet
connection, scrolling to the top or bottom of the page. Add an Action step,
open its **Details** and pick one under **Ready-made action**. These never use
Claude.

### API cards

An API card calls the server behind the app and checks what it answers. No
browser opens and Claude is never used. Pick **API** on the Cards page and
press **New card**; give it the address of the API, so a step can name a path.

- **A Request step** sends one request. Write the method and the address as
  the step's text, such as `POST /api/login`. Under **Details** are the
  headers, the body, the status the answer must have (empty: any status below
  400 passes), and what to keep from the answer.
- **Query params** go under *Query values*, one per line, such as
  `genre = Jazz`. They are added to the address after the question mark.
- **An Assert step** checks the answer of the request before it: its status,
  a header, the body or one field of it, its shape, the time it took or its
  size. A field is named by its place, such as `user.name`, `items[0].id`,
  `items.length` (how many items) or `title.length` (how many characters).
- **The schema of an answer.** Choose *Schema (JSON Schema)* and paste a JSON
  Schema: it says which fields must be there and of what kind. A run names
  every place where the answer differs from it.
- **A data set.** An API card has data rows like any other card. Use
  `{{column}}` in an address, a query value, a body or an expected value, and
  the card runs once per row.
- **Keeping a value.** Under *Keep from the answer*, write a name and the
  place of its value, such as `token = body.token`. Every later step uses it
  as `{{token}}`. A place is `status`, `time`, `url`, `header.<name>`,
  `cookie.<name>`, `body` or `body.<field>`.

The run page shows every request with its answer. The card's secrets, a kept
value named like a secret (such as `token`), and headers such as
`Authorization` are shown as dots.

**The API and the browser in one card.** Add a Request step to a web card: it
runs on the API. To use what it kept in the pages, add an Action step and pick
one of these under **Ready-made action**, then put your own name and value in
its options:

| Action | Options |
|---|---|
| Give the site a cookie | `verb: set_cookie`, `value: session={{token}}` |
| Put an entry into the site's storage | `verb: set_storage` (or `set_session_storage`), `value: token={{token}}` |
| Send a header with every request of the browser | `verb: set_header`, `value: Authorization=Bearer {{token}}` |

An Assert step in a web card has a switch, **Check the answer of the request
before it, not the page**. In an API card, a step in the browser says so under
**Runs on**. The settings of an API card have nothing about a browser, until
one of its steps runs in one.

Six example cards show all of this. Their names start with **Example: Record
shop API**: the sign-in and an order, response schema, response time and
size, query params, a data set, and the API together with the web.

### Load tests

An API card can be run by many virtual users at once, to see how fast its
server answers under load and where it breaks. Press **Set up** under **Load
test**, at the foot of the card's page, then **Run load**.

- **The shape** says how the users come and go: held at what you expect
  (*Load*), one user to see that it works (*Smoke*), past the usual (*Stress*),
  a sudden burst (*Spike*), for hours (*Soak*), more until something breaks
  (*Breakpoint*), or stages of your own (*Custom*). The chart shows the run
  before it starts.
- **Thresholds** decide whether the run passes: the time that 95% of the
  requests must stay under, the share that may fail, or the requests a second
  that must be reached. Pick a request under **Thresholds of** to give it its
  own.
- **While it runs**, the page shows the users, the rate, the times and the
  failures. **Stop** ends the run and keeps its report. One load run goes on
  at a time.
- **The report** has the times over the run, each request on its own, and what
  went wrong. The latest ones are listed under the settings.
- **Performance**, in the menu, lists every load run. Choose a card there to
  see how its times, failures and rate went from run to run. On a report,
  **Make it the baseline** marks the run that later ones are measured against,
  and **Compare with** sets another run beside it.

A load run reads the variables of the environment chosen in the top bar. It
asks first when that one is named `Production`, `prod` or `live`: a load test
slows a service for the people who are using it. The same run from a terminal
or in CI is `uv run sentinel load my-card`.

### Android cards

An Android card tests an app on a phone, a tablet or an emulator. You write it
like a web card: Action and Assert steps in plain words, which Claude compiles
once from the screen, or with a locator of your own under **Details**.

**Before the first run** (every step of installing is under **Setting up a
Mac for Android and iOS**):

1. Install Appium and its Android driver: `npm install -g appium`, then
   `appium driver install uiautomator2`.
2. Start an emulator (Android Studio › Device Manager), or plug in a phone
   with USB debugging on. `adb devices` must list it.

A run starts Appium by itself when it is not running. **Settings › Phones,
tablets and emulators** has its address and the device to use.

**The card's app.** Pick **Android** on the Cards page, press **New card** and
give the app's package name, such as `com.example.shop`. Under **Card
settings** you can also name an `.apk` file to install first, and have the
app's data cleared before every run. The run opens the app before the first
step.

**What is the same.** Click (a tap), type, clear, tick, choose, wait, and the
checks: visible, enabled, checked, text, count, value. Soft checks, data rows,
secrets and steps that may have nothing to do work as on a page.

**What an app adds.** Under **Ready-made action**: press the Back key, swipe
up or down. A Navigate step that says `open the app` starts the app afresh.
An element further down a long list is scrolled to by itself.

**How an element is found.** By its id (`test_id`), its description for
screen readers (`label`), what it is and says (`role`), its text, the hint of
an empty field (`placeholder`), or an XPath. CSS finds nothing in an app.

**With the API.** Add a Request step to an Android card: it runs on the API,
and what it keeps can be used in the app's steps as `{{name}}`.

Accessibility scans, localization checks, extract steps and free cards are for
web cards only. **Example: Record shop app (Android)** installs the demo app
that comes with Sentinel and runs against it.

### iOS cards

An iOS card tests an app on an iPhone simulator. It is written and run like an
Android card.

**Before the first run:** a Mac with Xcode; Appium with its iOS driver
(`appium driver install xcuitest`); and a simulator that is running (Xcode ›
Open Developer Tool › Simulator). The first run on a simulator takes a few
minutes, while Appium builds the helper that drives it.

**The card's app** is named by its bundle id. Under **Card settings** you can
name an `.app` folder (or a `.zip` of one) to install first.

**What differs.** An iPhone has no Back key: *Press the Back key* touches the
back button of the screen. An element is found by its accessibility
identifier (`test_id`), its accessibility label (`label`), what it is and says
(`role`), its text, a field's placeholder, or an XPath.

**Example: Record shop app (iOS)** installs the demo app on the running
simulator and runs the same steps as the Android example.

### Devices

The **Devices** page lists every Android emulator and iOS simulator of this
computer, and the Android phones that are plugged in, the running ones first.

Android and iOS each have a tab, and the page opens the one that was open
last.

- **Start** switches a device on. The arrow next to it starts it without its
  window. **Stop** switches it off.
  It shows as **Stopping** until it is off.
- **Use for runs** makes the runs of that platform use the device. A run
  starts the device it names when it is off, and leaves it running.
- With no device chosen, a run uses the one that is running.

**Test distribution**, in the menu, runs cards on the devices and browsers you
pick, at the same time. **Sequential** runs every card on each one, one after
another; **Parallel** runs every card on each one, all at once; **Spread**
shares the cards out, so each card runs once and the run ends sooner.
**Show the plan** says which device would run which card. Only the cards of
the platforms picked run; pick **API** for the API cards. A card's page does
the same for that card: the arrow next to **Run** offers
**On several devices or browsers…**.

From the command line: `sentinel devices`, `sentinel devices start <name>` and
`sentinel devices stop <name>`.

**The log of a device.** The log button in the row of a running device shows
what the device and its apps write, live: filter it by app, by how serious a
line is and by words, pause it, and save what is shown to a file. A run on a
device keeps the log of its app, and the run's page links to it.

**The network log.** **Network log** on the Devices page shows what a device
asks of the internet and what comes back, read by a proxy on this computer. It
needs mitmproxy: `uv add "shirdal-sentinel[network]"` or
`brew install mitmproxy`. **Read its network** points an Android device at the
proxy, and **Trust the certificate** lets secure requests be read: at once on
an iOS simulator and on an emulator without the Play Store, by hand on any
other Android device, where the page lists what to tap. Chrome reads only a
certificate installed by hand: the menu beside the button installs it that way
on any Android device. Requests of an app that does not trust the certificate
show as "unread". Filter by server,
method, answer and words; press a row for the whole exchange; **Save** hands
you a HAR file. Stopping the proxy lets every device go. An iOS simulator
uses the Mac's own proxy setting, which Sentinel does not change, and an
iPhone is set by hand: **How to read it** lists the steps. In a terminal:
`sentinel network <device>`. A run on an Android device keeps its network log
when **Settings › Evidence** says so.

**App data.** The data button in the row of a running device shows what an
app keeps on it. Choose the app: its databases come first, then its
preferences, then its other files. A database shows its tables; press one, or
write a query in SQL and press **Run** (Ctrl+Enter). **Keep looking** copies
the file again every five seconds and runs the same query, so you see what the
app writes while you use it. Only a copy is read, and a query that would
change the database is refused. Every app can be read on an Android emulator
without the Play Store and on an iOS simulator; on any other Android device,
apps built for debugging. In a terminal: `sentinel appdata --app <id>`.

**Inspector.** The Inspector button in the row of a running device shows its
screen as a picture. Press an element: the page shows what the device says
about it, and the locators that find it and nothing else, in the order a card
tries them. **Add to a card** makes a step of it (a tap, typed text, or a
check) that never uses Claude; the copy button copies one locator for the
options of a step. **Tap the screen**, the arrows, and Back, Home and Enter
move through the app from the page. A card that runs on the device takes it
over: press **Look again** after it. The same page looks at a page in a
browser: see **Inspector** under **Steps**.

**Real devices** are listed first, with how each is reached and what it still
needs.

- **An Android phone by cable:** switch on USB debugging, plug it in, and say
  yes on the phone when it asks about this computer.
- **An Android phone over the network:** open **Connect an Android phone over
  the network**. Switch on Wireless debugging on the phone, pair with the
  address and the six digits the phone shows, then connect to the address at
  the top of that screen. A phone on a cable can also go on over Wi-Fi with
  **Use over Wi-Fi**.
- **A real iPhone** shows once it is plugged in and trusts this computer. To
  run a card on it, switch on Developer Mode on the phone, and give your Apple
  developer team under **Settings › Phones, tablets and emulators**.

### Waiting

| Kind | What it is | Where |
|---|---|---|
| Implicit wait | How long every step waits for its element, and every check waits to hold | Settings, or a card's own time in Card settings |
| Explicit wait | A time for one step only, longer or shorter | The step's Details |
| Wait until | An action that waits for an element to be visible, hidden, enabled or disabled | Write it as a step: `wait until the spinner is gone` |
| Fixed wait | A pause of so many seconds | A ready-made action. Use it last: it is either too short or wastes time |

A check already waits until it holds, so "wait until the page says Saved" is
simply an Assert step.

### Hard and soft checks

An Assert or Accessibility step is a check. When a check fails, there are two
things the run can do:

| Kind | When it fails | Use it for |
|---|---|---|
| Hard check (the default) | The steps after it are skipped | Something the rest depends on: the right page opened, the sign-in worked |
| Soft check | The failure is recorded and the run goes on | Things that can be wrong on their own: a label, a heading, a price |

The card fails either way. The difference is how much one run tells you: with
soft checks you see every wrong text at once, not only the first.

Switch a check to soft under its **Details**. Only a check can be soft: when
an Action fails, the page is not where the next step expects it. A check that
could not run at all, for example because it was never compiled, stops the
run even when it is soft.

## Record a flow

Recording turns what you do in a browser into a card.

1. On the Cards page press **Record a flow**.
2. Give the card a name and the address to start at. Choose a saved profile if
   the site needs you to be signed in.
3. A browser window opens, with the recorder's window next to it. Do the flow.
4. To check something, use the small toolbar at the top of the page: it can
   check that an element is visible, what text it shows, or what value it has.
   Pick the tool, then click the element.
5. Close the browser window. The new card opens here with one step per action.

What you should know:

- **No AI is used.** Every recorded step carries its own locator, so the card
  runs at once with **Run**.
- **Typed text is saved as you typed it.** A password typed into a field named
  "password" is not saved: the step gets `{{password}}`, and the card gets a
  secret of that name. Set its variable before you run the card: see
  **Secrets** below.
- **One tab only.** What you do in a second tab or window is left out, and the
  card's description says so.
- **Read the steps once.** A recorded locator is what the recorder saw. If a
  step names something that changes, such as a row with today's date in it,
  edit that step or let Claude compile it instead.

From the command line: `uv run sentinel record "My flow" --url example.com`.

**In an app.** A flow in an Android or iOS app is recorded on the Inspector.
Open the app on the device, open the Inspector for it and press **Record a
flow**: the app is opened afresh, and every tap on the picture, typed text,
swipe and key becomes a step, shown beside the picture. Pick an element and
press **Add to the recording** for a check. **Stop and save** makes a new card
of them. Only what you do from the page is written down, not what you do on
the device itself.

## Data rows

Write a name in double braces in a step, such as `search for {{product}}`, and
a table appears on the card. The card then runs once per row, with that row's
value in place of the name.

- A row that fails does not stop the rows after it.
- **Run the rows that failed last time** repeats only those rows.
- A step whose value is empty in a row is left out for that row.
- A check marked `skip_rest: true` skips the rest of a row when it holds. Use it
  for "this is already done", so a row is skipped and not failed.

## Secrets

What differs from one environment to the next is not written into a card: the
address of the app, an account, a password. The card only names it, and the
value is read when the card runs.

1. Open **Card settings** and find **Secrets and variables**.
2. Give it a name, such as `password`, and say which variable holds it, such
   as `SHOP_PASSWORD`. Leave the variable empty and it is named after the card.
3. Switch **Secret** on for a password or a key: runs then show dots in its
   place. It is off to begin with, and switches itself on for a name such as
   `password`.
4. Use the name in a step: `type {{password}} into Password`.

### One card, several environments

The same card runs against any environment. The top bar shows the environment
in use; pick another one there and the next run reads that one's values. On
the command line it is `uv run sentinel run --env UAT`.

A value is looked for in these places, and the first one that has it wins:

| Order | Where | Good for |
|---|---|---|
| 1 | The shell: `UAT__SHOP_URL`, then `SHOP_URL` | CI, and one run with another value |
| 2 | The `.env` file with the environment's prefix: `UAT__SHOP_URL=...` | Values per environment, kept in a file |
| 3 | **Test data**, tab **Variables**, the environment in use: your own value, then the permanent one | Values kept in this web app |
| 4 | The `.env` file without a prefix: `SHOP_URL=...` | What is the same in every environment |

The prefix is the environment's name in capitals, with `_` for anything that
is not a letter or a digit, and two `_` after it: `UAT__`, `PRE_PROD__`. The
list under **Secrets and variables** says for each name where its value was
found. Every run records its environment, and the run's page shows it.

What happens to the value:

- It is put into the step only at the moment the step is carried out. It is
  not saved in the card and not sent to Claude.
- Results, the terminal and the run history show `••••••` in its place.
- A card whose secret has no value does not start. The run says which variable
  is missing. The **Secrets** list shows **Set** or **Not set** for each one,
  and where the value was found.
- Screenshots and videos show what the page shows. A password field shows
  dots, but a secret typed into an ordinary field can be read in them.

If a card kept a password in its data rows before, add the secret and press
**Remove the data column**. `sentinel check` reports a card that still has
both.

### Variables per environment

**Test data › Variables** keeps the values your cards need, one set per
environment.

- **Environments.** Pick one from the list or type a name of your own. Every
  name on the list is an environment of its own: Staging is not Pre-prod, and
  UAT is not Validation. The list is a setting: **Settings › Environments**
  holds it, one name per line, and starts with a default list of 21. Change it
  to the environments your project has.
- **The default environment** is the one runs read. **Use by default** changes
  it. One run can read another: `uv run sentinel run --env UAT`, or set
  `SENTINEL_ENV=UAT`.
- **Variables.** Each has a name, a value and a **Secret** switch. A secret is
  saved encrypted, is never shown again and is hidden in runs. Switch it off
  for a value that may be seen, such as an address: runs then show it.
- **Personal or permanent.** A variable is saved on this computer only, until
  you switch **Permanent** on. A permanent variable is saved in
  `cards/variables.yaml`, which you commit, so everyone with the project has
  it. Use it for what the whole team needs and may see, such as the address
  of each environment. A secret can never be permanent. Your own value of the
  same name is used on your computer in place of a permanent one.
- **Import and export.** **Import CSV** takes a file with the columns
  `environment`, `name`, `value`, `secret` and `permanent`; **Sample file** downloads one to
  start from. **Export CSV** writes every environment to such a file. The
  values of secrets are left out unless you choose **With secret values**; that
  file holds them in plain text, so hand it over in a safe way and delete it.
- **Where personal variables are saved.** In `.sentinel/variables.json`, on
  this computer only.
  The key that opens the secrets is in `~/.sentinel/keys/`, outside the
  project, so a copy of the project folder does not carry it. Without the key
  a secret cannot be read and has to be saved again. `SENTINEL_KEY` can hold
  the key instead of the file.

## Accessibility

Sentinel checks accessibility with axe-core, a rule engine that runs inside the
page. It needs no AI.

### The three levels

The rules come from WCAG, the standard for accessible web pages. WCAG has three
levels. Each level includes the ones below it.

| Level | What it means | Examples of what it asks for |
|---|---|---|
| A | The minimum. Without it some people cannot use the page at all | Images have a text alternative; everything works with a keyboard; form fields have a label |
| AA | What most laws and contracts ask for. The usual target | Text has enough contrast (4.5 to 1); focus is visible; the page works at 200% zoom |
| AAA | The strictest level. Rarely required for a whole site | Higher contrast (7 to 1); a link's purpose is clear from its own text |

WCAG also has versions: 2.0, 2.1 and 2.2. A newer version keeps the older rules
and adds some. So "WCAG 2.1 AA" means every A and AA rule of 2.0 and 2.1.

If you do not know which one to pick, use **WCAG 2.1 AA** or **WCAG 2.2 AA**.

### Two ways to check

**1. An Accessibility step.** Add it where the page should be scanned, for
example right after the checkout form opened. Choose the standard and level in
the step's **Details**, or say it in the step's text: `page meets WCAG 2.2 AAA`.
You can also limit the scan to one part of the page with a `scope` option.

**2. While the card runs.** Open **Card settings** and switch on **Check
accessibility while the card runs**. Every run then also scans the pages the
card visits, with no extra steps. You choose:

- **Standard and level**: A, AA or AAA of WCAG 2.0, 2.1 or 2.2.
- **The card fails on**: any problem, or only problems of a certain severity,
  or never (the problems are then only reported).
- **Scan**: each new page or screen, or after every step that acts. A page
  counts as new when its address, its title or its headings changed, so the
  screens of an app that keeps one address are found too. The second choice
  also finds problems in dialogs and menus, and takes longer.

A problem found this way fails the card, but its steps still run to the end.
Each problem is reported once per run, even when the page is visited again for
every data row. In the report these scans are marked with a plus sign.

To scan with any card without changing it, from the command line:
`uv run sentinel run my-card --accessibility wcag22aa`.

### Scanning one page

To check one page without writing a card, open **Accessibility** under
**Checks** in the menu. Type the page's address, choose a **Browser session**
and a **Standard and level**, and press **Check the page**. A saved profile
reaches a page behind a sign-in. The problems are listed as in a run's report,
and **Keep as a card** saves the check as a card, to run it again or in CI.

### Severity

Every problem has a severity: minor, moderate, serious or critical. The level
says which rules are checked; the severity says how bad a broken rule is. "Fails
on: serious or worse" still reports minor problems but does not fail for them.

### What a scan cannot tell you

- **A passed scan is not a certificate.** A tool can find a missing label or
  low contrast. It cannot judge whether an image's text is a good description,
  whether the order of things makes sense, or whether a video has captions.
  Those need a person.
- **Most rules are level A.** The scanner bundled with Sentinel has about 60
  rules for level A, 7 for AA and 3 for AAA. So an AAA scan checks only a small
  part of what AAA asks for.
- **Only what is on screen is scanned.** A closed dialog or a menu that is not
  open is not checked. Open it with a step first.

## Localization

A card can be run once per language, with every page checked in each one. Like
the accessibility scans it needs no steps of its own and no AI.

### Setting it up

Open **Card settings** and switch on **Check localization**. Then say:

- **Languages.** Add each one from the list. A language has two parts:

  | Part | Example | What it is for |
  |---|---|---|
  | Code | `de-DE` | How browsers know the language. It becomes the browser's own language for that run and says how dates and numbers should look |
  | Value in the app | `de_DE` | What the app under test itself writes for that language. It is what goes into the app's language setting |

  **Value format** writes the value of every language in one way: `de_DE`,
  `de` or `de-DE`. A single value that differs, such as `no_NO`, can be
  corrected in its box. A language that is not in the list can be added by
  typing its code.

  The **first language is the reference**: the others are compared with it,
  so put the language the app was written in first. The arrow moves a
  language up.

  A step can use the code as `{{language}}` and the value as
  `{{language_key}}`, for example to pick the language in a menu.

- **Where the app keeps its language**, and under which name:

  | Where | Example name | Note |
  |---|---|---|
  | Browser storage | `i18nextLng` | Tick "stored in quotes" if the value shows with quotes in the browser's developer tools |
  | A cookie | `django_language` | Sent with the very first request, so a site that picks its language on the server sees it |
  | A parameter in the address | `lang` | Added to the address of every Navigate step |
  | Nothing more | | The app follows the browser's language |

  To find out which one an app uses, change its language by hand and look in
  the browser's developer tools under Application: Local storage and Cookies.

- **Texts that need no translation**, one per line: brand and product names.

Each language runs in a fresh browser, so nothing from the language before is
left, such as a sign-in.

### Checking one page

To check one page without writing a card, open **Localization** under
**Checks** in the menu. Type the page's address, choose the **Main language**,
the one the page was written in, and one or more **Target languages**, and say
**Where the app keeps its language** as above. **Check the page** opens the
page in each language, each time in a fresh browser, and lists the problems
language by language. **Keep as a card** saves the check as a card.

### The three levels

| Level | What is reported |
|---|---|
| Not translated | A text that reads the same as in the first language. A translation key shown instead of a text, such as `order.state.label` |
| Content | A placeholder that was not filled in, such as `{{name}}`. Broken characters. HTML shown as text. A button, label or heading that is cut off. A page that names another language than the one it is in |
| Format | A date, a time or a number that is not written the language's way: `03/07/2026` or `1,234.50` on a German page, `2:05 PM` where the 24-hour clock is used |

You choose which levels are checked, and whether a problem fails the card or is
only reported. Each problem is reported once per language. In the report these
checks are marked with a plus sign, under a heading for each language.

How a language writes dates and numbers comes from the browser's own language
data, not from a list in Sentinel.

### Steps that compare wording

A check such as "the page says Sign in to your account" has its expected text
written in the first language. In the other languages it would fail, because
the page then says something else. So in another language:

- **A wording check only asks that there is some text.** This goes for checks
  of an element's text, of every text in a list, and of the page title. The
  step passes and tells you what it read: `In de-DE this reads "Melden Sie
  sich bei Ihrem Konto an"`. Whether that text was translated is what the
  localization check reports.
- **Everything else is compared as always:** values of fields, counts,
  attributes, addresses, whether something is visible or enabled, codes and
  numbers, and any expected text that comes from a data row.
- **To compare the wording too**, give the step the text for a language under
  `expected_in` in its options. `de` stands for every German, `de-CH` for
  Swiss German only:

  ```yaml
  check: text
  expected: Sign in to your account
  expected_in:
    de: Melden Sie sich bei Ihrem Konto an
    es: Inicia sesión en tu cuenta
  ```

Make such wording checks **soft**, so one wrong text in a language does not
skip the checks after it.

A step that **finds** its element by wording, such as "the button named
Login", cannot find it in another language. Give such steps a locator that
does not depend on the language, such as a test id.

### What a check cannot tell you

- **Whether a translation is good.** It finds text that was not translated and
  text that is broken. It cannot tell a wrong or clumsy translation from a
  right one: that needs a person who reads the language.
- **Words that are right to stay.** "Email" or "Status" can be the same in two
  languages and is then reported as not translated. Add such words to the
  texts that need no translation.
- **Data.** Text in table cells counts as data, such as a name, and is not
  reported as not translated. Dates and numbers in it are still checked.
- **Numbers that can be read two ways.** `1.234` is a thousand in German and a
  fraction in English, so it is left alone.
- **Only what is on screen.** A closed dialog or menu is not checked.

Try it on the card **Example: Localization demo**: its German page has one
defect of every kind.

## Running a card

- **Run** replays the compiled steps. It never uses Claude.
- **Compile & run** lets Claude compile the steps that are new or edited, then
  runs the card.
- **Pause** waits before the next step and keeps the browser open. **Stop**
  ends the run after the current step and keeps its report.
- The menu next to the buttons can let Claude repair broken locators, start at
  a chosen row, or repeat the rows that failed.

When a page changed and a step's element is found by a fallback, the run still
passes and the corrected locators wait for your approval on the Locators page.

## Results

- **Runs** lists every run. Open one to see each step, its message, a
  screenshot of a failure and, if switched on, a video of the browser or of
  the device's screen.
- **Logs.** A run can keep the network log of its browser (a HAR file), what
  its pages wrote to the console, the network log of an Android device and the
  log of the app. Switch them on under **Settings › Evidence**, or choose for
  one run with **Keep** beside the Run buttons of a card. They are linked from
  the run's page, with the card's secrets written as dots.
- **Dashboard** shows pass rates, slow or flaky cards, the steps that fail most
  and the accessibility rules that are broken most.
- Files saved by Extract steps are linked from the step that saved them.

## Screen captures

**Captures**, under **Results** in the menu, takes screenshots and screen
recordings and keeps them in a library.

- **Screen** captures the whole screen, a window or a tab: the browser asks
  which. It works when Sentinel is open at `http://127.0.0.1` or
  `http://localhost`. **Record the sound too** adds the sound of the tab or of
  the computer.
- **Web page** opens an address in a browser window of its own, the browser a
  card runs in. Use the page there, then take a screenshot or record it.
- **Android** and **iOS simulator** capture a running device: start it on the
  Devices page first. A real iPhone is captured from the Inspector.
- A capture is named `image` or `video`, the time to the second, then the
  device and its system, the browser and its version, or the computer's
  system for the screen: `image-2026-12-06_15-30-45-Pixel-9-Android-16.png`.
- **Library** shows every capture, the newest first, to open, download or
  delete.
- **Edit**, on a picture in the library, draws arrows, boxes, circles, a pen
  line, a marker, notes, numbered steps and icons on it, and black boxes over
  private details. **Save** keeps a new picture with `-edited` in its name; the
  original stays as it was, and the shapes can be moved again later.
- **Cut**, on a video in the library, trims its start and end and takes parts
  out of it, with or without its sound. **Save** keeps a new video with
  `-edited` in its name; the original stays as it was.
- A keyboard shortcut takes a screenshot from any page of Sentinel: set it
  under **Settings › Screen captures**, press it, then drag over the area to
  keep, or press `Enter` to keep the whole picture.
- **Settings › Screen captures** chooses the folder, `.sentinel/captures` at
  first, and the formats: PNG, JPEG or WebP for pictures, and MP4, WebM or GIF
  for videos.

## Browsers, devices and sessions

**Browser.** Chrome, Edge, Firefox, Chromium and Safari's engine (WebKit). The
project's browser is chosen on the Settings page; a card can have its own in
Card settings. Chrome and Edge are the ones installed on your computer, in the
version that is installed. Their Beta, Dev and Canary versions can be chosen
too when installed. The System page shows every version, under **Web** in
its Platform health check.

**Device.** Three desktop sizes, 41 phones and 6 tablets. A phone or tablet
also gets its user agent, pixel density and touch input. Again, per project in
Settings or per card.

**Connection.** Strong, medium, weak or offline, for the project, for a card,
or changed by a step in the middle of a card. Slowing the connection down
works in Chrome, Edge and Chromium only; offline works everywhere.

**User agent.** What the browser tells a site it is can be replaced, for the
project or for a card.

**Session.** A card runs in a **clean session** (nothing remembered) or in a
**saved profile**. A profile keeps cookies and sign-ins between runs: create it
on the Profiles page, sign in by hand once, close the window, then choose the
profile in the card's settings.

Each card also decides whether its window is visible and whether a video is
kept. A card checked in several languages keeps one video per language. An
Android or iOS card keeps a video of the device's screen: of a run longer than
three minutes on Android, in parts.

## Setting up a Mac for Android and iOS

Web and API cards need nothing but Sentinel and a browser. Android and iOS
cards drive a device through Appium, which needs the
tools below. Install them once. The commands use Homebrew (brew.sh):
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
   team as well: see **Devices** above.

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

## Tools

- **Menu**, down the side of every page, holds the pages in groups: **Build**
  for the cards and what they use, **Run** for the devices and
  **Test distribution**, **Checks** for one page's accessibility and
  localization, and **Results** for the runs, the dashboard and the captures.
  **Guide**, **Settings** and **System** stand at its foot. In a narrow window
  it folds away, and the menu button in the top bar opens it.
- **Test data** has two tabs. **Variables** keeps values per environment,
  with secrets encrypted: see **Secrets**. **Made-up person** makes up a
  person for filling in forms: name, phone, address, postal code, e-mail, date
  of birth and more, as the chosen country writes them, each with a Copy
  button.
- **Search**, in the top bar, looks through cards, this guide, the pages of
  the app and the profiles.
- **Settings › Appearance** chooses the language of the web app and of this
  guide, from thirteen. It also chooses a theme: **Shirdal**, gold on black like
  the logo, or Indigo, Ocean, Plum or Slate. Each has a light and a dark
  side, turned with the switch in the top bar. The choice is kept for your
  browser. **Colours for colour-blind people**, in the same place, shows
  passed in blue and failed in orange where they are green and red by habit.
- **Keyboard.** Every page works without a mouse: Tab moves on, and its first
  press shows **Skip to the content**. A card and a run open from their name.
  In the Inspector, **Every element** lists what is on the picture, to pick
  with Tab and Enter.
- **System** shows the version of Sentinel and of everything it runs on, and
  can check whether newer versions exist. Its **Platform health check** says,
  for the web, Android and iOS, whether everything is installed that the
  platform needs: each item with its version and, when it is missing, how to
  put it right, with the command to copy. A platform you never set up shows as
  **Not set up**, which is no fault. The check only looks: it installs nothing.
  It looks from where Sentinel was started, so it sees what a run sees.
- The Cards, Runs, Locators, Dashboard and Profiles pages each have a search
  box and filters above their list.

## Command line

| Command | What it does |
|---|---|
| `uv run sentinel init` | Sets up a folder: example cards, and what git must ignore |
| `uv run sentinel ui` | Starts this web app |
| `uv run sentinel run` | Runs every card, or the ones you name |
| `uv run sentinel run my-card --accessibility wcag21aa` | Runs with accessibility scans |
| `uv run sentinel run --env UAT` | Runs with the variables of the UAT environment |
| `uv run sentinel run my-card --keep video,network,console` | Runs and keeps a video, the network log and the console |
| `uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread` | Runs the cards on two devices at once, each card once |
| `uv run sentinel load my-card` | Runs an API card as a load test, with many virtual users at once |
| `uv run sentinel ci` | Writes GitHub Actions workflows that run the cards in CI |
| `uv run sentinel record "Name" --url example.com` | Records a flow as a new card |
| `uv run sentinel check` | Checks card files without running them |
| `uv run sentinel health` | Says what each platform needs on this computer, and what is missing |
| `uv run sentinel --version` | Says which version of Sentinel this is |
| `uv run pytest cards/` | The same runs through pytest, for CI |
