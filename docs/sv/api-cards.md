# API-kort

Del av [Sentinels dokumentation på svenska](README.md).

Ett API-kort anropar servern bakom appen och kontrollerar vad den svarar.
Ingen webbläsare öppnas och ingen AI används: varje steg är utskrivet, och ett
kort med tio begäranden körs på långt under en sekund.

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

I webbappen väljer du **API** på sidan Kort och trycker **Nytt kort**. Ett
stegs **Detaljer** har ett formulär för allt detta, och samma val som YAML
under det. Ett API-korts inställningar har inget om en webbläsare: inget
fönster, ingen session, enhet eller skanning av sidor. De dyker upp när ett
steg i kortet körs i en.

## Ett begäranssteg

Stegets text kan säga metoden och adressen: `GET /api/records`. Valen säger
resten och går före texten.

| Val | Vad det är |
|---|---|
| `method`, `url` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `HEAD` eller `OPTIONS`, och en hel adress eller en sökväg som börjar med `/` |
| `headers` | Begärans headers, namn och värde |
| `query` | Frågeparametrar: värden som läggs till adressen efter `?`, som `{genre: Jazz, q: kind of}`. Ett värde tar platsen för ett med samma namn i adressen, och ett mellanslag eller en accent skrivs som en adress behöver det |
| `body` | En mappning eller en lista skickas som JSON. En text skickas som den är skriven |
| `form` | Skickas som ett ifyllt formulär, i stället för en body |
| `status` | Statusen svaret måste ha: `200`, en grupp som `2xx`, flera (`200, 201`) eller `any`. Utan den godkänns varje status under 400 |
| `save` | Värden som sparas från svaret: ett namn, och platsen där värdet finns |
| `redirects: false` | En omdirigering är svaret, och följs inte |

En session varar ett kort och behåller kakor mellan dess begäranden, som en
klient av API:et skulle göra. Hur länge en begäran väntar på sitt svar är
stegets uttryckliga väntetid, eller kortets och projektets tid.

Ett värde i en JSON-body som måste vara ett tal och kommer från en
platshållare skrivs som text: `body: '{"quantity": {{amount}}}'`. I en
mappning skickar `quantity: '{{amount}}'` texten `"5"`.

## Kontroller av ett svar

Ett kontrollsteg med en av dessa kontroller tittar på svaret på begäran före
det:

| `check` | Vad den jämför | Jämför som standard |
|---|---|---|
| `status` | Statuskoden. `expected` kan vara `200`, `2xx` eller `200, 201` | exakt |
| `header` | Headern som heter `name` | innehåller |
| `body` | Hela bodyn, eller med `name` ett fält i en JSON-body | innehåller; ett fält exakt |
| `schema` | Schemat för en JSON-body, eller med `name` för ett av dess fält: det måste passa JSON Schema i `schema` | passar eller inte |
| `time` | Hur lång tid svaret tog, i millisekunder | högst |
| `size` | Hur många byte bodyn har | högst |

`name` är platsen för ett fält: `user.name`, `items[0].id`, `items[-1].id` för
det sista elementet, `items.length` för antalet element i en lista och
`title.length` för antalet tecken i en text. `match`, `negate`, `skip_rest`
och en mjuk kontroll fungerar som för en kontroll på en sida. Utan `expected`
behöver en header eller ett fält bara finnas. Värden jämförs exakt, versaler
inräknade, om inte steget säger `ignore_case: true`.

En schemakontroll tar ett [JSON Schema](https://json-schema.org). Det säger
vilka fält som måste finnas och av vilken sort, och en körning namnger varje
ställe där svaret avviker:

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

## Spara ett värde för stegen som följer

`save` sparar värden från ett svar under ett namn, och varje senare steg i
kortet använder ett som `{{name}}`, i en begäran, en kontroll eller ett steg i
webbläsaren.

| Plats | Vad den håller |
|---|---|
| `body.token`, `body.items[0].id` | Ett fält i en JSON-body |
| `body` | Hela bodyn |
| `header.Location` | En header |
| `cookie.session` | En kaka som servern satte |
| `status`, `time`, `size`, `url` | Statuskoden, millisekunderna, bodyns byte, adressen som svarade |

En begäran vars värde inte finns misslyckas och säger vilket. Varje datarad
börjar utan något sparat. `sentinel check` rapporterar ett värde som används
före steget som sparar det.

## Vad en rapport visar av en begäran

Körningens sida visar varje begäran med sitt svar: headers och body på båda
sidor. En misslyckad begäran skrivs också ut i terminalen. Hemligheter visas
som `••••••`:

- kortets egna hemligheter, som överallt;
- ett sparat värde vars namn säger att det är en hemlighet, som `token` eller
  `api_key`;
- headerna `Authorization`, `Cookie`, `Set-Cookie`, `X-Api-Key` och
  liknande;
- i en JSON-body ett fält som heter som ett lösenord, och ett fält som heter
  som en token, nyckel eller hemlighet och vars värde är 16 tecken eller mer.

<a id="one-card-on-the-api-and-in-the-browser"></a>

## Ett kort mot API:et och i webbläsaren

En begäran, och en kontroll av dess svar, körs mot API:et i vilket kort som
helst. Så ett webbkort kan logga in genom API:et, lämna token till
webbläsaren och fortsätta i sidorna, och senare ändra något genom API:et och
kontrollera att sidan visar det:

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

Dessa åtgärder lämnar ett värde till webbläsaren. De behöver inget element och
ingen AI, och finns i listan över färdiga åtgärder:

| Val | Vad den gör |
|---|---|
| `verb: set_cookie`, `value: session={{token}}` | Ger webbplatsen en kaka |
| `verb: set_storage`, `value: token={{token}}` | Lägger en post i webbplatsens local storage |
| `verb: set_session_storage`, `value: token={{token}}` | Samma sak för dess session storage |
| `verb: set_header`, `value: Authorization=Bearer {{token}}` | Skickar en header med varje begäran webbläsaren gör från och med då, till alla webbplatser |

En kaka och en storage-post hör till en webbplats: den vars sida är öppen,
eller före första sidan den för kortets start-URL. En storage-post som sätts
före första sidan skrivs en gång, när en sida från den webbplatsen först
öppnas, så det appen gör med den efteråt, som att ta bort den vid utloggning,
står kvar.

I ett API-kort anger ett steg i webbläsaren webbplattformen
(`platform: web`), och körningen öppnar då en webbläsare för det. Åt andra
hållet behövs ingenting.

## Exempelkort

Sex exempelkort körs mot demowebbplatsen, som svarar under `/api/`:
`POST /api/login`, `GET /api/me`, `GET /api/records` och `/api/orders`.

| Kort | Vad det visar |
|---|---|
| **Example: Record shop API** | Logga in, spara token, lägga en beställning och läsa tillbaka den |
| **Example: Record shop API, response schema** | Kontrollera en body, och ett av dess fält, mot ett JSON Schema |
| **Example: Record shop API, response time, size and length** | Tiden ett svar tog, dess storlek, dess headers, elementen i en lista, längden på en text |
| **Example: Record shop API, query params** | Frågeparametrar i valen, i adressen, och båda |
| **Example: Record shop API, a data set** | Ett kort som körs en gång per rad i sina data: en genre, hur många skivor, vilken som kommer först |
| **Example: Record shop, API and web** | API:et och webbläsaren i ett kort |

## En datamängd

Ett API-kort har datarader som vilket annat kort som helst: det körs en gång
för varje rad, med `{{column}}` för radens värde i en adress, ett
frågevärde, en body eller ett förväntat värde. En rad med en tom cell hoppar
över steget som använder den. Rader kan skrivas, klistras in eller importeras
från en CSV-fil. Se [Datarader](../cards.md#data-rows-one-card-many-values).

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

## Vad API-kort inte gör än

- Filer kan inte laddas upp i en begäran.
- Ett fritt kort och inspelaren fungerar bara i en webbläsare: ett API-kort
  skrivs som steg.
- En begäran upprepas inte tills svaret är det önskade. En åtgärd `wait`
  mellan två begäranden är sättet att ge en server tid.
