# Lokalisierung

Teil der [Dokumentation von Sentinel auf Deutsch](README.md).

Eine Karte kann einmal pro Sprache laufen, mit jeder Seite in jeder Sprache
geprüft. Das funktioniert wie die Barrierefreiheitsprüfungen: kein Schritt
dafür, keine KI. Schalten Sie in den Karteneinstellungen **Lokalisierung
prüfen** ein, oder schreiben Sie es in die Kartendatei:

```yaml
localization:
  languages:            # the first one is what the others are compared with
    - code: en-GB       # how browsers know the language; sets dates and numbers
      key: en           # what the app itself calls it (default: the code)
    - code: de-DE
      key: de
    - code: fr-FR
      key: fr
  switch: storage       # browser (default), storage, cookie or query
  name: i18nextLng      # the storage key, cookie or query parameter
  quoted: false         # storage only. true: the value is kept in quotes ("de")
  check: [untranslated, content, format]   # default: all three
  report_only: false    # true: list the problems, never fail
  ignore: [Acme]        # texts that need no translation
```

Jede Sprache läuft in einem frischen Browser, dessen eigene Sprache der Code
ist, also bleibt nichts von der Sprache davor übrig. Zusätzlich sagt `switch`,
wo die App ihre Sprache aufbewahrt:

- `storage`: ein Wert im localStorage des Browsers, dort abgelegt, bevor ein
  Skript einer Seite läuft. Manche Apps bewahren ihn als JSON-Text in
  Anführungszeichen auf (`"de_DE"`) und ignorieren einen Wert ohne sie: Setzen
  Sie für diese `quoted: true`.
- `cookie`: ein Cookie für die Website jedes Navigieren-Schritts, gesetzt,
  bevor die Seite angefragt wird. Eine Website, die ihre Sprache auf dem Server
  wählt, wie Django mit `django_language`, braucht es schon bei der allerersten
  Anfrage.
- `query`: ein Parameter, der an die Adresse jedes Navigieren-Schritts angehängt
  wird.

Ein Schritt kann auch `{{language}}` (den Code) und `{{language_key}}` (den
Namen der App dafür) verwenden, etwa um die Sprache in einem Menü zu wählen.

In der Web-App werden die Sprachen aus einer Liste hinzugefügt
(`sentinel/languages.py`), oder indem man einen anderen Code eintippt, den ein
Browser kennt. **Format des Werts** schreibt den Wert der App für alle auf eine
Weise (`de_DE`, `de` oder `de-DE`), und ein einzelner Wert kann in seinem Feld
korrigiert werden. Die erste Sprache der Liste ist die Referenz.

Eine Prüfung, deren erwarteter Text Formulierung ist, etwa `the page says Sign in to your
account`, ist in der ersten Sprache geschrieben. In den anderen Sprachen
verlangt eine Prüfung des Texts eines Elements, jedes Texts in einer Liste oder
des Seitentitels nur, dass es Text gibt, und ihr Ergebnis sagt, was sie las.
Werte, Anzahlen, Attribute, Adressen, Codes und Texte aus einer Datenzeile
werden wie immer verglichen. Um die Formulierung auch in einer Sprache zu
vergleichen, geben Sie dem Schritt diesen Text:

```yaml
- type: assert
  text: the page says Sign in to your account
  options:
    check: text
    expected: Sign in to your account
    expected_in:          # by language code; "de" stands for every German
      de: Melden Sie sich bei Ihrem Konto an
      es: Inicia sesión en tu cuenta
    locator: {strategy: css, value: h1}
```

Markieren Sie solche Formulierungsprüfungen mit `soft: true`, damit ein falscher
Text in einer Sprache die Prüfungen danach nicht überspringt.

Ein Schritt, der sein Element über die Formulierung findet (eine Rolle mit
Namen, ein Label, ein Text), kann es in einer anderen Sprache nicht finden:
Solche Schritte brauchen einen Locator, der nicht von der Sprache abhängt, etwa
eine Test-ID.

Nach jedem bestandenen Schritt werden die Texte der Seite gelesen: sichtbarer
Text, und die Platzhalter, Tooltips, Bildbeschreibungen und Screenreader-Labels,
die in Attributen stehen. Drei Stufen von Problemen werden gemeldet:

| Stufe | Regel | Was sie findet |
|---|---|---|
| `untranslated` | `same-as-source` | einen Text, der genauso lautet wie in der ersten Sprache |
| | `translation-key` | einen Schlüssel, der statt eines Texts gezeigt wird: `order.state.label`, `LOGIN_TITLE` |
| `content` | `placeholder` | einen Platzhalter, der nicht gefüllt wurde: `{{name}}`, `{0}`, `%s` |
| | `broken-characters` | falsche Textkodierung: `GrÃ¶ÃŸe`, `�` |
| | `html-as-text` | `&amp;` oder `<b>` als Text gezeigt |
| | `cut-off` | eine Schaltfläche, ein Link, Label, eine Überschrift oder ein Spaltentitel, der nicht passt |
| | `page-language` | das Attribut `lang` der Seite nennt eine andere Sprache |
| `format` | `date-format` | ein Datum in Ziffern mit falschem Trennzeichen oder falscher Reihenfolge |
| | `time-format` | AM oder PM, wo die 24-Stunden-Uhr verwendet wird |
| | `number-format` | das falsche Dezimal- oder Tausendertrennzeichen |

Wie eine Sprache Datum und Zahlen schreibt, wird beim Browser erfragt (`Intl`,
das die Daten von Unicode CLDR trägt), nicht hier in einer Tabelle gehalten.

- Jedes Problem wird einmal pro Sprache gemeldet. In Berichten erscheinen die
  Prüfungen unter einer Überschrift je Sprache, neben dem Schritt, nach dem sie
  kamen.
- Text in Tabellenzellen zählt als Daten und wird nicht mit der ersten Sprache
  verglichen. Mit `translate="no"` markierte Elemente bleiben ganz außen vor.
- Symbole, die eine Symbolschrift zeichnet (Material Symbols, Font Awesome),
  sind als ihr Name geschrieben, etwa `expand_more`: Sie bleiben außen vor. Ein
  nur für Screenreader gehaltenes Label wird gelesen, aber nie als abgeschnitten
  gemeldet.
- Ein Text, der nur aus `ignore`-Begriffen, Zahlen, Adressen oder Wörtern unter
  drei Buchstaben besteht, ist nie „nicht übersetzt".
- Eine Zahl, die sich auf zwei Arten lesen lässt (`1.234`), und die
  internationale Datumsform (`2026-03-07`) werden nie gemeldet.
- Die Prüfung findet fehlenden und kaputten Text. Sie kann nicht beurteilen, ob
  eine Übersetzung gut ist.
- Mit eingeschalteter Videoaufnahme ist das behaltene Video das der letzten
  Sprache.

`cards/localization-demo.card.yaml` läuft gegen eine Demo-Seite, deren deutsche
Fassung einen Fehler jeder Art hat.

## Eine Seite, ohne Karte

**Lokalisierung**, unter **Prüfungen** im Menü, prüft eine Webseite ohne
Karte. Wählen Sie ihre **Hauptsprache**, in der die Seite geschrieben wurde,
und eine oder mehrere **Zielsprachen**. **Wo die App ihre Sprache ablegt** und
**Format des Werts** wirken wie in den Einstellungen einer Karte.
**Seite prüfen** öffnet die Seite in der Hauptsprache und dann in jeder
Zielsprache, jede in einem frischen Browser, und listet die Probleme Sprache
für Sprache auf. **Als Karte behalten** speichert die Prüfung als Karte mit
diesen Sprachen, um sie erneut oder in der CI auszuführen.
