# API-kaarten

Onderdeel van de [documentatie van Sentinel in het Nederlands](README.md).

Een API-kaart roept de server achter de app aan en controleert wat die
antwoordt. Er opent geen browser en er wordt geen AI gebruikt: elke stap is
uitgeschreven, en een kaart met tien verzoeken draait in ruim minder dan een
seconde.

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

Kies in de webapp **API** op de pagina Kaarten en druk op **Nieuwe kaart**. De
**Details** van een stap hebben een formulier voor dit alles, en daaronder
dezelfde opties als YAML. De instellingen van een API-kaart hebben niets over
een browser: geen venster, sessie, apparaat of scans van pagina's. Die
verschijnen als een stap van de kaart in een browser draait.

## Een verzoekstap

De tekst van de stap kan de methode en het adres noemen: `GET /api/records`.
De opties zeggen de rest en gaan vóór de tekst.

| Optie | Wat het is |
|---|---|
| `method`, `url` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `HEAD` of `OPTIONS`, en een heel adres of een pad dat begint met `/` |
| `headers` | Headers van het verzoek, naam en waarde |
| `query` | Queryparameters: waarden die na `?` aan het adres worden toegevoegd, zoals `{genre: Jazz, q: kind of}`. Een waarde neemt de plaats in van een met dezelfde naam in het adres, en een spatie of een accent wordt geschreven zoals een adres dat nodig heeft |
| `body` | Een mapping of een lijst wordt als JSON verstuurd. Een tekst wordt verstuurd zoals hij geschreven is |
| `form` | Verstuurd als ingevuld formulier, in plaats van een body |
| `status` | De status die het antwoord moet hebben: `200`, een groep zoals `2xx`, meerdere (`200, 201`) of `any`. Zonder deze slaagt elke status onder 400 |
| `save` | Waarden die uit het antwoord worden bewaard: een naam, en de plek waar de waarde staat |
| `redirects: false` | Een doorverwijzing is het antwoord, en wordt niet gevolgd |

Een sessie duurt één kaart en bewaart cookies tussen de verzoeken, zoals een
client van de API zou doen. Hoe lang een verzoek op het antwoord wacht, is de
expliciete wachttijd van de stap, of de tijd van de kaart en het project.

Een waarde in een JSON-body die een getal moet zijn en uit een plaatshouder
komt, wordt als tekst geschreven: `body: '{"quantity": {{amount}}}'`. In een
mapping verstuurt `quantity: '{{amount}}'` de tekst `"5"`.

## Controles op een antwoord

Een controlestap met een van deze controles kijkt naar het antwoord op het
verzoek ervoor:

| `check` | Wat hij vergelijkt | Vergelijkt standaard |
|---|---|---|
| `status` | De statuscode. `expected` kan `200`, `2xx` of `200, 201` zijn | precies |
| `header` | De header met de naam `name` | bevat |
| `body` | De hele body, of met `name` één veld van een JSON-body | bevat; een veld precies |
| `schema` | Het schema van een JSON-body, of met `name` van één veld ervan: het moet passen bij het JSON Schema in `schema` | past of niet |
| `time` | Hoe lang het antwoord duurde, in milliseconden | hoogstens |
| `size` | Hoeveel bytes de body heeft | hoogstens |

`name` is de plek van een veld: `user.name`, `items[0].id`, `items[-1].id`
voor het laatste item, `items.length` voor het aantal items van een lijst en
`title.length` voor het aantal tekens van een tekst. `match`, `negate`,
`skip_rest` en een zachte controle werken zoals bij een controle op een
pagina. Zonder `expected` hoeft een header of veld er alleen te zijn. Waarden
worden precies vergeleken, hoofdletters inbegrepen, tenzij de stap
`ignore_case: true` zegt.

Een schemacontrole neemt een [JSON Schema](https://json-schema.org). Dat zegt
welke velden er moeten zijn en van welke soort, en een run noemt elke plek
waar het antwoord afwijkt:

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

## Een waarde bewaren voor de volgende stappen

`save` bewaart waarden van een antwoord onder een naam, en elke latere stap
van de kaart gebruikt er een als `{{name}}`, in een verzoek, een controle of
een stap in de browser.

| Plek | Wat het bevat |
|---|---|
| `body.token`, `body.items[0].id` | Een veld van een JSON-body |
| `body` | De hele body |
| `header.Location` | Een header |
| `cookie.session` | Een cookie dat de server heeft gezet |
| `status`, `time`, `size`, `url` | De statuscode, de milliseconden, de bytes van de body, het adres dat antwoordde |

Een verzoek waarvan de waarde er niet is, mislukt en zegt welke. Elke datarij
begint zonder dat er iets is bewaard. `sentinel check` meldt een waarde die
wordt gebruikt vóór de stap die haar bewaart.

## Wat een rapport van een verzoek toont

De pagina van de run toont elk verzoek met zijn antwoord: headers en body aan
beide kanten. Een mislukt verzoek wordt ook in de terminal getoond. Geheimen
worden als `••••••` getoond:

- de eigen geheimen van de kaart, zoals overal;
- een bewaarde waarde waarvan de naam zegt dat het een geheim is, zoals
  `token` of `api_key`;
- de headers `Authorization`, `Cookie`, `Set-Cookie`, `X-Api-Key` en
  dergelijke;
- in een JSON-body een veld dat heet als een wachtwoord, en een veld dat heet
  als een token, sleutel of geheim en waarvan de waarde 16 tekens of meer
  heeft.

<a id="one-card-on-the-api-and-in-the-browser"></a>

## Eén kaart via de API en in de browser

Een verzoek, en een controle op het antwoord ervan, lopen in elke kaart via
de API. Een webkaart kan dus via de API inloggen, het token aan de browser
geven en verder gaan in de pagina's, en later iets via de API veranderen en
controleren dat de pagina het toont:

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

Deze acties geven een waarde aan de browser. Ze hebben geen element en geen AI
nodig, en staan in de lijst van kant-en-klare acties:

| Opties | Wat het doet |
|---|---|
| `verb: set_cookie`, `value: session={{token}}` | Geeft de site een cookie |
| `verb: set_storage`, `value: token={{token}}` | Zet een item in de local storage van de site |
| `verb: set_session_storage`, `value: token={{token}}` | Hetzelfde voor de session storage |
| `verb: set_header`, `value: Authorization=Bearer {{token}}` | Stuurt vanaf dan een header mee met elk verzoek dat de browser doet, naar elke site |

Een cookie en een storage-item horen bij een site: die waarvan de pagina open
is, of vóór de eerste pagina die van de start-URL van de kaart. Een
storage-item dat vóór de eerste pagina wordt gezet, wordt één keer
geschreven, als een pagina van die site voor het eerst opent, zodat blijft wat
de app er daarna mee doet, zoals het bij uitloggen verwijderen.

In een API-kaart noemt een stap in de browser het webplatform
(`platform: web`), en de run opent er dan een browser voor. Andersom is niets
nodig.

## Voorbeeldkaarten

Zes voorbeeldkaarten draaien tegen de demosite, die antwoordt onder `/api/`:
`POST /api/login`, `GET /api/me`, `GET /api/records` en `/api/orders`.

| Kaart | Wat ze toont |
|---|---|
| **Example: Record shop API** | Inloggen, het token bewaren, een bestelling plaatsen en die teruglezen |
| **Example: Record shop API, response schema** | Een body, en één veld ervan, controleren tegen een JSON Schema |
| **Example: Record shop API, response time, size and length** | De tijd die een antwoord duurde, de grootte, de headers, de items van een lijst, de lengte van een tekst |
| **Example: Record shop API, query params** | Queryparameters in de opties, in het adres, en beide |
| **Example: Record shop API, a data set** | Eén kaart die één keer per rij van haar gegevens draait: een genre, hoeveel platen, welke eerst komt |
| **Example: Record shop, API and web** | De API en de browser in één kaart |

## Een dataset

Een API-kaart heeft datarijen zoals elke andere kaart: ze draait één keer per
rij, met `{{column}}` voor de waarde van de rij in een adres, een querywaarde,
een body of een verwachte waarde. Een rij met een lege cel slaat de stap over
die haar gebruikt. Rijen kunnen worden getypt, geplakt of uit een CSV-bestand
geïmporteerd. Zie [Datarijen](../cards.md#data-rows-one-card-many-values).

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

## Wat API-kaarten nog niet doen

- Bestanden kunnen niet in een verzoek worden geüpload.
- Een vrije kaart en de recorder werken alleen in een browser: een API-kaart
  wordt als stappen geschreven.
- Een verzoek wordt niet herhaald tot het antwoord het gewenste is. Een actie
  `wait` tussen twee verzoeken is de manier om een server tijd te geven.
