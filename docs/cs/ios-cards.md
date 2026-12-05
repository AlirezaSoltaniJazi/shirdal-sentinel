# Karty iOS

Součást [dokumentace Sentinelu v češtině](README.md).

Karta iOS testuje aplikaci na simulátoru iPhonu. Píše se jako karta Android, a
jako webová karta: tytéž typy kroků a kontroly, kroky jednoduchými slovy, které
Claude jednou zkompiluje, a přehrávání bez AI.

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

## Co potřebuje

- **Mac s Xcode** a **běžící simulátor**: spusťte jeden z Xcode
  (Open Developer Tool › Simulator), nebo pomocí `xcrun simctl boot "iPhone 17"`.
- **[Appium](https://appium.io)** s ovladačem pro iOS:
  `npm install -g appium`, potom `appium driver install xcuitest`.

`uv run sentinel health ios` řekne, které z nich jsou na místě: viz
[Kontrola stavu platforem](../setup-mac.md#platform-health-check). Jejich
instalace krok za krokem: [Příprava Macu pro Android a iOS](../setup-mac.md).

Běh použije běžící simulátor, nebo spustí ten, který jmenuje (viz
[Zařízení](../devices.md)), bez jeho okna. První běh na simulátoru trvá několik
minut: Appium sestavuje pomocnou aplikaci, která ho ovládá. Další běhy startují
během sekund.

```toml
[tool.sentinel.mobile]
ios_device = ""    # the id of a simulator, from 'xcrun simctl list devices'; empty: the one running
```

## Čím se liší od Androidu

| | Na iOS |
|---|---|
| `app.id` | Bundle id aplikace |
| `app.file` | Složka `.app` sestavená pro simulátor, nebo její `.zip` či `.ipa` |
| `app.clear` | Funguje na simulátoru |
| `app.device` | Id simulátoru |
| Klávesy (`verb: press`) | `enter`, `home` a `back`. iPhone nemá klávesu Zpět: `back` klepne na tlačítko zpět na obrazovce a selže na obrazovce, která žádné nemá |
| Kontrola `url` | Porovnává `bundle id/title of the screen` |

Lokátory čtou, co iOS říká o pohledu:

| Strategie | Odpovídá |
|---|---|
| `test_id` | Identifikátoru přístupnosti pohledu |
| `label` | Jeho popisku přístupnosti, který čte VoiceOver |
| `role` | Tomu, čím je (`button`, `link`, `textbox`, `text`, `heading`, `switch`, `img`, `slider`, `combobox`, `list`, `dialog`), s `name` jako jeho textem |
| `text` | Jeho popisku; u pole tomu, co v něm je |
| `placeholder` | Zástupnému textu prázdného pole |
| `xpath` | Cestě skrz pohledy, například `//XCUIElementTypeButton[@name='buy']` |

Přejetí, dlouhé stisky, posouvání k prvku níže a používání API v téže kartě
fungují jako na Androidu.

## Ukázková aplikace a její ukázková karta

Ukázková aplikace Record Shop je i pro iOS. **Example: Record shop app (iOS)**
ji nainstaluje na běžící simulátor (`file: sentinel:record-shop-ios.zip`) a
provede tytéž kroky jako ukázka pro Android. Její zdrojový kód a sestavovací
skript jsou v `demo_app/ios/`.

## Co karty iOS zatím nedělají

- Skutečný iPhone lze vybrat a běh podepisuje pro váš tým Apple (viz
  [Skutečná zařízení](../devices.md#real-devices)), ale žádný skutečný iPhone
  nebyl po ruce, aby se to vyzkoušelo: karty iOS byly sestaveny a otestovány na
  simulátorech.
- Simulátor běh spustí jen tehdy, když ho běh jmenuje: viz
  [Zařízení](../devices.md).
- Výběrové kolečko se pomocí `select` neotočí.
- Jako na Androidu: žádné kontroly přístupnosti, kontroly lokalizace, kroky
  Vytáhnout ani volné karty.
