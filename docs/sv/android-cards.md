# Android-kort

Del av [Sentinels dokumentation på svenska](README.md).

Ett Android-kort testar en app på en telefon, en surfplatta eller en
emulator. Det skrivs som ett webbkort: samma stegtyper, samma kontroller, steg
i enkla ord som Claude kompilerar en gång och som spelas upp utan AI.

```yaml
name: Search for a record
platform: android
app:
  id: com.example.shop          # the app's package name
steps:
- type: action
  text: search for blue
- type: assert
  text: the status says 3 records
- type: action
  text: open Blue Train
- type: assert
  text: the add to basket button is enabled
```

I webbappen väljer du **Android** på sidan Kort och trycker **Nytt kort**.

## Vad det behöver

- **En enhet**: en emulator från Device Manager i Android Studio, eller en
  telefon med USB-felsökning påslagen. `adb devices` måste lista den.
- **[Appium](https://appium.io)** med sin Android-drivrutin:
  `npm install -g appium`, sedan `appium driver install uiautomator2`. Appium
  behöver Java och Android SDK (`ANDROID_HOME`).

Sentinel pratar själv med Appium och lägger inte till något Python-paket för
det. När Appium inte körs startar en körning det och stoppar det igen
efteråt.
[Göra en Mac redo för Android och iOS](setup-mac.md)
går igenom installationen av allt, steg för steg.
`uv run sentinel health android` säger vilka av dessa som är på plats: se
[Hälsokontroll för plattformarna](setup-mac.md#platform-health-check).

**Inställningar › Telefoner, surfplattor och emulatorer**, eller
`pyproject.toml`:

```toml
[tool.sentinel.mobile]
appium_url = "http://127.0.0.1:4723"
start_appium = true     # start Appium for a run when nothing answers there
device = ""             # a serial number from 'adb devices'; empty: the one connected
```

## Kortets app

| `app` | Vad det är |
|---|---|
| `id` | Appens paketnamn, som `com.example.shop`. Körningen öppnar den här appen före första steget |
| `file` | En `.apk`-fil som installeras först, som en sökväg från projektmappen. Tom: appen finns redan på enheten |
| `clear: true` | Appens data rensas före körningen, så att den startar som efter installationen |
| `device` | Enheten att köra på, efter dess serienummer. Tom: som inställningarna säger |

## Steg i en app

| Steg | I en app |
|---|---|
| Navigera | `open the app` startar kortets app på nytt. Med en länk (`open shop://records/8`) öppnar appen den länken; med ett paketnamn (`open com.android.settings`) kommer den appen fram |
| Åtgärd | `click` trycker, `fill` skriver i ett fält (och med `submit` trycker Enter), `clear`, `check` och `uncheck` för en brytare eller en ruta, `select`, `double_click`, `wait`, `wait_until`, och de nedan |
| Kontroll | `visible`, `hidden`, `enabled`, `disabled`, `checked`, `unchecked`, `focused`, `text`, `each_text`, `count`, `value` och `attribute`. `url` jämför `package/activity`, skärmen appen är på |

Åtgärder som bara en app har, också erbjudna som färdiga åtgärder:

| Val | Vad den gör |
|---|---|
| `verb: press`, `value: back` | Trycker på en tangent på enheten: `back`, `home`, `enter`, `search`, `tab`, `delete`, `menu`, `recents` och pilarna |
| `verb: swipe`, `value: up` | Drar ett finger `up`, `down`, `left` eller `right`. Upp visar det som finns längre ner. Med en lokator, inne i den listan |
| `verb: long_press` | Håller ett finger på ett element |

**Rullning.** En app håller bara den del av en lång lista som visas. Ett steg
vars element inte finns på skärmen rullar nedåt och sedan uppåt igen och
letar efter det, innan det misslyckas. Ett steg märkt `optional` och en
hoppkontroll gör inte det.

## Lokatorer i en app

Samma strategier som på en sida, lästa från det Android säger om en vy:

| Strategi | Träffar | Exempel |
|---|---|---|
| `test_id` | Vyns id, med eller utan sitt paket | `{strategy: test_id, value: search_button}` |
| `label` | Dess innehållsbeskrivning, som en skärmläsare säger | `{strategy: label, value: Open basket}` |
| `role` | Vad den är (`button`, `textbox`, `text`, `heading`, `switch`, `checkbox`, `radio`, `img`, `combobox`, `slider`, `list`), med `name` som dess text | `{strategy: role, value: button, name: Search}` |
| `text` | Dess text | `{strategy: text, value: Blue Train}` |
| `placeholder` | Tipset i ett tomt fält | `{strategy: placeholder, value: Search records}` |
| `xpath` | En väg genom vyerna, eller villkor på deras attribut | `{strategy: xpath, value: "//*[contains(@text, 'Box')]"}` |

CSS, alt och title hör till webbsidor och hittar ingenting i en app. När
Claude kompilerar ett steg provas en vys id först: det står kvar när
formuleringen ändras. De andra lokatorerna behålls som reserver, som på en
sida.

## Ett kort över plattformar

En begäran körs mot API:et i vilket kort som helst, så ett Android-kort kan
förbereda sina data genom API:et och kontrollera appen, med värdena som
API-steget sparade. Ett steg i ett webbkort kan ange `platform: android`, och
körningen öppnar då webbläsaren och appen.

```yaml
name: An order placed through the API shows in the app
platform: android
app: {id: com.example.shop}
start_url: https://shop.example      # where a request's path is added
steps:
- type: request
  text: POST /api/orders
  options:
    body: {record_id: 8}
    save: {record: body.record}
- type: action
  text: open my orders
- type: assert
  text: the order of {{record}} is listed
```

## Demoappen och dess exempelkort

Sentinel kommer med en liten Android-app, Record Shop, så som demowebbplatsen
gör för webbkort. **Example: Record shop app (Android)** installerar den på
den anslutna enheten och körs mot den: kortet anger den som
`file: sentinel:record-shop.apk`. Dess källkod och byggskript finns i
`demo_app/android/`.

## Där det inte finns någon enhet

Ett Android- eller iOS-kort som inte hittar Appium eller någon enhet klarar
sig inte: det slutar med ett fel som säger vad som saknas. Ett korts plattform
är en pytest-markör, så en maskin utan enhet, som de flesta CI-maskiner,
utelämnar de korten:

```bash
uv run pytest cards -m "not android and not ios"
```

## Vad Android-kort inte gör än

- Tillgänglighetsskanningar, lokaliseringskontroller och extraheringssteg
  fungerar bara i en webbläsare, och `sentinel check` säger det.
- Ett fritt kort fungerar bara i en webbläsare.
- Det som finns i en webbvy i en app syns bara så långt som Android beskriver
  det.
- En emulator startas av en körning bara när körningen anger den: se
  [Enheter](../devices.md).
