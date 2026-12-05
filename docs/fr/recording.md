# Enregistrer un parcours

Fait partie de la [documentation de Sentinel en français](README.md).

Au lieu d'écrire des étapes, vous pouvez faire le parcours vous-même et laisser
Sentinel les écrire. Sur la page Fiches, appuyez sur **Enregistrer un
parcours**, ou depuis la ligne de commande :

```bash
uv run sentinel record "Order a record" --url http://127.0.0.1:8765
uv run sentinel record "Check an order" --url example.com --profile work
```

Une fenêtre de navigateur s'ouvre avec l'enregistreur de Playwright activé.
Chaque clic, texte saisi, option choisie et case cochée devient une étape. La
petite barre d'outils en haut de la page ajoute des vérifications : qu'un
élément est visible, quel texte il affiche, ou quelle valeur il a. Fermez la
fenêtre du navigateur et la nouvelle fiche s'ouvre.

- **Aucune IA n'est utilisée.** Chaque étape porte le localisateur que
  l'enregistreur a trouvé, sous forme d'options écrites à la main, donc la fiche
  se rejoue tout de suite avec **Exécuter**.
- Le navigateur est celui dans lequel une fiche s'exécuterait : le navigateur
  et l'appareil des paramètres, et le profil enregistré que vous avez choisi,
  déjà connecté.
- Entrée appuyée dans un champ que vous venez de remplir fait partie de cette
  étape (`submit: true`), et le clic qui n'a fait que placer le curseur dans un
  champ est supprimé.
- Un mot de passe saisi dans un champ nommé « password » n'est pas enregistré.
  L'étape reçoit `{{password}}`, et la fiche un secret de ce nom, lu dans une
  variable nommée d'après la fiche : voir
  [Secrets et variables](../secrets-and-variables.md#secrets-and-variables).
  Les autres textes saisis sont enregistrés tels que vous les avez tapés.
- Seul le premier onglet est enregistré. Les actions dans un autre onglet ou
  une autre fenêtre, les envois de fichiers et les vérifications d'instantané
  sont laissés de côté, et la description de la fiche le dit.
- Un élément trouvé à l'intérieur d'un autre, comme « le bouton dans la ligne
  Beta », garde le sélecteur que l'enregistreur a utilisé, écrit comme
  localisateur `css` avec `>>` entre ses parties.

L'enregistrement utilise l'enregistreur propre à Playwright, lancé par un
appel interne que le paquet Python de Playwright ne documente pas. Si une mise
à jour de Playwright le change, `sentinel record` le dit et
`tests/test_record_browser.py` échoue.

## Enregistrer un parcours dans une application

Un parcours dans une application Android ou iOS s'enregistre dans
l'[Inspector](../inspector.md). Ouvrez l'application sur l'appareil, ouvrez
l'Inspector pour cet appareil (**Enregistrer un parcours** sur la page Fiches
vous y mène depuis une section Android ou iOS), et appuyez sur **Enregistrer un
parcours**. L'application est rouverte depuis le début, comme une exécution
l'ouvre. À partir de là, ce que vous faites à l'appareil depuis la page est
noté :

| Vous faites | L'étape |
|---|---|
| Toucher un élément sur l'image | `tap the button Search`, avec les localisateurs de l'élément |
| Saisir un texte | `type "blue" into the textbox Search records` ; le toucher qui a placé le curseur dans le champ est supprimé |
| Appuyer sur Entrée après la saisie | L'étape de saisie reçoit `submit: true` |
| Balayer, ou appuyer sur Retour ou Accueil | `swipe up`, `press back` |
| Choisir un élément et appuyer sur **Ajouter à l'enregistrement** | Une vérification : qu'il est visible, ou ce qu'il affiche |

Les étapes apparaissent à côté de l'image au fur et à mesure, chacune avec un
bouton qui la retire. **Arrêter et enregistrer** demande un nom et les
enregistre comme une nouvelle fiche de cette plateforme, pour l'application qui
était à l'écran. **Jeter** termine l'enregistrement et ne garde rien.

- **Aucune IA n'est utilisée.** Chaque étape porte ses localisateurs, le
  premier et ses solutions de repli, donc la fiche se rejoue tout de suite avec
  **Exécuter**.
- Un texte saisi dans un champ de mot de passe n'est pas enregistré. L'étape
  reçoit `{{password}}` et la fiche un secret de ce nom, comme dans un
  navigateur.
- Seul ce qui est fait depuis la page est noté. Ce que vous faites dans la
  fenêtre propre de l'émulateur, ou sur le téléphone lui-même, n'est pas vu :
  appuyez ensuite sur **Regarder à nouveau**, et l'enregistrement reprend à
  partir de là.
- Un toucher là où l'appareil ne décrit aucun élément n'est pas gardé, et la
  description de la fiche le dit. Un appui long et un double toucher ne sont
  pas enregistrés : ajoutez une telle étape à la main.

- Un iPhone ne dit pas quel champ a le curseur : sur iOS, un texte saisi est
  noté quand son champ a été touché d'abord.

Essayé ici avec l'application de démonstration Record Shop : sur un émulateur
Android 16, un parcours de cinq étapes enregistré depuis la page, et sur un
simulateur iOS 26.5, le même parcours fait par un script via l'Inspector. Les
deux ont été enregistrés et exécutés sans IA.
