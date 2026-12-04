# Secrets, variables and test data

Part of the [Sentinel documentation](../README.md#documentation).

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
