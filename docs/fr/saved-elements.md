# Éléments enregistrés

Fait partie de la [documentation de Sentinel en français](README.md).

Un localisateur vit dans l'étape qui l'utilise. Le même bouton dans dix fiches,
ce sont dix copies de son localisateur. Un élément enregistré garde le
localisateur une seule fois, sous un nom, et les étapes l'utilisent par ce nom.
Quand l'application change, l'élément est modifié à un seul endroit et chaque
étape qui le nomme suit.

Une application qui existe pour le web, Android et iOS a le même élément trois
fois, trouvé d'une façon différente sur chacun. Un élément enregistré contient
un localisateur pour chaque plateforme, ou un commun à toutes.

## La bibliothèque

**Localisateurs › Éléments enregistrés** liste la bibliothèque. **Tous**,
**Commun**, **Web**, **Android** et **iOS** montrent les éléments qui y ont un
localisateur, et la recherche regarde dans les noms, dans ce qu'est un élément
et dans les localisateurs.

- **Ajouter un élément** demande un nom, ce qu'est l'élément, et ses
  localisateurs pour chaque endroit : un par ligne, écrit
  `{strategy: test_id, value: search}`. Le premier est essayé en premier, les
  autres quand il ne trouve rien.
- **Commun** sert chaque plateforme qui n'a pas son propre localisateur. Le
  localisateur propre à une plateforme passe avant le commun.
- Les boutons d'une ligne copient `element: its_name` pour les options d'une
  étape, modifient l'élément et le suppriment. Une ligne indique combien
  d'étapes l'utilisent ; le nom d'un élément utilisé ne peut pas être changé.

Dans l'[Inspector](../inspector.md), **Enregistrer comme élément** enregistre
un élément choisi avec les localisateurs que l'Inspector a trouvés : pour la
plateforme sur laquelle il a été choisi, ou comme commun. Commun ne garde que
ce qui veut dire la même chose partout (un id, un libellé, un rôle, un texte,
un texte indicatif), car un chemin à travers l'écran d'une plateforme ne trouve
rien sur une autre. Enregistrer sous un nom qui existe ajoute cet endroit à
l'élément.

## Dans une fiche

Une étape nomme l'élément dans ses options :

```yaml
- type: action
  text: search for blue
  options: {verb: fill, value: blue, element: search_field}
- type: action
  text: press search
  options: {element: search_button}
- type: assert
  text: the status says 3 records
  options: {check: text, expected: 3 records, element: status}
```

Une telle étape n'utilise jamais Claude. Les mêmes étapes s'exécutent dans une
fiche web, une fiche Android et une fiche iOS : chacune trouve l'élément par le
localisateur de sa plateforme.

- Les localisateurs sont lus dans la bibliothèque **à chaque exécution de
  l'étape**, donc un changement dans la bibliothèque n'oblige à modifier ou
  recompiler aucune fiche.
- Une étape qui nomme un élément non enregistré, ou un élément sans
  localisateur pour sa plateforme et sans commun, échoue avec une ligne qui le
  dit. `sentinel check` dit la même chose avant une exécution.
- Une étape qui nomme un élément n'est pas réparée d'elle-même quand ses
  localisateurs ne correspondent plus : modifiez l'élément dans la
  bibliothèque.

## Le fichier

La bibliothèque est un fichier parmi les fiches, `cards/elements.yaml`, donc
elle est commitée et partagée comme les fiches. Elle peut être modifiée à la
main :

```yaml
search_button:
  about: The button that starts a search
  common:
  - {strategy: test_id, value: search_button}

search_field:
  web:
  - {strategy: role, value: searchbox, name: Search records}
  - {strategy: css, value: '#q'}
  android:
  - {strategy: test_id, value: search}
  ios:
  - {strategy: test_id, value: search}
```

Un endroit prend un localisateur ou une liste. Une fiche personnelle sous
`cards/local` lit le même fichier.

Essayé ici avec le site de démonstration et l'application de démonstration
Record Shop : des éléments ajoutés sur la page, une fiche web qui les nomme
exécutée sans IA, et une même série d'étapes exécutée sur les doublures d'un
appareil Android et d'un iPhone à partir d'une seule bibliothèque.
