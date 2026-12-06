# Android-kaarten

Onderdeel van de [documentatie van Sentinel in het Nederlands](README.md).

Een Android-kaart test een app op een telefoon, een tablet of een emulator. Ze
wordt geschreven als een webkaart: dezelfde soorten stappen, dezelfde
controles, stappen in gewone woorden die Claude één keer compileert en die
zonder AI worden afgespeeld.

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

Kies in de webapp **Android** op de pagina Kaarten en druk op
**Nieuwe kaart**.

## Wat ze nodig heeft

- **Een apparaat**: een emulator uit de Device Manager van Android Studio, of
  een telefoon met USB-foutopsporing aan. `adb devices` moet hem tonen.
- **[Appium](https://appium.io)** met zijn Android-driver:
  `npm install -g appium`, daarna `appium driver install uiautomator2`. Appium
  heeft Java en de Android SDK (`ANDROID_HOME`) nodig.

Sentinel praat zelf met Appium en voegt daar geen Python-pakket voor toe. Als
Appium niet draait, start een run het en stopt het daarna weer.
[Een Mac klaarmaken voor Android en iOS](setup-mac.md)
loopt de installatie van alles stap voor stap door.
`uv run sentinel health android` zegt welke hiervan klaarstaan: zie
[Gezondheidscheck van de platforms](setup-mac.md#platform-health-check).

**Instellingen › Telefoons, tablets en emulators**, of `pyproject.toml`:

```toml
[tool.sentinel.mobile]
appium_url = "http://127.0.0.1:4723"
start_appium = true     # start Appium for a run when nothing answers there
device = ""             # a serial number from 'adb devices'; empty: the one connected
```

## De app van een kaart

| `app` | Wat het is |
|---|---|
| `id` | De pakketnaam van de app, zoals `com.example.shop`. De run opent deze app vóór de eerste stap |
| `file` | Een `.apk`-bestand dat eerst wordt geïnstalleerd, als pad vanaf de projectmap. Leeg: de app staat al op het apparaat |
| `clear: true` | De gegevens van de app worden vóór de run gewist, zodat ze start zoals na de installatie |
| `device` | Het apparaat om op te draaien, via zijn serienummer. Leeg: zoals de instellingen zeggen |

## Stappen in een app

| Stap | In een app |
|---|---|
| Navigeren | `open the app` start de app van de kaart opnieuw. Met een link (`open shop://records/8`) opent de app die link; met een pakketnaam (`open com.android.settings`) komt die app naar voren |
| Actie | `click` tikt, `fill` typt in een veld (en drukt met `submit` op Enter), `clear`, `check` en `uncheck` voor een schakelaar of een vakje, `select`, `double_click`, `wait`, `wait_until`, en de onderstaande |
| Controle | `visible`, `hidden`, `enabled`, `disabled`, `checked`, `unchecked`, `focused`, `text`, `each_text`, `count`, `value` en `attribute`. `url` vergelijkt `package/activity`, het scherm waarop de app is |

Acties die alleen een app heeft, ook aangeboden als kant-en-klare acties:

| Opties | Wat het doet |
|---|---|
| `verb: press`, `value: back` | Drukt op een toets van het apparaat: `back`, `home`, `enter`, `search`, `tab`, `delete`, `menu`, `recents` en de pijlen |
| `verb: swipe`, `value: up` | Sleept een vinger `up`, `down`, `left` of `right`. Omhoog toont wat verder naar beneden staat. Met een locator binnen die lijst |
| `verb: long_press` | Houdt een vinger op een element |

**Scrollen.** Een app houdt van een lange lijst alleen het deel dat te zien
is. Een stap waarvan het element niet op het scherm staat, scrolt naar beneden
en daarna weer naar boven om het te zoeken, voordat hij mislukt. Een stap
gemarkeerd als `optional` en een overslacontrole doen dat niet.

## Locators in een app

Dezelfde strategieën als op een pagina, gelezen uit wat Android over een view
zegt:

| Strategie | Vindt | Voorbeeld |
|---|---|---|
| `test_id` | Het id van de view, met of zonder zijn pakket | `{strategy: test_id, value: search_button}` |
| `label` | Zijn inhoudsbeschrijving, die een schermlezer uitspreekt | `{strategy: label, value: Open basket}` |
| `role` | Wat hij is (`button`, `textbox`, `text`, `heading`, `switch`, `checkbox`, `radio`, `img`, `combobox`, `slider`, `list`), met `name` als zijn tekst | `{strategy: role, value: button, name: Search}` |
| `text` | Zijn tekst | `{strategy: text, value: Blue Train}` |
| `placeholder` | De hint van een leeg veld | `{strategy: placeholder, value: Search records}` |
| `xpath` | Een pad door de views, of voorwaarden op hun attributen | `{strategy: xpath, value: "//*[contains(@text, 'Box')]"}` |

CSS, alt en title horen bij webpagina's en vinden niets in een app. Als Claude
een stap compileert, wordt eerst het id van een view geprobeerd: dat blijft
als de formulering verandert. De andere locators worden bewaard als
terugvalopties, net als op een pagina.

## Eén kaart over platforms heen

Een verzoek loopt in elke kaart via de API, dus een Android-kaart kan haar
gegevens via de API voorbereiden en de app controleren, met de waarden die de
API-stap heeft bewaard. Een stap van een webkaart kan `platform: android`
noemen, en de run opent dan de browser en de app.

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

## De demo-app en haar voorbeeldkaart

Sentinel wordt geleverd met een kleine Android-app, de Record Shop, zoals de
demosite voor webkaarten. **Example: Record shop app (Android)** installeert
haar op het verbonden apparaat en draait erop: de kaart noemt haar als
`file: sentinel:record-shop.apk`. Haar broncode en buildscript staan in
`demo_app/android/`.

## Waar er geen apparaat is

Een Android- of iOS-kaart die geen Appium of geen apparaat vindt, slaagt niet:
ze eindigt met een fout die zegt wat er ontbreekt. Het platform van een kaart
is een pytest-marker, dus een machine zonder apparaat, zoals de meeste
CI-machines, laat die kaarten weg:

```bash
uv run pytest cards -m "not android and not ios"
```

## Wat Android-kaarten nog niet doen

- Toegankelijkheidsscans, lokalisatiecontroles en extractiestappen werken
  alleen in een browser, en `sentinel check` meldt dat.
- Een vrije kaart werkt alleen in een browser.
- Wat in een webview van een app zit, is alleen te zien voor zover Android het
  beschrijft.
- Een emulator wordt alleen door een run gestart als de run hem noemt: zie
  [Apparaten](../devices.md).
