# Working on Sentinel

Part of the [Sentinel documentation](../README.md#documentation).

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
| `tests.yml` | Every pull request and push to `main` | On Linux: style, lint, security checks, the full tests, the example cards, a fresh install of the built package. On Windows: the full tests, the commands printing into a file, the example cards |

The workflow that publishes names each action it uses by its commit, with the
version beside it as a comment, and not by a tag: a tag can be moved to other
code, a commit cannot. To take a newer version of an action, change both. The
other workflows only read the repository, and their token can do no more.

Dependabot (`.github/dependabot.yml`) looks once a week for newer versions of
the Python packages and of the actions, and opens pull requests for them: one
for the minor and patch versions of the packages, one for each major version,
and one for the actions. Merging one of its pull requests is never a release,
whatever its label.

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
[platform health check](setup-mac.md#platform-health-check) says what each platform still
needs on this computer, and lists the browsers with their versions.

## Languages

The texts of the web app are written in English in the code, inside
`t("...")` from `sentinel.i18n`. Each other language has a file,
`src/sentinel/locales/<code>.json`, that gives its words for the English ones.

```python
from sentinel.i18n import later, t

ui.button(t("Save settings"))
ui.notify(t("Runs now read the values of {name}.", name=name))

MODES = {"all": later("After every step")}   # a constant: no page is drawn yet
ui.radio({key: t(label) for key, label in MODES.items()})
```

- A value goes in by name, in braces. A translation puts the same name where
  its grammar wants it. An f-string cannot be translated: its text is not
  known until it is built.
- A text written where no page is being drawn, such as a constant of a
  module, is marked with `later("...")` and handed to `t` when it is shown.
- `tests/test_i18n.py` fails when a language lacks a text of the code, has
  one the code no longer uses, or lost a value in braces. So a new text needs
  its words in every file, and a changed text needs them again.
- A language is added by a line in `LANGUAGES` and a file of its words.
- The guide, `src/sentinel/ui/guide.md`, has a translation per language in
  `src/sentinel/locales/guide/<code>.md`. A translated heading keeps the
  English name the app links to, in braces: `## Pasos {#steps}`. Code, the
  names of example cards and the button **Compile & run** stay as they are.
  `tests/test_guide_languages.py` fails when a translation lost a section, a
  table row or a piece of code; a translation whose sections differ from the
  English ones is not shown, and the English guide is.
- The documentation has a folder per language, `docs/<code>/`, with an index,
  `README.md`, of every page. A translated page keeps the code, the tables and
  where the links of the English page lead; a link to a page not translated
  yet goes to the English one, `../<page>.md`. A section other pages link to
  keeps its English name as an anchor, `<a id="appearance"></a>`, above its
  heading. `tests/test_docs_languages.py` checks all of this, and that every
  language has the same pages. This page stays in English.

## Layout

```
src/sentinel/
  models.py          card, step and compiled-instruction models
  i18n.py            the languages of the web app, and t() for its texts
  locales/           the words of each language for the English texts
    guide/           the guide in each language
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
  elements.py        the saved elements: locators under a name, per platform and common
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
  locator_times.py   how long steps took to find their elements, from past runs
  reports.py         numbers behind the dashboard
  ui/                web app (NiceGUI)
  demo_site/         pages used by the demo cards and the tests
cards/               permanent cards, committed (the examples live here)
demo_app/            source and build scripts of the demo apps (android/, ios/)
cards/local/         your personal cards, never committed
tests/               unit and real-browser tests
README.md            what Sentinel is, installing it and a first run
docs/                one page for each part of Sentinel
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
