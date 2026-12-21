# Paramètres, coût et limites

Fait partie de la [documentation de Sentinel en français](README.md).

## Paramètres

Tous les paramètres se trouvent sous `[tool.sentinel]` dans `pyproject.toml`,
pour que l'application web, pytest et la CI les partagent. La page Paramètres
modifie les plus courants (le navigateur et son programme, l'appareil et la
taille de la fenêtre, l'attente implicite, la connexion internet, le user
agent, les captures d'écran, la vidéo, le modèle Claude, l'effort, le plafond
de dépenses, la taille du plan, les environnements proposés) et les réécrit
dans ce fichier, sans toucher au reste. Une fiche peut reprendre pour elle-même
le navigateur, l'appareil, la connexion, l'attente et le user agent.

<a id="appearance"></a>

## Apparence

L'onglet **Apparence** de la page Paramètres choisit l'aspect de l'application web et la
langue qu'elle parle. Ce choix est gardé pour le navigateur dans lequel vous
êtes, pas dans `pyproject.toml`, et s'applique tout de suite.

**Langue** propose l'anglais, le persan, l'arabe, le portugais, le
néerlandais, l'allemand, l'italien, le français, l'espagnol, le norvégien, le
suédois, le finnois et le tchèque, chacune présentée dans ses propres mots. Le
persan et l'arabe sont mis en page de droite à gauche.

- Chaque page est traduite, et le guide aussi. La documentation est traduite
  page par page : chaque langue a ses pages sous `docs/<code>/`, et une page
  pas encore traduite est liée en anglais. Ce qu'une exécution consigne reste
  en anglais : ce qu'une étape a fait et pourquoi elle a échoué sont gardés
  dans l'historique et lus dans la CI.
- Les traductions ont été écrites avec Claude et pas encore relues par des
  personnes qui parlent chaque langue. Une meilleure formulation est la
  bienvenue sous forme d'issue.

| Thème | Ses couleurs |
|---|---|
| **Shirdal** | Or sur noir, les couleurs du logo. Le thème principal |
| **Indigo** | L'aspect qu'avait Sentinel avant son logo |
| **Ocean** | Un bleu-vert calme |
| **Plum** | Un violet profond |
| **Slate** | Gris, sans couleur propre |

Chaque thème a un côté clair et un côté sombre ; l'interrupteur de la barre du
haut passe de l'un à l'autre. Le texte de chaque thème garde un contraste de
4,5 pour 1 ou plus avec ce sur quoi il repose, le niveau AA de WCAG, en clair
comme en sombre. C'est pourquoi l'or du logo remplit les boutons, avec un texte
sombre dessus, et qu'un or plus foncé est utilisé pour le texte sur une page
claire.

**Couleurs pour les personnes daltoniennes** change les couleurs des
résultats. Par habitude, réussi est vert et échoué est rouge, et environ un
homme sur douze ne distingue pas ce vert de ce rouge. Avec l'interrupteur
activé :

| Résultat | Par habitude | Pour les personnes daltoniennes |
|---|---|---|
| Réussi, prêt | Vert | Bleu |
| Échoué, manquant | Rouge | Orange |
| N'a pas pu s'exécuter, à regarder | Ambre | Violet sur une page claire, jaune sur une page sombre |

Celles-ci restent distinctes pour les trois types de daltonisme (pas de cônes
pour le rouge, pour le vert ou pour le bleu), ce qu'un test vérifie en
calculant comment chaque type les voit. Cela touche chaque page : les
pastilles d'un résultat, le bord d'une étape, le contrôle de santé, les
appareils, un localisateur modifié. Un résultat n'est jamais indiqué par la
couleur seule : chacun a aussi une icône et un mot. Les graphiques du tableau
de bord utilisent déjà des couleurs qui restent distinctes, et ne changent pas.

## Coût

Mesuré sur la fiche de démonstration avec le modèle par défaut de la CLI Claude
à ce moment-là (Opus 5.5) : environ 2 300–3 000 jetons en entrée et 170–300 en
sortie par étape compilée, soit environ 0,015–0,02 $. Les relectures ne coûtent
rien. Pour dépenser moins, choisissez un modèle plus petit :

```toml
[tool.sentinel.claude]
model = "haiku"
```

## Limites

- Les sites protégés contre les robots peuvent bloquer les navigateurs
  automatisés. DuckDuckGo refuse un navigateur headless (erreur 418) mais
  fonctionne dans un navigateur visible : gardez donc la fiche DuckDuckGo
  fournie avec une fenêtre. Google affiche un CAPTCHA dans les deux cas.
- Le plan de la page envoyé à Claude grandit avec la page. Une page lourde,
  comme une page de résultats de recherche, peut atteindre le plafond
  `snapshot_max_chars` (environ 12 000 jetons en entrée par étape compilée).
  Pour le garder petit, les enveloppes sans signification sont omises, et un
  long tableau montre ses 5 premières lignes cellule par cellule, les 40
  suivantes à raison d'une ligne chacune, et le reste sous forme de nombre. Une
  étape qui doit agir sur une ligne plus bas a besoin que le tableau soit
  d'abord filtré ou recherché.
- Le plan de la page couvre le document principal, le shadow DOM ouvert et les
  iframes visibles (jusqu'à 8 cadres, sur 3 niveaux). Un localisateur dans un
  cadre porte une liste `frame:` de sélecteurs d'iframe. Les analyses
  d'accessibilité ne couvrent toujours que le document principal.
- Safari est testé via WebKit, son moteur. L'application Safari elle-même, et
  Internet Explorer, ne peuvent pas être pilotés.
- La version d'un navigateur ne peut pas être choisie dans une liste : voir
  « Version du navigateur ».
