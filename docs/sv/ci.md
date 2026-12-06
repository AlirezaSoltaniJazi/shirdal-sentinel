# Köra korten i CI

Del av [Sentinels dokumentation på svenska](README.md).

`sentinel ci` skriver GitHub Actions-arbetsflöden som kör ett projekts kort, ett för varje plattform, i `.github/workflows/`:

```bash
uv run sentinel ci                  # all four
uv run sentinel ci web api          # only these
uv run sentinel ci android --force  # write over the one that is there
```

| Arbetsflöde | Körs på | Vad det gör |
|---|---|---|
| `sentinel-web.yml` | Linux | Webbkorten i en webbläsare, ett jobb för varje webbläsare i listan |
| `sentinel-api.yml` | Linux | API-korten, utan webbläsare |
| `sentinel-android.yml` | Linux med KVM | Android-korten på en emulator, ett jobb för varje Android-version i listan |
| `sentinel-ios.yml` | macOS | iOS-korten på en simulator: den nyaste iPhonen, om ingen annan anges |

Ett arbetsflöde som redan finns lämnas som det är. Arbetsflödena är en början: ändra som du vill när de körs, webbläsarna och Android-versionerna.

## Åtgärden

Varje arbetsflöde använder åtgärden från Sentinels repository, i den version som skrev det. Åtgärden installerar Sentinel och det plattformen behöver: webbläsaren, eller Appium och dess drivrutin. På macOS startar den också en simulator. Sedan kör den plattformens kort:

```yaml
- uses: actions/checkout@v4
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: web            # web, api, android, ios or all
    browser: firefox
    markers: smoke           # only the cards tagged smoke
    environment: Staging     # the variables of Staging, under Test data
```

| Indata | Standard | Vad det är |
|---|---|---|
| `platform` | `web` | Korten som ska köras, efter plattform: `web`, `api`, `android`, `ios` eller `all` |
| `cards` | `cards` | Kortfilerna eller -mapparna |
| `browser` | `chromium` | Webbkortens webbläsare |
| `simulator` | den nyaste iPhonen | iOS-kortens simulator, efter namn eller id |
| `markers` | inga | Bara korten med de här taggarna, till exempel `smoke and not slow` |
| `environment` | standardmiljön | Miljön vars variabler korten läser |
| `args` | inga | Mer till pytest, till exempel `--sentinel-keep video` |
| `sentinel` | projektets | Var Sentinel kommer ifrån: versionen i projektets `uv.lock`, annars åtgärdens egen; eller ett krav som `shirdal-sentinel==1.30.0` |
| `run` | `true` | `false` installerar bara, för kort som körs i ett senare steg |

Android-kort körs inuti emulatorns steg. Därför anropar Android-arbetsflödet åtgärden med `run: "false"`, och kör sedan pytest i
`reactivecircus/android-emulator-runner`.

## Hemligheter

En hemlighet som korten läser når jobbet som en miljövariabel med samma namn. Lägg till den i repositoryt under **Settings**, **Secrets and variables**, **Actions**, och ge den till steget:

```yaml
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: api
  env:
    API_TOKEN: ${{ secrets.API_TOKEN }}
```

Mer om namn och miljöer: [Hemligheter, variabler och testdata](secrets-and-variables.md). När en körning misslyckas sparar arbetsflödet
`.sentinel/runs`, med skärmbilder och loggar, som en artefakt av jobbet.
