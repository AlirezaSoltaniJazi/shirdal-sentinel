# Fiches API

Fait partie de la [documentation de Sentinel en français](README.md).

Une fiche API appelle le serveur derrière l'application et vérifie ce qu'il
répond. Aucun navigateur ne s'ouvre et aucune IA n'est utilisée : chaque étape
est écrite en entier, et une fiche de dix requêtes s'exécute en bien moins
d'une seconde.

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

Dans l'application web, choisissez **API** sur la page Fiches et appuyez sur
**Nouvelle fiche**. Les **Détails** d'une étape ont un formulaire pour tout
cela, et les mêmes options en YAML en dessous. Les paramètres d'une fiche API
n'ont rien sur un navigateur : pas de fenêtre, de session, d'appareil ni
d'analyses de pages. Ils apparaissent quand une étape de la fiche s'exécute
dans un navigateur.

## Une étape de requête

Le texte de l'étape peut dire la méthode et l'adresse : `GET /api/records`.
Les options disent le reste, et l'emportent sur le texte.

| Option | Ce que c'est |
|---|---|
| `method`, `url` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `HEAD` ou `OPTIONS`, et une adresse entière ou un chemin commençant par `/` |
| `headers` | Les en-têtes de la requête, nom et valeur |
| `query` | Les paramètres de requête : des valeurs ajoutées à l'adresse après `?`, comme `{genre: Jazz, q: kind of}`. Une valeur prend la place d'une du même nom écrite dans l'adresse, et une espace ou un accent est écrit comme une adresse le demande |
| `body` | Un dictionnaire ou une liste est envoyé en JSON. Un texte est envoyé tel qu'il est écrit |
| `form` | Envoyé comme un formulaire rempli, à la place d'un corps |
| `status` | Le statut que la réponse doit avoir : `200`, un groupe comme `2xx`, plusieurs (`200, 201`) ou `any`. Sans lui, tout statut en dessous de 400 passe |
| `save` | Des valeurs gardées de la réponse : un nom, et l'endroit où se trouve sa valeur |
| `redirects: false` | Une redirection est la réponse, et n'est pas suivie |

Une session dure le temps d'une fiche et garde les cookies entre ses requêtes,
comme le ferait un client de l'API. Le temps qu'une requête attend sa réponse
est l'attente explicite de l'étape, ou le temps de la fiche et du projet.

Une valeur d'un corps JSON qui doit être un nombre, et qui vient d'un espace
réservé, s'écrit comme du texte : `body: '{"quantity": {{amount}}}'`. Dans un
dictionnaire, `quantity: '{{amount}}'` envoie le texte `"5"`.

## Vérifications d'une réponse

Une étape de vérification avec l'une de ces vérifications regarde la réponse
de la requête qui la précède :

| `check` | Ce qu'elle compare | Compare par défaut |
|---|---|---|
| `status` | Le code de statut. `expected` peut être `200`, `2xx` ou `200, 201` | exactement |
| `header` | L'en-tête appelé `name` | contient |
| `body` | Le corps entier, ou avec `name` un champ d'un corps JSON | contient ; un champ exactement |
| `schema` | Le schéma d'un corps JSON, ou avec `name` d'un de ses champs : il doit correspondre au JSON Schema dans `schema` | correspond ou non |
| `time` | Le temps qu'a pris la réponse, en millisecondes | au plus |
| `size` | Le nombre d'octets du corps | au plus |

`name` est l'endroit d'un champ : `user.name`, `items[0].id`, `items[-1].id`
pour le dernier élément, `items.length` pour le nombre d'éléments d'une liste
et `title.length` pour le nombre de caractères d'un texte. `match`, `negate`,
`skip_rest` et une vérification souple fonctionnent comme pour une
vérification sur une page. Sans `expected`, un en-tête ou un champ doit
seulement être là. Les valeurs sont comparées exactement, majuscules comprises,
sauf si l'étape dit `ignore_case: true`.

Une vérification de schéma prend un [JSON Schema](https://json-schema.org). Il
dit quels champs doivent être là et de quelle sorte, et une exécution nomme
chaque endroit où la réponse diffère :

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

## Garder une valeur pour les étapes suivantes

`save` garde des valeurs d'une réponse sous un nom, et chaque étape suivante de
la fiche en utilise une comme `{{name}}`, dans une requête, une vérification ou
une étape dans le navigateur.

| Endroit | Ce qu'il contient |
|---|---|
| `body.token`, `body.items[0].id` | Un champ d'un corps JSON |
| `body` | Le corps entier |
| `header.Location` | Un en-tête |
| `cookie.session` | Un cookie que le serveur a posé |
| `status`, `time`, `size`, `url` | Le code de statut, les millisecondes, les octets du corps, l'adresse qui a répondu |

Une requête dont la valeur n'est pas là échoue, et dit laquelle. Chaque ligne
de données commence sans rien de gardé. `sentinel check` signale une valeur
utilisée avant l'étape qui la garde.

## Ce qu'un rapport montre d'une requête

La page de l'exécution montre chaque requête avec sa réponse : en-têtes et
corps des deux côtés. Une requête échouée est aussi affichée dans le terminal.
Les secrets sont montrés comme `••••••` :

- les propres secrets de la fiche, comme partout ;
- une valeur gardée dont le nom dit que c'est un secret, comme `token` ou
  `api_key` ;
- les en-têtes `Authorization`, `Cookie`, `Set-Cookie`, `X-Api-Key` et
  semblables ;
- dans un corps JSON, un champ nommé comme un mot de passe, et un champ nommé
  comme un jeton, une clé ou un secret dont la valeur fait 16 caractères ou
  plus.

<a id="one-card-on-the-api-and-in-the-browser"></a>

## Une fiche sur l'API et dans le navigateur

Une requête, et une vérification de sa réponse, passent par l'API dans
n'importe quelle fiche. Une fiche web peut donc se connecter via l'API,
transmettre le jeton au navigateur et continuer dans les pages, puis plus tard
changer quelque chose via l'API et vérifier que la page le montre :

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

Ces actions transmettent une valeur au navigateur. Elles n'ont besoin d'aucun
élément ni d'aucune IA, et figurent dans la liste des actions toutes prêtes :

| Options | Ce qu'elle fait |
|---|---|
| `verb: set_cookie`, `value: session={{token}}` | Donne un cookie au site |
| `verb: set_storage`, `value: token={{token}}` | Met une entrée dans le stockage local du site |
| `verb: set_session_storage`, `value: token={{token}}` | La même chose pour son stockage de session |
| `verb: set_header`, `value: Authorization=Bearer {{token}}` | Envoie un en-tête avec chaque requête que fait le navigateur à partir de là, vers chaque site |

Un cookie et une entrée de stockage appartiennent à un site : celui dont la
page est ouverte, ou avant la première page, celui de l'URL de départ de la
fiche. Une entrée de stockage posée avant la première page est écrite une
fois, quand une page de ce site s'ouvre pour la première fois, donc ce que
l'application en fait ensuite, comme la retirer à la déconnexion, reste.

Dans une fiche API, une étape dans le navigateur nomme la plateforme web
(`platform: web`), et l'exécution ouvre alors un navigateur pour elle. Dans
l'autre sens, il ne faut rien.

## Fiches d'exemple

Six fiches d'exemple s'exécutent sur le site de démonstration, qui répond sous
`/api/` : `POST /api/login`, `GET /api/me`, `GET /api/records` et
`/api/orders`.

| Fiche | Ce qu'elle montre |
|---|---|
| **Example: Record shop API** | Se connecter, garder le jeton, passer une commande et la relire |
| **Example: Record shop API, response schema** | Vérifier un corps, et un de ses champs, par rapport à un JSON Schema |
| **Example: Record shop API, response time, size and length** | Le temps qu'a pris une réponse, sa taille, ses en-têtes, les éléments d'une liste, la longueur d'un texte |
| **Example: Record shop API, query params** | Des paramètres de requête dans les options, dans l'adresse, et les deux |
| **Example: Record shop API, a data set** | Une fiche exécutée une fois par ligne de ses données : un genre, combien de disques, lequel vient en premier |
| **Example: Record shop, API and web** | L'API et le navigateur dans une seule fiche |

## Un jeu de données

Une fiche API a des lignes de données comme n'importe quelle autre fiche :
elle s'exécute une fois pour chaque ligne, avec `{{column}}` pour la valeur de
la ligne dans une adresse, une valeur de requête, un corps ou une valeur
attendue. Une ligne avec une cellule vide saute l'étape qui l'utilise. Les
lignes peuvent être saisies, collées ou importées d'un fichier CSV. Voir
[Lignes de données](../cards.md#data-rows-one-card-many-values).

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

## Ce que les fiches API ne font pas encore

- Des fichiers ne peuvent pas être envoyés dans une requête.
- Une fiche libre et l'enregistreur ne fonctionnent que dans un navigateur :
  une fiche API s'écrit en étapes.
- Une requête n'est pas répétée jusqu'à ce que sa réponse soit celle voulue.
  Une action `wait` entre deux requêtes est le moyen de laisser du temps à un
  serveur.
