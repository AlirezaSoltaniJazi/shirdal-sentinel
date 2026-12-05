# API-kort

Del av [Sentinel-dokumentasjonen på norsk](README.md).

Et API-kort kaller serveren bak appen og sjekker hva den svarer. Ingen
nettleser åpnes og ingen KI brukes: hvert trinn er skrevet ut, og et kort med
ti forespørsler kjører på godt under ett sekund.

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

I nettappen velger du **API** på siden Kort og trykker **Nytt kort**. Et
trinns **Detaljer** har et skjema for alt dette, og de samme valgene som YAML
under. Innstillingene til et API-kort har ingenting om en nettleser: ikke noe
vindu, økt, enhet eller skanning av sider. De dukker opp når et trinn i kortet
kjører i en nettleser.

## Et forespørselstrinn

Teksten i trinnet kan si metoden og adressen: `GET /api/records`. Valgene sier
resten, og går foran teksten.

| Valg | Hva det er |
|---|---|
| `method`, `url` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `HEAD` eller `OPTIONS`, og en hel adresse eller en sti som starter med `/` |
| `headers` | Headere i forespørselen, navn og verdi |
| `query` | Spørringsparametere: verdier lagt til adressen etter `?`, som `{genre: Jazz, q: kind of}`. En verdi tar plassen til en med samme navn skrevet i adressen, og et mellomrom eller en aksent skrives slik en adresse trenger det |
| `body` | En mapping eller en liste sendes som JSON. En tekst sendes slik den er skrevet |
| `form` | Sendes som et utfylt skjema, i stedet for en body |
| `status` | Statusen svaret må ha: `200`, en gruppe som `2xx`, flere (`200, 201`) eller `any`. Uten den består enhver status under 400 |
| `save` | Verdier som beholdes fra svaret: et navn, og stedet verdien står |
| `redirects: false` | En videresending er svaret, og følges ikke |

En økt varer ett kort og beholder informasjonskapsler mellom forespørslene,
slik en klient av API-et ville gjort. Hvor lenge en forespørsel venter på
svaret, er trinnets uttrykkelige ventetid, eller kortets og prosjektets tid.

En verdi i en JSON-body som må være et tall og kommer fra en plassholder,
skrives som tekst: `body: '{"quantity": {{amount}}}'`. I en mapping sender
`quantity: '{{amount}}'` teksten `"5"`.

## Sjekker av et svar

Et sjekktrinn med en av disse sjekkene ser på svaret på forespørselen før
det:

| `check` | Hva den sammenligner | Sammenligner som standard |
|---|---|---|
| `status` | Statuskoden. `expected` kan være `200`, `2xx` eller `200, 201` | nøyaktig |
| `header` | Headeren som heter `name` | inneholder |
| `body` | Hele bodyen, eller med `name` ett felt i en JSON-body | inneholder; et felt nøyaktig |
| `schema` | Skjemaet til en JSON-body, eller med `name` til ett felt i den: det må passe JSON Schema i `schema` | passer eller ikke |
| `time` | Hvor lang tid svaret tok, i millisekunder | høyst |
| `size` | Hvor mange byte bodyen har | høyst |

`name` er stedet til et felt: `user.name`, `items[0].id`, `items[-1].id` for
det siste elementet, `items.length` for antall elementer i en liste og
`title.length` for antall tegn i en tekst. `match`, `negate`, `skip_rest` og
en myk sjekk virker som for en sjekk på en side. Uten `expected` må en header
eller et felt bare være der. Verdier sammenlignes nøyaktig, store bokstaver
inkludert, med mindre trinnet sier `ignore_case: true`.

En skjemasjekk tar et [JSON Schema](https://json-schema.org). Det sier hvilke
felt som må være der og av hvilken sort, og en kjøring nevner hvert sted der
svaret avviker:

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

## Beholde en verdi for trinnene som følger

`save` beholder verdier fra et svar under et navn, og hvert senere trinn i
kortet bruker en som `{{name}}`, i en forespørsel, en sjekk eller et trinn i
nettleseren.

| Sted | Hva det holder |
|---|---|
| `body.token`, `body.items[0].id` | Et felt i en JSON-body |
| `body` | Hele bodyen |
| `header.Location` | En header |
| `cookie.session` | En informasjonskapsel serveren satte |
| `status`, `time`, `size`, `url` | Statuskoden, millisekundene, bytene i bodyen, adressen som svarte |

En forespørsel der verdien ikke er der, feiler og sier hvilken. Hver datarad
starter uten noe beholdt. `sentinel check` rapporterer en verdi som brukes før
trinnet som beholder den.

## Hva en rapport viser av en forespørsel

Siden til kjøringen viser hver forespørsel med svaret: headere og body på
begge sider. En mislykket forespørsel skrives også ut i terminalen.
Hemmeligheter vises som `••••••`:

- kortets egne hemmeligheter, som overalt;
- en beholdt verdi der navnet sier at den er en hemmelighet, som `token`
  eller `api_key`;
- headerne `Authorization`, `Cookie`, `Set-Cookie`, `X-Api-Key` og
  lignende;
- i en JSON-body et felt som heter som et passord, og et felt som heter som et
  token, en nøkkel eller en hemmelighet der verdien er 16 tegn eller mer.

<a id="one-card-on-the-api-and-in-the-browser"></a>

## Ett kort mot API-et og i nettleseren

En forespørsel, og en sjekk av svaret, kjører mot API-et i ethvert kort. Så et
nettkort kan logge inn gjennom API-et, gi tokenet til nettleseren og fortsette
i sidene, og senere endre noe gjennom API-et og sjekke at siden viser det:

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

Disse handlingene gir en verdi til nettleseren. De trenger ikke noe element og
ingen KI, og står i listen over ferdige handlinger:

| Valg | Hva den gjør |
|---|---|
| `verb: set_cookie`, `value: session={{token}}` | Gir nettstedet en informasjonskapsel |
| `verb: set_storage`, `value: token={{token}}` | Legger en oppføring i nettstedets local storage |
| `verb: set_session_storage`, `value: token={{token}}` | Det samme for session storage |
| `verb: set_header`, `value: Authorization=Bearer {{token}}` | Sender en header med hver forespørsel nettleseren gjør fra da av, til alle nettsteder |

En informasjonskapsel og en storage-oppføring hører til et nettsted: det som
har siden åpen, eller før første side det til kortets start-URL. En
storage-oppføring satt før første side skrives én gang, når en side fra det
nettstedet først åpnes, så det appen gjør med den etterpå, som å fjerne den
ved utlogging, blir stående.

I et API-kort nevner et trinn i nettleseren nettplattformen (`platform: web`),
og kjøringen åpner da en nettleser for det. Motsatt vei trengs ingenting.

## Eksempelkort

Seks eksempelkort kjører mot demonettstedet, som svarer under `/api/`:
`POST /api/login`, `GET /api/me`, `GET /api/records` og `/api/orders`.

| Kort | Hva det viser |
|---|---|
| **Example: Record shop API** | Logge inn, beholde tokenet, legge inn en bestilling og lese den tilbake |
| **Example: Record shop API, response schema** | Sjekke en body, og ett felt i den, mot et JSON Schema |
| **Example: Record shop API, response time, size and length** | Tiden et svar tok, størrelsen, headerne, elementene i en liste, lengden på en tekst |
| **Example: Record shop API, query params** | Spørringsparametere i valgene, i adressen, og begge |
| **Example: Record shop API, a data set** | Ett kort som kjøres én gang per rad i dataene: en sjanger, hvor mange plater, hvilken som kommer først |
| **Example: Record shop, API and web** | API-et og nettleseren i ett kort |

## Et datasett

Et API-kort har datarader som ethvert annet kort: det kjører én gang for hver
rad, med `{{column}}` for radens verdi i en adresse, en spørringsverdi, en
body eller en forventet verdi. En rad med en tom celle hopper over trinnet som
bruker den. Rader kan skrives, limes inn eller importeres fra en CSV-fil. Se
[Datarader](../cards.md#data-rows-one-card-many-values).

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

## Hva API-kort ikke gjør ennå

- Filer kan ikke lastes opp i en forespørsel.
- Et fritt kort og opptakeren virker bare i en nettleser: et API-kort skrives
  som trinn.
- En forespørsel gjentas ikke til svaret er det ønskede. En handling `wait`
  mellom to forespørsler er måten å gi en server tid på.
