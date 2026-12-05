# Secrets, variables et données de test

Fait partie de la [documentation de Sentinel en français](README.md).

<a id="secrets-and-variables"></a>

## Secrets et variables

Ce qui change d'un environnement à l'autre n'a pas sa place dans un fichier de
fiche : l'adresse de l'application, un compte, un mot de passe. Une fiche les
nomme, dit de quelle clé chacun est lu, et rien d'autre :

```yaml
name: Shop sign in
variables:
  address: SHOP_URL         # {{address}} in a step; shown in reports
secrets:
  password: SHOP_PASSWORD   # {{password}} in a step; shown as dots
steps:
  - type: navigate
    text: open {{address}}
    options: {url: "{{address}}"}
  - type: action
    text: type {{password}} into Password
```

Dans l'application web, c'est **Paramètres de la fiche › Secrets et
variables** : un nom, la clé, un interrupteur **Secret**, et où la valeur se
trouve sur cet ordinateur (jamais la valeur elle-même). Un nouveau nom est une
variable sauf si l'interrupteur est activé ; il s'active de lui-même pour un
nom comme `password` ou `API_KEY`. Il en va de même pour une nouvelle variable
sous Données de test.

### Une fiche, plusieurs environnements

La même fiche s'exécute sur n'importe quel environnement. Chaque environnement
donne aux mêmes clés ses propres valeurs, et une exécution lit l'environnement
en cours d'utilisation. La barre du haut de l'application web montre cet
environnement et en change ; en ligne de commande, c'est `--env` :

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

Une valeur peut être donnée à trois endroits. Dans `.env` et dans le shell,
une clé avec le préfixe d'un environnement n'appartient qu'à cet
environnement. Le préfixe est le nom de l'environnement en majuscules, avec
`_` pour tout ce qui n'est ni une lettre ni un chiffre, et deux `_` après :
`UAT__` pour UAT, `PRE_PROD__` pour Pre-prod.

```bash
# .env
SHOP_PASSWORD=...                              # the same in every environment
STAGING__SHOP_URL=https://staging.example.org  # in Staging only
UAT__SHOP_URL=https://uat.example.org          # in UAT only
```

Le premier de ces endroits qui a une valeur l'emporte :

| Ordre | Où | Utile pour |
|---|---|---|
| 1 | Le shell : `UAT__SHOP_URL`, puis `SHOP_URL` | La CI, et une exécution avec une autre valeur |
| 2 | `.env` avec le préfixe : `UAT__SHOP_URL` | Des valeurs par environnement, gardées dans un fichier. Git ignore le fichier. |
| 3 | **Données de test › Variables**, l'environnement en cours : votre propre valeur, puis la permanente | Des valeurs gardées dans l'application web |
| 4 | `.env` sans préfixe : `SHOP_URL` | Ce qui est pareil dans chaque environnement |

Le shell l'emporte donc sur les fichiers et l'application web, et une valeur
pour un environnement l'emporte sur une valeur pour tous. Chaque exécution
note son environnement : la page de l'exécution et le rapport du terminal
disent où elle a tourné.

- La valeur n'est mise dans une étape qu'au moment où l'étape est exécutée.
  Elle n'est jamais enregistrée dans la fiche, et Claude ne la reçoit jamais :
  une étape est compilée avec `{{password}}` dedans, et chaque valeur est
  retirée de ce qui est demandé à Claude.
- Les textes des étapes, les messages, le terminal, le fichier d'événements et
  l'historique des exécutions montrent `••••••` à sa place.
- Une fiche dont le secret n'a pas de valeur ne démarre pas : l'exécution
  échoue tout de suite et nomme la variable.
- Une variable est montrée telle quelle. Un secret est caché, de même qu'une
  variable que Données de test marque comme secret, quel que soit le nom que
  lui donne la fiche.
- `uv run sentinel check` signale une fiche dont les lignes de données ont
  encore une colonne au nom d'un secret ou d'une variable, et avertit pour
  ceux qu'aucune étape n'utilise.
- Les captures d'écran et les vidéos montrent ce que montre la page. Un champ
  de mot de passe montre des points ; un secret saisi dans un champ ordinaire
  peut y être lu.

### Variables par environnement

**Données de test › Variables** garde des valeurs dans l'application web, un
jeu par environnement. Choisissez un environnement dans la liste ou saisissez
votre propre nom.

La liste est un paramètre. Elle commence avec 21 environnements courants :
Development, Integration, QA, Regression, Staging, UAT, Acceptance,
Validation, Pre-prod, Release Candidate, Training, Demo, Sandbox, Performance,
Chaos, Security, Beta, Canary, Blue / Green, Mirror / Shadow et Production.
Chaque nom est un environnement à part ; aucun n'en remplace un autre.
Changez la liste pour les environnements de votre projet sous
**Paramètres › Environnements**, ou dans `pyproject.toml`, que toute l'équipe
partage alors :

```toml
[tool.sentinel.variables]
environments = ["Development", "UAT", "Validation", "Production"]
```

La liste dit seulement ce qui est proposé. Les environnements déjà ajoutés, et
leurs variables, ne sont pas changés par elle.

**Variables personnelles et permanentes.** Une variable est personnelle tant
que vous ne la rendez pas permanente, comme une fiche.

| | Enregistrée dans | Versionnée | Qui l'a |
|---|---|---|---|
| Variable personnelle (par défaut) | `.sentinel/variables.json` | Non | Vous |
| Variable permanente | `cards/variables.yaml` | Oui | Tous ceux qui ont le projet |

Activez **Permanente** pour ce dont toute l'équipe a besoin et qu'elle peut
voir, comme l'adresse de chaque environnement. Un secret ne peut jamais être
permanent : il se trouverait dans un fichier versionné. Votre propre valeur du
même nom prend la place d'une valeur permanente sur votre ordinateur, sans la
changer pour qui que ce soit d'autre.

**Import et export.** L'onglet Variables importe un fichier CSV et en exporte
un, pour qu'un jeu de variables puisse être transmis à un collègue ou gardé
comme point de départ. Les colonnes sont `environment`, `name`, `value`,
`secret` et `permanent` ; les deux dernières peuvent être omises :

```csv
environment,name,value,secret,permanent
Staging,SHOP_URL,https://staging.example.org,no,yes
Staging,SHOP_PASSWORD,change-me,yes,no
```

Un import ajoute les environnements nouveaux, remplace une variable du même
nom, et dit quelles lignes il a laissées de côté et pourquoi. Une ligne qui ne
dit ni yes ni no sous `secret` n'est un secret que si son nom le dit, comme
`SHOP_PASSWORD`. Un export laisse vides les valeurs des secrets sauf si vous
les demandez ; un fichier qui les contient a chaque mot de passe en clair.
**Fichier d'exemple** télécharge un petit fichier dans ce format.

Un environnement est celui par défaut : les exécutions le lisent. Un autre
peut être nommé pour une exécution :

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

Chaque variable a un nom, une valeur et un interrupteur **Secret**. Un secret
est enregistré chiffré (Fernet : AES avec un HMAC), n'est plus jamais montré
et est caché dans les exécutions. Une variable qui n'est pas un secret, comme
une adresse, est montrée telle quelle.

Les variables personnelles sont enregistrées dans `.sentinel/variables.json`,
que Git ignore, donc elles restent sur votre ordinateur. La clé qui ouvre les
secrets est gardée dans `~/.sentinel/keys/`, hors du projet : une copie du
dossier du projet ne l'emporte pas, et sans elle un secret doit être
enregistré à nouveau. `SENTINEL_KEY` peut contenir la clé à la place du
fichier. En CI, définissez des variables d'environnement des mêmes noms :
elles l'emportent sur ce qui est enregistré dans l'application web.

## Données de test

La page **Données de test** a deux onglets. **Variables** garde des valeurs
par environnement : voir « Secrets et variables ». **Personne inventée**
invente une personne pour remplir des formulaires : prénom et nom, numéro de
téléphone (avec et sans l'indicatif du pays), adresse, ville, code postal,
région, adresse e-mail, date de naissance, un UUID et un nombre aléatoire de
la longueur choisie, chacun avec un bouton Copier. Les noms et les adresses
viennent de la bibliothèque Faker et ont l'allure de ceux du pays choisi ;
35 pays sont proposés, ceux pour lesquels Faker a ses propres adresses et
numéros de téléphone. Les adresses e-mail utilisent `example.com`, un domaine
réservé aux exemples, sauf si vous donnez le vôtre. Les numéros de téléphone
suivent le modèle du pays mais ne sont pas vérifiés par rapport à un vrai plan
de numérotation.
