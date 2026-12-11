# Bewijs: schermafbeeldingen, video en logs

Onderdeel van de [documentatie van Sentinel in het Nederlands](README.md).

In te stellen op de pagina Instellingen (of onder `[tool.sentinel.capture]`):

- **Schermafbeeldingen:** alleen als een stap mislukt (standaard), of na elke
  stap.
- **Video:** neem elke run op: de browser van een webkaart als `video.webm`,
  het scherm van het apparaat van een Android- of iOS-kaart als `device.mp4`.

Een kaart kan zelf over video beslissen: **Video-opname** in de instellingen
ervan is **Zoals in Instellingen**, **Altijd opnemen** of **Nooit opnemen**
(`session: {video: true}` of `false` in het bestand). Gebruik dit om één kaart
op te nemen zonder ze allemaal op te nemen, of om een kaart buiten de opnames
te houden.

Beide worden getoond op de pagina van de run en bewaard onder
`.sentinel/runs/<run id>/`.

**De video van een apparaat** wordt gemaakt met wat de systemen meeleveren: de
schermrecorder van het Android-apparaat, bereikt via `adb`, en die van Xcode
voor een simulator. Hiervoor wordt niets geïnstalleerd.

- De recorder van Android sluit een bestand af na drie minuten, dus een
  langere run komt in delen, `device.mp4`, `device-2.mp4` enzovoort, elk
  getoond op de pagina van de run. Een deel blijft op het apparaat terwijl de
  run doorgaat, en wordt er daarna van verwijderd.
- Een kaart die een browser en een apparaat gebruikt, krijgt beide video's.
- De recorder van Xcode schrijft alleen een beeld wanneer het scherm
  verandert. Daarom wordt het laatste beeld van de video van een simulator
  vastgehouden tot de run voorbij is: een run op een scherm dat nooit
  verandert, houdt een video over die even lang is als de run, van dat ene
  beeld.
- Het scherm van een echte iPhone wordt nog niet opgenomen. Als een video niet
  gemaakt kan worden, gaat de run door, en de laatste regels ervan zeggen
  waarom.
- Een video toont wat het scherm toonde: een geheim dat is getypt in een veld
  dat het niet verbergt, is erin te lezen.

Hier geprobeerd op een Android 16-emulator en een iOS 26.5-simulator met de
voorbeeldkaarten: beide video's zijn bewaard en spelen af op de pagina van de
run. Niet geprobeerd: een echte telefoon, en een run van meer dan drie
minuten, die alleen getest is met een vervangende recorder.

<a id="logs-of-a-run"></a>

## Logs van een run

Een run kan bewaren wat er aan internet is gevraagd en wat er is genoteerd
terwijl de kaart draaide. Elk is een bestand onder `.sentinel/runs/<run id>/`,
gelinkt vanaf de pagina van de run, met de waarden van de geheimen van de
kaart als puntjes geschreven.

| Wat | Voor | Bestand | Instelling |
|---|---|---|---|
| Netwerklog van de browser | Webkaarten | `browser.har` | `network_log` |
| Console van de browser | Webkaarten | `console.log` | `console_log` |
| Netwerklog van het apparaat | Android-kaarten | `network.har` | `network_log` |
| Log van de app | Android- en iOS-kaarten | `device.log` | `device_log` |

```toml
[tool.sentinel.capture]
network_log = true     # off unless set
console_log = true     # off unless set
device_log = false     # on unless set
```

- **Het netwerklog van een browser** bevat elk verzoek van de sessie met wat
  er is verstuurd en beantwoord: een HAR-bestand, dat browsers en API-tools
  openen. De browser schrijft het zelf, dus er wordt niets geïnstalleerd en er
  zit geen proxy tussen. Inhoud die geen tekst is, zoals een afbeelding, wordt
  vermeld maar niet bewaard, en inhoud wordt bewaard tot 64.000 tekens.
- **De console** bevat wat de pagina's erin hebben geschreven, met de ernst
  van elke regel en de plek in het script waar die vandaan komt, en de fouten
  van scripts die niemand heeft opgevangen. Een run waarvan de pagina's niets
  hebben geschreven, bewaart geen bestand.
- Een kaart die in meerdere talen wordt gecontroleerd, opent voor elke taal
  een browser: ze bewaart per taal een bestand van elke soort, zoals
  `browser-de-DE.har`.
- Het netwerklog van een Android-apparaat en het log van een app staan
  beschreven in [Apparaten](devices.md).
- Een iOS-run bewaart geen netwerklog. Een simulator gebruikt het netwerk van
  de Mac zelf, dus het lezen ervan zou betekenen dat de proxy van de Mac wordt
  ingesteld, en Sentinel laat de instellingen van de Mac met rust. De pagina
  [Netwerklog](devices.md#network-log) legt uit hoe je een simulator met de
  hand leest.

**Kiezen voor één run.** **Bewaren** naast de knoppen om een kaart te draaien
zegt wat de volgende run bewaart: video, netwerklog, console, log van de app.
Het begint op **Zoals de Instellingen en de kaart zeggen**; zet dat uit om te
kiezen. De keuze is van jou, blijft voor de volgende runs en gaat voor wat de
Instellingen en de kaart zeggen. Vanaf de opdrachtregel:

```bash
uv run sentinel run my-card --keep video,network,console
uv run sentinel run --keep none          # keep nothing, whatever the settings say
```

Hier geprobeerd in Chrome en Chromium met de demosite: de verzoeken met hun
inhoud en een regel van de console zijn bewaard, een geheim is als puntjes
geschreven, en de keuze naast **Draaien** kwam bij de run aan.
