# Localisation

Fait partie de la [documentation de Sentinel en français](README.md).

Une fiche peut s'exécuter une fois par langue, chaque page étant vérifiée dans
chacune. Cela fonctionne comme les analyses d'accessibilité : pas d'étape pour
cela, pas d'IA. Activez **Vérifier la localisation** dans les paramètres de la
fiche, ou écrivez-le dans le fichier de la fiche :

```yaml
localization:
  languages:            # the first one is what the others are compared with
    - code: en-GB       # how browsers know the language; sets dates and numbers
      key: en           # what the app itself calls it (default: the code)
    - code: de-DE
      key: de
    - code: fr-FR
      key: fr
  switch: storage       # browser (default), storage, cookie or query
  name: i18nextLng      # the storage key, cookie or query parameter
  quoted: false         # storage only. true: the value is kept in quotes ("de")
  check: [untranslated, content, format]   # default: all three
  report_only: false    # true: list the problems, never fail
  ignore: [Acme]        # texts that need no translation
```

Chaque langue s'exécute dans un navigateur neuf dont la langue propre est le
code, donc rien de la langue précédente ne reste. En plus, `switch` dit où
l'application garde sa langue :

- `storage` : une valeur dans le localStorage du navigateur, placée là avant
  qu'un script de la page ne s'exécute. Certaines applications la gardent comme
  texte JSON, entre guillemets (`"de_DE"`), et ignorent une valeur sans eux :
  mettez `quoted: true` pour celles-là.
- `cookie` : un cookie pour le site de chaque étape Naviguer, posé avant que
  la page ne soit demandée. Un site qui choisit sa langue sur le serveur, comme
  Django avec `django_language`, en a besoin dès la toute première requête.
- `query` : un paramètre ajouté à l'adresse de chaque étape Naviguer.

Une étape peut aussi utiliser `{{language}}` (le code) et `{{language_key}}`
(le nom que lui donne l'application), par exemple pour choisir la langue dans
un menu.

Dans l'application web, les langues s'ajoutent depuis une liste
(`sentinel/languages.py`), ou en saisissant tout autre code qu'un navigateur
connaît. **Format de la valeur** écrit la valeur de l'application pour toutes
d'une seule façon (`de_DE`, `de` ou `de-DE`), et une valeur isolée peut être
corrigée dans sa case. La première langue de la liste est la référence.

Une vérification dont le texte attendu est une formulation, comme `the page says Sign in to your
account`, est écrite dans la première langue. Dans les autres langues, une
vérification du texte d'un élément, de chaque texte d'une liste ou du titre de
la page demande seulement qu'il y ait du texte, et son résultat dit ce qu'elle
a lu. Les valeurs, les nombres, les attributs, les adresses, les codes et les
textes qui viennent d'une ligne de données sont comparés comme toujours. Pour
comparer aussi la formulation dans une langue, donnez ce texte à l'étape :

```yaml
- type: assert
  text: the page says Sign in to your account
  options:
    check: text
    expected: Sign in to your account
    expected_in:          # by language code; "de" stands for every German
      de: Melden Sie sich bei Ihrem Konto an
      es: Inicia sesión en tu cuenta
    locator: {strategy: css, value: h1}
```

Marquez ces vérifications de formulation `soft: true`, pour qu'un texte faux
dans une langue ne fasse pas sauter les vérifications suivantes.

Une étape qui trouve son élément par sa formulation (un rôle avec un nom, un
libellé, un texte) ne peut pas le trouver dans une autre langue : ces étapes
ont besoin d'un localisateur qui ne dépend pas de la langue, comme un test id.

Après chaque étape réussie, les textes de la page sont lus : le texte visible,
et les textes indicatifs, infobulles, descriptions d'images et libellés pour
lecteurs d'écran écrits dans des attributs. Trois niveaux de problèmes sont
signalés :

| Niveau | Règle | Ce qu'elle trouve |
|---|---|---|
| `untranslated` | `same-as-source` | un texte qui se lit comme dans la première langue |
| | `translation-key` | une clé affichée au lieu d'un texte : `order.state.label`, `LOGIN_TITLE` |
| `content` | `placeholder` | un espace réservé qui n'a pas été rempli : `{{name}}`, `{0}`, `%s` |
| | `broken-characters` | un mauvais encodage du texte : `GrÃ¶ÃŸe`, `�` |
| | `html-as-text` | `&amp;` ou `<b>` affiché comme texte |
| | `cut-off` | un bouton, un lien, un libellé, un titre ou un en-tête de colonne qui ne tient pas |
| | `page-language` | l'attribut `lang` de la page nomme une autre langue |
| `format` | `date-format` | une date en chiffres avec le mauvais séparateur ou le mauvais ordre |
| | `time-format` | AM ou PM là où l'on utilise l'horloge de 24 heures |
| | `number-format` | le mauvais séparateur décimal ou des milliers |

La façon dont une langue écrit les dates et les nombres est demandée au
navigateur (`Intl`, qui porte les données Unicode CLDR), et non gardée ici
dans un tableau.

- Chaque problème est signalé une fois par langue. Dans les rapports, les
  vérifications apparaissent sous un titre par langue, à côté de l'étape après
  laquelle elles sont venues.
- Le texte dans les cellules d'un tableau compte comme des données et n'est
  pas comparé à la première langue. Les éléments marqués `translate="no"` sont
  entièrement laissés de côté.
- Les icônes dessinées par une police d'icônes (Material Symbols, Font Awesome)
  sont écrites sous leur nom, comme `expand_more` : elles sont laissées de
  côté. Un libellé gardé pour les lecteurs d'écran seulement est lu, mais
  jamais signalé comme coupé.
- Un texte fait seulement de termes `ignore`, de nombres, d'adresses ou de mots
  de moins de trois lettres n'est jamais « non traduit ».
- Un nombre qui peut se lire de deux façons (`1.234`) et la forme
  internationale de date (`2026-03-07`) ne sont jamais signalés.
- La vérification trouve le texte manquant et cassé. Elle ne peut pas juger si
  une traduction est bonne.
- Avec l'enregistrement vidéo activé, la vidéo gardée est celle de la dernière
  langue.

`cards/localization-demo.card.yaml` s'exécute sur une page de démonstration
dont la version allemande a un défaut de chaque sorte.

## Une page, sans fiche

**Localisation**, sous **Vérifications** dans le menu, vérifie une page web
sans fiche. Choisissez sa **Langue principale**, celle dans laquelle la page a
été écrite, et une ou plusieurs **Langues cibles**.
**Où l'app garde sa langue** et **Format de la valeur** fonctionnent comme
dans les réglages d'une fiche. **Vérifier la page** ouvre la page dans la
langue principale puis dans chaque langue cible, chacune dans un navigateur
neuf, et liste les problèmes langue par langue. **Garder comme fiche**
enregistre la vérification comme fiche avec ces langues, pour l'exécuter à
nouveau ou en CI.
