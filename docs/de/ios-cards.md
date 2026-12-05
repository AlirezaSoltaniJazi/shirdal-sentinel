# iOS-Karten

Teil der [Dokumentation von Sentinel auf Deutsch](README.md).

Eine iOS-Karte testet eine App auf einem iPhone-Simulator. Sie wird wie eine
Android-Karte geschrieben, und wie eine Webkarte: dieselben Schritttypen und
Prüfungen, Schritte in einfachen Worten, die Claude einmal kompiliert, und
Wiedergaben ohne KI.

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

## Was sie braucht

- **Einen Mac mit Xcode** und **einen laufenden Simulator**: Starten Sie einen
  aus Xcode (Open Developer Tool › Simulator) oder mit
  `xcrun simctl boot "iPhone 17"`.
- **[Appium](https://appium.io)** mit seinem iOS-Treiber:
  `npm install -g appium`, dann `appium driver install xcuitest`.

`uv run sentinel health ios` sagt, welche davon vorhanden sind: siehe
[Zustandsprüfung der Plattformen](../setup-mac.md#platform-health-check). Sie
Schritt für Schritt installieren:
[Einen Mac für Android und iOS einrichten](../setup-mac.md).

Ein Lauf verwendet den laufenden Simulator oder startet den, den er nennt
(siehe [Geräte](../devices.md)), ohne sein Fenster. Der erste Lauf auf einem
Simulator dauert ein paar Minuten: Appium baut die Hilfs-App, die ihn steuert.
Spätere Läufe starten in Sekunden.

```toml
[tool.sentinel.mobile]
ios_device = ""    # the id of a simulator, from 'xcrun simctl list devices'; empty: the one running
```

## Was anders ist als bei Android

| | Unter iOS |
|---|---|
| `app.id` | Die Bundle-ID der App |
| `app.file` | Ein für den Simulator gebauter `.app`-Ordner, oder ein `.zip` oder `.ipa` davon |
| `app.clear` | Funktioniert auf einem Simulator |
| `app.device` | Die ID eines Simulators |
| Tasten (`verb: press`) | `enter`, `home` und `back`. Ein iPhone hat keine Zurück-Taste: `back` tippt auf die Zurück-Schaltfläche des Bildschirms und schlägt auf einem Bildschirm fehl, der keine hat |
| Prüfung `url` | Vergleicht `bundle id/title of the screen` |

Locators lesen, was iOS über eine Ansicht sagt:

| Strategie | Trifft |
|---|---|
| `test_id` | Den Accessibility Identifier der Ansicht |
| `label` | Ihr Accessibility Label, das VoiceOver vorliest |
| `role` | Was sie ist (`button`, `link`, `textbox`, `text`, `heading`, `switch`, `img`, `slider`, `combobox`, `list`, `dialog`), mit `name` als ihrem Text |
| `text` | Ihr Label; bei einem Feld, was darin steht |
| `placeholder` | Den Platzhalter eines leeren Felds |
| `xpath` | Einen Pfad durch die Ansichten, etwa `//XCUIElementTypeButton[@name='buy']` |

Wischen, langes Drücken, Scrollen zu einem Element weiter unten und die API in
derselben Karte zu verwenden funktionieren wie bei Android.

## Die Demo-App und ihre Beispielkarte

Die Demo-App Record Shop gibt es auch für iOS. **Example: Record shop app
(iOS)** installiert sie auf dem laufenden Simulator
(`file: sentinel:record-shop-ios.zip`) und führt dieselben Schritte aus wie das
Android-Beispiel. Ihr Quellcode und ihr Build-Skript liegen in `demo_app/ios/`.

## Was iOS-Karten noch nicht können

- Ein echtes iPhone kann gewählt werden, und ein Lauf signiert für Ihr
  Apple-Team (siehe [Echte Geräte](../devices.md#real-devices)), aber es war kein
  echtes iPhone zur Hand, um es auszuprobieren: iOS-Karten wurden auf
  Simulatoren gebaut und getestet.
- Ein Simulator wird von einem Lauf nur gestartet, wenn der Lauf ihn nennt:
  siehe [Geräte](../devices.md).
- Ein Auswahlrad wird von `select` nicht gedreht.
- Wie bei Android: keine Barrierefreiheitsprüfungen, Lokalisierungsprüfungen,
  Extrahieren-Schritte, freien Karten.
