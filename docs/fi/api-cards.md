# API-kortit

Osa [Sentinelin suomenkielistä dokumentaatiota](README.md).

API-kortti kutsuu sovelluksen takana olevaa palvelinta ja tarkistaa, mitä se
vastaa. Selainta ei avata eikä tekoälyä käytetä: jokainen vaihe on
kirjoitettu auki, ja kymmenen pyynnön kortti ajetaan selvästi alle sekunnissa.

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

Valitse verkkosovelluksessa Kortit-sivulla **API** ja paina **Uusi kortti**.
Vaiheen **Tiedot** sisältävät lomakkeen tälle kaikelle, ja sen alla samat
valinnat YAML-muodossa. API-kortin asetuksissa ei ole mitään selaimesta: ei
ikkunaa, istuntoa, laitetta eikä sivujen skannauksia. Ne tulevat näkyviin,
kun jokin kortin vaihe ajetaan selaimessa.

## Pyyntövaihe

Vaiheen teksti voi kertoa metodin ja osoitteen: `GET /api/records`.
Valinnat kertovat loput ja menevät tekstin edelle.

| Valinta | Mikä se on |
|---|---|
| `method`, `url` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `HEAD` tai `OPTIONS`, ja koko osoite tai polku, joka alkaa merkillä `/` |
| `headers` | Pyynnön otsakkeet, nimi ja arvo |
| `query` | Kyselyparametrit: arvot, jotka lisätään osoitteeseen merkin `?` jälkeen, kuten `{genre: Jazz, q: kind of}`. Arvo korvaa osoitteeseen kirjoitetun samannimisen, ja välilyönti tai aksentti kirjoitetaan niin kuin osoite sen vaatii |
| `body` | Mappaus tai luettelo lähetetään JSONina. Teksti lähetetään sellaisenaan |
| `form` | Lähetetään täytettynä lomakkeena rungon sijaan |
| `status` | Tila, joka vastauksella on oltava: `200`, ryhmä kuten `2xx`, useampi (`200, 201`) tai `any`. Ilman sitä jokainen alle 400:n tila menee läpi |
| `save` | Vastauksesta säilytettävät arvot: nimi, ja paikka, jossa arvo on |
| `redirects: false` | Uudelleenohjaus on vastaus, eikä sitä seurata |

Istunto kestää yhden kortin ja säilyttää evästeet pyyntöjen välillä, kuten
API:n asiakas tekisi. Se, kauanko pyyntö odottaa vastaustaan, on vaiheen
nimenomainen odotus, tai kortin ja projektin aika.

JSON-rungon arvo, jonka on oltava luku ja joka tulee paikkamerkistä,
kirjoitetaan tekstinä: `body: '{"quantity": {{amount}}}'`. Mappauksessa
`quantity: '{{amount}}'` lähettää tekstin `"5"`.

## Vastauksen tarkistukset

Tarkistusvaihe, jossa on jokin näistä tarkistuksista, katsoo sitä edeltävän
pyynnön vastausta:

| `check` | Mitä se vertaa | Vertaa oletuksena |
|---|---|---|
| `status` | Tilakoodia. `expected` voi olla `200`, `2xx` tai `200, 201` | tarkasti |
| `header` | Otsaketta nimeltä `name` | sisältää |
| `body` | Koko runkoa, tai `name`-valinnalla JSON-rungon yhtä kenttää | sisältää; kenttä tarkasti |
| `schema` | JSON-rungon skeemaa, tai `name`-valinnalla sen yhden kentän: sen on sovittava kohdan `schema` JSON Schemaan | sopii tai ei |
| `time` | Kauanko vastaus kesti, millisekunteina | enintään |
| `size` | Montako tavua rungossa on | enintään |

`name` on kentän paikka: `user.name`, `items[0].id`, `items[-1].id`
viimeiselle kohteelle, `items.length` luettelon kohteiden määrälle ja
`title.length` tekstin merkkien määrälle. `match`, `negate`, `skip_rest` ja
pehmeä tarkistus toimivat kuten sivun tarkistuksessa. Ilman `expected`-arvoa
otsakkeen tai kentän tarvitsee vain olla olemassa. Arvoja verrataan
tarkasti, isot kirjaimet mukaan lukien, ellei vaihe sano
`ignore_case: true`.

Skeematarkistus ottaa [JSON Scheman](https://json-schema.org). Se kertoo,
mitkä kentät on oltava ja minkä lajisia, ja ajo nimeää jokaisen kohdan, jossa
vastaus poikkeaa:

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

## Arvon säilyttäminen seuraaville vaiheille

`save` säilyttää vastauksen arvoja nimellä, ja jokainen kortin myöhempi vaihe
käyttää niitä muodossa `{{name}}`, pyynnössä, tarkistuksessa tai selaimen
vaiheessa.

| Paikka | Mitä siinä on |
|---|---|
| `body.token`, `body.items[0].id` | JSON-rungon kenttä |
| `body` | Koko runko |
| `header.Location` | Otsake |
| `cookie.session` | Palvelimen asettama eväste |
| `status`, `time`, `size`, `url` | Tilakoodi, millisekunnit, rungon tavut, osoite, joka vastasi |

Pyyntö, jonka arvoa ei ole, epäonnistuu ja kertoo minkä. Jokainen datarivi
alkaa ilman säilytettyjä arvoja. `sentinel check` raportoi arvon, jota
käytetään ennen sen säilyttävää vaihetta.

## Mitä raportti näyttää pyynnöstä

Ajon sivu näyttää jokaisen pyynnön vastauksineen: otsakkeet ja rungon
molemmilta puolilta. Epäonnistunut pyyntö tulostetaan myös päätteeseen.
Salaisuudet näytetään muodossa `••••••`:

- kortin omat salaisuudet, kuten kaikkialla;
- säilytetty arvo, jonka nimi kertoo sen olevan salaisuus, kuten `token` tai
  `api_key`;
- otsakkeet `Authorization`, `Cookie`, `Set-Cookie`, `X-Api-Key` ja
  vastaavat;
- JSON-rungossa salasanan niminen kenttä, sekä tunnisteen, avaimen tai
  salaisuuden niminen kenttä, jonka arvo on vähintään 16 merkkiä.

<a id="one-card-on-the-api-and-in-the-browser"></a>

## Yksi kortti API:ssa ja selaimessa

Pyyntö ja sen vastauksen tarkistus ajetaan API:ssa missä tahansa kortissa.
Siksi verkkokortti voi kirjautua API:n kautta, antaa tunnisteen selaimelle ja
jatkaa sivuilla, ja myöhemmin muuttaa jotain API:n kautta ja tarkistaa, että
sivu näyttää sen:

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

Nämä toiminnot antavat arvon selaimelle. Ne eivät tarvitse elementtiä eivätkä
tekoälyä, ja ne ovat valmiiden toimintojen luettelossa:

| Valinnat | Mitä se tekee |
|---|---|
| `verb: set_cookie`, `value: session={{token}}` | Antaa sivustolle evästeen |
| `verb: set_storage`, `value: token={{token}}` | Lisää merkinnän sivuston local storageen |
| `verb: set_session_storage`, `value: token={{token}}` | Sama sen session storagelle |
| `verb: set_header`, `value: Authorization=Bearer {{token}}` | Lähettää otsakkeen jokaisen selaimen siitä lähtien tekemän pyynnön mukana, jokaiselle sivustolle |

Eväste ja storage-merkintä kuuluvat sivustolle: sille, jonka sivu on auki,
tai ennen ensimmäistä sivua kortin aloitusosoitteen sivustolle. Ennen
ensimmäistä sivua asetettu storage-merkintä kirjoitetaan kerran, kun sivuston
sivu ensimmäisen kerran avautuu, joten se, mitä sovellus tekee sille
myöhemmin, kuten poistaa sen uloskirjautuessa, pysyy.

API-kortissa selaimen vaihe nimeää verkkoalustan (`platform: web`), ja ajo
avaa silloin sille selaimen. Toiseen suuntaan ei tarvita mitään.

## Esimerkkikortit

Kuusi esimerkkikorttia ajetaan esittelysivustoa vastaan, joka vastaa polussa
`/api/`: `POST /api/login`, `GET /api/me`, `GET /api/records` ja
`/api/orders`.

| Kortti | Mitä se näyttää |
|---|---|
| **Example: Record shop API** | Kirjautuminen, tunnisteen säilyttäminen, tilauksen tekeminen ja sen lukeminen takaisin |
| **Example: Record shop API, response schema** | Rungon ja sen yhden kentän tarkistaminen JSON Schemaa vasten |
| **Example: Record shop API, response time, size and length** | Vastauksen kesto, koko, otsakkeet, luettelon kohteet, tekstin pituus |
| **Example: Record shop API, query params** | Kyselyparametrit valinnoissa, osoitteessa ja molemmissa |
| **Example: Record shop API, a data set** | Kortti, joka ajetaan kerran datansa jokaiselle riville: tyylilaji, montako levyä, mikä tulee ensin |
| **Example: Record shop, API and web** | API ja selain samassa kortissa |

## Datajoukko

API-kortilla on datarivejä kuten millä tahansa kortilla: se ajetaan kerran
jokaiselle riville, ja `{{column}}` tarkoittaa rivin arvoa osoitteessa,
kyselyarvossa, rungossa tai odotetussa arvossa. Rivi, jossa on tyhjä solu,
ohittaa vaiheen, joka käyttää sitä. Rivejä voi kirjoittaa, liittää tai tuoda
CSV-tiedostosta. Katso
[Datarivit](../cards.md#data-rows-one-card-many-values).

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

## Mitä API-kortit eivät vielä tee

- Tiedostoja ei voi ladata pyynnössä.
- Vapaa kortti ja tallennin toimivat vain selaimessa: API-kortti kirjoitetaan
  vaiheina.
- Pyyntöä ei toisteta, kunnes vastaus on haluttu. Toiminto `wait` kahden
  pyynnön välissä on tapa antaa palvelimelle aikaa.
