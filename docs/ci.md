# Running the cards in CI

Part of the [Sentinel documentation](../README.md#documentation).

`sentinel ci` writes GitHub Actions workflows that run the cards of a
project, one for each platform, into `.github/workflows/`:

```bash
uv run sentinel ci                  # all four
uv run sentinel ci web api          # only these
uv run sentinel ci android --force  # write over the one that is there
```

| Workflow | Runs on | What it does |
|---|---|---|
| `sentinel-web.yml` | Linux | The web cards in a browser, one job for each browser of its list |
| `sentinel-api.yml` | Linux | The API cards, with no browser |
| `sentinel-android.yml` | Linux with KVM | The Android cards on an emulator, one job for each Android version of its list |
| `sentinel-ios.yml` | macOS | The iOS cards on a simulator: the newest iPhone, unless one is named |

A workflow that is already there is left as it is. The workflows are a
start: change when they run, the browsers and the Android versions as you
like.

## The action

Each workflow uses the action of Sentinel's repository, at the version that
wrote it. The action installs Sentinel and what the platform needs: the
browser, or Appium and its driver. On macOS it also boots a simulator. Then
it runs the cards of that platform:

```yaml
- uses: actions/checkout@v7
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.31.0
  with:
    platform: web            # web, api, android, ios or all
    browser: firefox
    markers: smoke           # only the cards tagged smoke
    environment: Staging     # the variables of Staging, under Test data
```

| Input | Default | What it is |
|---|---|---|
| `platform` | `web` | The cards to run, by their platform: `web`, `api`, `android`, `ios` or `all` |
| `cards` | `cards` | The card files or folders |
| `browser` | `chromium` | The browser of the web cards |
| `simulator` | the newest iPhone | The simulator of the iOS cards, by its name or id |
| `markers` | none | Only the cards with these tags, such as `smoke and not slow` |
| `environment` | the default one | The environment whose variables the cards read |
| `args` | none | More for pytest, such as `--sentinel-keep video` |
| `sentinel` | the project's | Where Sentinel comes from: the version in the project's `uv.lock`, else the action's own; or a requirement such as `shirdal-sentinel==1.31.0` |
| `run` | `true` | `false` only installs, for cards that run in a later step |

Android cards run inside the step of the emulator. So the Android workflow
calls the action with `run: "false"`, and then runs pytest in
`reactivecircus/android-emulator-runner`.

## Secrets

A secret the cards read reaches the job as an environment variable of the
same name. Add it under the repository's **Settings**, **Secrets and
variables**, **Actions**, and give it to the step:

```yaml
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.31.0
  with:
    platform: api
  env:
    API_TOKEN: ${{ secrets.API_TOKEN }}
```

More on names and environments: [Secrets, variables and test
data](secrets-and-variables.md). When a run fails, the workflow keeps
`.sentinel/runs`, with its screenshots and logs, as an artifact of the job.
