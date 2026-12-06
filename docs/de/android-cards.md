# Android-Karten

Teil der [Sentinel-Dokumentation auf Deutsch](README.md).

Eine Android-Karte testet eine App auf einem Smartphone, einem Tablet oder
einem Emulator. Sie wird geschrieben wie eine Web-Karte: dieselben
Schrittarten, dieselben Prüfungen, Schritte in einfachen Worten, die Claude
einmal kompiliert und die ohne KI wiedergegeben werden.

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

In der Web-App wählen Sie auf der Seite Karten **Android** und drücken
**Neue Karte**.

## Was sie braucht

- **Ein Gerät**: ein Emulator aus dem Device Manager von Android Studio, oder
  ein Smartphone mit eingeschaltetem USB-Debugging. `adb devices` muss es
  auflisten.
- **[Appium](https://appium.io)** mit seinem Android-Treiber:
  `npm install -g appium`, dann `appium driver install uiautomator2`. Appium
  braucht Java und das Android SDK (`ANDROID_HOME`).

Sentinel spricht selbst mit Appium und fügt dafür kein Python-Paket hinzu. Wenn
Appium nicht läuft, startet ein Lauf es und beendet es danach wieder.
[Einen Mac für Android und iOS einrichten](setup-mac.md)
geht die Installation von allem Schritt für Schritt durch.
`uv run sentinel health android` sagt, was davon vorhanden ist: siehe
[Systemcheck der Plattformen](setup-mac.md#platform-health-check).

**Einstellungen › Smartphones, Tablets und Emulatoren**, oder
`pyproject.toml`:

```toml
[tool.sentinel.mobile]
appium_url = "http://127.0.0.1:4723"
start_appium = true     # start Appium for a run when nothing answers there
device = ""             # a serial number from 'adb devices'; empty: the one connected
```

## Die App einer Karte

| `app` | Was es ist |
|---|---|
| `id` | Der Paketname der App, etwa `com.example.shop`. Der Lauf öffnet diese App vor dem ersten Schritt |
| `file` | Eine `.apk`-Datei, die zuerst installiert wird, als Pfad vom Projektordner aus. Leer: die App ist schon auf dem Gerät |
| `clear: true` | Die Daten der App werden vor dem Lauf gelöscht, sodass sie startet wie nach der Installation |
| `device` | Das Gerät, auf dem gelaufen wird, nach seiner Seriennummer. Leer: wie die Einstellungen sagen |

## Schritte in einer App

| Schritt | In einer App |
|---|---|
| Navigieren | `open the app` startet die App der Karte neu. Mit einem Link (`open shop://records/8`) öffnet die App diesen Link; mit einem Paketnamen (`open com.android.settings`) kommt diese App nach vorn |
| Aktion | `click` tippt, `fill` tippt in ein Feld (und drückt mit `submit` Enter), `clear`, `check` und `uncheck` für einen Schalter oder ein Kästchen, `select`, `double_click`, `wait`, `wait_until` und die folgenden |
| Prüfung | `visible`, `hidden`, `enabled`, `disabled`, `checked`, `unchecked`, `focused`, `text`, `each_text`, `count`, `value` und `attribute`. `url` vergleicht `package/activity`, den Bildschirm, auf dem die App ist |

Aktionen, die nur eine App hat, auch als fertige Aktionen angeboten:

| Optionen | Was sie tun |
|---|---|
| `verb: press`, `value: back` | Drückt eine Taste des Geräts: `back`, `home`, `enter`, `search`, `tab`, `delete`, `menu`, `recents` und die Pfeile |
| `verb: swipe`, `value: up` | Zieht einen Finger `up`, `down`, `left` oder `right`. Nach oben zeigt, was weiter unten steht. Mit einem Locator innerhalb dieser Liste |
| `verb: long_press` | Hält einen Finger auf einem Element |

**Scrollen.** Eine App hält von einer langen Liste nur den Teil, der zu sehen
ist. Ein Schritt, dessen Element nicht auf dem Bildschirm ist, scrollt nach
unten und dann wieder nach oben, um es zu suchen, bevor er scheitert. Ein als
`optional` markierter Schritt und eine Überspring-Prüfung tun das nicht.

## Locators in einer App

Dieselben Strategien wie auf einer Seite, gelesen aus dem, was Android über
eine View sagt:

| Strategie | Trifft | Beispiel |
|---|---|---|
| `test_id` | Die ID der View, mit oder ohne ihr Paket | `{strategy: test_id, value: search_button}` |
| `label` | Ihre Inhaltsbeschreibung, die ein Screenreader vorliest | `{strategy: label, value: Open basket}` |
| `role` | Was sie ist (`button`, `textbox`, `text`, `heading`, `switch`, `checkbox`, `radio`, `img`, `combobox`, `slider`, `list`), mit `name` als ihrem Text | `{strategy: role, value: button, name: Search}` |
| `text` | Ihr Text | `{strategy: text, value: Blue Train}` |
| `placeholder` | Der Hinweis eines leeren Felds | `{strategy: placeholder, value: Search records}` |
| `xpath` | Ein Pfad durch die Views, oder Bedingungen an ihre Attribute | `{strategy: xpath, value: "//*[contains(@text, 'Box')]"}` |

CSS, alt und title gehören zu Webseiten und finden in einer App nichts. Wenn
Claude einen Schritt kompiliert, wird zuerst die ID einer View versucht: sie
bleibt, wenn sich der Wortlaut ändert. Die anderen Locators werden als
Ausweichmöglichkeiten behalten, wie auf einer Seite.

## Eine Karte über Plattformen hinweg

Eine Anfrage läuft in jeder Karte über die API, sodass eine Android-Karte ihre
Daten über die API vorbereiten und die App prüfen kann, mit den Werten, die der
API-Schritt behalten hat. Ein Schritt einer Web-Karte kann `platform: android`
nennen, und der Lauf öffnet dann den Browser und die App.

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

## Die Demo-App und ihre Beispielkarte

Sentinel bringt eine kleine Android-App mit, den Record Shop, so wie die
Demo-Seite für Web-Karten. **Example: Record shop app (Android)** installiert
sie auf dem verbundenen Gerät und läuft darauf: die Karte nennt sie als
`file: sentinel:record-shop.apk`. Ihr Quellcode und ihr Build-Skript liegen in
`demo_app/android/`.

## Wo es kein Gerät gibt

Eine Android- oder iOS-Karte, die kein Appium oder kein Gerät findet, besteht
nicht: sie endet mit einem Fehler, der sagt, was fehlt. Die Plattform einer
Karte ist ein pytest-Marker, sodass ein Rechner ohne Gerät, wie die meisten
CI-Rechner, diese Karten auslässt:

```bash
uv run pytest cards -m "not android and not ios"
```

## Was Android-Karten noch nicht können

- Barrierefreiheits-Scans, Lokalisierungsprüfungen und Extrahier-Schritte
  funktionieren nur in einem Browser, und `sentinel check` sagt das.
- Eine freie Karte funktioniert nur in einem Browser.
- Was in einer Web-View einer App steckt, ist nur so weit zu sehen, wie Android
  es beschreibt.
- Ein Emulator wird von einem Lauf nur gestartet, wenn der Lauf ihn nennt:
  siehe [Geräte](../devices.md).
