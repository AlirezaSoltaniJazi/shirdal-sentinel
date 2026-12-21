# Einstellungen, Kosten und Grenzen

Teil der [Dokumentation von Sentinel auf Deutsch](README.md).

## Einstellungen

Alle Einstellungen stehen unter `[tool.sentinel]` in `pyproject.toml`, sodass
die Web-App, pytest und die CI sie teilen. Die Seite Einstellungen bearbeitet
die üblichen (Browser und sein Programm, Gerät und Fenstergröße, die implizite
Wartezeit, Internetverbindung, User Agent, Screenshots, Video, Claude-Modell,
Aufwand, Kostenobergrenze, Größe der Gliederung, die angebotenen Umgebungen) und
schreibt sie in diese Datei zurück, ohne den Rest anzurühren. Eine Karte kann
Browser, Gerät, Verbindung, Wartezeit und User Agent für sich selbst festlegen.

<a id="appearance"></a>

## Darstellung

Der Tab **Darstellung** der Seite Einstellungen wählt, wie die Web-App aussieht und
welche Sprache sie spricht. Das wird für den Browser gespeichert, in dem Sie
gerade sind, nicht in `pyproject.toml`, und gilt sofort.

**Sprache** bietet Englisch, Persisch, Arabisch, Portugiesisch,
Niederländisch, Deutsch, Italienisch, Französisch, Spanisch, Norwegisch,
Schwedisch, Finnisch und Tschechisch an, jede in ihren eigenen Worten. Persisch
und Arabisch werden von rechts aufgebaut.

- Jede Seite ist übersetzt, und die Anleitung auch. Die Dokumentation wird Seite
  für Seite übersetzt: Jede Sprache hat ihre Seiten unter `docs/<code>/`, und
  eine noch nicht übersetzte Seite wird auf Englisch verlinkt. Was ein Lauf
  festhält, bleibt auf Englisch: Was ein Schritt tat und warum er fehlschlug,
  wird im Verlauf aufbewahrt und in der CI gelesen.
- Die Übersetzungen wurden mit Claude geschrieben und noch nicht von Menschen
  gelesen, die die jeweilige Sprache sprechen. Eine bessere Formulierung ist
  als Issue willkommen.

| Design | Seine Farben |
|---|---|
| **Shirdal** | Gold auf Schwarz, die Farben des Logos. Das Hauptdesign |
| **Indigo** | Das Aussehen, das Sentinel vor seinem Logo hatte |
| **Ocean** | Ein ruhiges Blaugrün |
| **Plum** | Ein tiefes Violett |
| **Slate** | Grau, ohne eigene Farbe |

Jedes Design hat eine helle und eine dunkle Seite; der Schalter in der oberen
Leiste wechselt zwischen ihnen. Die Schrift jedes Designs hat einen Kontrast
von 4,5 zu 1 oder mehr zu ihrem Hintergrund, die Stufe AA von WCAG, hell wie
dunkel. Deshalb füllt das Gold des Logos die Schaltflächen, mit dunkler Schrift
darauf, und für Schrift auf einer hellen Seite wird ein dunkleres Gold
verwendet.

**Farben für farbenblinde Menschen** ändert die Farben der Ergebnisse.
Üblicherweise ist bestanden grün und fehlgeschlagen rot, und etwa jeder zwölfte
Mann kann dieses Grün nicht von diesem Rot unterscheiden. Mit eingeschaltetem
Schalter:

| Ergebnis | Üblich | Für farbenblinde Menschen |
|---|---|---|
| Bestanden, bereit | Grün | Blau |
| Fehlgeschlagen, fehlt | Rot | Orange |
| Konnte nicht laufen, braucht einen Blick | Bernstein | Lila auf einer hellen Seite, Gelb auf einer dunklen |

Diese bleiben für die drei Arten der Farbenblindheit unterscheidbar (keine
Zapfen für Rot, für Grün oder für Blau), was ein Test prüft, indem er
ausrechnet, wie jede Art sie sieht. Es erreicht jede Seite: die Plaketten
eines Ergebnisses, den Rand eines Schritts, die Zustandsprüfung, die Geräte,
einen geänderten Locator. Ein Ergebnis wird nie allein durch Farbe mitgeteilt:
Jedes hat auch ein Symbol und ein Wort. Die Diagramme des Dashboards verwenden
bereits Farben, die unterscheidbar bleiben, und ändern sich nicht.

## Kosten

Gemessen an der Demo-Karte mit dem damaligen Standardmodell der Claude CLI
(Opus 5.5): etwa 2.300–3.000 Eingabe- und 170–300 Ausgabe-Token pro
kompiliertem Schritt, ungefähr 0,015–0,02 $. Wiedergaben kosten nichts. Um
weniger auszugeben, stellen Sie ein kleineres Modell ein:

```toml
[tool.sentinel.claude]
model = "haiku"
```

## Grenzen

- Websites mit Bot-Schutz können automatisierte Browser blockieren. DuckDuckGo
  weist einen Headless-Browser ab (Fehler 418), funktioniert aber in einem
  sichtbaren, also lassen Sie die mitgelieferte DuckDuckGo-Karte mit Fenster
  laufen. Google zeigt so oder so ein CAPTCHA.
- Die an Claude gesendete Gliederung der Seite wächst mit der Seite. Eine
  schwere Seite wie eine Suchergebnisseite kann die Grenze
  `snapshot_max_chars` erreichen (etwa 12.000 Eingabe-Token pro kompiliertem
  Schritt). Um sie klein zu halten, werden Hüllen ohne Bedeutung weggelassen,
  und eine lange Tabelle zeigt ihre ersten 5 Zeilen Zelle für Zelle, die
  nächsten 40 als je eine Zeile und den Rest als Anzahl. Ein Schritt, der auf
  eine Zeile weiter unten wirken muss, braucht die Tabelle zuerst gefiltert
  oder durchsucht.
- Die Gliederung der Seite umfasst das Hauptdokument, offenes Shadow DOM und
  sichtbare iframes (bis zu 8 Frames, 3 Ebenen tief). Ein Locator innerhalb
  eines Frames trägt eine `frame:`-Liste von iframe-Selektoren.
  Barrierefreiheitsprüfungen umfassen weiterhin nur das Hauptdokument.
- Safari wird über WebKit getestet, seine Engine. Die Safari-App selbst und der
  Internet Explorer lassen sich nicht steuern.
- Die Version eines Browsers kann nicht aus einer Liste gewählt werden: siehe
  „Browserversion".
