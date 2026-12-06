# Geheimnisse, Variablen und Testdaten

Teil der [Sentinel-Dokumentation auf Deutsch](README.md).

<a id="secrets-and-variables"></a>

## Geheimnisse und Variablen

Was von einer Umgebung zur nächsten anders ist, gehört nicht in eine
Kartendatei: die Adresse der App, ein Konto, ein Passwort. Eine Karte nennt
diese Dinge, sagt, aus welchem Schlüssel jedes gelesen wird, und sonst nichts:

```yaml
name: Shop sign in
variables:
  address: SHOP_URL         # {{address}} in a step; shown in reports
secrets:
  password: SHOP_PASSWORD   # {{password}} in a step; shown as dots
steps:
  - type: navigate
    text: open {{address}}
    options: {url: "{{address}}"}
  - type: action
    text: type {{password}} into Password
```

In der Web-App ist das **Karteneinstellungen › Geheimnisse und Variablen**:
ein Name, der Schlüssel, ein Schalter **Geheim**, und wo der Wert auf diesem
Rechner zu finden ist (nie der Wert selbst). Ein neuer Name ist eine Variable,
außer der Schalter ist an; er schaltet sich bei einem Namen wie `password` oder
`API_KEY` selbst ein. Dasselbe gilt für eine neue Variable unter Testdaten.

### Eine Karte, mehrere Umgebungen

Dieselbe Karte läuft gegen jede Umgebung. Jede Umgebung gibt denselben
Schlüsseln ihre eigenen Werte, und ein Lauf liest die Umgebung, die gerade
benutzt wird. Die obere Leiste der Web-App zeigt diese Umgebung und wechselt
sie; auf der Kommandozeile ist es `--env`:

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

Ein Wert kann an drei Stellen angegeben werden. In `.env` und in der Shell
gehört ein Schlüssel mit dem Präfix einer Umgebung nur zu dieser Umgebung. Das
Präfix ist der Name der Umgebung in Großbuchstaben, mit `_` für alles, was
kein Buchstabe und keine Ziffer ist, und zwei `_` danach: `UAT__` für UAT,
`PRE_PROD__` für Pre-prod.

```bash
# .env
SHOP_PASSWORD=...                              # the same in every environment
STAGING__SHOP_URL=https://staging.example.org  # in Staging only
UAT__SHOP_URL=https://uat.example.org          # in UAT only
```

Die erste dieser Stellen, die einen Wert hat, gewinnt:

| Reihenfolge | Wo | Gut für |
|---|---|---|
| 1 | Die Shell: `UAT__SHOP_URL`, dann `SHOP_URL` | CI, und einen Lauf mit einem anderen Wert |
| 2 | `.env` mit dem Präfix: `UAT__SHOP_URL` | Werte pro Umgebung, in einer Datei. Git ignoriert die Datei. |
| 3 | **Testdaten › Variablen**, die benutzte Umgebung: Ihr eigener Wert, dann der dauerhafte | Werte, die in der Web-App liegen |
| 4 | `.env` ohne Präfix: `SHOP_URL` | Was in jeder Umgebung gleich ist |

Die Shell schlägt also Dateien und die Web-App, und ein Wert für eine Umgebung
schlägt einen Wert für alle. Jeder Lauf hält seine Umgebung fest: die Seite des
Laufs und der Bericht im Terminal sagen, wo er lief.

- Der Wert wird erst in dem Moment in einen Schritt eingesetzt, in dem der
  Schritt ausgeführt wird. Er wird nie in der Karte gespeichert, und Claude
  bekommt ihn nie: ein Schritt wird mit `{{password}}` darin kompiliert, und
  jeder Wert wird aus dem entfernt, was Claude gefragt wird.
- Schritttexte, Meldungen, das Terminal, die Ereignisdatei und der Verlauf der
  Läufe zeigen an seiner Stelle `••••••`.
- Eine Karte, deren Geheimnis keinen Wert hat, startet nicht: der Lauf
  scheitert sofort und nennt die Variable.
- Eine Variable wird gezeigt, wie sie ist. Ein Geheimnis wird verborgen, und
  ebenso eine Variable, die Testdaten als Geheimnis markiert, egal wie die
  Karte sie nennt.
- `uv run sentinel check` meldet eine Karte, deren Datenzeilen noch eine Spalte
  mit dem Namen eines Geheimnisses oder einer Variable haben, und warnt vor
  einer, die kein Schritt benutzt.
- Screenshots und Videos zeigen, was die Seite zeigt. Ein Passwortfeld zeigt
  Punkte; ein Geheimnis, das in ein gewöhnliches Feld getippt wird, ist darin
  zu lesen.

### Variablen pro Umgebung

**Testdaten › Variablen** hält Werte in der Web-App, einen Satz pro Umgebung.
Wählen Sie eine Umgebung aus der Liste oder tippen Sie einen eigenen Namen.

Die Liste ist eine Einstellung. Sie beginnt mit 21 üblichen Umgebungen:
Development, Integration, QA, Regression, Staging, UAT, Acceptance,
Validation, Pre-prod, Release Candidate, Training, Demo, Sandbox, Performance,
Chaos, Security, Beta, Canary, Blue / Green, Mirror / Shadow und Production.
Jeder Name ist eine eigene Umgebung; keiner steht für einen anderen. Ändern
Sie die Liste zu den Umgebungen Ihres Projekts unter
**Einstellungen › Umgebungen**, oder in `pyproject.toml`, das dann das ganze
Team teilt:

```toml
[tool.sentinel.variables]
environments = ["Development", "UAT", "Validation", "Production"]
```

Die Liste sagt nur, was angeboten wird. Umgebungen, die schon hinzugefügt
wurden, und ihre Variablen ändert sie nicht.

**Persönliche und dauerhafte Variablen.** Eine Variable ist persönlich, bis
Sie sie dauerhaft machen, genau wie eine Karte.

| | Gespeichert in | Eingecheckt | Wer sie hat |
|---|---|---|---|
| Persönliche Variable (Standard) | `.sentinel/variables.json` | Nein | Sie |
| Dauerhafte Variable | `cards/variables.yaml` | Ja | Alle mit dem Projekt |

Schalten Sie **Dauerhaft** für das ein, was das ganze Team braucht und sehen
darf, etwa die Adresse jeder Umgebung. Ein Geheimnis kann nie dauerhaft sein:
es stünde in einer Datei, die eingecheckt wird. Ihr eigener Wert mit demselben
Namen nimmt auf Ihrem Rechner den Platz eines dauerhaften ein, ohne ihn für
jemand anderen zu ändern.

**Import und Export.** Der Reiter Variablen importiert eine CSV-Datei und
exportiert eine, sodass ein Satz Variablen an eine Kollegin oder einen
Kollegen weitergegeben oder als Ausgangspunkt behalten werden kann. Die Spalten
sind `environment`, `name`, `value`, `secret` und `permanent`; die letzten
beiden können fehlen:

```csv
environment,name,value,secret,permanent
Staging,SHOP_URL,https://staging.example.org,no,yes
Staging,SHOP_PASSWORD,change-me,yes,no
```

Ein Import fügt neue Umgebungen hinzu, ersetzt eine Variable mit demselben
Namen und sagt, welche Zeilen er ausgelassen hat und warum. Eine Zeile, die
unter `secret` weder yes noch no sagt, ist nur ein Geheimnis, wenn ihr Name das
sagt, etwa `SHOP_PASSWORD`. Ein Export lässt die Werte von Geheimnissen leer,
außer Sie verlangen sie; eine Datei mit ihnen enthält jedes Passwort im
Klartext. **Beispieldatei** lädt eine kleine Datei in diesem Aufbau herunter.

Eine Umgebung ist die Standardumgebung: Läufe lesen sie. Eine andere kann für
einen Lauf genannt werden:

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

Jede Variable hat einen Namen, einen Wert und einen Schalter **Geheim**. Ein
Geheimnis wird verschlüsselt gespeichert (Fernet: AES mit einem HMAC), wird nie
wieder gezeigt und ist in Läufen verborgen. Eine Variable, die kein Geheimnis
ist, etwa eine Adresse, wird gezeigt, wie sie ist.

Persönliche Variablen werden in `.sentinel/variables.json` gespeichert, das
Git ignoriert, sodass sie auf Ihrem Rechner bleiben. Der Schlüssel, der die
Geheimnisse öffnet, liegt in `~/.sentinel/keys/`, außerhalb des Projekts: eine
Kopie des Projektordners trägt ihn nicht mit, und ohne ihn muss ein Geheimnis
neu gespeichert werden. `SENTINEL_KEY` kann den Schlüssel statt der Datei
enthalten. In CI setzen Sie Umgebungsvariablen mit denselben Namen: sie
gewinnen gegen das, was in der Web-App gespeichert ist.

## Testdaten

Die Seite **Testdaten** hat zwei Reiter. **Variablen** hält Werte pro
Umgebung: siehe „Geheimnisse und Variablen". **Erfundene Person** erfindet eine
Person zum Ausfüllen von Formularen: Vor- und Nachname, Telefonnummer (mit und
ohne Landesvorwahl), Adresse, Stadt, Postleitzahl, Region, E-Mail-Adresse,
Geburtsdatum, eine UUID und eine Zufallszahl mit wählbarer Länge, jeweils mit
einem Kopieren-Knopf. Namen und Adressen kommen aus der Bibliothek Faker und
sehen aus wie im gewählten Land; 35 Länder werden angeboten, die, für die
Faker eigene Adressen und Telefonnummern hat. E-Mail-Adressen benutzen
`example.com`, eine für Beispiele reservierte Domain, außer Sie geben eine
eigene an. Telefonnummern folgen dem Muster des Landes, werden aber nicht
gegen einen echten Nummernplan geprüft.
