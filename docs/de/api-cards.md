# API-Karten

Teil der [Sentinel-Dokumentation auf Deutsch](README.md).

Eine API-Karte ruft den Server hinter der App auf und prüft, was er antwortet.
Kein Browser öffnet sich und keine KI wird benutzt: jeder Schritt ist
ausgeschrieben, und eine Karte mit zehn Anfragen läuft in deutlich unter einer
Sekunde.

```yaml
name: Orders
platform: api
start_url: https://shop.example        # a path in a step is added to this
secrets: {password: SHOP_PASSWORD}
variables: {email: SHOP_EMAIL}
steps:
- type: request
  text: POST /api/login
  options:
    body: {email: '{{email}}', password: '{{password}}'}
    save: {token: body.token}
- type: assert
  text: the answer names the account
  options: {check: body, name: user.name, expected: Ada Lovelace}
- type: request
  text: POST /api/orders
  options:
    headers: {Authorization: 'Bearer {{token}}'}
    body: {record_id: 2, quantity: 1}
    status: 201
    save: {order: body.id}
- type: request
  text: GET /api/orders/{{order}}
  options:
    headers: {Authorization: 'Bearer {{token}}'}
- type: assert
  text: it is the order that was placed
  options: {check: body, name: record, expected: The Black Box}
```

In der Web-App wählen Sie auf der Seite Karten **API** und drücken **Neue
Karte**. Die **Details** eines Schritts haben ein Formular für all das, und
darunter dieselben Optionen als YAML. Die Einstellungen einer API-Karte haben
nichts über einen Browser: kein Fenster, keine Sitzung, kein Gerät, keine Scans
von Seiten. Sie erscheinen, wenn ein Schritt der Karte in einem läuft.

## Ein Anfrage-Schritt

Der Text des Schritts kann die Methode und die Adresse sagen:
`GET /api/records`. Die Optionen sagen den Rest und gehen dem Text vor.

| Option | Was sie ist |
|---|---|
| `method`, `url` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `HEAD` oder `OPTIONS`, und eine ganze Adresse oder ein Pfad, der mit `/` beginnt |
| `headers` | Header der Anfrage, Name und Wert |
| `query` | Query-Parameter: Werte, die der Adresse nach `?` angefügt werden, etwa `{genre: Jazz, q: kind of}`. Ein Wert ersetzt einen gleichnamigen, der in der Adresse steht, und ein Leerzeichen oder ein Akzent wird so geschrieben, wie eine Adresse es braucht |
| `body` | Eine Zuordnung oder eine Liste wird als JSON gesendet. Ein Text wird gesendet, wie er geschrieben ist |
| `form` | Wird als ausgefülltes Formular gesendet, statt eines Bodys |
| `status` | Der Status, den die Antwort haben muss: `200`, eine Gruppe wie `2xx`, mehrere (`200, 201`) oder `any`. Ohne ihn besteht jeder Status unter 400 |
| `save` | Aus der Antwort behaltene Werte: ein Name, und die Stelle, an der sein Wert steht |
| `redirects: false` | Eine Weiterleitung ist die Antwort und wird nicht verfolgt |

Eine Sitzung dauert eine Karte lang und behält Cookies zwischen ihren Anfragen,
wie es ein Client der API täte. Wie lange eine Anfrage auf ihre Antwort wartet,
ist die ausdrückliche Wartezeit des Schritts, oder die Zeit der Karte und des
Projekts.

Ein Wert in einem JSON-Body, der eine Zahl sein muss und aus einem Platzhalter
kommt, wird als Text geschrieben: `body: '{"quantity": {{amount}}}'`. In einer
Zuordnung sendet `quantity: '{{amount}}'` den Text `"5"`.

## Prüfungen einer Antwort

Ein Prüfschritt mit einer dieser Prüfungen schaut auf die Antwort der Anfrage
davor:

| `check` | Was er vergleicht | Vergleicht standardmäßig |
|---|---|---|
| `status` | Den Statuscode. `expected` kann `200`, `2xx` oder `200, 201` sein | genau |
| `header` | Den Header namens `name` | enthält |
| `body` | Den ganzen Body, oder mit `name` ein Feld eines JSON-Bodys | enthält; ein Feld genau |
| `schema` | Das Schema eines JSON-Bodys, oder mit `name` eines seiner Felder: es muss zum JSON Schema in `schema` passen | passt oder nicht |
| `time` | Wie lange die Antwort brauchte, in Millisekunden | höchstens |
| `size` | Wie viele Bytes der Body hat | höchstens |

`name` ist die Stelle eines Felds: `user.name`, `items[0].id`, `items[-1].id`
für das letzte Element, `items.length` für die Zahl der Elemente einer Liste
und `title.length` für die Zahl der Zeichen eines Texts. `match`, `negate`,
`skip_rest` und eine weiche Prüfung funktionieren wie bei einer Prüfung auf
einer Seite. Ohne `expected` muss ein Header oder ein Feld nur da sein. Werte
werden genau verglichen, Großbuchstaben eingeschlossen, außer der Schritt sagt
`ignore_case: true`.

Eine Schema-Prüfung nimmt ein [JSON Schema](https://json-schema.org). Es sagt,
welche Felder da sein müssen und von welcher Art, und ein Lauf nennt jede
Stelle, an der die Antwort abweicht:

```yaml
- type: assert
  text: every record has the shape of a record
  options:
    check: schema
    name: records            # leave out for the whole body
    schema:
      type: array
      items:
        type: object
        required: [id, title, in_stock]
        properties:
          id: {type: integer, minimum: 1}
          title: {type: string, minLength: 1}
          in_stock: {type: boolean}
```

```
Expected body records fits the schema, but got: [2].in_stock: 'yes' is not
of type 'boolean'; [4]: 'title' is a required property
```

## Einen Wert für die folgenden Schritte behalten

`save` behält Werte einer Antwort unter einem Namen, und jeder spätere Schritt
der Karte benutzt einen davon als `{{name}}`, in einer Anfrage, einer Prüfung
oder einem Schritt im Browser.

| Stelle | Was sie enthält |
|---|---|
| `body.token`, `body.items[0].id` | Ein Feld eines JSON-Bodys |
| `body` | Den ganzen Body |
| `header.Location` | Einen Header |
| `cookie.session` | Ein Cookie, das der Server gesetzt hat |
| `status`, `time`, `size`, `url` | Den Statuscode, die Millisekunden, die Bytes des Bodys, die Adresse, die geantwortet hat |

Eine Anfrage, deren Wert nicht da ist, scheitert und sagt, welcher. Jede
Datenzeile beginnt, ohne dass etwas behalten ist. `sentinel check` meldet einen
Wert, der vor dem Schritt benutzt wird, der ihn behält.

## Was ein Bericht von einer Anfrage zeigt

Die Seite des Laufs zeigt jede Anfrage mit ihrer Antwort: Header und Body auf
beiden Seiten. Eine gescheiterte Anfrage wird auch im Terminal ausgegeben.
Geheimnisse werden als `••••••` gezeigt:

- die eigenen Geheimnisse der Karte, wie überall;
- ein behaltener Wert, dessen Name sagt, dass er ein Geheimnis ist, etwa
  `token` oder `api_key`;
- die Header `Authorization`, `Cookie`, `Set-Cookie`, `X-Api-Key` und
  ähnliche;
- in einem JSON-Body ein Feld, das wie ein Passwort heißt, und ein Feld, das
  wie ein Token, Schlüssel oder Geheimnis heißt und dessen Wert 16 Zeichen oder
  mehr hat.

<a id="one-card-on-the-api-and-in-the-browser"></a>

## Eine Karte über die API und im Browser

Eine Anfrage und eine Prüfung ihrer Antwort laufen in jeder Karte über die
API. So kann sich eine Web-Karte über die API anmelden, das Token an den
Browser übergeben und in den Seiten weitermachen, und später etwas über die API
ändern und prüfen, dass die Seite es zeigt:

```yaml
name: Token, then the page
start_url: https://shop.example
steps:
- type: request
  text: POST /api/login
  options:
    body: {email: '{{email}}', password: '{{password}}'}
    save: {token: body.token}
- type: action
  text: hand the token to the browser
  options: {verb: set_storage, value: 'shop_token={{token}}'}
- type: navigate
  text: open /account
- type: assert
  text: the page knows who is signed in
```

Diese Aktionen übergeben dem Browser einen Wert. Sie brauchen kein Element und
keine KI und stehen in der Liste der fertigen Aktionen:

| Optionen | Was sie tun |
|---|---|
| `verb: set_cookie`, `value: session={{token}}` | Gibt der Website ein Cookie |
| `verb: set_storage`, `value: token={{token}}` | Legt einen Eintrag in den Local Storage der Website |
| `verb: set_session_storage`, `value: token={{token}}` | Dasselbe für ihren Session Storage |
| `verb: set_header`, `value: Authorization=Bearer {{token}}` | Sendet ab dann einen Header mit jeder Anfrage, die der Browser macht, an jede Website |

Ein Cookie und ein Storage-Eintrag gehören zu einer Website: der, deren Seite
offen ist, oder vor der ersten Seite der der Start-URL der Karte. Ein
Storage-Eintrag, der vor der ersten Seite gesetzt wird, wird einmal
geschrieben, wenn sich zuerst eine Seite dieser Website öffnet, sodass bleibt,
was die App danach damit tut, etwa ihn beim Abmelden zu entfernen.

In einer API-Karte nennt ein Schritt im Browser die Web-Plattform
(`platform: web`), und der Lauf öffnet dann einen Browser dafür. Umgekehrt ist
nichts nötig.

## Beispielkarten

Sechs Beispielkarten laufen gegen die Demo-Seite, die unter `/api/` antwortet:
`POST /api/login`, `GET /api/me`, `GET /api/records` und `/api/orders`.

| Karte | Was sie zeigt |
|---|---|
| **Example: Record shop API** | Anmelden, das Token behalten, eine Bestellung aufgeben und sie zurücklesen |
| **Example: Record shop API, response schema** | Einen Body und eines seiner Felder gegen ein JSON Schema prüfen |
| **Example: Record shop API, response time, size and length** | Die Zeit, die eine Antwort brauchte, ihre Größe, ihre Header, die Elemente einer Liste, die Länge eines Texts |
| **Example: Record shop API, query params** | Query-Parameter in den Optionen, in der Adresse und an beiden Stellen |
| **Example: Record shop API, a data set** | Eine Karte, die einmal pro Zeile ihrer Daten läuft: ein Genre, wie viele Platten, welche zuerst kommt |
| **Example: Record shop, API and web** | Die API und der Browser in einer Karte |

## Ein Datensatz

Eine API-Karte hat Datenzeilen wie jede andere Karte: sie läuft einmal für
jede Zeile, wobei `{{column}}` für den Wert der Zeile in einer Adresse, einem
Query-Wert, einem Body oder einem erwarteten Wert steht. Eine Zeile mit einer
leeren Zelle lässt den Schritt aus, der sie benutzt. Zeilen können getippt,
eingefügt oder aus einer CSV-Datei importiert werden. Siehe
[Datenzeilen](../cards.md#data-rows-one-card-many-values).

```yaml
data:
- {genre: Jazz, records: '3', first: The Black Box}
- {genre: Polka, records: '0', first: ''}
steps:
- type: request
  text: GET /api/records for {{genre}}
  options: {url: /api/records, query: {genre: '{{genre}}'}}
- type: assert
  text: there are {{records}} of them
  options: {check: body, name: count, expected: '{{records}}'}
- type: assert
  text: the first is {{first}}
  options: {check: body, name: 'records[0].title', expected: '{{first}}'}
```

## Was API-Karten noch nicht können

- Dateien können in einer Anfrage nicht hochgeladen werden.
- Eine freie Karte und der Rekorder funktionieren nur in einem Browser: eine
  API-Karte wird als Schritte geschrieben.
- Eine Anfrage wird nicht wiederholt, bis ihre Antwort die gewünschte ist. Eine
  Aktion `wait` zwischen zwei Anfragen ist der Weg, einem Server Zeit zu geben.
