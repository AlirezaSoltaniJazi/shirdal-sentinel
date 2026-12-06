# Barrierefreiheit

Teil der [Dokumentation von Sentinel auf Deutsch](README.md).

Die Barrierefreiheit wird mit [axe-core](https://github.com/dequelabs/axe-core)
geprüft, das in der Seite läuft und keine KI braucht.

## Stufen

WCAG hat drei Stufen, und jede schließt die darunter ein: **A** (das Minimum),
**AA** (was die meisten Gesetze und Verträge verlangen) und **AAA** (die
strengste). Es hat auch Versionen, von denen jede die Regeln der vorigen behält.
Jede Kombination kann gewählt werden:

| | A | AA | AAA |
|---|---|---|---|
| WCAG 2.0 | `wcag2a` | `wcag2aa` | `wcag2aaa` |
| WCAG 2.1 | `wcag21a` | `wcag21aa` (Standard) | `wcag21aaa` |
| WCAG 2.2 | `wcag22a` | `wcag22aa` | `wcag22aaa` |

`best-practice` führt die Ratschläge von axe-core aus, die nicht zu WCAG
gehören.

Eine Prüfung findet nur, was ein Werkzeug finden kann. axe-core 4.12, die heute
mitgelieferte Version, hat etwa 60 Regeln für Stufe A, 7 für AA und 3 für AAA,
also deckt eine bestandene AAA-Prüfung einen kleinen Teil dessen ab, was AAA
verlangt. Es hat keine eigenen Regeln für 2.2 A, dessen Prüfung daher dieselbe
ist wie 2.1 A.

## Ein Barrierefreiheit-Schritt

Ein Barrierefreiheit-Schritt prüft die Seite an dieser Stelle der Karte. Die
Formulierung legt den Standard und die Schwere fest, ab der der Schritt
fehlschlägt (`minor`, `moderate`, `serious`, `critical`):
`page meets WCAG 2.2 AAA`, `no serious accessibility
problems`. Eine fehlende Version bedeutet 2.1 und eine fehlende Stufe AA. In
der Web-App haben die **Details** des Schritts eine Auswahl für den Standard und
eine dafür, was fehlschlägt. Optionen geben feinere Kontrolle:

```yaml
- type: accessibility
  text: the checkout form is accessible
  options:
    standard: wcag22aa
    fail_on: serious
    scope: "#checkout"
    disabled_rules: [color-contrast]
```

## Prüfen, während die Karte läuft

Eine Karte kann auch jeden Lauf die Seiten prüfen lassen, die er besucht, ohne
Schritt dafür. Schalten Sie in den Karteneinstellungen **Barrierefreiheit
prüfen, während die Karte läuft** ein, oder schreiben Sie es in die Kartendatei:

```yaml
accessibility:
  standard: wcag21aa      # any standard from the table above
  fail_on: serious        # default: minor, so any problem fails the card
  report_only: false      # true: list the problems, never fail
  scan: pages             # pages: each new page or screen. steps: also after
                          # every step that acts, which finds dialogs and is slower
```

- Eine Seite gilt als neu, wenn sich ihre Adresse, ihr Titel oder ihre
  Überschriften geändert haben. Das wird nach jedem Schritt angesehen, weil die
  nächste Seite oft einen Moment nach dem Klick kommt, während eine Prüfung
  schon auf sie wartet.
- Ein Problem lässt die Karte fehlschlagen, aber ihre Schritte laufen trotzdem
  bis zum Ende.
- Jedes Problem (eine Regel, verletzt von einem Element) wird einmal pro Lauf
  gemeldet, auch wenn seine Seite für jede Datenzeile erneut geöffnet wird.
- In Berichten erscheinen die Prüfungen neben dem Schritt, nach dem sie kamen,
  mit einem Pluszeichen markiert, und zählen im Dashboard wie jeder
  Barrierefreiheit-Schritt.
- Die Prüfungen laufen, wenn Schritte wiedergegeben werden, nicht während
  Claude die Schritte einer freien Karte ausarbeitet.

Um mit einer beliebigen Karte zu prüfen, ohne sie zu ändern:

```bash
uv run sentinel run my-card --accessibility wcag22aa
uv run pytest cards --sentinel-accessibility wcag21aaa
```

Jeder Verstoß wird mit seiner Schwere, den betroffenen Elementen und einem Link
zur Behebung gemeldet.

## Eine Seite, ohne Karte

**Barrierefreiheit**, unter **Prüfungen** im Menü, scannt eine Webseite ohne
Karte. Tippen Sie ihre Adresse ein, wählen Sie die **Browsersitzung** (eine
saubere oder ein gespeichertes Profil, um eine Seite hinter einer Anmeldung zu
erreichen) und den **Standard und Stufe** und drücken Sie **Seite prüfen**.
Die Seite öffnet sich in dem Browser, in dem eine Karte läuft, unsichtbar,
außer wenn **Sein Fenster zeigen** an ist, und ihre Probleme werden wie im
Bericht eines Laufs aufgelistet. **Als Karte behalten** speichert die Prüfung
als Karte mit einem Navigieren-Schritt und eingeschaltetem Scan, um sie erneut
oder in der CI auszuführen.

## Die Web-App selbst

Die eigenen Seiten von Sentinel werden an dem gemessen, was es bei anderen
Websites prüft. Ein Test prüft jede Seite mit derselben Prüfung, die eine Karte
verwendet, für WCAG 2.2 auf den Stufen A und AA und für das, was die Prüfung
bewährte Praxis nennt, mit der hellen und der dunklen Seite des Designs, und
erwartet, dass sie nichts findet.

- **Tastatur.** Jede Seite lässt sich ohne Maus bedienen. Der erste Druck auf
  Tab zeigt **Zum Inhalt springen**, das an der oberen Leiste und dem Menü
  vorbeispringt. Was den Fokus hat, hat einen Ring darum. Eine Karte und ein
  Lauf öffnen sich über ihren Namen, der ein Link ist; eine Zeile des
  Netzwerklogs öffnet sich über ihren Pfad.
- **Der Inspector.** Das Bild einer Seite oder eines Bildschirms braucht einen
  Zeiger. **Alle Elemente** darunter listet dieselben Elemente, und jede Zeile
  wird mit Tab erreicht und mit Enter gewählt.
- **Screenreader.** Eine Seite nennt ihre Sprache, hat eine Hauptüberschrift,
  und jede Schaltfläche, die nur ein Symbol zeigt, hat einen Namen.
- **Farbe.** Schrift hält auf jedem Design einen Kontrast von 4,5 zu 1 oder
  mehr, und ein Ergebnis wird durch ein Symbol und ein Wort ebenso wie durch
  eine Farbe mitgeteilt. **Einstellungen › Darstellung** hat Farben für
  farbenblinde Menschen: siehe [Einstellungen](settings.md#appearance).
- **Bewegung.** Ein Browser, der um weniger Bewegung bittet, bekommt Seiten,
  die nicht einblenden oder sich bewegen.

Eine Prüfung kann nicht alles beurteilen: Ob ein Name Sinn ergibt oder ob die
Reihenfolge der Tab-Taste der Bedeutung einer Seite folgt, braucht einen
Menschen.
