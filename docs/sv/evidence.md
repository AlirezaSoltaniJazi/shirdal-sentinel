# Bevis: skärmbilder, video och loggar

Del av [Sentinels dokumentation på svenska](README.md).

Ställs in på sidan Inställningar (eller under `[tool.sentinel.capture]`):

- **Skärmbilder:** bara när ett steg misslyckas (standard), eller efter varje
  steg.
- **Video:** spela in varje körning: webbläsaren för ett webbkort som
  `video.webm`, enhetens skärm för ett Android- eller iOS-kort som
  `device.mp4`.

Ett kort kan bestämma om video själv: **Videoinspelning** i dess
inställningar är **Som i Inställningar**, **Spela alltid in** eller **Spela
aldrig in** (`session: {video: true}` eller `false` i filen). Använd det för
att spela in ett kort utan att spela in alla, eller för att hålla ett kort
utanför inspelningarna.

Båda visas på körningens sida och sparas under `.sentinel/runs/<run id>/`.

**Videon av en enhet** görs med det systemen har med sig: skärminspelaren på
Android-enheten, som nås via `adb`, och Xcodes för en simulator. Ingenting
installeras för detta.

- Androids inspelare avslutar en fil efter tre minuter, så en längre körning
  kommer i delar, `device.mp4`, `device-2.mp4` och så vidare, var och en visad
  på körningens sida. En del ligger kvar på enheten medan körningen
  fortsätter, och tas bort därifrån efteråt.
- Ett kort som använder både en webbläsare och en enhet får båda videorna.
- Xcodes inspelare skriver bara en bild när skärmen ändras. Därför hålls den
  sista bilden i videon från en simulator kvar tills körningen är över: en
  körning på en skärm som aldrig ändras behåller en video som är lika lång
  som körningen, av den enda bilden.
- Skärmen på en riktig iPhone spelas inte in än. När en video inte kan göras
  fortsätter körningen, och dess sista rader säger varför.
- En video visar det skärmen visade: en hemlighet som skrivs i ett fält som
  inte döljer den kan läsas där.

Provat här på en Android 16-emulator och en iOS 26.5-simulator med
exempelkorten: båda videorna sparades och spelas upp på körningens sida. Inte
provat: en riktig telefon, och en körning på mer än tre minuter, som bara är
testad med en ersättningsinspelare.

<a id="logs-of-a-run"></a>

## Loggar från en körning

En körning kan spara det som efterfrågades på internet och det som noterades
medan kortet kördes. Var och en är en fil under `.sentinel/runs/<run id>/`,
länkad från körningens sida, med värdena för kortets hemligheter skrivna som
punkter.

| Vad | För | Fil | Inställning |
|---|---|---|---|
| Webbläsarens nätverkslogg | Webbkort | `browser.har` | `network_log` |
| Webbläsarens konsol | Webbkort | `console.log` | `console_log` |
| Enhetens nätverkslogg | Android-kort | `network.har` | `network_log` |
| Appens logg | Android- och iOS-kort | `device.log` | `device_log` |

```toml
[tool.sentinel.capture]
network_log = true     # off unless set
console_log = true     # off unless set
device_log = false     # on unless set
```

- **Nätverksloggen för en webbläsare** innehåller varje begäran i sessionen
  med det som skickades och besvarades: en HAR-fil, som webbläsare och
  API-verktyg öppnar. Webbläsaren skriver den själv, så ingenting installeras
  och ingen proxy sitter emellan. Innehåll som inte är text, som en bild,
  noteras men sparas inte, och innehåll sparas upp till 64 000 tecken.
- **Konsolen** innehåller det sidorna skrev i den, med allvarlighetsgraden för
  varje rad och platsen i skriptet den kom från, och fel i skript som ingen
  fångade. En körning vars sidor inte skrev något sparar ingen fil.
- Ett kort som kontrolleras på flera språk öppnar en webbläsare för varje: det
  sparar en fil av varje sort per språk, som `browser-de-DE.har`.
- Nätverksloggen för en Android-enhet och loggen för en app beskrivs i
  [Enheter](devices.md).
- En iOS-körning sparar ingen nätverkslogg. En simulator använder Macens eget
  nätverk, så att läsa det skulle innebära att ställa in Macens proxy, och
  Sentinel låter Macens inställningar vara. Sidan
  [Nätverkslogg](devices.md#network-log) beskriver hur man läser en
  simulator för hand.

**Välja för en körning.** **Behåll** bredvid knapparna för att köra ett kort
säger vad nästa körning sparar: video, nätverkslogg, konsol, appens logg. Den
börjar på **Som Inställningar och kortet säger**; stäng av det för att välja.
Valet är ditt, gäller för följande körningar och går före det Inställningar
och kortet säger. Från kommandoraden:

```bash
uv run sentinel run my-card --keep video,network,console
uv run sentinel run --keep none          # keep nothing, whatever the settings say
```

Provat här i Chrome och Chromium med demowebbplatsen: begärandena med sitt
innehåll och en rad från konsolen sparades, en hemlighet skrevs som punkter,
och valet bredvid **Kör** nådde körningen.
