# iOS-kort

Del av [dokumentasjonen for Sentinel på norsk](README.md).

Et iOS-kort tester en app på en iPhone-simulator. Det skrives som et
Android-kort, og som et webkort: de samme trinntypene og sjekkene, trinn med
enkle ord som Claude kompilerer én gang, og avspillinger uten KI.

```yaml
name: Search for a record
platform: ios
app:
  id: com.example.shop          # the app's bundle id
steps:
- type: action
  text: search for blue
- type: assert
  text: the status says 3 records
- type: action
  text: open Blue Train
- type: action
  text: go back
```

## Hva det trenger

- **En Mac med Xcode**, og **en simulator som kjører**: start en fra Xcode
  (Open Developer Tool › Simulator), eller med `xcrun simctl boot "iPhone 17"`.
- **[Appium](https://appium.io)** med iOS-driveren:
  `npm install -g appium`, deretter `appium driver install xcuitest`.

`uv run sentinel health ios` sier hvilke av disse som er på plass: se
[Helsesjekk for plattformene](setup-mac.md#platform-health-check). Installere
dem trinn for trinn: [Gjør en Mac klar for Android og iOS](setup-mac.md).

En kjøring bruker simulatoren som kjører, eller starter den den nevner (se
[Enheter](devices.md)), uten vinduet. Den første kjøringen på en simulator
tar noen minutter: Appium bygger hjelpeappen som styrer den. Senere kjøringer
starter på sekunder.

```toml
[tool.sentinel.mobile]
ios_device = ""    # the id of a simulator, from 'xcrun simctl list devices'; empty: the one running
```

## Det som er annerledes enn Android

| | På iOS |
|---|---|
| `app.id` | Appens bundle-id |
| `app.file` | En `.app`-mappe bygget for simulatoren, eller en `.zip` eller `.ipa` av den |
| `app.clear` | Med `app.file` fjernes appen og installeres på nytt, på en simulator og på en iPhone. Uten slettes det appen har lagret: bare på en simulator. Det appen har lagt i nøkkelringen, blir værende i begge tilfeller |
| `app.device` | Id-en til en simulator |
| Taster (`verb: press`) | `enter`, `home` og `back`. En iPhone har ingen Tilbake-tast: `back` trykker på tilbakeknappen på skjermen, og feiler på en skjerm som ikke har en |
| `verb: select` | Dreier også et velgerhjul til raden som viser verdien, skrevet slik hjulet viser den. Trinnet peker på hjulet, for eksempel `(//XCUIElementTypePickerWheel)[2]` for det andre hjulet i en dato, eller på feltet som åpner det. `verb: fill` på et hjul dreier det også |
| `verb: type`, `verb: fill` | Teksten går til feltet som får tastaturet når elementet berøres. Når iOS ikke oppgir noe slikt felt, som for en kode som skrives i bokser, går den til elementet trinnet fant |
| `verb: scroll_to`, `value: bottom` | Sveiper siden med raske drag til den ikke beveger seg lenger, i høyst to minutter |
| Sjekk `url` | Sammenligner `bundle id/title of the screen` |

Lokatorer leser det iOS sier om en visning:

| Strategi | Treffer |
|---|---|
| `test_id` | Visningens tilgjengelighetsidentifikator |
| `label` | Tilgjengelighetsetiketten, som VoiceOver leser opp |
| `role` | Hva den er (`button`, `link`, `textbox`, `text`, `heading`, `switch`, `img`, `slider`, `combobox`, `list`, `dialog`), med `name` som teksten |
| `text` | Etiketten; for et felt, det som står i det |
| `placeholder` | Plassholderen i et tomt felt |
| `xpath` | En sti gjennom visningene, som `//XCUIElementTypeButton[@name='buy']` |

Sveip, lange trykk, rulling til et element lenger ned og bruk av API-et i samme
kort virker som på Android.

## Demo-appen og eksempelkortet

Demo-appen Record Shop finnes også for iOS. **Example: Record shop app (iOS)**
installerer den på simulatoren som kjører (`file: sentinel:record-shop-ios.zip`)
og kjører de samme trinnene som Android-eksempelet. Kildekoden og byggeskriptet
ligger i `demo_app/ios/`.

## Det iOS-kort ikke gjør ennå

- En ekte iPhone kan velges, og en kjøring signerer for Apple-teamet ditt (se
  [Ekte enheter](devices.md#real-devices)), men ingen ekte iPhone var for
  hånden til å prøve det: iOS-kort ble bygget og testet på simulatorer.
- En simulator startes av en kjøring bare når kjøringen nevner den: se
  [Enheter](devices.md).
- Som på Android: ingen tilgjengelighetsskanninger, lokaliseringssjekker, Hent
  ut-trinn eller frie kort.
