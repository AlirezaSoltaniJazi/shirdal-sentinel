# Étapes, localisateurs et vérifications

Fait partie de la [documentation de Sentinel en français](README.md).

## Stratégies de localisation

Claude ne fait que désigner un élément dans l'arborescence. Sentinel construit
ensuite les localisateurs lui-même, en essayant les stratégies dans cet ordre et
en ne gardant que celles dont la page réelle confirme qu'elles désignent
exactement cet élément :

`role` + name → `label` → `placeholder` → `alt` → `title` → `text` → `test_id` → `css` → `xpath`

Le premier survivant est le localisateur principal ; jusqu'à neuf autres sont
gardés comme solutions de repli, dix en tout. CSS et XPath peuvent chacun en
fournir plusieurs : un id, un attribut `name`, un `href`, des noms de classes
écrits à la main, le texte propre de l'élément et sa position sont autant de
prises différentes sur le même élément. Vous pouvez :

- changer l'ordre pour le projet : `locator_order` sous `[tool.sentinel]` ;
- imposer une stratégie pour une étape : **Détails → Stratégie de localisation**
  dans l'application web, ou `options: {strategy: css}` dans le fichier de la
  fiche ;
- écrire le localisateur vous-même et vous passer entièrement de Claude :

```yaml
- type: assert
  text: the logo is shown
  options:
    check: visible
    locator: {strategy: css, value: "#logo"}
```

Un localisateur que plusieurs étapes partagent est gardé une seule fois, sous un
nom : voir [Éléments enregistrés](saved-elements.md). Une étape indique alors
`element: its_name`.

À côté de `locator`, `fallbacks` prend une liste de localisateurs essayés quand
le premier ne trouve rien. L'[Inspector](inspector.md) trouve pour vous les
localisateurs d'un élément : appuyez sur l'élément dans une image de la page ou
de l'écran.

## À quelle vitesse une étape trouve son élément

Une exécution note, pour chaque étape qui cherche un élément, combien de temps
il a fallu pour que l'élément soit là et quel localisateur l'a trouvé.
**Localisateurs › Vitesse** l'affiche pour les 300 dernières exécutions : chaque
étape avec son temps habituel (le temps médian de ses exécutions), son plus lent
et le nombre d'exécutions dont viennent les temps, l'étape la plus lente en
premier. **Web**, **Android** et **iOS** montrent les étapes d'une plateforme,
et la recherche regarde dans la fiche, l'étape, le localisateur et l'élément
enregistré qu'une étape nomme.

- Le temps compte à partir du moment où l'étape a commencé à chercher. Sur une
  page qui se charge encore, il inclut l'attente de la page : il dit donc ce que
  l'étape a coûté à l'exécution, et une étape lente est souvent une page lente
  et non un localisateur lent.
- Une étape qui n'a trouvé son élément que par une solution de repli a pris au
  moins les deux secondes accordées au premier localisateur : une telle étape
  apparaît aussi dans l'onglet Réparations.
- Seules les exécutions où l'étape a réussi sont comptées. Une étape qui ne
  cherche aucun élément, comme une touche ou une requête, n'a pas de temps.

Pour comparer entre eux les localisateurs d'un élément, choisissez-le dans
l'[Inspector](inspector.md) et appuyez sur **Les chronométrer**.

## Assertions

`visible` `hidden` `enabled` `disabled` `checked` `unchecked` `focused` `text`
`each_text` `count` `attribute` `css` `background_image` `value` `url` `title`

Les valeurs sont comparées avec `contains` (par défaut), `equals`, `regex`,
`starts_with`, `ends_with`, `at_least` ou `at_most` ; `negate` inverse toute
vérification. Chaque assertion réessaie jusqu'à ce qu'elle tienne ou que le
délai expire, et un échec indique ce qui était attendu et ce qui était
réellement sur la page.

### Vérifications strictes et souples

Une vérification (une étape d'assertion ou d'accessibilité) est **stricte** par
défaut : quand elle échoue, les étapes suivantes sont sautées. Marquée
`soft: true`, son échec est noté et l'exécution continue, si bien qu'une
exécution signale chaque vérification souple qui échoue et pas seulement la
première. La fiche échoue dans les deux cas.

```yaml
- type: assert
  text: the heading says Orders
  soft: true
  options:
    check: text
    expected: Orders
    locator: {strategy: css, value: h1}
```

Dans l'application web, l'interrupteur se trouve sous les **Détails** de
l'étape. Gardez une vérification stricte quand la suite en dépend (la bonne page
s'est ouverte, la connexion a marché) et rendez-la souple quand elle peut être
fausse à elle seule (un libellé, un titre, un prix). `soft` ne fait pas partie
de ce que Claude a compilé : le changer ne recompile donc jamais une étape.
Seules les vérifications peuvent être souples, et une vérification qui n'a pas
pu s'exécuter du tout (jamais compilée, par exemple) arrête l'exécution même si
elle est souple.

## Extraction : enregistrer un tableau dans un fichier

Une étape d'extraction lit chaque ligne d'un tableau, d'une grille ARIA ou d'une
liste et écrit les colonnes que vous nommez dans un fichier. Claude ne choisit le
tableau et les colonnes qu'une fois ; la lecture elle-même est du code simple,
les rejeux ne coûtent donc rien.

- **Lignes :** les lignes qui n'apparaissent qu'au défilement sont lues en
  faisant défiler le tableau, et un bouton « page suivante » est suivi jusqu'à
  ce qu'il soit désactivé ou n'ajoute plus de lignes.
- **Colonnes :** un nom correspond à un en-tête qui lui est égal, qui commence
  par lui ou qui le contient, si bien que `Product ID` trouve
  `Product ID (Product)`.
- **Format :** l'extension du fichier décide : `.txt` (lignes séparées par des
  virgules, par défaut), `.csv`, `.tsv`, `.json` ou `.xlsx`. Un fichier Excel a
  une ligne d'en-tête en gras qui reste visible, un filtre sur chaque colonne,
  les nombres comme nombres et les adresses web comme liens.
- **Où :** `.sentinel/runs/<run>/<file>` (lié depuis l'exécution), et la copie
  la plus récente dans `.sentinel/exports/<card>/<file>`.

```yaml
- type: extract
  text: save the stock list
  options:
    locator: {strategy: css, value: '#stock'}
    columns: [Code, Title, Price]
    file: stock.csv
```

Une étape échoue quand une colonne nommée manque, ou quand le tableau n'a aucune
ligne (réglez `allow_empty: true` pour l'accepter).

Une extraction peut aussi enregistrer **les champs d'un formulaire** : une ligne
par champ, avec son libellé et sa valeur actuelle (« enregistre tous les champs
de l'enregistrement sous `{{product}}.record.json` »). Elle lit les champs de
texte, listes déroulantes, cases à cocher et interrupteurs, et sur les
formulaires Power Apps pilotés par modèle (Dynamics 365) aussi les recherches et
les valeurs en lecture seule. Dans un fichier de fiche, c'est `what: fields`.

### Résultats de recherche et autres blocs répétés

Les résultats de recherche ne sont en général pas un tableau : chaque résultat
est un bloc à part. Avec `what: records`, vous indiquez quel bloc est un
enregistrement et où se trouve la valeur de chaque colonne à l'intérieur. Cela
s'écrit à la main ; Claude n'intervient pas.

```yaml
- type: extract
  text: save the flats
  options:
    what: records
    locator: {strategy: css, value: '#results'}   # the element around all results
    row: article.result                            # one result
    cells:
      Site: =Demo lets                 # always this text
      Title: a.title                   # text of the first match in the result
      Link: a.title@href               # an attribute; a link comes out in full
      Id: '@data-id'                   # an attribute of the result itself
      Rent: .price || .cost | number   # first place that holds something; the number only
    file: flats.xlsx
```

Une liste qui charge plus de résultats au défilement est défilée jusqu'au bout,
et un bouton `next_page` est suivi comme pour un tableau. Si une fenêtre
surgissante s'ouvre sur les résultats et masque ce bouton, Échap est pressée et
le clic retenté une fois.

Une extraction d'enregistrements prend quatre options de plus :

| Option | Ce qu'elle fait |
|---|---|
| `key: Id` | La colonne qui distingue les résultats. Un résultat qui revient, par exemple en copie mise en avant, est enregistré une fois. Sans clé, les résultats rigoureusement identiques sont enregistrés une fois. |
| `drop_if: {Description: 'room to rent'}` | Écarte les résultats dont la colonne correspond au motif (une expression régulière, sans tenir compte de la casse). |
| `at_most: {Rent: 1600}` | Écarte les résultats dont la colonne contient un nombre plus grand. Une valeur qui n'est pas un nombre passe. |
| `append: true` | Ajoute au fichier que cette exécution a déjà enregistré, pour une fiche qui cherche plusieurs fois, par exemple une fois par ligne de données. Une nouvelle exécution commence un nouveau fichier. Nécessite `.xlsx`, `.csv`, `.tsv` ou `.json`. |

### Taper touche par touche

`verb: type` appuie sur les touches d'une valeur une à une, en commençant dans le
champ que vous nommez. Utilisez-le pour une valeur répartie sur plusieurs cases
d'un caractère, comme un code de vérification à six chiffres : la page passe à
la case suivante après chaque touche, ce qu'un `fill` normal ne déclenche pas.

```yaml
- type: action
  text: type the code {{code}} into the code boxes
  options:
    verb: type
    locator: {strategy: css, value: '#otp-box-0'}
    value: '{{code}}'
```

<a id="actions-on-the-browser-itself"></a>

### Actions sur le navigateur lui-même

Certaines actions ne portent pas sur un élément. Elles n'ont besoin ni de
localisateur ni d'IA, et l'éditeur de fiche les propose comme **Action toute
faite** dans les Détails d'une étape :

| Options | Ce qu'elle fait |
|---|---|
| `verb: reload` | Recharge la page (un rechargement simple, comme F5) |
| `verb: hard_reload` | La recharge sans le cache du navigateur (un rechargement forcé) |
| `verb: clear_cookies` | Oublie tous les cookies ; avec `value: name`, seulement celui-là |
| `verb: network`, `value: offline` | Change la connexion : `strong`, `medium`, `weak` ou `offline` |
| `verb: scroll_to`, `value: bottom` | Fait défiler en haut (`top`) ou en bas (`bottom`) de la page ; avec un localisateur, jusqu'à cet élément |
| `verb: wait`, `value: 5` | Attend ce nombre de secondes |
| `verb: set_cookie`, `set_storage`, `set_session_storage`, `set_header` | Donne au navigateur une valeur qu'une étape API a gardée : voir [Fiches API](api-cards.md#one-card-on-the-api-and-in-the-browser) |

### Attendre

- **Attente implicite.** Chaque étape attend son élément, et chaque
  vérification attend d'être vraie, jusqu'au délai de l'étape :
  `[tool.sentinel.browser] timeout_ms` (10 secondes), ou le
  `session: {wait: 30}` propre à une fiche, en secondes.
- **Attente explicite.** Une étape peut avoir son propre délai : `timeout: 60`
  sur l'étape, en secondes. Utilisez-le pour la seule étape lente, ou pour
  qu'une vérification abandonne plus tôt. Cela ne recompile pas l'étape.
- **Attendre que.** Une action qui attend qu'un élément soit `visible`,
  `hidden`, `enabled` ou `disabled` :

  ```yaml
  - type: action
    text: wait until the spinner is gone
    timeout: 45
    options:
      verb: wait_until
      value: hidden
      locator: {strategy: css, value: .spinner}
  ```

  Pour attendre un texte, un nombre de lignes ou une adresse, utilisez une étape
  d'assertion : elle attend déjà d'être vraie.
- **Attente fixe.** `verb: wait` fait une pause d'un nombre de secondes.
  Préférez les autres : une attente fixe est soit trop courte, soit une perte
  de temps.

### Étapes qui n'ont peut-être rien à faire

Une action écrite à la main peut être marquée `optional: true`. Quand son élément
n'est pas sur la page au bout de cinq secondes, l'étape est omise et l'exécution
continue. Utilisez-la pour ce qui n'apparaît que parfois, comme une question sur
les cookies :

```yaml
- type: action
  text: choose Reject all if the cookie question shows
  options:
    verb: click
    locator: {strategy: css, value: '#reject-all'}
    optional: true
```

### Sauter un travail déjà fait

Une vérification écrite à la main peut être marquée `skip_rest: true`. Elle
demande alors si le travail de cette ligne est déjà fait. Quand la vérification
est vraie en moins de cinq secondes, les étapes suivantes sont sautées pour
cette ligne, et la ligne compte comme sautée, pas comme échouée ; la fiche
réussit quand même. Quand elle n'est pas vraie, l'exécution continue.
Utilisez-la dans les fiches qui ajoutent des données, pour qu'une deuxième
exécution laisse tranquille ce que la première a ajouté :

```yaml
- type: assert
  text: skip the row when the list already has product {{product}}
  options:
    check: visible
    locator: {strategy: css, value: '[role="row"]:has-text("{{product}}")'}
    skip_rest: true
```

Faites chercher la chose elle-même par la vérification, pas un signe de son
absence. Une page lente ou cassée passe alors à l'étape suivante et y échoue, au
lieu d'être prise pour un travail fait. La page de la fiche et celle de
l'exécution indiquent combien de lignes ont été sautées, et « Exécuter les
lignes échouées la dernière fois » les laisse de côté.

## Autoréparation

Quand un localisateur principal ne correspond plus, les solutions de repli sont
essayées et l'étape est signalée comme *réparée* au lieu de réussir en silence.
Aucune IA n'intervient : l'élément est sur la page, Sentinel calcule donc un
nouveau jeu de localisateurs pour lui et l'enregistre comme changement
**proposé**. La fiche n'est pas touchée.

Les changements proposés sont listés sur la page **Localisateurs** (et par
`uv run sentinel locators`) sous forme de diff : localisateurs ajoutés, gardés
et retirés, plus ce qui a changé sur l'élément lui-même, comme son texte ou son
id. **Approuver** écrit les nouveaux localisateurs dans la fiche ; **Rejeter**
garde les anciens et le même changement n'est plus proposé.

```bash
uv run sentinel locators                # what is waiting
uv run sentinel locators approve 3      # or: approve all
uv run sentinel locators reject 3
```

Chaque version de chaque élément est gardée dans `.sentinel/locators.db`, un
petit magasin de documents : la page (origine et chemin), l'élément (balise,
texte, id, id de test, classes, etc.) et ses localisateurs classés. Le fichier
de la fiche reste la source de vérité pour les rejeux : la CI et les collègues
n'ont besoin que des fiches.

Si tous les localisateurs sont morts, l'étape échoue ; avec `--sentinel-heal`,
Claude retrouve l'élément, l'étape est retentée et marquée **À revoir** jusqu'à
ce que quelqu'un approuve le nouveau localisateur.

## Comparer deux systèmes

Pour vérifier qu'un système contient les mêmes données qu'un autre, et
l'aligner là où ce n'est pas le cas :

1. **Lire les deux.** Créez deux fiches libres avec les mêmes lignes de données,
   une par système, qui ouvrent un enregistrement et enregistrent ses champs
   sous `{{product}}.<form>.json`. Une ligne dont l'enregistrement n'existe pas
   échoue.
2. **Comparer.** `uv run sentinel compare <trusted-card> <other-card>` compare
   les fichiers de même nom et affiche quels champs diffèrent et quels
   enregistrements manquent à l'autre système. Il écrit `differences.csv`, et
   sous `by-field` un petit tableau par champ avec les colonnes `product`,
   `value` (ce qu'a le système de confiance) et `current`.
   `--ignore "Created On" Owner` laisse des champs de côté.
3. **Appliquer.** Pour chaque champ à corriger, créez une fiche qui le règle,
   avec `{{product}}` et `{{value}}` dans sa description, et importez le tableau
   de ce champ comme ses lignes de données. Rien n'est changé tant que vous
   n'exécutez pas une telle fiche : les différences peuvent donc être revues
   d'abord.

La comparaison est une simple lecture de fichiers : pas de navigateur, pas d'IA.
