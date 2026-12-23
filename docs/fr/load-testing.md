# Tests de charge

Fait partie de la [documentation de Sentinel en français](README.md).

Un test de charge exécute une [fiche API](api-cards.md) avec de nombreux
utilisateurs virtuels à la fois et mesure comment le serveur tient : à quelle
vitesse il répond, à quelle fréquence il échoue et combien de requêtes par
seconde il traite. Les seuils de la fiche disent ce qui est suffisant : une
exécution réussit ou échoue donc comme n'importe quel autre test, sur votre
ordinateur ou en CI.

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

## Comment un utilisateur virtuel exécute une fiche

Chaque utilisateur virtuel est un client à part entière. Il exécute les étapes
de la fiche de la première à la dernière, marque une pause et recommence,
jusqu'à la fin de l'exécution :

- Il a sa propre session : les cookies que pose un serveur restent donc avec
  cet utilisateur.
- Il garde sa connexion au serveur ouverte entre les requêtes, comme le fait un
  navigateur ou une application : seule sa première requête prend donc le temps
  de se connecter. Quand le serveur ferme la connexion, la requête suivante en
  ouvre une nouvelle. Une requête perdue parce que le serveur a fermé la
  connexion au moment où elle arrivait est envoyée une fois de plus quand c'est
  sans danger (`GET`, `HEAD`, `PUT`, `DELETE`, `OPTIONS`), et le rapport dit
  combien il y en a eu ; toute autre compte comme échouée. Une exécution simple
  de la fiche ouvre une connexion pour chaque requête.
- Une valeur gardée avec `save` est utilisée par les étapes qui suivent, comme
  dans une exécution simple. Chaque passage commence sans rien de gardé.
- Une vérification d'une réponse qui échoue marque comme échouée la requête qui
  la précède. Une vérification stricte termine le passage de l'utilisateur ; une
  vérification souple le laisse continuer.
- Les lignes de données sont réparties entre les utilisateurs, une ligne par
  passage.

Seules des requêtes, des vérifications d'une réponse et des actions `wait`
peuvent faire partie d'une exécution de charge : aucun navigateur ne s'ouvre et
aucune IA n'est utilisée. Une exécution de charge envoie bien plus de requêtes
qu'une exécution simple : une fiche qui modifie des données, par exemple en
passant des commandes, les modifie donc de nombreuses fois.

## Les paramètres de charge d'une fiche

La partie `load:` d'une fiche dit comment elle est exécutée sous la charge.
Sans elle, toute fiche API peut quand même être exécutée sous la charge avec
les paramètres habituels, et la commande peut changer chacun d'eux.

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

| Paramètre | Ce que c'est | Par défaut |
|---|---|---|
| `shape` | Comment le nombre d'utilisateurs évolue pendant l'exécution : voir le tableau ci-dessous | `load` |
| `users` | Le nombre d'utilisateurs virtuels | `10` |
| `duration` | Combien de temps les utilisateurs sont maintenus : `30s`, `5m`, `1h` ou `1h30m` | la durée habituelle de la forme |
| `ramp_up` | Le temps que mettent les utilisateurs à démarrer, l'un après l'autre à un rythme régulier | `10s` |
| `ramp_down` | Le temps qu'ils mettent à s'arrêter à la fin | `0s` |
| `think` | Une pause entre les passages d'un utilisateur : `1s`, ou `1s-3s` pour une pause aléatoire | `0s` |
| `rows` | `turn` distribue les lignes de données dans l'ordre, `random` en choisit une à chaque passage | `turn` |
| `thresholds` | Les limites que toute l'exécution doit respecter pour réussir | aucune |
| `requests` | Des seuils pour une seule requête, désignée par sa ligne telle que la fiche l'écrit | aucun |
| `max_errors` | L'exécution s'arrête après ce nombre de requêtes échouées | jamais |
| `stages` | Pour la forme `custom` : les parties de l'exécution, l'une après l'autre | aucune |

## Formes d'une exécution

| Forme | Ce que font les utilisateurs | À quoi elle répond | Durée habituelle |
|---|---|---|---|
| `smoke` | Un seul utilisateur pendant un court moment | La fiche fonctionne-t-elle, avant une exécution plus importante ? Une seule erreur la fait échouer | 30 s |
| `load` | Ils montent jusqu'au nombre voulu, s'y maintiennent, puis redescendent | Le serveur s'en sort-il bien avec le trafic qu'il attend ? | 5 min |
| `stress` | Ils montent jusqu'au nombre voulu, puis à 1,5, 2 et 3 fois ce nombre, puis y reviennent | Où cède-t-il, et se rétablit-il ensuite ? | 10 min |
| `spike` | Un dixième des utilisateurs, puis tous d'un coup, puis de nouveau un dixième | Survit-il à une affluence soudaine ? | 5 min |
| `soak` | Les utilisateurs sont maintenus longtemps | Ralentit-il ou a-t-il des fuites au fil des heures ? | 1 h |
| `breakpoint` | De plus en plus d'utilisateurs, jusqu'à `users`, tant qu'aucun seuil n'est franchi | Combien peut-il encaisser ? | 10 min, ou jusqu'à ce qu'il cède |
| `custom` | Les phases que la fiche indique | Tout le reste | celle des phases |

Une exécution de stress présente chaque partie séparément : on peut ainsi
comparer les temps au plus fort de la charge et les temps une fois revenu au
nombre habituel d'utilisateurs. Une exécution de point de rupture regarde les
cinq dernières secondes, une fois par seconde, et s'arrête au premier seuil
qu'elles franchissent. Elle indique combien d'utilisateurs étaient actifs à ce
moment et combien de requêtes par seconde le serveur traitait. Elle réussit si
aucun seuil n'a été franchi jusqu'à `users` ; il lui faut donc un seuil sur les
temps ou les erreurs : `rps` ne compte pas pendant la montée, puisqu'elle
commence avec un seul utilisateur.

Dans une exécution personnalisée, chaque phase amène régulièrement les
utilisateurs à son propre nombre, dans son propre temps. Une phase sans durée y
passe d'un coup :

```yaml
load:
  shape: custom
  stages:
  - {duration: 0, users: 10}
  - {duration: 2m, users: 10}
  - {duration: 1m, users: 40}
  - {duration: 2m, users: 40}
```

## Seuils

| Seuil | Ce qu'il mesure | Respecté quand |
|---|---|---|
| `avg`, `p50`, `p90`, `p95`, `p99`, `max` | Le temps d'une réponse : `800ms`, `1.5s`, ou un simple nombre de millisecondes | il est au plus de cette valeur |
| `errors` | La part des requêtes qui ont échoué, comme `1%` | elle est au plus de cette valeur |
| `rps` | Les requêtes par seconde sur toute l'exécution | elles atteignent au moins cette valeur |

`p95: 800ms` signifie que 95 réponses sur 100 sont arrivées en 800 ms ou moins.
Une requête échoue quand aucune réponse n'arrive, quand son statut n'est pas
celui que l'étape attend, quand une valeur n'a pas pu être gardée ou quand une
vérification de sa réponse a échoué.

Sans aucun seuil, une exécution ne peut pas échouer à cause de la vitesse ou
des erreurs, et le rapport le dit. `sentinel check` en avertit aussi, et
signale un seuil sous `requests` qui ne nomme aucune requête de la fiche.

## La commande

Elle prend une fiche ou plusieurs, par identifiant ou par fichier, ou un
dossier : toutes les fiches qu'il contient et qui ont des paramètres de charge.
S'il y en a plusieurs, elles s'exécutent l'une après l'autre, et la pire décide
de la façon dont la commande se termine. Une fiche du dossier qui ne peut pas
être lue arrête la commande avant la première exécution, tout comme deux fiches
avec le même identifiant, puisque le rapport de l'une remplacerait celui de
l'autre. `Ctrl+C` laisse de côté les fiches qui suivent celle en cours.

| Option | Ce qu'elle fait |
|---|---|
| `--shape` | Utilise cette forme à la place de celle de la fiche |
| `--users`, `--duration`, `--ramp-up`, `--think` | Change l'un des paramètres de charge de la fiche pour cette exécution |
| `--env ENVIRONMENT` | L'environnement, sous Données de test, dont la fiche lit les valeurs |
| `--allow-production` | Exécute même si l'environnement s'appelle `Production`, `prod` ou `live` |
| `--max-users N` | Le nombre maximal d'utilisateurs autorisés à la fois, à la place du paramètre |
| `--export FORMATS` | Écrit aussi le rapport en `html`, `json`, `csv` ou `junit` : un seul format, ou plusieurs séparés par des virgules |
| `--export-to FOLDER` | L'endroit où écrit `--export`. Sans elle : `load-report` |
| `--json FILE` | Écrit aussi le rapport dans ce fichier |
| `--compare RUN` | Échoue quand l'exécution est moins bonne qu'une précédente : `baseline`, l'identifiant d'une exécution conservée, le fichier JSON d'un rapport, ou un dossier qui en contient |
| `--tolerance SHARE` | De combien `--compare` laisse le p95 et le débit se dégrader. Sans elle : `20%` |
| `--set-baseline` | Compare les exécutions suivantes de la fiche à celle-ci, si elle réussit |
| `--quiet` | Supprime la ligne affichée chaque seconde pendant l'exécution |

Pendant l'exécution, une ligne par seconde dit où elle en est, combien
d'utilisateurs sont actifs, combien de requêtes par seconde reçoivent une
réponse et le p95 des cinq dernières secondes. `Ctrl+C` arrête l'exécution, et
le rapport montre ce qui a été fait jusque-là.

La commande se termine par `0` quand l'exécution a réussi, par `1` quand elle a
échoué et par `2` quand elle n'a pas pu démarrer, par exemple pour une fiche
qui s'exécute dans un navigateur ou un secret qui n'est pas défini.

## Le rapport

Chaque exécution est conservée dans un fichier sous `.sentinel/load/`, et la
commande affiche où. Il contient :

- le résultat, la forme, le nombre maximal d'utilisateurs, la durée et la
  raison de la fin ;
- les requêtes, les échecs, le débit et les temps de toute l'exécution ;
- la même chose pour chaque requête de la fiche ;
- chaque seuil avec sa limite, ce qui a été mesuré et s'il a été respecté ;
- les erreurs, par type et par requête, avec leur nombre, le moment de la
  première et un message de chacune, les secrets étant masqués comme dans tout
  rapport ;
- chaque seconde de l'exécution : utilisateurs, requêtes, échecs, p50, p95 et
  p99 ;
- chaque partie de l'exécution, pour une forme qui en a plusieurs ;
- pour une exécution de point de rupture, l'endroit où le serveur a cédé ;
- à quel point l'ordinateur qui envoyait la charge était occupé.

Les utilisateurs s'exécutent tous dans un seul processus Python, qui travaille
sur un cœur à la fois. Quand ce cœur a été occupé pendant la plus grande partie
de l'exécution, le rapport le dit : les temps peuvent alors montrer les limites
de l'ordinateur qui a envoyé la charge plutôt que celles du serveur. Lancez-y
moins d'utilisateurs, ou ajoutez une pause entre les passages. Quand il s'est
trouvé à court de connexions, si bien que certaines requêtes ne l'ont jamais
quitté, ces erreurs sont nommées à part et le rapport le dit : lancez moins
d'utilisateurs, ou laissez-le ouvrir plus de fichiers à la fois (`ulimit -n`).

## Les exécutions au fil du temps

La page **Performances** de l'application web liste toutes les exécutions de
charge conservées : celles de l'application web, celles de la commande et les
rapports ajoutés avec **Importer un rapport**, comme le fichier JSON d'un job
de CI. Filtrez-les par fiche, forme, environnement et résultat. Pour une seule
fiche, elle trace l'évolution du p95, des échecs et du débit d'une exécution à
l'autre, chacun avec son seuil.

**Exécutions à conserver**, dans les paramètres, vaut aussi pour les exécutions
de charge : après une exécution, les rapports les plus anciens au-delà de ce
nombre sont supprimés. Une référence reste.

## Est-ce plus lent qu'avant ?

Un seuil dit ce qui est suffisant. Pour remarquer que le serveur a ralenti
alors qu'il reste suffisant, comparez une exécution à une précédente :

```bash
uv run sentinel load record-shop-api-load --set-baseline
uv run sentinel load record-shop-api-load --compare baseline
```

La première commande fait de son exécution la référence de la fiche, si elle
réussit. Dans l'application web, **En faire la référence** sur un rapport fait
la même chose. La seconde échoue quand son exécution est moins bonne que la
référence :

| Mesure | Moins bonne quand |
|---|---|
| Le p95, de toute l'exécution et de chaque requête | il est plus long de plus de 20 %, et d'au moins 10 ms |
| Les requêtes par seconde | il y en a plus de 20 % de moins |
| Les échecs | leur part augmente de plus de 1 point de pourcentage |
| Le nombre maximal d'utilisateurs, pour deux exécutions `breakpoint` | il y en a plus de 20 % de moins. Rien d'autre ne décide alors |

Une exécution `breakpoint` qui a franchi un seuil peut aussi être la référence.
Comparée à une autre du même type, elle n'échoue que si le serveur a supporté
moins d'utilisateurs qu'avant.

`--tolerance 10%` change ces 20 %. Les autres temps sont montrés à côté et ne
décident pas. Deux exécutions dont la forme, l'environnement ou le nombre
d'utilisateurs diffère peuvent aussi être comparées, et le rapport dit qu'elles
ne sont pas semblables.

Dans l'application web, **Comparer avec** sur un rapport met côte à côte deux
exécutions quelconques d'une fiche, leurs graphiques superposés.

Un job de CI démarre sans les exécutions du précédent. Gardez le rapport d'une
bonne exécution dans le dépôt, et comparez avec lui. Si on lui donne un
dossier, chaque fiche est comparée au fichier qui porte son nom :

```bash
uv run sentinel load cards --quiet --export json --export-to load-baseline
uv run sentinel load cards --quiet --compare load-baseline
```

Créez-le sur le même type d'ordinateur que celui qui s'y compare : un portable
et un runner de CI n'envoient pas la même charge.

## Des limites pour des exécutions sans danger

- Une exécution refuse un environnement nommé `Production`, `prod` ou `live`,
  sauf si `--allow-production` dit que c'est voulu : un test de charge ralentit
  un service pour ses vrais utilisateurs.
- Une exécution démarre au plus 500 utilisateurs à la fois. Changez ce nombre
  pour le projet dans `pyproject.toml`, ou pour une seule exécution avec
  `--max-users` :

```toml
[tool.sentinel.load]
max_users = 1000
```

## Le rapport dans un fichier

`--export` écrit le rapport pour que d'autres le lisent ou travaillent avec.
Dans l'application web, **Enregistrer sous** sur la page d'un rapport donne les
mêmes fichiers.

```bash
uv run sentinel load record-shop-api-load --export html,csv --export-to reports
```

| Format | Fichiers | Ce qu'il contient |
|---|---|---|
| `html` | `<card>.html` | Une page avec les seuils, les graphiques et les tableaux. Elle n'a pas besoin de réseau, et s'imprime en PDF depuis un navigateur |
| `json` | `<card>.json` | Tout le rapport. `format` augmente quand une de ses parties change de sens |
| `csv` | `<card>-requests.csv`, `<card>-timeline.csv` | Les chiffres de chaque requête, et l'exécution seconde par seconde |
| `junit` | `<card>.junit.xml` | Un test pour l'exécution et un pour chaque seuil, pour un serveur de CI qui affiche des résultats de tests |

Les secrets y sont masqués comme dans le rapport lui-même.

## En CI

La commande se termine par `1` quand un seuil est franchi, et le job échoue
donc avec elle. Si on lui donne un dossier, elle exécute l'une après l'autre
toutes les fiches qu'il contient et qui ont des paramètres de charge :

```bash
uv run sentinel load cards --env Staging --quiet --export html,json,junit
```

Pour GitHub Actions, `sentinel ci` écrit un workflow qui fait cela :

```bash
uv run sentinel ci load
```

`sentinel-load.yml` est lancé à la main et une fois par semaine, pas à chaque
push : une exécution de charge prend des minutes et ralentit le serveur qu'elle
interroge. Il montre les chiffres sur la page du job et garde les rapports
comme artefact. L'action qu'il utilise accepte `load: true`, `cards`,
`environment`, et d'autres options de la commande dans `args`, comme
`--users 50 --duration 2m`. Pour soumettre les pull requests aux seuils,
ajoutez `pull_request:` au `on:` du workflow, avec une `--duration` courte, ou
`--shape smoke`.

## Fiche d'exemple

**Example: Record shop API, load test** se connecte, cherche dans les disques
et lit le compte comme cinq clients à la fois pendant vingt secondes, sur le
site de démonstration. Démarrez ce site avec `uv run sentinel demo`, ou avec
l'application web, qui le sert. Dans une exécution simple, la fiche parcourt
ses étapes une fois.

## Ce que les tests de charge ne font pas encore

- Tous les utilisateurs s'exécutent sur un seul ordinateur.
