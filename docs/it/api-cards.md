# Schede API

Fa parte della [documentazione di Sentinel in italiano](README.md).

Una scheda API chiama il server dietro l'app e verifica cosa risponde. Nessun
browser si apre e nessuna IA viene usata: ogni passo è scritto per intero, e
una scheda di dieci richieste gira in molto meno di un secondo.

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

Nell'app web, scegliete **API** nella pagina Schede e premete **Nuova
scheda**. I **Dettagli** di un passo hanno un modulo per tutto questo, e sotto
le stesse opzioni in YAML. Le impostazioni di una scheda API non hanno nulla
su un browser: nessuna finestra, sessione, dispositivo o analisi delle pagine.
Compaiono quando un passo della scheda gira in un browser.

## Un passo di richiesta

Il testo del passo può dire il metodo e l'indirizzo: `GET /api/records`. Le
opzioni dicono il resto, e valgono più del testo.

| Opzione | Che cos'è |
|---|---|
| `method`, `url` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `HEAD` o `OPTIONS`, e un indirizzo intero o un percorso che inizia con `/` |
| `headers` | Le intestazioni della richiesta, nome e valore |
| `query` | Parametri di query: valori aggiunti all'indirizzo dopo `?`, come `{genre: Jazz, q: kind of}`. Un valore prende il posto di uno con lo stesso nome scritto nell'indirizzo, e uno spazio o un accento viene scritto come un indirizzo lo richiede |
| `body` | Una mappa o un elenco viene inviato come JSON. Un testo viene inviato così com'è scritto |
| `form` | Inviato come un modulo compilato, al posto di un corpo |
| `status` | Lo stato che la risposta deve avere: `200`, un gruppo come `2xx`, più stati (`200, 201`) o `any`. Senza, passa ogni stato sotto 400 |
| `save` | Valori conservati dalla risposta: un nome, e il punto in cui si trova il suo valore |
| `redirects: false` | Un reindirizzamento è la risposta, e non viene seguito |

Una sessione dura per una scheda e tiene i cookie tra le sue richieste, come
farebbe un client dell'API. Quanto una richiesta aspetta la sua risposta è
l'attesa esplicita del passo, o il tempo della scheda e del progetto.

Un valore in un corpo JSON che deve essere un numero, e viene da un
segnaposto, si scrive come testo: `body: '{"quantity": {{amount}}}'`. In una
mappa, `quantity: '{{amount}}'` invia il testo `"5"`.

## Verifiche su una risposta

Un passo di verifica con una di queste verifiche guarda la risposta della
richiesta che lo precede:

| `check` | Cosa confronta | Confronta per impostazione predefinita |
|---|---|---|
| `status` | Il codice di stato. `expected` può essere `200`, `2xx` o `200, 201` | esattamente |
| `header` | L'intestazione chiamata `name` | contiene |
| `body` | Il corpo intero, o con `name` un campo di un corpo JSON | contiene; un campo esattamente |
| `schema` | Lo schema di un corpo JSON, o con `name` di un suo campo: deve rispettare il JSON Schema in `schema` | rispetta o no |
| `time` | Quanto ha impiegato la risposta, in millisecondi | al massimo |
| `size` | Quanti byte ha il corpo | al massimo |

`name` è il punto di un campo: `user.name`, `items[0].id`, `items[-1].id` per
l'ultimo elemento, `items.length` per il numero di elementi di un elenco e
`title.length` per il numero di caratteri di un testo. `match`, `negate`,
`skip_rest` e una verifica morbida funzionano come per una verifica su una
pagina. Senza `expected`, un'intestazione o un campo deve solo esserci. I
valori sono confrontati esattamente, maiuscole comprese, a meno che il passo
non dica `ignore_case: true`.

Una verifica di schema prende un [JSON Schema](https://json-schema.org). Dice
quali campi devono esserci e di che tipo, e un'esecuzione nomina ogni punto in
cui la risposta è diversa:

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

## Conservare un valore per i passi successivi

`save` conserva valori di una risposta sotto un nome, e ogni passo successivo
della scheda ne usa uno come `{{name}}`, in una richiesta, una verifica o un
passo nel browser.

| Punto | Cosa contiene |
|---|---|
| `body.token`, `body.items[0].id` | Un campo di un corpo JSON |
| `body` | Il corpo intero |
| `header.Location` | Un'intestazione |
| `cookie.session` | Un cookie impostato dal server |
| `status`, `time`, `size`, `url` | Il codice di stato, i millisecondi, i byte del corpo, l'indirizzo che ha risposto |

Una richiesta il cui valore non c'è fallisce, e dice quale. Ogni riga di dati
inizia senza nulla di conservato. `sentinel check` segnala un valore usato
prima del passo che lo conserva.

## Cosa mostra un report di una richiesta

La pagina dell'esecuzione mostra ogni richiesta con la sua risposta:
intestazioni e corpo da entrambe le parti. Una richiesta fallita viene
stampata anche nel terminale. I segreti sono mostrati come `••••••`:

- i segreti della scheda stessa, come ovunque;
- un valore conservato il cui nome dice che è un segreto, come `token` o
  `api_key`;
- le intestazioni `Authorization`, `Cookie`, `Set-Cookie`, `X-Api-Key` e
  simili;
- in un corpo JSON, un campo con il nome di una password, e un campo con il
  nome di un token, di una chiave o di un segreto il cui valore ha 16
  caratteri o più.

<a id="one-card-on-the-api-and-in-the-browser"></a>

## Una scheda sull'API e nel browser

Una richiesta, e una verifica sulla sua risposta, passano per l'API in
qualsiasi scheda. Così una scheda web può accedere tramite l'API, passare il
token al browser e proseguire nelle pagine, e più tardi cambiare qualcosa
tramite l'API e verificare che la pagina lo mostri:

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

Queste azioni passano un valore al browser. Non hanno bisogno di un elemento
né di IA, e sono nell'elenco delle azioni pronte:

| Opzioni | Cosa fa |
|---|---|
| `verb: set_cookie`, `value: session={{token}}` | Dà un cookie al sito |
| `verb: set_storage`, `value: token={{token}}` | Mette una voce nel local storage del sito |
| `verb: set_session_storage`, `value: token={{token}}` | Lo stesso per il suo session storage |
| `verb: set_header`, `value: Authorization=Bearer {{token}}` | Invia un'intestazione con ogni richiesta che il browser fa da lì in poi, a ogni sito |

Un cookie e una voce di storage appartengono a un sito: quello la cui pagina è
aperta, o prima della prima pagina quello dell'URL di partenza della scheda.
Una voce di storage impostata prima della prima pagina viene scritta una
volta, quando si apre per la prima volta una pagina di quel sito, così ciò che
l'app ne fa dopo, come toglierla all'uscita, resta.

In una scheda API, un passo nel browser nomina la piattaforma web
(`platform: web`), e l'esecuzione apre allora un browser per esso. Al
contrario non serve nulla.

## Schede di esempio

Sei schede di esempio girano sul sito dimostrativo, che risponde sotto
`/api/`: `POST /api/login`, `GET /api/me`, `GET /api/records` e
`/api/orders`.

| Scheda | Cosa mostra |
|---|---|
| **Example: Record shop API** | Accedere, conservare il token, fare un ordine e rileggerlo |
| **Example: Record shop API, response schema** | Verificare un corpo, e un suo campo, rispetto a un JSON Schema |
| **Example: Record shop API, response time, size and length** | Il tempo impiegato da una risposta, la sua dimensione, le sue intestazioni, gli elementi di un elenco, la lunghezza di un testo |
| **Example: Record shop API, query params** | Parametri di query nelle opzioni, nell'indirizzo, e in entrambi |
| **Example: Record shop API, a data set** | Una scheda eseguita una volta per riga dei suoi dati: un genere, quanti dischi, quale viene per primo |
| **Example: Record shop, API and web** | L'API e il browser in una sola scheda |

## Un insieme di dati

Una scheda API ha righe di dati come qualsiasi altra scheda: gira una volta
per ogni riga, con `{{column}}` al posto del valore della riga in un
indirizzo, un valore di query, un corpo o un valore atteso. Una riga con una
cella vuota salta il passo che la usa. Le righe si possono digitare, incollare
o importare da un file CSV. Vedi
[Righe di dati](../cards.md#data-rows-one-card-many-values).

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

## Cosa le schede API non fanno ancora

- Non si possono caricare file in una richiesta.
- Una scheda libera e il registratore funzionano solo in un browser: una
  scheda API si scrive come passi.
- Una richiesta non viene ripetuta finché la sua risposta non è quella voluta.
  Un'azione `wait` tra due richieste è il modo per dare tempo a un server.
