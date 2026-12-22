# Load testing

Part of the [Sentinel documentation](../README.md#documentation).

A load test runs an [API card](api-cards.md) with many virtual users at once,
and measures how the server holds up: how fast it answers, how often it fails,
and how many requests a second it takes. The card's thresholds say what is
good enough, so a run passes or fails like any other test, on your computer or
in CI.

```bash
uv run sentinel load record-shop-api-load
```

```
PASSED  Example: Record shop API, load test  (load, up to 5 users, 25 s, ran to the end)
Requests: 412  failed: 0 (0%)  rate: 16.48/s
Times: avg 6 ms  p50 5 ms  p95 10 ms  p99 16 ms  max 31 ms

Request                      count  errors   rps   p50    p90    p95    p99    max
---------------------------  -----  ------  ----  ----  -----  -----  -----  -----
POST /api/login                137      0%  5.48  7 ms  14 ms  16 ms  18 ms  31 ms
GET /api/records?genre=Jazz    138      0%  5.52  5 ms   7 ms   8 ms  12 ms  20 ms
GET /api/me                    137      0%  5.48  5 ms   6 ms   8 ms   8 ms  14 ms

Thresholds:
  ok   p95: 10 ms (limit 500 ms)
  ok   errors: 0% (limit 1%)
  ok   p95 of POST /api/login: 16 ms (limit 800 ms)
```

## How a virtual user runs a card

Each virtual user is a client of its own. It runs the card's steps from the
first to the last, then pauses for the think time and starts again, until the
run ends:

- It has its own session, so the cookies a server sets stay with that user.
- It keeps its connection to the server open between requests, as a browser or
  an app does, so only its first request takes the time to connect. When the
  server closes the connection, the next request opens a new one. A request
  that was lost because the server closed the connection as it arrived is sent
  once more when that is safe (`GET`, `HEAD`, `PUT`, `DELETE`, `OPTIONS`), and
  the report says how many were; any other counts as failed. A plain run of
  the card opens a connection for each request.
- A value kept with `save` is used by the steps after it, as in a single run.
  Every turn starts with nothing kept.
- A check on an answer that fails marks the request before it as failed. A
  hard check ends the user's turn; a soft check lets it go on.
- The data rows are shared out between the users, one row per turn.

Only requests, checks on an answer and `wait` actions can be part of a load
run: no browser opens and no AI is used. A load run sends far more requests
than a single run, so a card that changes data, such as one that places
orders, changes it many times.

## The load settings of a card

A card's `load:` part says how it is run under load. Without one, any API
card can still be run under load with the usual settings, and the command can
change each of them.

```yaml
name: Records under load
platform: api
start_url: https://shop.example
load:
  shape: load
  users: 50
  duration: 5m
  ramp_up: 30s
  think: 1s-3s
  thresholds: {p95: 800ms, p99: 1500ms, errors: 1%, rps: 20}
  requests:
    POST /api/login: {p95: 1s}
steps:
- type: request
  text: GET /api/records
```

| Setting | What it is | Default |
|---|---|---|
| `shape` | How the number of users changes during the run: see the table below | `load` |
| `users` | How many virtual users | `10` |
| `duration` | How long the users are held: `30s`, `5m`, `1h` or `1h30m` | as long as the shape usually takes |
| `ramp_up` | How long the users take to start, evenly one after another | `10s` |
| `ramp_down` | How long they take to stop at the end | `0s` |
| `think` | A pause between one user's turns: `1s`, or `1s-3s` for a random one | `0s` |
| `rows` | `turn` shares the data rows out in order, `random` picks one each turn | `turn` |
| `thresholds` | What the whole run must stay within to pass | none |
| `requests` | Thresholds for one request alone, by its line as the card writes it | none |
| `max_errors` | The run stops after this many failed requests | never |
| `stages` | For the `custom` shape: the parts of the run, one after another | none |

## Shapes of a run

| Shape | What the users do | What it answers | Usual length |
|---|---|---|---|
| `smoke` | One user for a short while | Does the card work at all, before a bigger run? One error fails it | 30 s |
| `load` | Up to the users, held, and down again | Does the server do well with the traffic it expects? | 5 min |
| `stress` | Up to the users, then 1.5, 2 and 3 times as many, then back to the users | Where does it break, and does it recover afterwards? | 10 min |
| `spike` | A tenth of the users, then all of them at once, then a tenth again | Does it survive a sudden burst? | 5 min |
| `soak` | The users held for a long time | Does it slow down or leak over hours? | 1 h |
| `breakpoint` | More and more users, up to `users`, until a threshold breaks | How much can it take? | 10 min, or until it breaks |
| `custom` | The stages the card lists | Anything else | the stages' own |

A stress run reports each part of the run apart, so the times while it was
pushed hardest, and the times once it was back to the usual users, can be
compared. A breakpoint run looks at the last five seconds, once a second, and
stops at the first threshold they break. It reports how many users were
running then and how many requests a second the server took. It passes when
nothing broke up to `users`, so it needs a threshold on times or errors: `rps`
does not count while it climbs, since it starts with one user.

In a custom run, every stage moves the users evenly to its own number in its
own time. A stage of no length jumps there at once:

```yaml
load:
  shape: custom
  stages:
  - {duration: 0, users: 10}
  - {duration: 2m, users: 10}
  - {duration: 1m, users: 40}
  - {duration: 2m, users: 40}
```

## Thresholds

| Threshold | What it measures | Passes when |
|---|---|---|
| `avg`, `p50`, `p90`, `p95`, `p99`, `max` | The time of an answer: `800ms`, `1.5s`, or a bare number of milliseconds | at most this |
| `errors` | The share of requests that failed, such as `1%` | at most this |
| `rps` | Requests a second over the whole run | at least this |

`p95: 800ms` means that 95 of every 100 answers came within 800 ms. A request
fails when no answer came, when its status is not the one the step expects,
when a value could not be kept, or when a check on its answer failed.

Without any threshold a run cannot fail on speed or errors, and the report
says so. `sentinel check` warns of it too, and reports a threshold under
`requests` that names no request of the card.

## The command

It takes one card or several, by id or file, or a folder: every card in it
that has load settings. Several run one after another, and the worst of them
decides how the command ends. A card in the folder that cannot be read stops
the command before the first run, and so do two cards with the same id, since
their reports would replace each other. `Ctrl+C` leaves out the cards after the
one that is running.

| Option | What it does |
|---|---|
| `--shape` | Use this shape in place of the card's |
| `--users`, `--duration`, `--ramp-up`, `--think` | Change one of the card's load settings for this run |
| `--env ENVIRONMENT` | The environment under Test data whose values the card reads |
| `--allow-production` | Run even when the environment is named `Production`, `prod` or `live` |
| `--max-users N` | The most users allowed at once, in place of the setting |
| `--export FORMATS` | Also write the report as `html`, `json`, `csv` or `junit`: one, or several with commas |
| `--export-to FOLDER` | Where `--export` writes. Without it: `load-report` |
| `--json FILE` | Also write the report to this file |
| `--compare RUN` | Fail when the run is worse than an earlier one: `baseline`, the id of a kept run, a report's JSON file, or a folder of them |
| `--tolerance SHARE` | How much worse `--compare` lets the p95 and the rate be. Without it: `20%` |
| `--set-baseline` | Compare the card's later runs with this one, when it passes |
| `--quiet` | Leave out the line printed once a second while it runs |

While it runs, a line every second says how far it got, how many users are
running, how many requests a second are answered and the p95 of the last five
seconds. `Ctrl+C` stops the run, and the report shows what was done until then.

The command ends with `0` when the run passed, `1` when it failed and `2` when
it could not start, such as for a card that runs in a browser or a secret that
is not set.

## The report

Every run is kept as a file under `.sentinel/load/`, and the command prints
where. It has:

- the outcome, the shape, the most users, how long it ran and why it ended;
- the requests, the failures, the rate and the times of the whole run;
- the same for each request of the card;
- each threshold with its limit, what was measured and whether it held;
- the errors, by kind and request, with how often, when first, and one message
  of each, with secrets hidden as in any report;
- every second of the run: users, requests, failures, p50, p95 and p99;
- each part of the run, for a shape of several parts;
- for a breakpoint run, where it broke;
- how busy the computer that sent the load was.

The users all run in one Python process, which works on one core at a time.
When that core was busy most of the run, the report says so: the times may
then show the limits of the computer that sent the load rather than the
server's. Run fewer users from it, or add a think time. When it ran out of
connections, so that some requests never left it, those errors are named apart
and the report says so: run fewer users, or let it open more files at once
(`ulimit -n`).

## Runs over time

The **Performance** page of the web app lists every load run that is kept:
from the web app, from the command, and reports brought in with **Import a
report**, such as the JSON file of a CI job. Filter them by card, shape,
environment and result. For one card it draws how the p95, the failures and
the rate went from run to run, each with its threshold.

**Runs to keep** in the settings counts for load runs too: after a run, the
older reports past that number are removed. A baseline stays.

## Is it slower than before?

A threshold says what is good enough. To notice that the server got slower
while it still is good enough, compare a run with an earlier one:

```bash
uv run sentinel load record-shop-api-load --set-baseline
uv run sentinel load record-shop-api-load --compare baseline
```

The first command makes its run the card's baseline, if it passes. In the web
app, **Make it the baseline** on a report does the same. The second one fails
when its run is worse than the baseline:

| Figure | Worse when |
|---|---|
| The p95, of the whole run and of each request | it is more than 20% longer, and by at least 10 ms |
| The requests a second | they are more than 20% fewer |
| The failures | their share is more than 1 percentage point higher |
| The most users, for two `breakpoint` runs | they are more than 20% fewer. Nothing else decides then |

A `breakpoint` run that broke can be a baseline too. Compared with another one,
it fails only when the server took fewer users than before.

`--tolerance 10%` changes the 20%. The other times are shown beside these and
do not decide. Two runs with another shape, environment or number of users can
be compared too, and the report says that they are not alike.

In the web app, **Compare with** on a report sets any two runs of a card side
by side, with their charts drawn over each other.

A CI job starts without the runs of the one before it. Keep the report of a
good run in the repository, and compare with that. Given a folder, each card
is compared with the file named after it:

```bash
uv run sentinel load cards --quiet --export json --export-to load-baseline
uv run sentinel load cards --quiet --compare load-baseline
```

Make it on the same kind of computer that compares with it: a laptop and a CI
runner do not send the same load.

## Limits that keep a run safe

- A run refuses an environment named `Production`, `prod` or `live` unless
  `--allow-production` says it is meant: a load test slows a service for its
  real users.
- A run starts at most 500 users at once. Change it for the project in
  `pyproject.toml`, or for one run with `--max-users`:

```toml
[tool.sentinel.load]
max_users = 1000
```

## The report as a file

`--export` writes the report for others to read or to work with. In the web
app, **Save as** on the page of a report gives the same files.

```bash
uv run sentinel load record-shop-api-load --export html,csv --export-to reports
```

| Format | Files | What is in it |
|---|---|---|
| `html` | `<card>.html` | One page with the thresholds, charts and tables. It needs no network, and prints to PDF from a browser |
| `json` | `<card>.json` | All of the report. `format` goes up when a part of it changes its meaning |
| `csv` | `<card>-requests.csv`, `<card>-timeline.csv` | The figures of each request, and the run second by second |
| `junit` | `<card>.junit.xml` | A test for the run and one for each threshold, for a CI server that shows test results |

Secrets are hidden in them as they are in the report itself.

## In CI

The command ends with `1` when a threshold breaks, so the job fails with it.
Given a folder, it runs every card in it that has load settings, one after
another:

```bash
uv run sentinel load cards --env Staging --quiet --export html,json,junit
```

For GitHub Actions, `sentinel ci` writes a workflow that does this:

```bash
uv run sentinel ci load
```

`sentinel-load.yml` is started by hand and once a week, not on every push: a
load run takes minutes, and slows the server it asks. It shows the figures on
the job's page and keeps the reports as an artifact. The action it uses takes
`load: true`, `cards`, `environment`, and more options of the command in
`args`, such as `--users 50 --duration 2m`. To hold pull requests to the
thresholds, add `pull_request:` to the workflow's `on:`, with a short
`--duration`, or `--shape smoke`.

## Example card

**Example: Record shop API, load test** signs in, searches the records and
reads the account as five shoppers at once for twenty seconds, against the
demo site. Start the demo site with `uv run sentinel demo`, or the web app,
which serves it. As a plain run, the card goes through its steps once.

## What load tests do not do yet

- All the users run on one computer.
