# iOS-kort

En del av [dokumentationen för Sentinel på svenska](README.md).

Ett iOS-kort testar en app på en iPhone-simulator. Det skrivs som ett
Android-kort, och som ett webbkort: samma stegtyper och kontroller, steg med
enkla ord som Claude kompilerar en gång, och uppspelningar utan AI.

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

## Vad det behöver

- **En Mac med Xcode**, och **en simulator som körs**: starta en från Xcode
  (Open Developer Tool › Simulator), eller med `xcrun simctl boot "iPhone 17"`.
- **[Appium](https://appium.io)** med dess iOS-drivrutin:
  `npm install -g appium`, sedan `appium driver install xcuitest`.

`uv run sentinel health ios` säger vilka av dessa som är på plats: se
[Hälsokontroll för plattformarna](setup-mac.md#platform-health-check).
Installera dem steg för steg:
[Förbereda en Mac för Android och iOS](setup-mac.md).

En körning använder simulatorn som körs, eller startar den som den nämner (se
[Enheter](devices.md)), utan dess fönster. Den första körningen på en
simulator tar några minuter: Appium bygger hjälpappen som styr den. Senare
körningar startar på sekunder.

```toml
[tool.sentinel.mobile]
ios_device = ""    # the id of a simulator, from 'xcrun simctl list devices'; empty: the one running
```

## Vad som skiljer sig från Android

| | På iOS |
|---|---|
| `app.id` | Appens bundle-id |
| `app.file` | En `.app`-mapp byggd för simulatorn, eller en `.zip` eller `.ipa` av den |
| `app.clear` | Med `app.file` tas appen bort och installeras på nytt, på en simulator och på en iPhone. Utan den raderas det appen har sparat: bara på en simulator. Det appen har lagt i nyckelringen finns kvar i båda fallen |
| `app.device` | Id för en simulator |
| Tangenter (`verb: press`) | `enter`, `home` och `back`. En iPhone har ingen Bakåt-tangent: `back` trycker på skärmens bakåtknapp, och misslyckas på en skärm som saknar en |
| `verb: select` | Vrider också ett väljarhjul till raden som visar värdet, skrivet så som hjulet visar det. Steget pekar på hjulet, till exempel `(//XCUIElementTypePickerWheel)[2]` för det andra hjulet i ett datum, eller på fältet som öppnar det. `verb: fill` på ett hjul vrider det också |
| `verb: type`, `verb: fill` | Texten går till fältet som får tangentbordet när elementet vidrörs. När iOS inte anger något sådant fält, som för en kod som skrivs i rutor, går den till elementet som steget hittade |
| `verb: scroll_to`, `value: bottom` | Sveper sidan med snabba drag tills den inte rör sig längre, i högst två minuter |
| Kontroll `url` | Jämför `bundle id/title of the screen` |

Lokatorer läser vad iOS säger om en vy:

| Strategi | Matchar |
|---|---|
| `test_id` | Vyns tillgänglighetsidentifierare |
| `label` | Dess tillgänglighetsetikett, som VoiceOver läser upp |
| `role` | Vad den är (`button`, `link`, `textbox`, `text`, `heading`, `switch`, `img`, `slider`, `combobox`, `list`, `dialog`), med `name` som dess text |
| `text` | Dess etikett; för ett fält, det som står i det |
| `placeholder` | Platshållaren i ett tomt fält |
| `xpath` | En sökväg genom vyerna, som `//XCUIElementTypeButton[@name='buy']` |

Svep, långa tryck, rullning till ett element längre ner och att använda API:t i
samma kort fungerar som på Android.

## Demoappen och dess exempelkort

Demoappen Record Shop finns också för iOS. **Example: Record shop app (iOS)**
installerar den på simulatorn som körs (`file: sentinel:record-shop-ios.zip`)
och kör samma steg som Android-exemplet. Dess källkod och byggskript finns i
`demo_app/ios/`.

## Vad iOS-kort inte gör ännu

- En riktig iPhone kan väljas och en körning signerar för ditt Apple-team (se
  [Riktiga enheter](devices.md#real-devices)), men ingen riktig iPhone fanns
  till hands för att prova det: iOS-kort byggdes och testades på simulatorer.
- En simulator startas av en körning bara när körningen nämner den: se
  [Enheter](devices.md).
- Som på Android: inga tillgänglighetsskanningar, lokaliseringskontroller,
  Extrahera-steg eller fria kort.
