# Karty API

Součást [dokumentace Sentinelu v češtině](README.md).

Karta API volá server za aplikací a kontroluje, co odpovídá. Neotevře se
žádný prohlížeč a nepoužije se žádná AI: každý krok je vypsaný a karta s
deseti požadavky proběhne za mnohem méně než sekundu.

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

Ve webové aplikaci zvolte na stránce Karty **API** a stiskněte **Nová
karta**. **Podrobnosti** kroku mají formulář pro tohle všechno a pod ním
stejné volby jako YAML. Nastavení karty API nemá nic o prohlížeči: žádné
okno, relaci, zařízení ani kontroly stránek. Objeví se, když krok karty běží
v prohlížeči.

## Krok požadavku

Text kroku může říct metodu a adresu: `GET /api/records`. Volby říkají zbytek
a mají přednost před textem.

| Volba | Co to je |
|---|---|
| `method`, `url` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `HEAD` nebo `OPTIONS`, a celá adresa nebo cesta začínající `/` |
| `headers` | Hlavičky požadavku, název a hodnota |
| `query` | Parametry dotazu: hodnoty přidané k adrese za `?`, například `{genre: Jazz, q: kind of}`. Hodnota nahradí stejnojmennou zapsanou v adrese a mezera nebo diakritika se zapíše tak, jak to adresa potřebuje |
| `body` | Mapování nebo seznam se posílá jako JSON. Text se posílá tak, jak je napsán |
| `form` | Posílá se jako vyplněný formulář, místo těla |
| `status` | Stav, který odpověď musí mít: `200`, skupina jako `2xx`, několik (`200, 201`) nebo `any`. Bez něj projde každý stav pod 400 |
| `save` | Hodnoty uchované z odpovědi: název a místo, kde je jeho hodnota |
| `redirects: false` | Přesměrování je odpovědí a nesleduje se |

Relace trvá jednu kartu a drží cookies mezi jejími požadavky, jak by to dělal
klient API. Jak dlouho požadavek čeká na odpověď, je výslovné čekání kroku,
nebo čas karty a projektu.

Hodnota v těle JSON, která musí být číslo a pochází ze zástupného symbolu, se
píše jako text: `body: '{"quantity": {{amount}}}'`. V mapování pošle
`quantity: '{{amount}}'` text `"5"`.

## Kontroly odpovědi

Krok kontroly s jednou z těchto kontrol se dívá na odpověď na požadavek před
ním:

| `check` | Co porovnává | Ve výchozím stavu porovnává |
|---|---|---|
| `status` | Stavový kód. `expected` může být `200`, `2xx` nebo `200, 201` | přesně |
| `header` | Hlavičku s názvem `name` | obsahuje |
| `body` | Celé tělo, nebo s `name` jedno pole těla JSON | obsahuje; pole přesně |
| `schema` | Schéma těla JSON, nebo s `name` jednoho jeho pole: musí odpovídat JSON Schema v `schema` | odpovídá nebo ne |
| `time` | Jak dlouho odpověď trvala, v milisekundách | nejvýše |
| `size` | Kolik bajtů má tělo | nejvýše |

`name` je místo pole: `user.name`, `items[0].id`, `items[-1].id` pro poslední
položku, `items.length` pro počet položek seznamu a `title.length` pro počet
znaků textu. `match`, `negate`, `skip_rest` a měkká kontrola fungují jako u
kontroly na stránce. Bez `expected` musí hlavička nebo pole jen existovat.
Hodnoty se porovnávají přesně, včetně velkých písmen, pokud krok neříká
`ignore_case: true`.

Kontrola schématu bere [JSON Schema](https://json-schema.org). To říká, která
pole tam musí být a jakého druhu, a běh uvede každé místo, kde se odpověď
liší:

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

## Uchování hodnoty pro následující kroky

`save` uchová hodnoty odpovědi pod názvem a každý pozdější krok karty jednu
použije jako `{{name}}`, v požadavku, kontrole nebo kroku v prohlížeči.

| Místo | Co obsahuje |
|---|---|
| `body.token`, `body.items[0].id` | Pole těla JSON |
| `body` | Celé tělo |
| `header.Location` | Hlavičku |
| `cookie.session` | Cookie, které nastavil server |
| `status`, `time`, `size`, `url` | Stavový kód, milisekundy, bajty těla, adresu, která odpověděla |

Požadavek, jehož hodnota tam není, selže a řekne kterou. Každý řádek dat
začíná bez uchovaných hodnot. `sentinel check` hlásí hodnotu použitou před
krokem, který ji uchovává.

## Co zpráva ukazuje z požadavku

Stránka běhu ukazuje každý požadavek s jeho odpovědí: hlavičky a tělo na obou
stranách. Neúspěšný požadavek se vypíše i v terminálu. Tajemství se ukazují
jako `••••••`:

- vlastní tajemství karty, jako všude;
- uchovaná hodnota, jejíž název říká, že je tajemstvím, například `token`
  nebo `api_key`;
- hlavičky `Authorization`, `Cookie`, `Set-Cookie`, `X-Api-Key` a
  podobné;
- v těle JSON pole pojmenované jako heslo, a pole pojmenované jako token,
  klíč nebo tajemství, jehož hodnota má 16 znaků nebo víc.

<a id="one-card-on-the-api-and-in-the-browser"></a>

## Jedna karta v API a v prohlížeči

Požadavek a kontrola jeho odpovědi běží přes API v jakékoli kartě. Webová
karta se tak může přihlásit přes API, předat token prohlížeči a pokračovat na
stránkách, a později něco přes API změnit a zkontrolovat, že to stránka
ukazuje:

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

Tyto akce předávají hodnotu prohlížeči. Nepotřebují žádný prvek ani AI a jsou
v seznamu hotových akcí:

| Volby | Co dělá |
|---|---|
| `verb: set_cookie`, `value: session={{token}}` | Dá webu cookie |
| `verb: set_storage`, `value: token={{token}}` | Vloží záznam do local storage webu |
| `verb: set_session_storage`, `value: token={{token}}` | Totéž pro jeho session storage |
| `verb: set_header`, `value: Authorization=Bearer {{token}}` | Posílá od té chvíle hlavičku s každým požadavkem prohlížeče, na každý web |

Cookie a záznam ve storage patří webu: tomu, jehož stránka je otevřená, nebo
před první stránkou tomu ze startovní URL karty. Záznam ve storage nastavený
před první stránkou se zapíše jednou, když se poprvé otevře stránka toho
webu, takže co s ním aplikace potom udělá, například ho při odhlášení
odstraní, zůstane.

V kartě API krok v prohlížeči uvádí webovou platformu (`platform: web`) a běh
pro něj pak otevře prohlížeč. Opačným směrem není potřeba nic.

## Ukázkové karty

Šest ukázkových karet běží proti ukázkovému webu, který odpovídá pod
`/api/`: `POST /api/login`, `GET /api/me`, `GET /api/records` a
`/api/orders`.

| Karta | Co ukazuje |
|---|---|
| **Example: Record shop API** | Přihlášení, uchování tokenu, odeslání objednávky a její zpětné přečtení |
| **Example: Record shop API, response schema** | Kontrolu těla a jednoho jeho pole proti JSON Schema |
| **Example: Record shop API, response time, size and length** | Čas, který odpověď trvala, její velikost, hlavičky, položky seznamu, délku textu |
| **Example: Record shop API, query params** | Parametry dotazu ve volbách, v adrese, a v obou |
| **Example: Record shop API, a data set** | Jednu kartu spuštěnou jednou na každý řádek jejích dat: žánr, kolik desek, která je první |
| **Example: Record shop, API and web** | API a prohlížeč v jedné kartě |

## Sada dat

Karta API má řádky dat jako každá jiná karta: běží jednou pro každý řádek,
přičemž `{{column}}` zastupuje hodnotu řádku v adrese, hodnotě dotazu, těle
nebo očekávané hodnotě. Řádek s prázdnou buňkou vynechá krok, který ji
používá. Řádky lze napsat, vložit nebo importovat ze souboru CSV. Viz
[Řádky dat](../cards.md#data-rows-one-card-many-values).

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

## Co karty API zatím nedělají

- V požadavku nelze nahrávat soubory.
- Volná karta a nahrávač fungují jen v prohlížeči: karta API se píše jako
  kroky.
- Požadavek se neopakuje, dokud jeho odpověď není ta žádaná. Akce `wait` mezi
  dvěma požadavky je způsob, jak dát serveru čas.
