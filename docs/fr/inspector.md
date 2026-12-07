# Inspector

Fait partie de la [documentation de Sentinel en français](README.md).

Quel localisateur trouve un élément ? L'Inspector montre une page dans un
navigateur, ou l'écran d'un appareil, sous forme d'image. Appuyez sur un
élément et vous obtenez ses localisateurs. Ouvrez-le avec **Inspector** sur la
page Fiches, ou avec le bouton Inspector sur la ligne d'un appareil en marche
dans la page Appareils, et choisissez un navigateur ou un appareil en haut.

- **Choisir un élément.** Appuyez sur un élément de l'image. La page le marque
  et montre ce qu'il est : sa sorte, son id, son texte, son libellé, son
  indication et son état. En dessous figurent les localisateurs qui le trouvent
  lui et rien d'autre, dans l'ordre où une fiche les essaie : le premier est le
  localisateur principal, les autres ses solutions de repli.
- **Un appui sur une partie d'un contrôle choisit le contrôle.** Un bouton est
  souvent fait de morceaux plus petits, comme un span qui dessine ses mots.
  L'id, le nom et le test id (`data-testid`) sont sur le bouton, donc un appui
  n'importe où dans un bouton, un lien ou un champ choisit celui-ci, et un
  appui sur un libellé choisit son champ. **Choisir seulement cette partie**
  donne alors le morceau lui-même. Un morceau qui a son propre test id est
  choisi tel quel.
- **Ce qui le contient** choisit l'élément dans lequel se trouve celui choisi,
  comme la ligne d'un texte. **Tous les éléments** les liste tous, pour un
  élément difficile à atteindre.
- **Ajouter à une fiche** en fait une étape : un clic ou un toucher, un texte
  saisi, une vérification qu'il est visible, ou une vérification de ce qu'il
  affiche. L'étape va à la fin d'une fiche de cette plateforme, ou dans une
  nouvelle fiche : pour l'application à l'écran, ou une qui ouvre d'abord la
  page.
- Le bouton de copie à côté d'un localisateur le copie sous la forme
  `locator: {...}`, à coller dans les options d'une étape sous **Détails**.
- **Enregistrer comme élément** garde l'élément choisi sous un nom dans la
  bibliothèque des [éléments enregistrés](saved-elements.md), pour cette
  plateforme ou comme commun, pour que les étapes l'utilisent par ce nom.
- **Cliquer sur la page** (sur un appareil : **Toucher l'écran**) fait d'un
  appui sur l'image un clic ou un toucher. Les flèches font défiler ou balayer,
  et les boutons à côté reviennent en arrière, appuient sur Entrée, rechargent
  la page ou appuient sur Accueil. Un texte saisi en dessous va dans le champ
  qui a le curseur. Après chacune de ces actions, l'image est relue.
  **Regarder à nouveau** la relit après un changement survenu de lui-même.

**Les chronométrer**, au-dessus des localisateurs d'un élément choisi, essaie
chacun maintenant et écrit à côté combien de temps la recherche a pris : le
milieu de cinq essais, et combien d'éléments il trouve quand ce n'est pas un
seul.

- **Dans un navigateur**, la page est interrogée pour chaque localisateur, donc
  chacun a son propre temps, et un lent se voit.
- **Sur un appareil**, Sentinel lit l'écran une fois et cherche dans ce qu'il a
  lu. La lecture prend presque tout le temps et est la même quel que soit le
  localisateur : la page dit combien de temps elle a pris, et le temps à côté
  de chaque localisateur est la recherche seule. Sur un appareil, aucun
  localisateur n'est donc le lent, et celui à choisir est celui qui continue à
  trouver l'élément quand l'application change : un id avant un texte, un
  texte avant un chemin.

Une étape ajoutée ici porte ses localisateurs comme options, donc elle
n'utilise jamais Claude :

```yaml
- type: action
  text: tap the button Search
  options:
    verb: click
    locator: {strategy: test_id, value: search_button}
    fallbacks:
    - {strategy: role, value: button, name: Search}
    - {strategy: text, value: Search}
```

Chaque localisateur est essayé sur la page ou l'écran avant d'être listé,
comme ceux d'une étape compilée : un id ou un nom que plusieurs éléments
partagent est laissé de côté. Un élément sans id, texte ou libellé propre n'est
trouvé que par sa place dans l'arbre, ce qui casse quand la mise en page
change.

**Un navigateur.** Saisissez une adresse et appuyez sur **Ouvrir**. Le
navigateur est celui dans lequel une fiche s'exécute, selon les paramètres, et
**Session du navigateur** l'ouvre avec un profil enregistré, déjà connecté. Il
n'a pas de fenêtre : l'image sur la page est le navigateur. **Afficher sa
fenêtre** l'ouvre avec sa propre fenêtre, pour utiliser la page là aussi ;
appuyez ensuite sur **Regarder à nouveau**. Ce qui est listé est ce qui est
visible dans la fenêtre : faites défiler pour atteindre le reste. Ce qui est
dans une page intégrée (un iframe) n'est pas listé : le cadre est un seul
élément.

**Un appareil.** La page a besoin d'Appium, comme les fiches, et garde
l'appareil tant qu'elle est ouverte. Regarder ne change rien sur l'appareil.
Une fiche qui s'exécute sur cet appareil en prend le contrôle ; **Regarder à
nouveau** rejoint l'appareil à nouveau.

**Captures d'écran et enregistrements.** **Prendre une capture d'écran** et
**Démarrer l'enregistrement**, en haut, capturent la page ou l'écran que
montre l'Inspector ; **Arrêter l'enregistrement** termine l'enregistrement.
Les deux sont gardés dans la bibliothèque des [Captures](captures.md) et
nommés comme la page Captures nomme les siennes. Un vrai iPhone n'est capturé
qu'ici : Appium l'enregistre, une demi-heure au plus, avec un programme appelé
`ffmpeg`. Un Appium que Sentinel démarre reçoit le FFmpeg fourni avec
Sentinel ; celui que vous démarrez vous-même a besoin de FFmpeg dans son PATH
(`brew install ffmpeg`). Un appareil Android et un simulateur iOS sont
enregistrés comme la page Captures les enregistre.

Essayé ici dans Chrome avec le site de démonstration, et sur un émulateur
Android 16 et un simulateur iOS 26.5 avec l'application de démonstration Record
Shop : sur chacun, une fiche construite avec le seul Inspector a réussi sans
IA. Pas essayé : un vrai téléphone ; un vrai iPhone.
