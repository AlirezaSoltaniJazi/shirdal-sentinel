# Fiches

Fait partie de la [documentation de Sentinel en français](README.md).

## Types de fiches

Quand vous créez une fiche, vous choisissez comment l'écrire.

**Étapes.** La fiche décrite plus haut : vous écrivez une étape par ligne et
choisissez son type. C'est elle qui donne le plus de contrôle et consomme le
moins de tokens.

**Description libre.** Vous écrivez le test avec vos propres mots :

```yaml
name: 'Example: Record shop, free description'
kind: free
start_url: http://127.0.0.1:8765
description: |
  Search for Box. The top 5 record titles should contain "box".
  Then show only records that are in stock and check that 5 records are listed.
```

Avec **Compile & run**, Claude parcourt la description sur la vraie page, une
instruction à la fois. Chaque instruction est vérifiée, exécutée et enregistrée
comme une étape compilée ordinaire, si bien que les exécutions suivantes la
rejouent sans IA. À savoir :

- La compilation coûte plus cher que pour une fiche à étapes : un appel à Claude
  par étape produite, chacun portant toute la description. La fiche de
  démonstration ci-dessus a pris sept étapes et environ 0,20 $ une seule fois.
- Une vérification qui échoue est notée et le reste de la description s'exécute
  quand même, de sorte que les étapes enregistrées couvrent toute la
  description.
- Si une action échoue, ou si Claude ne peut pas continuer, la fiche reste non
  compilée et la compilation suivante repart de la description.
- Modifier la description (ou l'URL de départ) rend les étapes périmées ; elles
  sont refaites à la compilation suivante.
- Les étapes sont en lecture seule. **Convertir en fiche à étapes** dans le menu
  de la fiche vous les confie pour les modifier à la main.
- Soyez précis sur les valeurs et les éléments. « Vérifie que les résultats ont
  l'air corrects » ne donne à Claude rien à vérifier.

## Fiches permanentes et personnelles, groupes et favoris

**Une nouvelle fiche est personnelle.** Elle est enregistrée dans
`cards/local/`, un dossier que git ne voit jamais, et n'existe donc que sur
votre ordinateur. Chacun peut garder ses propres fiches sans les committer.

**Une fiche permanente est pour tout le monde.** Activez **Fiche permanente** en
créant une fiche, ou plus tard dans ses **Paramètres de la fiche**. Sentinel
déplace le fichier dans `cards/`, le dossier que vous committez. Désactivez
l'interrupteur et le fichier retourne dans `cards/local/`. La fiche garde son
identifiant, si bien que son adresse et son historique d'exécutions restent les
mêmes. Les fiches d'exemple fournies avec Sentinel sont permanentes.

| | Dossier | Committé |
|---|---|---|
| Fiche personnelle (par défaut) | `cards/local/` | Non |
| Fiche permanente | `cards/` | Oui |

Une fiche permanente fait partie de votre prochain commit. Vérifiez d'abord
qu'elle ne contient ni mot de passe ni donnée privée : `uv run sentinel check`
signale les étapes qui pourraient taper un secret. Tenez les mots de passe hors
du fichier grâce aux **Secrets** de la fiche : voir
[Secrets et variables](secrets-and-variables.md#secrets-and-variables).

**Groupes.** Donnez à une fiche un **Groupe** dans ses paramètres. Le tableau
affiche alors un onglet pour ce groupe après **Tous**. Un onglet existe tant
qu'une fiche est dans le groupe. Le groupe est enregistré dans le fichier de la
fiche, si bien qu'une fiche permanente apporte son groupe avec elle.

**Le menu à trois points.** Chaque fiche du tableau en a un. Il permet d'ajouter
la fiche à un groupe, de la retirer de son groupe, d'ajouter ou de retirer des
tags et de supprimer la fiche, sans l'ouvrir.

**Favoris.** Cliquez sur l'étoile d'une fiche. Vos favoris ont leur propre
onglet. Ils sont enregistrés dans `.sentinel/favorites.json` et n'appartiennent
donc qu'à vous.

**Rechercher, trier et filtrer.** Au-dessus des fiches d'un onglet se trouvent
un champ de recherche, un ordre de tri et des rangées de puces. Les fiches
peuvent être triées par nom, date de création, dernière exécution, résultat,
durée ou nombre d'étapes. Le bouton à côté indique dans quel sens elles vont,
par exemple « Plus récentes d'abord », et un clic inverse l'ordre. Les puces
filtrent par résultat de la dernière exécution, par tag et selon ce qu'est une
fiche : permanente ou personnelle, une description libre, à compiler, avec des
lignes de données ou vérifiant l'accessibilité. Les puces de résultat et de tag
élargissent le choix (échouée ou arrêtée) ; les autres le restreignent. Chaque
puce indique combien de fiches de l'onglet se trouvent derrière elle. Votre
choix est gardé dans le navigateur. « Date de création » suit la date de
création du fichier de la fiche.

Les deux dossiers peuvent être changés dans `pyproject.toml` :

```toml
[tool.sentinel]
cards_dir = "cards"              # permanent cards
local_cards_dir = "cards/local"  # personal cards
```

`uv run pytest cards` et `uv run sentinel run` exécutent les fiches des deux
dossiers. En CI, seules les fiches permanentes existent.

<a id="data-rows-one-card-many-values"></a>

## Lignes de données : une fiche, plusieurs valeurs

Donnez à une fiche un petit tableau et elle s'exécute une fois par ligne.
Écrivez les noms de colonnes comme marqueurs `{{column}}` là où vont les
valeurs, dans la description d'une fiche libre ou dans les étapes d'une fiche à
étapes. Dès qu'une fiche utilise un marqueur, un tableau **Lignes de données**
apparaît sur sa page avec une colonne par marqueur. Tapez les lignes ou utilisez
**Importer un CSV** : le fichier doit avoir les noms de colonnes sur sa première
ligne (virgules, points-virgules ou tabulations entre les valeurs), et une
colonne correspond à un marqueur quand les noms concordent à la casse, aux
espaces et à la ponctuation près, si bien que `Music Genre` remplit
`{{music_genre}}`. Les colonnes que la fiche n'utilise pas sont laissées de
côté, et les lignes entièrement vides sont supprimées à l'enregistrement de la
fiche.

```yaml
description: |-
  Open https://shop.example/window
  Click "New window item", type {{code}} into the Product field,
  select the record with the same code and click Save.
  Check that the message says: Saved {{code}}
data:
- {code: R-1002}
- {code: R-1005}
```

- **Coût :** Claude compile la fiche avec la première ligne seulement. Les
  valeurs de la ligne sont ensuite remplacées à nouveau par les marqueurs, si
  bien que toutes les autres lignes sont rejouées sans IA.
- **Les lignes sont indépendantes :** une ligne qui échoue n'arrête pas les
  lignes suivantes. La page de l'exécution et le rapport pytest regroupent les
  étapes par ligne.
- **Pas de devinette :** un élément identifié seulement par la valeur d'une
  ligne, comme l'entrée correspondante d'une liste de recherche, est trouvé par
  cette seule valeur. Si la valeur ne correspond à rien, ou à plusieurs entrées,
  l'étape échoue au lieu d'agir sur une autre entrée.
- **Limites :** les valeurs de moins de 3 caractères ne sont pas remplacées en
  retour, et les fiches avec lignes de données ne proposent pas de réparations
  de localisateurs.

### Remplir des formulaires à partir des lignes de données

Une fiche qui remplit un formulaire a en général une colonne par champ, et
chaque ligne n'a pas forcément quelque chose pour chaque champ.

- **Une cellule vide laisse le champ tel quel.** Chaque étape qui utilise cette
  colonne est omise pour cette ligne et signalée « Omise ». Une étape peut
  nommer une colonne seulement dans son libellé (« ouvre la ligne {{country}} »)
  pour se lier à cette cellule.
- **`<empty>` vide le champ.** Utilisez-le dans une cellule quand la valeur doit
  être effacée, pas ignorée. Il fonctionne pour les champs de texte.
- **Les listes déroulantes** se règlent avec une seule étape `select`, que la
  page utilise une vraie liste ou un bouton qui ouvre une liste d'options.
  L'option doit avoir exactement le libellé donné ; si elle n'est pas proposée,
  l'étape échoue.
- **Les cases à cocher et interrupteurs** se règlent avec `check` et une valeur :
  `Yes` coche, `No` décoche, quel que soit l'état d'avant.
- **Beaucoup de colonnes :** écrivez une fiche à étapes avec une étape par
  champ. Chaque étape est compilée avec sa seule colonne, si bien que « Box »
  comme unité ne réécrit jamais le nom de champ « Pieces per Box ».

```yaml
- type: action
  text: choose {{unit}} in the Units of Measure dropdown
  options:
    verb: select
    value: '{{unit}}'
    locator: {strategy: role, value: combobox, name: Units of Measure}
- type: action
  text: set the Open for Orders switch to {{orders}}
  options:
    verb: check
    value: '{{orders}}'
    locator: {strategy: role, value: switch, name: Open for Orders}
```

Les étapes écrites avec un localisateur comme celles-ci n'ont besoin d'aucune
IA.

## Exécuter des fiches

```bash
uv run pytest cards                         # replay everything, no AI
uv run pytest cards -m "smoke and not external"   # card tags are pytest markers
uv run pytest cards -m "not android and not ios"   # leave out the cards that need a device
uv run pytest cards --sentinel-compile      # let Claude compile new or edited steps
uv run pytest cards --sentinel-heal         # let Claude repair broken locators
uv run pytest cards --sentinel-headless     # hide the browser for every card
uv run pytest cards --sentinel-headed       # show it for every card
uv run pytest cards --sentinel-browser firefox    # another browser for this session
uv run pytest cards --sentinel-device iphone-15   # another device for this session
uv run pytest cards/prices.card.yaml --sentinel-from-row 61   # start at data row 61
uv run pytest cards/prices.card.yaml --sentinel-rows 13,130   # only these data rows
uv run pytest cards --sentinel-accessibility wcag22aa   # also scan every page
uv run sentinel run record-shop-demo        # same thing, by card id
```

Une étape nouvelle ou modifiée échoue avec « needs compiling » sauf si
`--sentinel-compile` est donné, si bien qu'une exécution en CI ne peut jamais
dépenser de tokens par accident. Le résumé du terminal montre les tokens et le
coût de chaque session.

### Mettre en pause et arrêter une exécution

Pendant qu'une fiche s'exécute dans l'application web, sa ligne d'état a
**Pause** et **Arrêter**. Les deux prennent effet avant l'étape suivante :
l'étape en cours se termine toujours d'abord.

- **Pause** retient l'exécution avec le navigateur ouvert ; **Continuer** passe
  à l'étape suivante.
- **Arrêter** met fin à l'exécution. L'exécution reçoit quand même son rapport,
  marqué *Arrêtée*, et le navigateur se ferme normalement, si bien qu'un profil
  enregistré garde sa connexion.
- Après l'arrêt d'une fiche avec lignes de données, **Reprendre à la ligne N**
  démarre une nouvelle exécution à la ligne interrompue. Le menu ⋮ propose
  **Exécuter à partir d'une ligne choisie…** pour commencer n'importe où.
- Quand des lignes ont échoué, **Relancer les N lignes échouées** rejoue
  seulement ces lignes. Le menu ⋮ a la même action, tirée de la dernière
  exécution de la fiche.

Ce qu'une exécution enregistre, et quand :

| Quoi | Quand |
|---|---|
| Fichiers écrits par les étapes d'extraction | aussitôt, étape par étape, dans `.sentinel/exports/<card-id>/` et le dossier de l'exécution |
| Étapes compilées par Claude | quand la ligne sur laquelle elles ont été compilées est terminée |
| Captures d'écran | aussitôt |
| Le rapport de l'exécution (page Exécutions) | quand l'exécution se termine ou est arrêtée |

Arrêter ne perd donc jamais les fichiers déjà enregistrés. Seule une exécution
tuée de l'extérieur (le processus se termine, l'ordinateur se met en veille)
perd son rapport ; ses fichiers restent.

## Recherche et filtres

**Rechercher** dans la barre du haut parcourt les fiches (nom, groupe, tags,
description, textes des étapes), les sections du guide, les pages de
l'application et les profils enregistrés. Entrée ouvre le premier résultat.

La page Exécutions filtre par fiche, résultat, période, et par exécutions
réparées, ayant utilisé Claude, ayant une vidéo ou exécutées en plusieurs
langues. La page Localisateurs filtre par fiche, étape, page ou localisateur, et
par statut. Le tableau de bord peut être restreint à un groupe, à des tags ou à
des fiches par nom. La page Profils filtre par nom, page de départ, et selon
qu'une fiche utilise le profil.

## Tableau de bord

La page Tableau de bord résume les 7, 30 ou 90 derniers jours : nombre
d'exécutions, taux de réussite par rapport à la période précédente, durée
moyenne, dépenses Claude, exécutions par jour selon le résultat, un tableau de
santé par fiche (taux de réussite, dépenses Claude, résultats récents, une
marque *Instable* quand les résultats basculent sans cesse), les étapes qui
arrêtent le plus souvent les exécutions, et les règles d'accessibilité le plus
souvent enfreintes.

Le tableau des fiches commence par la fiche exécutée en dernier, en haut.
Cliquez sur le titre d'une colonne pour trier selon elle, et cliquez à nouveau
pour inverser l'ordre ; le choix est mémorisé.

L'usage de tokens et le coût sont notés pour chaque exécution : dans la liste
des exécutions, sur la page de l'exécution (par étape compilée), dans la barre
d'état de la fiche après une exécution et dans le résumé de terminal de pytest.
Un rejeu n'affiche aucun coût car il n'appelle aucune IA.
