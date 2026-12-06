# Kjøre kortene i CI

Del av [Sentinel-dokumentasjonen på norsk](README.md).

`sentinel ci` skriver GitHub Actions-arbeidsflyter som kjører kortene i et prosjekt, én for hver plattform, i `.github/workflows/`:

```bash
uv run sentinel ci                  # all four
uv run sentinel ci web api          # only these
uv run sentinel ci android --force  # write over the one that is there
```

| Arbeidsflyt | Kjører på | Hva den gjør |
|---|---|---|
| `sentinel-web.yml` | Linux | Webkortene i en nettleser, én jobb for hver nettleser i listen |
| `sentinel-api.yml` | Linux | API-kortene, uten nettleser |
| `sentinel-android.yml` | Linux med KVM | Android-kortene på en emulator, én jobb for hver Android-versjon i listen |
| `sentinel-ios.yml` | macOS | iOS-kortene på en simulator: den nyeste iPhonen, med mindre en er navngitt |

En arbeidsflyt som allerede finnes, blir latt være. Arbeidsflytene er en start: endre som du vil når de kjører, nettleserne og Android-versjonene.

## Handlingen

Hver arbeidsflyt bruker handlingen fra Sentinels repository, i versjonen som skrev den. Handlingen installerer Sentinel og det plattformen trenger: nettleseren, eller Appium og driveren. På macOS starter den også en simulator. Så kjører den kortene for den plattformen:

```yaml
- uses: actions/checkout@v7
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.31.0
  with:
    platform: web            # web, api, android, ios or all
    browser: firefox
    markers: smoke           # only the cards tagged smoke
    environment: Staging     # the variables of Staging, under Test data
```

| Inndata | Standard | Hva det er |
|---|---|---|
| `platform` | `web` | Kortene som skal kjøres, etter plattform: `web`, `api`, `android`, `ios` eller `all` |
| `cards` | `cards` | Kortfilene eller -mappene |
| `browser` | `chromium` | Nettleseren for webkortene |
| `simulator` | den nyeste iPhonen | Simulatoren for iOS-kortene, etter navn eller id |
| `markers` | ingen | Bare kortene med disse taggene, som `smoke and not slow` |
| `environment` | standardmiljøet | Miljøet som kortene leser variablene fra |
| `args` | ingen | Mer til pytest, som `--sentinel-keep video` |
| `sentinel` | prosjektets | Hvor Sentinel kommer fra: versjonen i prosjektets `uv.lock`, ellers handlingens egen; eller et krav som `shirdal-sentinel==1.31.0` |
| `run` | `true` | `false` bare installerer, for kort som kjører i et senere trinn |

Android-kort kjører inne i emulatorens trinn. Derfor kaller Android-arbeidsflyten handlingen med `run: "false"`, og kjører så pytest i
`reactivecircus/android-emulator-runner`.

## Hemmeligheter

En hemmelighet som kortene leser, når jobben som en miljøvariabel med samme navn. Legg den til i repositoryet under **Settings**, **Secrets and variables**, **Actions**, og gi den til trinnet:

```yaml
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.31.0
  with:
    platform: api
  env:
    API_TOKEN: ${{ secrets.API_TOKEN }}
```

Mer om navn og miljøer: [Hemmeligheter, variabler og testdata](secrets-and-variables.md). Når en kjøring feiler, beholder arbeidsflyten
`.sentinel/runs`, med skjermbilder og logger, som en artefakt av jobben.
