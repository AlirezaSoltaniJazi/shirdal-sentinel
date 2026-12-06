# Eseguire le schede in CI

Fa parte della [documentazione di Sentinel in italiano](README.md).

`sentinel ci` scrive workflow di GitHub Actions che eseguono le schede di un progetto, uno per ogni piattaforma, in `.github/workflows/`:

```bash
uv run sentinel ci                  # all four
uv run sentinel ci web api          # only these
uv run sentinel ci android --force  # write over the one that is there
```

| Workflow | Gira su | Che cosa fa |
|---|---|---|
| `sentinel-web.yml` | Linux | Le schede web in un browser, un job per ogni browser della sua lista |
| `sentinel-api.yml` | Linux | Le schede API, senza browser |
| `sentinel-android.yml` | Linux con KVM | Le schede Android su un emulatore, un job per ogni versione di Android della sua lista |
| `sentinel-ios.yml` | macOS | Le schede iOS su un simulatore: l'iPhone più recente, a meno che se ne nomini uno |

Un workflow già presente resta com'è. I workflow sono un punto di partenza: cambia a piacere quando girano, i browser e le versioni di Android.

## L'action

Ogni workflow usa l'action del repository di Sentinel, nella versione che lo ha scritto. L'action installa Sentinel e ciò che serve alla piattaforma: il browser, oppure Appium e il suo driver. Su macOS avvia anche un simulatore. Poi esegue le schede di quella piattaforma:

```yaml
- uses: actions/checkout@v4
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: web            # web, api, android, ios or all
    browser: firefox
    markers: smoke           # only the cards tagged smoke
    environment: Staging     # the variables of Staging, under Test data
```

| Input | Predefinito | Che cos'è |
|---|---|---|
| `platform` | `web` | Le schede da eseguire, per piattaforma: `web`, `api`, `android`, `ios` o `all` |
| `cards` | `cards` | I file o le cartelle delle schede |
| `browser` | `chromium` | Il browser delle schede web |
| `simulator` | l'iPhone più recente | Il simulatore delle schede iOS, per nome o id |
| `markers` | nessuno | Solo le schede con questi tag, come `smoke and not slow` |
| `environment` | quello predefinito | L'ambiente di cui le schede leggono le variabili |
| `args` | nessuno | Altro per pytest, come `--sentinel-keep video` |
| `sentinel` | quello del progetto | Da dove viene Sentinel: la versione nel file `uv.lock` del progetto, altrimenti quella dell'action; oppure un requisito come `shirdal-sentinel==1.30.0` |
| `run` | `true` | `false` installa soltanto, per schede che girano in un passo successivo |

Le schede Android girano dentro il passo dell'emulatore. Perciò il workflow Android chiama l'action con `run: "false"`, poi esegue pytest in
`reactivecircus/android-emulator-runner`.

## Segreti

Un segreto che le schede leggono arriva al job come variabile d'ambiente con lo stesso nome. Aggiungilo nel repository sotto **Settings**, **Secrets and variables**, **Actions**, e passalo al passo:

```yaml
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: api
  env:
    API_TOKEN: ${{ secrets.API_TOKEN }}
```

Di più su nomi e ambienti: [Segreti, variabili e dati di test](secrets-and-variables.md). Quando un'esecuzione fallisce, il workflow conserva
`.sentinel/runs`, con i suoi screenshot e log, come artefatto del job.
