# Nachweise: Screenshots, Video und Logs

Teil der [Dokumentation von Sentinel auf Deutsch](README.md).

Eingestellt auf der Seite Einstellungen (oder unter `[tool.sentinel.capture]`):

- **Screenshots:** nur wenn ein Schritt fehlschlägt (Standard), oder nach jedem
  Schritt.
- **Video:** jeden Lauf aufnehmen: den Browser einer Webkarte als `video.webm`,
  den Bildschirm des Geräts einer Android- oder iOS-Karte als `device.mp4`.

Eine Karte kann über Video selbst entscheiden: **Videoaufnahme** in ihren
Karteneinstellungen ist **Wie in den Einstellungen**, **Immer aufnehmen** oder
**Nie aufnehmen** (`session: {video: true}` oder `false` in der Datei). So
nehmen Sie eine Karte auf, ohne alle aufzunehmen, oder halten eine Karte aus
den Aufnahmen heraus.

Beides wird auf der Seite des Laufs gezeigt und unter `.sentinel/runs/<run id>/`
gespeichert.

**Das Video eines Geräts** wird mit dem gemacht, was die Systeme mitbringen:
dem Bildschirmrekorder des Android-Geräts, erreicht über `adb`, und dem von
Xcode für einen Simulator. Dafür wird nichts installiert.

- Der Rekorder von Android beendet eine Datei nach drei Minuten, also kommt ein
  längerer Lauf in Teilen, `device.mp4`, `device-2.mp4` und so weiter, jeder
  auf der Seite des Laufs gezeigt. Ein Teil bleibt auf dem Gerät, solange der
  Lauf weitergeht, und wird danach heruntergeholt.
- Eine Karte, die einen Browser und ein Gerät verwendet, bekommt beide Videos.
- Der Rekorder von Xcode schreibt nur dann ein Bild, wenn sich der Bildschirm
  ändert. Deshalb wird das letzte Bild im Video eines Simulators gehalten,
  bis der Lauf zu Ende ist: Ein Lauf auf einem Bildschirm, der sich nie
  ändert, behält ein Video, das so lang ist wie der Lauf und dieses eine Bild
  zeigt.
- Der Bildschirm eines echten iPhones wird noch nicht aufgenommen. Wenn ein
  Video nicht gemacht werden kann, geht der Lauf weiter, und seine letzten
  Zeilen sagen, warum.
- Ein Video zeigt, was der Bildschirm zeigte: Ein Geheimnis, das in ein Feld
  getippt wird, das es nicht verbirgt, ist dort lesbar.

Hier ausprobiert auf einem Emulator mit Android 16 und einem Simulator mit
iOS 26.5 mit den Beispielkarten: Beide Videos wurden behalten und laufen auf der
Seite des Laufs. Nicht ausprobiert: ein echtes Telefon und ein Lauf von mehr als
drei Minuten, der nur mit einem Ersatz-Rekorder getestet ist.

<a id="logs-of-a-run"></a>

## Logs eines Laufs

Ein Lauf kann behalten, was im Internet angefragt und was aufgeschrieben wurde,
während seine Karte lief. Jedes ist eine Datei unter `.sentinel/runs/<run id>/`,
verlinkt von der Seite des Laufs, mit den Werten der Geheimnisse der Karte als
Punkte geschrieben.

| Was | Für | Datei | Einstellung |
|---|---|---|---|
| Netzwerklog des Browsers | Webkarten | `browser.har` | `network_log` |
| Konsole des Browsers | Webkarten | `console.log` | `console_log` |
| Netzwerklog des Geräts | Android-Karten | `network.har` | `network_log` |
| Log der App | Android- und iOS-Karten | `device.log` | `device_log` |

```toml
[tool.sentinel.capture]
network_log = true     # off unless set
console_log = true     # off unless set
device_log = false     # on unless set
```

- **Das Netzwerklog eines Browsers** enthält jede Anfrage der Sitzung mit dem,
  was gesendet und geantwortet wurde: eine HAR-Datei, die Browser und
  API-Werkzeuge öffnen. Der Browser schreibt sie selbst, also wird nichts
  installiert und kein Proxy ist beteiligt. Ein Inhalt, der kein Text ist, etwa
  ein Bild, wird vermerkt und nicht behalten, und ein Inhalt wird bis zu 64.000
  Zeichen behalten.
- **Die Konsole** enthält, was die Seiten in sie schrieben, mit der Schwere
  jeder Zeile und der Stelle im Skript, von der sie kam, und die Fehler von
  Skripten, die niemand abfing. Ein Lauf, dessen Seiten nichts schrieben,
  behält keine Datei.
- Eine Karte, die in mehreren Sprachen geprüft wird, öffnet für jede einen
  Browser: Sie behält eine Datei jeder Art pro Sprache, etwa
  `browser-de-DE.har`.
- Das Netzwerklog eines Android-Geräts und das Log einer App sind unter
  [Geräte](devices.md) beschrieben.
- Ein iOS-Lauf behält kein Netzwerklog. Ein Simulator verwendet das eigene
  Netzwerk des Macs, es zu lesen hieße also, den Proxy des Macs einzustellen,
  und Sentinel lässt die Einstellungen des Macs in Ruhe. Die Seite
  [Netzwerklog](devices.md#network-log) listet, wie man einen Simulator von
  Hand liest.

**Für einen Lauf wählen.** **Behalten** neben den Ausführen-Schaltflächen einer
Karte sagt, was der nächste Lauf behält: Video, Netzwerklog, Konsole, Log der
App. Es beginnt mit **Wie die Einstellungen und die Karte sagen**; schalten Sie
das aus, um zu wählen. Die Wahl ist Ihre eigene, bleibt für die folgenden Läufe
und geht dem vor, was die Einstellungen und die Karte sagen. Von der
Befehlszeile:

```bash
uv run sentinel run my-card --keep video,network,console
uv run sentinel run --keep none          # keep nothing, whatever the settings say
```

Hier ausprobiert in Chrome und Chromium mit der Demo-Website: Die Anfragen mit
ihren Inhalten und eine Zeile der Konsole wurden behalten, ein Geheimnis wurde
als Punkte geschrieben, und die Wahl neben **Ausführen** wurde an den Lauf
weitergegeben.
