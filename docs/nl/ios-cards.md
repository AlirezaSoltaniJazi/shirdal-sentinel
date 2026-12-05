# iOS-kaarten

Onderdeel van de [documentatie van Sentinel in het Nederlands](README.md).

Een iOS-kaart test een app op een iPhone-simulator. Hij wordt geschreven als
een Android-kaart, en als een webkaart: dezelfde staptypen en controles,
stappen in gewone woorden die Claude één keer compileert, en afspelen zonder
AI.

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

## Wat hij nodig heeft

- **Een Mac met Xcode**, en **een draaiende simulator**: start er een vanuit
  Xcode (Open Developer Tool › Simulator), of met
  `xcrun simctl boot "iPhone 17"`.
- **[Appium](https://appium.io)** met zijn iOS-driver:
  `npm install -g appium`, daarna `appium driver install xcuitest`.

`uv run sentinel health ios` zegt welke hiervan aanwezig zijn: zie
[Gezondheidscheck van de platforms](../setup-mac.md#platform-health-check). Ze
stap voor stap installeren:
[Een Mac klaarmaken voor Android en iOS](../setup-mac.md).

Een run gebruikt de draaiende simulator, of start de simulator die hij noemt
(zie [Apparaten](../devices.md)), zonder venster. De eerste run op een
simulator duurt een paar minuten: Appium bouwt de hulp-app die hem aanstuurt.
Latere runs starten in seconden.

```toml
[tool.sentinel.mobile]
ios_device = ""    # the id of a simulator, from 'xcrun simctl list devices'; empty: the one running
```

## Wat anders is dan bij Android

| | Op iOS |
|---|---|
| `app.id` | De bundle-id van de app |
| `app.file` | Een voor de simulator gebouwde map `.app`, of een `.zip` of `.ipa` daarvan |
| `app.clear` | Werkt op een simulator |
| `app.device` | De id van een simulator |
| Toetsen (`verb: press`) | `enter`, `home` en `back`. Een iPhone heeft geen Terug-toets: `back` tikt op de terugknop van het scherm, en mislukt op een scherm dat er geen heeft |
| Controle `url` | Vergelijkt `bundle id/title of the screen` |

Locators lezen wat iOS over een view zegt:

| Strategie | Komt overeen met |
|---|---|
| `test_id` | De toegankelijkheids-ID van de view |
| `label` | Het toegankelijkheidslabel, dat VoiceOver uitspreekt |
| `role` | Wat het is (`button`, `link`, `textbox`, `text`, `heading`, `switch`, `img`, `slider`, `combobox`, `list`, `dialog`), met `name` als de tekst |
| `text` | Het label; bij een veld, wat erin staat |
| `placeholder` | De placeholder van een leeg veld |
| `xpath` | Een pad door de views, zoals `//XCUIElementTypeButton[@name='buy']` |

Vegen, lang drukken, scrollen naar een element verderop en de API in dezelfde
kaart gebruiken werken zoals op Android.

## De demo-app en zijn voorbeeldkaart

De demo-app Record Shop is er ook voor iOS. **Example: Record shop app (iOS)**
installeert hem op de draaiende simulator (`file: sentinel:record-shop-ios.zip`)
en voert dezelfde stappen uit als het Android-voorbeeld. De broncode en het
buildscript staan in `demo_app/ios/`.

## Wat iOS-kaarten nog niet doen

- Een echte iPhone kan gekozen worden en een run ondertekent voor je
  Apple-team (zie [Echte apparaten](../devices.md#real-devices)), maar er was
  geen echte iPhone bij de hand om het te proberen: iOS-kaarten zijn op
  simulators gebouwd en getest.
- Een simulator wordt alleen door een run gestart als de run hem noemt: zie
  [Apparaten](../devices.md).
- Een keuzewiel wordt niet gedraaid door `select`.
- Net als op Android: geen toegankelijkheidsscans, lokalisatiecontroles,
  extractiestappen of vrije kaarten.
