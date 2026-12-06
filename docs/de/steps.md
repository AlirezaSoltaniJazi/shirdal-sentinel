# Schritte, Locators und Prüfungen

Teil der [Sentinel-Dokumentation auf Deutsch](README.md).

## Locator-Strategien

Claude zeigt nur im Gerüst auf ein Element. Sentinel baut die Locators dann
selbst, probiert Strategien in dieser Reihenfolge und behält nur die, von denen
die echte Seite bestätigt, dass sie genau dieses Element treffen:

`role` + name → `label` → `placeholder` → `alt` → `title` → `text` → `test_id` → `css` → `xpath`

Der erste Überlebende ist der primäre Locator; bis zu neun weitere werden als
Ausweichlösungen gespeichert, zehn insgesamt. CSS und XPath können jeweils
mehrere beitragen: eine ID, ein `name`-Attribut, ein `href`, von Hand
geschriebene Klassennamen, der eigene Text des Elements und seine Position sind
alles verschiedene Griffe für dasselbe Element. Sie können:

- die Reihenfolge für das Projekt ändern: `locator_order` unter `[tool.sentinel]`;
- eine Strategie für einen Schritt festlegen: **Details → Locator-Strategie** in
  der Web-App, oder `options: {strategy: css}` in der Kartendatei;
- den Locator selbst schreiben und Claude ganz überspringen:

```yaml
- type: assert
  text: the logo is shown
  options:
    check: visible
    locator: {strategy: css, value: "#logo"}
```

Ein Locator, den viele Schritte teilen, wird einmal unter einem Namen
gespeichert: siehe [Gespeicherte Elemente](saved-elements.md). Ein Schritt sagt
dann `element: its_name`.

Neben `locator` nimmt `fallbacks` eine Liste von Locators, die probiert werden,
wenn der erste nichts findet. Der [Inspector](inspector.md) findet die Locators
eines Elements für Sie: Drücken Sie auf das Element in einem Bild der Seite oder
des Bildschirms.

## Wie schnell ein Schritt sein Element findet

Ein Lauf notiert für jeden Schritt, der ein Element sucht, wie lange es dauerte,
bis das Element da war, und welcher Locator es fand. **Locators ›
Geschwindigkeit** zeigt das für die letzten 300 Läufe: jeden Schritt mit seiner
üblichen Zeit (der mittleren seiner Läufe), seiner langsamsten und aus wie vielen
Läufen die Zeiten stammen, den langsamsten Schritt zuerst. **Web**, **Android**
und **iOS** zeigen die Schritte einer Plattform, und die Suche sieht in der
Karte, dem Schritt, dem Locator und dem gespeicherten Element nach, das ein
Schritt nennt.

- Die Zeit zählt ab dem Moment, in dem der Schritt zu suchen begann. Auf einer
  Seite, die noch lädt, enthält sie das Warten auf die Seite; sie sagt also,
  was der Schritt den Lauf gekostet hat, und ein langsamer Schritt ist oft eine
  langsame Seite und kein langsamer Locator.
- Ein Schritt, der sein Element nur über eine Ausweichlösung fand, brauchte
  mindestens die zwei Sekunden, die der erste Locator bekommt: Ein solcher
  Schritt erscheint auch im Tab Reparaturen.
- Nur Läufe, in denen der Schritt bestanden hat, werden gezählt. Ein Schritt,
  der kein Element sucht, etwa eine Taste oder eine Anfrage, hat keine Zeit.

Um die Locators eines Elements miteinander zu vergleichen, wählen Sie es im
[Inspector](inspector.md) und drücken **Messen**.

## Assertions

`visible` `hidden` `enabled` `disabled` `checked` `unchecked` `focused` `text`
`each_text` `count` `attribute` `css` `background_image` `value` `url` `title`

Werte werden mit `contains` (Standard), `equals`, `regex`, `starts_with`,
`ends_with`, `at_least` oder `at_most` verglichen; `negate` kehrt jede Prüfung
um. Jede Assertion wird wiederholt, bis sie zutrifft oder die Zeit abläuft, und
ein Fehlschlag meldet, was erwartet wurde und was tatsächlich auf der Seite
stand.

### Harte und weiche Prüfungen

Eine Prüfung (ein Assert- oder Barrierefreiheitsschritt) ist standardmäßig
**hart**: Schlägt sie fehl, werden die Schritte danach übersprungen. Mit
`soft: true` markiert, wird ihr Fehlschlag festgehalten und der Lauf geht
weiter, sodass ein Lauf jede fehlschlagende weiche Prüfung meldet und nicht nur
die erste. Die Karte schlägt so oder so fehl.

```yaml
- type: assert
  text: the heading says Orders
  soft: true
  options:
    check: text
    expected: Orders
    locator: {strategy: css, value: h1}
```

In der Web-App ist der Schalter unter den **Details** des Schritts. Halten Sie
eine Prüfung hart, wenn der Rest von ihr abhängt (die richtige Seite ging auf,
die Anmeldung hat geklappt), und machen Sie sie weich, wenn sie für sich allein
falsch sein kann (eine Beschriftung, eine Überschrift, ein Preis). `soft`
gehört nicht zu dem, was Claude kompiliert hat, eine Änderung kompiliert einen
Schritt also nie neu. Nur Prüfungen können weich sein, und eine Prüfung, die
gar nicht laufen konnte (weil sie etwa nie kompiliert wurde), stoppt den Lauf,
auch wenn sie weich ist.

## Extract: eine Tabelle in eine Datei speichern

Ein Extract-Schritt liest jede Zeile einer Tabelle, eines ARIA-Grids oder einer
Liste und schreibt die genannten Spalten in eine Datei. Claude wählt die Tabelle
und die Spalten nur einmal; das Lesen selbst ist einfacher Code, Wiedergaben
kosten also nichts.

- **Zeilen:** Zeilen, die erst beim Scrollen erscheinen, werden durch Scrollen
  der Tabelle gelesen, und einem Knopf „nächste Seite“ wird gefolgt, bis er
  deaktiviert ist oder keine Zeilen mehr hinzufügt.
- **Spalten:** Ein Name passt zu einer Überschrift, die ihm gleicht, mit ihm
  beginnt oder ihn enthält, sodass `Product ID` die Spalte `Product ID (Product)`
  findet.
- **Format:** Die Dateiendung entscheidet: `.txt` (kommagetrennte Zeilen, der
  Standard), `.csv`, `.tsv`, `.json` oder `.xlsx`. Eine Excel-Datei bekommt eine
  fette Kopfzeile, die sichtbar bleibt, einen Filter auf jeder Spalte, Zahlen
  als Zahlen und Webadressen als Links.
- **Wohin:** `.sentinel/runs/<run>/<file>` (vom Lauf aus verlinkt) und die
  neueste Kopie in `.sentinel/exports/<card>/<file>`.

```yaml
- type: extract
  text: save the stock list
  options:
    locator: {strategy: css, value: '#stock'}
    columns: [Code, Title, Price]
    file: stock.csv
```

Ein Schritt schlägt fehl, wenn eine genannte Spalte fehlt oder die Tabelle keine
Zeilen hat (setzen Sie `allow_empty: true`, um das zu akzeptieren).

Ein Extract kann auch **die Felder eines Formulars** speichern: eine Zeile pro
Feld, mit Beschriftung und aktuellem Wert („speichere alle Felder des Datensatzes
als `{{product}}.record.json`“). Er liest Textfelder, Auswahllisten,
Kontrollkästchen und Schalter, und in modellgesteuerten Power-Apps-Formularen
(Dynamics 365) auch Nachschlagefelder und schreibgeschützte Werte. In einer
Kartendatei ist das `what: fields`.

### Suchergebnisse und andere wiederholte Blöcke

Suchergebnisse sind meist keine Tabelle: Jedes Ergebnis ist ein eigener Block.
Mit `what: records` sagen Sie, welcher Block ein Datensatz ist und wo der Wert
jeder Spalte darin steht. Das wird von Hand geschrieben; Claude ist nicht
beteiligt.

```yaml
- type: extract
  text: save the flats
  options:
    what: records
    locator: {strategy: css, value: '#results'}   # the element around all results
    row: article.result                            # one result
    cells:
      Site: =Demo lets                 # always this text
      Title: a.title                   # text of the first match in the result
      Link: a.title@href               # an attribute; a link comes out in full
      Id: '@data-id'                   # an attribute of the result itself
      Rent: .price || .cost | number   # first place that holds something; the number only
    file: flats.xlsx
```

Eine Liste, die beim Scrollen weitere Ergebnisse lädt, wird bis zu ihrem Ende
gescrollt, und einem `next_page`-Knopf wird wie bei einer Tabelle gefolgt.
Öffnet sich ein Pop-up über den Ergebnissen und verdeckt diesen Knopf, wird
Escape gedrückt und der Klick noch einmal versucht.

Ein Records-Extract nimmt vier weitere Optionen:

| Option | Was sie tut |
|---|---|
| `key: Id` | Die Spalte, die Ergebnisse unterscheidet. Ein Ergebnis, das erneut auftaucht, etwa als hervorgehobene Kopie, wird einmal gespeichert. Ohne Schlüssel werden Ergebnisse, die genau gleich lauten, einmal gespeichert. |
| `drop_if: {Description: 'room to rent'}` | Lässt Ergebnisse weg, deren Spalte zum Muster passt (ein regulärer Ausdruck, ohne Rücksicht auf Groß- und Kleinschreibung). |
| `at_most: {Rent: 1600}` | Lässt Ergebnisse weg, deren Spalte eine größere Zahl enthält. Ein Wert, der keine Zahl ist, kommt durch. |
| `append: true` | Ergänzt die Datei, die dieser Lauf schon gespeichert hat, für eine Karte, die mehr als einmal sucht, etwa einmal pro Datenzeile. Ein neuer Lauf beginnt eine neue Datei. Braucht `.xlsx`, `.csv`, `.tsv` oder `.json`. |

### Taste für Taste tippen

`verb: type` drückt die Tasten eines Werts eine nach der anderen, beginnend in
dem Feld, das Sie nennen. Verwenden Sie es für einen Wert, der auf mehrere
Ein-Zeichen-Felder verteilt ist, etwa einen sechsstelligen
Bestätigungscode: Die Seite springt nach jeder Taste ins nächste Feld, was ein
normales `fill` nicht auslöst.

```yaml
- type: action
  text: type the code {{code}} into the code boxes
  options:
    verb: type
    locator: {strategy: css, value: '#otp-box-0'}
    value: '{{code}}'
```

<a id="actions-on-the-browser-itself"></a>

### Aktionen am Browser selbst

Manche Aktionen betreffen kein Element. Sie brauchen keinen Locator und keine KI,
und der Karteneditor bietet sie unter den Details eines Schritts als **Fertige
Aktion** an:

| Optionen | Was sie tut |
|---|---|
| `verb: reload` | Lädt die Seite neu (ein weiches Neuladen, wie F5) |
| `verb: hard_reload` | Lädt sie ohne den Cache des Browsers neu (ein hartes Neuladen) |
| `verb: clear_cookies` | Vergisst jedes Cookie; mit `value: name` nur dieses eine |
| `verb: network`, `value: offline` | Ändert die Verbindung: `strong`, `medium`, `weak` oder `offline` |
| `verb: scroll_to`, `value: bottom` | Scrollt an den Anfang (`top`) oder das Ende (`bottom`) der Seite; mit einem Locator zu diesem Element |
| `verb: wait`, `value: 5` | Wartet so viele Sekunden |
| `verb: set_cookie`, `set_storage`, `set_session_storage`, `set_header` | Gibt dem Browser einen Wert, den ein API-Schritt behalten hat: siehe [API-Karten](api-cards.md#one-card-on-the-api-and-in-the-browser) |

### Warten

- **Implizites Warten.** Jeder Schritt wartet auf sein Element, und jede
  Prüfung wartet, bis sie zutrifft, höchstens bis zur Schrittzeit:
  `[tool.sentinel.browser] timeout_ms` (10 Sekunden) oder das eigene
  `session: {wait: 30}` einer Karte in Sekunden.
- **Explizites Warten.** Ein Schritt kann seine eigene Zeit haben: `timeout: 60`
  am Schritt, in Sekunden. Verwenden Sie es für den einen langsamen Schritt oder
  damit eine Prüfung früher aufgibt. Es kompiliert keinen Schritt neu.
- **Warten bis.** Eine Aktion, die wartet, bis ein Element `visible`,
  `hidden`, `enabled` oder `disabled` ist:

  ```yaml
  - type: action
    text: wait until the spinner is gone
    timeout: 45
    options:
      verb: wait_until
      value: hidden
      locator: {strategy: css, value: .spinner}
  ```

  Um auf einen Text, eine Anzahl Zeilen oder eine Adresse zu warten, nehmen Sie
  einen Assert-Schritt: Er wartet ohnehin, bis er zutrifft.
- **Festes Warten.** `verb: wait` pausiert eine Anzahl Sekunden. Ziehen Sie die
  anderen vor: Ein festes Warten ist entweder zu kurz oder verschwendet Zeit.

### Schritte, die vielleicht nichts zu tun haben

Eine von Hand geschriebene Aktion kann mit `optional: true` markiert werden. Ist
ihr Element nach fünf Sekunden nicht auf der Seite, entfällt der Schritt und der
Lauf geht weiter. Verwenden Sie es für Dinge, die nur manchmal erscheinen, etwa
eine Cookie-Abfrage:

```yaml
- type: action
  text: choose Reject all if the cookie question shows
  options:
    verb: click
    locator: {strategy: css, value: '#reject-all'}
    optional: true
```

### Arbeit überspringen, die schon erledigt ist

Eine von Hand geschriebene Prüfung kann mit `skip_rest: true` markiert werden.
Sie fragt dann, ob die Arbeit dieser Zeile schon erledigt ist. Trifft die
Prüfung innerhalb von fünf Sekunden zu, werden die Schritte danach für diese
Zeile übersprungen, und die Zeile zählt als übersprungen, nicht als
fehlgeschlagen; die Karte besteht trotzdem. Trifft sie nicht zu, geht der Lauf
weiter. Verwenden Sie es in Karten, die Daten anlegen, damit ein zweiter Lauf in
Ruhe lässt, was der erste angelegt hat:

```yaml
- type: assert
  text: skip the row when the list already has product {{product}}
  options:
    check: visible
    locator: {strategy: css, value: '[role="row"]:has-text("{{product}}")'}
    skip_rest: true
```

Lassen Sie die Prüfung nach der Sache selbst suchen, nicht nach einem Zeichen,
dass sie fehlt. Eine Seite, die langsam oder kaputt ist, geht dann zum nächsten
Schritt weiter und schlägt dort fehl, statt für erledigte Arbeit gehalten zu
werden. Die Kartenseite und die Laufseite sagen, wie viele Zeilen übersprungen
wurden, und „Die beim letzten Mal fehlgeschlagenen Zeilen ausführen“ lässt sie
weg.

## Selbstheilung

Wenn ein primärer Locator nicht mehr passt, werden die Ausweichlösungen probiert,
und der Schritt wird als *geheilt* gemeldet, statt stillschweigend zu bestehen.
Keine KI ist beteiligt: Das Element ist auf der Seite, also erarbeitet Sentinel
einen frischen Satz Locators dafür und speichert ihn als **vorgeschlagene**
Änderung. Die Karte wird nicht angefasst.

Vorgeschlagene Änderungen werden auf der Seite **Locators** (und von
`uv run sentinel locators`) als Diff aufgeführt: hinzugefügte, behaltene und
entfernte Locators, dazu was sich am Element selbst geändert hat, etwa sein
Text oder seine ID. **Freigeben** schreibt die neuen Locators in die Karte;
**Ablehnen** behält die alten, und dieselbe Änderung wird nicht noch einmal
vorgeschlagen.

```bash
uv run sentinel locators                # what is waiting
uv run sentinel locators approve 3      # or: approve all
uv run sentinel locators reject 3
```

Jede Version jedes Elements wird in `.sentinel/locators.db` aufbewahrt, einem
kleinen Dokumentenspeicher: die Seite (Origin und Pfad), das Element (Tag, Text,
ID, Test-ID, Klassen und so weiter) und seine gereihten Locators. Die
Kartendatei bleibt die Quelle der Wahrheit für Wiedergaben, CI und Teammitglieder
brauchen also nichts als die Karten.

Ist jeder Locator tot, schlägt der Schritt fehl; mit `--sentinel-heal` findet
Claude das Element erneut, der Schritt wird wiederholt und als **Prüfen**
markiert, bis jemand den neuen Locator freigibt.

## Zwei Systeme vergleichen

Um zu prüfen, dass ein System dieselben Daten hat wie ein anderes, und es dort
anzugleichen, wo es das nicht tut:

1. **Beide lesen.** Legen Sie zwei freie Karten mit denselben Datenzeilen an,
   eine pro System, die einen Datensatz öffnen und seine Felder als
   `{{product}}.<form>.json` speichern. Eine Zeile, deren Datensatz nicht
   existiert, schlägt fehl.
2. **Vergleichen.** `uv run sentinel compare <trusted-card> <other-card>`
   vergleicht die gleichnamigen Dateien und gibt aus, welche Felder abweichen und
   welche Datensätze dem anderen System fehlen. Es schreibt `differences.csv`,
   und unter `by-field` eine kleine Tabelle pro Feld mit den Spalten `product`,
   `value` (was das vertrauenswürdige System hat) und `current`.
   `--ignore "Created On" Owner` lässt Felder weg.
3. **Anwenden.** Legen Sie für jedes Feld, das korrigiert werden soll, eine Karte
   an, die es setzt, mit `{{product}}` und `{{value}}` in ihrer Beschreibung, und
   importieren Sie die Tabelle dieses Felds als ihre Datenzeilen. Nichts wird
   geändert, bevor Sie eine solche Karte ausführen, die Unterschiede lassen sich
   also zuerst prüfen.

Der Vergleich ist reines Lesen von Dateien: kein Browser, keine KI.
