## Hier beginnen {#start-here}

Eine **Karte** ist ein Testfall: eine Liste von Schritten, die ein Browser der
Reihe nach ausführt. Eine Karte besteht, wenn jeder Schritt getan hat, was er
sollte.

Es gibt drei Wege, eine Karte zu erstellen. Alle drei führen zum selben
Ergebnis, einer Liste von Schritten, die Sie lesen, bearbeiten und ausführen
können.

| Weg | Was Sie tun | Gut für |
|---|---|---|
| Schritte schreiben | Fügen Sie Schritte einzeln hinzu und sagen Sie in einfachen Worten, was jeder tut | Volle Kontrolle |
| Beschreiben | Schreiben Sie den ganzen Test als kurzen Text; Claude ermittelt die Schritte | Eine schnelle erste Fassung |
| Aufnehmen | Führen Sie den Ablauf selbst in einem Browser oder auf einem Gerät aus; jeder Klick oder Tipp wird ein Schritt | Lange Abläufe, ohne KI |

Erstellen Sie eine Karte mit **Neue Karte** oder **Einen Ablauf aufnehmen** auf
der Seite Karten.

Claude wird nur verwendet, wenn ein Schritt neu ist oder bearbeitet wurde. Es
sieht sich die Seite einmal an, findet das Element, das der Schritt meint, und
speichert es in der Karte. Danach läuft die Karte ohne Claude, daher sind Läufe
schnell und kosten nichts.

### Plattformen

Die Seite Karten hat einen Bereich pro Plattform: **Web**, **API**, **Android**
und **iOS**. Web-Karten testen Seiten in einem Browser. API-Karten rufen den
Server hinter der App auf: siehe **API-Karten** unten. Android-Karten testen
eine App auf einem Smartphone oder Emulator, iOS-Karten auf einem
iPhone-Simulator: siehe **Android-Karten** und **iOS-Karten** unten. **Neue
Karte** fragt, für welche Plattform die neue Karte ist.

## Schritte {#steps}

Jeder Schritt hat einen Typ. Der Typ entscheidet, was der Schritt tun kann und
ob er Claude braucht.

| Typ | Was er tut | Beispiel | Nutzt Claude |
|---|---|---|---|
| Navigieren | Öffnet eine Adresse | `open example.com/login` | Nie |
| Aktion | Klickt, tippt, wählt, hakt an, drückt eine Taste, wartet | `click Sign in` | Einmal |
| Prüfung | Prüft etwas auf der Seite | `the title contains Welcome` | Einmal |
| Barrierefreiheit | Prüft die Seite auf Probleme der Barrierefreiheit | `page meets WCAG 2.2 AA` | Nie |
| Extrahieren | Speichert eine Tabelle, Liste oder ein Formular in eine Datei | `save every order to orders.csv` | Einmal |
| Anfrage | Ruft die API eines Servers auf | `GET /api/orders` | Nie |

Ein Schritt ist eine Anweisung. „Als Admin anmelden“ sind drei Schritte: den
Namen eingeben, das Passwort eingeben, auf die Schaltfläche klicken.

Ein Schritt mit **Muss kompiliert werden** ist neu oder wurde bearbeitet:
Drücken Sie **Compile & run**, und Claude kompiliert ihn. Ein Schritt mit
**Kompiliert** läuft so, wie er ist.

Unter **Details** können Sie einem Schritt seinen Locator selbst geben, als
Optionen. Ein solcher Schritt nutzt nie Claude. Aufgenommene Karten werden so
geschrieben.

### Gespeicherte Elemente

Ein Locator, den viele Schritte teilen, wird einmal unter einem Namen
gespeichert. **Locators › Gespeicherte Elemente** ist die Bibliothek: Ein
Element hat einen Locator für **Web**, **Android** und **iOS**, oder einen gemeinsamen
(**Gemeinsam**) für jede Plattform, die keinen eigenen hat. Fügen Sie dort
eines hinzu, oder mit **Als Element speichern** bei einem im Inspector
gewählten Element. Ein Schritt nutzt es in seinen Optionen als
`element: its_name` und nutzt nie Claude. Dieselben Schritte laufen dann auf
jeder Plattform, und wenn sich das Element in der Bibliothek ändert, folgt
jeder Schritt, der es nennt.

**Locators › Geschwindigkeit** zeigt, wie lange jeder Schritt in früheren
Läufen gebraucht hat, um sein Element zu finden: seine übliche Zeit, seine
langsamste und den Locator, der es fand, den langsamsten Schritt zuerst. Die
Zeit enthält das Warten auf eine Seite, die noch lädt.

### Inspector

Um einen Locator zu finden, ohne ihn zu schreiben, drücken Sie **Inspector**
auf der Seite Karten. Wählen Sie **Ein Browser**, geben Sie eine Adresse ein und
drücken Sie **Öffnen**: Die Seite erscheint als Bild. Drücken Sie darauf ein
Element, um zu sehen, was es ist, und welche Locators es und nichts anderes
finden. Ein Druck auf einen Teil einer Schaltfläche, eines Links oder eines
Felds wählt dieses Bedienelement, also das mit der Test-ID. **Zu einer Karte
hinzufügen** macht daraus einen Schritt (einen Klick, eingegebenen Text oder
eine Prüfung) in einer Karte Ihrer Wahl oder in einer neuen, die zuerst die
Seite öffnet.
**Auf die Seite klicken**, die Pfeile und Tippen bewegen sich vom Bild aus
durch die Website; **Browsersitzung** öffnet die Seite mit einem gespeicherten
Profil, angemeldet. **Messen** probiert jeden Locator des gewählten Elements
aus und zeigt, wie lange das Finden dauerte.
Dieselbe Seite betrachtet den Bildschirm eines Android-Geräts oder eines
iOS-Simulators.
**Screenshot aufnehmen** und **Aufnahme starten** bewahren die Seite oder den
Bildschirm in der Bibliothek Bildschirmaufnahmen auf; ein echtes iPhone wird
nur so aufgenommen.

### Aktionen im Browser selbst

Manche Aktionen betreffen kein Element: die Seite neu laden, ein hartes Neuladen
(ohne den Cache des Browsers), Cookies löschen, die Internetverbindung ändern,
an den Anfang oder das Ende der Seite scrollen. Fügen Sie einen Aktionsschritt
hinzu, öffnen Sie seine **Details** und wählen Sie eine unter **Fertige
Aktion**. Diese nutzen nie Claude.

### API-Karten

Eine API-Karte ruft den Server hinter der App auf und prüft, was er antwortet.
Es öffnet sich kein Browser, und Claude wird nie verwendet. Wählen Sie **API**
auf der Seite Karten und drücken Sie **Neue Karte**; geben Sie ihr die Adresse
der API, damit ein Schritt einen Pfad nennen kann.

- **Ein Anfrageschritt** sendet eine Anfrage. Schreiben Sie die Methode und die
  Adresse als Text des Schritts, etwa `POST /api/login`. Unter **Details**
  stehen die Header, der Body, der Status, den die Antwort haben muss (leer:
  jeder Status unter 400 besteht), und was aus der Antwort behalten wird.
- **Query-Parameter** kommen unter *Abfragewerte*, einer pro Zeile, etwa
  `genre = Jazz`. Sie werden nach dem Fragezeichen an die Adresse angehängt.
- **Ein Prüfungsschritt** prüft die Antwort der Anfrage davor: ihren Status,
  einen Header, den Body oder ein Feld daraus, ihre Form, die benötigte Zeit
  oder ihre Größe. Ein Feld wird über seine Stelle genannt, etwa `user.name`,
  `items[0].id`, `items.length` (wie viele Einträge) oder `title.length` (wie
  viele Zeichen).
- **Das Schema einer Antwort.** Wählen Sie *Schema (JSON Schema)* und fügen Sie
  ein JSON Schema ein: Es sagt, welche Felder da sein müssen und welcher Art.
  Ein Lauf nennt jede Stelle, an der die Antwort davon abweicht.
- **Ein Datensatz.** Eine API-Karte hat Datenzeilen wie jede andere Karte.
  Verwenden Sie `{{column}}` in einer Adresse, einem Abfragewert, einem Body
  oder einem erwarteten Wert, und die Karte läuft einmal pro Zeile.
- **Einen Wert behalten.** Schreiben Sie unter *Aus der Antwort behalten* einen
  Namen und die Stelle seines Werts, etwa `token = body.token`. Jeder spätere
  Schritt nutzt ihn als `{{token}}`. Eine Stelle ist `status`, `time`, `url`,
  `header.<name>`, `cookie.<name>`, `body` oder `body.<field>`.

Die Seite des Laufs zeigt jede Anfrage mit ihrer Antwort. Die Geheimnisse der
Karte, ein behaltener Wert mit dem Namen eines Geheimnisses (etwa `token`) und
Header wie `Authorization` werden als Punkte gezeigt.

**Die API und der Browser in einer Karte.** Fügen Sie einer Web-Karte einen
Anfrageschritt hinzu: Er läuft gegen die API. Um das Behaltene in den Seiten zu
nutzen, fügen Sie einen Aktionsschritt hinzu, wählen Sie eine dieser Aktionen
unter **Fertige Aktion** und tragen Sie Ihren eigenen Namen und Wert in seine
Optionen ein:

| Aktion | Optionen |
|---|---|
| Der Website ein Cookie geben | `verb: set_cookie`, `value: session={{token}}` |
| Einen Eintrag in den Speicher der Website legen | `verb: set_storage` (oder `set_session_storage`), `value: token={{token}}` |
| Bei jeder Anfrage des Browsers einen Header senden | `verb: set_header`, `value: Authorization=Bearer {{token}}` |

Ein Prüfungsschritt in einer Web-Karte hat einen Schalter, **Die Antwort der
Anfrage davor prüfen, nicht die Seite**. In einer API-Karte sagt ein Schritt im
Browser das unter **Läuft auf**. Die Einstellungen einer API-Karte enthalten
nichts über einen Browser, bis einer ihrer Schritte in einem läuft.

Sechs Beispielkarten zeigen all das. Ihre Namen beginnen mit **Example: Record
shop API**: die Anmeldung und eine Bestellung, das Schema der Antwort, Zeit und
Größe der Antwort, Query-Parameter, ein Datensatz, und die API zusammen mit dem
Web.

### Lasttests

Eine API-Karte kann von vielen virtuellen Benutzern gleichzeitig ausgeführt
werden, um zu sehen, wie schnell ihr Server unter Last antwortet und wo er an
seine Grenze kommt. Drücken Sie **Einrichten** unter **Lasttest**, unten auf
der Seite der Karte, und dann **Lasttest starten**.

- **Die Form** sagt, wie die Benutzer kommen und gehen: gehalten bei dem, was
  Sie erwarten (*Last*), ein Benutzer, um zu sehen, dass es funktioniert
  (*Smoke*), über das Übliche hinaus (*Stress*), ein plötzlicher Ansturm
  (*Spike*), stundenlang (*Soak*), immer mehr, bis etwas bricht
  (*Breakpoint*), oder Ihre eigenen Phasen (*Eigene*). Das Diagramm zeigt den
  Lauf, bevor er startet.
- **Schwellenwerte** entscheiden, ob der Lauf besteht: die Zeit, unter der
  95 % der Anfragen bleiben müssen, der Anteil, der fehlschlagen darf, oder die
  Anfragen pro Sekunde, die erreicht werden müssen. Wählen Sie eine Anfrage
  unter **Schwellenwerte für**, um ihr eigene zu geben.
- **Während er läuft**, zeigt die Seite die Benutzer, die Rate, die Zeiten und
  die Fehler. **Stopp** beendet den Lauf und behält seinen Bericht. Es läuft
  immer nur ein Lastlauf.
- **Der Bericht** enthält die Zeiten im Verlauf des Laufs, jede Anfrage für
  sich und was schiefging. Die letzten stehen unter den Einstellungen.
- **Performance**, im Menü, listet jeden Lastlauf auf. Wählen Sie dort eine
  Karte, um zu sehen, wie sich ihre Zeiten, Fehler und ihre Rate von Lauf zu
  Lauf entwickelt haben. Auf einem Bericht kennzeichnet **Zur Baseline machen**
  den Lauf, an dem spätere gemessen werden, und **Vergleichen mit** stellt einen
  anderen Lauf daneben.

Ein Lastlauf liest die Variablen der Umgebung, die in der oberen Leiste gewählt
ist. Er fragt vorher nach, wenn sie `Production`, `prod` oder `live` heißt: Ein
Lasttest verlangsamt einen Dienst für die Menschen, die ihn gerade nutzen.
Derselbe Lauf im Terminal oder in der CI ist `uv run sentinel load my-card`.

### Android-Karten

Eine Android-Karte testet eine App auf einem Smartphone, Tablet oder Emulator.
Sie schreiben sie wie eine Web-Karte: Aktions- und Prüfungsschritte in
einfachen Worten, die Claude einmal vom Bildschirm kompiliert, oder mit einem
eigenen Locator unter **Details**.

**Vor dem ersten Lauf** (jeder Installationsschritt steht unter **Einen Mac für
Android und iOS einrichten**):

1. Installieren Sie Appium und seinen Android-Treiber: `npm install -g appium`,
   dann `appium driver install uiautomator2`.
2. Starten Sie einen Emulator (Android Studio › Device Manager), oder schließen
   Sie ein Smartphone mit aktiviertem USB-Debugging an. `adb devices` muss es
   auflisten.

Ein Lauf startet Appium selbst, wenn es nicht läuft. **Einstellungen ›
Smartphones, Tablets und Emulatoren** enthält seine Adresse und das zu
verwendende Gerät.

**Die App der Karte.** Wählen Sie **Android** auf der Seite Karten, drücken Sie
**Neue Karte** und geben Sie den Paketnamen der App an, etwa
`com.example.shop`. Unter **Karteneinstellungen** können Sie auch eine
`.apk`-Datei nennen, die zuerst installiert wird, und die Daten der App vor
jedem Lauf löschen lassen. Der Lauf öffnet die App vor dem ersten Schritt.

**Was gleich ist.** Klicken (ein Tippen), Eingeben, Leeren, Anhaken, Wählen,
Warten und die Prüfungen: sichtbar, aktiviert, angehakt, Text, Anzahl, Wert.
Weiche Prüfungen, Datenzeilen, Geheimnisse und Schritte, die nichts zu tun haben
können, funktionieren wie auf einer Seite.

**Was eine App hinzufügt.** Unter **Fertige Aktion**: die Zurück-Taste drücken,
nach oben oder unten wischen. Ein Navigationsschritt mit `open the app` startet
die App neu. Zu einem Element weiter unten in einer langen Liste wird von selbst
gescrollt.

**Wie ein Element gefunden wird.** Über seine ID (`test_id`), seine
Beschreibung für Screenreader (`label`), was es ist und sagt (`role`), seinen
Text, den Hinweis eines leeren Felds (`placeholder`) oder einen XPath. CSS
findet in einer App nichts.

**Mit der API.** Fügen Sie einer Android-Karte einen Anfrageschritt hinzu: Er
läuft gegen die API, und was er behält, kann in den Schritten der App als
`{{name}}` verwendet werden.

Barrierefreiheitsprüfungen, Lokalisierungsprüfungen, Extraktionsschritte und
freie Karten gibt es nur für Web-Karten. **Example: Record shop app (Android)**
installiert die Demo-App, die mit Sentinel kommt, und läuft gegen sie.

### iOS-Karten

Eine iOS-Karte testet eine App auf einem iPhone-Simulator. Sie wird wie eine
Android-Karte geschrieben und ausgeführt.

**Vor dem ersten Lauf:** ein Mac mit Xcode; Appium mit seinem iOS-Treiber
(`appium driver install xcuitest`); und ein laufender Simulator (Xcode ›
Open Developer Tool › Simulator). Der erste Lauf auf einem Simulator dauert
einige Minuten, während Appium die Hilfs-App baut, die ihn steuert.

**Die App der Karte** wird über ihre Bundle-ID genannt. Unter
**Karteneinstellungen** können Sie einen `.app`-Ordner (oder ein `.zip` davon)
nennen, der zuerst installiert wird.

**Was anders ist.** Ein iPhone hat keine Zurück-Taste: *Zurück-Taste drücken*
tippt auf die Zurück-Schaltfläche des Bildschirms. Ein Element wird über seinen
Accessibility-Identifier (`test_id`), sein Accessibility-Label (`label`), was es
ist und sagt (`role`), seinen Text, den Platzhalter eines Felds oder einen gemeinsamen
XPath gefunden.

**Example: Record shop app (iOS)** installiert die Demo-App auf dem laufenden
Simulator und führt dieselben Schritte aus wie das Android-Beispiel.

### Geräte

Die Seite **Geräte** listet jeden Android-Emulator und iOS-Simulator dieses
Computers und die angeschlossenen Android-Smartphones auf, die laufenden zuerst.

Android und iOS haben je einen eigenen Tab, und die Seite öffnet den, der
zuletzt offen war.

- **Starten** schaltet ein Gerät ein. Der Pfeil daneben startet es ohne sein
  Fenster. **Stopp** schaltet es aus.
  Bis es aus ist, zeigt es **Wird beendet**.
- **Für Läufe verwenden** lässt die Läufe dieser Plattform das Gerät
  verwenden. Ein Lauf startet das genannte Gerät, wenn es aus ist, und lässt es
  laufen.
- Ist kein Gerät gewählt, nutzt ein Lauf das laufende.

**Testverteilung**, im Menü, führt Karten gleichzeitig auf den Geräten und
Browsern aus, die Sie wählen. **Nacheinander** führt jede Karte auf jedem
Gerät aus, ein Gerät nach dem anderen; **Parallel** führt jede Karte auf jedem
Gerät aus, auf allen zugleich; **Verteilt** teilt die Karten zwischen den
Geräten auf, sodass jede Karte einmal läuft und der Lauf früher endet.
**Plan anzeigen** sagt, welches Gerät welche Karte ausführen würde. Nur die
Karten der gewählten Plattformen laufen; wählen Sie **API** für die
API-Karten. Die Seite einer Karte tut dasselbe für diese Karte: Der Pfeil
neben **Ausführen** bietet **Auf mehreren Geräten oder Browsern…**.

Über die Kommandozeile: `sentinel devices`, `sentinel devices start <name>` und
`sentinel devices stop <name>`.

**Das Protokoll eines Geräts.** Die Protokoll-Schaltfläche in der Zeile eines
laufenden Geräts zeigt live, was das Gerät und seine Apps schreiben: filtern Sie
nach App, nach Schwere einer Zeile und nach Wörtern, halten Sie es an und
speichern Sie das Gezeigte in eine Datei. Ein Lauf auf einem Gerät behält das
Protokoll seiner App, und die Seite des Laufs verlinkt darauf.

**Das Netzwerkprotokoll.** **Netzwerkprotokoll** auf der Seite Geräte zeigt,
was ein Gerät vom Internet anfragt und was zurückkommt, gelesen von einem Proxy
auf diesem Computer. Es braucht mitmproxy: `uv add "shirdal-sentinel[network]"`
oder `brew install mitmproxy`. **Sein Netzwerk lesen** richtet ein
Android-Gerät auf den Proxy aus, und **Dem Zertifikat vertrauen** lässt sichere
Anfragen lesen: sofort auf einem iOS-Simulator und auf einem Emulator ohne Play
Store, von Hand auf jedem anderen Android-Gerät, wobei die Seite auflistet, was
zu tippen ist. Chrome liest nur ein von Hand installiertes Zertifikat: Das Menü
neben der Schaltfläche installiert es auf diese Weise auf jedem Android-Gerät.
Anfragen einer App, die dem Zertifikat nicht vertraut, erscheinen als „nicht
gelesen“. Filtern Sie nach Server,
Methode, Antwort und Wörtern; drücken Sie eine Zeile für den ganzen Austausch;
**Speichern** gibt Ihnen eine HAR-Datei. Das Stoppen des Proxys gibt jedes
Gerät frei. Ein iOS-Simulator nutzt die Proxy-Einstellung des Macs, die
Sentinel nicht ändert, und ein iPhone wird von Hand eingerichtet: **So wird es
gelesen** listet die Schritte. In einem Terminal: `sentinel network <device>`.
Ein Lauf auf einem Android-Gerät behält sein Netzwerkprotokoll, wenn
**Einstellungen › Nachweise** es vorsieht.

**App-Daten.** Die Daten-Schaltfläche in der Zeile eines laufenden Geräts zeigt,
was eine App darauf ablegt. Wählen Sie die App: Zuerst kommen ihre Datenbanken,
dann ihre Einstellungen, dann ihre anderen Dateien. Eine Datenbank zeigt ihre
Tabellen; drücken Sie eine, oder schreiben Sie eine Abfrage in SQL und drücken
Sie **Ausführen** (Strg+Enter). **Weiter beobachten** kopiert die Datei alle fünf
Sekunden erneut und führt dieselbe Abfrage aus, sodass Sie sehen, was die App
schreibt, während Sie sie benutzen. Gelesen wird nur eine Kopie, und eine
Abfrage, die die Datenbank ändern würde, wird abgelehnt. Jede App lässt sich auf
einem Android-Emulator ohne Play Store und auf einem iOS-Simulator lesen; auf
jedem anderen Android-Gerät Apps, die zum Debuggen gebaut sind. In einem
Terminal: `sentinel appdata --app <id>`.

**Inspector.** Die Inspector-Schaltfläche in der Zeile eines laufenden Geräts
zeigt seinen Bildschirm als Bild. Drücken Sie ein Element: Die Seite zeigt, was
das Gerät darüber sagt, und die Locators, die es und nichts anderes finden, in
der Reihenfolge, in der eine Karte sie probiert. **Zu einer Karte hinzufügen**
macht daraus einen Schritt (ein Tippen, eingegebenen Text oder eine Prüfung),
der nie Claude nutzt; die Kopieren-Schaltfläche kopiert einen Locator für die
Optionen eines Schritts. **Auf den Bildschirm tippen**, die Pfeile sowie
Zurück, Home und Enter bewegen sich von der Seite aus durch die App. Eine Karte,
die auf dem Gerät läuft, übernimmt es: Drücken Sie danach **Erneut ansehen**.
Dieselbe Seite betrachtet eine Seite in einem Browser: siehe **Inspector** unter
**Schritte**.

**Echte Geräte** stehen zuerst, mit der Art, wie jedes erreicht wird, und was es
noch braucht.

- **Ein Android-Smartphone per Kabel:** Schalten Sie USB-Debugging ein,
  schließen Sie es an und sagen Sie auf dem Smartphone ja, wenn es nach diesem
  Computer fragt.
- **Ein Android-Smartphone über das Netzwerk:** Öffnen Sie **Ein
  Android-Smartphone über das Netzwerk verbinden**. Schalten Sie auf dem
  Smartphone Wireless-Debugging ein, koppeln Sie es mit der Adresse und den
  sechs Ziffern, die das Smartphone zeigt, und verbinden Sie sich dann mit der
  Adresse oben auf diesem Bildschirm. Ein Smartphone am Kabel kann mit **Über
  WLAN verwenden** auch über WLAN weitermachen.
- **Ein echtes iPhone** erscheint, sobald es angeschlossen ist und diesem
  Computer vertraut. Um eine Karte darauf auszuführen, schalten Sie auf dem
  Smartphone den Entwicklermodus ein und geben Sie Ihr Apple-Entwicklerteam
  unter **Einstellungen › Smartphones, Tablets und Emulatoren** an.

### Warten

| Art | Was es ist | Wo |
|---|---|---|
| Implizites Warten | Wie lange jeder Schritt auf sein Element wartet und jede Prüfung darauf, zuzutreffen | Einstellungen, oder eine eigene Zeit der Karte in den Karteneinstellungen |
| Explizites Warten | Eine Zeit nur für einen Schritt, länger oder kürzer | Die Details des Schritts |
| Warten bis | Eine Aktion, die wartet, bis ein Element sichtbar, verborgen, aktiviert oder deaktiviert ist | Als Schritt schreiben: `wait until the spinner is gone` |
| Festes Warten | Eine Pause von so vielen Sekunden | Eine fertige Aktion. Zuletzt verwenden: sie ist entweder zu kurz oder verschwendet Zeit |

Eine Prüfung wartet bereits, bis sie zutrifft, daher ist „warten, bis die Seite
Gespeichert sagt“ einfach ein Prüfungsschritt.

### Harte und weiche Prüfungen

Ein Prüfungs- oder Barrierefreiheitsschritt ist eine Prüfung. Wenn eine Prüfung
fehlschlägt, kann der Lauf zweierlei tun:

| Art | Wenn sie fehlschlägt | Verwenden für |
|---|---|---|
| Harte Prüfung (Standard) | Die Schritte danach werden übersprungen | Etwas, wovon der Rest abhängt: die richtige Seite hat sich geöffnet, die Anmeldung hat geklappt |
| Weiche Prüfung | Der Fehler wird festgehalten und der Lauf geht weiter | Dinge, die für sich falsch sein können: ein Label, eine Überschrift, ein Preis |

Die Karte scheitert so oder so. Der Unterschied ist, wie viel ein Lauf Ihnen
sagt: Mit weichen Prüfungen sehen Sie jeden falschen Text auf einmal, nicht nur
den ersten.

Stellen Sie eine Prüfung unter ihren **Details** auf weich. Nur eine Prüfung
kann weich sein: Wenn eine Aktion fehlschlägt, ist die Seite nicht dort, wo der
nächste Schritt sie erwartet. Eine Prüfung, die gar nicht laufen konnte, etwa
weil sie nie kompiliert wurde, stoppt den Lauf auch dann, wenn sie weich ist.

## Einen Ablauf aufnehmen {#record-a-flow}

Die Aufnahme macht aus dem, was Sie in einem Browser tun, eine Karte.

1. Drücken Sie auf der Seite Karten **Einen Ablauf aufnehmen**.
2. Geben Sie der Karte einen Namen und die Startadresse. Wählen Sie ein
   gespeichertes Profil, wenn die Website eine Anmeldung verlangt.
3. Ein Browserfenster öffnet sich, mit dem Fenster des Rekorders daneben.
   Führen Sie den Ablauf aus.
4. Um etwas zu prüfen, nutzen Sie die kleine Werkzeugleiste oben auf der Seite:
   Sie kann prüfen, ob ein Element sichtbar ist, welchen Text es zeigt oder
   welchen Wert es hat. Wählen Sie das Werkzeug und klicken Sie dann auf das
   Element.
5. Schließen Sie das Browserfenster. Die neue Karte öffnet sich hier mit einem
   Schritt pro Aktion.

Was Sie wissen sollten:

- **Es wird keine KI verwendet.** Jeder aufgenommene Schritt trägt seinen
  eigenen Locator, daher läuft die Karte sofort mit **Ausführen**.
- **Eingegebener Text wird so gespeichert, wie Sie ihn eingegeben haben.** Ein
  Passwort, das in ein Feld namens „password“ eingegeben wird, wird nicht
  gespeichert: Der Schritt erhält `{{password}}`, und die Karte ein Geheimnis
  dieses Namens. Setzen Sie seine Variable, bevor Sie die Karte ausführen: siehe
  **Geheimnisse** unten.
- **Nur ein Tab.** Was Sie in einem zweiten Tab oder Fenster tun, wird
  weggelassen, und die Beschreibung der Karte sagt das.
- **Lesen Sie die Schritte einmal durch.** Ein aufgenommener Locator ist das,
  was der Rekorder gesehen hat. Nennt ein Schritt etwas, das sich ändert, etwa
  eine Zeile mit dem heutigen Datum, bearbeiten Sie diesen Schritt oder lassen
  Sie ihn stattdessen von Claude kompilieren.

Über die Kommandozeile: `uv run sentinel record "My flow" --url example.com`.

**In einer App.** Ein Ablauf in einer Android- oder iOS-App wird im Inspector
aufgenommen. Öffnen Sie die App auf dem Gerät, öffnen Sie den Inspector dafür
und drücken Sie **Einen Ablauf aufnehmen**: Die App wird neu geöffnet, und jedes
Tippen auf das Bild, jeder eingegebene Text, jedes Wischen und jede Taste wird
ein Schritt, der neben dem Bild erscheint. Wählen Sie ein Element und drücken
Sie **Zur Aufnahme hinzufügen** für eine Prüfung. **Beenden und speichern**
macht daraus eine neue Karte. Festgehalten wird nur, was Sie von der Seite aus
tun, nicht, was Sie auf dem Gerät selbst tun.

## Datenzeilen {#data-rows}

Schreiben Sie in einem Schritt einen Namen in doppelten geschweiften Klammern,
etwa `search for {{product}}`, und auf der Karte erscheint eine Tabelle. Die
Karte läuft dann einmal pro Zeile, mit dem Wert dieser Zeile anstelle des
Namens.

- Eine Zeile, die fehlschlägt, stoppt die Zeilen danach nicht.
- **Die Zeilen ausführen, die beim letzten Mal fehlgeschlagen sind** wiederholt
  nur diese Zeilen.
- Ein Schritt, dessen Wert in einer Zeile leer ist, wird für diese Zeile
  ausgelassen.
- Eine Prüfung mit `skip_rest: true` überspringt den Rest einer Zeile, wenn sie
  zutrifft. Nutzen Sie sie für „das ist schon erledigt“, damit eine Zeile
  übersprungen wird und nicht fehlschlägt.

## Geheimnisse {#secrets}

Was von einer Umgebung zur nächsten anders ist, wird nicht in eine Karte
geschrieben: die Adresse der App, ein Konto, ein Passwort. Die Karte nennt es
nur, und der Wert wird gelesen, wenn die Karte läuft.

1. Öffnen Sie **Karteneinstellungen** und suchen Sie **Geheimnisse und
   Variablen**.
2. Geben Sie ihm einen Namen, etwa `password`, und sagen Sie, welche Variable
   ihn enthält, etwa `SHOP_PASSWORD`. Lassen Sie die Variable leer, wird sie
   nach der Karte benannt.
3. Schalten Sie **Geheim** für ein Passwort oder einen Schlüssel ein: Läufe
   zeigen dann Punkte an seiner Stelle. Anfangs ist es aus, und es schaltet
   sich für einen Namen wie `password` selbst ein.
4. Verwenden Sie den Namen in einem Schritt: `type {{password}} into Password`.

### Eine Karte, mehrere Umgebungen

Dieselbe Karte läuft gegen jede Umgebung. Die obere Leiste zeigt die verwendete
Umgebung; wählen Sie dort eine andere, und der nächste Lauf liest deren Werte.
Über die Kommandozeile ist es `uv run sentinel run --env UAT`.

Ein Wert wird an diesen Stellen gesucht, und die erste, die ihn hat, gewinnt:

| Reihenfolge | Wo | Gut für |
|---|---|---|
| 1 | Die Shell: `UAT__SHOP_URL`, dann `SHOP_URL` | CI, und ein Lauf mit einem anderen Wert |
| 2 | Die Datei `.env` mit dem Präfix der Umgebung: `UAT__SHOP_URL=...` | Werte pro Umgebung, in einer Datei abgelegt |
| 3 | **Testdaten**, Tab **Variablen**, die verwendete Umgebung: Ihr eigener Wert, dann der dauerhafte | Werte, die in dieser Web-App abgelegt sind |
| 4 | Die Datei `.env` ohne Präfix: `SHOP_URL=...` | Was in jeder Umgebung gleich ist |

Das Präfix ist der Name der Umgebung in Großbuchstaben, mit `_` für alles, was
kein Buchstabe und keine Ziffer ist, und zwei `_` danach: `UAT__`,
`PRE_PROD__`. Die Liste unter **Geheimnisse und Variablen** sagt für jeden
Namen, wo sein Wert gefunden wurde. Jeder Lauf hält seine Umgebung fest, und
die Seite des Laufs zeigt sie.

Was mit dem Wert geschieht:

- Er wird erst in dem Moment in den Schritt eingesetzt, in dem der Schritt
  ausgeführt wird. Er wird nicht in der Karte gespeichert und nicht an Claude
  gesendet.
- Ergebnisse, das Terminal und der Laufverlauf zeigen `••••••` an seiner
  Stelle.
- Eine Karte, deren Geheimnis keinen Wert hat, startet nicht. Der Lauf sagt,
  welche Variable fehlt. Die Liste **Geheimnisse** zeigt für jedes **Gesetzt**
  oder **Nicht gesetzt**, und wo der Wert gefunden wurde.
- Screenshots und Videos zeigen, was die Seite zeigt. Ein Passwortfeld zeigt
  Punkte, aber ein Geheimnis, das in ein normales Feld eingegeben wird, ist
  darin lesbar.

Hatte eine Karte bisher ein Passwort in ihren Datenzeilen, fügen Sie das
Geheimnis hinzu und drücken Sie **Die Datenspalte entfernen**. `sentinel check`
meldet eine Karte, die noch beides hat.

### Variablen pro Umgebung

**Testdaten › Variablen** hält die Werte, die Ihre Karten brauchen, ein Satz
pro Umgebung.

- **Umgebungen.** Wählen Sie eine aus der Liste oder geben Sie einen eigenen
  Namen ein. Jeder Name auf der Liste ist eine eigene Umgebung: Staging ist
  nicht Pre-prod, und UAT ist nicht Validation. Die Liste ist eine
  Einstellung: **Einstellungen › Umgebungen** hält sie, ein Name pro Zeile, und
  beginnt mit einer Standardliste von 21. Ändern Sie sie auf die Umgebungen
  Ihres Projekts.
- **Die Standardumgebung** ist die, die Läufe lesen. **Als Standard verwenden**
  ändert sie. Ein Lauf kann eine andere lesen: `uv run sentinel run --env UAT`,
  oder setzen Sie `SENTINEL_ENV=UAT`.
- **Variablen.** Jede hat einen Namen, einen Wert und einen Schalter
  **Geheim**. Ein Geheimnis wird verschlüsselt gespeichert, nie wieder gezeigt
  und in Läufen verborgen. Schalten Sie ihn aus für einen Wert, der gesehen
  werden darf, etwa eine Adresse: Läufe zeigen ihn dann.
- **Persönlich oder dauerhaft.** Eine Variable wird nur auf diesem Computer
  gespeichert, bis Sie **Dauerhaft** einschalten. Eine dauerhafte Variable wird
  in `cards/variables.yaml` gespeichert, das Sie committen, sodass jeder mit dem
  Projekt sie hat. Nutzen Sie das für das, was das ganze Team braucht und sehen
  darf, etwa die Adresse jeder Umgebung. Ein Geheimnis kann nie dauerhaft sein.
  Ihr eigener Wert mit demselben Namen wird auf Ihrem Computer anstelle eines
  dauerhaften verwendet.
- **Import und Export.** **CSV importieren** nimmt eine Datei mit den Spalten
  `environment`, `name`, `value`, `secret` und `permanent`; **Beispieldatei**
  lädt eine zum Anfangen herunter. **CSV exportieren** schreibt jede Umgebung in
  eine solche Datei. Die Werte von Geheimnissen werden weggelassen, außer Sie
  wählen **Mit geheimen Werten**; diese Datei enthält sie im Klartext, geben Sie
  sie also sicher weiter und löschen Sie sie.
- **Wo persönliche Variablen gespeichert werden.** In
  `.sentinel/variables.json`, nur auf diesem Computer.
  Der Schlüssel, der die Geheimnisse öffnet, liegt in `~/.sentinel/keys/`,
  außerhalb des Projekts, sodass eine Kopie des Projektordners ihn nicht
  mitnimmt. Ohne den Schlüssel kann ein Geheimnis nicht gelesen werden und muss
  erneut gespeichert werden. `SENTINEL_KEY` kann den Schlüssel anstelle der
  Datei enthalten.

## Barrierefreiheit {#accessibility}

Sentinel prüft die Barrierefreiheit mit axe-core, einer Regel-Engine, die in der
Seite läuft. Sie braucht keine KI.

### Die drei Stufen

Die Regeln stammen aus WCAG, dem Standard für barrierefreie Webseiten. WCAG hat
drei Stufen. Jede Stufe schließt die darunter ein.

| Stufe | Was sie bedeutet | Beispiele dafür, was sie verlangt |
|---|---|---|
| A | Das Minimum. Ohne sie können manche Menschen die Seite gar nicht nutzen | Bilder haben eine Textalternative; alles funktioniert mit der Tastatur; Formularfelder haben ein Label |
| AA | Was die meisten Gesetze und Verträge verlangen. Das übliche Ziel | Text hat genug Kontrast (4,5 zu 1); der Fokus ist sichtbar; die Seite funktioniert bei 200 % Zoom |
| AAA | Die strengste Stufe. Selten für eine ganze Website verlangt | Höherer Kontrast (7 zu 1); der Zweck eines Links geht aus seinem eigenen Text hervor |

WCAG hat auch Versionen: 2.0, 2.1 und 2.2. Eine neuere Version behält die
älteren Regeln und fügt einige hinzu. „WCAG 2.1 AA“ bedeutet also jede A- und
AA-Regel von 2.0 und 2.1.

Wenn Sie nicht wissen, was Sie wählen sollen, nehmen Sie **WCAG 2.1 AA** oder
**WCAG 2.2 AA**.

### Zwei Wege zu prüfen

**1. Ein Barrierefreiheitsschritt.** Fügen Sie ihn dort hinzu, wo die Seite
geprüft werden soll, etwa direkt nachdem sich das Bestellformular geöffnet hat.
Wählen Sie Standard und Stufe in den **Details** des Schritts, oder sagen Sie es
im Text des Schritts: `page meets WCAG 2.2 AAA`. Sie können die Prüfung mit
einer Option `scope` auch auf einen Teil der Seite beschränken.

**2. Während die Karte läuft.** Öffnen Sie **Karteneinstellungen** und schalten
Sie **Barrierefreiheit prüfen, während die Karte läuft** ein. Jeder Lauf prüft
dann auch die Seiten, die die Karte besucht, ohne zusätzliche Schritte. Sie
wählen:

- **Standard und Stufe**: A, AA oder AAA von WCAG 2.0, 2.1 oder 2.2.
- **Die Karte scheitert bei**: jedem Problem, oder nur Problemen einer
  bestimmten Schwere, oder nie (die Probleme werden dann nur gemeldet).
- **Prüfen**: jede neue Seite oder jeden neuen Bildschirm, oder nach jedem
  Schritt, der handelt. Eine Seite gilt als neu, wenn sich ihre Adresse, ihr
  Titel oder ihre Überschriften geändert haben, sodass auch die Bildschirme
  einer App gefunden werden, die eine Adresse behält. Die zweite Wahl findet
  auch Probleme in Dialogen und Menüs und dauert länger.

Ein so gefundenes Problem lässt die Karte scheitern, aber ihre Schritte laufen
trotzdem bis zum Ende. Jedes Problem wird einmal pro Lauf gemeldet, auch wenn
die Seite für jede Datenzeile erneut besucht wird. Im Bericht sind diese
Prüfungen mit einem Pluszeichen markiert.

Um mit einer beliebigen Karte zu prüfen, ohne sie zu ändern, über die
Kommandozeile: `uv run sentinel run my-card --accessibility wcag22aa`.

### Eine Seite scannen

Um eine Seite zu prüfen, ohne eine Karte zu schreiben, öffnen Sie
**Barrierefreiheit** unter **Prüfungen** im Menü. Tippen Sie die Adresse der
Seite ein, wählen Sie eine **Browsersitzung** und einen **Standard und Stufe**
und drücken Sie **Seite prüfen**. Ein gespeichertes Profil erreicht eine Seite
hinter einer Anmeldung. Die Probleme werden wie im Bericht eines Laufs
aufgelistet, und **Als Karte behalten** speichert die Prüfung als Karte, um
sie erneut oder in der CI auszuführen.

### Schwere

Jedes Problem hat eine Schwere: gering, mittel, ernst oder kritisch. Die Stufe
sagt, welche Regeln geprüft werden; die Schwere sagt, wie schlimm eine verletzte
Regel ist. „Scheitert bei: ernst oder schlimmer“ meldet geringe Probleme
weiterhin, scheitert aber nicht an ihnen.

### Was eine Prüfung Ihnen nicht sagen kann

- **Eine bestandene Prüfung ist kein Zertifikat.** Ein Werkzeug kann ein
  fehlendes Label oder zu wenig Kontrast finden. Es kann nicht beurteilen, ob
  der Text eines Bildes eine gute Beschreibung ist, ob die Reihenfolge der Dinge
  Sinn ergibt oder ob ein Video Untertitel hat. Das braucht einen Menschen.
- **Die meisten Regeln sind Stufe A.** Der mit Sentinel gelieferte Scanner hat
  etwa 60 Regeln für Stufe A, 7 für AA und 3 für AAA. Eine AAA-Prüfung prüft
  also nur einen kleinen Teil dessen, was AAA verlangt.
- **Geprüft wird nur, was auf dem Bildschirm ist.** Ein geschlossener Dialog
  oder ein nicht geöffnetes Menü wird nicht geprüft. Öffnen Sie es zuerst mit
  einem Schritt.

## Lokalisierung {#localization}

Eine Karte kann einmal pro Sprache laufen, wobei jede Seite in jeder Sprache
geprüft wird. Wie die Barrierefreiheitsprüfungen braucht das weder eigene
Schritte noch KI.

### Einrichten

Öffnen Sie **Karteneinstellungen** und schalten Sie **Lokalisierung prüfen**
ein. Dann geben Sie an:

- **Sprachen.** Fügen Sie jede aus der Liste hinzu. Eine Sprache hat zwei Teile:

  | Teil | Beispiel | Wofür |
  |---|---|---|
  | Code | `de-DE` | Wie Browser die Sprache kennen. Er wird für diesen Lauf die Sprache des Browsers selbst und sagt, wie Datumsangaben und Zahlen aussehen sollen |
  | Wert in der App | `de_DE` | Was die getestete App selbst für diese Sprache schreibt. Das kommt in die Spracheinstellung der App |

  **Format des Werts** schreibt den Wert jeder Sprache auf eine Weise: `de_DE`,
  `de` oder `de-DE`. Ein einzelner abweichender Wert, etwa `no_NO`, kann in
  seinem Feld korrigiert werden. Eine Sprache, die nicht in der Liste steht,
  kann durch Eingabe ihres Codes hinzugefügt werden.

  Die **erste Sprache ist die Referenz**: Die anderen werden mit ihr verglichen,
  setzen Sie also die Sprache, in der die App geschrieben wurde, an den Anfang.
  Der Pfeil verschiebt eine Sprache nach oben.

  Ein Schritt kann den Code als `{{language}}` und den Wert als
  `{{language_key}}` verwenden, etwa um die Sprache in einem Menü zu wählen.

- **Wo die App ihre Sprache ablegt**, und unter welchem Namen:

  | Wo | Beispielname | Hinweis |
  |---|---|---|
  | Speicher des Browsers | `i18nextLng` | Haken Sie „in Anführungszeichen gespeichert“ an, wenn der Wert in den Entwicklertools des Browsers mit Anführungszeichen erscheint |
  | Ein Cookie | `django_language` | Wird mit der allerersten Anfrage gesendet, sodass eine Website, die ihre Sprache auf dem Server wählt, ihn sieht |
  | Ein Parameter in der Adresse | `lang` | Wird an die Adresse jedes Navigationsschritts angehängt |
  | Nichts weiter | | Die App folgt der Sprache des Browsers |

  Um herauszufinden, was eine App nutzt, ändern Sie ihre Sprache von Hand und
  sehen Sie in den Entwicklertools des Browsers unter Application nach: Local
  storage und Cookies.

- **Texte, die keine Übersetzung brauchen**, einer pro Zeile: Marken- und
  Produktnamen.

Jede Sprache läuft in einem frischen Browser, sodass nichts von der Sprache
davor übrig bleibt, etwa eine Anmeldung.

### Eine Seite prüfen

Um eine Seite zu prüfen, ohne eine Karte zu schreiben, öffnen Sie
**Lokalisierung** unter **Prüfungen** im Menü. Tippen Sie die Adresse der
Seite ein, wählen Sie die **Hauptsprache**, in der die Seite geschrieben
wurde, und eine oder mehrere **Zielsprachen**, und geben Sie wie oben an,
**Wo die App ihre Sprache ablegt**. **Seite prüfen** öffnet die Seite in jeder
Sprache, jedes Mal in einem frischen Browser, und listet die Probleme Sprache
für Sprache auf. **Als Karte behalten** speichert die Prüfung als Karte.

### Die drei Stufen

| Stufe | Was gemeldet wird |
|---|---|
| Nicht übersetzt | Ein Text, der genauso lautet wie in der ersten Sprache. Ein Übersetzungsschlüssel, der statt eines Textes gezeigt wird, etwa `order.state.label` |
| Inhalt | Ein Platzhalter, der nicht ausgefüllt wurde, etwa `{{name}}`. Kaputte Zeichen. HTML, das als Text gezeigt wird. Eine abgeschnittene Schaltfläche, ein abgeschnittenes Label oder eine abgeschnittene Überschrift. Eine Seite, die eine andere Sprache angibt als die, in der sie ist |
| Format | Ein Datum, eine Uhrzeit oder eine Zahl, die nicht in der Art der Sprache geschrieben ist: `03/07/2026` oder `1,234.50` auf einer deutschen Seite, `2:05 PM`, wo die 24-Stunden-Uhr gilt |

Sie wählen, welche Stufen geprüft werden und ob ein Problem die Karte scheitern
lässt oder nur gemeldet wird. Jedes Problem wird einmal pro Sprache gemeldet. Im
Bericht sind diese Prüfungen mit einem Pluszeichen markiert, unter einer
Überschrift für jede Sprache.

Wie eine Sprache Datumsangaben und Zahlen schreibt, stammt aus den eigenen
Sprachdaten des Browsers, nicht aus einer Liste in Sentinel.

### Schritte, die Wortlaut vergleichen

Eine Prüfung wie „die Seite sagt Sign in to your account“ hat ihren erwarteten
Text in der ersten Sprache. In den anderen Sprachen würde sie scheitern, weil
die Seite dann etwas anderes sagt. In einer anderen Sprache gilt daher:

- **Eine Wortlautprüfung verlangt nur, dass es irgendeinen Text gibt.** Das gilt
  für Prüfungen des Textes eines Elements, jedes Textes in einer Liste und des
  Seitentitels. Der Schritt besteht und sagt Ihnen, was er gelesen hat: `In de-DE this reads "Melden Sie
  sich bei Ihrem Konto an"`. Ob dieser Text übersetzt wurde, meldet die
  Lokalisierungsprüfung.
- **Alles andere wird wie immer verglichen:** Werte von Feldern, Anzahlen,
  Attribute, Adressen, ob etwas sichtbar oder aktiviert ist, Codes und Zahlen,
  und jeder erwartete Text, der aus einer Datenzeile stammt.
- **Um auch den Wortlaut zu vergleichen**, geben Sie dem Schritt den Text für
  eine Sprache unter `expected_in` in seinen Optionen. `de` steht für jedes
  Deutsch, `de-CH` nur für Schweizerdeutsch:

  ```yaml
  check: text
  expected: Sign in to your account
  expected_in:
    de: Melden Sie sich bei Ihrem Konto an
    es: Inicia sesión en tu cuenta
  ```

Machen Sie solche Wortlautprüfungen **weich**, damit ein falscher Text in einer
Sprache die Prüfungen danach nicht überspringt.

Ein Schritt, der sein Element über den Wortlaut **findet**, etwa „die
Schaltfläche namens Login“, kann es in einer anderen Sprache nicht finden. Geben
Sie solchen Schritten einen Locator, der nicht von der Sprache abhängt, etwa
eine Test-ID.

### Was eine Prüfung Ihnen nicht sagen kann

- **Ob eine Übersetzung gut ist.** Sie findet Text, der nicht übersetzt wurde,
  und Text, der kaputt ist. Sie kann eine falsche oder holprige Übersetzung
  nicht von einer richtigen unterscheiden: Dazu braucht es einen Menschen, der
  die Sprache liest.
- **Wörter, die zu Recht gleich bleiben.** „Email“ oder „Status“ können in zwei
  Sprachen gleich sein und werden dann als nicht übersetzt gemeldet. Fügen Sie
  solche Wörter zu den Texten hinzu, die keine Übersetzung brauchen.
- **Daten.** Text in Tabellenzellen zählt als Daten, etwa ein Name, und wird
  nicht als nicht übersetzt gemeldet. Datumsangaben und Zahlen darin werden
  trotzdem geprüft.
- **Zahlen, die sich zweifach lesen lassen.** `1.234` ist auf Deutsch tausend
  und auf Englisch ein Bruch, daher bleibt sie unberührt.
- **Nur, was auf dem Bildschirm ist.** Ein geschlossener Dialog oder ein
  geschlossenes Menü wird nicht geprüft.

Probieren Sie es an der Karte **Example: Localization demo** aus: Ihre deutsche
Seite hat einen Fehler jeder Art.

## Eine Karte ausführen {#running-a-card}

- **Ausführen** spielt die kompilierten Schritte ab. Es nutzt nie Claude.
- **Compile & run** lässt Claude die neuen oder bearbeiteten Schritte
  kompilieren und führt dann die Karte aus.
- **Pause** wartet vor dem nächsten Schritt und hält den Browser offen.
  **Stopp** beendet den Lauf nach dem aktuellen Schritt und behält seinen
  Bericht.
- Das Menü neben den Schaltflächen kann Claude kaputte Locators reparieren
  lassen, bei einer gewählten Zeile beginnen oder die fehlgeschlagenen Zeilen
  wiederholen.

Wenn sich eine Seite geändert hat und das Element eines Schritts über einen
Ersatz-Locator gefunden wird, besteht der Lauf trotzdem, und die korrigierten
Locators warten auf der Seite Locators auf Ihre Freigabe.

## Ergebnisse {#results}

- **Läufe** listet jeden Lauf auf. Öffnen Sie einen, um jeden Schritt zu sehen,
  seine Meldung, einen Screenshot eines Fehlers und, wenn eingeschaltet, ein
  Video des Browsers oder des Gerätebildschirms.
- **Protokolle.** Ein Lauf kann das Netzwerkprotokoll seines Browsers (eine
  HAR-Datei), das, was seine Seiten in die Konsole geschrieben haben, das
  Netzwerkprotokoll eines Android-Geräts und das Protokoll der App behalten.
  Schalten Sie sie unter **Einstellungen › Nachweise** ein, oder wählen Sie für
  einen Lauf mit **Behalten** neben den Ausführen-Schaltflächen einer Karte. Sie
  sind von der Seite des Laufs verlinkt, mit den Geheimnissen der Karte als
  Punkte.
- **Dashboard** zeigt Erfolgsquoten, langsame oder instabile Karten, die
  Schritte, die am häufigsten fehlschlagen, und die am häufigsten verletzten
  Regeln der Barrierefreiheit.
- Von Extraktionsschritten gespeicherte Dateien sind von dem Schritt verlinkt,
  der sie gespeichert hat.

## Bildschirmaufnahmen {#screen-captures}

**Bildschirmaufnahmen**, unter **Ergebnisse** im Menü, nimmt Screenshots und
Bildschirmaufnahmen auf und bewahrt sie in einer Bibliothek auf.

- **Bildschirm** nimmt den ganzen Bildschirm, ein Fenster oder einen Tab auf:
  Der Browser fragt, was davon. Das geht, wenn Sentinel unter
  `http://127.0.0.1` oder `http://localhost` offen ist.
  **Auch den Ton aufnehmen** nimmt den Ton des Tabs oder des Computers dazu.
- **Webseite** öffnet eine Adresse in einem eigenen Browserfenster, in dem
  Browser, in dem eine Karte läuft. Benutzen Sie die Seite dort, dann nehmen
  Sie einen Screenshot oder eine Aufnahme auf.
- **Android** und **iOS-Simulator** nehmen ein laufendes Gerät auf: Starten
  Sie es zuerst auf der Seite Geräte. Ein echtes iPhone wird im Inspector
  aufgenommen.
- Eine Aufnahme heißt `image` oder `video`, gefolgt von der Zeit auf die
  Sekunde und dann vom Gerät und seinem System, vom Browser und seiner Version
  oder, beim Bildschirm, vom System des Computers:
  `image-2026-12-06_15-30-45-Pixel-9-Android-16.png`.
- **Bibliothek** zeigt jede Aufnahme, die neueste zuerst, zum Öffnen,
  Herunterladen oder Löschen.
- **Bearbeiten**, bei einem Bild in der Bibliothek, zeichnet Pfeile, Rahmen,
  Kreise, Stiftlinien, Markierungen, Notizen, nummerierte Schritte und Symbole
  darauf und schwarze Kästen über private Angaben. **Speichern** bewahrt ein
  neues Bild mit `-edited` im Namen auf; das Original bleibt, wie es war, und
  die Formen lassen sich später wieder verschieben.
- **Schneiden**, bei einem Video in der Bibliothek, kürzt Anfang und Ende und
  nimmt Teile heraus, mit oder ohne Ton. **Speichern** bewahrt ein neues Video
  mit `-edited` im Namen auf; das Original bleibt, wie es war.
- Ein Tastenkürzel nimmt von jeder Seite von Sentinel aus einen Screenshot auf:
  Legen Sie es unter **Einstellungen › Bildschirmaufnahmen** fest, drücken Sie
  es und ziehen Sie dann über den Bereich, der bleiben soll, oder drücken Sie
  `Enter`, um das ganze Bild zu behalten.
- **Einstellungen › Bildschirmaufnahmen** wählt den Ordner, zu Beginn
  `.sentinel/captures`, und die Formate: PNG, JPEG oder WebP für Bilder und
  MP4, WebM oder GIF für Videos.

## Browser, Geräte und Sitzungen {#browsers-devices-and-sessions}

**Browser.** Chrome, Edge, Firefox, Chromium und die Engine von Safari (WebKit).
Der Browser des Projekts wird auf der Seite Einstellungen gewählt; eine Karte
kann in den Karteneinstellungen ihren eigenen haben. Chrome und Edge sind die
auf Ihrem Computer installierten, in der installierten Version. Ihre Versionen
Beta, Dev und Canary können ebenfalls gewählt werden, wenn sie installiert sind.
Die Seite System zeigt jede Version, unter **Web** in ihrem Systemcheck der
Plattformen.

**Gerät.** Drei Desktop-Größen, 41 Smartphones und 6 Tablets. Ein Smartphone
oder Tablet erhält auch seinen User Agent, seine Pixeldichte und
Touch-Eingabe. Auch hier pro Projekt in den Einstellungen oder pro Karte.

**Verbindung.** Stark, mittel, schwach oder offline, für das Projekt, für eine
Karte, oder durch einen Schritt mitten in einer Karte geändert. Das
Verlangsamen der Verbindung funktioniert nur in Chrome, Edge und Chromium;
offline funktioniert überall.

**User Agent.** Was der Browser einer Website über sich sagt, kann ersetzt
werden, für das Projekt oder für eine Karte.

**Sitzung.** Eine Karte läuft in einer **sauberen Sitzung** (nichts wird
behalten) oder in einem **gespeicherten Profil**. Ein Profil behält Cookies und
Anmeldungen zwischen Läufen: Erstellen Sie es auf der Seite Profile, melden Sie
sich einmal von Hand an, schließen Sie das Fenster und wählen Sie dann das
Profil in den Einstellungen der Karte.

Jede Karte entscheidet auch, ob ihr Fenster sichtbar ist und ob ein Video
behalten wird. Eine Karte, die in mehreren Sprachen geprüft wird, behält ein
Video pro Sprache. Eine Android- oder iOS-Karte behält ein Video des
Gerätebildschirms: bei einem Lauf von mehr als drei Minuten auf Android in
Teilen.

## Einen Mac für Android und iOS einrichten {#setting-up-a-mac-for-android-and-ios}

Web- und API-Karten brauchen nichts außer Sentinel und einem Browser. Android-
und iOS-Karten steuern ein Gerät über Appium, das die Werkzeuge unten braucht.
Installieren Sie sie einmal. Die Befehle nutzen Homebrew (brew.sh):
installieren Sie das zuerst, wenn `brew` nicht da ist.

Nach jedem Schritt sagt der **Systemcheck der Plattformen** auf der Seite System,
oder `uv run sentinel health`, was vorhanden ist und was noch fehlt.

### Für beide: Node.js und Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

Ein Lauf startet Appium selbst und stoppt es wieder, es muss also nichts
dauerhaft laufen.

### Android

1. **Android Studio**, das das Android SDK, `adb` und den Emulator mitbringt:

   ```bash
   brew install --cask android-studio
   ```

   Öffnen Sie es einmal und lassen Sie seinen Einrichtungsassistenten zu Ende
   laufen: Er legt das SDK in `~/Library/Android/sdk` ab.
2. **Die Werkzeuge des SDK.** In Android Studio: Settings, Languages &
   Frameworks, Android SDK, SDK Tools. Haken Sie **Android SDK Build-Tools**,
   **Android SDK Platform-Tools** und **Android Emulator** an und wenden Sie es
   an.
3. **Sagen Sie, wo das SDK ist.** Appium sucht es unter `ANDROID_HOME`. Fügen
   Sie diese Zeilen zu `~/.zshrc` hinzu:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   Die zweite Zeile ist für Sie: Mit ihr funktioniert `adb devices` in einem
   Terminal.
4. **Java.** Appium braucht ein Java unter `JAVA_HOME`. Android Studio bringt
   eines mit; der Systemcheck findet es und gibt die Zeile
   `export JAVA_HOME=...` zum Kopieren in `~/.zshrc` aus. Ohne das von Android
   Studio:

   ```bash
   brew install openjdk@17
   export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
   ```
5. **Der Android-Treiber von Appium:**

   ```bash
   appium driver install uiautomator2
   ```
6. **Ein Gerät.** Ein Emulator: Android Studio, Device Manager, das Pluszeichen.
   Ein Systemabbild ohne Play Store („Google APIs“) lässt Sentinel die Daten und
   das Netzwerk jeder App lesen. Oder ein Smartphone: Schalten Sie in seinen
   Entwickleroptionen USB-Debugging ein und schließen Sie es an.

### iOS

iOS-Apps werden nur auf einem Mac getestet: Xcode läuft nirgendwo sonst.

1. **Xcode**, aus dem App Store. Öffnen Sie es einmal und lassen Sie es dann in
   einem Terminal fertig werden:

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **Eine iOS-Simulator-Laufzeit:** Xcode, Settings, Components, oder

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **Der iOS-Treiber von Appium:**

   ```bash
   appium driver install xcuitest
   ```
4. **Ein Gerät.** Die Laufzeit bringt Simulatoren mit: Starten Sie einen auf der
   Seite Geräte. Der erste Lauf auf einem Simulator dauert einige Minuten,
   während Appium die Hilfs-App baut, die ihn steuert. Ein echtes iPhone braucht
   außerdem Ihr Apple-Entwicklerteam: siehe **Geräte** oben.

### Für die Protokolle

| Für | Installieren |
|---|---|
| Das Netzwerkprotokoll eines Geräts | `brew install mitmproxy`, oder `uv add "shirdal-sentinel[network]"` neben Sentinel |
| Das Protokoll eines echten iPhones | `brew install libimobiledevice` |

Das Protokoll eines Android-Geräts und eines Simulators, ein Video des
Gerätebildschirms sowie das Netzwerkprotokoll und die Konsole eines Browsers
brauchen nichts weiter.

### Prüfen

Starten Sie Sentinel aus einem neuen Terminal, damit es die zu `~/.zshrc`
hinzugefügten Zeilen sieht, und sehen Sie sich den Systemcheck an:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Jede Plattform sollte **Bereit** sagen. Starten Sie dann ein Gerät auf der Seite
Geräte und führen Sie **Example: Record shop app (Android)** oder **(iOS)** aus:
Sie installiert die Demo-App, die mit Sentinel kommt, und läuft gegen sie.

## Werkzeuge {#tools}

- **Menü**, am Rand jeder Seite, ordnet die Seiten in Gruppen: **Erstellen**
  für die Karten und was sie verwenden, **Ausführen** für die Geräte und die
  **Testverteilung**, **Prüfungen** für die Barrierefreiheit und Lokalisierung
  einer Seite und **Ergebnisse** für die Läufe, das Dashboard und die
  Bildschirmaufnahmen. **Anleitung**, **Einstellungen** und **System** stehen
  an seinem Fuß. In einem schmalen Fenster klappt es weg, und die
  Menü-Schaltfläche in der oberen Leiste öffnet es.
- **Testdaten** hat zwei Tabs. **Variablen** hält Werte pro Umgebung, mit
  verschlüsselten Geheimnissen: siehe **Geheimnisse**. **Erfundene Person**
  erfindet eine Person zum Ausfüllen von Formularen: Name, Telefon, Adresse,
  Postleitzahl, E-Mail, Geburtsdatum und mehr, so wie das gewählte Land sie
  schreibt, jeweils mit einer Schaltfläche Kopieren.
- **Suchen**, in der oberen Leiste, durchsucht Karten, diese Anleitung, die
  Seiten der App und die Profile.
- **Einstellungen › Darstellung** wählt die Sprache der Web-App und dieser
  Anleitung, aus dreizehn. Es wählt auch ein Design: **Shirdal**, Gold auf
  Schwarz wie das Logo, oder Indigo, Ocean, Plum oder Slate. Jedes hat eine
  helle und eine dunkle Seite, umgeschaltet mit dem Schalter in der oberen
  Leiste. Die Wahl wird für Ihren Browser behalten. **Farben für farbenblinde
  Menschen**, an derselben Stelle, zeigt Bestanden in Blau und Fehlgeschlagen in
  Orange, wo sie üblicherweise grün und rot sind.
- **Tastatur.** Jede Seite funktioniert ohne Maus: Tab geht weiter, und sein
  erster Druck zeigt **Zum Inhalt springen**. Eine Karte und ein Lauf öffnen
  sich über ihren Namen. Im Inspector listet **Jedes Element** auf, was auf dem
  Bild ist, zum Wählen mit Tab und Enter.
- **System** zeigt die Version von Sentinel und von allem, worauf es läuft, und
  kann prüfen, ob es neuere Versionen gibt. Sein **Systemcheck der Plattformen**
  sagt für Web, Android und iOS, ob alles installiert ist, was die Plattform
  braucht: jeder Punkt mit seiner Version und, wenn er fehlt, wie es zu beheben
  ist, mit dem Befehl zum Kopieren. Eine Plattform, die Sie nie eingerichtet
  haben, erscheint als **Nicht eingerichtet**, was kein Fehler ist. Der Check
  sieht nur nach: Er installiert nichts. Er sieht von dort nach, wo Sentinel
  gestartet wurde, und sieht daher, was ein Lauf sieht.
- Die Seiten Karten, Läufe, Locators, Dashboard und Profile haben jeweils ein
  Suchfeld und Filter über ihrer Liste.

## Kommandozeile {#command-line}

| Befehl | Was er tut |
|---|---|
| `uv run sentinel init` | Richtet einen Ordner ein: Beispielkarten, und was git ignorieren muss |
| `uv run sentinel ui` | Startet diese Web-App |
| `uv run sentinel run` | Führt jede Karte aus, oder die, die Sie nennen |
| `uv run sentinel run my-card --accessibility wcag21aa` | Läuft mit Barrierefreiheitsprüfungen |
| `uv run sentinel run --env UAT` | Läuft mit den Variablen der Umgebung UAT |
| `uv run sentinel run my-card --keep video,network,console` | Läuft und behält ein Video, das Netzwerkprotokoll und die Konsole |
| `uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread` | Führt die Karten auf zwei Geräten zugleich aus, jede Karte einmal |
| `uv run sentinel load my-card` | Führt eine API-Karte als Lasttest aus, mit vielen virtuellen Benutzern gleichzeitig |
| `uv run sentinel ci` | Schreibt GitHub-Actions-Workflows, die die Karten in der CI ausführen |
| `uv run sentinel record "Name" --url example.com` | Nimmt einen Ablauf als neue Karte auf |
| `uv run sentinel check` | Prüft Kartendateien, ohne sie auszuführen |
| `uv run sentinel health` | Sagt, was jede Plattform auf diesem Computer braucht und was fehlt |
| `uv run sentinel --version` | Sagt, welche Version von Sentinel dies ist |
| `uv run pytest cards/` | Dieselben Läufe über pytest, für CI |
