# Lasttests

Teil der [Sentinel-Dokumentation auf Deutsch](README.md).

Ein Lasttest führt eine [API-Karte](api-cards.md) mit vielen virtuellen
Benutzern gleichzeitig aus und misst, wie gut der Server das aushält: wie
schnell er antwortet, wie oft er scheitert und wie viele Anfragen pro Sekunde
er schafft. Die Schwellenwerte der Karte sagen, was gut genug ist. Ein Lauf
besteht oder scheitert also wie jeder andere Test, auf Ihrem Computer oder in
der CI.

```bash
uv run sentinel load record-shop-api-load
```

```
PASSED  Example: Record shop API, load test  (load, up to 5 users, 25 s, ran to the end)
Requests: 412  failed: 0 (0%)  rate: 16.48/s
Times: avg 6 ms  p50 5 ms  p95 10 ms  p99 16 ms  max 31 ms

Request                      count  errors   rps   p50    p90    p95    p99    max
---------------------------  -----  ------  ----  ----  -----  -----  -----  -----
POST /api/login                137      0%  5.48  7 ms  14 ms  16 ms  18 ms  31 ms
GET /api/records?genre=Jazz    138      0%  5.52  5 ms   7 ms   8 ms  12 ms  20 ms
GET /api/me                    137      0%  5.48  5 ms   6 ms   8 ms   8 ms  14 ms

Thresholds:
  ok   p95: 10 ms (limit 500 ms)
  ok   errors: 0% (limit 1%)
  ok   p95 of POST /api/login: 16 ms (limit 800 ms)
```

## Wie ein virtueller Benutzer eine Karte ausführt

Jeder virtuelle Benutzer ist ein eigener Client. Er führt die Schritte der
Karte vom ersten bis zum letzten aus, macht dann für die Denkzeit Pause und
beginnt von vorn, bis der Lauf endet:

- Er hat seine eigene Sitzung. Cookies, die ein Server setzt, bleiben also bei
  diesem Benutzer.
- Er hält seine Verbindung zum Server zwischen den Anfragen offen, wie es ein
  Browser oder eine App tut. Nur seine erste Anfrage braucht also die Zeit für
  den Verbindungsaufbau. Schließt der Server die Verbindung, öffnet die nächste
  Anfrage eine neue. Eine Anfrage, die verloren ging, weil der Server die
  Verbindung gerade bei ihrem Eintreffen schloss, wird noch einmal gesendet,
  wenn das gefahrlos ist (`GET`, `HEAD`, `PUT`, `DELETE`, `OPTIONS`), und der
  Bericht sagt, wie viele es waren; jede andere zählt als fehlgeschlagen. Ein
  einfacher Lauf der Karte öffnet für jede Anfrage eine Verbindung.
- Ein mit `save` behaltener Wert wird von den Schritten danach benutzt, wie in
  einem einzelnen Lauf. Jeder Durchgang beginnt, ohne dass etwas behalten ist.
- Eine Prüfung einer Antwort, die scheitert, lässt die Anfrage davor als
  fehlgeschlagen gelten. Eine harte Prüfung beendet den Durchgang des
  Benutzers; bei einer weichen geht er weiter.
- Die Datenzeilen werden unter den Benutzern aufgeteilt, eine Zeile pro
  Durchgang.

Nur Anfragen, Prüfungen einer Antwort und Aktionen `wait` können Teil eines
Lastlaufs sein: Kein Browser öffnet sich und keine KI wird benutzt. Ein
Lastlauf sendet weit mehr Anfragen als ein einzelner Lauf. Eine Karte, die
Daten ändert, etwa eine, die Bestellungen aufgibt, ändert sie also viele Male.

## Die Lasteinstellungen einer Karte

Der Teil `load:` einer Karte sagt, wie sie unter Last ausgeführt wird. Auch
ohne ihn kann jede API-Karte mit den üblichen Einstellungen unter Last laufen,
und der Befehl kann jede davon ändern.

```yaml
name: Records under load
platform: api
start_url: https://shop.example
load:
  shape: load
  users: 50
  duration: 5m
  ramp_up: 30s
  think: 1s-3s
  thresholds: {p95: 800ms, p99: 1500ms, errors: 1%, rps: 20}
  requests:
    POST /api/login: {p95: 1s}
steps:
- type: request
  text: GET /api/records
```

| Einstellung | Was sie ist | Standard |
|---|---|---|
| `shape` | Wie sich die Zahl der Benutzer während des Laufs ändert: siehe die Tabelle unten | `load` |
| `users` | Wie viele virtuelle Benutzer | `10` |
| `duration` | Wie lange die Benutzer gehalten werden: `30s`, `5m`, `1h` oder `1h30m` | so lange, wie die Form üblicherweise dauert |
| `ramp_up` | Wie lange es dauert, bis alle Benutzer gestartet sind, gleichmäßig einer nach dem anderen | `10s` |
| `ramp_down` | Wie lange es am Ende dauert, bis alle beendet sind | `0s` |
| `think` | Eine Pause zwischen den Durchgängen eines Benutzers: `1s`, oder `1s-3s` für eine zufällige | `0s` |
| `rows` | `turn` teilt die Datenzeilen der Reihe nach aus, `random` wählt für jeden Durchgang eine | `turn` |
| `thresholds` | Was der ganze Lauf einhalten muss, um zu bestehen | keine |
| `requests` | Schwellenwerte für eine einzelne Anfrage, unter ihrer Zeile, wie die Karte sie schreibt | keine |
| `max_errors` | Der Lauf stoppt nach so vielen fehlgeschlagenen Anfragen | nie |
| `stages` | Für die Form `custom`: die Teile des Laufs, einer nach dem anderen | keine |

## Formen eines Laufs

| Form | Was die Benutzer tun | Welche Frage sie beantwortet | Übliche Dauer |
|---|---|---|---|
| `smoke` | Ein Benutzer für kurze Zeit | Funktioniert die Karte überhaupt, vor einem größeren Lauf? Ein Fehler lässt ihn scheitern | 30 s |
| `load` | Hoch auf die Benutzerzahl, halten und wieder herunter | Kommt der Server mit dem Verkehr zurecht, den er erwartet? | 5 min |
| `stress` | Hoch auf die Benutzerzahl, dann auf das 1,5-, 2- und 3-Fache, dann zurück auf die Benutzerzahl | Wo bricht er ein, und erholt er sich danach? | 10 min |
| `spike` | Ein Zehntel der Benutzer, dann alle auf einmal, dann wieder ein Zehntel | Übersteht er einen plötzlichen Ansturm? | 5 min |
| `soak` | Die Benutzer über lange Zeit gehalten | Wird er über Stunden langsamer, oder hat er Lecks? | 1 h |
| `breakpoint` | Immer mehr Benutzer, bis zu `users`, bis ein Schwellenwert verletzt wird | Wie viel hält er aus? | 10 min, oder bis etwas bricht |
| `custom` | Die Phasen, die die Karte aufführt | Alles andere | die der Phasen |

Ein Stress-Lauf berichtet über jeden Teil des Laufs einzeln. So lassen sich die
Zeiten unter der stärksten Belastung mit denen vergleichen, die er hatte, als
er wieder bei der üblichen Benutzerzahl war. Ein Breakpoint-Lauf schaut einmal
pro Sekunde auf die letzten fünf Sekunden und stoppt beim ersten Schwellenwert,
den sie verletzen. Er berichtet, wie viele Benutzer dann liefen und wie viele
Anfragen pro Sekunde der Server schaffte. Er besteht, wenn bis zu `users`
nichts brach, und braucht deshalb einen Schwellenwert für Zeiten oder Fehler:
`rps` zählt nicht, während er steigt, weil er mit einem Benutzer beginnt.

In einem eigenen Lauf bringt jede Phase die Benutzer in ihrer eigenen Zeit
gleichmäßig auf ihre eigene Zahl. Eine Phase ohne Dauer springt sofort dorthin:

```yaml
load:
  shape: custom
  stages:
  - {duration: 0, users: 10}
  - {duration: 2m, users: 10}
  - {duration: 1m, users: 40}
  - {duration: 2m, users: 40}
```

## Schwellenwerte

| Schwellenwert | Was er misst | Besteht, wenn |
|---|---|---|
| `avg`, `p50`, `p90`, `p95`, `p99`, `max` | Die Zeit einer Antwort: `800ms`, `1.5s` oder eine bloße Zahl von Millisekunden | höchstens so viel |
| `errors` | Der Anteil der fehlgeschlagenen Anfragen, etwa `1%` | höchstens so viel |
| `rps` | Anfragen pro Sekunde über den ganzen Lauf | mindestens so viel |

`p95: 800ms` heißt, dass 95 von 100 Antworten innerhalb von 800 ms kamen. Eine
Anfrage schlägt fehl, wenn keine Antwort kam, wenn ihr Status nicht der ist,
den der Schritt erwartet, wenn ein Wert nicht behalten werden konnte oder wenn
eine Prüfung ihrer Antwort scheiterte.

Ohne einen Schwellenwert kann ein Lauf nicht an Geschwindigkeit oder Fehlern
scheitern, und der Bericht sagt das. Auch `sentinel check` warnt davor und
meldet einen Schwellenwert unter `requests`, der keine Anfrage der Karte nennt.

## Der Befehl

Er nimmt eine Karte oder mehrere, nach ID oder Datei, oder einen Ordner: jede
Karte darin, die Lasteinstellungen hat. Mehrere laufen nacheinander, und die
schlechteste entscheidet, wie der Befehl endet. Eine Karte im Ordner, die nicht
gelesen werden kann, stoppt den Befehl vor dem ersten Lauf. Dasselbe tun zwei
Karten mit derselben ID, denn ihre Berichte würden einander ersetzen. `Ctrl+C`
lässt die Karten nach der gerade laufenden aus.

| Option | Was sie tut |
|---|---|
| `--shape` | Diese Form statt der der Karte benutzen |
| `--users`, `--duration`, `--ramp-up`, `--think` | Eine der Lasteinstellungen der Karte für diesen Lauf ändern |
| `--env ENVIRONMENT` | Die Umgebung unter Testdaten, deren Werte die Karte liest |
| `--allow-production` | Auch dann laufen, wenn die Umgebung `Production`, `prod` oder `live` heißt |
| `--max-users N` | Die meisten Benutzer, die gleichzeitig erlaubt sind, statt der Einstellung |
| `--export FORMATS` | Den Bericht auch als `html`, `json`, `csv` oder `junit` schreiben: eines, oder mehrere mit Kommas |
| `--export-to FOLDER` | Wohin `--export` schreibt. Ohne sie: `load-report` |
| `--json FILE` | Den Bericht auch in diese Datei schreiben |
| `--compare RUN` | Scheitern, wenn der Lauf schlechter ist als ein früherer: `baseline`, die ID eines aufbewahrten Laufs, die JSON-Datei eines Berichts oder ein Ordner damit |
| `--tolerance SHARE` | Wie viel schlechter das p95 und die Rate bei `--compare` sein dürfen. Ohne sie: `20%` |
| `--set-baseline` | Die späteren Läufe der Karte mit diesem vergleichen, wenn er besteht |
| `--quiet` | Die Zeile weglassen, die während des Laufs einmal pro Sekunde ausgegeben wird |

Während des Laufs sagt jede Sekunde eine Zeile, wie weit er ist, wie viele
Benutzer laufen, wie viele Anfragen pro Sekunde beantwortet werden und wie hoch
das p95 der letzten fünf Sekunden ist. `Ctrl+C` stoppt den Lauf, und der Bericht
zeigt, was bis dahin getan wurde.

Der Befehl endet mit `0`, wenn der Lauf bestand, mit `1`, wenn er scheiterte,
und mit `2`, wenn er nicht starten konnte, etwa bei einer Karte, die in einem
Browser läuft, oder bei einem Geheimnis, das nicht gesetzt ist.

## Der Bericht

Jeder Lauf wird als Datei unter `.sentinel/load/` aufbewahrt, und der Befehl
gibt aus, wo. Er enthält:

- das Ergebnis, die Form, die meisten Benutzer, wie lange er lief und warum er
  endete;
- die Anfragen, die Fehler, die Rate und die Zeiten des ganzen Laufs;
- dasselbe für jede Anfrage der Karte;
- jeden Schwellenwert mit seiner Grenze, dem gemessenen Wert und ob er
  eingehalten wurde;
- die Fehler, nach Art und Anfrage, mit wie oft, wann zuerst und einer Meldung
  von jedem, mit verborgenen Geheimnissen wie in jedem Bericht;
- jede Sekunde des Laufs: Benutzer, Anfragen, Fehler, p50, p95 und p99;
- jeden Teil des Laufs, bei einer Form aus mehreren Teilen;
- bei einem Breakpoint-Lauf, wo die Grenze lag;
- wie ausgelastet der Computer war, der die Last sendete.

Die Benutzer laufen alle in einem Python-Prozess, der immer nur auf einem Kern
arbeitet. War dieser Kern die meiste Zeit des Laufs ausgelastet, sagt der
Bericht das: Die Zeiten zeigen dann vielleicht die Grenzen des Computers, der
die Last sendete, und nicht die des Servers. Lassen Sie von ihm aus weniger
Benutzer laufen oder fügen Sie eine Denkzeit hinzu. Gingen ihm die Verbindungen
aus, sodass manche Anfragen ihn nie verließen, werden diese Fehler gesondert
genannt, und der Bericht sagt es: Lassen Sie weniger Benutzer laufen oder
erlauben Sie ihm, mehr Dateien gleichzeitig zu öffnen (`ulimit -n`).

## Läufe im Lauf der Zeit

Die Seite **Performance** der Web-App listet jeden aufbewahrten Lastlauf auf:
aus der Web-App, aus dem Befehl und Berichte, die mit **Einen Bericht
importieren** hereingeholt wurden, etwa die JSON-Datei eines CI-Jobs. Filtern
Sie sie nach Karte, Form, Umgebung und Ergebnis. Für eine einzelne Karte
zeichnet sie, wie sich das p95, die Fehler und die Rate von Lauf zu Lauf
entwickelt haben, jeweils mit ihrem Schwellenwert.

**Aufzubewahrende Läufe** in den Einstellungen gilt auch für Lastläufe: Nach
einem Lauf werden die älteren Berichte über diese Zahl hinaus entfernt. Eine
Baseline bleibt.

## Ist er langsamer als vorher?

Ein Schwellenwert sagt, was gut genug ist. Um zu bemerken, dass der Server
langsamer wurde, obwohl er noch gut genug ist, vergleichen Sie einen Lauf mit
einem früheren:

```bash
uv run sentinel load record-shop-api-load --set-baseline
uv run sentinel load record-shop-api-load --compare baseline
```

Der erste Befehl macht seinen Lauf zur Baseline der Karte, wenn er besteht. In
der Web-App tut **Zur Baseline machen** auf einem Bericht dasselbe. Der zweite
scheitert, wenn sein Lauf schlechter ist als die Baseline:

| Kennzahl | Schlechter, wenn |
|---|---|
| Das p95, des ganzen Laufs und jeder Anfrage | es um mehr als 20 % länger ist, und um mindestens 10 ms |
| Die Anfragen pro Sekunde | es mehr als 20 % weniger sind |
| Die Fehler | ihr Anteil um mehr als 1 Prozentpunkt höher ist |
| Die meisten Benutzer, bei zwei `breakpoint`-Läufen | es mehr als 20 % weniger sind. Sonst entscheidet dann nichts |

Auch ein `breakpoint`-Lauf, der einen Schwellenwert verletzt hat, kann die
Baseline sein. Verglichen mit einem anderen solchen Lauf scheitert er nur, wenn
der Server weniger Benutzer verkraftet hat als vorher.

`--tolerance 10%` ändert die 20 %. Die anderen Zeiten werden daneben gezeigt
und entscheiden nicht. Auch zwei Läufe mit anderer Form, Umgebung oder
Benutzerzahl können verglichen werden, und der Bericht sagt, dass sie nicht
gleichartig sind.

In der Web-App stellt **Vergleichen mit** auf einem Bericht zwei beliebige Läufe
einer Karte nebeneinander und zeichnet ihre Diagramme übereinander.

Ein CI-Job startet ohne die Läufe des vorigen. Bewahren Sie den Bericht eines
guten Laufs im Repository auf und vergleichen Sie damit. Bei einem Ordner wird
jede Karte mit der Datei verglichen, die nach ihr benannt ist:

```bash
uv run sentinel load cards --quiet --export json --export-to load-baseline
uv run sentinel load cards --quiet --compare load-baseline
```

Erstellen Sie ihn auf der gleichen Art von Computer, die damit vergleicht: Ein
Laptop und ein CI-Runner senden nicht die gleiche Last.

## Grenzen, die einen Lauf sicher halten

- Ein Lauf lehnt eine Umgebung namens `Production`, `prod` oder `live` ab, außer
  `--allow-production` sagt, dass sie gemeint ist: Ein Lasttest verlangsamt
  einen Dienst für seine echten Benutzer.
- Ein Lauf startet höchstens 500 Benutzer gleichzeitig. Ändern Sie das für das
  Projekt in `pyproject.toml` oder für einen Lauf mit `--max-users`:

```toml
[tool.sentinel.load]
max_users = 1000
```

## Der Bericht als Datei

`--export` schreibt den Bericht, damit andere ihn lesen oder weiterverarbeiten
können. In der Web-App liefert **Speichern als** auf der Seite eines Berichts
dieselben Dateien.

```bash
uv run sentinel load record-shop-api-load --export html,csv --export-to reports
```

| Format | Dateien | Was darin steht |
|---|---|---|
| `html` | `<card>.html` | Eine Seite mit den Schwellenwerten, Diagrammen und Tabellen. Sie braucht kein Netzwerk und lässt sich aus einem Browser als PDF drucken |
| `json` | `<card>.json` | Der ganze Bericht. `format` steigt, wenn ein Teil davon seine Bedeutung ändert |
| `csv` | `<card>-requests.csv`, `<card>-timeline.csv` | Die Zahlen jeder Anfrage, und der Lauf Sekunde für Sekunde |
| `junit` | `<card>.junit.xml` | Ein Test für den Lauf und einer für jeden Schwellenwert, für einen CI-Server, der Testergebnisse zeigt |

Geheimnisse sind darin verborgen wie im Bericht selbst.

## In der CI

Der Befehl endet mit `1`, wenn ein Schwellenwert verletzt wird, und der Job
scheitert damit. Bei einem Ordner führt er jede Karte darin aus, die
Lasteinstellungen hat, eine nach der anderen:

```bash
uv run sentinel load cards --env Staging --quiet --export html,json,junit
```

Für GitHub Actions schreibt `sentinel ci` einen Workflow, der das tut:

```bash
uv run sentinel ci load
```

`sentinel-load.yml` wird von Hand und einmal pro Woche gestartet, nicht bei
jedem Push: Ein Lastlauf dauert Minuten und verlangsamt den Server, den er
anfragt. Der Workflow zeigt die Zahlen auf der Seite des Jobs und behält die
Berichte als Artefakt. Die Action, die er nutzt, nimmt `load: true`, `cards`,
`environment` und weitere Optionen des Befehls in `args`, etwa
`--users 50 --duration 2m`. Damit auch Pull Requests die Schwellenwerte
einhalten müssen, fügen Sie `pull_request:` zum `on:` des Workflows hinzu, mit
einer kurzen `--duration` oder `--shape smoke`.

## Beispielkarte

**Example: Record shop API, load test** meldet sich an, durchsucht die Platten
und liest das Konto, als fünf Kunden gleichzeitig, zwanzig Sekunden lang, gegen
die Demo-Seite. Starten Sie die Demo-Seite mit `uv run sentinel demo` oder die
Web-App, die sie bereitstellt. In einem einfachen Lauf geht die Karte ihre
Schritte einmal durch.

## Was Lasttests noch nicht können

- Alle Benutzer laufen auf einem Computer.
