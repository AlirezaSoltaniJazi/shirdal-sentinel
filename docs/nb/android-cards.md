# Android-kort

Del av [Sentinel-dokumentasjonen på norsk](README.md).

Et Android-kort tester en app på en telefon, et nettbrett eller en emulator.
Det skrives som et nettkort: de samme trinntypene, de samme sjekkene, trinn i
enkle ord som Claude kompilerer én gang, og som spilles av uten KI.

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

I nettappen velger du **Android** på siden Kort og trykker **Nytt kort**.

## Hva det trenger

- **En enhet**: en emulator fra Device Manager i Android Studio, eller en
  telefon med USB-feilsøking slått på. `adb devices` må vise den.
- **[Appium](https://appium.io)** med Android-driveren:
  `npm install -g appium`, deretter `appium driver install uiautomator2`.
  Appium trenger Java og Android SDK (`ANDROID_HOME`).

Sentinel snakker selv med Appium og legger ikke til noen Python-pakke for det.
Når Appium ikke kjører, starter en kjøring det og stopper det igjen etterpå.
[Gjøre klar en Mac for Android og iOS](setup-mac.md)
går gjennom installasjonen av alt, trinn for trinn.
`uv run sentinel health android` sier hvilke av disse som er på plass: se
[Helsesjekk for plattformene](setup-mac.md#platform-health-check).

**Innstillinger › Telefoner, nettbrett og emulatorer**, eller
`pyproject.toml`:

```toml
[tool.sentinel.mobile]
appium_url = "http://127.0.0.1:4723"
start_appium = true     # start Appium for a run when nothing answers there
device = ""             # a serial number from 'adb devices'; empty: the one connected
```

## Appen til et kort

| `app` | Hva det er |
|---|---|
| `id` | Pakkenavnet til appen, som `com.example.shop`. Kjøringen åpner denne appen før første trinn |
| `file` | En `.apk`-fil som installeres først, som en sti fra prosjektmappen. Tom: appen er allerede på enheten |
| `clear: true` | Appens data tømmes før kjøringen, så den starter som etter installasjonen |
| `device` | Enheten det kjøres på, etter serienummeret. Tom: som innstillingene sier |

## Trinn i en app

| Trinn | I en app |
|---|---|
| Naviger | `open the app` starter kortets app på nytt. Med en lenke (`open shop://records/8`) åpner appen den lenken; med et pakkenavn (`open com.android.settings`) kommer den appen fram |
| Handling | `click` trykker, `fill` skriver i et felt (og med `submit` trykker Enter), `clear`, `check` og `uncheck` for en bryter eller en boks, `select`, `double_click`, `wait`, `wait_until`, og de nedenfor |
| Sjekk | `visible`, `hidden`, `enabled`, `disabled`, `checked`, `unchecked`, `focused`, `text`, `each_text`, `count`, `value` og `attribute`. `url` sammenligner `package/activity`, skjermen appen er på |

Handlinger bare en app har, også tilbudt som ferdige handlinger:

| Valg | Hva den gjør |
|---|---|
| `verb: press`, `value: back` | Trykker en tast på enheten: `back`, `home`, `enter`, `search`, `tab`, `delete`, `menu`, `recents` og pilene |
| `verb: swipe`, `value: up` | Drar en finger `up`, `down`, `left` eller `right`. Opp viser det som er lenger ned. Med en lokator, inne i den listen |
| `verb: long_press` | Holder en finger på et element |

**Rulling.** En app holder bare den delen av en lang liste som vises. Et
trinn der elementet ikke er på skjermen, ruller ned og så opp igjen og leter
etter det, før det feiler. Et trinn merket `optional` og en hoppesjekk gjør
ikke det.

## Lokatorer i en app

De samme strategiene som på en side, lest fra det Android sier om en view:

| Strategi | Treffer | Eksempel |
|---|---|---|
| `test_id` | View-ens id, med eller uten pakken | `{strategy: test_id, value: search_button}` |
| `label` | Innholdsbeskrivelsen, som en skjermleser leser opp | `{strategy: label, value: Open basket}` |
| `role` | Hva den er (`button`, `textbox`, `text`, `heading`, `switch`, `checkbox`, `radio`, `img`, `combobox`, `slider`, `list`), med `name` som teksten | `{strategy: role, value: button, name: Search}` |
| `text` | Teksten | `{strategy: text, value: Blue Train}` |
| `placeholder` | Hintet i et tomt felt | `{strategy: placeholder, value: Search records}` |
| `xpath` | En sti gjennom views, eller vilkår på attributtene deres | `{strategy: xpath, value: "//*[contains(@text, 'Box')]"}` |

CSS, alt og title hører til nettsider og finner ingenting i en app. Når Claude
kompilerer et trinn, prøves id-en til en view først: den blir stående når
ordlyden endres. De andre lokatorene beholdes som reserver, som på en side.

## Ett kort på tvers av plattformer

En forespørsel kjører mot API-et i ethvert kort, så et Android-kort kan
forberede dataene sine gjennom API-et og sjekke appen, med verdiene API-trinnet
beholdt. Et trinn i et nettkort kan nevne `platform: android`, og kjøringen
åpner da både nettleseren og appen.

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

## Demoappen og eksempelkortet

Sentinel kommer med en liten Android-app, Record Shop, slik demonettstedet
gjør for nettkort. **Example: Record shop app (Android)** installerer den på
den tilkoblede enheten og kjører mot den: kortet nevner den som
`file: sentinel:record-shop.apk`. Kildekoden og byggeskriptet ligger i
`demo_app/android/`.

## Der det ikke finnes noen enhet

Et Android- eller iOS-kort som ikke finner Appium eller en enhet, består ikke:
det avslutter med en feil som sier hva som mangler. Plattformen til et kort er
en pytest-markør, så en maskin uten enhet, som de fleste CI-maskiner, utelater
disse kortene:

```bash
uv run pytest cards -m "not android and not ios"
```

## Hva Android-kort ikke gjør ennå

- Tilgjengelighetsskanninger, lokaliseringssjekker og uttrekkstrinn virker
  bare i en nettleser, og `sentinel check` sier fra om det.
- Et fritt kort virker bare i en nettleser.
- Det som er inne i en web view i en app, ses bare så langt Android beskriver
  det.
- En emulator startes av en kjøring bare når kjøringen nevner den: se
  [Enheter](../devices.md).
