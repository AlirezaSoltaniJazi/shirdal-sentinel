# Spouštění karet v CI

Součást [dokumentace Sentinelu v češtině](README.md).

`sentinel ci` zapíše workflowy GitHub Actions, které spouštějí karty projektu, jeden pro každou platformu, do složky `.github/workflows/`:

```bash
uv run sentinel ci                  # all four
uv run sentinel ci web api          # only these
uv run sentinel ci android --force  # write over the one that is there
```

| Workflow | Běží na | Co dělá |
|---|---|---|
| `sentinel-web.yml` | Linux | Webové karty v prohlížeči, jeden job pro každý prohlížeč ze seznamu |
| `sentinel-api.yml` | Linux | Karty API, bez prohlížeče |
| `sentinel-android.yml` | Linux s KVM | Karty Android na emulátoru, jeden job pro každou verzi Androidu ze seznamu |
| `sentinel-ios.yml` | macOS | Karty iOS na simulátoru: nejnovější iPhone, pokud není uveden jiný |

Workflow, který už existuje, zůstane, jak je. Workflowy jsou začátek: měňte podle libosti, kdy běží, prohlížeče i verze Androidu.

## Akce

Každý workflow používá akci z repozitáře Sentinelu ve verzi, která ho zapsala. Akce nainstaluje Sentinel a to, co platforma potřebuje: prohlížeč, nebo Appium a jeho ovladač. Na macOS navíc spustí simulátor. Potom spustí karty dané platformy:

```yaml
- uses: actions/checkout@v4
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: web            # web, api, android, ios or all
    browser: firefox
    markers: smoke           # only the cards tagged smoke
    environment: Staging     # the variables of Staging, under Test data
```

| Vstup | Výchozí | Co to je |
|---|---|---|
| `platform` | `web` | Karty ke spuštění podle platformy: `web`, `api`, `android`, `ios` nebo `all` |
| `cards` | `cards` | Soubory nebo složky karet |
| `browser` | `chromium` | Prohlížeč webových karet |
| `simulator` | nejnovější iPhone | Simulátor karet iOS, podle názvu nebo id |
| `markers` | žádné | Jen karty s těmito štítky, například `smoke and not slow` |
| `environment` | výchozí prostředí | Prostředí, jehož proměnné karty čtou |
| `args` | žádné | Další argumenty pro pytest, například `--sentinel-keep video` |
| `sentinel` | podle projektu | Odkud se Sentinel vezme: verze v souboru `uv.lock` projektu, jinak verze akce; nebo požadavek jako `shirdal-sentinel==1.30.0` |
| `run` | `true` | `false` jen instaluje, pro karty, které běží v pozdějším kroku |

Karty Android běží uvnitř kroku emulátoru. Proto workflow pro Android volá akci s `run: "false"` a potom spustí pytest v
`reactivecircus/android-emulator-runner`.

## Tajemství

Tajemství, které karty čtou, se do jobu dostane jako proměnná prostředí se stejným názvem. Přidejte ho v repozitáři pod **Settings**, **Secrets and variables**, **Actions** a předejte ho kroku:

```yaml
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: api
  env:
    API_TOKEN: ${{ secrets.API_TOKEN }}
```

Více o názvech a prostředích: [Tajemství, proměnné a testovací data](secrets-and-variables.md). Když běh selže, workflow si ponechá
`.sentinel/runs` i se snímky obrazovky a logy jako artefakt jobu.
