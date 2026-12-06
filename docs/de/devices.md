# Geräte

Teil der [Sentinel-Dokumentation auf Deutsch](README.md).

Die Seite **Geräte** listet auf, worauf Android- und iOS-Karten laufen können:
jeden Android-Emulator und iOS-Simulator dieses Rechners und die angeschlossenen
Android-Smartphones. Jedes zeigt seine Systemversion und ob es läuft, die
laufenden zuerst.

Android und iOS haben je einen eigenen Tab, und die Seite öffnet den, der
zuletzt offen war.

- **Starten** schaltet ein Gerät ein, mit seinem Fenster; der Pfeil daneben
  startet es ohne. **Stopp** schaltet es aus. Die Seite verfolgt ein Gerät,
  während es startet.
- **Für Läufe verwenden** lässt die Läufe dieser Plattform das Gerät verwenden.
  Es wird als `device` (Android) oder `ios_device` (iOS) unter
  `[tool.sentinel.mobile]` gespeichert: ein Emulator mit seinem Namen, ein
  Simulator mit seiner ID. Eine Karte kann unter **Karteneinstellungen** auf
  dieselbe Weise ihr eigenes Gerät nennen.
- **Ein Lauf startet das Gerät, das er nennt**, wenn es aus ist, wartet, bis es
  eine App aufnehmen kann, und lässt es laufen. Ist kein Gerät genannt, nimmt ein
  Lauf das, das gerade läuft.

Dasselbe auf der Kommandozeile:

```bash
uv run sentinel devices                           # list them
uv run sentinel devices start Pixel_9             # by name, or by the id in the list
uv run sentinel devices start "iPhone 17" --no-window
uv run sentinel devices stop Pixel_9
```

## Mehrere Geräte gleichzeitig

Ein Lauf kann mehrere Geräte oder mehrere Browser gleichzeitig nutzen. Die Seite **Testverteilung**, unter **Ausführen** im Menü, nimmt die Geräte und Browser, die Karten (keine gewählt: alle) und eine Art, sie auszuführen:

| Art | Was sie tut |
|---|---|
| **Nacheinander** | Jede Karte auf jedem Gerät, ein Gerät nach dem anderen |
| **Parallel** | Jede Karte auf jedem Gerät, alle Geräte gleichzeitig |
| **Verteilt** | Die Karten werden auf die Geräte verteilt, sodass jede Karte einmal läuft |

**Verteilt** gibt die längste Karte dem Gerät, das zuerst frei ist, dann die nächstlängste, bis keine Karte übrig ist. Wie lange eine Karte dauert, sagt **Karten gewichten nach**: ihre **Letzte Laufzeiten** (der Median ihrer letzten fünf Läufe; eine Karte, die nie lief, wird nach ihren Schritten gewichtet), ihre **Schritte**, oder **Gleich viel**. Fünf Karten von 10, 10, 10, 9 und 9 Minuten brauchen auf zwei Geräten 28 Minuten statt 48 auf einem. **Plan anzeigen** sagt, welches Gerät welche Karte ausführen würde und wie lange der Lauf dauern sollte, und führt nichts aus.

Eine Karte läuft nur auf den Geräten oder Browsern ihrer Plattform. Die Karten einer Plattform, von der nichts gewählt ist, bleiben außen vor, und der Plan nennt sie. API-Karten brauchen kein Gerät: Wählen Sie **API** oder geben Sie `--on api` an, um sie einmal auszuführen. Jedes Gerät behält seine eigenen Appium-Ports und führt die Karten selbst aus, auch wenn eine Karte ein anderes Gerät nennt.

Die eigene Seite einer Karte führt diese eine Karte genauso aus. Der Pfeil neben **Ausführen** bietet **Auf mehreren Geräten oder Browsern…**: Wählen Sie die Geräte oder Browser der Plattform der Karte, dann **Nacheinander** oder **Parallel**. Ausgeführt wird die Karte, wie sie gespeichert ist; kompilieren Sie sie also zuerst.

Dasselbe über die Kommandozeile, mit `--on` einmal für jedes Gerät oder jeden Browser:

```bash
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread
uv run sentinel run --on chromium --on firefox --on webkit
uv run sentinel run --on chromium --on api
uv run sentinel run --on "iPhone 17" --on "iPhone 16" --mode sequential
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread --balance steps --plan
```

`--mode parallel` ist der Standard.

<a id="real-devices"></a>

## Echte Geräte

Echte Smartphones stehen ebenfalls auf der Seite Geräte, vor den Emulatoren und
Simulatoren, mit der Art, wie jedes erreicht wird (per Kabel oder über das
Netzwerk), und, wenn es nicht bereit ist, was ihm noch fehlt.

**Ein Android-Smartphone per Kabel.** Schalten Sie auf dem Smartphone die
Entwickleroptionen und USB-Debugging ein und stecken Sie es an. Das Smartphone
fragt, ob es diesem Rechner erlauben soll: Bis Sie Ja sagen, zeigt die Seite es
als *Braucht ein Ja auf dem Gerät*.

**Ein Android-Smartphone über das Netzwerk.** Öffnen Sie auf der Seite **Ein
Android-Smartphone über das Netzwerk verbinden**. Beide müssen im selben
Netzwerk sein.

1. Auf dem Smartphone: Einstellungen › Entwickleroptionen › Wireless-Debugging, eingeschaltet.
2. Ein Smartphone, das nie mit diesem Rechner verbunden war, wird zuerst
   gekoppelt: Tippen Sie auf dem Smartphone auf *Gerät mit Kopplungscode
   koppeln* und geben Sie der Seite die Adresse und die sechs Ziffern, die es
   zeigt.
3. Verbinden Sie sich mit der Adresse, die das Smartphone oben bei
   Wireless-Debugging zeigt.

Smartphones, die sich im Netzwerk anbieten, werden mit einem Knopf
**Verbinden** aufgeführt. Ein angeschlossenes Smartphone kann auch ohne
Kopplung über WLAN weitermachen: Drücken Sie **Über WLAN verwenden** in seiner
Zeile und ziehen Sie dann das Kabel ab. **Trennen** lässt ein Smartphone im
Netzwerk gehen.

```bash
uv run sentinel devices pair 192.168.1.23:37199 --code 123456
uv run sentinel devices connect 192.168.1.23:41851
uv run sentinel devices disconnect 192.168.1.23:41851
```

**Ein echtes iPhone oder iPad** wird aufgeführt, sobald es angeschlossen ist und
diesem Rechner vertraut; **Koppeln** antwortet einem Smartphone, das gefragt
hat. Um eine Karte darauf auszuführen, braucht es den eingeschalteten
Entwicklermodus (Einstellungen › Datenschutz & Sicherheit auf dem Smartphone)
und Ihr Apple-Entwicklerteam, um die Hilfs-App zu signieren, die es steuert:

```toml
[tool.sentinel.mobile]
ios_team = "ABCDE12345"    # the ten-character id of your team at Apple
```

Ist kein Gerät genannt, nimmt ein iOS-Lauf den laufenden Simulator, und läuft
keiner, ein iPhone, das bereit ist.

Ein echtes Gerät wird nicht von der Seite aus gestartet oder gestoppt. Ein Lauf,
der eines nennt, das nicht bereit ist, endet mit dem, was ihm noch fehlt.

## Geräteprotokolle

Ein Gerät schreibt auf, was es und seine Apps tun: logcat auf Android, das
Systemprotokoll auf iOS. Drücken Sie den Protokollknopf in der Zeile eines
laufenden Geräts auf der Seite Geräte, um es live zu lesen.

- **App** zeigt nur, was eine App geschrieben hat: ihr Paket auf Android, ihren
  Namen auf iOS. Die Liste bietet die auf dem Gerät installierten Apps an.
- **Mindestens so ernst** blendet aus, was unter einer Stufe liegt: verbose,
  debug, info, warning, error, fatal.
- **Wörter** behält die Zeilen, die jedes eingetippte Wort enthalten.
- **Pause** hält die Seite still, während das Protokoll weiter gelesen wird;
  **Leeren** leert die Seite; **Speichern** gibt Ihnen die angezeigten Zeilen
  als Datei.

Dasselbe in einem Terminal, bis Strg-C:

```bash
uv run sentinel logs                                  # the one device that is running
uv run sentinel logs "Pixel 9" --app com.example.shop --level warning
uv run sentinel logs --grep "sign in" --save signin.log --seconds 30
```

**Ein Lauf behält das Protokoll seiner App.** Während eine Android- oder
iOS-Karte läuft, wird das, was das Gerät über die App der Karte geschrieben hat,
beim Lauf aufbewahrt, und die Seite des Laufs verlinkt es als
**Geräteprotokoll der App**. Es enthält die eigenen Zeilen der App und die
Fehler, die die App nennen, etwa einen Absturz. In einer iOS-App schreiben
Apples eigene Teile Tausende Zeilen pro Minute: Davon werden nur Warnungen und
Fehler behalten. Die Werte der Geheimnisse der Karte werden als Punkte
geschrieben. Ausschalten lässt es sich unter **Einstellungen › Nachweise**,
oder:

```toml
[tool.sentinel.capture]
device_log = false
```

Das Protokoll eines Simulators wird mit Xcode gelesen und das eines
Android-Geräts mit `adb`. Das Protokoll eines echten iPhones wird mit
`idevicesyslog` gelesen (`brew install libimobiledevice`), was mangels echtem
iPhone nicht ausprobiert werden konnte.

<a id="network-log"></a>

## Netzwerkprotokoll

Was ein Gerät vom Internet verlangt und was zurückkommt: jede Anfrage mit ihrer
Adresse, ihren Headern und ihrem Body, und die Antwort darauf. Drücken Sie
**Netzwerkprotokoll** auf der Seite Geräte.

Ein Proxy auf diesem Rechner steht zwischen dem Gerät und dem Internet und
liest, was vorbeikommt. Der Proxy ist [mitmproxy](https://mitmproxy.org), das
Sentinel als eigenes Programm ausführt. Installieren Sie es einmal, auf eine der
beiden Arten:

```bash
uv add "shirdal-sentinel[network]"      # beside Sentinel
brew install mitmproxy                  # or for the whole computer
```

Zwei Dinge werden an einem Gerät geändert, und die Seite nimmt beide wieder
zurück:

1. **Seine Proxy-Einstellung**, damit seine Anfragen über den Proxy gehen.
2. **Ein Zertifikat, dem es vertraut**, damit sichere Anfragen (HTTPS) ebenfalls
   gelesen werden können. Ohne es erscheinen die Anfragen trotzdem, als
   „ungelesen“, mit dem Server, an den sie gingen. Das Zertifikat ist
   Sentinels eigenes, einmal pro Person unter `~/.sentinel/proxy` erzeugt; sein
   privater Schlüssel verlässt diesen Rechner nie.

| Gerät | Proxy-Einstellung | Zertifikat |
| --- | --- | --- |
| Android-Emulator ohne Play Store | **Sein Netzwerk lesen** | **Dem Zertifikat vertrauen**: für jede App, bis er neu startet |
| Android-Emulator mit Play Store | **Sein Netzwerk lesen** | Von Hand auf seinem Bildschirm installiert; die Seite öffnet die richtige Stelle |
| Android-Smartphone, per Kabel oder über WLAN | **Sein Netzwerk lesen** | Von Hand auf seinem Bildschirm installiert |
| iOS-Simulator | Von Hand: Er nutzt die Proxy-Einstellung des Macs | **Dem Zertifikat vertrauen** |
| iPhone | Von Hand, in seinen WLAN-Einstellungen | Von Hand, über `http://mitm.it` |

Wo ein Schritt von Hand erledigt wird, listet die Seite auf, worauf zu tippen
ist. Vier Dinge sind gut zu wissen:

- **Ein von Hand installiertes Zertifikat auf Android** wird nur von Apps
  gelesen, die dafür gebaut sind, solchen Zertifikaten zu vertrauen.
  Debug-Builds sind das meist, und Chrome ist es. Ein Emulator ohne Play Store
  hat diese Grenze nicht, da das Zertifikat zu den eigenen des Systems kommt.
- **Chrome liest nur ein von Hand installiertes Zertifikat**, auf jedem Gerät:
  Es bringt seine eigene Liste von Zertifizierungsstellen mit und schaut nicht
  auf die des Systems. Um Chrome auf einem Emulator ohne Play Store zu lesen,
  wählen Sie im Menü neben dem Knopf des Zertifikats zusätzlich **Von Hand
  installieren**. Beides kann gleichzeitig da sein.
- **Eine App, die ihr Zertifikat pinnt**, lehnt das des Proxys ab, egal, was das
  Gerät vertraut. Ihre Anfragen bleiben „ungelesen“.
- **Ein iOS-Simulator hat kein eigenes Netzwerk.** Er nutzt das des Macs; ihn zu
  lesen heißt also, den Proxy des Macs einzustellen, und dann geht auch alles,
  was der Mac anfragt, über den Proxy. Sentinel ändert die Einstellungen des
  Macs nicht.

Wird der Proxy oder Sentinel gestoppt, wird jedes Gerät freigegeben, das auf ihn
zeigte. Ein Gerät, das noch einen nicht mehr vorhandenen Proxy nennt, hat kein
Internet: Die Seite zeigt es mit **Den Proxy entfernen**.

Auf der Seite:

- **Server**, **Methode**, **Antwort** und **Wörter** grenzen die Liste ein.
  Wörter werden in der Adresse und in dem gesucht, was gesendet und geantwortet
  wurde.
- Drücken Sie auf eine Zeile für den ganzen Austausch: Header und Bodys, JSON
  aufgegliedert.
- **Pause**, **Leeren** und **Speichern**, das Ihnen eine HAR-Datei gibt:
  Browser und API-Werkzeuge öffnen sie.
- **Andere Geräte in diesem Netzwerk** lässt jedes Gerät im Netzwerk den Proxy
  nutzen, was ein iPhone braucht. Ausgeschaltet können es nur dieser Rechner und
  die Geräte, die er ausführt.

Dasselbe in einem Terminal, bis Strg-C. Am Ende wird das Gerät freigegeben:

```bash
uv run sentinel network "Pixel 9"                       # read this device
uv run sentinel network "Pixel 9" --trust               # and make it trust the certificate first
uv run sentinel network "Pixel 9" --host api.example.com --failed --save failed.har
uv run sentinel network                                 # the proxy alone, for a device set by hand
uv run sentinel network "Pixel 9" --untrust             # take the trust away again
uv run sentinel network "Pixel 9" --trust --by-hand     # on the device's own screen: what Chrome needs
```

**Ein Lauf kann das Netzwerkprotokoll seines Geräts behalten.** Schalten Sie es
unter **Einstellungen › Nachweise** ein, wählen Sie es für einen Lauf mit
**Behalten** neben den Ausführen-Knöpfen (siehe
[Protokolle eines Laufs](evidence.md#logs-of-a-run)), oder:

```toml
[tool.sentinel.capture]
network_log = true
```

Während eine Android-Karte läuft, wird das Gerät auf einen Proxy des Laufs
gerichtet und danach wieder davon weg, und die Seite des Laufs verlinkt das
**Netzwerkprotokoll** als HAR-Datei. Die Werte der Geheimnisse der Karte werden
als Punkte geschrieben. Ein Gerät, das schon einen Proxy nutzt, bleibt, wie es
ist, und wenn das Protokoll nicht behalten werden kann, geht der Lauf weiter und
seine Schlusszeilen sagen, warum. Sichere Anfragen werden gelesen, wenn das
Gerät dem Zertifikat vertraut, was die Seite Netzwerkprotokoll einrichtet.
Bodys werden bis 64.000 Zeichen aufbewahrt; Bilder und anderer Inhalt, der kein
Text ist, werden vermerkt, nicht aufbewahrt.

Der Proxy lauscht auf Port 8899. Ein anderer Port:

```toml
[tool.sentinel.proxy]
port = 8900
```

Hier ausprobiert auf Emulatoren mit Android 12 und Android 15 ohne Play Store
(Proxy, Zertifikat unter denen des Systems, HTTPS einer App gelesen, beides
wieder entfernt; auf Android 15 auch das von Hand installierte Zertifikat und
Chrome damit gelesen) und auf einem Simulator mit iOS 26.5 (Zertifikat
hinzugefügt und entfernt, mit einer sicheren Anfrage über den Proxy geprüft).
Nicht ausprobiert: ein echtes Smartphone; ein echtes iPhone.

## App-Daten

Was eine App auf ihrem Gerät aufbewahrt: ihre Datenbanken, ihre Einstellungen
und ihre anderen Dateien. Drücken Sie den Datenknopf in der Zeile eines
laufenden Geräts auf der Seite Geräte, wählen Sie die App, und ihre Dateien
werden aufgeführt: zuerst Datenbanken, dann Einstellungen, dann der Rest.

- **Eine Datenbank** (SQLite, das auch Room und Core Data verwenden) zeigt ihre
  Tabellen, jede mit ihrer Zeilenzahl. Drücken Sie auf eine Tabelle, um ihren
  Inhalt zu sehen, oder schreiben Sie eine eigene Abfrage in SQL und drücken Sie
  **Ausführen** (Strg+Enter). **Zeilen speichern** gibt Ihnen die Antwort als
  CSV.
- **Einstellungen** erscheinen als Namen und Werte: SharedPreferences auf
  Android, die Defaults der App auf iOS.
- **Jede andere Datei** erscheint als Text, wenn sie Text ist.
  **Herunterladen** gibt Ihnen eine Kopie jeder Datei.
- **Erneut ansehen** kopiert die offene Datei erneut und führt dieselbe Abfrage
  aus; **Weiter beobachten** tut das alle fünf Sekunden, sodass Sie sehen, was
  die App schreibt, während Sie sie benutzen.

Gelesen wird nur eine Kopie. Eine Datei wird auf diesen Rechner kopiert, mit
dem, was eine Datenbank geschrieben, aber noch nicht in die Datei selbst
übernommen hat, und die Kopie wird verworfen, wenn die Seite schließt. Nichts
auf dem Gerät wird von hier aus geändert: Eine Abfrage, die die Datenbank ändern
würde, wird abgelehnt. Die ersten 500 Zeilen einer Antwort werden geholt, und
eine Abfrage, die länger als acht Sekunden dauert, wird beendet.

Welche Apps gelesen werden können, hängt vom Gerät ab:

| Gerät | Welche Apps |
| --- | --- |
| Android-Emulator ohne Play Store | Jede App: Das Gerät gibt Root |
| Jedes andere Android-Gerät | Für das Debugging gebaute Apps (Debug-Builds), gelesen als die App |
| iOS-Simulator | Jede App: Ihr Ordner liegt auf diesem Rechner |
| iPhone | Noch keine |

Dasselbe in einem Terminal:

```bash
uv run sentinel appdata "Pixel 9"                                   # the apps on it
uv run sentinel appdata "Pixel 9" --app com.example.shop            # the app's files
uv run sentinel appdata --app com.example.shop --file shop.db       # a database's tables
uv run sentinel appdata --app com.example.shop --file shop.db \
    --query "SELECT title, added_at FROM basket ORDER BY added_at"  # add --csv for CSV
uv run sentinel appdata --app com.example.shop --file shop.db --save shop.db
```

Die Record-Shop-Demo-Apps bewahren etwas zum Ansehen auf: ihre Platten und den
Warenkorb in einer Datenbank (`shop.db` auf Android, `shop.sqlite` auf iOS) und
die letzte Suche in ihren Einstellungen. Die Android-App ist ein Debug-Build.

Hier ausprobiert auf Emulatoren mit Android 12 und Android 15 (die Demo-App als
die App selbst gelesen, die Daten von Chrome als Root) und auf einem Simulator
mit iOS 26.5. Nicht ausprobiert: ein echtes Smartphone. Was nicht gelesen wird:
eine verschlüsselte Datenbank, etwa eine mit SQLCipher, und der Speicher einer
Web-View auf Android, der kein SQLite ist.

## Inspector

Der Inspector-Knopf in der Zeile eines laufenden Geräts zeigt seinen Bildschirm
als Bild: Drücken Sie auf ein Element, um seine Locators zu bekommen, es einer
Karte als Schritt hinzuzufügen oder einen Ablauf aufzunehmen. Er hat eine eigene
Seite: [Inspector](inspector.md).

## Was die Seite braucht

Die Seite liest die Werkzeuge, die die Systeme selbst mitbringen: `adb` und
`emulator` aus dem Android SDK (gefunden über `ANDROID_HOME` oder an seinem
üblichen Ort) und `xcrun simctl` aus Xcode. Fehlt eines davon, sagt diese Hälfte
der Seite, was zu installieren ist, und der
[Systemcheck der Plattformen](setup-mac.md#platform-health-check) auf der Seite
System geht alles durch, was eine Plattform braucht. Emulatoren werden in
Android Studio (Device Manager) angelegt und Simulatoren in Xcode installiert
(Settings › Components).

Ein gerade gestarteter Emulator kann Androids eigenes Fenster „System UI isn't
responding“ über der App zeigen. Ein Lauf drückt darauf **Wait**. Ein Fenster,
das sagt, die getestete App reagiere nicht, bleibt unberührt: Das ist ein
Befund.
