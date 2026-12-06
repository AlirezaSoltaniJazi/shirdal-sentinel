# Die Karten in CI ausführen

Teil der [Dokumentation von Sentinel auf Deutsch](README.md).

`sentinel ci` schreibt GitHub-Actions-Workflows, die die Karten eines Projekts ausführen, einen für jede Plattform, in `.github/workflows/`:

```bash
uv run sentinel ci                  # all four
uv run sentinel ci web api          # only these
uv run sentinel ci android --force  # write over the one that is there
```

| Workflow | Läuft auf | Was er tut |
|---|---|---|
| `sentinel-web.yml` | Linux | Die Webkarten in einem Browser, ein Job für jeden Browser seiner Liste |
| `sentinel-api.yml` | Linux | Die API-Karten, ohne Browser |
| `sentinel-android.yml` | Linux mit KVM | Die Android-Karten auf einem Emulator, ein Job für jede Android-Version seiner Liste |
| `sentinel-ios.yml` | macOS | Die iOS-Karten auf einem Simulator: das neueste iPhone, wenn keins genannt ist |

Ein Workflow, der schon da ist, bleibt, wie er ist. Die Workflows sind ein Anfang: Ändern Sie nach Belieben, wann sie laufen, die Browser und die Android-Versionen.

## Die Action

Jeder Workflow nutzt die Action aus dem Repository von Sentinel, in der Version, die ihn geschrieben hat. Die Action installiert Sentinel und was die Plattform braucht: den Browser, oder Appium und seinen Treiber. Unter macOS startet sie außerdem einen Simulator. Dann führt sie die Karten dieser Plattform aus:

```yaml
- uses: actions/checkout@v7
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: web            # web, api, android, ios or all
    browser: firefox
    markers: smoke           # only the cards tagged smoke
    environment: Staging     # the variables of Staging, under Test data
```

| Eingabe | Standard | Was es ist |
|---|---|---|
| `platform` | `web` | Die auszuführenden Karten, nach ihrer Plattform: `web`, `api`, `android`, `ios` oder `all` |
| `cards` | `cards` | Die Kartendateien oder -ordner |
| `browser` | `chromium` | Der Browser der Webkarten |
| `simulator` | das neueste iPhone | Der Simulator der iOS-Karten, nach Name oder ID |
| `markers` | keine | Nur die Karten mit diesen Tags, etwa `smoke and not slow` |
| `environment` | die Standardumgebung | Die Umgebung, deren Variablen die Karten lesen |
| `args` | keine | Mehr für pytest, etwa `--sentinel-keep video` |
| `sentinel` | die des Projekts | Woher Sentinel kommt: die Version in der Datei `uv.lock` des Projekts, sonst die der Action; oder eine Anforderung wie `shirdal-sentinel==1.30.0` |
| `run` | `true` | `false` installiert nur, für Karten, die in einem späteren Schritt laufen |

Android-Karten laufen im Schritt des Emulators. Deshalb ruft der Android-Workflow die Action mit `run: "false"` auf und führt dann pytest aus in
`reactivecircus/android-emulator-runner`.

## Geheimnisse

Ein Geheimnis, das die Karten lesen, erreicht den Job als Umgebungsvariable mit demselben Namen. Legen Sie es im Repository unter **Settings**, **Secrets and variables**, **Actions** an und geben Sie es an den Schritt weiter:

```yaml
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: api
  env:
    API_TOKEN: ${{ secrets.API_TOKEN }}
```

Mehr zu Namen und Umgebungen: [Geheimnisse, Variablen und Testdaten](secrets-and-variables.md). Schlägt ein Lauf fehl, behält der Workflow
`.sentinel/runs`, mit seinen Screenshots und Logs, als Artefakt des Jobs.
