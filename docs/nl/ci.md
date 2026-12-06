# De kaarten in CI uitvoeren

Onderdeel van de [documentatie van Sentinel in het Nederlands](README.md).

`sentinel ci` schrijft GitHub Actions-workflows die de kaarten van een project uitvoeren, één voor elk platform, in `.github/workflows/`:

```bash
uv run sentinel ci                  # all four
uv run sentinel ci web api          # only these
uv run sentinel ci android --force  # write over the one that is there
```

| Workflow | Draait op | Wat hij doet |
|---|---|---|
| `sentinel-web.yml` | Linux | De webkaarten in een browser, één job voor elke browser van zijn lijst |
| `sentinel-api.yml` | Linux | De API-kaarten, zonder browser |
| `sentinel-android.yml` | Linux met KVM | De Android-kaarten op een emulator, één job voor elke Android-versie van zijn lijst |
| `sentinel-ios.yml` | macOS | De iOS-kaarten op een simulator: de nieuwste iPhone, tenzij er een genoemd is |

Een workflow die er al is, blijft zoals hij is. De workflows zijn een begin: verander naar wens wanneer ze draaien, de browsers en de Android-versies.

## De action

Elke workflow gebruikt de action uit de repository van Sentinel, in de versie die hem schreef. De action installeert Sentinel en wat het platform nodig heeft: de browser, of Appium en zijn driver. Op macOS start hij ook een simulator. Daarna voert hij de kaarten van dat platform uit:

```yaml
- uses: actions/checkout@v4
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: web            # web, api, android, ios or all
    browser: firefox
    markers: smoke           # only the cards tagged smoke
    environment: Staging     # the variables of Staging, under Test data
```

| Invoer | Standaard | Wat het is |
|---|---|---|
| `platform` | `web` | De kaarten die draaien, naar hun platform: `web`, `api`, `android`, `ios` of `all` |
| `cards` | `cards` | De kaartbestanden of -mappen |
| `browser` | `chromium` | De browser van de webkaarten |
| `simulator` | de nieuwste iPhone | De simulator van de iOS-kaarten, op naam of id |
| `markers` | geen | Alleen de kaarten met deze tags, zoals `smoke and not slow` |
| `environment` | de standaardomgeving | De omgeving waarvan de kaarten de variabelen lezen |
| `args` | geen | Meer voor pytest, zoals `--sentinel-keep video` |
| `sentinel` | die van het project | Waar Sentinel vandaan komt: de versie in het bestand `uv.lock` van het project, anders die van de action; of een vereiste zoals `shirdal-sentinel==1.30.0` |
| `run` | `true` | `false` installeert alleen, voor kaarten die in een latere stap draaien |

Android-kaarten draaien binnen de stap van de emulator. Daarom roept de Android-workflow de action aan met `run: "false"`, en voert daarna pytest uit in
`reactivecircus/android-emulator-runner`.

## Geheimen

Een geheim dat de kaarten lezen, bereikt de job als omgevingsvariabele met dezelfde naam. Voeg het in de repository toe onder **Settings**, **Secrets and variables**, **Actions**, en geef het aan de stap:

```yaml
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: api
  env:
    API_TOKEN: ${{ secrets.API_TOKEN }}
```

Meer over namen en omgevingen: [Geheimen, variabelen en testgegevens](secrets-and-variables.md). Als een run mislukt, bewaart de workflow
`.sentinel/runs`, met zijn screenshots en logs, als artefact van de job.
