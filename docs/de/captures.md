# Bildschirmaufnahmen

Teil der [Dokumentation von Sentinel auf Deutsch](README.md).

Die Seite **Bildschirmaufnahmen**, unter **Ergebnisse** im Menü, nimmt
Screenshots und Bildschirmaufnahmen auf und bewahrt sie in einer Bibliothek
auf. Wählen Sie, was aufgenommen wird, und drücken Sie
**Screenshot aufnehmen** oder **Aufnahme starten**; **Aufnahme beenden**
beendet eine Aufnahme. Jede Aufnahme wird in dem Ordner und dem Format
gespeichert, die in den Einstellungen gewählt sind, unter einem Namen, der
sagt, was sie zeigt.

<a id="what-it-captures"></a>

## Was aufgenommen wird

| Auswahl | Was aufgenommen wird | Wie |
|---|---|---|
| **Bildschirm** | Der ganze Bildschirm, ein Fenster oder ein Tab | Der Browser, in dem die Web-App offen ist, fragt, was davon |
| **Webseite** | Eine Webseite, in einem eigenen Browserfenster | Der Browser, in dem eine Karte läuft, in einer sauberen Sitzung oder einem gespeicherten Profil |
| **Android** | Ein laufender Emulator oder ein Telefon | Die eigenen Werkzeuge des Geräts, über `adb` |
| **iOS-Simulator** | Ein laufender Simulator | `simctl` von Xcode |

**Bildschirm.** Browser lassen eine Seite den Bildschirm nur aufnehmen, wenn
sie unter einer sicheren Adresse offen ist; öffnen Sie Sentinel also unter
`http://127.0.0.1` oder `http://localhost`. Chrome, Edge, Firefox und Safari
können das alle. **Auch den Ton aufnehmen** nimmt den Ton des Tabs oder des
Computers dazu, wenn der Browser ihn anbietet. Eine Aufnahme endet mit
**Aufnahme beenden** oder wenn Sie die Freigabe in der eigenen Leiste des
Browsers beenden.

**Webseite.** Geben Sie die Adresse ein und drücken Sie **Seite öffnen**. Die
Seite öffnet sich in einem sichtbaren Fenster, in dem Sie sie wie gewohnt
benutzen: anmelden, scrollen, ein Menü öffnen. Screenshot und Aufnahme zeigen
dieses Fenster. **Browser schließen** schließt es.

**Android und iOS-Simulator.** Starten Sie das Gerät zuerst auf der Seite
Geräte; die Liste zeigt die laufenden Geräte, und **Erneut ansehen** liest sie
neu. Android nimmt in Teilen von drei Minuten auf, die zu einem Video
zusammengefügt werden. Ein echtes iPhone wird im [Inspector](inspector.md)
aufgenommen, der es über Appium erreicht.

<a id="a-shortcut-for-a-screenshot"></a>

## Ein Tastenkürzel für einen Screenshot

Ein Tastenkürzel nimmt von jeder Seite von Sentinel aus einen Screenshot des
Bildschirms auf. Legen Sie es auf der Seite Einstellungen unter
**Bildschirmaufnahmen** fest: Klicken Sie in das Feld unter **Tastenkürzel für
einen Screenshot** und drücken Sie dann die Tasten; das Feld zeigt die Tasten,
während Sie sie halten. Ein Tastenkürzel ist `Ctrl`, `Alt` oder `Command`
zusammen mit einer weiteren Taste, oder eine Funktionstaste. Es gilt für den
Browser, in dem Sie gerade sind, und **Tastenkürzel entfernen** nimmt es wieder
weg.

Drücken Sie die Tasten, und der Browser fragt, welcher Bildschirm, welches
Fenster oder welcher Tab aufgenommen wird. Das aufgenommene Bild wird dann über
der Seite gezeigt: Ziehen Sie über den Bereich, der bleiben soll, oder drücken
Sie `Enter`, um das ganze Bild zu behalten. Mit `Esc` wird kein Screenshot
aufgenommen. Das Bild wird wie jedes andere in der Bibliothek gespeichert. Die
Tasten werden gehört, solange eine Seite von Sentinel vorn ist: Ein Browser
gibt einer Seite keine Tasten, die anderswo gedrückt werden.

<a id="file-names"></a>

## Dateinamen

Eine Aufnahme heißt `image` oder `video`, gefolgt von der Zeit, zu der sie
aufgenommen wurde, auf die Sekunde genau, und dann von dem, was sie zeigt:

- ein Gerät: sein Modell und sein System, etwa `Pixel-9-Android-16`;
- eine Webseite: der Browser und seine Version, nach dem Telefon oder Tablet,
  das der Browser nachahmt, wenn die Einstellungen eines wählen;
- der Bildschirm: das System des Computers und seine Version, etwa
  `macOS-27.2`.

```text
image-2026-12-06_15-30-45-Pixel-9-Android-16.png
video-2026-12-06_15-31-02-iPhone-17-iOS-26.5.mp4
image-2026-12-06_15-32-10-Chromium-143.0.7499.40.png
video-2026-12-06_15-33-00-macOS-27.2.mp4
```

Ein Name, der schon vergeben ist, bekommt `-2`, `-3` und so weiter.

<a id="formats-and-folder"></a>

## Formate und Ordner

Eingestellt auf der Seite Einstellungen unter **Bildschirmaufnahmen** (oder
unter `[tool.sentinel.screen_captures]`):

| Einstellung | Auswahl | Zu Beginn |
|---|---|---|
| **Ordner** | Im Projekt oder ein vollständiger Pfad | `.sentinel/captures` |
| **Bilder** | PNG, JPEG oder WebP | PNG |
| **Qualität von JPEG und WebP** | Von 1 bis 100 | 90 |
| **Videos** | MP4 (H.264), WebM (VP9) oder GIF | MP4 |

```toml
[tool.sentinel.screen_captures]
folder = ".sentinel/captures"
image_format = "png"     # png, jpeg or webp
image_quality = 90       # JPEG and WebP, from 1 to 100
video_format = "mp4"     # mp4, webm or gif
```

PNG hält Text scharf. MP4 läuft überall. GIF hat keinen Ton und passt in einen
Fehlerbericht. Sentinel wandelt mit FFmpeg um, das im Paket `imageio-ffmpeg`
mitkommt: Dafür wird nichts installiert. Das Video eines Geräts ist schon MP4
und bleibt daher, wie es ist, wenn MP4 gewählt ist.

<a id="the-library"></a>

## Die Bibliothek

Unter dem Bereich zeigt **Bibliothek** jede Aufnahme im Ordner, die neueste
zuerst. **Bilder** und **Videos** zeigen nur eine Art, und das Suchfeld findet
eine Aufnahme über ihren Namen. Drücken Sie auf eine Aufnahme, um sie groß zu
sehen oder ein Video abzuspielen; dort lässt sie sich herunterladen oder
löschen. Vor dem Löschen wird nachgefragt. Eine Datei, die Sie selbst in den
Ordner legen, erscheint ebenfalls.

<a id="drawing-on-a-picture"></a>

## Auf einem Bild zeichnen

Drücken Sie in der Bibliothek bei einem Bild auf **Bearbeiten**, um darauf zu
zeichnen. Die Werkzeuge stehen oben:

| Werkzeug | Was es zeichnet |
|---|---|
| **Pfeil**, **Rahmen**, **Kreis** | Wird auf dem Bild aufgezogen |
| **Stift** | Eine Linie, wo die Maus entlangfährt |
| **Textmarker** | Ein durchscheinendes Farbband über dem, was zählt |
| **Notiz** | Text, getippt, wo Sie klicken, auf einem Band, das ihn lesbar hält |
| **Private Angabe verdecken** | Ein schwarzer Kasten über einem Passwort, einem Namen oder einer Adresse |
| **Nummerierter Schritt**, **Häkchen**, **Kreuz**, **Ausrufezeichen**, **Fragezeichen** | Ein Symbol, wo Sie klicken; die Schritte zählen von selbst hoch |

**Auswählen und verschieben** greift eine Form, um sie zu verschieben, ihre
Größe zu ändern oder sie zu drehen, und eine Farbe oder Linienstärke, die Sie
dann wählen, ändert sie. Die Entf-Taste entfernt die ausgewählten Formen,
`Ctrl+Z` macht rückgängig und `Ctrl+Shift+Z` stellt wieder her (`Cmd` auf
einem Mac).

**Speichern** bewahrt das Bild als neue Aufnahme neben dem Original auf, mit
`-edited` im Namen, in dem Format, das die Einstellungen nennen. Die Formen
werden ebenfalls aufbewahrt, in `.edits` im Ordner: Öffnen Sie das bearbeitete
Bild wieder, sind sie noch da und lassen sich verschieben, und Speichern
ersetzt es. Das Original wird nie verändert. Der Editor baut auf
[Fabric.js](https://fabricjs.com/) auf, das mit Sentinel mitkommt.

<a id="cutting-a-video"></a>

## Ein Video schneiden

Drücken Sie in der Bibliothek bei einem Video auf **Schneiden**, um seine
Enden zu kürzen oder Teile herauszunehmen. Halten Sie das Video an, wo ein
Teil beginnt oder endet; die Schaltfläche neben jeder Zeit übernimmt diesen
Moment, oder Sie tippen die Zeit in Sekunden ein.

| Bereich | Was er tut |
|---|---|
| **Behalten** | **Anfang (Sekunden)** und **Ende (Sekunden)** kürzen Anfang und Ende |
| **Einen Teil herausschneiden** | **Von (Sekunden)** und **Bis (Sekunden)** wählen einen Teil, und **Herausschneiden** nimmt ihn heraus; die Schaltfläche daneben fügt ihn wieder ein |
| **Ton behalten** | Ausgeschaltet wird das Video ohne Ton gespeichert |

Der Balken unter dem Video zeigt die behaltenen Teile, und beim Abspielen
werden die herausgeschnittenen Teile übersprungen, sodass es läuft, wie es
gespeichert wird.

**Speichern** bewahrt das geschnittene Video als neue Aufnahme neben dem
Original auf, mit `-edited` im Namen, in dem Format, das die Einstellungen
nennen; FFmpeg schneidet es auf die Zehntelsekunde genau. Die Schnitte werden
ebenfalls aufbewahrt, in `.edits`: Öffnen Sie das geschnittene Video wieder,
zeigt es das Original mit denselben Schnitten, und Speichern schneidet es neu.
