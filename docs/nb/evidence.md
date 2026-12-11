# Bevis: skjermbilder, video og logger

Del av [Sentinel-dokumentasjonen på norsk](README.md).

Stilles inn på siden Innstillinger (eller under `[tool.sentinel.capture]`):

- **Skjermbilder:** bare når et trinn feiler (standard), eller etter hvert
  trinn.
- **Video:** ta opp hver kjøring: nettleseren til et nettkort som
  `video.webm`, skjermen på enheten til et Android- eller iOS-kort som
  `device.mp4`.

Et kort kan bestemme video selv: **Videoopptak** i innstillingene er **Som i
Innstillinger**, **Ta alltid opp** eller **Ta aldri opp**
(`session: {video: true}` eller `false` i filen). Bruk det til å ta opp ett
kort uten å ta opp alle, eller til å holde et kort utenfor opptakene.

Begge vises på siden til kjøringen og lagres under
`.sentinel/runs/<run id>/`.

**Videoen av en enhet** lages med det systemene har med seg: skjermopptakeren
på Android-enheten, nådd via `adb`, og Xcodes opptaker for en simulator.
Ingenting installeres for dette.

- Androids opptaker avslutter en fil etter tre minutter, så en lengre kjøring
  kommer i deler, `device.mp4`, `device-2.mp4` og så videre, hver vist på
  siden til kjøringen. En del blir liggende på enheten mens kjøringen
  fortsetter, og fjernes derfra etterpå.
- Et kort som bruker både en nettleser og en enhet, får begge videoene.
- Xcodes opptaker skriver bare et bilde når skjermen endrer seg. Derfor
  holdes det siste bildet i videoen fra en simulator til kjøringen er over:
  en kjøring på en skjerm som aldri endrer seg, beholder en video som er like
  lang som kjøringen, av det ene bildet.
- Skjermen på en ekte iPhone tas ikke opp ennå. Når en video ikke kan lages,
  fortsetter kjøringen, og de siste linjene sier hvorfor.
- En video viser det skjermen viste: en hemmelighet skrevet inn i et felt som
  ikke skjuler den, kan leses der.

Prøvd her på en Android 16-emulator og en iOS 26.5-simulator med
eksempelkortene: begge videoene ble lagret og spilles av på siden til
kjøringen. Ikke prøvd: en ekte telefon, og en kjøring på mer enn tre minutter,
som bare er testet med en erstatningsopptaker.

<a id="logs-of-a-run"></a>

## Logger fra en kjøring

En kjøring kan beholde det som ble spurt om på internett og det som ble
notert mens kortet kjørte. Hver er en fil under `.sentinel/runs/<run id>/`,
lenket fra siden til kjøringen, med verdiene til kortets hemmeligheter skrevet
som prikker.

| Hva | For | Fil | Innstilling |
|---|---|---|---|
| Nettleserens nettverkslogg | Nettkort | `browser.har` | `network_log` |
| Nettleserens konsoll | Nettkort | `console.log` | `console_log` |
| Enhetens nettverkslogg | Android-kort | `network.har` | `network_log` |
| Appens logg | Android- og iOS-kort | `device.log` | `device_log` |

```toml
[tool.sentinel.capture]
network_log = true     # off unless set
console_log = true     # off unless set
device_log = false     # on unless set
```

- **Nettverksloggen til en nettleser** inneholder hver forespørsel i økten med
  det som ble sendt og svart: en HAR-fil, som nettlesere og API-verktøy åpner.
  Nettleseren skriver den selv, så ingenting installeres og ingen proxy står
  imellom. Innhold som ikke er tekst, som et bilde, noteres men lagres ikke,
  og innhold lagres opptil 64 000 tegn.
- **Konsollen** inneholder det sidene skrev i den, med alvorlighetsgraden for
  hver linje og stedet i skriptet den kom fra, og feil i skript som ingen
  fanget. En kjøring der sidene ikke skrev noe, lagrer ingen fil.
- Et kort som sjekkes på flere språk, åpner en nettleser for hvert: det lagrer
  én fil av hver sort per språk, som `browser-de-DE.har`.
- Nettverksloggen til en Android-enhet og loggen til en app er beskrevet i
  [Enheter](devices.md).
- En iOS-kjøring lagrer ingen nettverkslogg. En simulator bruker Macens eget
  nettverk, så å lese det ville bety å stille inn Macens proxy, og Sentinel
  lar Macens innstillinger være i fred. Siden
  [Nettverkslogg](devices.md#network-log) forklarer hvordan man leser en
  simulator for hånd.

**Velge for én kjøring.** **Behold** ved siden av knappene for å kjøre et kort
sier hva neste kjøring beholder: video, nettverkslogg, konsoll, appens logg.
Den starter på **Som Innstillinger og kortet sier**; slå den av for å velge.
Valget er ditt, gjelder for de neste kjøringene og går foran det
Innstillinger og kortet sier. Fra kommandolinjen:

```bash
uv run sentinel run my-card --keep video,network,console
uv run sentinel run --keep none          # keep nothing, whatever the settings say
```

Prøvd her i Chrome og Chromium med demonettstedet: forespørslene med
innholdet sitt og en linje fra konsollen ble lagret, en hemmelighet ble
skrevet som prikker, og valget ved siden av **Kjør** nådde frem til
kjøringen.
