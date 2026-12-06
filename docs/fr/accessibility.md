# Accessibilité

Fait partie de la [documentation de Sentinel en français](README.md).

L'accessibilité est vérifiée avec [axe-core](https://github.com/dequelabs/axe-core),
qui s'exécute dans la page et n'a besoin d'aucune IA.

## Niveaux

WCAG a trois niveaux, et chacun inclut ceux en dessous : **A** (le minimum),
**AA** (ce que demandent la plupart des lois et des contrats) et **AAA** (le
plus strict). Il a aussi des versions, dont chacune garde les règles des
précédentes. Chaque combinaison peut être choisie :

| | A | AA | AAA |
|---|---|---|---|
| WCAG 2.0 | `wcag2a` | `wcag2aa` | `wcag2aaa` |
| WCAG 2.1 | `wcag21a` | `wcag21aa` (par défaut) | `wcag21aaa` |
| WCAG 2.2 | `wcag22a` | `wcag22aa` | `wcag22aaa` |

`best-practice` exécute les conseils d'axe-core qui ne font pas partie de
WCAG.

Une analyse ne trouve que ce qu'un outil peut trouver. axe-core 4.12, la
version fournie aujourd'hui, a environ 60 règles pour le niveau A, 7 pour AA et
3 pour AAA, donc une analyse AAA réussie couvre une petite partie de ce que
demande AAA. Il n'a pas de règles propres pour 2.2 A, dont l'analyse est donc
la même que 2.1 A.

## Une étape Accessibilité

Une étape Accessibilité analyse la page à ce point de la fiche. La formulation
fixe la norme et la gravité qui fait échouer l'étape (`minor`, `moderate`,
`serious`, `critical`) : `page meets WCAG 2.2 AAA`, `no serious accessibility
problems`. Une version absente signifie 2.1 et un niveau absent AA. Dans
l'application web, les **Détails** de l'étape ont une liste pour la norme et
une pour ce qui fait échouer. Les options donnent un contrôle plus fin :

```yaml
- type: accessibility
  text: the checkout form is accessible
  options:
    standard: wcag22aa
    fail_on: serious
    scope: "#checkout"
    disabled_rules: [color-contrast]
```

## Vérifier pendant l'exécution de la fiche

Une fiche peut aussi faire analyser par chaque exécution les pages qu'elle
visite, sans étape pour cela. Activez **Vérifier l'accessibilité pendant
l'exécution de la fiche** dans ses paramètres, ou écrivez-le dans le fichier de
la fiche :

```yaml
accessibility:
  standard: wcag21aa      # any standard from the table above
  fail_on: serious        # default: minor, so any problem fails the card
  report_only: false      # true: list the problems, never fail
  scan: pages             # pages: each new page or screen. steps: also after
                          # every step that acts, which finds dialogs and is slower
```

- Une page compte comme nouvelle quand son adresse, son titre ou ses intitulés
  ont changé. C'est regardé après chaque étape, car la page suivante arrive
  souvent un instant après le clic, alors qu'une vérification l'attend déjà.
- Un problème fait échouer la fiche, mais ses étapes vont quand même jusqu'au
  bout.
- Chaque problème (une règle enfreinte par un élément) est signalé une fois par
  exécution, même quand sa page est rouverte pour chaque ligne de données.
- Dans les rapports, les analyses apparaissent à côté de l'étape après laquelle
  elles sont venues, marquées d'un signe plus, et comptent dans le tableau de
  bord comme n'importe quelle étape Accessibilité.
- Les analyses s'exécutent quand les étapes sont rejouées, pas pendant que
  Claude élabore les étapes d'une fiche libre.

Pour analyser avec n'importe quelle fiche sans la modifier :

```bash
uv run sentinel run my-card --accessibility wcag22aa
uv run pytest cards --sentinel-accessibility wcag21aaa
```

Chaque violation est signalée avec sa gravité, les éléments concernés et un
lien vers la correction.

## Une page, sans fiche

**Accessibilité**, sous **Vérifications** dans le menu, analyse une page web
sans fiche. Saisissez son adresse, choisissez la **Session du navigateur**
(une vierge, ou un profil enregistré pour atteindre une page derrière une
connexion) et la **Norme et niveau**, puis appuyez sur **Vérifier la page**.
La page s'ouvre dans le navigateur où une fiche s'exécute, hors de vue sauf si
**Afficher sa fenêtre** est activé, et ses problèmes sont listés comme dans le
rapport d'une exécution. **Garder comme fiche** enregistre la vérification
comme fiche avec une étape Naviguer et l'analyse activée, pour l'exécuter à
nouveau ou en CI.

## L'application web elle-même

Les pages de Sentinel sont tenues à ce qu'il vérifie sur les autres sites. Un
test analyse chaque page avec la même analyse qu'une fiche, pour WCAG 2.2 aux
niveaux A et AA et pour ce que l'analyse appelle les bonnes pratiques, avec le
côté clair et le côté sombre du thème, et s'attend à ce qu'elle ne trouve rien.

- **Clavier.** Chaque page s'utilise sans souris. Le premier appui sur Tab
  affiche **Aller au contenu**, qui saute la barre du haut et le menu. Ce qui
  a le focus est entouré d'un anneau. Une fiche et une exécution s'ouvrent
  depuis leur nom, qui est un lien ; une ligne du journal réseau s'ouvre
  depuis son chemin.
- **L'Inspector.** L'image d'une page ou d'un écran demande un pointeur.
  **Tous les éléments** en dessous liste les mêmes éléments, et chaque ligne
  s'atteint avec Tab et se choisit avec Entrée.
- **Lecteurs d'écran.** Une page dit sa langue, a un titre principal, et chaque
  bouton qui ne montre qu'une icône a un nom.
- **Couleur.** Le texte garde un contraste de 4,5 pour 1 ou plus sur chaque
  thème, et un résultat est indiqué par une icône et un mot autant que par une
  couleur. **Paramètres › Apparence** propose des couleurs pour les personnes
  daltoniennes : voir [Paramètres](settings.md#appearance).
- **Mouvement.** Un navigateur qui demande moins de mouvement reçoit des pages
  qui n'apparaissent pas en fondu et ne bougent pas.

Une analyse ne peut pas tout juger : savoir si un nom a du sens, ou si l'ordre
de la touche Tab suit le sens d'une page, demande une personne.
