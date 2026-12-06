# Karten

Teil der [Sentinel-Dokumentation auf Deutsch](README.md).

## Kartenarten

Wenn Sie eine Karte anlegen, wählen Sie, wie sie geschrieben wird.

**Schritte.** Die oben beschriebene Karte: Sie schreiben einen Schritt pro Zeile
und wählen seine Art. Sie gibt die meiste Kontrolle und verbraucht die wenigsten
Tokens.

**Freie Beschreibung.** Sie schreiben den Test in Ihren eigenen Worten:

```yaml
name: 'Example: Record shop, free description'
kind: free
start_url: http://127.0.0.1:8765
description: |
  Search for Box. The top 5 record titles should contain "box".
  Then show only records that are in stock and check that 5 records are listed.
```

Bei **Compile & run** arbeitet Claude die Beschreibung auf der echten Seite ab,
eine Anweisung nach der anderen. Jede Anweisung wird geprüft, ausgeführt und
als gewöhnlicher kompilierter Schritt gespeichert, sodass spätere Läufe sie
ohne KI wiedergeben. Gut zu wissen:

- Das Kompilieren kostet mehr als bei einer Schrittkarte: ein Claude-Aufruf pro
  erzeugtem Schritt, und jeder trägt die ganze Beschreibung mit. Die
  Demo-Karte oben brauchte sieben Schritte und einmalig etwa 0,20 $.
- Eine fehlschlagende Prüfung wird festgehalten und der Rest der Beschreibung
  läuft trotzdem, sodass die gespeicherten Schritte die ganze Beschreibung
  abdecken.
- Schlägt eine Aktion fehl oder kann Claude nicht weitermachen, bleibt die
  Karte unkompiliert, und das nächste Kompilieren beginnt wieder bei der
  Beschreibung.
- Wer die Beschreibung (oder die Start-URL) ändert, macht die Schritte veraltet;
  beim nächsten Kompilieren werden sie neu erarbeitet.
- Die Schritte sind schreibgeschützt. **In eine Schrittkarte umwandeln** im
  Kartenmenü gibt sie zur Bearbeitung von Hand frei.
- Seien Sie genau bei Werten und Elementen. „Prüfe, ob die Ergebnisse richtig
  aussehen“ gibt Claude nichts, was es prüfen könnte.

## Dauerhafte und persönliche Karten, Gruppen und Favoriten

**Eine neue Karte ist persönlich.** Sie wird in `cards/local/` gespeichert,
einem Ordner, den Git nie sieht, und existiert so nur auf Ihrem Rechner. Jede
Person kann eigene Karten haben, ohne sie zu committen.

**Eine dauerhafte Karte ist für alle.** Schalten Sie **Dauerhafte Karte** beim
Anlegen einer Karte ein, oder später in ihren **Karteneinstellungen**. Sentinel
verschiebt die Datei nach `cards/`, in den Ordner, den Sie committen. Schalten
Sie den Schalter aus, wandert die Datei zurück nach `cards/local/`. Die Karte
behält ihre ID, sodass ihre Adresse und ihr Laufverlauf gleich bleiben. Die
Beispielkarten, die mit Sentinel kommen, sind dauerhaft.

| | Ordner | Committet |
|---|---|---|
| Persönliche Karte (Standard) | `cards/local/` | Nein |
| Dauerhafte Karte | `cards/` | Ja |

Eine dauerhafte Karte ist Teil Ihres nächsten Commits. Prüfen Sie vorher, dass
sie kein Passwort und keine privaten Daten enthält: `uv run sentinel check`
warnt vor Schritten, die ein Geheimnis eintippen könnten. Halten Sie Passwörter
mit den **Geheimnissen** der Karte aus der Datei heraus: siehe
[Geheimnisse und Variablen](secrets-and-variables.md#secrets-and-variables).

**Gruppen.** Geben Sie einer Karte in ihren Einstellungen eine **Gruppe**. Das
Board zeigt dann nach **Alle** einen Tab für diese Gruppe. Ein Tab besteht,
solange eine Karte in der Gruppe ist. Die Gruppe wird in der Kartendatei
gespeichert, sodass eine dauerhafte Karte ihre Gruppe mitbringt.

**Das Drei-Punkte-Menü.** Jede Karte auf dem Board hat eines. Darüber können
Sie die Karte einer Gruppe hinzufügen, sie aus ihrer Gruppe nehmen, Tags
hinzufügen oder entfernen und die Karte löschen, ohne sie zu öffnen.

**Favoriten.** Klicken Sie auf den Stern einer Karte. Ihre Favoriten bekommen
einen eigenen Tab. Sie werden in `.sentinel/favorites.json` gespeichert und
gehören damit nur Ihnen.

**Suchen, sortieren und filtern.** Über den Karten eines Tabs gibt es ein
Suchfeld, eine Sortierung und Reihen von Chips. Die Karten lassen sich nach
Name, Erstellungsdatum, letztem Lauf, Ergebnis, Laufzeit oder Anzahl der
Schritte sortieren. Der Knopf daneben sagt, in welche Richtung sie laufen, etwa
„Neueste zuerst“, und ein Klick kehrt die Reihenfolge um. Chips filtern nach
dem Ergebnis des letzten Laufs, nach Tag und danach, was eine Karte ist:
dauerhaft oder persönlich, eine freie Beschreibung, kompilierbedürftig, mit
Datenzeilen oder mit Barrierefreiheitsprüfung. Ergebnis- und Tag-Chips
erweitern die Auswahl (fehlgeschlagen oder gestoppt); die anderen Chips
verengen sie. Jeder Chip zeigt, wie viele Karten des Tabs dahinterstehen. Ihre
Wahl wird im Browser gespeichert. „Erstellungsdatum“ richtet sich danach, wann
die Kartendatei angelegt wurde.

Beide Ordner lassen sich in `pyproject.toml` ändern:

```toml
[tool.sentinel]
cards_dir = "cards"              # permanent cards
local_cards_dir = "cards/local"  # personal cards
```

`uv run pytest cards` und `uv run sentinel run` führen die Karten beider Ordner
aus. In CI gibt es nur die dauerhaften Karten.

<a id="data-rows-one-card-many-values"></a>

## Datenzeilen: eine Karte, viele Werte

Geben Sie einer Karte eine kleine Tabelle, und sie läuft einmal für jede Zeile.
Schreiben Sie die Spaltennamen als `{{column}}`-Platzhalter dorthin, wo die
Werte hingehören, in die Beschreibung einer freien Karte oder in die Schritte
einer Schrittkarte. Sobald eine Karte einen Platzhalter verwendet, erscheint auf
ihrer Seite eine Tabelle **Datenzeilen** mit einer Spalte pro Platzhalter.
Tippen Sie die Zeilen ein oder nutzen Sie **CSV importieren**: Die Datei braucht
die Spaltennamen in ihrer ersten Zeile (Kommas, Semikolons oder Tabs zwischen
den Werten), und eine Spalte passt zu einem Platzhalter, wenn die Namen bis auf
Groß- und Kleinschreibung, Leerzeichen und Satzzeichen übereinstimmen, sodass
`Music Genre` den Platzhalter `{{music_genre}}` füllt. Spalten, die die Karte
nicht verwendet, werden weggelassen, und ganz leere Zeilen fallen beim
Speichern der Karte weg.

```yaml
description: |-
  Open https://shop.example/window
  Click "New window item", type {{code}} into the Product field,
  select the record with the same code and click Save.
  Check that the message says: Saved {{code}}
data:
- {code: R-1002}
- {code: R-1005}
```

- **Kosten:** Claude kompiliert die Karte nur mit der ersten Zeile. Die Werte
  der Zeile werden danach wieder gegen die Platzhalter getauscht, sodass jede
  weitere Zeile ohne KI wiedergegeben wird.
- **Zeilen sind unabhängig:** Eine fehlschlagende Zeile hält die Zeilen danach
  nicht auf. Die Laufseite und der pytest-Bericht gruppieren die Schritte nach
  Zeile.
- **Kein Raten:** Ein Element, das nur über den Wert einer Zeile erkannt wird,
  etwa der passende Eintrag einer Nachschlageliste, wird allein über diesen
  Wert gefunden. Passt der Wert zu nichts oder zu mehreren Einträgen, schlägt
  der Schritt fehl, statt auf einen anderen Eintrag zu wirken.
- **Grenzen:** Werte unter 3 Zeichen werden nicht zurückgetauscht, und Karten
  mit Datenzeilen schlagen keine Locator-Reparaturen vor.

### Formulare aus Datenzeilen ausfüllen

Eine Karte, die ein Formular ausfüllt, hat meist eine Spalte pro Feld, und
nicht jede Zeile hat für jedes Feld etwas.

- **Eine leere Zelle lässt das Feld in Ruhe.** Jeder Schritt, der diese Spalte
  verwendet, entfällt für diese Zeile und wird als „Ausgelassen“ gemeldet. Ein
  Schritt kann eine Spalte nur in seinem Wortlaut nennen („öffne die Zeile
  {{country}}“), um sich an diese Zelle zu binden.
- **`<empty>` leert das Feld.** Verwenden Sie es in einer Zelle, wenn der Wert
  entfernt und nicht übersprungen werden soll. Es funktioniert für Textfelder.
- **Auswahllisten** werden mit einem einzigen `select`-Schritt gesetzt, ob die
  Seite eine echte Auswahlliste nutzt oder einen Knopf, der eine Liste von
  Optionen öffnet. Die Option muss genau die angegebene Beschriftung haben;
  wird sie nicht angeboten, schlägt der Schritt fehl.
- **Kontrollkästchen und Schalter** werden mit `check` und einem Wert gesetzt:
  `Yes` hakt an, `No` hakt ab, egal wie der Zustand vorher war.
- **Viele Spalten:** Schreiben Sie eine Schrittkarte mit einem Schritt pro
  Feld. Jeder Schritt wird nur mit seiner eigenen Spalte kompiliert, sodass
  „Box“ als Einheit nie den Feldnamen „Pieces per Box“ umschreibt.

```yaml
- type: action
  text: choose {{unit}} in the Units of Measure dropdown
  options:
    verb: select
    value: '{{unit}}'
    locator: {strategy: role, value: combobox, name: Units of Measure}
- type: action
  text: set the Open for Orders switch to {{orders}}
  options:
    verb: check
    value: '{{orders}}'
    locator: {strategy: role, value: switch, name: Open for Orders}
```

Schritte, die mit einem Locator wie diesen geschrieben sind, brauchen gar keine
KI.

## Karten ausführen

```bash
uv run pytest cards                         # replay everything, no AI
uv run pytest cards -m "smoke and not external"   # card tags are pytest markers
uv run pytest cards -m "not android and not ios"   # leave out the cards that need a device
uv run pytest cards --sentinel-compile      # let Claude compile new or edited steps
uv run pytest cards --sentinel-heal         # let Claude repair broken locators
uv run pytest cards --sentinel-headless     # hide the browser for every card
uv run pytest cards --sentinel-headed       # show it for every card
uv run pytest cards --sentinel-browser firefox    # another browser for this session
uv run pytest cards --sentinel-device iphone-15   # another device for this session
uv run pytest cards/prices.card.yaml --sentinel-from-row 61   # start at data row 61
uv run pytest cards/prices.card.yaml --sentinel-rows 13,130   # only these data rows
uv run pytest cards --sentinel-accessibility wcag22aa   # also scan every page
uv run sentinel run record-shop-demo        # same thing, by card id
```

Ein neuer oder geänderter Schritt schlägt mit „needs compiling“ fehl, solange
nicht `--sentinel-compile` angegeben ist, sodass ein CI-Lauf nie versehentlich
Tokens ausgeben kann. Die Terminal-Zusammenfassung zeigt die Tokens und Kosten
jeder Sitzung.

### Einen Lauf pausieren und stoppen

Während eine Karte in der Web-App läuft, hat ihre Statuszeile **Pause** und
**Stopp**. Beide wirken vor dem nächsten Schritt, der laufende Schritt wird
also immer zuerst beendet.

- **Pause** hält den Lauf bei offenem Browser an; **Fortsetzen** macht mit dem
  nächsten Schritt weiter.
- **Stopp** beendet den Lauf. Der Lauf bekommt trotzdem seinen Bericht, als
  *Gestoppt* markiert, und der Browser schließt wie gewohnt, sodass ein
  gespeichertes Profil seine Anmeldung behält.
- Nach dem Stoppen einer Karte mit Datenzeilen startet **Ab Zeile N
  fortsetzen** einen neuen Lauf bei der unterbrochenen Zeile. Das ⋮-Menü hat
  **Ab einer gewählten Zeile ausführen…**, um irgendwo zu beginnen.
- Wenn Zeilen fehlgeschlagen sind, gibt **Die N fehlgeschlagenen Zeilen erneut
  ausführen** nur diese Zeilen wieder. Das ⋮-Menü hat dieselbe Aktion, bezogen
  auf den letzten Lauf der Karte.

Was ein Lauf speichert, und wann:

| Was | Wann |
|---|---|
| Von Extract-Schritten geschriebene Dateien | sofort, Schritt für Schritt, in `.sentinel/exports/<card-id>/` und den Laufordner |
| Von Claude kompilierte Schritte | wenn die Zeile, auf der sie kompiliert wurden, fertig ist |
| Screenshots | sofort |
| Der Laufbericht (Seite Läufe) | wenn der Lauf endet oder gestoppt wird |

Stoppen verliert also nie Dateien, die schon gespeichert waren. Nur ein Lauf,
der von außen beendet wird (der Prozess endet, der Rechner schläft), verliert
seinen Bericht; seine Dateien bleiben.

## Suche und Filter

**Suchen** in der oberen Leiste durchsucht Karten (Name, Gruppe, Tags,
Beschreibung, Schritttexte), die Abschnitte des Leitfadens, die Seiten der App
und die gespeicherten Profile. Enter öffnet den ersten Treffer.

Die Seite Läufe filtert nach Karte, Ergebnis, Zeitraum und nach Läufen, die
repariert wurden, Claude genutzt haben, ein Video haben oder in mehreren
Sprachen liefen. Die Seite Locators filtert nach Karte, Schritt, Seite oder
Locator und nach Status. Das Dashboard lässt sich auf eine Gruppe, auf Tags
oder auf Karten nach Namen eingrenzen. Die Seite Profile filtert nach Name,
Startseite und danach, ob eine Karte das Profil verwendet.

## Dashboard

Die Seite Dashboard fasst die letzten 7, 30 oder 90 Tage zusammen: Anzahl der
Läufe, Erfolgsquote gegenüber dem vorigen Zeitraum, durchschnittliche Laufzeit,
Claude-Ausgaben, Läufe pro Tag nach Ergebnis, eine Gesundheitstabelle pro Karte
(Erfolgsquote, Claude-Ausgaben, letzte Ergebnisse, eine Markierung *Wackelig*,
wenn die Ergebnisse ständig kippen), die Schritte, die Läufe am häufigsten
stoppen, und die am häufigsten verletzten Barrierefreiheitsregeln.

Die Kartentabelle beginnt mit der zuletzt gelaufenen Karte oben. Klicken Sie
auf einen Spaltentitel, um danach zu sortieren, und noch einmal, um die
Reihenfolge umzukehren; die Wahl wird gemerkt.

Token-Verbrauch und Kosten werden für jeden Lauf festgehalten: in der Liste der
Läufe, auf der Seite des Laufs (pro kompiliertem Schritt), in der Statusleiste
der Karte nach einem Lauf und in der Terminal-Zusammenfassung von pytest. Eine
Wiedergabe zeigt keine Kosten, weil sie keine KI aufruft.
